"""speed (REMAINING_WORK P2 #11, board row 46): blood donor search must stay
fast with a big donor table — bounded SQL (no per-donor query), a SQL area
pre-filter that never drops a donor the exact distance rule would list, and
the same list / order / counts as the full scan.

Run: manage.py test core.tests_speed_blood --settings=assisto_backend.settings_test
(prints `SPEED blood_search ...` lines: ms + SQL count per request)."""
import random
import time
from datetime import timedelta
from unittest import mock

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from core import blood_panel as BP
from core.logic import blood_rules as BR
from core.logic import missing_rules as MR
from core.models import BloodDonor, BloodRecipient, BloodRequest, BloodThread, User

MIRPUR = (23.81, 90.37)
FAR_DONORS = 3000      # spread over the whole country
NEAR_DONORS = 160      # within ~6 km of Mirpur (more than MAX_LIST)
DISTRICT_ONLY = 60     # no point, district only (dhaka + others)


def _users(n, tag):
    rows = [User(username="%s%d" % (tag, i), name="Donor %s%d Khan" % (tag, i),
                 phone="017%s%07d" % (tag[:1], i), email="%s%d@example.com" % (tag, i),
                 password="!") for i in range(n)]
    User.objects.bulk_create(rows, batch_size=500)
    return list(User.objects.filter(username__startswith=tag).order_by("id"))


class BloodSearchSpeedTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        rnd = random.Random(46)
        today = timezone.localdate()
        cls.viewer = User.objects.create_user(name="Seeker Rahim", phone="01990000001",
                                              password="pw-123456", email="seek@example.com")
        groups = list(BR.BLOOD_GROUPS)
        donors = []

        def add(u, lat, lng, district):
            donors.append(BloodDonor(
                user=u, enabled=True, consent_at=timezone.now(),
                consent_version=BR.CONSENT_VERSION, blood_group=rnd.choice(groups),
                sex=rnd.choice("mf"), district=district, area_text="Area",
                lat=lat, lng=lng, available=rnd.random() > 0.1,
                phone_public=rnd.random() > 0.5,
                last_donation=(today - timedelta(days=rnd.randint(10, 300)))
                if rnd.random() > 0.4 else None))

        for u in _users(FAR_DONORS, "far"):
            add(u, round(rnd.uniform(20.8, 26.5), 2), round(rnd.uniform(88.1, 92.6), 2), "")
        cls.near_users = _users(NEAR_DONORS, "near")
        for u in cls.near_users:
            add(u, round(MIRPUR[0] + rnd.uniform(-0.05, 0.05), 2),
                round(MIRPUR[1] + rnd.uniform(-0.05, 0.05), 2), "dhaka")
        codes = ["dhaka", "gazipur", "narayanganj", "chattogram", "sylhet", "khulna"]
        for i, u in enumerate(_users(DISTRICT_ONLY, "dist")):
            add(u, None, None, codes[i % len(codes)])
        BloodDonor.objects.bulk_create(donors, batch_size=500)
        # "helped N people" for some near donors (the per-card number)
        req_u = User.objects.create_user(name="Req", phone="01990000002", password="pw-123456")
        for i in range(12):
            r = BloodRequest.objects.create(
                requester=req_u, blood_group="A+", hospital="DMCH", district="dhaka",
                lat=MIRPUR[0], lng=MIRPUR[1], needed_by=timezone.now() + timedelta(hours=5),
                expires_at=timezone.now() + timedelta(hours=11),
                state="fulfilled" if i % 2 else "active")
            for u in cls.near_users[i * 3:i * 3 + 5]:
                BloodRecipient.objects.create(request=r, user=u,
                                              response="can" if i % 2 else "donated")
        # one near donor blocked the viewer (never listed to them)
        cls.blocker = cls.near_users[-1]
        BloodThread.objects.create(donor=cls.blocker, seeker=cls.viewer, blocked_by="donor")

    def setUp(self):
        p = mock.patch.object(BP, "flag_on", lambda u: True)
        p.start()
        self.addCleanup(p.stop)

    def _get(self, params):
        c = APIClient()
        c.force_authenticate(self.viewer)
        with CaptureQueriesContext(connection) as q:
            t0 = time.perf_counter()
            r = c.get("/api/v1/blood-panel/donors", params)
            ms = (time.perf_counter() - t0) * 1000
        self.assertEqual(r.status_code, 200, r.content)
        return r.json(), ms, len(q.captured_queries)

    def _reference(self, params):
        """The exact rule over EVERY donor (no SQL pre-filter, no cap)."""
        la, ln = MR.coarse(params.get("lat")), MR.coarse(params.get("lng"))
        code = params.get("district", "")
        viewer = BR.area_of(la, ln, code if la is None else "")
        radius = BR.clean_radius(params.get("radius"))
        group = params.get("group")
        groups = [group] if group else list(BR.BLOOD_GROUPS)
        out = set()
        for d in BloodDonor.objects.filter(enabled=True, blood_group__in=groups):
            if d.user_id in (self.viewer.id, self.blocker.id):
                continue
            ok, _km = BR.within(viewer, BR.area_of(d.lat, d.lng, d.district), radius)
            if ok:
                out.add(d.id)
        return out

    def test_search_bounded_queries_and_same_result(self):
        cases = [
            {"lat": MIRPUR[0], "lng": MIRPUR[1], "radius": 5},
            {"lat": MIRPUR[0], "lng": MIRPUR[1], "radius": 25},
            {"lat": MIRPUR[0], "lng": MIRPUR[1], "radius": 10, "group": "A+"},
            {"district": "dhaka", "radius": 5},
            {"district": "sylhet", "radius": 25, "group": "O+"},
        ]
        for params in cases:
            body, ms, nq = self._get(params)
            body2, ms2, nq2 = self._get(params)   # warm (same process)
            print("SPEED blood_search %s: cold %.1f ms / %d SQL, warm %.1f ms / %d SQL, "
                  "listed %d of %d" % (params, ms, nq, ms2, nq2, len(body["donors"]),
                                       body["counts"]["total"]))
            ref = self._reference(params)
            ids = [x["id"] for x in body["donors"]]
            # same donors as the full exact scan (total), list capped at MAX_LIST
            self.assertEqual(body["counts"]["total"], len(ref), params)
            self.assertEqual(len(ids), min(BR.MAX_LIST, len(ref)), params)
            self.assertTrue(set(ids) <= ref, params)
            self.assertEqual(ids, [x["id"] for x in body2["donors"]])
            # bounded SQL: never one query per donor / per card
            self.assertLessEqual(nq, 12, params)
            # the list order is the documented sort (status, days left, km, id)
            keys = [(BP.STATUS_ORDER.get(x["status"], 3),
                     x["days_left"] if x["status"] == "waiting" else 0) for x in body["donors"]]
            self.assertEqual(keys, sorted(keys), params)

    def test_helped_count_matches_per_donor_rule(self):
        body, _ms, _nq = self._get({"lat": MIRPUR[0], "lng": MIRPUR[1], "radius": 25})
        by_user = {d.id: d.user for d in BloodDonor.objects.filter(
            id__in=[x["id"] for x in body["donors"]]).select_related("user")}
        nonzero = 0
        for x in body["donors"]:
            want = BP.helped_count(by_user[x["id"]])
            self.assertEqual(x["helped"], want, x["id"])
            nonzero += 1 if want else 0
        self.assertGreater(nonzero, 0)   # the fixture really has helpers listed

"""city-blood-best (owner inbox 004 B, board row 46): Blood Donor bench proof.

  * MATCHING ACCURACY — made-up donors (deterministic, no real person): the
    urgent-request targets (candidates) and the "Find donors" list are
    compared with an INDEPENDENT oracle: ABO/Rh compatibility derived from
    antigens (not the app's table), the 120-day rule written out by hand,
    distance with the coarse fuzz. Precision and recall must both be 100 %,
    order = exact group first, then nearest. Prints `BENCH blood_match ...`.
  * COOLDOWN — 119 vs 120 days for men and women, the day blood is needed,
    "I can" refused inside the interval, "I donated" restarts the clock,
    never "available" inside the interval on any day, one reminder.
  * PRIVACY — a donor's number (only if the donor chose to show it) is
    revealed to a seeker ONLY after the donor accepts that seeker's request;
    never in search, never from a first message, never after withdraw or a
    block, never to another seeker.
  * URGENT REQUEST RATE LIMITS — 3 per rolling 24 h, 2 open at once, a
    resend is the same request (no 2nd push), per person (not global),
    posting ban, per-request push cap nearest first.
All names / phones / places are made up."""
import math
import random
import re
import time
from datetime import timedelta
from unittest import mock

from django.db import connection
from django.test import SimpleTestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from core import blood_panel as BP
from core.logic import blood_rules as BR
from core.logic import missing_rules as MR
from core.models import BloodDonor, BloodEvent, BloodRecipient, BloodRequest, BloodThread, User
from core.tests_blood import FAR, MIRPUR, NEAR, Base

# ---------------------------------------------------------------- oracle
_ABO = {"O": set(), "A": {"A"}, "B": {"B"}, "AB": {"A", "B"}}


def oracle_compatible(donor, recipient):
    """Red cells: the donor may carry no ABO antigen the recipient lacks, and
    an Rh-positive donor only gives to Rh-positive recipients."""
    da, dr = donor[:-1], donor[-1]
    ra, rr = recipient[:-1], recipient[-1]
    return _ABO[da] <= _ABO[ra] and (dr == "-" or rr == "+")


def _hav(a, b, c, d):
    p1, p2 = math.radians(a), math.radians(c)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(d - b) / 2) ** 2
    return 2 * 6371.0 * math.asin(min(1.0, math.sqrt(h)))


def _area(lat, lng, district):
    if lat is not None and lng is not None:
        return lat, lng, 0.0
    p = MR.district_point(district)
    return (p[0], p[1], 20.0) if p else None      # a district = "somewhere within 20 km"


def _in_range(a, b, radius):
    if a is None or b is None:
        return False, None
    km = _hav(a[0], a[1], b[0], b[1])
    return km <= radius + a[2] + b[2], km


def oracle_eligible(last, on_day):
    return last is None or (on_day - last).days >= 120     # BD national: 4 months, everyone


def _users(n, tag):
    rows = [User(username="%s%d" % (tag, i), name="Donor %s%d Khan" % (tag, i),
                 phone="016%s%07d" % (tag[:1], i), email="%s%d@example.com" % (tag, i),
                 password="!") for i in range(n)]
    User.objects.bulk_create(rows, batch_size=500)
    return list(User.objects.filter(username__startswith=tag).order_by("id"))


# ================================================================ accuracy
class BloodMatchingAccuracyTests(Base):
    N_DHAKA, N_COUNTRY, N_DISTRICT = 900, 300, 120

    def setUp(self):
        super().setUp()
        rnd = random.Random(4624)
        today = timezone.localdate()
        groups = list(BR.BLOOD_GROUPS)
        codes = ["dhaka", "gazipur", "narayanganj", "munshiganj", "manikganj", "chattogram", "sylhet"]
        rows = []

        def add(u, lat, lng, district):
            r = rnd.random()
            rows.append(BloodDonor(
                user=u, enabled=rnd.random() > 0.05, consent_at=timezone.now(),
                consent_version=BR.CONSENT_VERSION, blood_group=rnd.choice(groups),
                sex=rnd.choice("mf"), district=district, area_text="Area",
                lat=lat, lng=lng, available=rnd.random() > 0.1,
                phone_public=rnd.random() > 0.5,
                # a third never gave; the rest spread over 0..240 days, with
                # many right at the 120-day edge
                last_donation=None if r < 0.33 else
                today - timedelta(days=rnd.choice([rnd.randint(0, 240), 118, 119, 120, 121]))))

        for u in _users(self.N_DHAKA, "dk"):
            add(u, round(MIRPUR[0] + rnd.uniform(-0.25, 0.25), 2),
                round(MIRPUR[1] + rnd.uniform(-0.25, 0.25), 2), "dhaka")
        for u in _users(self.N_COUNTRY, "bd"):
            add(u, round(rnd.uniform(20.8, 26.5), 2), round(rnd.uniform(88.1, 92.5), 2), "")
        for i, u in enumerate(_users(self.N_DISTRICT, "xs")):
            add(u, None, None, codes[i % len(codes)])
        BloodDonor.objects.bulk_create(rows, batch_size=500)
        # a few inactive accounts (never matched) + one donor who blocked the requester
        User.objects.filter(username__in=["dk3", "dk7", "bd5"]).update(is_active=False)
        self.blocker = User.objects.get(username="dk11")
        BloodThread.objects.create(donor=self.blocker, seeker=self.req_user, blocked_by="donor")
        self.all = list(BloodDonor.objects.select_related("user"))

    # -------------------------------------------------- oracle answers
    def _oracle_candidates(self, req):
        a = _area(req.lat, req.lng, req.district)
        by_day = timezone.localtime(req.needed_by).date()
        out = []
        for d in self.all:
            if not (d.enabled and d.available and d.user.is_active):
                continue
            if d.user_id in (req.requester_id, self.blocker.id):
                continue
            if not oracle_compatible(d.blood_group, req.blood_group):
                continue
            if not oracle_eligible(d.last_donation, by_day):
                continue
            ok, km = _in_range(a, _area(d.lat, d.lng, d.district), req.radius_km)
            if ok:
                out.append((d.blood_group != req.blood_group, km, d.id))
        return out

    def _oracle_search(self, viewer, group, compatible, radius):
        out = set()
        for d in self.all:
            if not (d.enabled and d.user.is_active) or d.user_id in (self.req_user.id, self.blocker.id):
                continue
            if group and (d.blood_group != group if not compatible
                          else not oracle_compatible(d.blood_group, group)):
                continue
            if _in_range(viewer, _area(d.lat, d.lng, d.district), radius)[0]:
                out.add(d.id)
        return out

    # -------------------------------------------------- tests
    def test_request_targets_match_oracle_exactly(self):
        now = timezone.now()
        places = [(MIRPUR[0], MIRPUR[1], "dhaka"), (NEAR[0], NEAR[1], "dhaka"),
                  (None, None, "gazipur"), (None, None, "sylhet")]
        tp = fp = fn = cases = 0
        worst_ms = worst_q = 0
        for g in BR.BLOOD_GROUPS:
            for radius in BR.RADIUS_CHOICES:
                for lat, lng, code in places:
                    for hours in (2, 30, 70):
                        req = BloodRequest(requester=self.req_user, blood_group=g, units=1,
                                           hospital="Sample Hospital", district=code, lat=lat, lng=lng,
                                           radius_km=radius, needed_by=now + timedelta(hours=hours),
                                           expires_at=now + timedelta(hours=hours + 6), state="active")
                        want = self._oracle_candidates(req)
                        with CaptureQueriesContext(connection) as q:
                            t0 = time.perf_counter()
                            got = BP.candidates(req, now)
                            ms = (time.perf_counter() - t0) * 1000
                        worst_ms, worst_q = max(worst_ms, ms), max(worst_q, len(q.captured_queries))
                        got_ids = {d.id for _e, _km, d in got}
                        want_ids = {i for _x, _k, i in want}
                        tp += len(got_ids & want_ids)
                        fp += len(got_ids - want_ids)
                        fn += len(want_ids - got_ids)
                        cases += 1
                        self.assertEqual(got_ids, want_ids, (g, radius, code, hours))
                        # order: exact group first, then nearest
                        keys = [(not e, round(km, 6)) for e, km, _d in got]
                        self.assertEqual(keys, sorted(keys), (g, radius, code, hours))
                        for exact, _km, d in got:
                            self.assertEqual(exact, d.blood_group == g)
        precision = tp / float(tp + fp) if tp + fp else 1.0
        recall = tp / float(tp + fn) if tp + fn else 1.0
        print("BENCH blood_match targets: %d requests over %d made-up donors, %d matches; "
              "precision %.1f %%, recall %.1f %%; worst %.1f ms / %d SQL per request"
              % (cases, len(self.all), tp, precision * 100, recall * 100, worst_ms, worst_q))
        self.assertGreater(tp, 1000)                 # the fixture really matches a lot
        self.assertEqual((fp, fn), (0, 0))
        self.assertLessEqual(worst_q, 4)             # bounded SQL, never one query per donor

    def test_find_list_matches_oracle_exactly(self):
        viewers = [(MIRPUR[0], MIRPUR[1], 0.0), (NEAR[0], NEAR[1], 0.0)]
        n = 0
        with mock.patch.object(BR, "MAX_SEARCH_DAY", 10 ** 6):
            for (la, ln, _f) in viewers:
                for g in ("", "A+", "O-", "AB+", "B-"):
                    for compatible in (False, True):
                        for radius in BR.RADIUS_CHOICES:
                            params = {"group": g, "compatible": "1" if compatible else "",
                                      "radius": radius, "lat": la, "lng": ln}
                            rows, counts, err = BP.search_full(self.req_user, params, "en")
                            self.assertIsNone(err)
                            want = self._oracle_search((la, ln, 0.0), g, compatible and bool(g), radius)
                            self.assertEqual(counts["total"], len(want), params)
                            ids = [r["id"] for r in rows]
                            self.assertTrue(set(ids) <= want, params)
                            self.assertEqual(len(ids), min(BR.MAX_LIST, len(want)), params)
                            # never a number in a stranger's list (privacy)
                            self.assertTrue(all(r["phone"] is None and r["email"] is None for r in rows))
                            n += 1
        print("BENCH blood_match find: %d searches, every list = oracle (total + members)" % n)

    def test_compatibility_table_equals_antigen_rule(self):
        for d in BR.BLOOD_GROUPS:
            for r in BR.BLOOD_GROUPS:
                self.assertEqual(BR.can_donate_to(d, r), oracle_compatible(d, r), (d, r))
        # the exact group is always offered first
        for r in BR.BLOOD_GROUPS:
            self.assertEqual(BR.donor_groups_for(r)[0], r)


# ================================================================ cooldown
class BloodCooldownTests(Base):
    def _req(self, hours=2, group="A+"):
        now = timezone.now()
        return BloodRequest.objects.create(
            requester=self.req_user, blood_group=group, units=1, hospital="Sample Hospital",
            district="dhaka", lat=MIRPUR[0], lng=MIRPUR[1], radius_km=5,
            needed_by=now + timedelta(hours=hours), expires_at=now + timedelta(hours=hours + 6),
            state="active")

    def test_boundary_119_vs_120_days_men_and_women(self):
        req = self._req(hours=1)
        need = req.needed_by
        by_day = timezone.localtime(need).date()     # the day counted (safe at midnight)
        d = {}
        for sex in "mf":
            for days in (119, 120):
                d[(sex, days)] = self.donor("D%s%d" % (sex, days), "A+", MIRPUR, sex=sex)[1]
                d[(sex, days)].last_donation = by_day - timedelta(days=days)
                d[(sex, days)].save(update_fields=["last_donation"])
        got = {x.id for _e, _k, x in BP.candidates(req, timezone.now())}
        self.assertEqual(got, {d[("m", 120)].id, d[("f", 120)].id})
        rows, _c, _e = BP.search_full(self.req_user, {"group": "A+", "lat": MIRPUR[0], "lng": MIRPUR[1]},
                                      at=need)
        by = {r["id"]: r for r in rows}
        for sex in "mf":
            self.assertEqual((by[d[(sex, 119)].id]["status"], by[d[(sex, 119)].id]["days_left"]), ("waiting", 1))
            self.assertFalse(by[d[(sex, 119)].id]["eligible"])
            self.assertEqual(by[d[(sex, 120)].id]["status"], "available")

    def test_eligible_by_the_day_blood_is_needed(self):
        _u, d = self.donor("Edge", "A+", MIRPUR, last_days=118)
        soon = {x.id for _e, _k, x in BP.candidates(self._req(hours=2), timezone.now())}
        later = {x.id for _e, _k, x in BP.candidates(self._req(hours=50), timezone.now())}
        self.assertNotIn(d.id, soon)      # needed today/tomorrow: still inside 120 days
        self.assertIn(d.id, later)        # needed in 2+ days: eligible by then

    def test_i_can_refused_inside_interval(self):
        u, _d = self.donor("Recent", "A+", MIRPUR, last_days=60)
        r = self._req()
        res = self.api(u).post("/api/v1/blood-panel/requests/%d/respond" % r.id, {"answer": "can"},
                               format="json")
        self.assertEqual((res.status_code, res.json()["reason"]), (400, "not_eligible"))
        self.assertFalse(BloodRecipient.objects.filter(request=r, user=u, response="can").exists())

    def test_i_donated_restarts_the_clock(self):
        u, d = self.donor("Giver", "A+", MIRPUR)
        r1 = self._req()
        self.api(u).post("/api/v1/blood-panel/requests/%d/respond" % r1.id, {"answer": "donated"},
                         format="json")
        d.refresh_from_db()
        self.assertEqual(d.last_donation, timezone.localdate())
        self.assertNotIn(d.id, {x.id for _e, _k, x in BP.candidates(self._req(hours=3), timezone.now())})
        me = BP.donor_json(d)
        self.assertEqual((me["eligible"], me["days_left"]), (False, 120))
        # "I gave on another day" (3 days ago) moves the date with it
        res = self.api(u).post("/api/v1/blood-panel/me/donated",
                               {"date": (timezone.localdate() - timedelta(days=3)).isoformat()}, format="json")
        self.assertEqual(res.json()["me"]["days_left"], 117)
        # a future date is refused
        res = self.api(u).post("/api/v1/blood-panel/me/donated",
                               {"date": (timezone.localdate() + timedelta(days=1)).isoformat()}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_never_available_inside_interval_any_day(self):
        _u, d = self.donor("Daily", "O+", MIRPUR)
        start = timezone.localdate()
        d.last_donation = start                      # gave blood today
        for k in range(0, 131):
            on = start + timedelta(days=k)
            st = BP.donor_status(d, BP.eligibility(d, on))
            self.assertEqual(st, "waiting" if k < 120 else "available", k)

    def test_one_reminder_when_the_interval_ends(self):
        u, _d = self.donor("Back", "B+", MIRPUR, last_days=120)
        BP.sweep()
        BP.sweep()
        self.assertEqual(len(self.spy.to(u, "eligible")), 1)


# ================================================================ privacy
class BloodPhoneRevealTests(Base):
    def _accept(self, donor_user, requester=None, answer="can"):
        rid = self.post_req(user=requester).json()["request"]["id"]
        r = self.api(donor_user).post("/api/v1/blood-panel/requests/%d/respond" % rid,
                                      {"answer": answer}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        return rid

    def _search(self, user):
        r = self.api(user).get("/api/v1/blood-panel/donors", {"group": "A+", "lat": MIRPUR[0], "lng": MIRPUR[1]})
        return {x["id"]: x for x in r.json()["donors"]}

    def test_search_never_reveals_even_when_donor_chose_to_show(self):
        _a, d = self.donor("Ahad", "A+", NEAR, phone_public=True, email_public=True)
        row = self._search(self.req_user)[d.id]
        self.assertIsNone(row["phone"])
        self.assertIsNone(row["email"])

    def test_revealed_only_after_accept_and_only_if_donor_chose(self):
        a, _d = self.donor("Ahad", "A+", NEAR, phone_public=True)
        b, _d2 = self.donor("Bari", "A+", NEAR)                    # keeps the number private
        rid = self.post_req().json()["request"]["id"]
        det = self.api(self.req_user).get("/api/v1/blood-panel/requests/%d" % rid).json()
        self.assertEqual(det["responders"], [])                    # nobody accepted yet
        for u in (a, b):
            self.api(u).post("/api/v1/blood-panel/requests/%d/respond" % rid, {"answer": "can"}, format="json")
        det = self.api(self.req_user).get("/api/v1/blood-panel/requests/%d" % rid).json()
        by = {r["name"]: r for r in det["responders"]}
        self.assertEqual(by["Ahad"]["phone"], a.phone)             # accepted + chose to show
        self.assertIsNone(by["Bari"]["phone"])                     # accepted, kept private
        th = self.api(self.req_user).get("/api/v1/blood-panel/threads/%d" % by["Ahad"]["thread_id"]).json()
        self.assertEqual(th["thread"]["phone"], a.phone)
        # still never in the search list
        self.assertIsNone(self._search(self.req_user)[_d.id]["phone"])

    def test_withdraw_hides_it_again(self):
        a, _d = self.donor("Ahad", "A+", NEAR, phone_public=True)
        rid = self._accept(a)
        self.api(a).post("/api/v1/blood-panel/requests/%d/respond" % rid, {"answer": "withdraw"}, format="json")
        th = BloodThread.objects.get(donor=a, seeker=self.req_user)
        t = self.api(self.req_user).get("/api/v1/blood-panel/threads/%d" % th.id).json()
        self.assertIsNone(t["thread"]["phone"])
        det = self.api(self.req_user).get("/api/v1/blood-panel/requests/%d" % rid).json()
        self.assertEqual(det["responders"], [])

    def test_accepting_one_family_reveals_nothing_to_another(self):
        a, d = self.donor("Ahad", "A+", NEAR, phone_public=True)
        self._accept(a)                                            # accepted req_user's request
        other = self.mk("Other Seeker")
        r = self.api(other).post("/api/v1/blood-panel/donors/%d/message" % d.id, {"text": "hello"}, format="json")
        self.assertIsNone(r.json()["thread"]["phone"])
        lst = self.api(other).get("/api/v1/blood-panel/threads").json()["threads"]
        self.assertTrue(lst and all(t["phone"] is None for t in lst))

    def test_block_beats_accept(self):
        a, _d = self.donor("Ahad", "A+", NEAR, phone_public=True)
        self._accept(a)
        th = BloodThread.objects.get(donor=a, seeker=self.req_user)
        self.api(a).post("/api/v1/blood-panel/threads/%d/block" % th.id, {"on": True}, format="json")
        t = self.api(self.req_user).get("/api/v1/blood-panel/threads/%d" % th.id).json()
        self.assertIsNone(t["thread"]["phone"])

    def test_push_and_texts_never_carry_a_number(self):
        a, _d = self.donor("Ahad", "A+", NEAR, phone_public=True)
        self._accept(a)
        for c in self.spy.calls:
            self.assertNotIn(a.phone, c["ben"] + c["ten"])
            self.assertNotIn(self.req_user.phone, c["ben"] + c["ten"])


# ================================================================ rate limits
class UrgentRequestRateLimitTests(Base):
    def test_three_per_rolling_day_then_free_again(self):
        ids = []
        for i in range(BR.MAX_REQ_DAY):
            r = self.post_req(units=i + 1)
            self.assertEqual(r.status_code, 201, r.content)
            ids.append(r.json()["request"]["id"])
            BloodRequest.objects.filter(pk=ids[-1]).update(state="closed")   # not the "open" cap
        r = self.post_req(units=9)
        self.assertEqual((r.status_code, r.json()["reason"]), (429, "too_many_requests"))
        # 24 h later (rolling window) the person can ask again
        BloodRequest.objects.filter(pk__in=ids).update(created_at=timezone.now() - timedelta(hours=24, minutes=1))
        self.assertEqual(self.post_req(units=9).status_code, 201)

    def test_two_open_at_once_and_closing_frees_a_slot(self):
        a = self.post_req(units=1).json()["request"]["id"]
        self.assertEqual(self.post_req(units=2).status_code, 201)
        r = self.post_req(units=3)
        self.assertEqual((r.status_code, r.json()["reason"]), (429, "too_many_active"))
        self.api(self.req_user).post("/api/v1/blood-panel/requests/%d/close" % a, {}, format="json")
        self.assertEqual(self.post_req(units=3).status_code, 201)

    def test_resend_is_the_same_request_no_second_push_no_quota(self):
        d, _ = self.donor("Ahad", "A+", NEAR)
        body = self.req_body()
        c = self.api(self.req_user)
        ids = {c.post("/api/v1/blood-panel/requests", body, format="json").json()["request"]["id"]
               for _ in range(4)}
        self.assertEqual(len(ids), 1)
        self.assertEqual(len(self.spy.to(d, "request")), 1)
        self.assertEqual(BloodRequest.objects.filter(requester=self.req_user).count(), 1)
        # the resends used no quota: two more different requests still fit today
        BloodRequest.objects.update(state="closed")
        self.assertEqual(self.post_req(units=3).status_code, 201)

    def test_limit_is_per_person_not_global(self):
        for i in range(BR.MAX_ACTIVE_REQ):
            self.post_req(units=i + 1)
        self.assertEqual(self.post_req(units=5).status_code, 429)
        self.assertEqual(self.post_req(user=self.mk("Another Family"), units=5).status_code, 201)

    def test_banned_poster_refused(self):
        BloodEvent.objects.create(actor=self.req_user, kind="poster_banned")
        r = self.post_req()
        self.assertEqual((r.status_code, r.json()["reason"]), (403, "banned"))

    def test_push_cap_per_request_nearest_first(self):
        users = []
        for i, off in enumerate((0.0, 0.007, 0.014, 0.021, 0.028, 0.035)):   # 0 .. ~3.9 km
            users.append(self.donor("N%d" % i, "A+", (MIRPUR[0] + off, MIRPUR[1]))[0])
        with mock.patch.object(BR, "MAX_PUSH_PER_REQUEST", 3):
            rid = self.post_req().json()["request"]["id"]
        pushed = [u for u in users if self.spy.to(u, "request")]
        self.assertEqual(pushed, users[:3])                       # the 3 nearest
        listed = BloodRecipient.objects.filter(request_id=rid, source="list").values_list("user_id", flat=True)
        self.assertEqual(set(listed), {u.id for u in users[3:]})  # the rest see it in the app
        self.assertEqual(BloodRequest.objects.get(pk=rid).pushed, 3)

    def test_far_donor_never_pushed(self):
        far, _ = self.donor("Far", "A+", FAR)
        self.post_req()
        self.assertEqual(self.spy.to(far, "request"), [])


class BloodNoChatAppNamesTests(SimpleTestCase):
    """city-blood-gaps (owner rule, order 029): every text the blood donor
    server can send (pushes, inbox lines, API messages) names no other chat
    app — sharing is always the phone's own share sheet."""
    NAMES = re.compile(r"whats\s*app|facebook|messenger|viber|telegram|\bimo\b|"
                       r"হোয়াটসঅ্যাপ|ফেসবুক|মেসেঞ্জার|ভাইবার|টেলিগ্রাম", re.I)

    def test_blood_server_strings_name_no_chat_app(self):
        import io
        import os
        import tokenize
        here = os.path.dirname(os.path.abspath(__file__))
        seen, bad = 0, []
        for name in ("blood_panel.py", "blood_banks.py", "blood_views.py"):
            with open(os.path.join(here, name), encoding="utf-8") as f:
                src = f.read()
            for tok in tokenize.generate_tokens(io.StringIO(src).readline):
                if tok.type == tokenize.STRING:
                    seen += 1
                    if self.NAMES.search(tok.string):
                        bad.append((name, tok.start[0], tok.string[:60]))
        self.assertGreater(seen, 200)        # the guard really reads the blood texts
        self.assertEqual(bad, [])

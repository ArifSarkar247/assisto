"""speed4252 — characterization + SQL ceilings for the main endpoints of board
rows 42 (wedding & events / RSVP), 43 (ride & food), 44 (farmer mode),
49 (safety plans / two guardians), 50 (linked devices + encrypted backup) and
52 (account recovery / security page).

A speed change must not change ONE byte of what these endpoints return, nor
what they write. For seeded users (no real user data) on a frozen clock this
test records, per call:

  * the HTTP status and the raw response bytes (first and second GET where a
    GET may tidy something, e.g. a linked phone whose sessions are all gone);
  * the DB side effects that matter for the call;
  * the SQL count of the call (ceiling: QUERIES below; QUERIES_BEFORE = the
    unchanged code, kept for the record).

Only two things are normalised before comparing, because they are made fresh
on every request by design and carry no data: a signed share token (compared
by its decoded content instead) and Django's CSRF form value.

Goldens: core/test_goldens/speed4252/snapshots.json. With the file absent
(or SPEED4252_WRITE=1) every snapshot is printed to the log as
`SPEED4252-GOLDEN <name> <i>/<n> <chunk>` (base64 of zlib JSON) — recorded
ONLY on the unchanged code (CI run of the characterization commit).
"""
import base64
import hashlib
import json
import os
import re
import time
import zlib
from datetime import datetime, timedelta, timezone as dt_tz
from pathlib import Path
from unittest import mock

from django.core.cache import cache
from django.db import connection
from django.test import Client, TestCase
from django.test.utils import CaptureQueriesContext
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from core import feature_flags as FF
from core import life_share as LS
from core.models import (AccountSecurityState, CircleMember, DeviceSession, E2KeyBackup,
                         EmailVerification, FeatureFlag, GuardianLink, KidsWatch, LinkedDevice,
                         PaCollectionItem, RecoveryRequest, SchoolPlan, User)

V = "/api/v1"
GOLDEN = Path(__file__).resolve().parent / "test_goldens" / "speed4252" / "snapshots.json"
WRITE = os.environ.get("SPEED4252_WRITE") == "1" or not GOLDEN.exists()
T0 = datetime(2026, 12, 23, 6, 0, 0, tzinfo=dt_tz.utc)

# SQL per call on the UNCHANGED code (characterization run: checks 51355600325,
# branch ci/speed-42-52-base = origin/main d21012af5 + this test only)
QUERIES_BEFORE = {
    "row42_wedding": {"event_page_bn": 5, "event_page_en": 5, "list_budget": 1, "list_event": 1, "list_gifts": 1, "list_guests": 1, "list_schedule": 1, "list_tasks": 1, "list_vendors": 1, "rsvp_page_bn": 5, "rsvp_post": 6, "share_event": 1, "share_guest": 1},
    "row43_food": {"list_food_orders": 1, "list_food_orders_en": 1},
    "row44_farmer": {"list_livestock": 1, "list_records": 1},
    "row49_guardians": {"children_dad": 67, "children_mom": 62, "links_dad_1": 95, "links_dad_2": 95, "links_mom_1": 104, "links_mom_2": 104, "mine_rina": 20, "mine_tomal": 11, "safe_plans_dad": 218, "safe_plans_mom": 141, "safe_plans_mom_bn": 141},
    "row50_devices": {"e2_backup": 1, "link_status": 1, "linked_devices_1": 6, "linked_devices_2": 4},
    "row52_recovery": {"options_known": 3, "options_unknown": 2, "security_bn": 11, "security_en": 11, "security_family": 12, "support_status": 1},
}
# ceilings after speed4252 (measured on the new code, checks 51361021122;
# a ceiling is never raised — a speed fix only ever lowers it)
QUERIES = {
    "row42_wedding": {"event_page_bn": 5, "event_page_en": 5, "list_budget": 1, "list_event": 1, "list_gifts": 1, "list_guests": 1, "list_schedule": 1, "list_tasks": 1, "list_vendors": 1, "rsvp_page_bn": 5, "rsvp_post": 6, "share_event": 1, "share_guest": 1},
    "row43_food": {"list_food_orders": 1, "list_food_orders_en": 1},
    "row44_farmer": {"list_livestock": 1, "list_records": 1},
    "row49_guardians": {"children_dad": 39, "children_mom": 36, "links_dad_1": 56, "links_dad_2": 56, "links_mom_1": 53, "links_mom_2": 53, "mine_rina": 12, "mine_tomal": 9, "safe_plans_dad": 53, "safe_plans_mom": 50, "safe_plans_mom_bn": 50},
    "row50_devices": {"e2_backup": 1, "link_status": 1, "linked_devices_1": 3, "linked_devices_2": 2},
    "row52_recovery": {"options_known": 3, "options_unknown": 2, "security_bn": 9, "security_en": 9, "security_family": 9, "support_status": 1},
}

_TOKEN_RE = re.compile(r"\.?[A-Za-z0-9_\-]{10,}:[A-Za-z0-9_\-]{4,}:[A-Za-z0-9_\-]{20,}")
_CSRF_RE = re.compile(r'(name="csrfmiddlewaretoken" value=")[^"]*(")')


def _norm(text):
    """Signed share tokens -> their decoded content; CSRF value -> fixed."""
    def tok(m):
        t = LS.read_token(m.group(0))
        return "<TOKEN %s>" % (list(t) if t else "?")
    text = _TOKEN_RE.sub(tok, text)
    return _CSRF_RE.sub(r"\1<CSRF>\2", text)


class _Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


class Speed4252Tests(TestCase):
    maxDiff = None

    def setUp(self):
        cache.clear()
        self.clock = _Clock(T0)
        p = mock.patch("django.utils.timezone.now", side_effect=lambda: self.clock())
        p.start()
        self.addCleanup(p.stop)
        for target in ("core.push.push_to_user", "core.push.safe_push"):
            q = mock.patch(target, return_value=1)
            q.start()
            self.addCleanup(q.stop)
        from core import billing
        billing.get_config()          # the pricing row exists before any call
        self.n = 0
        self.out = {}
        self.sql = {}
        self.ms = {}   # server time per call (in-process, sqlite; log only)

    # ------------------------------------------------------------ helpers
    def tick(self, minutes=1):
        self.clock.t = self.clock.t + timedelta(minutes=minutes)

    def user(self, name, **kw):
        self.n += 1
        u = User.objects.create_user(name=name, phone="0171952%04d" % self.n,
                                     password="pw12345!", **kw)
        User.objects.filter(pk=u.pk).update(date_joined=T0 - timedelta(days=100 + self.n))
        return User.objects.get(pk=u.pk)

    def api(self, u, lang="bn", auth=None):
        c = APIClient()
        if u is not None:
            c.force_authenticate(u, token=auth)
        c.credentials(HTTP_ACCEPT_LANGUAGE=lang)
        return c

    def item(self, u, collection, **data):
        self.tick()
        return PaCollectionItem.objects.create(user=u, collection=collection, data=data)

    def call(self, key, client, method, path, data=None, fmt="json"):
        t0 = time.perf_counter()
        with CaptureQueriesContext(connection) as ctx:
            if method == "GET":
                r = client.get(path)
            elif fmt == "form":
                r = client.post(path, data or {})
            else:
                r = client.post(path, data or {}, format="json")
        self.ms[key] = round((time.perf_counter() - t0) * 1000, 1)
        body = r.content.decode("utf-8", "replace")
        self.out[key] = {"status": r.status_code, "body": _norm(body)}
        self.sql[key] = [q["sql"][:300] for q in ctx.captured_queries]
        return r

    def bench(self, name, key, client, path, n=7):
        """Median server time of a steady-state, read-only GET (log only)."""
        xs = []
        for _ in range(n):
            t0 = time.perf_counter()
            r = client.get(path)
            xs.append((time.perf_counter() - t0) * 1000)
            self.assertLess(r.status_code, 500)
        xs.sort()
        print("SPEED4252-BENCH %s %s %.1f" % (name, key, xs[n // 2]))

    def finish(self, name, side=None):
        counts = {k: len(v) for k, v in self.sql.items()}
        print("\nSPEED4252-QUERIES %s %s" % (name, json.dumps(counts, sort_keys=True)))
        print("SPEED4252-MS %s %s" % (name, json.dumps(self.ms, sort_keys=True)))
        if True:
            # the SQL itself, to find N+1s / repeated reads (CI log only)
            for k, qs in sorted(self.sql.items()):
                for i, q in enumerate(qs):
                    print("SPEED4252-SQL %s %s %02d %s" % (name, k, i, q.replace("\n", " ")))
        # side effects compared as JSON (tuples and lists are the same data)
        snap = {"calls": self.out, "side": json.loads(json.dumps(side or {}))}
        if WRITE:
            raw = base64.b64encode(zlib.compress(json.dumps(
                snap, sort_keys=True, ensure_ascii=False).encode("utf-8"), 9)).decode()
            parts = [raw[i:i + 3000] for i in range(0, len(raw), 3000)]
            for i, p in enumerate(parts):
                print("SPEED4252-GOLDEN %s %d/%d %s" % (name, i + 1, len(parts), p))
            return
        gold = json.loads(GOLDEN.read_text(encoding="utf-8"))[name]
        self.assertEqual(sorted(snap["calls"]), sorted(gold["calls"]), name)
        for k in snap["calls"]:
            self.assertEqual(snap["calls"][k], gold["calls"][k], "%s %s" % (name, k))
        self.assertEqual(snap["side"], gold["side"], "%s side effects" % name)
        for k, ceiling in (QUERIES.get(name) or {}).items():
            self.assertLessEqual(counts[k], ceiling, "%s %s SQL %d > %d\n%s" % (
                name, k, counts[k], ceiling, "\n".join(self.sql[k])))

    # ------------------------------------------------- row 42: wedding & RSVP
    def test_row42_wedding(self):
        u = self.user("Nadia Rahman")
        ev = self.item(u, "wedding/event", title="Nadia & Arif", event_date="2027-01-15",
                       venue="Bashundhara Convention Hall", budget_total=150000000)
        answers = ["yes", "no", "maybe", "", "yes"]
        guests = []
        for i in range(24):
            guests.append(self.item(u, "wedding/guests", name="Guest %02d" % i,
                                    phone="0171800%04d" % i, rsvp=answers[i % 5],
                                    plus_ones=i % 3, side="bride" if i % 2 else "groom"))
        for i in range(8):
            self.item(u, "wedding/budget", item="Item %d" % i, category="food",
                      estimate=(i + 1) * 1000000, paid=i * 500000)
            self.item(u, "wedding/tasks", title="Task %d" % i, due="2027-01-%02d" % (i + 1),
                      done=bool(i % 2))
        for i in range(3):
            self.item(u, "wedding/schedule", title="Programme %d" % i, date="2027-01-1%d" % i,
                      time="1%d:30" % i, place="Hall %d" % i)
            self.item(u, "wedding/vendors", name="Vendor %d" % i, service="decor",
                      phone="0181100%04d" % i, quote=2000000, paid=1000000)
            self.item(u, "wedding/gifts", giver="Giver %d" % i, gift="Watch", amount=500000,
                      occasion="holud", thanked=bool(i % 2))
        c = self.api(u)
        for col in ("event", "guests", "budget", "tasks", "schedule", "vendors", "gifts"):
            self.call("list_" + col, c, "GET", V + "/wedding/%s/" % col)
        self.call("share_guest", c, "POST", V + "/life/share", {"kind": "guest", "id": guests[0].id})
        self.call("share_event", c, "POST", V + "/life/share", {"kind": "event", "id": ev.id})
        web = Client()
        gtok = LS.make_token(u.id, "guest", guests[3].id, 0)
        etok = LS.make_token(u.id, "event", ev.id, 0)
        self.call("rsvp_page_bn", web, "GET", "/rsvp/%s" % gtok)
        self.tick()
        self.call("rsvp_post", web, "POST", "/rsvp/%s" % gtok,
                  {"answer": "yes", "plus_ones": "2"}, fmt="form")
        self.call("event_page_bn", web, "GET", "/p/%s" % etok)
        self.call("event_page_en", web, "GET", "/p/%s?lang=en" % etok)
        self.bench("row42_wedding", "list_guests", c, V + "/wedding/guests/")
        g3 = PaCollectionItem.objects.get(pk=guests[3].id)
        self.finish("row42_wedding", side={"guest3": g3.data})

    # ------------------------------------------------------- row 43: ride & food
    def test_row43_food(self):
        u = self.user("Rafi Hasan")
        for i in range(30):
            self.item(u, "food/orders", date="2026-12-%02d" % (1 + i % 23),
                      provider="foodpanda" if i % 2 else "pathao_food",
                      what="Biriyani %d" % i, amount=25000 + i * 1000)
        self.call("list_food_orders", self.api(u), "GET", V + "/food/orders/")
        self.call("list_food_orders_en", self.api(u, "en"), "GET", V + "/food/orders/")
        self.bench("row43_food", "list_food_orders", self.api(u), V + "/food/orders/")
        self.finish("row43_food")

    # ------------------------------------------------------- row 44: farmer mode
    def test_row44_farmer(self):
        u = self.user("Karim Mia")
        for i in range(20):
            self.item(u, "farmer/records", name="Plot %d" % i, crop="boro",
                      planted="2026-11-%02d" % (1 + i), harvest="2027-04-%02d" % (1 + i),
                      cost=1200000 + i, income=1850000 + i)
            self.item(u, "farmer/livestock", kind="cow", name="Cow %d" % i, count=1 + i % 3,
                      age_months=7 + i, vaccinated=bool(i % 2))
        c = self.api(u)
        self.call("list_records", c, "GET", V + "/farmer/records/")
        self.call("list_livestock", c, "GET", V + "/farmer/livestock/")
        self.bench("row44_farmer", "list_records", c, V + "/farmer/records/")
        self.finish("row44_farmer")

    # ------------------------------------------ row 49: safety plans + guardians
    def _pair(self, a, b, rel_ab, rel_ba):
        CircleMember.objects.create(user=a, peer_user=b, name=b.name, state="accepted",
                                    relation=rel_ab)
        CircleMember.objects.create(user=b, peer_user=a, name=a.name, state="accepted",
                                    relation=rel_ba, direction="incoming")

    def test_row49_guardians(self):
        mom = self.user("Mom Ayesha")
        dad = self.user("Dad Kamal")
        rina = self.user("Rina")
        tomal = self.user("Tomal")
        uncle = self.user("Uncle Rafiq")
        aunt = self.user("Aunt Shila")
        self._pair(mom, rina, "child", "mother")
        self._pair(mom, tomal, "child", "mother")
        self._pair(mom, aunt, "sister", "sister")
        SchoolPlan.objects.create(owner=mom, child_user=rina, child_name="Rina",
                                  watcher_ids=[aunt.id], accepted_at=T0 - timedelta(days=9))
        KidsWatch.objects.create(owner=mom, child_user=rina, child_name="Rina",
                                 imei="8800000452", state="paired", guardian_ids=[aunt.id])
        KidsWatch.objects.create(owner=mom, child_user=tomal, child_name="Tomal",
                                 imei="8800000453", state="paired", guardian_ids=[])
        exp = T0 + timedelta(days=2)
        GuardianLink.objects.create(child=rina, invited_by=mom, guardian=dad, code="SPD4252A",
                                    state="approved", expires_at=exp, decided_by=mom,
                                    requested_at=T0 - timedelta(days=3),
                                    approved_at=T0 - timedelta(days=2))
        GuardianLink.objects.create(child=tomal, invited_by=mom, guardian=dad, code="SPD4252B",
                                    state="approved", expires_at=exp, decided_by=mom,
                                    requested_at=T0 - timedelta(days=3),
                                    approved_at=T0 - timedelta(days=2))
        GuardianLink.objects.create(child=rina, invited_by=mom, guardian=uncle, code="SPD4252C",
                                    state="pending", expires_at=exp,
                                    requested_at=T0 - timedelta(hours=5))
        GuardianLink.objects.create(child=tomal, invited_by=mom, code="SPD4252D",
                                    state="invited", expires_at=exp)
        GuardianLink.objects.create(child=tomal, invited_by=mom, code="SPD4252E",
                                    state="invited", expires_at=T0 - timedelta(hours=1))
        # Safety plans ON (as in production); the flag rows warm in the
        # process cache like on the live server
        FeatureFlag.objects.update_or_create(key="safe_plans", defaults={
            "enabled_all": True, "enabled_play": True, "rollout_pct": 100})
        FF.invalidate()
        self.addCleanup(FF.invalidate)
        FF.rows()
        for who, u in (("mom", mom), ("dad", dad)):
            c = self.api(u, "en")
            self.call("safe_plans_" + who, c, "GET", V + "/safe-plans")
            self.call("links_%s_1" % who, c, "GET", V + "/guardians/links")
            self.call("links_%s_2" % who, c, "GET", V + "/guardians/links")
            self.call("children_" + who, c, "GET", V + "/guardians/children")
        self.call("safe_plans_mom_bn", self.api(mom), "GET", V + "/safe-plans")
        self.call("mine_rina", self.api(rina, "en"), "GET", V + "/guardians/mine")
        self.call("mine_tomal", self.api(tomal), "GET", V + "/guardians/mine")
        for who, u in (("mom", mom), ("dad", dad)):
            c = self.api(u, "en")
            self.bench("row49_guardians", "safe_plans_" + who, c, V + "/safe-plans")
            self.bench("row49_guardians", "links_" + who, c, V + "/guardians/links")
            self.bench("row49_guardians", "children_" + who, c, V + "/guardians/children")
        self.bench("row49_guardians", "mine_rina", self.api(rina, "en"), V + "/guardians/mine")
        side = {"links": list(GuardianLink.objects.order_by("code").values_list("code", "state"))}
        self.finish("row49_guardians", side=side)

    # ---------------------------------- row 50: linked devices + encrypted backup
    def test_row50_devices(self):
        u = self.user("Sumi Akter")
        for i, (dev, plat, role) in enumerate((("phone-main-0001", "android", "primary"),
                                               ("tab-0002", "android", "linked"),
                                               ("old-0003", "android", "linked"),
                                               ("web-0004", "web", "linked"))):
            self.tick()
            LinkedDevice.objects.create(user=u, device_id=dev, platform=plat, role=role,
                                        name="Device %d" % i,
                                        last_active=T0 - timedelta(hours=i + 1))
        for i in range(3):
            DeviceSession.objects.create(user=u, key_hash="a%063d" % i, device_id="phone-main-0001",
                                         device_name="Main", platform="android",
                                         created_at=T0 - timedelta(days=10 + i),
                                         last_seen_at=T0 - timedelta(minutes=5 + i))
        DeviceSession.objects.create(user=u, key_hash="b%063d" % 1, device_id="tab-0002",
                                     device_name="Tab", platform="android",
                                     created_at=T0 - timedelta(days=4),
                                     last_seen_at=T0 - timedelta(hours=2))
        for i in range(2):   # every session of this phone was signed out elsewhere
            DeviceSession.objects.create(user=u, key_hash="c%063d" % i, device_id="old-0003",
                                         device_name="Old", platform="android",
                                         created_at=T0 - timedelta(days=30),
                                         last_seen_at=T0 - timedelta(days=3 + i),
                                         revoked_at=T0 - timedelta(days=1),
                                         revoke_reason="signed_out_remote")
        E2KeyBackup.objects.create(user=u, salt="c2FsdA==", kdf={"alg": "scrypt", "n": 32768,
                                                                 "r": 8, "p": 1},
                                   auth_hash="h" * 64, blob="YmxvYg==", nonce="bm9uY2U=",
                                   key_ids=["k1"], current_key_id="k1")
        c = self.api(u, "en")
        for k in ("1", "2"):
            r = APIClient()
            r.force_authenticate(u)
            r.credentials(HTTP_ACCEPT_LANGUAGE="bn", HTTP_X_DEVICE_ID="phone-main-0001")
            self.call("linked_devices_" + k, r, "GET", V + "/messenger/linked-devices")
        self.bench("row50_devices", "linked_devices", r, V + "/messenger/linked-devices")
        self.call("link_status", c, "GET", V + "/e2/link/status")
        self.call("e2_backup", c, "GET", V + "/e2/backup")
        side = {"linked": list(LinkedDevice.objects.filter(user=u).order_by("device_id")
                               .values_list("device_id", "revoked"))}
        self.finish("row50_devices", side=side)

    # ------------------------------------------- row 52: account recovery pages
    def test_row52_recovery(self):
        u = self.user("Tania Islam", email="tania@example.com")
        fam = self.user("Brother Sohel")
        other = self.user("Other Owner")
        EmailVerification.objects.create(user=u, email="tania@example.com",
                                         verified_at=T0 - timedelta(days=20))
        AccountSecurityState.objects.create(user=u, email_nudge_count=1,
                                            email_nudge_last_at=T0 - timedelta(days=9),
                                            last_email_change_at=T0 - timedelta(hours=3))
        sessions = []
        for i in range(4):
            sessions.append(DeviceSession.objects.create(
                user=u, key_hash="d%063d" % i, device_id="dev-%d" % i,
                device_name="Phone %d" % i, platform="android", app_version="1.0.%d" % i,
                created_at=T0 - timedelta(days=5 + i), last_seen_at=T0 - timedelta(hours=i)))
        tok = Token.objects.create(user=u)
        Token.objects.filter(pk=tok.pk).update(created=T0 - timedelta(days=60))
        RecoveryRequest.objects.create(user=u, ref="SPDREF1", secret_hash="0" * 64,
                                       account_phone=u.phone, contact_phone="01811223344",
                                       typed_name="Tania", score=70, state="pending",
                                       hold_until=T0 + timedelta(hours=48),
                                       created_at=T0 - timedelta(hours=1))
        RecoveryRequest.objects.create(user=other, ref="SPDREF2",
                                       secret_hash=hashlib.sha256(b"s3cret-ref2").hexdigest(),
                                       account_phone=other.phone, contact_phone="01811223355",
                                       typed_name="Other", score=40, family_user=fam,
                                       family_state="pending", state="pending",
                                       hold_until=T0 + timedelta(hours=72),
                                       created_at=T0 - timedelta(hours=2))
        for lang in ("bn", "en"):
            self.call("security_" + lang, self.api(u, lang, auth=sessions[0]), "GET",
                      V + "/account/security")
        self.call("security_family", self.api(fam, "en"), "GET", V + "/account/security")
        anon = self.api(None, "en")
        self.call("options_known", anon, "POST", V + "/auth/recovery/options", {"phone": u.phone})
        self.call("options_unknown", anon, "POST", V + "/auth/recovery/options",
                  {"phone": "01999999999"})
        self.call("support_status", anon, "POST", V + "/auth/recovery/support/status",
                  {"ref": "SPDREF2", "secret": "s3cret-ref2"})
        self.bench("row52_recovery", "security_bn", self.api(u, "bn", auth=sessions[0]), V + "/account/security")
        self.finish("row52_recovery")

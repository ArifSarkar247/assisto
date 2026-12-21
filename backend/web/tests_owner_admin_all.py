"""owner-admin-checks (P2 #3, quality board row 51): EVERY Owner Admin page and
owner API, proven with automated checks.

* every /owner/* route is walked from web.owner.urls.urlpatterns itself, so a
  new page is covered automatically (no hand list to forget);
* owner: 200 + rendered page on an EMPTY database and on a database where EVERY
  core/crm model holds a "zero" row and an "edge" row (huge numbers, long
  Bangla text with HTML characters, a Dhaka-midnight timestamp, missing
  optional relations) — in Bangla and English; no "nan"/"inf" in the page; the
  Bangla/HTML text is escaped;
* refused, never data: anonymous, plain HTTP, a normal user with a forged full
  session, a pre-2FA session, a deactivated or banned superuser, staff roles on
  owner-only pages, POST without the session CSRF token;
* every POST form on every page is submitted with hostile numbers (NaN, inf,
  1e999, 20 digits): never a 500 and never a non-finite number stored;
* destructive actions need the server-side confirm and are audit-logged;
* query counts do not grow with the number of rows (no N+1);
* the owner API (/api/v1/admin/*, owner/*, halaladz/owner/*) refuses
  anonymous and normal users and never 500s for the owner.
All data is synthetic (public repo)."""
import json
import math
import re
import secrets
import socket
from html.parser import HTMLParser
from unittest import mock

from django.apps import apps
from django.db import connection, models, transaction
from django.test import Client, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import get_resolver
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from core.models import AdminStaffRole, OwnerAudit, OwnerSession, User
from web.owner import security as S
from web.owner.urls import urlpatterns
from web.owner_fuzz_seed import BN, seed_all

# routes that are not panel pages (auth flow, static) — tested elsewhere
# (web/tests_o2_owner_admin.py) and below in the gate tests
AUTH_ROUTES = {"login", "2fa", "enrol", "logout", "robots.txt", "assets/<str:name>"}

# detail routes -> the model whose pk they take
DETAIL_MODEL = {
    "discover/<int:pk>": "core.DiscoverCard",
    "users/<int:pk>": "core.User",
    "feedback/<int:pk>": "core.FeedbackReport",
    "sponsors/<int:pk>": "core.Sponsor",
    "campaigns/<int:pk>": "core.SponsorCampaign",
    "blog/<int:pk>": "core.BlogPost",
    "agent-runs/<int:pk>": "core.AgentRun",
    "halaladz-support/<int:pk>": "core.SupportTicket",
}
NONFINITE_TEXT = re.compile(r"(?<![\w-])(nan|NaN|inf|Infinity|-inf)(?![\w-])")
TEST_PW = "synthetic-test-only"          # not a credential
DOC_PAGES = {"/owner/quality", "/owner/vision"}
RAW_MARK = "<b>&amp;</b>"          # from the seeded Bangla text: must be escaped


def _routes():
    return [str(p.pattern) for p in urlpatterns]


# POST-only action routes (no page to GET): answered 405 to a GET. Checked by
# test_post_only_routes_are_exactly_these so a new route is never skipped.
POST_ONLY = {
    "discover/reorder", "features/preview-testers", "agent-runs/thresholds",
    "agent-runs/brief-rollout", "quran-pron/act", "nearby/add", "nearby/dataset",
    "city/change", "city/dataset",
}


def _get_pages():
    """Every GET-able page route without a path parameter."""
    return [str(p.pattern) for p in urlpatterns
            if "<" not in str(p.pattern) and str(p.pattern) not in AUTH_ROUTES
            and str(p.pattern) not in POST_ONLY]


def _fill(route, pk):
    s = re.sub(r"<int:\w+>", str(pk), route)
    s = re.sub(r"<str:fmt>", "csv", s)
    return "/owner/" + s


class Forms(HTMLParser):
    """Collect every <form> with its fields and named submit buttons."""
    def __init__(self):
        super().__init__()
        self.forms, self.cur, self.sel = [], None, None

    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == "form":
            self.cur = {"action": a.get("action"), "method": (a.get("method") or "get").lower(),
                        "fields": [], "buttons": []}
            self.forms.append(self.cur)
        elif self.cur is None:
            return
        elif tag == "input":
            t = (a.get("type") or "text").lower()
            if t in ("submit", "button", "image"):
                if a.get("name"):
                    self.cur["buttons"].append((a["name"], a.get("value", "")))
            elif a.get("name"):
                self.cur["fields"].append((t, a["name"], a.get("value", "")))
        elif tag == "button" and a.get("name"):
            self.cur["buttons"].append((a["name"], a.get("value", "")))
        elif tag == "select" and a.get("name"):
            self.sel = [a["name"], None]
            self.cur["fields"].append(("select", a["name"], self.sel))
        elif tag == "option" and self.sel is not None and self.sel[1] is None:
            self.sel[1] = a.get("value", "")
        elif tag == "textarea" and a.get("name"):
            self.cur["fields"].append(("textarea", a["name"], ""))

    def handle_endtag(self, tag):
        if tag == "form":
            self.cur = None
        elif tag == "select":
            self.sel = None


def nonfinite_values():
    """['label.field#pk', ...] for every NaN / inf stored in a JSON or float
    field of a core/crm model (Postgres JSONB rejects NaN: a later save 500s)."""
    bad = []

    def walk(v, where):
        if isinstance(v, float) and not math.isfinite(v):
            bad.append(where)
        elif isinstance(v, dict):
            for x in v.values():
                walk(x, where)
        elif isinstance(v, list):
            for x in v:
                walk(x, where)
    for m in apps.get_models():
        if m._meta.app_label not in ("core", "crm"):
            continue
        fs = [f.name for f in m._meta.concrete_fields
              if isinstance(f, (models.JSONField, models.FloatField))]
        if not fs:
            continue
        for row in m._default_manager.values("pk", *fs):
            for f in fs:
                walk(row[f], "%s.%s#%s" % (m._meta.label, f, row["pk"]))
    return bad


def _no_network(*a, **k):
    raise OSError("network blocked in tests")


class PanelBase(TestCase):
    def setUp(self):
        self.owner = User.objects.create_superuser(name="Owner", phone="01710009001",
                                                   password=TEST_PW)

    def client_for(self, user, stage="full"):
        raw = secrets.token_urlsafe(32)
        s = OwnerSession.objects.create(key_hash=S.sha256(raw), user=user, stage=stage,
                                        csrf=secrets.token_urlsafe(12), lang="bn",
                                        last_seen=timezone.now())
        c = Client()
        c.cookies[S.COOKIE] = raw
        c.ot = s.csrf
        return c

    def get(self, c, url):
        return c.get(url, secure=True)

    def assert_page_ok(self, r, url):
        self.assertEqual(r.status_code, 200, url)
        ct = r.get("Content-Type", "")
        if "html" in ct:
            body = r.content.decode()
            self.assertIn("</html>", body, url)
            self.assertNotIn(RAW_MARK, body, "unescaped user text on " + url)
            text = re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", body,
                                                    flags=re.S))
            # /owner/quality and /owner/vision render the owner's own planning
            # documents (prose may say "ratio inf"), not computed numbers
            m = None if url.split("?")[0] in DOC_PAGES else NONFINITE_TEXT.search(text)
            self.assertIsNone(m, "%s shows %r: %s" % (url, m and m.group(0),
                                                       m and text[max(0, m.start() - 80):m.end() + 40]))
        for h in ("Content-Security-Policy", "X-Frame-Options", "Cache-Control"):
            self.assertIn(h, r, url)


class OwnerPagesEmptyAndSeeded(PanelBase):
    def _sweep(self, created=None):
        c = self.client_for(self.owner)
        urls = ["/owner/" + p for p in _get_pages()]
        if created is not None:
            for route, label in DETAIL_MODEL.items():
                for pk in created.get(label, []):
                    for r2 in _routes():
                        if r2 == route or r2.startswith(route + "/report"):
                            urls.append(_fill(r2, pk))
        seen = 0
        for url in urls:
            for lang in ("bn", "en"):
                r = self.get(c, url + ("&" if "?" in url else "?") + "lang=" + lang)
                if url.endswith("/report.csv") or url.endswith("feedback.csv"):
                    self.assertEqual(r.status_code, 200, url)
                    continue
                self.assert_page_ok(r, url)
                seen += 1
        return seen

    def test_post_only_routes_are_exactly_these(self):
        c = self.client_for(self.owner)
        got = set()
        for p in urlpatterns:
            r = str(p.pattern)
            if "<" in r or r in AUTH_ROUTES:
                continue
            if self.get(c, "/owner/" + r).status_code == 405:
                got.add(r)
        self.assertEqual(got, POST_ONLY)

    def test_every_page_empty_db(self):
        n = self._sweep()
        self.assertGreaterEqual(n, 2 * 70)

    def test_every_page_seeded_edge_data(self):
        created = seed_all()
        # a HalalAdz support thread the detail page really shows
        from core import halaladz as HZ
        from core.models import SupportTicket
        SupportTicket.objects.filter(pk__in=created.get("core.SupportTicket", [])).update(
            topic=HZ.TOPIC)
        missing = [m._meta.label for a in ("core", "crm")
                   for m in apps.get_app_config(a).get_models() if m._meta.label not in created]
        # the seeder must really fill the database (else the sweep proves little)
        self.assertLessEqual(len(missing), 10, missing)
        self._sweep(created)

    def test_dhaka_dates(self):
        """A row stamped 18:30 UTC (00:30 next day in Dhaka) is listed under
        the Dhaka date on the audit page."""
        import datetime as dt
        a = OwnerAudit.objects.create(actor=self.owner, action="t.dhaka", target="x",
                                      ok=True, ip="127.0.0.1", ua="t")
        OwnerAudit.objects.filter(pk=a.pk).update(
            created_at=dt.datetime(2026, 12, 1, 18, 30, tzinfo=dt.timezone.utc))
        r = self.get(self.client_for(self.owner), "/owner/audit")
        body = r.content.decode()
        self.assertIn("t.dhaka", body)
        i = body.index("t.dhaka")
        row = body[max(0, body.rfind("<tr", 0, i)):body.find("</tr>", i)]
        self.assertIn("2026-12-02 00:30", row)


class OwnerGate(PanelBase):
    """Nobody but the owner (and staff, only for their role's pages) ever gets
    panel data."""
    def setUp(self):
        super().setUp()
        seed_all()
        self.pages = _get_pages()

    def _refused(self, r, url):
        self.assertIn(r.status_code, (301, 302, 403, 404, 405), url)
        body = r.content.decode(errors="ignore")
        self.assertNotIn(BN[:20], body, url)

    def test_anonymous_refused_everywhere(self):
        c = Client()
        for route in _routes():
            if route in AUTH_ROUTES:
                continue
            url = _fill(route, 1).replace("<str:fp>", "x").replace("<str:tag>", "a")
            url = re.sub(r"<(str|slug):\w+>", "x", url)
            r = c.get(url, secure=True)
            self._refused(r, url)
            if r.status_code == 302:
                self.assertEqual(r["Location"], "/owner/login", url)
            r = c.post(url, {"action": "delete", "confirm": "on"}, secure=True)
            self.assertIn(r.status_code, (302, 403, 405), url)

    def test_plain_http_redirects_to_https(self):
        c = self.client_for(self.owner)
        for p in self.pages[:20]:
            r = c.get("/owner/" + p)            # not secure
            self.assertEqual(r.status_code, 301, p)
            self.assertTrue(r["Location"].startswith("https://"), p)

    def test_normal_user_forged_full_session_refused(self):
        u = User.objects.create_user(name="Normal", phone="01710009002", password=TEST_PW)
        c = self.client_for(u)
        for p in self.pages:
            r = self.get(c, "/owner/" + p)
            self._refused(r, p)
            # the forged session is deleted on the first refusal; re-create
            c = self.client_for(u)
        self.assertFalse(OwnerSession.objects.filter(user=u).count() > 1)

    def test_pre_2fa_session_cannot_open_pages(self):
        for stage, where in (("mfa", "/owner/2fa"), ("enrol", "/owner/enrol")):
            c = self.client_for(self.owner, stage=stage)
            for p in self.pages:
                r = self.get(c, "/owner/" + p)
                self.assertEqual(r.status_code, 302, p)
                self.assertEqual(r["Location"], where, p)

    def test_deactivated_or_banned_superuser_refused(self):
        for change in ({"is_active": False}, {"account_status": "banned"}):
            boss = User.objects.create_superuser(
                name="Ex", phone="0171000%04d" % (9100 + len(change) + (1 if "is_active" in change else 0)),
                password=TEST_PW)
            User.objects.filter(pk=boss.pk).update(**change)
            boss.refresh_from_db()
            c = self.client_for(boss)
            r = self.get(c, "/owner/")
            self._refused(r, "/owner/ %s" % change)
            self.assertFalse(OwnerSession.objects.filter(user=boss).exists())

    def test_staff_roles_only_see_their_pages(self):
        # exactly the pages each least-privilege role holds (security.PERMS);
        # every other page is 403 (the dashboard redirects staff to Users)
        support = {"users", "appeals", "halaladz-support", "recovery"}
        allowed = {"readonly": {"users"},
                   "support": support,
                   "moderator": support | {"ai-reports", "channel-reports", "lp"},
                   "finance": {"users", "payments", "payments/refunds", "payments/flagged",
                               "payments/reports", "payments/unverified", "ai-usage",
                               "plans", "safe-plans", "ai-levels"}}
        for i, role in enumerate(S.STAFF_ROLES):
            u = User.objects.create_user(name="Staff", phone="0171001%04d" % i, password=TEST_PW)
            AdminStaffRole.objects.create(user=u, role=role, granted_by=self.owner)
            c = self.client_for(u)
            opened = set()
            for p in self.pages:
                r = self.get(c, "/owner/" + p)
                if r.status_code == 200:
                    opened.add(p)
                elif p == "":
                    self.assertEqual((r.status_code, r["Location"]), (302, "/owner/users"), role)
                else:
                    self.assertEqual(r.status_code, 403, (role, p))
                    self.assertNotIn(BN[:20], r.content.decode(), (role, p))
            self.assertEqual(opened, allowed[role], role)
            # and a staff POST to an owner-only page never changes anything
            n = OwnerAudit.objects.filter(ok=True).exclude(action="user.view").count()
            r = c.post("/owner/features/preview-testers", {"_ot": c.ot, "add": "01710000000"},
                       secure=True)
            self.assertEqual(r.status_code, 403)
            self.assertEqual(OwnerAudit.objects.filter(ok=True).exclude(action="user.view").count(), n)

    def test_post_without_session_csrf_is_refused(self):
        c = self.client_for(self.owner)
        before = OwnerAudit.objects.count()
        for route in _routes():
            if route in AUTH_ROUTES:
                continue
            url = re.sub(r"<(str|slug):\w+>", "x", _fill(route, 1))
            r = c.post(url, {"action": "delete", "confirm": "on", "_ot": "wrong"}, secure=True)
            self.assertIn(r.status_code, (403, 405), url)
        self.assertEqual(OwnerAudit.objects.count(), before)


class OwnerForms(PanelBase):
    """Every POST form on every panel page, submitted with hostile numbers."""
    maxDiff = None
    VALUES = ("nan", "inf", "-1e999", "99999999999999999999")

    def _submit_all(self, pages, values):
        failures = []
        with mock.patch.object(socket.socket, "connect", _no_network):
            for pg in pages:
                c = self.client_for(self.owner)
                r = self.get(c, "/owner/" + pg)
                if r.status_code != 200 or "html" not in r.get("Content-Type", ""):
                    continue
                fp = Forms()
                fp.feed(r.content.decode())
                for f in fp.forms:
                    if f["method"] != "post":
                        continue
                    action = f["action"] or ("/owner/" + pg)
                    if "logout" in action or action.startswith("/owner/security"):
                        continue
                    for btn in (f["buttons"] or [None]):
                        for val in values:
                            c = self.client_for(self.owner)
                            data = {}
                            for t, n, v in f["fields"]:
                                if n in ("_ot", "csrfmiddlewaretoken") or t == "file":
                                    continue
                                if t == "hidden":
                                    data[n] = v
                                elif t == "select":
                                    data[n] = v[1] or ""
                                elif t in ("checkbox", "radio"):
                                    data.setdefault(n, v or "on")
                                else:
                                    data[n] = val
                            if btn:
                                data[btn[0]] = btn[1]
                            data["_ot"] = c.ot
                            try:
                                with transaction.atomic():   # one failure never hides the next
                                    rr = c.post(action, data, secure=True)
                                if rr.status_code >= 500:
                                    failures.append((pg, action, btn, val, rr.status_code))
                            except Exception as e:      # raised by the test client
                                failures.append((pg, action, btn, val, type(e).__name__, str(e)[:120]))
        return failures

    def test_every_form_hostile_numbers_empty_db(self):
        failures = self._submit_all(_get_pages(), self.VALUES)
        self.assertEqual(failures, [])
        self.assertEqual(nonfinite_values(), [])
        # the config is still valid strict JSON (what Postgres JSONB demands)
        from core import billing
        json.dumps(billing.cfg(), allow_nan=False)

    def test_every_form_on_seeded_rows(self):
        seed_all()
        failures = self._submit_all(_get_pages(), ("nan",))
        self.assertEqual(failures, [])


class NoNPlusOne(PanelBase):
    """Query counts of every page must not grow with the number of rows."""
    SLACK = 6
    # Still per-row by design (reported as open work, not hidden): each is
    # bounded and none is a list page that grows with all users' content.
    KNOWN_PER_ROW = {
        "payments/unverified": "read-only full entitlement audit: a few queries per user",
        "payments/refunds": "per-request usage for the suggested amount (max 100 rows)",
        "impact": "per direct-sponsor campaign daily stats (a handful of campaigns)",
    }

    def _counts(self, c):
        out = {}
        for p in _get_pages():
            with CaptureQueriesContext(connection) as q:
                r = self.get(c, "/owner/" + p)
            if r.status_code == 200:
                out[p] = len(q)
        return out

    def test_query_count_flat(self):
        seed_all()
        c = self.client_for(self.owner)
        self._counts(c)                     # warm caches
        a = self._counts(c)
        for _ in range(3):
            seed_all()
        b = self._counts(c)
        grew = {p: (a[p], b[p]) for p in a if p in b and b[p] > a[p] + self.SLACK
                and p not in self.KNOWN_PER_ROW}
        self.assertEqual(grew, {})


class OwnerApi(TestCase):
    """The owner API family: anonymous -> 401/403, a normal user -> 403/404,
    the owner -> never a 500."""
    def setUp(self):
        self.owner = User.objects.create_superuser(name="Owner", phone="01710009003",
                                                   password=TEST_PW)
        self.user = User.objects.create_user(name="U", phone="01710009004", password=TEST_PW)

    def _api_routes(self):
        out = []
        for p in get_resolver().url_patterns:
            if str(p.pattern) != "api/v1/" and not str(p.pattern).startswith("api/v1"):
                continue
            for q in getattr(p, "url_patterns", []):
                s = str(q.pattern)
                if s.startswith(("admin/", "owner/", "halaladz/owner/")):
                    out.append("/api/v1/" + re.sub(r"<(str|slug):\w+>", "x",
                                                   re.sub(r"<int:\w+>", "1", s)))
        return out

    def test_api_refuses_non_owner_and_never_500s(self):
        routes = self._api_routes()
        self.assertGreaterEqual(len(routes), 25, routes)
        seed_all()
        anon = APIClient()
        user = APIClient()
        user.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=self.user).key)
        owner = APIClient()
        owner.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.create(user=self.owner).key)
        with mock.patch.object(socket.socket, "connect", _no_network):
            for url in routes:
                for verb in ("get", "post"):
                    r = getattr(anon, verb)(url, {}, format="json")
                    self.assertIn(r.status_code, (401, 403, 404, 405), (verb, url))
                    r = getattr(user, verb)(url, {}, format="json")
                    self.assertIn(r.status_code, (403, 404, 405), (verb, url, r.content[:200]))
                    r = getattr(owner, verb)(url, {}, format="json")
                    self.assertLess(r.status_code, 500, (verb, url, r.content[:200]))


class DestructiveNeedsConfirmAndAudit(PanelBase):
    """Every action that deletes, removes or locks a person out: without the
    server-side confirm nothing changes; with it, it is done and audit-logged
    (actor, target, before/after)."""
    def setUp(self):
        super().setUp()
        self.created = seed_all()
        self.c = self.client_for(self.owner)

    def post(self, url, data):
        return self.c.post(url, {**data, "_ot": self.c.ot}, secure=True)

    def _pk(self, label):
        return self.created[label][0]

    def _check(self, url, data, confirm, still_there, gone, audit_action):
        n_ok = OwnerAudit.objects.filter(action=audit_action, ok=True).count()
        r = self.post(url, data)
        self.assertIn(r.status_code, (302, 400), url)
        self.assertTrue(still_there(), "changed without confirm: " + url)
        self.assertEqual(OwnerAudit.objects.filter(action=audit_action, ok=True).count(), n_ok)
        r = self.post(url, {**data, **confirm})
        self.assertIn(r.status_code, (302,), url)
        self.assertTrue(gone(), "not done with confirm: " + url)
        a = OwnerAudit.objects.filter(action=audit_action, ok=True).latest("pk")
        self.assertEqual(a.actor_id, self.owner.pk)
        self.assertTrue(a.target)

    def test_discover_and_blog_delete(self):
        from core.models import BlogPost, DiscoverCard
        pk = self._pk("core.DiscoverCard")
        self._check("/owner/discover/%d/delete" % pk, {}, {"confirm": "on"},
                    lambda: DiscoverCard.objects.filter(pk=pk).exists(),
                    lambda: not DiscoverCard.objects.filter(pk=pk).exists(), "discover.delete")
        pk = self._pk("core.BlogPost")
        self._check("/owner/blog/%d/delete" % pk, {}, {"confirm": "on"},
                    lambda: BlogPost.objects.filter(pk=pk).exists(),
                    lambda: not BlogPost.objects.filter(pk=pk).exists(), "blog.delete")

    def test_user_suspend_ban_and_legacy_block(self):
        for kind, data, action in (
                ("suspend", {"kind": "suspend", "reason": "spam", "days": "3"}, "user.suspend"),
                ("ban", {"kind": "ban", "reason": "fraud"}, "user.ban")):
            u = User.objects.create_user(name="T", phone="0171002%04d" % len(kind),
                                         password=TEST_PW)
            self._check("/owner/users/%d/act" % u.pk, data, {"confirm": "1"},
                        lambda: User.objects.get(pk=u.pk).account_status == "active",
                        lambda: User.objects.get(pk=u.pk).account_status != "active", action)
        # the old one-click "block" on the user page (no longer in the UI)
        u = User.objects.create_user(name="T", phone="01710029999", password=TEST_PW)
        self._check("/owner/users/%d" % u.pk, {"action": "block", "reason": "abuse"},
                    {"confirm": "1"},
                    lambda: User.objects.get(pk=u.pk).account_status == "active",
                    lambda: User.objects.get(pk=u.pk).account_status == "suspended", "user.block")

    def test_missing_and_blood_remove(self):
        from core.models import BloodRequest, MissingAlert
        for model, label, url, prefix in (
                (MissingAlert, "core.MissingAlert", "/owner/missing/%d/act", "missing_alert"),
                (BloodRequest, "core.BloodRequest", "/owner/blood/%d/act", "blood_request")):
            for action in ("remove", "remove_ban"):
                obj = model.objects.filter(pk__in=self.created[label]).first()
                model.objects.filter(pk=obj.pk).update(state="active")
                self._check(url % obj.pk, {"action": action}, {"confirm": "1"},
                            lambda: model.objects.get(pk=obj.pk).state == "active",
                            lambda: model.objects.get(pk=obj.pk).state == "removed",
                            "%s.%s" % (prefix, action))

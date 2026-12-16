"""e2e-51-38 (board rows 51 Owner Admin + 38 home Today feed): server-side
proof that goes with the emulator group start+adminfeed.

SECURITY: every owner / admin API refuses a normal signed-in user and an
anonymous caller (walked from the URL table, so a new admin route is covered
the day it is added)."""
import re

from django.test import TestCase
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from core.models import User

PW = "pw-user-123"
ADMINISH = re.compile(r"(^|/)(admin|owner)(/|$)|^analytics/dashboard$")


def _walk(patterns, prefix=""):
    for p in patterns:
        if isinstance(p, URLResolver):
            yield from _walk(p.url_patterns, prefix + str(p.pattern))
        elif isinstance(p, URLPattern):
            yield prefix + str(p.pattern)


def _fill(route):
    route = route.lstrip("^").rstrip("$")
    route = re.sub(r"<int:[^>]+>", "1", route)
    route = re.sub(r"<(?:str|slug|path|uuid):[^>]+>|<[^:>]+>", "x", route)
    return "/" + route


def admin_api_paths():
    out = []
    for r in _walk(get_resolver().url_patterns):
        if not r.startswith("api/v1/"):
            continue
        rest = r[len("api/v1/"):]
        if rest.startswith("ci-e2e/"):
            continue
        if ADMINISH.search(rest):
            out.append(_fill(r))
    return sorted(set(out))


class AdminApisRefuseNormalUsers(TestCase):
    def setUp(self):
        self.u = User.objects.create_user(name="Rahim", phone="01710009911", password=PW)
        self.c = APIClient()
        self.c.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.get_or_create(user=self.u)[0].key)

    def test_route_list_is_not_empty(self):
        paths = admin_api_paths()
        self.assertGreater(len(paths), 25, paths)
        for must in ("/api/v1/admin/flags", "/api/v1/admin/users", "/api/v1/admin/pnl",
                     "/api/v1/analytics/dashboard", "/api/v1/admin/integrations"):
            self.assertIn(must, paths)

    def test_every_admin_api_refuses_a_normal_user_and_anonymous(self):
        bad = []
        anon = APIClient()
        for p in admin_api_paths():
            for who, cl in (("user", self.c), ("anon", anon)):
                for m in ("get", "post", "patch", "delete"):
                    r = getattr(cl, m)(p, {}, format="json") if m != "get" else cl.get(p)
                    if r.status_code < 400 or r.status_code >= 500:
                        bad.append("%s %s %s -> %s" % (who, m.upper(), p, r.status_code))
        self.assertEqual(bad, [], "\n".join(bad))


class OwnerPnlWithCostButNoRevenue(TestCase):
    """Found by af5 (run 49726671090): the owner's P&L screen said "could not
    load" — /admin/pnl 500'd (profit guard ratio = inf is not JSON) on any
    day with AI cost and no revenue in the last 7 days (the launch weeks)."""

    def test_pnl_answers_with_a_json_safe_ratio(self):
        from core import billing
        owner = User.objects.create_superuser(name="Owner", phone="01710009912", password=PW)
        billing.record_cost("ai", 12.5)
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION="Token " + Token.objects.get_or_create(user=owner)[0].key)
        r = c.get("/api/v1/admin/pnl?days=30")
        self.assertEqual(r.status_code, 200, r.content[:300])
        g = r.json()["guard"]
        self.assertIsNone(g["ratio"])          # "no revenue yet", not infinity
        self.assertGreater(g["cost7d"], 0)
        self.assertEqual(g["state"], "ok")

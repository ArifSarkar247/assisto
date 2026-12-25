"""ai-price-audit (25 Dec): every credit-charging AI feature against the
owner's 40 % worst-case profit rule, on the router's REAL model table.

* the inventory covers every file with a paid tier-path ai.generate call
  (a new paid feature cannot skip the audit)
* each feature's worst case is computed on the models the router may really
  pick (core.ai_router.cfg(): the slot models, prices and effort), every
  provider of the class, thinking headroom included
* no feature outside KNOWN_GAPS (the owner's pending money decisions,
  owner_actions/AI_PRICE_AUDIT_BN.md) is below 40 % — the bar is never
  loosened; a router or price change that breaks a passing feature fails here
* a dearer router model flips a passing feature: the check follows the
  router, never a hard-coded cheaper model
* the owner's two options are computed (raise the price / cheaper model)

The full table is printed to the CI log (copied into the owner doc)."""
import json
import pathlib
import re
from unittest import mock

from django.test import TestCase

from core import ai_config as C
from core import ai_price_audit as A
from core import ai_router as R
from core.logic import plan_book as BOOK
from core.logic import pricing

ROOT = pathlib.Path(__file__).resolve().parent.parent
CALL = re.compile(r"\b(?:ai|AI|_ai)\.generate\(")


def _paid_tier_calls():
    """{file: [call text]} of ai.generate calls with a paying user and no
    answer level / mode (those price themselves)."""
    out = {}
    for path in (list(ROOT.glob("core/**/*.py")) + list(ROOT.glob("crm/**/*.py"))
                 + list(ROOT.glob("web/**/*.py")) + list(ROOT.glob("tracker/**/*.py"))):
        if "tests" in path.name or "migrations" in path.parts:
            continue
        src = path.read_text(encoding="utf-8")
        for m in CALL.finditer(src):
            depth, j = 0, m.end() - 1
            while j < len(src):
                depth += {"(": 1, ")": -1}.get(src[j], 0)
                if depth == 0:
                    break
                j += 1
            call = src[m.start():j + 1]
            if "feature=" not in call:
                continue
            um = re.search(r"\buser=([^,)\n]+)", call)
            if not um or um.group(1).strip() == "None":
                continue
            if re.search(r"\b(?:level|mode)=", call):
                continue            # answer levels / modes price themselves
            out.setdefault(str(path.relative_to(ROOT)), []).append(call[:80])
    return out


class InventoryTests(TestCase):
    def test_every_paid_tier_call_site_is_audited(self):
        calls = _paid_tier_calls()
        self.assertTrue(calls)
        missing = sorted(f for f in calls if f not in A.COVERED_FILES and f not in A.NOT_TIER_PATH)
        self.assertEqual(missing, [], "paid AI call sites missing from core/ai_price_audit.SITES")

    def test_every_site_has_a_real_price_and_a_real_tier(self):
        cfg = pricing.DEFAULTS()
        for s in A.SITES:
            sid, _bn, feature, tier, action, max_out, in_tok, call_site, tclass = s
            self.assertIn(tier, C.TIERS, sid)
            act = action or pricing.TIER_ACTION[tier]
            self.assertGreater(pricing.credit_cost(act, cfg), 0, (sid, act))
            self.assertGreater(max_out, 0, sid)
        ids = [s[0] for s in A.SITES]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(A.KNOWN_GAPS - set(ids) - {"contract_ai"}, set())


class FortyPercentOnTheRealRouterTests(TestCase):
    def rows(self, conf=None):
        return A.audit(conf or R.cfg())

    def test_no_feature_outside_the_owner_list_is_below_40_percent(self):
        rows = self.rows()
        print("\nAI_PRICE_AUDIT_TABLE\n" + A.table(rows))
        conf = R.cfg()
        for r in rows:
            if not r["ok"]:
                print("AI_PRICE_AUDIT_OPTIONS " + json.dumps(
                    {"id": r["id"], "credits": r["credits"], "worst_bdt": r["worst_bdt"],
                     "profit_pct": r["profit_pct"], "models": r["models"],
                     "options": A.options(r, conf)}, ensure_ascii=False))
        below = {r["id"] for r in rows if not r["ok"]}
        fixed = sorted(A.KNOWN_GAPS - below)
        if fixed:
            print("AI_PRICE_AUDIT_FIXED (remove from KNOWN_GAPS): %s" % fixed)
        self.assertEqual(sorted(below - A.KNOWN_GAPS), [],
                         "below the 40 % worst-case rule on the live router (never loosen it: "
                         "fix the price or the model, or ask the owner)")

    def test_ok_means_forty_percent(self):
        for r in self.rows():
            # ok <=> >= 40 % profit (0.1 point of rounding either side)
            if abs(r["profit_pct"] - 100 * BOOK.PROFIT_PCT) > 0.2:
                self.assertEqual(r["ok"], r["profit_pct"] >= 100 * BOOK.PROFIT_PCT, r["id"])
            # the "raise to" price really keeps 40 %
            self.assertGreaterEqual(r["needed"] * BOOK.CREDIT_AI_CAP_BDT + 1e-9, r["worst_bdt"] - 0.001,
                                    r["id"])

    def test_routes_follow_the_router_table_not_a_hardcoded_model(self):
        conf = R.cfg()
        klass, models = A.route("chat", "cheap", conf)
        self.assertEqual(klass, "main")              # cheap-tier chat is MAIN class
        self.assertEqual(models[0][1], conf["models"]["anthropic_medium"])
        klass, models = A.route("bill_guide", "cheap", conf)
        self.assertEqual(klass, "cheap")
        self.assertIn(conf["models"]["anthropic_cheap"], [m for _, m, _ in models])

    def test_a_dearer_router_model_breaks_a_passing_feature(self):
        conf = R.cfg()
        base = {r["id"]: r for r in self.rows(conf)}
        self.assertTrue(base["bill_guide"]["ok"])
        dear = dict(conf)
        dear["models"] = dict(conf["models"], anthropic_cheap="claude-future-ultra")
        dear["prices"] = dict(conf.get("prices") or {}, **{"claude-future-ultra": {
            "in": 40.0, "out": 200.0, "cache_read": 4.0, "cache_write": 50.0}})
        after = {r["id"]: r for r in self.rows(dear)}
        self.assertFalse(after["bill_guide"]["ok"])
        self.assertEqual(after["bill_guide"]["worst_model"], "claude-future-ultra")
        # an unknown model is priced at the dearest row, never free
        unk = dict(conf, models=dict(conf["models"], anthropic_cheap="claude-unpriced-x"))
        row = {r["id"]: r for r in self.rows(unk)}["bill_guide"]
        cost = [m for m in row["models"] if m["model"] == "claude-unpriced-x"][0]["cost_usd"]
        self.assertGreater(cost, 0)

    def test_options_for_a_gap(self):
        conf = R.cfg()
        rows = {r["id"]: r for r in self.rows(conf)}
        for sid in sorted(A.KNOWN_GAPS & set(rows)):
            o = A.options(rows[sid], conf)
            self.assertGreaterEqual(o["raise_to"], rows[sid]["credits"])
            for m in ("claude-sonnet-5-5", "claude-haiku-5-5"):
                if m in o:                     # only cheaper models are offered
                    self.assertLessEqual(o[m]["needed"], o["raise_to"], (sid, m))
        o = A.options(rows["chat_cheap"], conf)     # Opus slot: both cheaper ones offered
        self.assertIn("claude-sonnet-5-5", o)
        self.assertIn("claude-haiku-5-5", o)

    def test_management_command_prints_the_table(self):
        from io import StringIO

        from django.core.management import call_command
        out = StringIO()
        with mock.patch("core.ai.generate", side_effect=AssertionError("no AI call")):
            call_command("ai_price_audit", stdout=out)
        self.assertIn("| id |", out.getvalue())
        self.assertIn("below 40 %", out.getvalue())

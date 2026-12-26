"""router-5-6 (owner orders 033 / 034, 26 Dec): Claude Sonnet 5.6 / Opus 5.6
accepted by the router, priced, thinking-aware audit + cut-off risk, and the
owner-run sample command that never spends without the owner's yes.

* the new ids are accepted in the slot lists, priced from DEFAULT_PRICES
  (Sonnet 5.6 cache read $0.10, Opus 5.6 $0.20), and NO live slot / default
  model changed
* 5.6 requests always send adaptive thinking (never disabled, also when a
  mode asks for thinking off) and an explicit low / medium effort
* ai_price_audit uses the 5.6 prices when a slot holds a 5.6 model; the worst
  case bills the whole ceiling (thinking + answer) at the output price
* cut-off table: room at 30 / 50 / 70 % thinking, a max_tokens proposal that
  keeps the typical answer whole at 50 %
* ai_price_sample: dry run by default, refuses in tests / CI / without
  --confirm-spend / without a terminal, plan within the hard $1 cap, never
  in any cron file, no API client is ever created here
No AI provider is called anywhere in this file."""
import pathlib
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import TestCase

from core import ai
from core import ai_config as C
from core import ai_price_audit as A
from core import ai_router as R

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
NEW = ("claude-sonnet-5-6", "claude-opus-5-6")


class AcceptedAndPricedTests(TestCase):
    def test_new_ids_accepted_in_every_anthropic_slot(self):
        for m in NEW:
            self.assertIn(m, C.ANTHROPIC_MODELS)
            self.assertIn(m, C.EFFORT_MODELS)
            self.assertEqual(C.clean_model("anthropic", m, "claude-haiku-5-5"), m)
            conf = C.normalize({"models": {"anthropic_medium": m}})
            self.assertEqual(conf["models"]["anthropic_medium"], m)

    def test_prices(self):
        s, o = C.DEFAULT_PRICES["claude-sonnet-5-6"], C.DEFAULT_PRICES["claude-opus-5-6"]
        self.assertEqual((s["in"], s["out"], s["cache_read"]), (2.0, 10.0, 0.10))
        self.assertEqual((o["in"], o["out"], o["cache_read"]), (4.0, 20.0, 0.20))
        self.assertIn("claude-sonnet-5-6", R.cfg()["prices"])
        # a saved price block from before 5.6 still gets the 5.6 rows
        conf = C.normalize({"prices": {"claude-opus-5-5": {"in": 4, "out": 20}}})
        self.assertEqual(conf["prices"]["claude-sonnet-5-6"]["cache_read"], 0.10)

    def test_no_live_slot_or_default_changed(self):
        self.assertEqual({k: v[1] for k, v in C.MODEL_SLOTS.items() if v[0] == "anthropic"}, {
            "anthropic_strong": "claude-opus-5-5", "anthropic_medium": "claude-opus-5-5",
            "anthropic_cheap": "claude-haiku-5-5"})
        models = R.cfg()["models"]
        for m in NEW:
            self.assertNotIn(m, models.values())
        from core import vision_providers as VP
        from core.logic import ai_levels as AL
        self.assertNotIn(VP.DEFAULT_MODELS["vision_claude"], NEW)
        self.assertFalse({r["model"] for r in AL.defaults()["levels"].values()} & set(NEW))
        self.assertNotIn("claude-sonnet-5-6", C.SERVER_FALLBACK_MODELS)   # not verified for 5.6


class RequestShapeTests(TestCase):
    def body(self, model, effort="low", thinking=None, hard_cap=False):
        return ai.anthropic_request(model, "s", [{"role": "user", "content": "x"}], 500, effort,
                                    thinking=thinking, hard_cap=hard_cap)

    def test_5_6_always_adaptive_thinking_and_low_or_medium_effort(self):
        for m in NEW:
            for eff, want in (("low", "low"), ("medium", "medium"), ("high", "medium"),
                              ("max", "medium"), ("bogus", "low")):
                b = self.body(m, eff)
                self.assertEqual(b["thinking"], {"type": "adaptive"}, (m, eff))
                self.assertEqual(b["output_config"], {"effort": want}, (m, eff))
                self.assertEqual(b["max_tokens"], 500 + ai._THINK_HEADROOM[want])
                self.assertFalse({"temperature", "top_p", "top_k"} & set(b))
            # a mode that asks for thinking OFF still sends adaptive on 5.6
            self.assertEqual(self.body(m, "low", thinking="off")["thinking"], {"type": "adaptive"})
            # hard cap: thinking + answer share max_tokens exactly
            self.assertEqual(self.body(m, "low", hard_cap=True)["max_tokens"], 500)

    def test_5_5_models_unchanged(self):
        self.assertEqual(self.body("claude-sonnet-5-5", "high")["output_config"], {"effort": "high"})
        self.assertEqual(self.body("claude-haiku-5-5", "low", thinking="off")["thinking"],
                         {"type": "disabled"})
        self.assertEqual(self.body("claude-sonnet-5-5", "low", thinking="off")["thinking"],
                         {"type": "between_tools"})

    def test_router_sends_5_6_when_the_owner_picks_it(self):
        conf = A.with_model(R.cfg(), "anthropic_medium", "claude-sonnet-5-6")
        seen = []

        def fake(key, model, system, prompt, max_tokens, history=None):
            seen.append(model)
            return "ঠিক আছে", 10, 5, {"model": model, "truncated": False}
        with mock.patch.object(R, "cfg", return_value=conf), \
                mock.patch("core.ai._providers", return_value=[("anthropic", "k")]), \
                mock.patch("core.ai._call_anthropic", side_effect=fake):
            ai.generate("t", tier="medium", feature="jobs.cv", user=None)
        self.assertEqual(seen, ["claude-sonnet-5-6"])


class ThinkingAwareAuditTests(TestCase):
    def test_audit_uses_5_6_prices_and_the_whole_ceiling(self):
        conf = A.with_model(R.cfg(), "anthropic_medium", "claude-sonnet-5-6")
        row = {r["id"]: r for r in A.audit(conf)}["jobs_cv"]
        self.assertEqual(row["worst_model"], "claude-sonnet-5-6")
        p = C.DEFAULT_PRICES["claude-sonnet-5-6"]
        ceil = A.ceiling("claude-sonnet-5-6", row["max_out"], "low")
        want = (row["in_tokens"] * max(p["in"], p["cache_write"]) + ceil * p["out"]) / 1e6
        self.assertAlmostEqual(row["worst_usd"], want, places=5)
        # thinking + answer fill the whole ceiling at the output price
        self.assertEqual(ceil, row["max_out"] + ai._THINK_HEADROOM["low"])

    def test_options_offer_sonnet_5_6(self):
        conf = R.cfg()
        row = {r["id"]: r for r in A.audit(conf)}["jobs_cv"]
        o = A.options(row, conf)
        self.assertIn("claude-sonnet-5-6", o)
        self.assertEqual(o["claude-sonnet-5-6"]["needed"], o["claude-sonnet-5-5"]["needed"])

    def test_cutoff_table(self):
        rows = A.cutoff_rows(R.cfg())
        print("\nAI_CUTOFF_TABLE\n" + A.cutoff_table(rows))
        ids = {r["id"] for r in rows}
        self.assertTrue({"jobs_cv", "ielts_writing", "studio", "crm_proposal", "contract_ai",
                         "business_reply", "business_ai_reply", "circle_ask"} <= ids)
        for r in rows:
            self.assertEqual(r["model"], A.CUTOFF_MODEL.get(r["id"], "claude-sonnet-5-6"))
            self.assertGreaterEqual(r["propose_max_tokens"], r["max_out"])
            ceil50 = A.ceiling(r["model"], r["propose_max_tokens"], "low")
            self.assertGreaterEqual(ceil50 * 0.5, r["typical"] - 1, r["id"])
            self.assertEqual(r["room"][30] >= r["room"][50] >= r["room"][70], True)
            self.assertEqual(bool(r["cut_risk_at"]), r["room"][70] < r["typical"]
                             or r["room"][50] < r["typical"] or r["room"][30] < r["typical"])
            self.assertGreaterEqual(r["needed_at_proposal"], r["needed_now"])

    def test_management_command_prints_cutoff(self):
        out = StringIO()
        with mock.patch("core.ai.generate", side_effect=AssertionError("no AI call")):
            call_command("ai_price_audit", stdout=out)
        self.assertIn("Cut-off risk", out.getvalue())


class SampleCommandNeverSpendsHereTests(TestCase):
    def run_cmd(self, *args):
        out = StringIO()
        with mock.patch("core.ai._anthropic_client", side_effect=AssertionError("no client")), \
                mock.patch("core.ai.generate", side_effect=AssertionError("no AI")):
            call_command("ai_price_sample", *args, stdout=out)
        return out.getvalue()

    def test_dry_run_prints_the_plan_within_the_cap(self):
        out = self.run_cmd()
        self.assertIn("hard cap $1.00", out)
        self.assertIn("Nothing sent", out)
        from core.management.commands import ai_price_sample as S
        plan, worst = S.build_plan(R.cfg()["prices"])
        self.assertLessEqual(worst, S.HARD_CAP_USD)
        self.assertTrue(plan)
        self.assertEqual({m for _, m, *_ in plan} - {"claude-sonnet-5-6", "claude-haiku-5-5"}, set())
        self.assertEqual(round(sum(r[6] for r in plan), 6), round(worst, 6))
        for fid, (model, task, samples) in S.SAMPLES.items():
            self.assertGreaterEqual(len(samples), 10, fid)

    def test_confirm_spend_still_refused_in_tests_and_ci(self):
        out = self.run_cmd("--confirm-spend")
        self.assertIn("never in tests / CI", out)
        from core.management.commands import ai_price_sample as S
        fake_sys = mock.Mock(argv=["manage.py", "ai_price_sample"],
                             stdin=mock.Mock(isatty=mock.Mock(return_value=False)),
                             stdout=mock.Mock(isatty=mock.Mock(return_value=True)))
        with mock.patch.dict("os.environ", {"CI": "", "GITHUB_ACTIONS": "",
                                            "DJANGO_SETTINGS_MODULE": "assisto_backend.settings"}), \
                mock.patch.object(S, "settings", mock.Mock(TESTING=False)), \
                mock.patch.object(S, "sys", fake_sys):
            self.assertIn("dry run", S.refuse_reason(False))
            self.assertIn("terminal", S.refuse_reason(True))      # cron / pipe: no terminal
            fake_sys.stdin.isatty.return_value = True
            self.assertEqual(S.refuse_reason(True), "")            # only a person at a terminal

    def test_cap_cannot_be_raised_and_never_in_cron(self):
        from core.management.commands import ai_price_sample as S
        self.assertEqual(S.HARD_CAP_USD, 1.00)
        plan, worst = S.build_plan(R.cfg()["prices"], per_feature=100)
        self.assertLessEqual(worst, 1.00)
        for p in list(ROOT.glob("migration/*cron*")) + list(ROOT.glob("deploy/**/*cron*")) + \
                list(ROOT.glob("ops/**/*cron*")) + list(ROOT.glob(".github/workflows/*.yml")):
            if p.is_file():
                self.assertNotIn("ai_price_sample", p.read_text(encoding="utf-8", errors="ignore"),
                                 str(p))

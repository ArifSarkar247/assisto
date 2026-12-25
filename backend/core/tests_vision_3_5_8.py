"""vision-3-5-8 (24 Dec, owner_actions/VISION_GAP_24DEC_BN.md N-3 / N-5 / N-8).

* N-3 contract AI: price table + the 40 % profit rule for every page count,
  charged ONCE through billing, never-legal-advice line on top, Bangla /
  English by the user's language, cut answer = whole sentences + refunded +
  "Continue" from the cut point (charged once), failures refunded, no key =
  free rule scan, PDF text layer, scanned PDF = honest "OCR later", daily
  cap, flag off, nothing stored, other users never see a saved analysis.
* N-5 Ramadan 2027: owner-only official start / Eid in Owner Admin (audited,
  validated), /ramadan/times + /ramadan/month use it, safe "approximate"
  fallback when unset or a past year, seasonal prompt only from official
  dates, the evening-before push at the right DHAKA time, once, quiet hours.
* N-8 official prices: owner-only CSV paste (audited, per-line problems,
  never a scrape), GET /prices/official byte-identical without owner rows,
  merged with source + date + stale, read-only for users, the cost
  estimator's "bazar" template uses it with source + date, no N+1.

Made-up data only; the AI provider is always mocked (no real provider, no
network)."""
import io
import json
import os
import tempfile
from datetime import date, datetime, timedelta
from datetime import timezone as dt_tz
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from core import ai, billing
from core import contract_ai as C
from core import feature_flags as FF
from core import official_prices as OP
from core import ramadan_official as RO
from core import tcb_prices
from core.logic import estimate_templates as ET
from core.logic import msg_guard as MG
from core.logic import pricing
from core.models import (Device, FeatureFlag, OfficialPrice, OwnerAudit, PaCollectionItem, User,
                         WorldAdminValue)
from web.tests_o2_owner_admin import OwnerBase

V = "/api/v1"

CONTRACT_EN = (
    "RENTAL AGREEMENT between Mr. Karim (landlord) and Ms. Rina (tenant) for a flat in "
    "Mirpur, Dhaka. Monthly rent Tk 18,000. Advance Tk 54,000. This agreement shall renew "
    "automatically every year. A late fee of Tk 500 per day applies. The landlord may "
    "terminate at any time without notice to you. Governing law: Bangladesh.")
CONTRACT_BN = (
    "ভাড়ার চুক্তি: বাড়িওয়ালা জনাব করিম ও ভাড়াটিয়া রিনা, মিরপুর, ঢাকা। মাসিক ভাড়া ১৮,০০০ টাকা, "
    "অগ্রিম ৫৪,০০০ টাকা। প্রতি বছর চুক্তি স্বয়ংক্রিয়ভাবে নবায়ন হবে। দেরিতে ভাড়া দিলে প্রতিদিন "
    "৫০০ টাকা জরিমানা।")
ANSWER_BN = ("সারাংশ: এটি একটি বাসা ভাড়ার চুক্তি, ঝুঁকি মাঝারি।\n\n## স্বয়ংক্রিয় নবায়ন\n"
             "চুক্তি নিজে থেকেই নবায়ন হবে। সই করার আগে নোটিশের সময় লিখিয়ে নিন।\n\n"
             "পরের ধাপ: বাড়িওয়ালার সাথে কথা বলে ধারা দুটি বদলে নিন।")
ANSWER_EN = ("Summary: a flat rental agreement with medium risk.\n\n## Auto-renewal\n"
             "It renews by itself every year. Ask for a written notice period first.\n\n"
             "Next step: ask the landlord to change these two clauses.")


def mk(phone, name, lang="bn"):
    return User.objects.create_user(name=name, phone=phone, password="pw12345!", language=lang)


def cl(u, lang="bn"):
    c = APIClient()
    c.force_authenticate(u)
    c.credentials(HTTP_ACCEPT_LANGUAGE=lang)
    return c


def flag(key, on=True):
    FF.ensure_seeded()
    FeatureFlag.objects.filter(key=key).update(enabled_all=on, enabled_play=on)
    FF.invalidate()


def pdf_bytes(lines=(), pages=1):
    from reportlab.pdfgen import canvas
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for _ in range(pages):
        y = 760
        for ln in lines:
            c.drawString(60, y, ln)
            y -= 16
        if not lines:
            c.rect(60, 500, 200, 100)       # a "scan": a drawing, no text layer
        c.showPage()
    c.save()
    return buf.getvalue()


# ============================================================ N-3 contract AI
class ContractPriceTests(TestCase):
    def test_price_table(self):
        self.assertEqual([C.credits_for(p) for p in (1, 2, 3, 4, 20)], [10, 10, 15, 20, 100])
        self.assertEqual(C.text_pages("x" * 10), 1)
        self.assertEqual(C.text_pages("x" * 3000), 1)
        self.assertEqual(C.text_pages("x" * 3001), 2)
        self.assertTrue(C.quote(21)["too_many_pages"])

    def test_forty_percent_rule_every_page_count(self):
        """The per-page RULE alone on a Sonnet price: Bangla ~2 chars a
        token, the full 3,000 chars a page, a 2,500-token prompt, every
        output token used. (The charged price is max(rule, Profit Guard on
        the live router's dearest model) — tests_contract_ai.)"""
        from core import ai_config as AC
        d = pricing.DEFAULTS()
        price = AC.DEFAULT_PRICES["claude-sonnet-5-5"]
        for pages in range(1, C.MAX_PAGES + 1):
            tin = pages * C.CHARS_PER_PAGE / 2.0 + 2500
            tout = C._max_tokens(pages)
            usd = (tin * price["in"] + tout * price["out"]) / 1e6
            cost_bdt = usd * d["usd_bdt"]
            value_bdt = C.credits_for(pages) * d["credit_bdt"]
            self.assertGreaterEqual(value_bdt, cost_bdt / pricing.MARGIN_NET_FLOOR, pages)
            self.assertGreaterEqual(value_bdt, cost_bdt * 1.4, pages)

    def test_forty_percent_rule_on_the_routers_real_model(self):
        """ai-price-audit: the 40 % check runs on the model the LIVE router
        really uses for the medium tier (Opus by default) — the old version
        of this test priced Sonnet and passed while the real worst case did
        not. Below 40 % is allowed only while the row waits for the owner's
        money decision (ai_price_audit.KNOWN_GAPS,
        owner_actions/AI_PRICE_AUDIT_BN.md)."""
        from core import ai_price_audit as A
        from core import ai_router as R
        conf = R.cfg()
        row = next(r for r in A.own_priced_rows(conf) if r["id"] == "contract_ai")
        self.assertEqual(row["worst_model"], max(
            (C2 for C2 in row["models"]), key=lambda m: m["cost_usd"])["model"])
        self.assertIn(conf["models"]["anthropic_medium"], [m["model"] for m in row["models"]])
        self.assertTrue(row["ok"] or "contract_ai" in A.KNOWN_GAPS, row)

    def test_billed_here_never_twice(self):
        from core import ai_levels_service as ALS
        self.assertTrue(ALS.exempt("contract.ai"))


class ContractAIApiTests(TestCase):
    def setUp(self):
        flag("contract_analyzer")
        self.u = mk("01711358001", "Rina")
        billing.credit(self.u, "topup", 100, note="test pack")
        self.c = cl(self.u, "bn")

    def bal(self):
        self.u.refresh_from_db()
        return int(self.u.ai_credits or 0)

    def post(self, gen=None, available=True, client=None, status=200, **body):
        body.setdefault("text", CONTRACT_EN)
        with mock.patch.object(ai, "available", return_value=available), \
                mock.patch.object(ai, "generate", side_effect=gen or AssertionError("no AI")) as g:
            r = (client or self.c).post(V + "/contract/ai", body, format="json")
        self.assertEqual(r.status_code, status, r.content[:300])
        return r.json(), g

    def test_used_charges_once_notice_on_top_bangla(self):
        start = self.bal()

        def gen(**kw):
            self.assertEqual(kw["feature"], "contract.ai")
            self.assertIsNone(kw["user"])               # billed by contract_ai, not twice
            self.assertTrue(kw["pii"])                  # phones / NID masked first
            self.assertIn("Bangla", kw["task"])
            self.assertIn("auto_renewal", kw["task"])   # the free scan's findings go along
            self.assertIn("summary", kw["task"].lower())
            self.assertIn("next step", kw["task"].lower())
            kw["out_meta"]["truncated"] = False
            return ANSWER_BN, 0.002
        d, g = self.post(gen)
        self.assertEqual(g.call_count, 1)
        self.assertEqual(d["ai_state"], "used")
        need = d["credits_needed"]
        self.assertGreaterEqual(need, 10)                       # never below the row's minimum
        self.assertEqual(d["charged"], need)
        self.assertEqual(self.bal(), start - need)
        self.assertTrue(d["text"].startswith(C.NOTICE["bn"]))   # never legal advice, on top
        self.assertIn("এটা আইনি পরামর্শ নয়", d["text"].split("\n")[0])
        self.assertIn("স্বয়ংক্রিয় নবায়ন", d["text"])
        self.assertEqual(d["lang"], "bn")
        self.assertIn("auto_renewal", d["rules"]["clause_kinds"])  # free rule scan still there
        self.assertFalse(d["ocr"])
        self.assertIn("OCR", d["ocr_note"])
        # nothing about the contract is stored server-side
        self.assertFalse(PaCollectionItem.objects.filter(user=self.u).exists())

    def test_language_follows_the_user(self):
        def gen(**kw):
            kw["out_meta"]["truncated"] = False
            return ANSWER_EN, 0.0
        en = cl(self.u, "en")
        d, g = self.post(gen, client=en)
        self.assertEqual(d["lang"], "en")
        self.assertIn("English", g.call_args.kwargs["task"])
        self.assertTrue(d["text"].startswith(C.NOTICE["en"]))
        d, g = self.post(gen, client=en, text=CONTRACT_BN)      # Bangla contract -> Bangla
        self.assertEqual(d["lang"], "bn")
        d, g = self.post(gen, client=self.c)                    # Bangla app, English paper
        self.assertEqual(d["lang"], "bn")
        d, g = self.post(gen, client=self.c, lang="en")         # explicit ask wins
        self.assertEqual(d["lang"], "en")

    def test_cut_whole_sentences_refunded_then_continue_charged_once(self):
        start = self.bal()

        def cut(**kw):
            kw["out_meta"]["truncated"] = True
            return "সারাংশ: এটি ভাড়ার চুক্তি। প্রথম ঝুঁকি হলো স্বয়ংক্রিয় নবা", 0.002
        d, _ = self.post(cut)
        self.assertEqual(d["ai_state"], "cut")
        self.assertTrue(d["cut"])
        self.assertEqual(d["charged"], 0)
        self.assertEqual(d["refunded"], d["credits_needed"])
        self.assertEqual(self.bal(), start)                     # a cut answer is never charged
        self.assertTrue(d["text"].rstrip().endswith("।"))      # never mid-word
        self.assertNotIn("নবা", d["text"].split("।")[-1])
        self.assertIn("চালিয়ে যান", d["message"])
        shown = d["continue_after"]

        def more(**kw):
            self.assertIn("<shown>", kw["task"])
            self.assertIn("ভাড়ার চুক্তি", kw["task"])
            kw["out_meta"]["truncated"] = False
            return ("সারাংশ: এটি ভাড়ার চুক্তি।\n## বিলম্ব ফি\nপ্রতিদিন ৫০০ টাকা অনেক বেশি; "
                    "সর্বোচ্চ সীমা লিখিয়ে নিন।\nপরের ধাপ: সংশোধিত কপি চেয়ে নিন।"), 0.002
        d2, _ = self.post(more, continue_after=shown, expected_credits=d["continue_credits"])
        self.assertEqual(d2["ai_state"], "used")
        self.assertEqual(d2["charged"], d["continue_credits"])
        self.assertEqual(self.bal(), start - d2["charged"])     # paid exactly once in all
        self.assertNotIn("সারাংশ: এটি ভাড়ার চুক্তি।", d2["text"])   # never repeats
        self.assertIn("বিলম্ব ফি", d2["text"])

    def test_failures_refunded(self):
        start = self.bal()
        d, _ = self.post(ai.AIUnavailable("queued"))
        need = d["credits_needed"]
        self.assertEqual((d["ai_state"], d["refunded"]), ("busy", need))
        d, _ = self.post(RuntimeError("boom"))
        self.assertEqual((d["ai_state"], d["refunded"]), ("busy", need))

        def empty(**kw):
            kw["out_meta"]["truncated"] = False
            return "  ", 0.0
        d, _ = self.post(empty)
        self.assertEqual((d["ai_state"], d["refunded"]), ("bad_reply", need))
        self.assertEqual(self.bal(), start)

    def test_no_key_rule_scan_free(self):
        start = self.bal()
        d, g = self.post(available=False)
        self.assertEqual(d["ai_state"], "no_key")
        self.assertEqual(g.call_count, 0)
        self.assertEqual(self.bal(), start)
        self.assertTrue(d["rules"]["flags"])
        self.assertTrue(d["rules"]["disclaimer"])

    def test_not_enough_credits_never_calls_ai(self):
        # a race: the balance check passed, the atomic charge did not -> 402
        with mock.patch.object(billing, "charge", return_value={"ok": False, "reason": "insufficient",
                                                               "charged": 0, "balance": 3}):
            d, g = self.post(status=402)
        self.assertEqual(d["ai_state"], "credits")
        need = d["credits_needed"]
        self.assertGreaterEqual(need, 10)
        self.assertIn(str(need).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")),
                      d["message"].translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")))
        self.assertEqual(g.call_count, 0)

    def test_empty_short_and_too_long_cost_nothing(self):
        start = self.bal()
        self.assertEqual(self.post(text="")[0]["ai_state"], "empty_text")
        self.assertEqual(self.post(text="short text")[0]["ai_state"], "too_short")
        long = (CONTRACT_EN + " ") * 400            # > 20 pages of text
        d, _ = self.post(text=long[:60000 + 10])
        self.assertIn(d["ai_state"], ("too_many_pages", "used", "quote"))
        self.assertEqual(self.bal(), start)

    def test_dry_run_quote_charges_nothing(self):
        start = self.bal()
        d, g = self.post(dry_run=True, text=CONTRACT_EN * 20)
        self.assertEqual(d["ai_state"], "quote")
        self.assertEqual(d["pages"], C.text_pages(CONTRACT_EN * 20))
        self.assertGreaterEqual(d["credits_needed"], C.credits_for(d["pages"]))
        self.assertEqual(d["price"]["rule_credits"], C.credits_for(d["pages"]))
        self.assertEqual(g.call_count, 0)
        self.assertEqual(self.bal(), start)

    def test_daily_cap(self):
        def gen(**kw):
            kw["out_meta"]["truncated"] = False
            return ANSWER_EN, 0.0
        billing.credit(self.u, "topup", 400, note="test pack")
        with mock.patch.object(C, "DAILY_CAP", 2):
            self.assertEqual(self.post(gen)[0]["ai_state"], "used")
            self.assertEqual(self.post(gen)[0]["ai_state"], "used")
            d, g = self.post(gen)
        self.assertEqual(d["ai_state"], "cap")
        self.assertEqual(g.call_count, 0)

    def test_pdf_text_layer(self):
        data = pdf_bytes(["This agreement shall renew automatically every year.",
                          "A late fee of Tk 500 per day applies to the tenant.",
                          "The landlord may terminate at any time without notice to you."])
        start = self.bal()
        with mock.patch.object(ai, "available", return_value=True):
            r = self.c.post(V + "/contract/ai", {"file": SimpleUploadedFile(
                "lease.pdf", data, content_type="application/pdf"), "dry_run": "1"},
                format="multipart")
        d = r.json()
        self.assertEqual(r.status_code, 200)
        self.assertEqual((d["source"], d["pages"], d["ai_state"]), ("pdf", 1, "quote"))
        self.assertIn("auto_renewal", d["rules"]["clause_kinds"])
        self.assertEqual(self.bal(), start)
        need = d["credits_needed"]

        def gen(**kw):
            self.assertIn("renew automatically", kw["data"])
            kw["out_meta"]["truncated"] = False
            return ANSWER_BN, 0.0
        with mock.patch.object(ai, "available", return_value=True), \
                mock.patch.object(ai, "generate", side_effect=gen):
            d = self.c.post(V + "/contract/ai", {"file": SimpleUploadedFile(
                "lease.pdf", data, content_type="application/pdf")}, format="multipart").json()
        self.assertEqual((d["ai_state"], d["charged"]), ("used", need))
        self.assertEqual(self.bal(), start - need)

    def test_scanned_pdf_and_bad_file_are_honest_and_free(self):
        start = self.bal()
        for data, state in ((pdf_bytes(), "pdf_no_text"), (b"GIF89a not a pdf", "pdf_bad")):
            with mock.patch.object(ai, "generate", side_effect=AssertionError("no AI")):
                d = self.c.post(V + "/contract/ai", {"file": SimpleUploadedFile(
                    "x.pdf", data, content_type="application/pdf")}, format="multipart").json()
            self.assertEqual(d["ai_state"], state)
            self.assertEqual(d["charged"], 0)
        self.assertIn("OCR", d["ocr_note"])
        self.assertEqual(self.bal(), start)
        d = self.c.post(V + "/contract/ai", {"file": SimpleUploadedFile(
            "x.pdf", pdf_bytes(), content_type="application/pdf")}, format="multipart").json()
        self.assertIn("এখনো চালু হয়নি", d["message"])          # photo / scan OCR: later, said honestly

    def test_get_capabilities_and_flag_off_and_auth(self):
        d = self.c.get(V + "/contract/ai").json()
        self.assertEqual((d["per_page"], d["min_credits"], d["ocr"]), (5, 10, False))
        self.assertTrue(d["pdf"])
        self.assertIn(APIClient().post(V + "/contract/ai", {"text": CONTRACT_EN},
                                       format="json").status_code, (401, 403))
        flag("contract_analyzer", False)
        self.assertEqual(self.c.post(V + "/contract/ai", {"text": CONTRACT_EN},
                                     format="json").status_code, 403)
        self.assertEqual(self.c.post(V + "/contract/ai", {"text": ["x"]},
                                     format="json").status_code, 403)

    def test_other_users_never_read_or_edit_a_saved_analysis(self):
        r = self.c.post(V + "/contract/analyses/", {"title": "Flat", "text": CONTRACT_EN},
                        format="json")
        self.assertIn(r.status_code, (200, 201), r.content[:200])
        rid = r.json()["id"]
        x = cl(mk("01711358002", "Stranger"))
        self.assertEqual(x.get(V + "/contract/analyses/").json(), [])
        self.assertEqual(x.get(V + "/contract/analyses/%d/" % rid).status_code, 404)
        self.assertEqual(x.patch(V + "/contract/analyses/%d/" % rid, {"title": "mine"},
                                 format="json").status_code, 404)
        self.assertEqual(x.delete(V + "/contract/analyses/%d/" % rid).status_code, 404)
        self.assertTrue(PaCollectionItem.objects.filter(id=rid, user=self.u).exists())


# ============================================================ N-5 Ramadan
class RamadanOfficialTests(TestCase):
    def setUp(self):
        self.u = mk("01711358010", "Karim")
        self.c = cl(self.u)
        self.today = timezone.localdate()

    def times(self):
        r = self.c.get(V + "/ramadan/times?district=dhaka")
        self.assertEqual(r.status_code, 200)
        return r.json()["approx_ramadan"]

    def test_fallback_is_approximate_when_not_set(self):
        a = self.times()
        self.assertTrue(a["approximate"])
        self.assertFalse(a["official"])
        self.assertIn("Moon Sighting", a["confirm_with"])
        self.assertIsNone(RO.season(self.today))

    def test_official_dates_used_everywhere(self):
        start = self.today + timedelta(days=10)
        RO.save(None, start, start + timedelta(days=30), "Committee, test")
        a = self.times()
        self.assertFalse(a["approximate"])
        self.assertTrue(a["official"])
        self.assertEqual(a["start"], start.isoformat())
        self.assertEqual(a["end"], (start + timedelta(days=29)).isoformat())
        self.assertEqual(a["eid"], (start + timedelta(days=30)).isoformat())
        m = self.c.get(V + "/ramadan/month?district=dhaka").json()
        self.assertEqual(m["days"][0]["date"], start.isoformat())
        self.assertEqual(len(m["days"]), 30)
        self.assertFalse(m["approx_ramadan"]["approximate"])
        RO.save(None, start, start + timedelta(days=29), "")          # a 29-day Ramadan
        m = self.c.get(V + "/ramadan/month?district=dhaka").json()
        self.assertEqual(len(m["days"]), 29)
        # an explicit start keeps working
        m = self.c.get(V + "/ramadan/month?district=dhaka&start=2027-03-01&days=3").json()
        self.assertEqual([x["date"] for x in m["days"]], ["2027-03-01", "2027-03-02", "2027-03-03"])

    def test_past_year_or_bad_pair_falls_back_safely(self):
        old = self.today - timedelta(days=60)
        RO.save(None, old, old + timedelta(days=30), "")
        self.assertTrue(self.times()["approximate"])
        start = self.today + timedelta(days=5)
        RO.save(None, start, start + timedelta(days=45), "")          # inconsistent Eid
        a = self.times()
        self.assertTrue(a["official"])
        self.assertIsNone(a["eid"])                                     # only the start trusted
        self.assertEqual(a["days"], 30)

    def test_season_only_from_official_dates(self):
        start = self.today - timedelta(days=3)
        RO.save(None, start, start + timedelta(days=30), "")
        self.assertEqual(RO.season(self.today), "ramadan")
        self.assertEqual(RO.season(start + timedelta(days=30)), "eid")
        self.assertIsNone(RO.season(start + timedelta(days=31)))
        from core.views import _suggestion_context
        ctx = _suggestion_context(self.u, timezone.localtime())
        self.assertEqual(ctx["season"], "ramadan")

    def test_validate(self):
        t = self.today
        self.assertEqual(RO.validate(None, None, t), [])
        self.assertEqual(RO.validate(None, t, t), ["ramadan_need_start"])
        self.assertEqual(RO.validate(t - timedelta(days=40), None, t), ["ramadan_past"])
        self.assertEqual(RO.validate(t + timedelta(days=500), None, t), ["ramadan_too_far"])
        self.assertEqual(RO.validate(t, t + timedelta(days=31), t), ["ramadan_eid_range"])
        self.assertEqual(RO.validate(t, t + timedelta(days=29), t), [])


class RamadanEvePushTests(TestCase):
    START = date(2027, 2, 8)

    def setUp(self):
        self.a = mk("01711358020", "A")
        self.b = mk("01711358021", "B", lang="en")
        self.n = mk("01711358022", "No device")
        Device.objects.create(user=self.a, push_token="tok-a")
        Device.objects.create(user=self.b, push_token="tok-b")
        RO.save(None, self.START, self.START + timedelta(days=30), "Committee")
        self.sent = []

    def sender(self, user, kind, tbn, ten, bbn, ben, data=None, **kw):
        self.sent.append((user.id, kind, tbn, ten, bbn, ben, data))
        return 1

    def at(self, d, hh, mm):
        return timezone.make_aware(datetime(d.year, d.month, d.day, hh, mm))

    def test_dhaka_time_window_once_quiet_hours(self):
        eve = self.START - timedelta(days=1)
        qs = MG.quiet_window()[0]
        with mock.patch.object(FF, "is_on", return_value=True):
            self.assertEqual(RO.eve_push(self.at(eve, 15, 59), self.sender), 0)     # too early
            self.assertEqual(RO.eve_push(self.at(eve, qs // 60, qs % 60), self.sender), 0)  # quiet
            self.assertEqual(RO.eve_push(self.at(self.START, 17, 0), self.sender), 0)  # day 1: late
            self.assertEqual(RO.eve_push(self.at(eve, 16, 0), self.sender), 2)
            self.assertEqual(RO.eve_push(self.at(eve, 17, 0), self.sender), 0)       # once only
        self.assertEqual(sorted(s[0] for s in self.sent), [self.a.id, self.b.id])
        uid, kind, tbn, ten, bbn, ben, data = self.sent[0]
        self.assertEqual(kind, "reminder")
        self.assertEqual(tbn, "কাল থেকে রমজান শুরু")
        self.assertEqual(ten, "Ramadan starts tomorrow")
        self.assertIn("সেহরি", bbn)
        self.assertEqual(data["route"], "ramadan")

    def test_dhaka_not_utc(self):
        # 16:30 Dhaka == 10:30 UTC: the window is Dhaka wall-clock time
        eve = self.START - timedelta(days=1)
        utc = datetime(eve.year, eve.month, eve.day, 10, 30, tzinfo=dt_tz.utc)
        with mock.patch.object(FF, "is_on", return_value=True):
            self.assertEqual(RO.eve_push(utc, self.sender), 2)

    def test_feature_off_in_play_sends_nothing_and_changed_date_sends_again(self):
        eve = self.START - timedelta(days=1)
        with mock.patch.object(FF, "is_on", side_effect=lambda k, u, play=False: not play):
            self.assertEqual(RO.eve_push(self.at(eve, 18, 0), self.sender), 0)
        # the committee date moved one day: a new start is a new push
        new = self.START + timedelta(days=1)
        RO.save(None, new, new + timedelta(days=29), "")
        with mock.patch.object(FF, "is_on", return_value=True):
            self.assertEqual(RO.eve_push(self.at(self.START, 18, 0), self.sender), 2)

    def test_minute_job_runs(self):
        from io import StringIO
        out = StringIO()
        call_command("ramadan_tick", stdout=out)
        self.assertIn("ramadan_tick", out.getvalue())


class RamadanOwnerAdminTests(OwnerBase):
    def test_owner_sets_validated_audited(self):
        self.ready()
        today = timezone.localdate()
        start = today + timedelta(days=20)
        r = self.post("/owner/world", {"action": "ramadan", "start": start.isoformat(),
                                       "eid": (start + timedelta(days=33)).isoformat()})
        self.assertEqual(r.status_code, 400)
        self.assertIsNone(RO.stored()["start"])
        r = self.post("/owner/world", {"action": "ramadan", "start": start.isoformat(),
                                       "eid": (start + timedelta(days=30)).isoformat(),
                                       "note": "Moon Sighting Committee, test"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(RO.stored()["start"], start)
        a = OwnerAudit.objects.filter(action="ramadan.official").first()
        self.assertEqual(a.after["start"], start.isoformat())
        page = self.c.get("/owner/world?lang=en").content.decode()
        self.assertIn("Ramadan — official dates", page)
        self.assertIn("official", page)
        self.assertIn("রমজান", self.c.get("/owner/world?lang=bn").content.decode())
        # clear -> back to the estimate
        self.assertEqual(self.post("/owner/world", {"action": "ramadan", "start": "",
                                                    "eid": ""}).status_code, 302)
        self.assertTrue(RO.info()["approximate"])

    def test_not_owner_cannot_reach(self):
        self.assertEqual(self.c.post("/owner/world", {"action": "ramadan",
                                                      "start": "2027-02-08"}).status_code, 302)
        User.objects.create_user(name="U", phone="01710358099", password="pw-user-1")
        r = self.password_login(phone="01710358099", pw="pw-user-1")
        self.assertEqual(r.status_code, 401)
        self.assertIsNone(RO.stored()["start"])


# ============================================================ N-8 official prices
CSV = """source,item,unit,min,max,as_of,code,market
TCB,Rice coarse,per kg,50,55,{d},rice_coarse,Dhaka
TCB,চাল (মোটা) স্বর্ণা,প্রতি কেজি,৫২,৫৮,{d}
DAM,Potato,per kg,25,,{d},potato
XYZ,Bad source,per kg,1,2,{d}
TCB,Future,per kg,10,12,{f}
TCB,Range,per kg,60,40,{d}
TCB\tSugar\tper kg\t125\t130\t{d}\tsugar
"""


@override_settings(TCB_PRICES_PATH=os.path.join(tempfile.gettempdir(),
                                                "assisto-v358-no-tcb-file.json"))
class OfficialPriceLogicTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        try:
            os.unlink(tcb_prices.store_path())
        except OSError:
            pass

    def csv(self):
        return CSV.format(d=self.today.isoformat(), f=(self.today + timedelta(days=2)).isoformat())

    def test_parse_csv(self):
        rows, probs = OP.parse_csv(self.csv(), today=self.today)
        self.assertEqual([r["item"] for r in rows],
                         ["Rice coarse", "চাল (মোটা) স্বর্ণা", "Potato", "Sugar"])
        self.assertEqual(float(rows[1]["min"]), 52.0)                     # Bangla digits
        self.assertEqual((float(rows[2]["min"]), float(rows[2]["max"])), (25.0, 25.0))  # blank max
        self.assertEqual(rows[3]["code"], "sugar")                         # tab-separated
        self.assertEqual([k for _n, k in probs], ["bad_source", "future_date", "bad_range"])

    def test_byte_identical_without_owner_rows(self):
        base = tcb_prices.public_view(self.today)
        self.assertIs(OP.merged_view(base, self.today), base)
        u = mk("01711358030", "Reader")
        r = cl(u).get(V + "/prices/official")
        self.assertEqual(r.content, cl(u).get(V + "/prices/official").content)
        self.assertEqual(r.json(), tcb_prices.public_view())
        self.assertNotIn("owner_entries", r.json())

    def test_merged_source_date_stale_and_read_only(self):
        rows, _ = OP.parse_csv(self.csv(), today=self.today)
        OP.save_rows(None, rows)
        old = self.today - timedelta(days=8)
        OP.save_rows(None, [{"source": "DAM", "item": "Onion", "unit": "per kg",
                             "min": 80, "max": 90, "as_of": old, "code": "", "market": ""}])
        u = mk("01711358031", "Reader")
        c = cl(u)
        d = c.get(V + "/prices/official").json()
        self.assertTrue(d["connected"])
        self.assertEqual(d["owner_entries"], 5)
        by = {i["name"]: i for i in d["items"]}
        self.assertEqual((by["Rice coarse"]["source"], by["Rice coarse"]["date"]),
                         ("TCB", self.today.isoformat()))
        self.assertFalse(by["Rice coarse"]["stale"])
        self.assertTrue(by["Onion"]["stale"])                              # DAM > 7 days
        self.assertEqual([i["source"] for i in d["items"]][:3], ["TCB", "TCB", "TCB"])
        for m in ("post", "put", "patch", "delete"):
            self.assertEqual(getattr(c, m)(V + "/prices/official", {}, format="json").status_code, 405)
        self.assertEqual(OfficialPrice.objects.count(), 5)

    def test_owner_row_replaces_the_same_file_item(self):
        path = tcb_prices.store_path()
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"source": "TCB", "date": self.today.isoformat(), "items": [
                {"name": "Rice coarse", "unit": "per kg", "group": "", "min": 48, "max": 50},
                {"name": "Lentil", "unit": "per kg", "group": "", "min": 105, "max": 110}]}, fh)
        self.addCleanup(os.unlink, path)
        OP.save_rows(None, [{"source": "TCB", "item": "Rice coarse", "unit": "per kg", "min": 50,
                             "max": 55, "as_of": self.today, "code": "", "market": ""}])
        d = OP.merged_view(tcb_prices.public_view(self.today), self.today)
        names = [(i["name"], i["min"]) for i in d["items"]]
        self.assertEqual(names, [("Rice coarse", 50), ("Lentil", 105)])

    def test_no_n_plus_one(self):
        u = mk("01711358032", "Reader")
        c = cl(u)
        OP.save_rows(None, [{"source": "TCB", "item": "Item 0", "unit": "per kg", "min": 1,
                             "max": 2, "as_of": self.today, "code": "", "market": ""}])
        c.get(V + "/prices/official")
        with CaptureQueriesContext(connection) as one:
            c.get(V + "/prices/official")
        OP.save_rows(None, [{"source": "TCB", "item": "Item %d" % i, "unit": "per kg", "min": 1,
                             "max": 2, "as_of": self.today, "code": "", "market": ""}
                            for i in range(1, 40)])
        with CaptureQueriesContext(connection) as many:
            c.get(V + "/prices/official")
        self.assertEqual(len(many.captured_queries), len(one.captured_queries))
        self.assertLessEqual(len(one.captured_queries), 20)   # SQL ceiling


@override_settings(TCB_PRICES_PATH=os.path.join(tempfile.gettempdir(),
                                                "assisto-v358-no-tcb-file2.json"))
class EstimatorOfficialPriceTests(TestCase):
    def setUp(self):
        flag("cost_estimator")
        self.today = timezone.localdate()
        self.c = cl(mk("01711358040", "Rina", lang="en"), "en")

    def compute(self, **inputs):
        r = self.c.post(V + "/estimate/templates/bazar", {"inputs": inputs}, format="json")
        self.assertEqual(r.status_code, 200, r.content[:200])
        return {l["id"]: l for l in r.json()["lines"]}

    def test_bazar_uses_official_price_with_source_and_date(self):
        self.assertIn("bazar", [t["id"] for t in self.c.get(V + "/estimate/templates").json()["templates"]])
        lines = self.compute(rice_kg=10, sugar_kg=2)
        self.assertEqual(lines["rice"]["rate_src"], {"kind": "none"})       # nothing entered yet
        self.assertIsNone(lines["rice"]["unit_cost"])
        OP.save_rows(None, [
            {"source": "TCB", "item": "Rice coarse", "unit": "per kg", "min": 50, "max": 55,
             "as_of": self.today, "code": "rice_coarse", "market": "Dhaka"},
            {"source": "DAM", "item": "চিনি", "unit": "প্রতি কেজি", "min": 120, "max": 130,
             "as_of": self.today - timedelta(days=1), "code": "", "market": ""}])
        lines = self.compute(rice_kg=10, sugar_kg=2)
        rice = lines["rice"]
        self.assertEqual(rice["qty"], 10)
        self.assertEqual(rice["unit_cost"], 52.5)                           # mid of 50–55
        self.assertEqual(rice["rate_src"]["kind"], "official")
        self.assertEqual((rice["rate_src"]["source"], rice["rate_src"]["date"]),
                         ("TCB", self.today.isoformat()))
        self.assertEqual(lines["sugar"]["rate_src"]["source"], "DAM")      # by name + unit
        self.assertEqual(lines["sugar"]["unit_cost"], 125)
        # the owner's own checked rate wins over the official price
        WorldAdminValue.objects.create(key=ET.rate_key("bazar", "rice", "c"), value=60,
                                       note="Owner survey, Karwan Bazar",
                                       effective_date=self.today)
        self.assertEqual(self.compute(rice_kg=10)["rice"]["rate_src"]["kind"], "owner")

    def test_wrong_unit_is_never_matched(self):
        OP.save_rows(None, [{"source": "TCB", "item": "Sugar", "unit": "per packet",
                             "min": 60, "max": 65, "as_of": self.today, "code": "",
                             "market": ""}])
        self.assertEqual(self.compute(sugar_kg=1)["sugar"]["rate_src"], {"kind": "none"})

    def test_existing_templates_unchanged(self):
        r = self.c.post(V + "/estimate/templates/home", {"inputs": {"paint_sqft": 100}},
                        format="json").json()
        self.assertEqual(r["lines"][0]["rate_src"], {"kind": "none"})

    def test_no_n_plus_one(self):
        OP.save_rows(None, [{"source": "TCB", "item": "x%d" % i, "unit": "per kg", "min": 1,
                             "max": 2, "as_of": self.today, "code": "", "market": ""}
                            for i in range(3)])
        self.compute(rice_kg=1)
        with CaptureQueriesContext(connection) as few:
            self.compute(rice_kg=1, lentil_kg=1, oil_l=1, onion_kg=1, potato_kg=1, sugar_kg=1)
        OP.save_rows(None, [{"source": "TCB", "item": "y%d" % i, "unit": "per kg", "min": 1,
                             "max": 2, "as_of": self.today, "code": "", "market": ""}
                            for i in range(40)])
        with CaptureQueriesContext(connection) as many:
            self.compute(rice_kg=1, lentil_kg=1, oil_l=1, onion_kg=1, potato_kg=1, sugar_kg=1)
        self.assertEqual(len(many.captured_queries), len(few.captured_queries))


class OfficialPriceOwnerAdminTests(OwnerBase):
    def test_paste_per_line_problems_audit_delete(self):
        self.ready()
        today = timezone.localdate()
        csv = CSV.format(d=today.isoformat(), f=(today + timedelta(days=3)).isoformat())
        r = self.post("/owner/world?lang=en", {"action": "prices", "csv": csv})
        self.assertEqual(r.status_code, 400)                 # some lines refused ...
        body = r.content.decode()
        self.assertIn("Line 5:", body)
        self.assertIn("the source must be TCB or DAM.", body)
        self.assertEqual(OfficialPrice.objects.count(), 4)   # ... the good ones saved
        self.assertTrue(OwnerAudit.objects.filter(action="prices.official").exists())
        r = self.post("/owner/world", {"action": "prices", "csv": "TCB,Egg,per hali,48,50,%s"
                                       % today.isoformat()})
        self.assertEqual(r.status_code, 302)
        page = self.c.get("/owner/world?lang=en").content.decode()
        self.assertIn("Official market prices", page)
        self.assertIn("Egg", page)
        pk = OfficialPrice.objects.get(item="Egg").pk
        self.assertEqual(self.post("/owner/world", {"action": "price_del", "id": str(pk)}).status_code, 302)
        self.assertFalse(OfficialPrice.objects.filter(pk=pk).exists())
        self.assertTrue(OwnerAudit.objects.filter(action="prices.official.delete").exists())
        self.assertEqual(self.post("/owner/world", {"action": "price_del", "id": "999999"}).status_code, 404)
        self.assertEqual(self.post("/owner/world", {"action": "prices", "csv": ""}).status_code, 400)

    def test_not_owner_cannot_paste(self):
        r = self.c.post("/owner/world", {"action": "prices", "csv": "TCB,Egg,per hali,48,50,2026-12-01"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(OfficialPrice.objects.count(), 0)

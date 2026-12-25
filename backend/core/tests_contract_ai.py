"""nai-3 (owner_actions/REMAINING_WORK_BN.md NEW-3): the contract analyzer's
real AI — price before use, Profit Guard, privacy.

* PRICE BEFORE USE: dry_run = the exact price + balance + enough; the run
  carries `expected_credits`; a higher price now -> 409 price_changed, a short
  balance -> 402 credits, both BEFORE any AI call and with nothing charged.
* PROFIT GUARD: the price is max(5 a page / at least 10, the 40 % worst
  case on the dearest model the LIVE router may use) for every page count,
  Bangla and English, first answer and Continue; a dearer router model
  raises it; the owner's per-page rule is never undercut.
* CUT ANSWER: whole sentences, never charged, Continue priced before use and
  charged once.
* LANGUAGE: Bangla contract / Bangla app -> Bangla prompt + Bangla headings;
  English app + English contract -> English.
* PRIVACY: the contract text is in NO log line (any level, tracebacks
  included), ledger note, usage row or audit row — on success, on a provider
  400 that quotes the request, on a crash and on a broken PDF.
* PDF: the text layer path, priced per real page, 409 on a stale price.

Made-up data only. The provider is faked at the router's provider seam
(core.ai._call_anthropic) — no key, no network, no spend."""
import io
import logging
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient

from core import ai, billing
from core import contract_ai as C
from core import feature_flags as FF
from core.models import AIUsage, CreditLedger, FeatureFlag, OwnerAudit, PaCollectionItem, User

V = "/api/v1"
SECRET = "ZX-SECRET-CLAUSE-7731"          # must never appear in a log or a row
CONTRACT_EN = (
    "RENTAL AGREEMENT between Mr. Karim (landlord) and Ms. Rina (tenant) for a flat in "
    "Mirpur, Dhaka. Monthly rent Tk 18,000. Advance Tk 54,000. This agreement shall renew "
    "automatically every year. A late fee of Tk 500 per day applies. The landlord may "
    "terminate at any time without notice to you. Clause %s: the tenant pays all repairs. "
    "Governing law: Bangladesh." % SECRET)
CONTRACT_BN = (
    "ভাড়ার চুক্তি: বাড়িওয়ালা জনাব করিম ও ভাড়াটিয়া রিনা, মিরপুর, ঢাকা। মাসিক ভাড়া ১৮,০০০ টাকা, "
    "অগ্রিম ৫৪,০০০ টাকা। প্রতি বছর চুক্তি স্বয়ংক্রিয়ভাবে নবায়ন হবে। দেরিতে ভাড়া দিলে প্রতিদিন "
    "৫০০ টাকা জরিমানা। গোপন-ধারা-৭৭৩১: সব মেরামতের খরচ ভাড়াটিয়ার। " + SECRET)
ANSWER_BN = ("সংক্ষেপে: এটি একটি বাসা ভাড়ার চুক্তি, ঝুঁকি মাঝারি।\n\n## ঝুঁকির ধারা\n"
             "১. স্বয়ংক্রিয় নবায়ন — এতে যা বলা আছে: চুক্তি নিজে থেকেই নবায়ন হবে। কেন ঝুঁকি: "
             "ছাড়তে চাইলে আটকে যেতে পারেন। কী জিজ্ঞেস করবেন বা বদলাতে বলবেন: দুই মাসের "
             "নোটিশ লিখিয়ে নিন।\n\nপরের ধাপ: বাড়িওয়ালার সাথে কথা বলে ধারাটি বদলে নিন।")
ANSWER_EN = ("Summary: a flat rental agreement with medium risk.\n\n## Risky clauses\n"
             "1. Auto-renewal — What it says: it renews by itself. Why it is risky: you may be "
             "locked in. What to ask or change: a written two-month notice period.\n\n"
             "Next step: ask the landlord to change this clause.")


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


def pdf_bytes(lines, pages=1):
    from reportlab.pdfgen import canvas
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for _ in range(pages):
        y = 760
        for ln in lines:
            c.drawString(60, y, ln)
            y -= 16
        c.showPage()
    c.save()
    return buf.getvalue()


class _Capture(logging.Handler):
    """Every log record at every level, formatted WITH its traceback."""

    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.setFormatter(logging.Formatter("%(name)s %(levelname)s %(message)s"))
        self.lines = []

    def emit(self, record):
        try:
            self.lines.append(self.format(record))
        except Exception:  # noqa: BLE001
            self.lines.append(str(record.msg))


class _AllLogs:
    """with _AllLogs() as cap: — the root logger at DEBUG plus a capture
    handler; every library logger propagates here."""

    def __enter__(self):
        self.cap = _Capture()
        self.root = logging.getLogger()
        self.old = self.root.level
        self.root.addHandler(self.cap)
        self.root.setLevel(logging.DEBUG)
        self.was_disabled = logging.root.manager.disable
        logging.disable(logging.NOTSET)
        return self.cap

    def __exit__(self, *exc):
        self.root.removeHandler(self.cap)
        self.root.setLevel(self.old)
        logging.disable(self.was_disabled)
        return False


def fake_provider(text, truncated=False, seen=None):
    """The router's Anthropic seam: (text, in_tok, out_tok, extras)."""
    def call(key, model, system, prompt, max_tokens, history=None):
        if seen is not None:
            seen.append({"system": system, "prompt": prompt, "max_tokens": max_tokens})
        return text, 900, 400, {"model": model, "truncated": truncated}
    return call


class _Base(TestCase):
    def setUp(self):
        flag("contract_analyzer")
        self.u = mk("01711359001", "Rina")
        billing.credit(self.u, "topup", 300, note="test pack")
        self.c = cl(self.u, "bn")
        self.en = cl(self.u, "en")

    def bal(self):
        self.u.refresh_from_db()
        return int(self.u.ai_credits or 0)

    def router(self, provider):
        """The REAL ai.generate with a fake provider behind the router."""
        return (mock.patch("core.ai._providers", return_value=[("anthropic", "test-key")]),
                mock.patch("core.ai._call_anthropic", side_effect=provider))

    def post(self, body, client=None, provider=None, status=200, fmt="json"):
        provider = provider or mock.Mock(side_effect=AssertionError("no AI call expected"))
        p1, p2 = self.router(provider)
        with p1, p2:
            r = (client or self.en).post(V + "/contract/ai", body, format=fmt)
        self.assertEqual(r.status_code, status, r.content[:400])
        return r.json()

    def quote(self, text, client=None):
        d = self.post({"text": text, "dry_run": True}, client=client)
        self.assertEqual(d["ai_state"], "quote")
        return d


# ------------------------------------------------------------ price before use
class PriceBeforeUseTests(_Base):
    def test_quote_shows_price_balance_and_charges_nothing(self):
        start = self.bal()
        d = self.quote(CONTRACT_EN)
        self.assertGreaterEqual(d["credits_needed"], C.MIN_CREDITS)
        self.assertEqual(d["credits_needed"], d["price"]["credits"])
        self.assertEqual(d["price"]["rule_credits"], C.credits_for(d["pages"]))
        self.assertEqual(d["balance"], start)
        self.assertTrue(d["enough"])
        self.assertTrue(d["available"])
        self.assertEqual(self.bal(), start)
        # the same text gives the same price (the app's shown price holds)
        self.assertEqual(self.quote(CONTRACT_EN)["credits_needed"], d["credits_needed"])

    def test_run_at_the_shown_price_charges_exactly_that(self):
        need = self.quote(CONTRACT_EN)["credits_needed"]
        start = self.bal()
        d = self.post({"text": CONTRACT_EN, "expected_credits": need},
                      provider=fake_provider(ANSWER_EN))
        self.assertEqual((d["ai_state"], d["charged"]), ("used", need))
        self.assertEqual(self.bal(), start - need)
        self.assertTrue(d["text"].startswith(C.NOTICE["en"]))

    def test_price_changed_409_before_any_ai_call_nothing_charged(self):
        need = self.quote(CONTRACT_EN)["credits_needed"]
        start = self.bal()
        call = mock.Mock(side_effect=AssertionError("no AI call"))
        with mock.patch.object(billing, "charge", side_effect=AssertionError("no charge")):
            d = self.post({"text": CONTRACT_EN, "expected_credits": need - 1},
                          provider=call, status=409)
        self.assertEqual(d["ai_state"], "price_changed")
        self.assertEqual(d["credits_needed"], need)            # the new price, to show
        self.assertEqual(d["charged"], 0)
        self.assertIn(str(need), d["message"])
        self.assertEqual(call.call_count, 0)
        self.assertEqual(self.bal(), start)
        # a broken expected price never lets a higher price through
        d = self.post({"text": CONTRACT_EN, "expected_credits": "abc"}, status=409)
        self.assertEqual(d["ai_state"], "price_changed")
        # Bangla message in the Bangla app
        d = self.post({"text": CONTRACT_BN, "expected_credits": 1}, client=self.c, status=409)
        self.assertIn("দাম বদলেছে", d["message"])
        self.assertNotRegex(d["message"], r"[0-9]")             # Bangla digits in Bangla text
        self.assertIn(str(d["credits_needed"]).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")),
                      d["message"])

    def test_short_balance_402_before_any_ai_call(self):
        poor = mk("01711359002", "Poor")
        billing.credit(poor, "topup", 3, note="test pack")
        pc = cl(poor, "bn")
        q = self.quote(CONTRACT_BN, client=pc)
        self.assertFalse(q["enough"])                         # the quote already says so
        self.assertEqual(q["balance"], 3)
        self.assertIn("ক্রেডিট কম", q["message"])
        call = mock.Mock(side_effect=AssertionError("no AI call"))
        with mock.patch.object(billing, "charge", side_effect=AssertionError("no charge")):
            d = self.post({"text": CONTRACT_BN, "expected_credits": q["credits_needed"]},
                          client=pc, provider=call, status=402)
        self.assertEqual(d["ai_state"], "credits")
        self.assertEqual(d["charged"], 0)
        self.assertEqual(d["balance"], 3)
        self.assertEqual(call.call_count, 0)
        poor.refresh_from_db()
        self.assertEqual(poor.ai_credits, 3)
        # an older app (no expected price) gets the same 402
        d = self.post({"text": CONTRACT_BN}, client=pc, provider=call, status=402)
        self.assertEqual(call.call_count, 0)

    def test_profit_guard_over_free_user_never_calls_ai(self):
        call = mock.Mock(side_effect=AssertionError("no AI call"))
        with mock.patch.object(billing, "guard_state", return_value={"over": True}), \
                mock.patch.object(billing, "_is_free", return_value=True):
            d = self.post({"text": CONTRACT_EN}, provider=call)
        self.assertEqual((d["ai_state"], d["charged"]), ("busy", 0))
        self.assertEqual(call.call_count, 0)


# ------------------------------------------------------------ Profit Guard 40 %
class ProfitGuardTests(_Base):
    def worst_bdt(self, text, pages, lang, cont=""):
        """Independent worst case: the DEAREST price row there is (the
        router's FALLBACK_PRICE, input at the dearer of in / cache-write),
        Bangla 1.25 tokens a character, ASCII 2 characters a token, the full
        system prompt + task + text, every output token + the thinking
        headroom of the configured effort, at >= 125 taka a dollar."""
        from core import ai_config as AC
        from core import ai_prompt as P
        from core import ai_router as AR

        def tok(s):
            a = sum(1 for ch in s if ord(ch) < 128)
            return a * 0.5 + (len(s) - a) * 1.25
        rules = C.CA.analyze(text)
        prompt = C._task(lang, rules, cont) + "\n\n<data>\n" + text + "\n</data>"
        tin = tok(P.system_prompt(P.PII_TOKEN_NOTE)) + tok(prompt) + 600
        eff = AC.effort_for(AR.cfg(), "medium", "main")
        tout = C._max_tokens(pages) + ai._THINK_HEADROOM[eff]
        price = AC.FALLBACK_PRICE
        usd = (tin * max(price["in"], price["cache_write"]) + tout * price["out"]) / 1e6
        return usd * 125.0

    def test_forty_percent_worst_case_every_page_count_bn_and_en(self):
        """One credit may carry at most ৳0.6692 of worst-case AI cost (৳2.80
        floor price x 23.9 % AI budget) — that keeps >= 40 % profit after VAT,
        the Play fee and overheads (plan_book)."""
        from core.logic import plan_book as BOOK
        for pages in range(1, C.MAX_PAGES + 1):
            for lang, ch in (("bn", "অ"), ("en", "a")):
                text = (ch * (C.CHARS_PER_PAGE - 1) + " ") * pages
                q = C.quote(pages, text=text, lang=lang)
                self.assertGreaterEqual(q["credits"], C.credits_for(pages), (pages, lang))
                worst = self.worst_bdt(text, pages, lang)
                self.assertGreaterEqual(q["credits"] * BOOK.CREDIT_AI_CAP_BDT, worst - 1e-6,
                                        (pages, lang, q["credits"], worst))

    def test_continue_is_priced_with_the_shown_part(self):
        from core.logic import plan_book as BOOK
        text = "অ" * 2999
        shown = "আ" * 6000
        first = C.quote(1, text=text, lang="bn")["credits"]
        more = C.quote(1, text=text, lang="bn", cont=shown)["credits"]
        self.assertGreater(more, first)
        self.assertGreaterEqual(more * BOOK.CREDIT_AI_CAP_BDT,
                                self.worst_bdt(text, 1, "bn", cont=shown) - 1e-6)

    def test_a_dearer_router_model_raises_the_price(self):
        from core import ai_router as AR
        text = "a" * 2999
        base = C.quote(1, text=text, lang="en")["credits"]
        conf = dict(AR.cfg())
        conf["models"] = dict(conf["models"], anthropic_medium="claude-future-ultra")
        conf["prices"] = dict(conf.get("prices") or {},
                              **{"claude-future-ultra": {"in": 40.0, "out": 200.0,
                                                         "cache_read": 4.0, "cache_write": 50.0}})
        with mock.patch.object(AR, "cfg", return_value=conf):
            dear = C.quote(1, text=text, lang="en")["credits"]
        self.assertGreater(dear, base * 5)

    def test_price_check_failure_never_guesses_and_never_charges(self):
        start = self.bal()
        with mock.patch.object(C, "guard_credits", side_effect=RuntimeError("x")):
            self.assertIsNone(C.quote(1, text="a" * 100, lang="en")["credits"])
            d = self.post({"text": CONTRACT_EN})
            q = self.post({"text": CONTRACT_EN, "dry_run": True})
        self.assertEqual((d["ai_state"], d["charged"]), ("busy", 0))
        self.assertEqual(q["ai_state"], "busy")
        self.assertEqual(self.bal(), start)


# ------------------------------------------------------------ cut answer
class CutAnswerTests(_Base):
    def test_cut_never_charged_continue_priced_and_charged_once(self):
        start = self.bal()
        need = self.quote(CONTRACT_BN, client=self.c)["credits_needed"]
        cut_text = ("সংক্ষেপে: এটি ভাড়ার চুক্তি, ঝুঁকি মাঝারি। প্রথম ঝুঁকি হলো স্বয়ংক্রিয় নবায়ন। "
                    "দ্বিতীয় ঝুঁকি হলো দৈনিক জরি")
        d = self.post({"text": CONTRACT_BN, "expected_credits": need}, client=self.c,
                      provider=fake_provider(cut_text, truncated=True))
        self.assertEqual(d["ai_state"], "cut")
        self.assertEqual((d["charged"], d["refunded"]), (0, need))
        self.assertEqual(self.bal(), start)                     # a cut answer is never charged
        self.assertTrue(d["text"].rstrip().endswith("।"))       # never mid-word
        self.assertNotIn("দৈনিক জরি", d["text"])
        nxt = d["continue_credits"]
        self.assertGreaterEqual(nxt, need)
        self.assertIn(str(nxt).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")),
                      d["message"].translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")))
        self.assertIn("চালিয়ে যান", d["message"])
        # Continue at a stale (lower) price -> 409, nothing charged
        d409 = self.post({"text": CONTRACT_BN, "continue_after": d["continue_after"],
                          "expected_credits": nxt - 1}, client=self.c, status=409)
        self.assertEqual(d409["credits_needed"], nxt)
        seen = []
        rest = ("## বিলম্ব ফি\nপ্রতিদিন ৫০০ টাকা অনেক বেশি; সর্বোচ্চ সীমা লিখিয়ে নিন।\n"
                "পরের ধাপ: সংশোধিত কপি চেয়ে নিন এবং বড় অঙ্কের চুক্তিতে আইনজীবীর পরামর্শ নিন।")
        d2 = self.post({"text": CONTRACT_BN, "continue_after": d["continue_after"],
                        "expected_credits": nxt}, client=self.c,
                       provider=fake_provider(rest, seen=seen))
        self.assertEqual((d2["ai_state"], d2["charged"]), ("used", nxt))
        self.assertEqual(self.bal(), start - nxt)               # paid once in all
        self.assertIn("<shown>", seen[0]["prompt"])
        self.assertFalse(d2["text"].startswith(C.NOTICE["bn"]))  # no repeat of the top


# ------------------------------------------------------------ language
class LanguageTests(_Base):
    def test_bangla_prompt_headings_and_reply(self):
        seen = []
        d = self.post({"text": CONTRACT_BN}, client=self.c,
                      provider=fake_provider(ANSWER_BN, seen=seen))
        self.assertEqual((d["ai_state"], d["lang"]), ("used", "bn"))
        p = seen[0]["prompt"]
        for must in ("Bangla", "সংক্ষেপে", "ঝুঁকির ধারা", "কেন ঝুঁকি", "পরের ধাপ",
                     "Contract Act 1872", "lawyer", "bKash", "complete sentence"):
            self.assertIn(must, p)
        self.assertTrue(d["text"].startswith(C.NOTICE["bn"]))
        self.assertIn("সংক্ষেপে", d["text"])

    def test_english_prompt_and_reply(self):
        seen = []
        d = self.post({"text": CONTRACT_EN}, client=self.en,
                      provider=fake_provider(ANSWER_EN, seen=seen))
        self.assertEqual((d["ai_state"], d["lang"]), ("used", "en"))
        p = seen[0]["prompt"]
        for must in ("English", "Summary", "Risky clauses", "What to ask or change",
                     "Next step", "Contract Act 1872"):
            self.assertIn(must, p)
        self.assertNotIn("সংক্ষেপে", p)
        self.assertTrue(d["text"].startswith(C.NOTICE["en"]))

    def test_contract_reaches_the_provider_masked_and_fenced(self):
        seen = []
        text = CONTRACT_EN + " Call the landlord on 01711223344."
        self.post({"text": text}, provider=fake_provider(ANSWER_EN, seen=seen))
        self.assertNotIn("01711223344", seen[0]["prompt"])       # PII masked first
        self.assertIn("<data>", seen[0]["prompt"])               # untrusted input fenced


# ------------------------------------------------------------ privacy
class PrivacyTests(_Base):
    def rows_clean(self):
        for row in AIUsage.objects.all():
            self.assertNotIn(SECRET, " ".join(str(v) for v in row.__dict__.values()))
        for row in CreditLedger.objects.all():
            self.assertNotIn(SECRET, " ".join(str(v) for v in row.__dict__.values()))
        for row in OwnerAudit.objects.all():
            self.assertNotIn(SECRET, " ".join(str(v) for v in row.__dict__.values()))
        self.assertFalse(PaCollectionItem.objects.filter(user=self.u).exists())

    def assert_clean(self, cap):
        blob = "\n".join(cap.lines)
        self.assertNotIn(SECRET, blob)
        self.assertNotIn("গোপন-ধারা", blob)
        self.assertNotIn("Mirpur", blob)

    def test_never_logged_on_success_cut_crash_and_provider_400(self):
        def quoting_400(key, model, system, prompt, max_tokens, history=None):
            # a provider 400 that quotes the request back
            raise ai.ProviderError("bad_request", "400: invalid request near '%s'" % prompt[-300:])

        def crash(key, model, system, prompt, max_tokens, history=None):
            raise RuntimeError("boom while reading " + prompt[-200:])
        with _AllLogs() as cap:
            self.post({"text": CONTRACT_EN}, provider=fake_provider(ANSWER_EN))
            self.post({"text": CONTRACT_BN}, client=self.c,
                      provider=fake_provider("সংক্ষেপে: এটি ভাড়ার চুক্তি, ঝুঁকি মাঝারি। প্রথম "
                                             "ঝুঁকি হলো স্বয়ংক্রিয় নবায়ন। দ্বিতীয় ঝুঁকি", truncated=True))
            d = self.post({"text": CONTRACT_EN}, provider=quoting_400)
            self.assertEqual((d["ai_state"], d["charged"]), ("busy", 0))
            d = self.post({"text": CONTRACT_EN}, provider=crash)
            self.assertEqual((d["ai_state"], d["charged"]), ("busy", 0))
            with mock.patch.object(ai, "generate", side_effect=ValueError(CONTRACT_EN)):
                d = self.post({"text": CONTRACT_EN})
            self.assertEqual(d["ai_state"], "busy")
            self.post({"text": CONTRACT_EN, "expected_credits": 1}, status=409)
            self.post({"text": CONTRACT_EN, "dry_run": True})
        self.assertTrue(cap.lines)                              # the capture really worked
        self.assert_clean(cap)
        self.rows_clean()

    def test_never_logged_on_a_broken_pdf(self):
        bad = b"%PDF-1.4\n" + CONTRACT_EN.encode() + b"\n%%EOF broken"
        with _AllLogs() as cap:
            d = self.post({"file": SimpleUploadedFile("lease.pdf", bad,
                                                      content_type="application/pdf")},
                          fmt="multipart")
        self.assertIn(d["ai_state"], ("pdf_bad", "pdf_no_text"))
        self.assertEqual(d["charged"], 0)
        self.assert_clean(cap)

    def test_ledger_and_usage_rows_carry_only_the_feature_name(self):
        self.post({"text": CONTRACT_EN}, provider=fake_provider(ANSWER_EN))
        spend = CreditLedger.objects.filter(user=self.u, delta__lt=0)
        self.assertTrue(spend.exists())
        self.assertEqual(set(spend.values_list("note", flat=True)), {C.FEATURE})
        self.assertEqual(set(AIUsage.objects.values_list("feature", flat=True)), {C.FEATURE})
        self.rows_clean()


# ------------------------------------------------------------ PDF text path
class PdfPathTests(_Base):
    LINES = ["This agreement shall renew automatically every year.",
             "A late fee of Tk 500 per day applies to the tenant.",
             "The landlord may terminate at any time without notice to you."]

    def up(self, data, **extra):
        body = {"file": SimpleUploadedFile("lease.pdf", data, content_type="application/pdf")}
        body.update(extra)
        return body

    def test_pdf_priced_per_real_page_then_charged_at_the_shown_price(self):
        data = pdf_bytes(self.LINES, pages=3)
        start = self.bal()
        q = self.post(self.up(data, dry_run="1"), fmt="multipart")
        self.assertEqual((q["source"], q["pages"], q["ai_state"]), ("pdf", 3, "quote"))
        self.assertGreaterEqual(q["credits_needed"], 15)          # 5 a page at least
        self.assertEqual(self.bal(), start)
        d409 = self.post(self.up(data, expected_credits=str(q["credits_needed"] - 1)),
                         fmt="multipart", status=409)
        self.assertEqual(d409["ai_state"], "price_changed")
        seen = []
        d = self.post(self.up(data, expected_credits=str(q["credits_needed"])), fmt="multipart",
                      provider=fake_provider(ANSWER_EN, seen=seen))
        self.assertEqual((d["ai_state"], d["charged"]), ("used", q["credits_needed"]))
        self.assertIn("renew automatically", seen[0]["prompt"])
        self.assertEqual(self.bal(), start - q["credits_needed"])

    def test_pdf_short_balance_402(self):
        poor = mk("01711359003", "Poor2")
        d = self.post(self.up(pdf_bytes(self.LINES)), client=cl(poor, "en"), fmt="multipart",
                      status=402)
        self.assertEqual((d["ai_state"], d["charged"]), ("credits", 0))

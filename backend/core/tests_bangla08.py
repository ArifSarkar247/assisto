"""bangla-08: Bangla wording of quality-board row 8 (business ledger "খাতা",
dues reminders "তাগাদা", invoices, books of account).

Every Bangla reply / message / push these servers send must:
  - carry no English words (allowed names: Assisto, bKash, Nagad, SMS, BIN,
    NBR, VAT, STOP, TrxID, PDF),
  - carry no raw {placeholders} after formatting,
  - write numbers in Bangla digits (the taka sign ৳ stays),
  - be full sentences: a body that has a sentence mark ends with । or ?
Money meaning is pinned too: amounts, who owes whom and the pay-to number
are the same as before.
"""
import ast
import re
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.test import SimpleTestCase

from . import invoice_views as IV
from . import ledger2_views as L2V
from . import ledger_entry_views as LEV
from . import ledger_views as LV
from . import tagada_cron as TC
from . import tagada_engine as TE
from .logic import business_khata as K

CORE = Path(__file__).resolve().parent
WEB = CORE.parent / "web"
BN_CHAR = re.compile(r"[ঀ-৿]")
LATIN_DIGIT = re.compile(r"[0-9]")
ALLOWED = {"Assisto", "bKash", "Nagad", "SMS", "BIN", "NBR", "VAT", "STOP", "TrxID", "PDF"}


def latin_words(s):
    s = re.sub(r"%\(\w+\)s|%s|%d|\{[^}]*\}", "", s)
    return [w for w in re.findall(r"[A-Za-z]{2,}", s) if w not in ALLOWED]


def sentence_ok(s):
    s = s.strip()
    if "।" not in s and "?" not in s:
        return True            # a title / label, not a sentence body
    return s.endswith("।") or s.endswith("?")


def bn_constants(path):
    """Every Bangla string literal in a module (docstrings left out)."""
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    docs = {id(n.value) for n in ast.walk(tree)
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)}
    return [n.value for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and id(n) not in docs and BN_CHAR.search(n.value)]


class _Bn:
    def assert_bn(self, s, what=""):
        self.assertTrue(BN_CHAR.search(s), (what, s))
        self.assertEqual(latin_words(s), [], (what, s))
        self.assertNotIn("{", s, (what, s))
        self.assertTrue(sentence_ok(s), (what, s))


class TagadaMessagesBn(_Bn, SimpleTestCase):
    """The reminder texts a customer actually receives (WhatsApp / SMS / app)."""

    def test_every_preset_reads_as_bangla(self):
        for preset in K.TAGADA_PRESETS:
            bn = K.tagada_message({"name": "রহিম"}, 50000, shop_name="করিম স্টোর",
                                  preset=preset, lang="bn")
            self.assert_bn(bn, preset)
            self.assertIn("৳৫০০.০০", bn)                   # the amount, Bangla digits
            self.assertIsNone(LATIN_DIGIT.search(bn), bn)
            self.assertTrue(bn.endswith("।"), bn)

    def test_pay_to_line_names_the_wallet_in_bangla(self):
        for method, bn_name in (("bKash", "বিকাশ"), ("Nagad", "নগদ"), ("Rocket", "রকেট")):
            hint = {"method": method, "number": "01700000000"}
            bn = K.tagada_message({"name": "রহিম"}, 50000, shop_name="করিম স্টোর",
                                  pay_hint=hint, lang="bn")
            self.assertIn(" পরিশোধ: %s ০১৭০০০০০০০০।" % bn_name, bn)
            self.assertNotIn(method, bn)
            self.assert_bn(bn, method)
            en = K.tagada_message({"name": "Rahim"}, 50000, shop_name="Karim Store",
                                  pay_hint=hint, lang="en")
            self.assertIn("Pay to %s: 01700000000." % method, en)   # English unchanged

    def test_pay_line_does_not_grow_the_sms(self):
        # same length as the old " পরিশোধ: bKash …" so no extra SMS part
        hint = {"method": "bKash", "number": "01700000000"}
        new = K._pay_hint_text(hint, "bn")
        self.assertLessEqual(len(new), len(" পরিশোধ: bKash ০১৭০০০০০০০০।"))

    def test_due_added_courtesy_message(self):
        bn = K.entry_added_message({"name": "রহিম"}, {"direction": "gave", "amount": 500},
                                   "করিম স্টোর", lang="bn")
        self.assertTrue(bn.startswith("রহিম, করিম স্টোর-এ আপনার খাতায় ৳"), bn)
        self.assertTrue(bn.endswith("বাকি যোগ হলো।"), bn)
        nameless = K.entry_added_message({"name": ""}, {"direction": "gave", "amount": 500},
                                         "করিম স্টোর", lang="bn")
        self.assertFalse(nameless.startswith(","), nameless)
        self.assert_bn(nameless)

    def test_sms_not_ready_reason(self):
        d = K.share_descriptor("sms", "8801700000000", "x", sms_enabled=False)
        self.assert_bn(d["reason"]["bn"])
        self.assertNotIn("প্রদানকারী কী", d["reason"]["bn"])

    def test_balance_lines_keep_who_owes_whom(self):
        self.assertEqual(K._owes_label(100, K.CUSTOMER)["bn"], "গ্রাহক আপনাকে দেবে")
        self.assertEqual(K._owes_label(-100, K.CUSTOMER)["bn"], "আপনি গ্রাহককে দেবেন")
        self.assertEqual(K._owes_label(100, K.SUPPLIER)["bn"], "আপনি সাপ্লায়ারকে দেবেন")
        self.assertEqual(K._owes_label(-100, K.SUPPLIER)["bn"], "সাপ্লায়ার আপনাকে দেবে")
        self.assertEqual(K.balance_status(0, K.CUSTOMER)["bn"], "কোনো বাকি নেই")
        self.assertEqual(K.balance_status(150000, K.CUSTOMER)["bn"], "বাকি ৳১৫০০.০০")
        self.assertEqual(K.balance_status(150000, K.SUPPLIER)["bn"], "দেনা ৳১৫০০.০০")
        self.assertEqual(K.balance_status(-150000, K.CUSTOMER)["bn"], "অগ্রিম ৳১৫০০.০০")

    def test_every_literal(self):
        for s in bn_constants(CORE / "logic" / "business_khata.py"):
            if s.startswith("(?i)"):
                continue                                 # the money-parser regex
            self.assertEqual(latin_words(s), [], s)


class TagadaRefusalsBn(_Bn, SimpleTestCase):
    """Every refusal the shop owner (or the customer) sees when a reminder
    cannot go: plain Bangla, the app's own words (হোয়াটসঅ্যাপ, দাওয়াত,
    ব্যালেন্স), full sentences."""

    def test_every_reason(self):
        for reason, (_st, bn, _en) in TE.REASONS.items():
            self.assert_bn(bn, reason)
            self.assertTrue(bn.endswith("।"), (reason, bn))
            self.assertIsNone(LATIN_DIGIT.search(bn), (reason, bn))
            self.assertNotIn("WhatsApp", bn, reason)
            self.assertNotIn("ব্যালান্স", bn, reason)
            self.assertNotIn("গেটওয়ে", bn, reason)
        _st, body = TE.reason_body("no_such_reason", "bn")
        self.assert_bn(body["detail"])

    def test_engine_literals(self):
        for s in bn_constants(CORE / "tagada_engine.py"):
            self.assertEqual(latin_words(s), [], s)
            self.assertNotIn("WhatsApp", s)


class TagadaOwnerPushBn(_Bn, SimpleTestCase):
    """The scheduled-reminder push to the shop owner when Assisto could not
    send it by itself: one Bangla sentence per part, never a raw reason id."""

    def _push(self, reason):
        from . import push as P
        sent = []
        party = SimpleNamespace(name="রহিম", id=5)
        with mock.patch.object(P, "push_to_user", side_effect=lambda *a, **k: sent.append(a) or 1):
            TC._push_owner(object(), party, 50000, SimpleNamespace(id=9), reason=reason)
        return sent[0]

    def test_reason_line(self):
        reasons = set(TC._REASON_BN) | {"daily_limit", "quiet_hours", "guard_over",
                                       "too_long", "customer_daily_cap", "made_up_reason"}
        for reason in reasons:
            a = self._push(reason)
            title_bn, body_bn = a[2], a[4]
            self.assert_bn(title_bn, reason)
            self.assert_bn(body_bn, reason)
            self.assertTrue(body_bn.endswith("।"), (reason, body_bn))
            self.assertIn("৳৫০০.০০", body_bn)
            self.assertNotIn(reason, body_bn)            # never the raw id
        plain = self._push("")
        self.assertEqual(plain[4], "৳৫০০.০০ বাকি — এক ট্যাপে তাগাদা পাঠান।")

    def test_reason_names(self):
        for reason, bn in TC._REASON_BN.items():
            self.assertEqual(latin_words(bn), [], (reason, bn))
            self.assertNotIn("ব্যালান্স", bn)


class LedgerErrorsBn(_Bn, SimpleTestCase):
    """Books of account / entries / year close: every error in Bangla."""

    def test_every_error(self):
        for mod in (LV, LEV, L2V):
            for code, (bn, _en) in mod._ERR.items():
                self.assert_bn(bn, (mod.__name__, code))
                self.assertTrue(bn.endswith("।"), (code, bn))
                self.assertIsNone(LATIN_DIGIT.search(bn), (code, bn))

    def test_cash_and_nagad_are_not_mixed_up(self):
        bn = LEV._ERR["bad_account"][0]
        self.assertIn("হাতে নগদ", bn)
        self.assertIn("নগদ (মোবাইল)", bn)

    def test_date_format_hint_in_bangla(self):
        self.assertNotIn("YYYY", LV._ERR["bad_date"][0])


class InvoiceAndDuePageBn(_Bn, SimpleTestCase):
    """Invoice API refusals, the QR check page and the customer's due page."""

    def test_invoice_refusals(self):
        lits = bn_constants(CORE / "invoice_views.py")
        self.assertTrue(lits)
        for s in lits:
            self.assert_bn(s)
            self.assertIsNone(LATIN_DIGIT.search(s), s)
        src = (CORE / "invoice_views.py").read_text(encoding="utf-8")
        self.assertNotIn("টেমপ্লেট ঠিক নেই", src)
        self.assertIn("ক্লায়েন্টের BIN ঠিক নেই", src)          # same word as the app

    def test_due_page_and_verify_page(self):
        from web import views_invoice as VI
        from web import views_khata_due as KD
        for txt in (KD.TXT["bn"], VI.TXT["bn"]):
            for key, s in txt.items():
                self.assertEqual(latin_words(s), [], (key, s))
                self.assertNotIn("{", s)
                self.assertTrue(sentence_ok(s), (key, s))
                if key != "bin":
                    self.assertTrue(BN_CHAR.search(s), (key, s))
        self.assertEqual(KD.TXT["bn"]["bal"], "ব্যালেন্স")
        self.assertNotIn("Send Money", KD.TXT["bn"]["pay_note"])

    def test_due_link_texts(self):
        for s in bn_constants(CORE / "khata_duelink.py"):
            self.assertEqual(latin_words(s), [], s)


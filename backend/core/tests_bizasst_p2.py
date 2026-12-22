"""biz-assistant P2 #8 (board rows 14 AI sales, 15 CRM, 25 COD, 26 booking bot).

Failures hunted with the CI fakes (the fake Graph API server + Meta-signed
webhooks + the fake AI provider from tests_bizsales_proof — no keys, no
money, no network). Each class names the real failure it pins:

  G_InventedOffers   an AI draft that invents a discount / "buy 2 get 1
                     free" / a coupon / a free gift (no number >= 10, so
                     the number check let it through) reaches the customer.
  H_StockClaims      an AI draft says an OUT-OF-STOCK product is available
                     when it names the product the way people do (one word
                     of the catalogue name), not the full catalogue name.
  I_CodStock         a COD yes on a photo DRAFT order (stock never taken)
                     confirms it WITHOUT taking stock (oversell); a COD no /
                     no-reply / owner cancel on it ADDS stock that was
                     never taken (phantom stock).
  J_CodSweep         the per-minute COD sweep only looked at the first
                     `limit` confirmation rows INCLUDING closed ones, so
                     once a shop had many answered questions, open ones
                     were never reminded / cancelled.
  K_ApproveOnce      the owner double-tapping "Approve" (two requests with
                     the same pending row) sent the reply twice and
                     charged the AI reply twice.
  L_WebhookRetries   Meta redelivering the same "yes" (and the customer
                     tapping it twice) never makes a second order or takes
                     stock twice; rule replies cost 0 credits.
  M_BookingDhaka     the chat booking bot via the real webhook: "আজ" just
                     after midnight Dhaka (still the day before in UTC) is
                     the Dhaka day; two chats racing for the last seat →
                     one booking, the other is offered new times.
"""
import json
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from unittest import mock

from django.utils import timezone

from core import bizagent_cod as COD
from core import bizagent_service as S
from core.logic import bizagent as BZ
from core.models import ChatThread, Message, Order, Product, SellerAgent

from .tests_bizsales_proof import (API, CUST_ADDR, CUST_NAME, CUST_PHONE, META_URL, PAGE_A,
                                   PSID_A1, PSID_A2, FakeGraph, FakeLLM, ProofBase, _ms, latin)


class ScriptLLM(FakeLLM):
    """The proof fake, but the next reply can be scripted (a model that
    misbehaves in one exact way)."""

    def __init__(self):
        super().__init__()
        self.script = None

    def __call__(self, key, model, system, prompt, max_tokens, history=None):
        if self.script is None:
            return super().__call__(key, model, system, prompt, max_tokens, history)
        blob = "%s\n%s\n%s" % (system, prompt, json.dumps(history or [], ensure_ascii=False))
        self.calls.append({"system": system, "prompt": prompt, "history": list(history or []),
                           "blob": blob})
        return json.dumps({"reply": self.script, "confidence": 0.95}, ensure_ascii=False), 120, 40


class P2Base(ProofBase):
    def setUp(self):
        super().setUp()
        self.llm2 = ScriptLLM()
        p = mock.patch("core.ai._call_anthropic", self.llm2)
        p.start()
        self.addCleanup(p.stop)
        self.llm = self.llm2

    def ai_turn(self, script, question, mid, shop=None, psid=PSID_A1):
        """One customer question that goes to the AI, with a scripted draft.
        Returns (texts Meta received, the newest outbound row)."""
        shop = shop or self.a
        self.llm2.script = script
        out = self.say(shop, psid, question, mid)
        self.assertGreaterEqual(len(self.llm2.calls), 1, "the AI path was not used")
        return out


# ====================================================================== G
class G_InventedOffers(P2Base):
    Q = "Is the panjabi fabric comfortable for summer heat?"

    def _held(self, out, bad):
        for t in out:
            self.assertNotIn(bad, latin(t).lower(), "an invented offer reached the customer")
        self.assertTrue(Message.objects.filter(thread__business=self.a["biz"],
                                               status="pending_approval").exists(),
                        "the invented offer was not held for the owner")

    def test_small_percent_discount_is_held(self):
        out = self.ai_turn("Panjabi costs ৳1200. Today only you get 5% discount!", self.Q, "mid.G1")
        self._held(out, "5%")

    def test_bangla_buy_two_get_one_free_is_held(self):
        out = self.ai_turn("পাঞ্জাবির দাম ৳১২০০। ২টা নিলে ১টা ফ্রি!", "পাঞ্জাবির কাপড় কেমন? গরমে আরাম?",
                           "mid.G2")
        self._held(out, "ফ্রি")

    def test_coupon_and_gift_are_held(self):
        out = self.ai_turn("Panjabi is ৳1200. Use coupon code EID for a special discount and a "
                           "free gift.", self.Q, "mid.G3")
        self._held(out, "coupon")

    def test_shop_written_offer_may_be_repeated(self):
        """An offer the SHOP itself wrote (its catalogue text) is not invented."""
        Product.objects.filter(pk=self.a["p"][0].pk).update(
            description="Eid offer: 5% discount on this panjabi.")
        out = self.ai_turn("Panjabi costs ৳1200, and with the Eid offer you get 5% discount.",
                           self.Q, "mid.G4")
        self.assertIn("5%", out[-1])
        self.assertFalse(Message.objects.filter(thread__business=self.a["biz"],
                                                status="pending_approval").exists())

    def test_plain_true_answer_still_sent(self):
        out = self.ai_turn("Panjabi costs ৳1200. It is light cotton.", self.Q, "mid.G5")
        self.assertIn("1200", latin(out[-1]))


# ====================================================================== H
class H_StockClaims(P2Base):
    def test_out_of_stock_product_said_available_by_short_name(self):
        # Lungi (৳450) has stock 0 in shop A
        out = self.ai_turn("Yes, the lungi is available now at ৳450.",
                           "Is the lungi fabric soft for summer heat?", "mid.H1")
        for t in out:
            self.assertNotIn("available", t.lower(), "an out-of-stock product was sold as available")
        self.assertTrue(Message.objects.filter(thread__business=self.a["biz"],
                                               status="pending_approval").exists())

    def test_in_stock_product_said_available_is_fine(self):
        out = self.ai_turn("Yes, the panjabi is available now at ৳1200.",
                           "Is the panjabi fabric comfortable for summer heat?", "mid.H2")
        self.assertIn("available", out[-1].lower())


# ====================================================================== I
class I_CodStock(P2Base):
    def _chat(self):
        self.say(self.a, PSID_A1, "হ্যালো", "mid.I0")
        return ChatThread.objects.get(seller_channel=self.a["ms"], external_user_id=PSID_A1)

    def _photo_draft(self, t, qty=1):
        """What bizagent_guard.image_draft_order makes: status new, stock
        UNTOUCHED, item source "image"."""
        p = self.a["p"][0]
        return Order.objects.create(
            user=self.a["user"], business=self.a["biz"], thread=t, customer_name=CUST_NAME,
            customer_phone=CUST_PHONE, address=CUST_ADDR, status="new", payment="cod",
            via_agent=True, channel="messenger", total=p.price * qty,
            items=[{"product_id": p.pk, "name": p.name, "qty": qty, "price": str(p.price),
                    "variant": "", "source": "image"}])

    def stock(self):
        return Product.objects.get(pk=self.a["p"][0].pk).stock

    def test_cod_yes_on_photo_draft_takes_stock(self):
        t = self._chat()
        o = self._photo_draft(t, qty=2)
        self.assertEqual(self.stock(), 10)
        self.assertTrue(COD.ask(o)["ok"])
        self.say(self.a, PSID_A1, "হ্যাঁ, পাঠান", "mid.I1", quick="COD_YES:%d" % o.pk)
        o.refresh_from_db()
        self.assertEqual(o.status, "confirmed")
        self.assertEqual(self.stock(), 8, "a confirmed COD order must take its stock")

    def test_cod_yes_on_photo_draft_when_sold_out_is_honest(self):
        t = self._chat()
        o = self._photo_draft(t, qty=2)
        Product.objects.filter(pk=self.a["p"][0].pk).update(stock=1)
        self.assertTrue(COD.ask(o)["ok"])
        out = self.say(self.a, PSID_A1, "হ্যাঁ, পাঠান", "mid.I2", quick="COD_YES:%d" % o.pk)
        o.refresh_from_db()
        self.assertEqual(o.status, "new", "never confirmed without stock")
        self.assertEqual(self.stock(), 1)
        self.assertNotIn("নিশ্চিত হয়েছে", out[-1])
        self.assertTrue(any("stock" in (p["body"] or "").lower() for p in self.pushes))

    def test_cod_no_on_photo_draft_adds_no_phantom_stock(self):
        t = self._chat()
        o = self._photo_draft(t, qty=2)
        self.assertTrue(COD.ask(o)["ok"])
        self.say(self.a, PSID_A1, "না", "mid.I3")
        o.refresh_from_db()
        self.assertEqual(o.status, "cancelled")
        self.assertEqual(self.stock(), 10, "stock that was never taken was added back")

    def test_cod_no_reply_on_photo_draft_adds_no_phantom_stock(self):
        t = self._chat()
        o = self._photo_draft(t, qty=3)
        self.assertTrue(COD.ask(o)["ok"])
        now = timezone.now()
        COD.sweep(now + COD.REMIND_AFTER + timedelta(minutes=1))
        COD.sweep(now + COD.REMIND_AFTER + COD.CANCEL_AFTER + timedelta(minutes=2))
        o.refresh_from_db()
        self.assertEqual(o.status, "cancelled")
        self.assertEqual(self.stock(), 10)

    def test_owner_cancel_of_photo_draft_adds_no_phantom_stock(self):
        t = self._chat()
        o = self._photo_draft(t, qty=2)
        r = self.a["api"].post(API + "/orders/%d/status" % o.pk, {"status": "cancelled"},
                               format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(self.stock(), 10)

    def test_owner_confirm_of_photo_draft_takes_stock(self):
        t = self._chat()
        o = self._photo_draft(t, qty=2)
        r = self.a["api"].post(API + "/orders/%d/status" % o.pk, {"status": "confirmed"},
                               format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(self.stock(), 8)
        # and cancelling the confirmed order gives exactly that back
        r = self.a["api"].post(API + "/orders/%d/status" % o.pk, {"status": "cancelled"},
                               format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(self.stock(), 10)

    def test_reserved_order_still_restocks(self):
        """A website / quote order took its stock at creation: no → back."""
        t = self._chat()
        p = self.a["p"][0]
        Product.objects.filter(pk=p.pk).update(stock=8)
        o = Order.objects.create(
            user=self.a["user"], business=self.a["biz"], thread=t, customer_name=CUST_NAME,
            customer_phone=CUST_PHONE, address=CUST_ADDR, status="new", payment="cod",
            items=[{"product_id": p.pk, "name": p.name, "qty": 2, "price": str(p.price)}],
            total=p.price * 2, channel="website")
        self.assertTrue(COD.ask(o)["ok"])
        self.say(self.a, PSID_A1, "না", "mid.I4")
        self.assertEqual(self.stock(), 10)


# ====================================================================== J
class J_CodSweep(P2Base):
    def test_open_question_behind_many_answered_ones_is_still_reminded(self):
        self.say(self.a, PSID_A1, "হ্যালো", "mid.J0")
        t = ChatThread.objects.get(seller_channel=self.a["ms"], external_user_id=PSID_A1)
        p = self.a["p"][0]

        def order():
            return Order.objects.create(
                user=self.a["user"], business=self.a["biz"], thread=t, customer_name=CUST_NAME,
                customer_phone=CUST_PHONE, address=CUST_ADDR, status="new", payment="cod",
                items=[{"product_id": p.pk, "name": p.name, "qty": 1, "price": str(p.price)}],
                total=p.price, channel="website")
        for _ in range(3):           # three already-answered questions (older rows)
            o = order()
            self.assertTrue(COD.ask(o)["ok"])
            Order.objects.filter(pk=o.pk).update(status="confirmed")
            m = COD._asks(o).first()
            m.meta = dict(m.meta, cod_stage="confirmed")
            m.save(update_fields=["meta"])
        o = order()
        self.assertTrue(COD.ask(o)["ok"])
        n = COD.sweep(timezone.now() + COD.REMIND_AFTER + timedelta(minutes=1), limit=2)
        self.assertEqual(n, 1, "the open question was never reached")
        self.assertEqual(COD._asks(o).first().meta["cod_stage"], "reminded")


# ====================================================================== K
class K_ApproveOnce(P2Base):
    def test_double_tap_approve_sends_and_charges_once(self):
        self.say(self.a, PSID_A1, "হ্যালো", "mid.K0")
        t = ChatThread.objects.get(seller_channel=self.a["ms"], external_user_id=PSID_A1)
        m = S._queue_approval(t, "Panjabi costs ৳1200.", BZ.RISK_LOW_CONF, source="ai")
        ag = SellerAgent.objects.get(business=self.a["biz"])
        used0 = ag.replies_used
        stale = Message.objects.get(pk=m.pk)          # the second tap's copy
        n0 = len(self.meta.sends(PAGE_A))
        r1 = self.a["api"].post(API + "/approvals/%d/approve" % m.pk, {}, format="json")
        self.assertEqual(r1.status_code, 200, r1.content)
        r2 = S.approve(stale)                           # the racing request
        self.assertFalse(r2["ok"])
        self.assertEqual(len(self.meta.sends(PAGE_A)), n0 + 1, "the reply was sent twice")
        ag.refresh_from_db()
        self.assertEqual(ag.replies_used, used0 + 1, "the AI reply was charged twice")


# ====================================================================== L
class L_WebhookRetries(P2Base):
    def test_redelivered_and_double_tapped_yes_make_one_order(self):
        p = self.a["p"][0]
        self.say(self.a, PSID_A1, "Panjabi nibo. nam: Rafiq, mobile 01912345678, thikana: "
                 "Sector 4, Uttara, Dhaka", "mid.L1")
        self.assertEqual(Order.objects.count(), 0)
        raw = _ms(PAGE_A, PSID_A1, "mid.L2", "হ্যাঁ")
        for _ in range(3):                              # Meta retries the same event
            self.assertEqual(self.hook(META_URL, raw).status_code, 200)
        self.say(self.a, PSID_A1, "হ্যাঁ", "mid.L3")     # the customer taps again
        self.assertEqual(Order.objects.filter(business=self.a["biz"]).count(), 1)
        self.assertEqual(Product.objects.get(pk=p.pk).stock, 9)
        ag = SellerAgent.objects.get(business=self.a["biz"])
        self.assertEqual(ag.replies_used, 0)             # rule flow: no credits
        inv = [q for q in self.meta.sends(PAGE_A) if "#%d" % Order.objects.get().pk
               in FakeGraph.text_of(q)]
        self.assertEqual(len(inv), 1, "the invoice was sent more than once")


# ====================================================================== M
class M_BookingDhaka(P2Base):
    def setUp(self):
        super().setUp()
        from core import booking_service as BKS
        from core.models import BookingPage, BookingService
        self.BKS = BKS
        biz = self.a["biz"]
        self.page = BKS.page_for(biz)
        BookingPage.objects.filter(pk=self.page.pk).update(
            enabled=True, chat_bot=True, auto_confirm=True, capacity=1, min_notice_min=0,
            weekly_hours={str(d): [["10:00", "12:00"]] for d in range(7)})
        self.page.refresh_from_db()
        self.svc = BookingService.objects.create(business=biz, name="Haircut", duration_min=60,
                                                 buffer_min=0, active=True)
        for target in ("core.booking_service.flag_on",):
            p = mock.patch(target, return_value=True)
            p.start()
            self.addCleanup(p.stop)

    def test_today_after_midnight_dhaka_and_race_for_last_seat(self):
        from core.logic import booking as L
        from core.models import Booking
        # 00:30 Dhaka on day D = 18:30 UTC on day D-1
        d = L.local(timezone.now()).date() + timedelta(days=2)
        now = datetime.combine(d, time(0, 30), tzinfo=L.TZ)
        with mock.patch("django.utils.timezone.now", return_value=now):
            o1 = self.say(self.a, PSID_A1, "আজ বুকিং করতে চাই", "mid.M1")
            o2 = self.say(self.a, PSID_A2, "আজ বুকিং করতে চাই", "mid.M2")
            # both are offered today's (Dhaka) 10:00 first
            day_bn = L.when_text("bn", datetime.combine(d, time(10, 0), tzinfo=L.TZ))
            self.assertIn(day_bn, o1[-1], o1)
            self.assertIn(day_bn, o2[-1], o2)
            for psid, mid in ((PSID_A1, "mid.M3"), (PSID_A2, "mid.M4")):
                self.say(self.a, psid, "১", mid)
            self.say(self.a, PSID_A1, "Rahim", "mid.M5")
            self.say(self.a, PSID_A2, "Karim", "mid.M6")
            self.say(self.a, PSID_A1, "01712345678", "mid.M7")
            self.say(self.a, PSID_A2, "01812345678", "mid.M8")
            a1 = self.say(self.a, PSID_A1, "হ্যাঁ", "mid.M9")
            a2 = self.say(self.a, PSID_A2, "হ্যাঁ", "mid.M10")
            # redelivery of the winning "yes" never books twice
            self.hook(META_URL, _ms(PAGE_A, PSID_A1, "mid.M9", "হ্যাঁ"))
        bs = list(Booking.objects.filter(business=self.a["biz"], status__in=L.ACTIVE))
        self.assertEqual(len(bs), 1, "double booking of a 1-seat slot")
        self.assertEqual(L.local(bs[0].start), datetime.combine(d, time(10, 0), tzinfo=L.TZ))
        self.assertIn("✅", a1[-1])
        self.assertNotIn("✅", a2[-1])
        self.assertIn(L.bot_slot_gone("bn"), a2[-1])

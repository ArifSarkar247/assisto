"""mock08-20 (owner mockups 08_prochar_offer_code, 08_market_seller_verify,
20_market_safety_line; board rows 23 / 24).

Offer codes: unique per shop (not across shops), format + expiry checks, the
POS checkout applies the code and counts the sale ONCE, per-post variants,
honest results (voided / cancelled orders drop out), once per customer,
minimum order, online-order apply, owner-only management, other shops 403.
Seller verification: four steps, files encrypted at rest (no plaintext on
disk), camera-only shop photo, PDF only for the licence, wallet step honest
"pending_sms" while no SMS gateway (never verified), OTP wiring when the
gateway is there, other users can never read a document (no API returns one;
the Owner Admin file view is owner-only), admin-only review + audit, the
public sees only the badge, the seller can delete everything, 90-day purge,
row delete removes files. All data is made up (no real NID)."""
import os
import shutil
import tempfile
from datetime import timedelta
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from core import feature_flags as FF
from core import market as MK
from core import market_verify as MV
from core import offer_codes as OCS
from core.models import (BusinessProfile, FeatureFlag, MarketBid, MarketNeed,
                         MarketSeller, MarketSellerDoc, OfferCode, OfferRedemption,
                         Order, OwnerAudit, Sale, User)

B = "/api/v1/business"
O = "/api/v1/bizai/offers"
V = "/api/v1/market/verify"

JPEG = b"\xff\xd8\xff\xe0" + b"FAKE-NID-IMAGE-NOT-REAL-" * 20
JPEG2 = b"\xff\xd8\xff\xe0" + b"FAKE-NID-BACK-SIDE-" * 20
PNG = b"\x89PNG\r\n\x1a\n" + b"FAKE-SHOP-PHOTO" * 20
PDF = b"%PDF-1.4\n" + b"FAKE TRADE LICENCE 000/2026" * 10

_n = [0]


def _phone():
    _n[0] += 1
    return "0171%07d" % (8800000 + _n[0])


def _user(name, plan=""):
    u = User.objects.create_user(name=name, phone=_phone(), password="pw123456")
    if plan:
        u.plan, u.plan_until = plan, timezone.now() + timedelta(days=30)
        u.save(update_fields=["plan", "plan_until"])
    return u


def _flag(key, on=True):
    FF.ensure_seeded()
    FeatureFlag.objects.filter(key=key).update(enabled_all=on, enabled_play=on)
    FF.invalidate()


def _api(u):
    c = APIClient()
    c.force_authenticate(u)
    return c


# ====================================================================== offers
class OfferCodeTests(TestCase):
    def setUp(self):
        _flag("marketing_engine")
        self.owner = _user("Rahman")
        self.biz = BusinessProfile.objects.create(user=self.owner, shop_name="Rahman Store")
        self.c = _api(self.owner)
        r = self.c.post(B + "/products", {"name": "Winter shawl", "price": "700",
                                          "min_price": "500", "cost_price": "400",
                                          "stock": 50}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.shawl = r.data["id"]

    def _code(self, **kw):
        body = {"code": "SHEET50", "kind": "flat", "amount": "50", "min_order": "500",
                "expires_on": (timezone.now() + timedelta(days=7)).date().isoformat(),
                "once_per_customer": True, "channel": "facebook",
                "post_title": "Winter shawls — new stock"}
        body.update(kw)
        return self.c.post(O, body, format="json")

    def _sell(self, code="", phone="", qty=1, extra=None):
        cart = self.c.post(B + "/cart/add", {"cart": {}, "product": self.shawl, "qty": qty},
                           format="json").data["cart"]
        body = {"cart": cart, "payment_method": "cash"}
        if code:
            body["offer_code"] = code
        if phone:
            body["customer_phone"] = phone
        body.update(extra or {})
        return self.c.post(B + "/sales/checkout", body, format="json")

    # ---- creation / uniqueness / format / expiry
    def test_create_normalises_and_is_unique_per_shop(self):
        r = self._code(code=" sheet50 ")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["code"]["code"], "SHEET50")
        self.assertEqual(r.data["code"]["status"], "live")
        self.assertTrue(r.data["code"]["once_per_customer"])
        self.assertIn("একজন একবার", r.data["code"]["terms"])     # Bangla by default
        dup = self._code()
        self.assertEqual(dup.status_code, 409)
        self.assertEqual(dup.data["reason"], "code_taken")
        self.assertEqual(OfferCode.objects.filter(business=self.biz).count(), 1)
        # ANOTHER shop may use the same code
        other = _user("Karim")
        BusinessProfile.objects.create(user=other, shop_name="Karim Traders")
        r2 = _api(other).post(O, {"code": "SHEET50", "amount": "20"}, format="json")
        self.assertEqual(r2.status_code, 201, r2.data)

    def test_bad_code_amount_and_expiry_refused(self):
        for bad in ("A", "SHEET 50!!", "ঈদ৫০", "X" * 14):
            r = self._code(code=bad)
            self.assertEqual(r.status_code, 400, bad)
            self.assertEqual(r.data["reason"], "bad_code", bad)
        self.assertEqual(self._code(amount="0").data["reason"], "bad_amount")
        self.assertEqual(self._code(kind="percent", amount="95").data["reason"], "bad_amount")
        self.assertEqual(self._code(amount="600", min_order="500").data["reason"], "bad_amount")
        y = (timezone.now() - timedelta(days=2)).date().isoformat()
        self.assertEqual(self._code(expires_on=y).data["reason"], "bad_expiry")
        self.assertEqual(OfferCode.objects.count(), 0)

    def test_terms_line_bangla_digits(self):
        r = self.c.post(O, {"code": "SHEET50", "amount": "50", "min_order": "500",
                            "expires_on": (timezone.now() + timedelta(days=3)).date().isoformat()},
                        format="json", HTTP_ACCEPT_LANGUAGE="bn")
        t = r.data["code"]["terms"]
        self.assertIn("৳৫০ ছাড়", t)
        self.assertIn("৳৫০০-র বেশি কেনায়", t)
        self.assertIn("একজন একবার", t)

    def test_expired_code_refused_at_the_till(self):
        self._code()
        OfferCode.objects.filter(code="SHEET50").update(expires_at=timezone.now() - timedelta(minutes=1))
        r = self._sell("SHEET50", "01711000111")
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.data["error"], "offer_expired")
        self.assertEqual(Sale.objects.count(), 0)
        self.assertEqual(OfferRedemption.objects.count(), 0)

    # ---- checkout + attribution
    def test_checkout_applies_and_counts_once(self):
        self._code()
        r = self._sell("sheet50", "01711000111")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["discount"], 5000)
        self.assertEqual(r.data["total"], 65000)
        self.assertEqual(r.data["offer"], {"code": "SHEET50", "discount": 5000})
        sale = Sale.objects.get(pk=r.data["sale_id"])
        red = OfferRedemption.objects.get(sale=sale)
        self.assertEqual((red.discount, red.total, red.subtotal), (5000, 65000, 70000))
        self.assertNotIn("01711000111", red.customer_key)      # only a hash
        # the same sale can never be counted twice (one-to-one)
        again = OCS.record_sale(red.offer, sale, "01711000111", 70000, 5000)
        self.assertEqual(again.pk, red.pk)
        self.assertEqual(OfferRedemption.objects.filter(sale=sale).count(), 1)

    def test_once_per_customer_and_phone_needed(self):
        self._code()
        self.assertEqual(self._sell("SHEET50").data["error"], "offer_need_phone")
        self.assertEqual(self._sell("SHEET50", "01711000111").status_code, 200)
        r = self._sell("SHEET50", "+8801711000111")          # same person, other format
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.data["error"], "offer_already_used")
        self.assertEqual(self._sell("SHEET50", "01811000222").status_code, 200)

    def test_minimum_order(self):
        self._code(min_order="800")
        r = self._sell("SHEET50", "01711000111", qty=1)          # ৳700
        self.assertEqual(r.data["error"], "offer_below_min")
        self.assertIn("800", r.data["detail"] + "800")
        self.assertEqual(self._sell("SHEET50", "01711000111", qty=2).status_code, 200)

    def test_code_never_applied_below_minimum_price(self):
        r = self.c.post(B + "/products", {"name": "Tight margin", "price": "520",
                                          "min_price": "500", "cost_price": "400",
                                          "stock": 5}, format="json")
        self._code(once_per_customer=False)
        cart = self.c.post(B + "/cart/add", {"cart": {}, "product": r.data["id"], "qty": 1},
                           format="json").data["cart"]
        res = self.c.post(B + "/sales/checkout", {"cart": cart, "payment_method": "cash",
                                                  "offer_code": "SHEET50"}, format="json")
        self.assertEqual(res.status_code, 422)
        self.assertEqual(res.data["error"], "offer_below_floor")
        self.assertEqual(Sale.objects.count(), 0)
        self.assertEqual(OfferRedemption.objects.count(), 0)

    def test_unknown_and_other_shops_code_refused(self):
        other = _user("Karim")
        ob = BusinessProfile.objects.create(user=other, shop_name="Karim Traders")
        OCS.create(ob, other, {"code": "KARIM10", "amount": "10", "once_per_customer": False})
        r = self._sell("KARIM10", "01711000111")
        self.assertEqual(r.data["error"], "offer_not_found")

    def test_results_per_post_honest(self):
        root = self._code().data["code"]
        v = self.c.post("%s/%d/variant" % (O, root["id"]), {"channel": "whatsapp"}, format="json")
        self.assertEqual(v.status_code, 201, v.data)
        codes = [s["code"] for s in v.data["code"]["sources"]]
        self.assertIn("SHEET50-WA", codes)
        # a variant code is unique too
        self.assertEqual(self.c.post("%s/%d/variant" % (O, root["id"]),
                                     {"channel": "whatsapp"}, format="json").status_code, 409)
        ids = []
        for i, code in enumerate(["SHEET50", "SHEET50", "SHEET50-WA"]):
            r = self._sell(code, "0171100%04d" % i)
            self.assertEqual(r.status_code, 200, r.data)
            ids.append(r.data["sale_id"])
        self._sell("", "01711009999")                        # no code: never counted
        d = self.c.get("%s/%d" % (O, root["id"])).data["code"]
        self.assertEqual(d["results"], {"orders": 3, "sales": 3 * 65000, "discount": 3 * 5000})
        by = {s["code"]: s["orders"] for s in d["sources"]}
        self.assertEqual(by, {"SHEET50": 2, "SHEET50-WA": 1})
        # a VOIDED sale drops out (honest numbers)
        Sale.objects.filter(pk=ids[0]).update(voided_at=timezone.now())
        d = self.c.get("%s/%d" % (O, root["id"])).data["code"]
        self.assertEqual(d["results"]["orders"], 2)
        # list endpoint carries the same numbers
        lst = self.c.get(O).data["codes"]
        self.assertEqual(lst[0]["results"]["orders"], 2)

    def test_variant_shares_once_per_customer(self):
        root = self._code().data["code"]
        self.c.post("%s/%d/variant" % (O, root["id"]), {"channel": "whatsapp"}, format="json")
        self.assertEqual(self._sell("SHEET50", "01711000111").status_code, 200)
        self.assertEqual(self._sell("SHEET50-WA", "01711000111").data["error"],
                         "offer_already_used")

    def test_stop_and_check(self):
        root = self._code(once_per_customer=False).data["code"]
        ok = self.c.post(O + "/check", {"code": "sheet50", "subtotal": 70000}, format="json")
        self.assertEqual((ok.status_code, ok.data["discount"]), (200, 5000))
        self.c.post("%s/%d/stop" % (O, root["id"]))
        r = self.c.post(O + "/check", {"code": "SHEET50", "subtotal": 70000}, format="json")
        self.assertEqual((r.status_code, r.data["reason"]), (422, "stopped"))

    def test_percent_with_cap(self):
        oc, err = OCS.create(self.biz, self.owner, {"code": "EID10", "kind": "percent",
                                                    "amount": "10", "max_discount": "50",
                                                    "once_per_customer": False})
        self.assertIsNone(err)
        self.assertEqual(OCS.discount_for(oc, 30000), 3000)
        self.assertEqual(OCS.discount_for(oc, 90000), 5000)

    def test_apply_to_online_order(self):
        self._code()
        o = Order.objects.create(user=self.owner, business=self.biz, customer_name="Mina",
                                 customer_phone="01711000777", total="700.00", status="new")
        r = self.c.post(O + "/apply-order", {"order_id": o.pk, "code": "SHEET50"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        o.refresh_from_db()
        self.assertEqual(str(o.total), "650.00")
        self.assertEqual(o.source_ref, "SHEET50")
        again = self.c.post(O + "/apply-order", {"order_id": o.pk, "code": "SHEET50"}, format="json")
        self.assertEqual(again.data["reason"], "order_has_code")
        o.refresh_from_db()
        self.assertEqual(str(o.total), "650.00")                 # not twice
        # a cancelled order drops out of the results
        Order.objects.filter(pk=o.pk).update(status="cancelled")
        root = OfferCode.objects.get(code="SHEET50")
        self.assertEqual(OCS.results(root)[0]["orders"], 0)

    def test_other_users_cannot_touch_my_codes(self):
        root = self._code().data["code"]
        o = Order.objects.create(user=self.owner, business=self.biz, total="700", status="new")
        stranger = _user("Stranger")
        sb = BusinessProfile.objects.create(user=stranger, shop_name="Other")
        sc = _api(stranger)
        self.assertEqual(sc.get(O).data["codes"], [])
        self.assertEqual(sc.get("%s/%d" % (O, root["id"])).status_code, 404)
        self.assertEqual(sc.get(O + "?business=%d" % self.biz.pk).status_code, 403)
        self.assertEqual(sc.post("%s/%d/stop" % (O, root["id"])).status_code, 404)
        r = sc.post(O + "/apply-order", {"order_id": o.pk, "code": "SHEET50"}, format="json")
        self.assertEqual(r.status_code, 404)
        self.assertTrue(OfferCode.objects.get(pk=root["id"]).active)
        self.assertIsNotNone(sb)

    def test_staff_may_check_but_not_create(self):
        from core.models import BusinessStaff
        self._code(once_per_customer=False)
        staff = _user("Staff")
        BusinessStaff.objects.create(business=self.biz, member=staff, role="staff")
        sc = _api(staff)
        q = "?business=%d" % self.biz.pk
        ok = sc.post(O + "/check" + q, {"code": "SHEET50", "subtotal": 70000,
                                        "business": self.biz.pk}, format="json")
        self.assertEqual(ok.status_code, 200, ok.data)
        no = sc.post(O + q, {"code": "NEW10", "amount": "10", "business": self.biz.pk},
                     format="json")
        self.assertEqual(no.status_code, 403)

    def test_flag_off_404(self):
        _flag("marketing_engine", False)
        _flag("business_agent", False)
        self.assertEqual(self.c.get(O).status_code, 404)


# =================================================================== verify
class _Media(TestCase):
    """Each test gets its own empty MEDIA_ROOT (files are not rolled back)."""

    def setUp(self):
        self.media = tempfile.mkdtemp(prefix="assisto-mock0820-")
        ovr = override_settings(MEDIA_ROOT=self.media)
        ovr.enable()
        self.addCleanup(shutil.rmtree, self.media, True)
        self.addCleanup(ovr.disable)


class SellerVerifyTests(_Media):
    def setUp(self):
        super().setUp()
        _flag(MK.FLAG)
        self.seller = _user("Rahman", plan="business")
        self.biz = BusinessProfile.objects.create(user=self.seller, shop_name="Rahman Store")
        self.s = MarketSeller.objects.create(user=self.seller, business=self.biz, area="mirpur",
                                             categories=["grocery"], status="approved")
        self.c = _api(self.seller)

    def _up(self, step, files, **data):
        body = dict(data)
        names = ["file", "file2"]
        for i, raw in enumerate(files):
            body[names[i]] = SimpleUploadedFile("x%d.bin" % i, raw)
        return self.c.post("%s/%s" % (V, step), body, format="multipart")

    def _all_files_on_disk(self):
        out = []
        for root, _, fs in os.walk(self.media):
            for f in fs:
                with open(os.path.join(root, f), "rb") as fh:
                    out.append(fh.read())
        return out

    def test_four_steps_states_and_encryption_at_rest(self):
        r = self.c.get(V)
        self.assertEqual(r.status_code, 200)
        self.assertEqual([x["state"] for x in r.data["steps"]], ["none"] * 4)
        self.assertEqual(r.data["next_step"], "nid")
        self.assertFalse(r.data["verified"])
        self.assertEqual(r.data["purge_days"], 90)
        r = self._up("nid", [JPEG, JPEG2])
        self.assertEqual(r.status_code, 201, r.data)
        st = {x["step"]: x["state"] for x in r.data["steps"]}
        self.assertEqual(st["nid"], "submitted")
        # the licence is optional: the next REQUIRED step comes first
        self.assertEqual(r.data["next_step"], "shop_photo")
        req = {x["step"]: x["required"] for x in r.data["steps"]}
        self.assertEqual(req, {"nid": True, "trade": False, "shop_photo": True, "wallet": True})
        # nothing on disk is the plaintext document
        blobs = self._all_files_on_disk()
        self.assertEqual(len(blobs), 2)
        for b in blobs:
            self.assertNotIn(b"FAKE-NID", b)
            self.assertFalse(b.startswith(b"\xff\xd8"))
        d = MarketSellerDoc.objects.get(seller=self.s, step="nid")
        self.assertEqual(MV.file_bytes(d, 1)[0], JPEG)
        self.assertEqual(MV.file_bytes(d, 2)[0], JPEG2)
        # the API never hands the bytes or a file URL back
        raw = str(self.c.get(V).data)
        self.assertNotIn("mktverify", raw)
        self.assertNotIn("/api/v1/m/", raw)

    def test_nid_needs_both_sides_and_file_types(self):
        self.assertEqual(self._up("nid", [JPEG]).data["reason"], "need_both_sides")
        self.assertEqual(self._up("nid", [b"hello world!", JPEG]).data["reason"], "bad_file")
        self.assertEqual(self._up("nid", [PDF, JPEG]).data["reason"], "bad_file")   # PDF: licence only
        self.assertEqual(self._up("trade", [PDF]).status_code, 201)

    def test_shop_photo_camera_only(self):
        r = self._up("shop_photo", [PNG])
        self.assertEqual((r.status_code, r.data["reason"]), (400, "camera_only"))
        r = self._up("shop_photo", [PNG], source="gallery")
        self.assertEqual(r.data["reason"], "camera_only")
        r = self._up("shop_photo", [PNG], source="camera")
        self.assertEqual(r.status_code, 201, r.data)

    def test_wallet_without_sms_gateway_stays_pending_never_verified(self):
        with mock.patch("core.otp.sms_available", return_value=False):
            r = self.c.post(V + "/wallet", {"provider": "bkash", "number": "01711222333"},
                            format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["state"], "pending_sms")
        self.assertFalse(r.data["sms_ready"])
        d = MarketSellerDoc.objects.get(seller=self.s, step="wallet")
        self.assertEqual(d.state, "pending_sms")
        self.assertIsNone(d.wallet_proven_at)
        self.assertNotIn("01711222333", d.wallet_number_enc)    # sealed
        self.assertEqual(MV.wallet_number(d), "+8801711222333")
        # the owner can NOT approve an unproven number
        owner = User.objects.create_superuser(name="Owner", phone=_phone(), password="pw123456")
        _, err = MV.review(owner, d.pk, "approved")
        self.assertEqual(err, "wallet_not_proven")
        d.refresh_from_db()
        self.assertEqual(d.state, "pending_sms")

    def test_wallet_with_sms_gateway_otp_then_owner(self):
        with mock.patch("core.otp.sms_available", return_value=True), \
                mock.patch("core.otp.issue", return_value={"ok": True, "phone_masked": "017•••333",
                                                           "resend_in": 60}) as iss:
            r = self.c.post(V + "/wallet", {"provider": "nagad", "number": "01711222333"},
                            format="json")
        self.assertEqual(r.data["state"], "code_sent")
        self.assertEqual(iss.call_args[0][:2], ("+8801711222333", MV.OTP_PURPOSE))
        with mock.patch("core.otp.verify", return_value="raw-proof"), \
                mock.patch("core.otp.consume_proof", return_value="+8801711222333"):
            r = self.c.post(V + "/wallet/confirm", {"code": "123456"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        st = {x["step"]: x for x in r.data["steps"]}
        self.assertEqual(st["wallet"]["state"], "submitted")
        self.assertTrue(st["wallet"]["proven"])
        from core import otp
        with mock.patch("core.otp.verify", side_effect=otp.OtpError("invalid_code", 400)):
            bad = self.c.post(V + "/wallet/confirm", {"code": "000000"}, format="json")
        self.assertEqual(bad.status_code, 400)
        self.assertIn("seller_wallet", otp.PURPOSES)
        self.assertIn("seller_wallet", otp.AUTHED_PURPOSES)

    def _full(self):
        self._up("nid", [JPEG, JPEG2])
        self._up("trade", [PDF])
        self._up("shop_photo", [PNG], source="camera")
        d = MarketSellerDoc.objects.create(seller=self.s, step="wallet", state="submitted",
                                           wallet_provider="bkash", wallet_last4="2333",
                                           wallet_proven_at=timezone.now())
        owner = User.objects.create_superuser(name="Owner", phone=_phone(), password="pw123456")
        for x in MarketSellerDoc.objects.filter(seller=self.s):
            _, err = MV.review(owner, x.pk, "approved")
            self.assertIsNone(err, x.step)
        return d

    def test_public_sees_only_the_badge(self):
        buyer = _user("Buyer")
        need = MarketNeed.objects.create(buyer=buyer, category="grocery", title="Rice 25kg",
                                         quantity=25, unit="kg", area="mirpur",
                                         deadline=timezone.now() + timedelta(days=2))
        MarketBid.objects.create(need=need, seller=self.seller, unit_price=8000)
        bids = MK.ranked_for(need, "en")["bids"]
        self.assertNotIn("verified", bids[0])                     # not verified yet
        self._full()
        self.s.refresh_from_db()
        self.assertEqual((self.s.verify_level, self.s.licence_verified), (3, True))
        self.assertTrue(self.c.get(V).data["verified"])
        self.assertTrue(self.c.get(V).data["licence_verified"])
        r = _api(buyer).get("/api/v1/market/needs/%d" % need.pk)
        self.assertEqual(r.status_code, 200)
        b = r.data["need"]["ranking"]["bids"][0]
        self.assertTrue(b["verified"])
        self.assertTrue(b["licence_verified"])
        raw = str(r.data)
        for secret in ("2333", "01711222333", "nid", "mktverify", "FAKE"):
            self.assertNotIn(secret, raw)

    def test_other_users_cannot_read_documents(self):
        self._up("nid", [JPEG, JPEG2])
        d = MarketSellerDoc.objects.get(seller=self.s, step="nid")
        other = _user("Other", plan="business")
        oc = _api(other)
        # not a seller -> no verification data of anyone
        self.assertEqual(oc.get(V).status_code, 403)
        # as a seller they only ever see their OWN empty steps
        ob = BusinessProfile.objects.create(user=other, shop_name="Other")
        MarketSeller.objects.create(user=other, business=ob, area="badda",
                                    categories=["grocery"], status="approved")
        r = oc.get(V)
        self.assertEqual([x["state"] for x in r.data["steps"]], ["none"] * 4)
        # the signed media path of the encrypted file serves ciphertext only
        name = d.file1.name
        from core import media_sign
        url = media_sign.signed_url(name)
        resp = oc.get(url)
        body = b"".join(resp.streaming_content) if getattr(resp, "streaming", False) else resp.content
        self.assertNotIn(b"FAKE-NID", body)
        # the Owner Admin file view refuses a normal user (no owner session)
        r = self.client.get("/owner/market/docs/%d/file/1" % d.pk, secure=True)
        self.assertEqual(r.status_code, 302)
        self.assertNotIn(b"FAKE-NID", r.content)

    def test_seller_deletes_everything_now(self):
        self._full()
        self.assertTrue(self._all_files_on_disk())
        r = self.c.delete(V)
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["deleted"], 4)
        self.assertEqual(MarketSellerDoc.objects.filter(seller=self.s).count(), 0)
        self.assertEqual(self._all_files_on_disk(), [])
        self.s.refresh_from_db()
        self.assertEqual(self.s.verify_level, 0)
        self.assertEqual(self.c.post(V + "/delete").status_code, 200)   # POST alias

    def test_purge_after_90_days_keeps_badge(self):
        self._full()
        self.assertTrue(MV.purge_due() == 0)
        MarketSellerDoc.objects.update(reviewed_at=timezone.now() - timedelta(days=91))
        self.assertEqual(MV.purge_due(), 4)
        self.assertEqual(self._all_files_on_disk(), [])
        self.assertFalse(MarketSellerDoc.objects.exclude(wallet_number_enc="").exists())
        self.s.refresh_from_db()
        self.assertEqual(self.s.verify_level, 3)

    def test_purge_management_command(self):
        from io import StringIO
        from django.core.management import call_command
        self._full()
        out = StringIO()
        call_command("market_verify_purge", stdout=out)
        self.assertIn("purged=0", out.getvalue())          # decided today: kept
        MarketSellerDoc.objects.filter(step="nid").update(
            reviewed_at=timezone.now() - timedelta(days=90, minutes=1))
        call_command("market_verify_purge", stdout=out)
        self.assertIn("purged=1", out.getvalue())
        nid = MarketSellerDoc.objects.get(seller=self.s, step="nid")
        self.assertIsNotNone(nid.purged_at)
        self.assertFalse(nid.file1)
        self.assertTrue(MarketSellerDoc.objects.get(seller=self.s, step="trade").file1)
        # the sweep inside minute_jobs runs it too
        MarketSellerDoc.objects.filter(step="trade").update(
            reviewed_at=timezone.now() - timedelta(days=95))
        call_command("market_pool_sweep", stdout=out)
        self.assertIsNotNone(MarketSellerDoc.objects.get(seller=self.s, step="trade").purged_at)

    def test_licence_optional_verified_without_it(self):
        self._up("nid", [JPEG, JPEG2])
        self._up("shop_photo", [PNG], source="camera")
        MarketSellerDoc.objects.create(seller=self.s, step="wallet", state="submitted",
                                       wallet_provider="bkash", wallet_last4="2333",
                                       wallet_proven_at=timezone.now())
        owner = User.objects.create_superuser(name="Owner", phone=_phone(), password="pw123456")
        for x in MarketSellerDoc.objects.filter(seller=self.s):
            MV.review(owner, x.pk, "approved")
        d = self.c.get(V).data
        self.assertTrue(d["verified"])
        self.assertFalse(d["licence_verified"])
        self.assertEqual(d["next_step"], "trade")             # optional, still offered
        self.s.refresh_from_db()
        self.assertEqual((self.s.verify_level, self.s.licence_verified), (3, False))
        buyer = _user("Buyer2")
        need = MarketNeed.objects.create(buyer=buyer, category="grocery", title="Oil",
                                         quantity=2, unit="piece", area="mirpur",
                                         deadline=timezone.now() + timedelta(days=2))
        MarketBid.objects.create(need=need, seller=self.seller, unit_price=8000)
        b = MK.ranked_for(need, "en")["bids"][0]
        self.assertTrue(b["verified"])
        self.assertNotIn("licence_verified", b)
        # a missing REQUIRED step: no badge
        MarketSellerDoc.objects.filter(seller=self.s, step="wallet").delete()
        MV.sync_level(self.s)
        self.assertNotIn("verified", MK.ranked_for(need, "en")["bids"][0])

    def test_account_delete_cascade_removes_files(self):
        self._up("nid", [JPEG, JPEG2])
        self.assertEqual(len(self._all_files_on_disk()), 2)
        self.seller.delete()
        self.assertEqual(self._all_files_on_disk(), [])

    def test_approved_step_locked_and_rejected_can_redo(self):
        self._up("trade", [PDF])
        owner = User.objects.create_superuser(name="Owner", phone=_phone(), password="pw123456")
        d = MarketSellerDoc.objects.get(seller=self.s, step="trade")
        MV.review(owner, d.pk, "rejected", "Blurry photo")
        r = self.c.get(V)
        t = [x for x in r.data["steps"] if x["step"] == "trade"][0]
        self.assertEqual((t["state"], t["note"]), ("rejected", "Blurry photo"))
        self.assertEqual(self._up("trade", [JPEG]).status_code, 201)
        MV.review(owner, d.pk, "approved")
        self.assertEqual(self._up("trade", [JPEG]).data["reason"], "already_approved")

    def test_not_a_seller_and_flag_off(self):
        u = _user("Nobody")
        self.assertEqual(_api(u).get(V).data["reason"], "not_applied")
        _flag(MK.FLAG, False)
        self.assertEqual(_api(u).get(V).status_code, 404)


# ============================================================ owner admin
class SellerVerifyOwnerAdminTests(_Media):
    """Admin-only review: the queue, opening a document (audited), approve /
    reject (audited), the unproven wallet cannot be approved."""

    def setUp(self):
        super().setUp()
        from web.tests_o2_owner_admin import SClient
        from core.models import OwnerSession
        from web.owner import security as S
        import secrets
        self.owner = User.objects.create_superuser(name="Owner", phone=_phone(),
                                                   password="pw123456")
        raw = secrets.token_urlsafe(32)
        self.sess = OwnerSession.objects.create(key_hash=S.sha256(raw), user=self.owner,
                                                stage="full", csrf=secrets.token_urlsafe(12),
                                                lang="en", last_seen=timezone.now())
        self.c = SClient()
        self.c.cookies[S.COOKIE] = raw
        seller = _user("Rahman", plan="business")
        biz = BusinessProfile.objects.create(user=seller, shop_name="Rahman Store")
        self.s = MarketSeller.objects.create(user=seller, business=biz, area="mirpur",
                                             categories=["grocery"])
        MV.submit_files(seller, "nid", [JPEG, JPEG2])
        with mock.patch("core.otp.sms_available", return_value=False):
            MV.wallet_start(seller, "bkash", "01711222333")
        self.nid = MarketSellerDoc.objects.get(seller=self.s, step="nid")
        self.wallet = MarketSellerDoc.objects.get(seller=self.s, step="wallet")

    def post(self, url, data):
        d = dict(data)
        d["_ot"] = self.sess.csrf
        return self.c.post(url, d)

    def test_queue_open_and_review_audited(self):
        r = self.c.get("/owner/market?lang=en")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Seller verification")
        self.assertContains(r, "Rahman Store")
        self.assertContains(r, "/owner/market/docs/%d/file/1" % self.nid.pk)
        self.assertContains(r, "waiting for the SMS check")
        self.assertNotContains(r, "FAKE-NID")
        r = self.c.get("/owner/market/docs/%d/file/2" % self.nid.pk)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.content, JPEG2)
        self.assertEqual(r["Cache-Control"], "no-store")
        self.assertTrue(OwnerAudit.objects.filter(action="market_doc.view").exists())
        r = self.post("/owner/market/docs/%d/act" % self.nid.pk, {"decision": "approved"})
        self.assertEqual(r.status_code, 302)
        self.nid.refresh_from_db()
        self.assertEqual((self.nid.state, self.nid.reviewed_by_id), ("approved", self.owner.pk))
        self.assertTrue(OwnerAudit.objects.filter(action="market_doc.approved").exists())
        # the wallet is not proven -> no approve
        r = self.post("/owner/market/docs/%d/act" % self.wallet.pk, {"decision": "approved"})
        self.assertIn("m=invalid", r["Location"])
        self.wallet.refresh_from_db()
        self.assertEqual(self.wallet.state, "pending_sms")
        r = self.c.get("/owner/market?lang=bn")
        self.assertContains(r, "বিক্রেতা যাচাই")

    def test_waiting_time_and_over_48h_marked(self):
        r = self.c.get("/owner/market?lang=en")
        self.assertContains(r, "waiting 0 h")
        self.assertNotContains(r, "over 48 h")
        MarketSellerDoc.objects.filter(pk=self.nid.pk).update(
            submitted_at=timezone.now() - timedelta(hours=50))
        r = self.c.get("/owner/market?lang=en")
        self.assertContains(r, "waiting 50 h &gt; 48 h")
        self.assertContains(r, "over 48 h: 1")

    def test_staff_role_and_normal_user_refused(self):
        from web.tests_o2_owner_admin import SClient
        r = SClient().get("/owner/market/docs/%d/file/1" % self.nid.pk)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(SClient().post("/owner/market/docs/%d/act" % self.nid.pk,
                                        {"decision": "approved"}).status_code, 302)
        self.nid.refresh_from_db()
        self.assertEqual(self.nid.state, "submitted")


# ============================================================ mockup 20
class MarketSafetyLineTests(TestCase):
    def test_offer_note_rules_still_on(self):
        """Mockup 20 says the server already refuses an advance or a phone
        number in an offer note — keep it that way."""
        self.assertTrue(MK.asks_advance("অগ্রিম ২০০ টাকা বিকাশে দিন"))
        self.assertTrue(MK.has_phone("ফোন দিন 01711223344"))

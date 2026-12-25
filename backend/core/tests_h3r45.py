"""h3-rel row 45 (invoice design per business type: reliability 6 -> 7,
privacy 6 -> 7). Made-up shops and buyers only.

Found 24 Dec (each a test first, failing on the -pre branch):
1. A manual invoice sent again (second tap on Create; Try again after the
   answer was lost on a weak network) was a SECOND invoice with the next
   number (SV-0002) — the shop's numbering got a gap / a duplicate bill.
2. The public receipt-check link (/r/<token>, the QR on the paper) kept
   showing the shop, BIN, number and total after the shop switched the QR
   off; a manual invoice made WITHOUT a QR still had a working public page
   for anyone holding a link to it.
Pinned with them: the public page never shows the buyer (name, phone,
address, BIN), the lines, the note or the payment; an edited link is 404;
another shop's invoice is 404; staff cannot cancel.
"""
from rest_framework.test import APIClient, APITestCase

from core.logic import invoice_calc as IC
from core.models import BusinessProfile, BusinessStaff, Customer, Sale, SaleLine, User

BODY = {"buyer": {"name": "Nadia Rahman", "phone": "01711000545",
                  "address": "House 9, Road 4, Dhanmondi", "bin": "1234567890123"},
        "lines": [{"desc": "Tax return filing", "qty": 1, "unit": 500000}],
        "note": "pay by Friday", "paid": 100000, "payment_method": "bkash",
        "no_vat": True}


class _Base(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(name="Owner", phone="+8801999004501",
                                              password="pw123456")
        self.biz = BusinessProfile.objects.create(user=self.owner, shop_name="Rahman Tax Desk")
        self.client.force_authenticate(self.owner)

    def _create(self, key=None, header=False, **extra):
        body = dict(BODY, **extra)
        kw = {}
        if key and header:
            kw["HTTP_IDEMPOTENCY_KEY"] = key
        elif key:
            body["client_id"] = key
        return self.client.post("/api/v1/business/invoices", body, format="json", **kw)

    def _manual_count(self):
        return len(self.client.get("/api/v1/business/invoices").data["items"])


# ------------------------------------------------------------------ 1
class CreateOnceTests(_Base):
    def test_try_again_with_the_same_id_is_the_same_invoice(self):
        a = self._create(key="inv-h3-same-0001")
        self.assertEqual(a.status_code, 201, a.data)
        b = self._create(key="inv-h3-same-0001")
        self.assertEqual(b.status_code, 200, b.data)                  # before: 201 SV-0002
        self.assertEqual(b.data["id"], a.data["id"])
        self.assertEqual(b.data["number"], "SV-0001")
        self.assertTrue(b.data.get("replayed"))
        self.assertEqual(self._manual_count(), 1)

    def test_the_header_works_too_and_a_new_id_is_a_new_invoice(self):
        a = self._create(key="inv-h3-hdr-0001", header=True)
        b = self._create(key="inv-h3-hdr-0001", header=True)
        c = self._create(key="inv-h3-hdr-0002", header=True)
        self.assertEqual((a.status_code, b.status_code, c.status_code), (201, 200, 201))
        self.assertEqual(a.data["id"], b.data["id"])
        self.assertEqual(c.data["number"], "SV-0002")
        self.assertEqual(self._manual_count(), 2)

    def test_a_refused_create_does_not_burn_the_id(self):
        bad = self._create(key="inv-h3-bad-0001", lines=[])
        self.assertEqual(bad.status_code, 400)
        ok = self._create(key="inv-h3-bad-0001")
        self.assertEqual(ok.status_code, 201, ok.data)
        self.assertEqual(ok.data["number"], "SV-0001")

    def test_no_id_keeps_the_old_behaviour(self):
        self.assertEqual(self._create().data["number"], "SV-0001")
        self.assertEqual(self._create().data["number"], "SV-0002")

    def test_another_shops_id_space_is_separate(self):
        other = User.objects.create_user(name="O", phone="+8801999004502", password="pw123456")
        BusinessProfile.objects.create(user=other, shop_name="Other Desk")
        mine = self._create(key="inv-h3-shared-01")
        c = APIClient()
        c.force_authenticate(other)
        theirs = c.post("/api/v1/business/invoices", dict(BODY, client_id="inv-h3-shared-01"),
                        format="json")
        self.assertEqual((mine.status_code, theirs.status_code), (201, 201))
        self.assertNotEqual(mine.data["id"], theirs.data["id"])
        self.assertNotIn("Rahman Tax Desk", str(theirs.data))


# ------------------------------------------------------------------ 2
class PublicCheckPageTests(_Base):
    def _sale(self):
        cust = Customer.objects.create(user=self.owner, business=self.biz, name="Karim Mia",
                                       phone="01711000546", address="Mirpur 10")
        s = Sale.objects.create(user=self.owner, business=self.biz, customer=cust,
                                subtotal=11500, total=11500, paid=11500,
                                payment_method="cash")
        SaleLine.objects.create(sale=s, product_name="Latte", qty=1, unit_price=11500)
        return s

    def test_qr_switched_off_closes_the_old_links(self):
        s = self._sale()
        url = IC.verify_path("s", s.id)
        anon = APIClient()
        self.assertEqual(anon.get(url).status_code, 200)
        r = self.client.put("/api/v1/business/invoice/settings", {"verify_qr": False},
                            format="json")
        self.assertEqual(r.status_code, 200, r.data)
        gone = anon.get(url + "?lang=en")
        self.assertEqual(gone.status_code, 404)                        # before: 200
        self.assertNotIn("Rahman Tax Desk", gone.content.decode())
        self.client.put("/api/v1/business/invoice/settings", {"verify_qr": True},
                        format="json")
        self.assertEqual(anon.get(url).status_code, 200)               # on again -> works

    def test_manual_invoice_made_without_qr_has_no_public_page(self):
        self.client.put("/api/v1/business/invoice/settings", {"verify_qr": False},
                        format="json")
        r = self._create()
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["verify_url"], "")
        gone = APIClient().get(IC.verify_path("m", r.data["id"]))
        self.assertEqual(gone.status_code, 404)                        # before: 200

    def test_public_page_shows_nothing_of_the_buyer(self):
        r = self._create()
        page = APIClient().get(IC.verify_path("m", r.data["id"]) + "?lang=en")
        self.assertEqual(page.status_code, 200)
        body = page.content.decode()
        self.assertIn("SV-0001", body)
        for private in ("Nadia", "01711000545", "Dhanmondi", "1234567890123",
                        "Tax return filing", "pay by Friday", "bkash", "bKash"):
            self.assertNotIn(private, body, private)
        self.assertEqual(page["X-Robots-Tag"], "noindex, nofollow")
        self.assertEqual(page["Cache-Control"], "no-store")
        self.assertEqual(APIClient().get(IC.verify_path("m", r.data["id"]) + "x").status_code,
                         404)

    def test_another_shops_invoice_is_404_and_staff_cannot_cancel(self):
        r = self._create()
        iid = r.data["id"]
        other = User.objects.create_user(name="O", phone="+8801999004503", password="pw123456")
        BusinessProfile.objects.create(user=other, shop_name="Other Desk")
        c = APIClient()
        c.force_authenticate(other)
        self.assertEqual(c.get("/api/v1/business/invoices/%d" % iid).status_code, 404)
        self.assertEqual(c.post("/api/v1/business/invoices/%d/cancel" % iid,
                                {"reason": "x"}, format="json").status_code, 404)
        self.assertNotIn(iid, [i["id"] for i in c.get("/api/v1/business/invoices")
                               .data["items"]])
        staff = User.objects.create_user(name="S", phone="+8801999004504", password="pw123456")
        BusinessStaff.objects.create(business=self.biz, member=staff)
        sc = APIClient()
        sc.force_authenticate(staff)
        r = sc.post("/api/v1/business/invoices/%d/cancel?business=%d" % (iid, self.biz.id),
                    {"reason": "x"}, format="json")
        self.assertEqual(r.status_code, 403)

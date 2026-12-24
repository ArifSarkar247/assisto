"""rel-33 (board row 33: Probashi corner + Budget & Remittance) — reliability.

* "Mark paid" on a bill: the paid-month check, the expense and the save run
  under a row lock on the user's RemittanceProfile (a double tap / a retry
  racing the first recorded the expense twice); sequential taps with new
  client ids still record ONE expense;
* editing a foreign-currency entry: when the phone sends an empty taka (the
  amount or rate changed and the user typed no taka) the server computes
  amount x rate — the stale taka is never kept;
* money budget create / edit: '1,000' and Bangla digits are understood;
  'abc', 'NaN', 'Infinity', '1e20', negative, above 10 crore -> 400 (never a
  500, never junk stored); a long category is capped to the field length.
"""
import inspect
from datetime import timedelta
from decimal import Decimal

from django.db.models.query import QuerySet
from django.test import TestCase
from rest_framework.test import APIClient
from unittest import mock

from core import remittance_service as S
from core import remittance_views as RV
from core.logic import remittance as L
from core.models import Budget, RemittanceEntry, Transaction, User

from core.tests_budget_remittance import flag


class _Remit(TestCase):
    def setUp(self):
        flag(True)
        from core import feature_flags as FF
        self.addCleanup(FF.invalidate)
        S.reset_crypto()
        self.addCleanup(S.reset_crypto)
        self.u = User.objects.create_user(name="Rahim", phone="01710000331", password="pw")
        self.a = APIClient()
        self.a.force_authenticate(self.u)

    def bill(self):
        r = self.a.post("/api/v1/remit/bills", {"name": "Electricity", "amount": "1400", "due_day": 15,
                                                "category": "other"}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        return r.data["id"]


class BillPaidOnceTests(_Remit):
    def test_two_taps_new_client_ids_one_expense(self):
        bid = self.bill()
        month = L.month_key(S.today())
        r1 = self.a.post("/api/v1/remit/bills/%d/paid" % bid, {"client_id": "r33-paid-0001", "month": month},
                         format="json")
        r2 = self.a.post("/api/v1/remit/bills/%d/paid" % bid, {"client_id": "r33-paid-0002", "month": month},
                         format="json")
        self.assertEqual(r1.status_code, 201, r1.data)
        self.assertEqual(r2.status_code, 200, r2.data)
        self.assertTrue(r2.data["duplicate"])
        self.assertEqual(Transaction.objects.filter(user=self.u, kind="expense").count(), 1)

    def test_the_paid_check_runs_under_a_profile_row_lock(self):
        bid = self.bill()
        orig = QuerySet.select_for_update
        locked = []

        def spy(qs, *a, **k):
            locked.append(qs.model.__name__)
            return orig(qs, *a, **k)

        with mock.patch.object(QuerySet, "select_for_update", spy):
            r = self.a.post("/api/v1/remit/bills/%d/paid" % bid,
                            {"client_id": "r33-paid-0003", "month": L.month_key(S.today())}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertIn("RemittanceProfile", locked)
        src = inspect.getsource(RV.BillPaidView.post)
        self.assertIn("transaction.atomic()", src)
        self.assertIn("select_for_update()", src)

    def test_a_refused_spending_leaves_the_month_unpaid(self):
        bid = self.bill()
        month = L.month_key(S.today())
        with mock.patch.object(S, "check_daily", side_effect=S.RemitError("daily_cap", 429)):
            r = self.a.post("/api/v1/remit/bills/%d/paid" % bid, {"client_id": "r33-paid-0004", "month": month},
                            format="json")
        self.assertEqual(r.status_code, 429, r.data)
        self.assertEqual(Transaction.objects.filter(user=self.u).count(), 0)
        card = self.a.get("/api/v1/remit/overview").data
        self.assertFalse(card["bills"][0]["paid"])

    def test_past_month_paid_is_dated_in_that_month(self):
        bid = self.bill()
        first, _ = L.month_bounds(L.month_key(S.today()))
        prev = L.month_key(first - timedelta(days=1))
        r = self.a.post("/api/v1/remit/bills/%d/paid" % bid, {"client_id": "r33-paid-0005", "month": prev},
                        format="json")
        self.assertEqual(r.status_code, 201, r.data)
        t = Transaction.objects.get(user=self.u)
        self.assertEqual(L.month_key(t.date), prev)


class EditForeignEntryTests(_Remit):
    def test_empty_taka_on_edit_is_recomputed(self):
        r = self.a.post("/api/v1/remit/entries", {
            "client_id": "r33-ent-0001", "amount": "500", "currency": "SAR", "rate": "32.5",
            "taka": "16250", "channel": "bank", "received_on": S.today().isoformat()}, format="json")
        self.assertIn(r.status_code, (200, 201), r.data)
        pk = r.data["id"]
        # what the phone now sends after the amount changed (no taka typed)
        r = self.a.patch("/api/v1/remit/entries/%d" % pk, {
            "amount": "600", "currency": "SAR", "rate": "32.50", "taka": ""}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(Decimal(r.data["taka"]), Decimal("19500.00"))
        row = S.entry_dict(RemittanceEntry.objects.get(pk=pk))
        self.assertEqual(Decimal(row["taka"]), Decimal("19500.00"))
        card = self.a.get("/api/v1/remit/overview").data
        self.assertEqual(Decimal(card["received"]), Decimal("19500.00"))


class MoneyBudgetInputTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user(name="Rahim", phone="01710000332", password="pw")
        self.a = APIClient()
        self.a.force_authenticate(self.u)

    def post(self, limit, cat="food"):
        return self.a.post("/api/v1/money/budget", {"category": cat, "monthly_limit": limit}, format="json")

    def test_good_amounts(self):
        for raw, want in (("1,000", "1000.00"), ("১,০০০", "1000.00"), ("2500.555", "2500.56"),
                          (3000, "3000.00"), ("", "0.00"), ("0", "0.00")):
            r = self.post(raw)
            self.assertEqual(r.status_code, 201, (raw, r.content))
            self.assertEqual(r.data["monthly_limit"], want, raw)
        self.assertEqual(Budget.objects.get(user=self.u, category="food").monthly_limit, Decimal("0.00"))

    def test_bad_amounts_are_400_never_500(self):
        for raw in ("abc", "NaN", "nan", "Infinity", "-inf", "1e20", "-5", "100000000.01", "1.2.3", True, [1]):
            r = self.post(raw)
            self.assertEqual(r.status_code, 400, (raw, r.content))
            self.assertEqual(r.data.get("field"), "monthly_limit")
        self.assertFalse(Budget.objects.filter(user=self.u).exists())

    def test_patch_validates_too(self):
        r = self.post("500")
        pk = r.data["id"]
        for raw in ("abc", "NaN", "1e20", "-1"):
            r = self.a.patch("/api/v1/money/budget/%d" % pk, {"monthly_limit": raw}, format="json")
            self.assertEqual(r.status_code, 400, (raw, r.content))
        self.assertEqual(Budget.objects.get(pk=pk).monthly_limit, Decimal("500.00"))
        r = self.a.patch("/api/v1/money/budget/%d" % pk, {"monthly_limit": "১২,৫০০.৫"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data["monthly_limit"], "12500.50")

    def test_long_category_is_capped(self):
        r = self.post("100", cat="x" * 200)
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(len(r.data["category"]), 60)

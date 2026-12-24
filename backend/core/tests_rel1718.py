"""rel-17-18 (24 Dec): reliability of board rows 17 (Personal Secretary) and
18 (after-call note + money from notifications).

Failure modes fixed here (each test failed before the fix):

  * A create whose RESPONSE was lost (2G timeout after the server saved the
    row) is sent again by the phone's offline queue / a second tap on Add ->
    a second reminder / meeting / khata due. Now the app sends an
    Idempotency-Key and the server answers the retry with the row it already
    made (200, same id). Works for reminders (SyncedViewSet), PA collections
    (pa_schedule, pa/followups) and every OwnedViewSet (loans, transactions).
  * Money from notifications: the same wallet TrxID saved twice (SMS + the
    wallet app's notification, two phones, a resend) -> two khata rows. Now
    one row per (account, TrxID); the second create answers 200 with it.
  * PS Today brief: ONE odd stored row (a lone circle id, a due time in epoch
    milliseconds, a year-9999 date, a meeting starting in year 1) raised and
    500-ed the WHOLE brief, so the app showed "could not load" for every
    other meeting / follow-up / reminder. Now the odd row is skipped (or read
    sanely) and the rest of the day is shown.
"""
from datetime import datetime, timedelta, timezone as dtz
from unittest import mock

from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from core.logic import ps_brief as PB
from core.models import (Account, CreateIdemKey, Loan, PaCollectionItem, Reminder,
                         Transaction, User)
from core.tests_ps_secretary import flag as ps_flag

V = "/api/v1"
DHAKA = dtz(timedelta(hours=6))
NOW = datetime(2026, 12, 24, 9, 0)   # Dhaka wall clock (naive)


def _user(phone, name="Rel Tester"):
    return User.objects.create_user(name=name, phone=phone, password="pw12345!")


def _client(u):
    c = APIClient()
    c.force_authenticate(u)
    return c


# ---------------------------------------------------------------- Idempotency-Key
class IdempotentCreateTests(TestCase):
    def setUp(self):
        self.u = _user("01710001701")
        self.c = _client(self.u)

    def _post(self, path, body, idem=None, c=None):
        kw = {"HTTP_IDEMPOTENCY_KEY": idem} if idem else {}
        return (c or self.c).post(V + path, body, format="json", **kw)

    def test_reminder_retry_after_lost_response_is_one_reminder(self):
        body = {"title": "Call Karim back", "due_at": "2026-12-24T10:00:00Z",
                "recurrence": "none", "date_only": False, "done": False}
        a = self._post("/reminders/", body, idem="retry-reminder-one")
        self.assertEqual(a.status_code, 201, a.content)
        # the phone never saw the 201 (timeout) -> the queue sends it again
        b = self._post("/reminders/", body, idem="retry-reminder-one")
        self.assertIn(b.status_code, (200, 201), b.content)
        self.assertEqual(b.json()["id"], a.json()["id"])
        self.assertEqual(Reminder.objects.filter(user=self.u, title="Call Karim back").count(), 1)

    def test_meeting_and_followup_double_add_is_one_row(self):
        meet = {"title": "Supplier meeting", "kind": "meeting",
                "start": "2026-12-24T15:40:00", "duration_min": 60, "status": "confirmed"}
        a = self._post("/pa_schedule/", meet, idem="pick-meeting-one")
        b = self._post("/pa_schedule/", meet, idem="pick-meeting-one")
        self.assertEqual(a.json()["id"], b.json()["id"])
        self.assertEqual(PaCollectionItem.objects.filter(user=self.u, collection="schedule").count(), 1)
        fu = {"title": "Quote", "counterpart": "Karim", "status": "waiting",
              "due_at": "2026-12-24T05:00:00Z"}
        self._post("/pa/followups/", fu, idem="pick-followup-one")
        self._post("/pa/followups/", fu, idem="pick-followup-one")
        self.assertEqual(PaCollectionItem.objects.filter(user=self.u, collection="followups").count(), 1)
        # one key never crosses collections: the schedule key on followups is a new row
        self._post("/pa/followups/", fu, idem="pick-meeting-one")
        self.assertEqual(PaCollectionItem.objects.filter(user=self.u, collection="followups").count(), 2)

    def test_callnote_due_retry_is_one_loan(self):
        due = {"kind": "given", "person": "Rahim", "amount": "500", "date": "2026-12-24",
               "settled": False, "repayments": [], "note": "Rahim will pay 500 tk"}
        self._post("/loans/", due, idem="retry-loan-one")
        self._post("/loans/", due, idem="retry-loan-one")
        self.assertEqual(Loan.objects.filter(user=self.u, person="Rahim").count(), 1)

    def test_without_a_key_nothing_changes(self):
        body = {"title": "Twice on purpose", "recurrence": "none"}
        self._post("/reminders/", body)
        self._post("/reminders/", body)
        self.assertEqual(Reminder.objects.filter(user=self.u, title="Twice on purpose").count(), 2)
        self.assertEqual(CreateIdemKey.objects.count(), 0)

    def test_malformed_key_is_ignored_not_an_error(self):
        for k in ("short", "x" * 65, "bad key with spaces", "১২৩৪৫৬৭৮"):
            r = self._post("/reminders/", {"title": "K " + str(len(k))}, idem=k)
            self.assertEqual(r.status_code, 201, (k, r.content))
        self.assertEqual(CreateIdemKey.objects.count(), 0)

    def test_another_user_with_the_same_key_gets_their_own_row(self):
        other = _user("01710001702", "Other")
        body = {"title": "Same words", "recurrence": "none"}
        a = self._post("/reminders/", body, idem="reminder-same-key-1")
        b = self._post("/reminders/", body, idem="reminder-same-key-1", c=_client(other))
        self.assertNotEqual(a.json()["id"], b.json()["id"])
        self.assertEqual(Reminder.objects.filter(user=other).count(), 1)

    def test_refused_create_does_not_pin_the_key(self):
        # a 400 (bad body) must not make the corrected retry return nothing
        bad = self._post("/loans/", {"kind": "given"}, idem="loan-fix-retry-1")
        self.assertEqual(bad.status_code, 400)
        ok = self._post("/loans/", {"kind": "given", "person": "Rina", "amount": "50",
                                    "date": "2026-12-24"}, idem="loan-fix-retry-1")
        self.assertEqual(ok.status_code, 201, ok.content)
        self.assertEqual(Loan.objects.filter(user=self.u).count(), 1)

    def test_deleted_row_then_same_key_creates_again(self):
        a = self._post("/reminders/", {"title": "Gone"}, idem="reminder-gone-001")
        Reminder.objects.filter(pk=a.json()["id"]).delete()
        b = self._post("/reminders/", {"title": "Gone"}, idem="reminder-gone-001")
        self.assertEqual(Reminder.objects.filter(user=self.u, title="Gone").count(), 1)
        self.assertNotEqual(a.json()["id"], b.json()["id"])


# ---------------------------------------------------------------- one row per TrxID
class NotificationTrxOnceTests(TestCase):
    def setUp(self):
        self.u = _user("01710001801")
        self.c = _client(self.u)
        self.bkash = Account.objects.create(user=self.u, name="bKash", acc_type="bkash")
        self.nagad = Account.objects.create(user=self.u, name="Nagad", acc_type="nagad")

    def _txn(self, ref, account=None, amount="1250.50", source="notification"):
        return self.c.post(V + "/transactions/", {
            "account": (account or self.bkash).pk, "kind": "income", "amount": amount,
            "category": "", "note": "bKash · 017*****678", "date": "2026-12-24",
            "source": source, "ref": ref}, format="json")

    def test_same_trxid_sms_and_app_notification_is_one_row(self):
        a = self._txn("BLK7Q2X9ZD")
        self.assertEqual(a.status_code, 201, a.content)
        b = self._txn("blk7q2x9zd")   # the app notification, other case
        self.assertEqual(b.status_code, 200, b.content)
        self.assertEqual(b.json()["id"], a.json()["id"])
        self.assertEqual(Transaction.objects.filter(user=self.u).count(), 1)

    def test_different_trxid_or_wallet_is_a_new_row(self):
        self._txn("BLK7Q2X9ZD")
        self._txn("BLK7Q2X9ZE")
        self._txn("BLK7Q2X9ZD", account=self.nagad)   # another wallet's own id space
        self.assertEqual(Transaction.objects.filter(user=self.u).count(), 3)

    def test_manual_entries_and_empty_ref_never_merge(self):
        self._txn("", amount="100")
        self._txn("", amount="100")
        self._txn("BLK7Q2X9ZD", source="manual")
        self._txn("BLK7Q2X9ZD", source="manual")
        self.assertEqual(Transaction.objects.filter(user=self.u).count(), 4)

    def test_another_users_trxid_does_not_block_mine(self):
        other = _user("01710001802", "Other")
        acc = Account.objects.create(user=other, name="bKash", acc_type="bkash")
        _client(other).post(V + "/transactions/", {
            "account": acc.pk, "kind": "income", "amount": "10", "date": "2026-12-24",
            "source": "notification", "ref": "BLK7Q2X9ZD"}, format="json")
        r = self._txn("BLK7Q2X9ZD")
        self.assertEqual(r.status_code, 201, r.content)

    def test_bad_account_is_still_a_clean_400(self):
        r = self.c.post(V + "/transactions/", {
            "account": "abc", "kind": "income", "amount": "10", "date": "2026-12-24",
            "source": "notification", "ref": "BLK7Q2X9ZD"}, format="json")
        self.assertEqual(r.status_code, 400)


# ---------------------------------------------------------------- PS brief never 500s
class PsBriefOddRowsPureTests(SimpleTestCase):
    def _good(self):
        return {"id": 1, "title": "Bank meeting", "start": "2026-12-24T11:00:00",
                "duration_min": 60}

    def test_lone_circle_id_does_not_break_the_brief(self):
        odd = dict(self._good(), id=2, title="Odd", circle_ids=12)
        b = PB.build([self._good(), odd], [], [], NOW, tz=DHAKA)
        self.assertEqual(b["counts"]["meetings"], 2)
        self.assertEqual([l["circle_ids"] for l in b["sections"][0]["lines"]], [[], []])

    def test_impossible_meeting_start_is_left_out(self):
        for start in ("9999-12-31T23:30:00", "0001-01-01T00:00:00"):
            odd = {"id": 3, "title": "Typo year", "start": start, "duration_min": 120}
            b = PB.build([self._good(), odd], [], [], NOW, tz=DHAKA)
            self.assertEqual(b["counts"]["meetings"], 1, start)
            self.assertIn("Bank meeting", b["sections"][0]["lines"][0]["en"])

    def test_followup_due_in_epoch_milliseconds_is_read_as_ms(self):
        due = datetime(2026, 12, 24, 8, 0, tzinfo=DHAKA)   # an hour ago, Dhaka
        f = {"id": 5, "title": "Invoice", "counterpart": "Karim", "status": "waiting",
             "due_at": int(due.timestamp() * 1000)}
        b = PB.build([], [f], [], NOW, tz=DHAKA)
        line = b["sections"][0]["lines"][0]
        self.assertEqual(line["state"], "overdue")
        self.assertIn("past due today", line["en"])

    def test_impossible_followup_due_is_no_due_not_a_crash(self):
        good = {"id": 6, "title": "Quote", "counterpart": "Rahim", "status": "waiting",
                "due_at": "2026-12-24T05:00:00Z"}
        for bad in ("9999-12-31T23:59:59Z", -1e12, float("nan")):
            odd = {"id": 7, "title": "Odd", "counterpart": "X", "status": "waiting", "due_at": bad}
            b = PB.build([], [good, odd, "not a row"], [], NOW, tz=DHAKA)
            self.assertEqual(b["counts"]["followups"], 1, bad)

    def test_morning_brief_lines_survive_odd_rows_too(self):
        odd = {"id": 3, "title": "Typo", "start": "9999-12-31T23:30:00", "circle_ids": 4}
        out = PB.proactive_lines([self._good(), odd], [], NOW, DHAKA)
        self.assertIn("Bank meeting", out[0]["en"])


class PsBriefOddRowsApiTests(TestCase):
    """Through GET /ps/today: before the fix one odd row = HTTP 500 for the day."""
    def setUp(self):
        ps_flag(True)
        self.u = _user("01710001703")
        self.c = _client(self.u)

    def test_one_odd_row_never_hides_the_rest_of_the_day(self):
        now = datetime(2026, 12, 24, 3, 0, tzinfo=dtz.utc)   # 09:00 Dhaka
        PaCollectionItem.objects.create(user=self.u, collection="schedule", data={
            "title": "Bank meeting", "start": "2026-12-24T11:00:00", "duration_min": 60})
        PaCollectionItem.objects.create(user=self.u, collection="schedule", data={
            "title": "Typo year", "start": "9999-12-31T23:30:00", "duration_min": 120,
            "circle_ids": 9})
        PaCollectionItem.objects.create(user=self.u, collection="followups", data={
            "title": "Old web row", "counterpart": "Karim", "status": "waiting",
            "due_at": "9999-12-31T23:59:59Z"})
        Reminder.objects.create(user=self.u, title="Pills", due_at=now + timedelta(hours=5))
        with mock.patch("django.utils.timezone.now", return_value=now):
            r = self.c.get(V + "/ps/today?tz_offset_min=360")
        self.assertEqual(r.status_code, 200, r.content[:300])
        b = r.json()
        self.assertEqual(b["counts"]["meetings"], 1)
        self.assertEqual(b["counts"]["reminders"], 1)
        self.assertIn("Bank meeting", str(b))

    def test_dhaka_midnight_edges(self):
        # 23:59 today and 00:00 tomorrow on the phone's (Dhaka) clock at 23:50
        now = datetime(2026, 12, 24, 17, 50, tzinfo=dtz.utc)   # 23:50 Dhaka
        Reminder.objects.create(user=self.u, title="Last today",
                                due_at=datetime(2026, 12, 24, 17, 59, tzinfo=dtz.utc))
        Reminder.objects.create(user=self.u, title="First tomorrow",
                                due_at=datetime(2026, 12, 24, 18, 0, tzinfo=dtz.utc))
        PaCollectionItem.objects.create(user=self.u, collection="schedule", data={
            "title": "Late call", "start": "2026-12-24T23:55:00", "duration_min": 30})
        PaCollectionItem.objects.create(user=self.u, collection="schedule", data={
            "title": "Midnight call", "start": "2026-12-25T00:00:00", "duration_min": 30})
        with mock.patch("django.utils.timezone.now", return_value=now):
            b = self.c.get(V + "/ps/today?tz_offset_min=360").json()
        text = str(b)
        self.assertEqual(b["date"], "2026-12-24")
        self.assertIn("Last today", text)
        self.assertNotIn("First tomorrow", text)
        self.assertIn("Late call", text)
        self.assertNotIn("Midnight call", text)
        self.assertEqual(b["next"]["en"], "Next in 5 min: Late call")


class SeedPerfPsTests(TestCase):
    """perf flow sy17: seed_perf gives user A a real day (meetings + follow-ups)
    and the ps_secretary allow-list, once (a re-run never doubles them)."""
    def _run(self, reality=True):
        import json
        import os
        import tempfile
        from io import StringIO
        from django.core.management import call_command
        d = tempfile.mkdtemp()
        if reality:
            call_command("seed_reality", out=os.path.join(d, "r.json"), stdout=StringIO())
        f = os.path.join(d, "p.json")
        call_command("seed_perf", out=f, stdout=StringIO())
        return json.load(open(f))

    def test_ps_day_seeded_once_and_the_brief_opens(self):
        from core.phone import find_user
        a = self._run()
        b = self._run(reality=False)
        self.assertEqual(a["ps_items"], b["ps_items"])
        self.assertGreaterEqual(a["ps_items"], 38)
        r = _client(find_user("01700000001")).get(V + "/ps/today?tz_offset_min=0")
        self.assertEqual(r.status_code, 200, r.content[:300])
        body = r.json()
        self.assertEqual(body["counts"]["meetings"], 8)
        self.assertTrue(any(l.get("clash") for s in body["sections"] if s["key"] == "meetings"
                            for l in s["lines"]))
        self.assertGreater(body["counts"]["followups"], 0)

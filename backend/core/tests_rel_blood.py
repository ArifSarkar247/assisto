"""rel-40-46-55 (board row 46, reliability): the Blood donor panel never
doubles anything a person did once and never locks a family out of search
in an emergency.

  * a resent request (lost answer, timeout, double tap) is the SAME request:
    one row, one push per donor — a different request still goes through
  * "I can donate" twice -> one chat line, one push to the family
  * "Blood found" from a stale copy (two taps / two phones / the sweep) ->
    the donors are told once
  * the same donor search again (the hub reloads) does not use up the daily
    cap; a new search still counts and the cap still holds
  * the same chat text resent within a minute is one message
"""
from datetime import timedelta

from django.utils import timezone

from core import blood_panel as BP
from core.logic import blood_rules as BR
from core.models import BloodEvent, BloodMessage, BloodRecipient, BloodRequest, BloodThread

from .tests_blood import MIRPUR, NEAR, Base


class RequestRetryTests(Base):
    def test_resent_request_is_the_same_request_and_pushes_once(self):
        a, _ = self.donor("Ahad", "A+", NEAR)
        body = self.req_body()          # ONE body, resent as the phone does
        c = self.api(self.req_user)
        r1 = c.post("/api/v1/blood-panel/requests", body, format="json")
        self.assertEqual(r1.status_code, 201, r1.content)
        r2 = c.post("/api/v1/blood-panel/requests", body, format="json")
        self.assertIn(r2.status_code, (200, 201), r2.content)
        self.assertTrue(r2.json()["ok"])
        self.assertEqual(r2.json()["request"]["id"], r1.json()["request"]["id"])
        self.assertEqual(BloodRequest.objects.filter(requester=self.req_user).count(), 1)
        self.assertEqual(len(self.spy.to(a, "request")), 1)
        # a resend does not use up the daily / active caps either
        r3 = c.post("/api/v1/blood-panel/requests", self.req_body(hospital="Mugda Medical College"),
                    format="json")
        self.assertEqual(r3.status_code, 201, r3.content)
        self.assertNotEqual(r3.json()["request"]["id"], r1.json()["request"]["id"])

    def test_closed_request_resent_makes_a_new_one(self):
        body = self.req_body()
        c = self.api(self.req_user)
        rid = c.post("/api/v1/blood-panel/requests", body, format="json").json()["request"]["id"]
        BloodRequest.objects.filter(pk=rid).update(state="closed")
        r = c.post("/api/v1/blood-panel/requests", body, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertNotEqual(r.json()["request"]["id"], rid)

    def test_resend_after_the_window_is_new(self):
        body = self.req_body()
        c = self.api(self.req_user)
        rid = c.post("/api/v1/blood-panel/requests", body, format="json").json()["request"]["id"]
        BloodRequest.objects.filter(pk=rid).update(
            created_at=timezone.now() - timedelta(minutes=BP.RETRY_SAME_MIN + 1))
        r = c.post("/api/v1/blood-panel/requests", body, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertNotEqual(r.json()["request"]["id"], rid)


class RespondTwiceTests(Base):
    def test_i_can_twice_one_message_one_push(self):
        a, _ = self.donor("Ahad Khan", "A+", NEAR)
        rid = self.post_req().json()["request"]["id"]
        url = "/api/v1/blood-panel/requests/%d/respond" % rid
        for _ in range(2):
            r = self.api(a).post(url, {"answer": "can"}, format="json")
            self.assertEqual(r.status_code, 200, r.content)
            self.assertEqual(r.json()["request"]["my_response"], "can")
        self.assertEqual(len(self.spy.to(self.req_user, "responder")), 1)
        th = BloodThread.objects.get(donor=a, seeker=self.req_user)
        self.assertEqual(BloodMessage.objects.filter(thread=th).count(), 1)
        # withdraw, then "I can" again is a real change -> told again
        self.api(a).post(url, {"answer": "withdraw"}, format="json")
        self.api(a).post(url, {"answer": "can"}, format="json")
        self.assertEqual(len(self.spy.to(self.req_user, "responder")), 2)


class EndOnceTests(Base):
    def test_found_from_a_stale_copy_tells_donors_once(self):
        a, _ = self.donor("Ahad", "A+", NEAR)
        rid = self.post_req().json()["request"]["id"]
        self.api(a).post("/api/v1/blood-panel/requests/%d/respond" % rid, {"answer": "can"},
                         format="json")
        one, two = BloodRequest.objects.get(pk=rid), BloodRequest.objects.get(pk=rid)
        self.assertIsNone(BP.end_request(one, "fulfilled", self.req_user))
        self.assertEqual(BP.end_request(two, "closed", self.req_user), "not_active")
        self.assertEqual(len(self.spy.to(a, "ended")), 1)
        self.assertEqual(BloodRequest.objects.get(pk=rid).state, "fulfilled")
        self.assertEqual(two.state, "fulfilled")      # the stale copy now knows

    def test_found_twice_over_http(self):
        a, _ = self.donor("Ahad", "A+", NEAR)
        rid = self.post_req().json()["request"]["id"]
        self.api(a).post("/api/v1/blood-panel/requests/%d/respond" % rid, {"answer": "can"},
                         format="json")
        c = self.api(self.req_user)
        self.assertEqual(c.post("/api/v1/blood-panel/requests/%d/found" % rid).status_code, 200)
        self.assertEqual(c.post("/api/v1/blood-panel/requests/%d/found" % rid).status_code, 400)
        self.assertEqual(len(self.spy.to(a, "ended")), 1)


class SearchQuotaTests(Base):
    def _search(self, user, **kw):
        q = {"group": "A+", "lat": MIRPUR[0], "lng": MIRPUR[1]}
        q.update(kw)
        return self.api(user).get("/api/v1/blood-panel/donors", q)

    def test_same_search_again_is_free_new_search_counts(self):
        self.donor("Ahad", "A+", NEAR)
        for _ in range(5):
            self.assertEqual(self._search(self.req_user).status_code, 200)
        self.assertEqual(BloodEvent.objects.filter(actor=self.req_user, kind="search").count(), 1)
        self.assertEqual(self._search(self.req_user, group="O-").status_code, 200)
        self.assertEqual(self._search(self.req_user, radius=25).status_code, 200)
        self.assertEqual(BloodEvent.objects.filter(actor=self.req_user, kind="search").count(), 3)

    def test_at_the_cap_a_repeat_still_works_a_new_search_does_not(self):
        self.donor("Ahad", "A+", NEAR)
        self.assertEqual(self._search(self.req_user).status_code, 200)
        for _ in range(BR.MAX_SEARCH_DAY):
            BloodEvent.objects.create(actor=self.req_user, kind="search")
        r = self._search(self.req_user)
        self.assertEqual(r.status_code, 200, r.content)       # the family's own search again
        self.assertEqual(r.json()["count"], 1)
        self.assertEqual(self._search(self.req_user, group="B+").status_code, 429)

    def test_repeat_window_ends(self):
        self._search(self.req_user)
        BloodEvent.objects.filter(actor=self.req_user, kind="search").update(
            at=timezone.now() - timedelta(minutes=BP.SEARCH_REPEAT_MIN + 1))
        self._search(self.req_user)
        self.assertEqual(BloodEvent.objects.filter(actor=self.req_user, kind="search").count(), 2)


class ResendMessageTests(Base):
    def test_same_text_resent_is_one_message_one_push(self):
        a, _d = self.donor("Ahad", "A+", NEAR)
        th = BloodThread.objects.create(donor=a, seeker=self.req_user)
        url = "/api/v1/blood-panel/threads/%d" % th.id
        c = self.api(self.req_user)
        for _ in range(2):
            self.assertEqual(c.post(url, {"text": "Ward 4, by 6 pm"}, format="json").status_code, 201)
        self.assertEqual(BloodMessage.objects.filter(thread=th).count(), 1)
        self.assertEqual(len(self.spy.to(a, "message")), 1)
        # a different text is a new message; the same text later is too
        self.assertEqual(c.post(url, {"text": "On my way"}, format="json").status_code, 201)
        BloodMessage.objects.filter(thread=th).update(at=timezone.now() - timedelta(minutes=2))
        self.assertEqual(c.post(url, {"text": "On my way"}, format="json").status_code, 201)
        self.assertEqual(BloodMessage.objects.filter(thread=th).count(), 3)
        # the other side may say the same words (not a resend)
        self.assertEqual(self.api(a).post(url, {"text": "On my way"}, format="json").status_code, 201)
        self.assertEqual(BloodMessage.objects.filter(thread=th).count(), 4)
        self.assertEqual(BloodRecipient.objects.count(), 0)

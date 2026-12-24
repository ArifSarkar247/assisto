"""priv-21 — Care Call privacy and consent on the SERVER (board row 21).

* Every id endpoint from another account -> 404, nothing changes.
* An answer (Done / Snooze) for a slot the server never rang is taken only
  for a REAL slot of the schedule; before, any made-up slot created a ring
  and pushed "confirmed" to the setter — 50 pushes per request, no limit.
* Consent is two-sided and live: a receiver who blocks or removes the setter
  in My Circle (or whom the setter removed) gets no more rings — not from the
  server and not from the phone's own alarm (the received list), and the
  setter's voice is no longer served to them.
* Responses never carry a phone number."""
from datetime import timedelta
from unittest import mock

from core import carecall as CC
from core.models import CareCall, CareCallLink, CareCallRing, CircleMember

from .tests_carecall import V, Base, cl


class _Accepted(Base):
    def setUp(self):
        super().setUp()
        r = self.new()
        self.assertEqual(r.status_code, 201, r.content)
        self.accept()
        self.cc = CareCall.objects.get()
        self.t0 = self.cc.next_at

    def setter_status_pushes(self):
        return [c for c in self.spy.calls if c["user"] == self.arif.pk
                and c["kind"] == "carecall_status"
                and c["data"].get("status") in ("done", "late")]


class CrossAccountTests(_Accepted):
    def test_every_id_endpoint_is_404_for_a_stranger(self):
        s = cl(self.stranger)
        pk = self.cc.pk
        for method, path, body in (
                ("post", "/carecall/%d" % pk, {"text": "hacked", "time": "10:00", "repeat": "daily"}),
                ("post", "/carecall/%d/delete" % pk, {}),
                ("get", "/carecall/%d/voice" % pk, None),
                ("post", "/carecall/consent", {"setter_id": self.arif.pk, "accept": True}),
                ("post", "/carecall/ack", {"care_call_id": pk, "slot": CC.slot_of(self.t0),
                                           "action": "done"})):
            r = s.post(V + path, body, format="json") if method == "post" else s.get(V + path)
            self.assertEqual(r.status_code, 404, "%s %s -> %s" % (method, path, r.status_code))
        # the receiver may not edit / delete the setter's schedule either
        self.assertEqual(self.m.post(V + "/carecall/%d" % pk, {"text": "x", "time": "10:00"},
                                     format="json").status_code, 404)
        self.assertEqual(self.m.post(V + "/carecall/%d/delete" % pk, {}, format="json").status_code, 404)
        self.cc.refresh_from_db()
        self.assertEqual(self.cc.text, "take your gas tablet")
        self.assertEqual(CareCallLink.objects.get().status, "accepted")
        mine = s.get(V + "/carecall").json()
        self.assertEqual((mine["sent"], mine["received"], mine["links"]), ([], [], []))
        self.assertEqual(self.setter_status_pushes(), [])

    def test_stranger_offline_ack_queue_creates_nothing(self):
        r = cl(self.stranger).post(V + "/carecall/acks", {"acks": [
            {"care_call_id": self.cc.pk, "slot": CC.slot_of(self.t0), "action": "done"}]},
            format="json")
        self.assertEqual(r.status_code, 200)
        self.assertFalse(CareCallRing.objects.exists())
        self.assertEqual(self.setter_status_pushes(), [])

    def test_no_phone_numbers_in_any_response(self):
        for c in (self.a, self.m):
            for path in ("/carecall", "/carecall/people"):
                body = c.get(V + path).content.decode()
                for ph in (self.arif.phone, self.ammu.phone, self.stranger.phone,
                           self.arif.phone[-10:], self.ammu.phone[-10:]):
                    self.assertNotIn(ph, body, path)


class MadeUpSlotTests(_Accepted):
    def test_made_up_slots_never_reach_the_setter(self):
        """Before: each fake slot made a ring + a 'confirmed' push to the setter."""
        fake = [(self.t0 - timedelta(days=d, minutes=7)) for d in range(1, 40)]
        acks = [{"care_call_id": self.cc.pk, "slot": CC.slot_of(t), "action": "done"} for t in fake]
        r = self.m.post(V + "/carecall/acks", {"acks": acks}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertFalse(CareCallRing.objects.exists())
        self.assertEqual(self.setter_status_pushes(), [])
        # a wrong clock time today, a slot months ago, a slot far ahead
        for t in (self.t0 + timedelta(minutes=1), self.t0 - timedelta(days=90),
                  self.t0 + timedelta(days=30)):
            r = self.m.post(V + "/carecall/ack", {"care_call_id": self.cc.pk, "slot": CC.slot_of(t),
                                                  "action": "done"}, format="json")
            self.assertEqual((r.status_code, r.json()["reason"]), (400, "bad_ack"))
        self.assertFalse(CareCallRing.objects.exists())
        self.assertEqual(self.setter_status_pushes(), [])

    def test_real_slots_still_land(self):
        # the phone's own alarm rang yesterday's slot offline -> Done later: kept
        yday = self.t0 - timedelta(days=1)
        with mock.patch.object(CC.timezone, "now", return_value=self.t0 - timedelta(hours=1)):
            r = self.m.post(V + "/carecall/ack", {"care_call_id": self.cc.pk,
                                                  "slot": CC.slot_of(yday), "action": "done"},
                            format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(len(self.setter_status_pushes()), 1)
        # a ring the server made is always answerable (even after an edit)
        CC.tick(now=self.t0 + timedelta(seconds=5))
        slot = CareCallRing.objects.get(slot=CC.slot_of(self.t0)).slot
        self.a.post(V + "/carecall/%d" % self.cc.pk, {"text": "take your gas tablet",
                                                      "time": "11:30", "repeat": "daily"},
                    format="json")
        r = self.m.post(V + "/carecall/ack", {"care_call_id": self.cc.pk, "slot": slot,
                                              "action": "done"}, format="json")
        self.assertEqual(r.json()["status"], "done")

    def test_no_offline_answer_while_the_link_is_stopped(self):
        self.m.post(V + "/carecall/consent", {"setter_id": self.arif.pk, "accept": False},
                    format="json")
        self.spy.calls.clear()
        r = self.m.post(V + "/carecall/ack", {"care_call_id": self.cc.pk,
                                              "slot": CC.slot_of(self.t0), "action": "done"},
                        format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.setter_status_pushes(), [])


class CircleConsentTests(_Accepted):
    def assert_silenced(self):
        CC.tick(now=self.t0 + timedelta(seconds=5))
        self.assertFalse(CareCallRing.objects.filter(status__in=("pending", "ringing")).exists())
        self.assertNotIn("carecall", self.spy.kinds(self.ammu))
        self.assertEqual(self.m.get(V + "/carecall").json()["received"], [])

    def test_receiver_blocks_the_setter_in_my_circle(self):
        self.assertEqual(len(self.m.get(V + "/carecall").json()["received"]), 1)
        CircleMember.objects.filter(user=self.ammu, peer_user=self.arif).update(blocked=True)
        self.assert_silenced()

    def test_receiver_removes_the_setter(self):
        CircleMember.objects.filter(user=self.ammu, peer_user=self.arif).update(state="declined")
        self.assert_silenced()

    def test_setter_removes_the_receiver(self):
        CircleMember.objects.filter(user=self.arif, peer_user=self.ammu).delete()
        self.assert_silenced()

    def test_a_ring_already_waiting_is_switched_off(self):
        CC.tick(now=self.t0 + timedelta(seconds=5))           # ring #1
        CC.tick(now=self.t0 + timedelta(minutes=4))           # no answer -> retry waits
        self.assertEqual(CareCallRing.objects.get().status, "pending")
        CircleMember.objects.filter(user=self.ammu, peer_user=self.arif).update(blocked=True)
        CC.tick(now=self.t0 + timedelta(minutes=11))
        self.assertEqual(CareCallRing.objects.get().status, "off")
        self.assertEqual(self.spy.kinds(self.ammu).count("carecall"), 1)

    def test_voice_no_longer_served_after_the_block(self):
        CareCall.objects.filter(pk=self.cc.pk).update(voice="carecall/x.m4a")
        self.assertIsNotNone(CC.voice_for(self.ammu, self.cc.pk))
        CircleMember.objects.filter(user=self.ammu, peer_user=self.arif).update(blocked=True)
        self.assertIsNone(CC.voice_for(self.ammu, self.cc.pk))
        self.assertIsNotNone(CC.voice_for(self.arif, self.cc.pk))   # the setter keeps his own

    def test_unblock_rings_again(self):
        CircleMember.objects.filter(user=self.ammu, peer_user=self.arif).update(blocked=True)
        CircleMember.objects.filter(user=self.ammu, peer_user=self.arif).update(blocked=False)
        CC.tick(now=self.t0 + timedelta(seconds=5))
        self.assertEqual(self.spy.kinds(self.ammu).count("carecall"), 1)

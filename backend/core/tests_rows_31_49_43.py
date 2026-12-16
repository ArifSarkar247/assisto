"""rows-31-49-43 (board row 49, SAFETY): a phone School Mode is a STANDING
guardian request (child mode). An approved second guardian (invite code ->
join -> the first guardian approves) is promised "you now get the child's
location, arrive/leave and SOS alerts" — but the trip events (started,
arrived, late) went only to the journey's own watchers (the requester), so
the second guardian got SOS only. Both guardians now get them; an adult's
one-off trip and a stranger never do.

Patches return plain values only (no bare MagicMock gets JSON-encoded)."""
from datetime import timedelta

from django.utils import timezone

from core import guardian_journey as GJ
from core import guardian_links as GL
from core import journey_watch as JW
from core.models import GuardianLink, JourneyRequest
from core.tests_guardian_journey import GBase
from core.tests_journey100 import mk


class SchoolModeBothGuardiansTests(GBase):
    def setUp(self):
        super().setUp()
        self.ba.relation = "child"            # Mother: Rina is my child
        self.ba.save()
        self.ab.relation = "mother"           # Rina: Mother is my mother
        self.ab.save()
        self.dad = mk("01711000009", "Dad")   # NOT in anyone's My Circle

    def school(self, now):
        loc = timezone.localtime(now)
        day = GJ.DAYS[loc.weekday()]
        s = max(loc - timedelta(minutes=30), loc.replace(hour=0, minute=0))
        e = min(loc + timedelta(hours=2), loc.replace(hour=23, minute=59))
        return {"days": [day], "start": s.strftime("%H:%M"), "end": e.strftime("%H:%M")}

    def school_mode(self):
        r = self.ask(standing=True, minor_declared=True, schedule=self.school(timezone.now()))
        self.assertEqual(r.status_code, 201, r.content)
        rid = r.json()["id"]
        self.act(self.ca, rid, "accept")
        req = JourneyRequest.objects.get(pk=rid)
        self.assertEqual(req.status, "active", req.log)
        return req

    def approve_dad(self):
        link = GL.create_invite(self.b, self.a)
        link = GL.join(self.dad, link.code)
        GL.decide(self.b, link.id, True)
        self.assertTrue(GL.is_guardian(self.dad, self.a))
        self.spy.calls.clear()

    def test_trip_events_reach_both_guardians(self):
        req = self.school_mode()
        self.approve_dad()
        JW.emit(req.journey, "arrived", key="t1")
        self.assertTrue(self.pushes(self.b, "arrived"), "Mother")
        self.assertTrue(self.pushes(self.dad, "arrived"), "Dad (approved 2nd guardian)")
        self.assertFalse(self.pushes(self.c, "arrived"), "a stranger")
        self.assertFalse(self.pushes(self.a, "arrived"), "never the child")

    def test_removed_second_guardian_gets_nothing(self):
        req = self.school_mode()
        self.approve_dad()
        link = GuardianLink.objects.get(guardian=self.dad)
        GL.remove(self.b, link.id)
        self.spy.calls.clear()
        JW.emit(req.journey, "arrived", key="t2")
        self.assertTrue(self.pushes(self.b, "arrived"))
        self.assertFalse(self.pushes(self.dad, "arrived"))

    def test_one_off_trip_stays_private(self):
        # a one-off (not school mode) request on the same child: only the
        # requester, never the co-guardian (each trip is its own consent)
        self.approve_dad()
        r = self.ask(start_in=0, hours=2)
        self.assertEqual(r.status_code, 201, r.content)
        rid = r.json()["id"]
        self.act(self.ca, rid, "accept")
        req = JourneyRequest.objects.get(pk=rid)
        if req.journey is None:
            j, err = GJ.start_trip(req)
            self.assertIsNone(err)
            req.refresh_from_db()
        self.spy.calls.clear()
        JW.emit(req.journey, "arrived", key="t3")
        self.assertTrue(self.pushes(self.b, "arrived"))
        self.assertFalse(self.pushes(self.dad, "arrived"))


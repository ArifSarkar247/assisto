"""track-1215 (board row 12, privacy): the owner can erase the stored route
history now, without removing the tracker; a shared viewer, a stranger and a
driver cannot; the owner sees how long history is kept."""
from datetime import timedelta

from django.utils import timezone

from core.models import (VehicleAccessGrant, VehicleAuditLog, VehicleDailyStat,
                         VehiclePosition)
from core.tests_v1_vehicle import _Base


class VehicleHistoryDeleteTests(_Base):
    def test_owner_sees_how_long_history_is_kept(self):
        r = self.client.get(self.u())
        self.assertEqual(r.data["settings"]["history_days"], 30)

    def test_viewer_never_sees_settings(self):
        VehicleAccessGrant.objects.create(tracker=self.t, grantee=self.fam, kind="family")
        self.as_(self.fam)
        self.assertNotIn("settings", self.client.get(self.u()).data)

    def test_owner_deletes_history_live_position_stays(self):
        VehicleDailyStat.objects.create(tracker=self.t, day=timezone.now().date(), km=3, trips=1)
        r = self.client.delete(self.u("/history"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual((r.data["ok"], r.data["deleted"], r.data["days"]), (True, 3, 1))
        self.assertFalse(VehiclePosition.objects.filter(tracker=self.t).exists())
        self.assertFalse(VehicleDailyStat.objects.filter(tracker=self.t).exists())
        self.t.refresh_from_db()
        self.assertEqual((self.t.last_lat, self.t.state), (23.78, "paired"))
        a = VehicleAuditLog.objects.filter(tracker=self.t, action="history_deleted").get()
        self.assertEqual((a.actor_id, a.detail["positions"]), (self.owner.id, 3))
        route = self.client.get(self.u("/route?hours=24")).data
        self.assertEqual(route.get("trips") or [], [])

    def test_only_this_trackers_history(self):
        from core.models import VehicleTracker
        now = timezone.now()
        other = VehicleTracker.objects.create(owner=self.other, imei="359710000000999", name="B",
                                              state="paired", protocol="gt06", paired_at=now)
        VehiclePosition.objects.create(tracker=other, at=now - timedelta(seconds=5), lat=1, lng=1)
        self.client.delete(self.u("/history"))
        self.assertEqual(VehiclePosition.objects.filter(tracker=other).count(), 1)

    def test_viewer_controller_and_stranger_cannot_delete(self):
        g = VehicleAccessGrant.objects.create(tracker=self.t, grantee=self.fam, kind="family")
        self.as_(self.fam)
        self.assertEqual(self.client.delete(self.u("/history")).status_code, 403)
        g.can_command = True
        g.save()
        self.assertEqual(self.client.delete(self.u("/history")).status_code, 403)
        self.as_(self.other)
        self.assertEqual(self.client.delete(self.u("/history")).status_code, 404)
        self.assertEqual(VehiclePosition.objects.filter(tracker=self.t).count(), 3)

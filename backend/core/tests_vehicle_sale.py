"""vehicle-sale (REMAINING_WORK new-11, mockup 84) — sell a vehicle safely.

Switch off -> 404; only the owner starts (grantee 403, stranger 404); only a
paired vehicle tracker (not a child chip); one open sale per tracker; the
buyer accepts with the code or the QR token and ownership moves in one step;
the seller cannot accept; expired / cancelled / used codes refuse; the
seller's history never reaches the buyer (positions, stats, shares, grants,
commands, geofences, settings wiped; audit rows detached); a theft-like signal
in 7 days blocks start AND accept; engine cut-off for the new owner only after
the label check (wrong digits count, 5 tries lock). All data is made up."""
from datetime import timedelta
from unittest import mock

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from core import feature_flags as FF
from core import vehicle_sale as VSALE
from core.models import (FeatureFlag, User, VehicleAccessGrant, VehicleAuditLog, VehicleCommand,
                         VehicleDailyStat, VehiclePosition, VehicleSale, VehicleShareLink,
                         VehicleTracker)

T = "/api/v1/vehicle/trackers"
SA = "/api/v1/vehicle/sales"
IMEI = "356938035643809"      # a Luhn-valid made-up IMEI

_n = [0]


def _user(name):
    _n[0] += 1
    return User.objects.create_user(name=name, phone="0171%07d" % (5500000 + _n[0]),
                                    password="pw123456")


def _flag(key, on=True):
    FF.ensure_seeded()
    FeatureFlag.objects.filter(key=key).update(enabled_all=on, enabled_play=on)
    FF.invalidate()


def _api(u):
    c = APIClient()
    c.force_authenticate(u)
    return c


class VehicleSaleTests(TestCase):
    def setUp(self):
        _flag("vehicle_safe_sale")
        self.seller = _user("Seller")
        self.buyer = _user("Buyer")
        self.t = VehicleTracker.objects.create(
            owner=self.seller, imei=IMEI, state="paired", name="Seller's Axio",
            geofences=[{"id": 1, "name": "Home", "lat": 23.8, "lng": 90.4, "radius_m": 200}],
            alert_prefs={"ignition_on": True}, speed_limit_kmh=80, odometer_base_km=42000)
        now = timezone.now()
        VehiclePosition.objects.create(tracker=self.t, at=now - timedelta(days=2), lat=23.8, lng=90.4)
        VehicleDailyStat.objects.create(tracker=self.t, day=(now - timedelta(days=2)).date(), km=12)
        VehicleShareLink.objects.create(tracker=self.t, token_hash="h" * 64,
                                        expires_at=now + timedelta(hours=1))
        self.s = _api(self.seller)
        self.b = _api(self.buyer)

    def tearDown(self):
        FF.invalidate()

    def _start(self):
        r = self.s.post("%s/%d/sell" % (T, self.t.pk))
        self.assertEqual(r.status_code, 201, r.data)
        return r.data["sale"]

    def _handover(self, sale, **accept):
        body = accept or {"code": sale["code"]}
        r = self.b.post(SA + "/accept", body, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        r = self.s.post("%s/%d/confirm" % (SA, sale["id"]))
        self.assertEqual(r.status_code, 200, r.data)
        return r

    # ------------------------------------------------------------ switch / who
    def test_switch_off_is_404_everywhere(self):
        _flag("vehicle_safe_sale", on=False)
        self.assertEqual(self.s.post("%s/%d/sell" % (T, self.t.pk)).status_code, 404)
        self.assertEqual(self.b.post(SA + "/accept", {"code": "ABCDEFGH"}, format="json").status_code, 404)
        self.assertFalse(FF.meta("vehicle_safe_sale")["default_on"])

    def test_only_owner_starts(self):
        stranger = _user("Stranger")
        self.assertEqual(_api(stranger).post("%s/%d/sell" % (T, self.t.pk)).status_code, 404)
        fam = _user("Family")
        VehicleAccessGrant.objects.create(tracker=self.t, grantee=fam, kind="family", can_command=True)
        r = _api(fam).post("%s/%d/sell" % (T, self.t.pk))
        self.assertEqual((r.status_code, r.data["reason"]), (403, "not_owner"))

    def test_chip_and_unpaired_refused(self):
        self.t.kind = "chip"
        self.t.save(update_fields=["kind"])
        self.assertEqual(self.s.post("%s/%d/sell" % (T, self.t.pk)).data["reason"], "not_vehicle")
        self.t.kind, self.t.state = "vehicle", "pending"
        self.t.save(update_fields=["kind", "state"])
        self.assertEqual(self.s.post("%s/%d/sell" % (T, self.t.pk)).data["reason"], "not_paired")

    # ------------------------------------------------------------ hand-over
    def test_buyer_accepts_and_history_never_reaches_them(self):
        sale = self._start()
        self.assertEqual(len(sale["code"]), 8)
        self.assertTrue(set(sale["code"]) <= set(VSALE._ALPHABET))
        r = self.b.post(SA + "/accept", {"code": sale["code"].lower()}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertNotIn("code", r.data["sale"])            # the buyer never gets a reusable code
        self.assertEqual(r.data["sale"]["state"], "buyer_ok")
        # buyer confirmed only: nothing moved yet (both must confirm)
        self.assertEqual(VehicleTracker.objects.get(pk=self.t.pk).owner_id, self.seller.id)
        self.assertTrue(VehiclePosition.objects.filter(tracker=self.t).exists())
        # the buyer cannot confirm for the seller
        self.assertEqual(self.b.post("%s/%d/confirm" % (SA, sale["id"])).status_code, 404)
        r = self.s.post("%s/%d/confirm" % (SA, sale["id"]), HTTP_ACCEPT_LANGUAGE="en")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertTrue(r.data["sale"]["record"].startswith("Handed over on"))
        self.assertIsNone(r.data["sale"]["tracker_id"])     # the seller can no longer open it
        t = VehicleTracker.objects.get(pk=self.t.pk)
        self.assertEqual(t.owner_id, self.buyer.id)
        self.assertEqual((t.name, t.geofences, t.alert_prefs, t.speed_limit_kmh), ("", [], {}, 0))
        self.assertEqual(t.odometer_base_km, 42000)        # belongs to the vehicle
        self.assertFalse(VehiclePosition.objects.filter(tracker=t).exists())
        self.assertFalse(VehicleDailyStat.objects.filter(tracker=t).exists())
        self.assertFalse(VehicleShareLink.objects.filter(tracker=t).exists())
        # audit: only the buyer's own row stays on the tracker; old rows kept, detached
        self.assertEqual(list(VehicleAuditLog.objects.filter(tracker=t).values_list("action", flat=True)),
                         ["sale_received"])
        self.assertTrue(VehicleAuditLog.objects.filter(tracker__isnull=True, action="sale_started",
                                                       imei=IMEI).exists())
        # the seller has lost access
        self.assertEqual(self.s.get("%s/%d" % (T, t.pk)).status_code, 404)
        self.assertEqual(self.b.get("%s/%d" % (T, t.pk)).status_code, 200)

    def test_qr_token_accept_and_seller_cannot_accept(self):
        sale = self._start()
        r = self.s.post(SA + "/accept", {"token": sale["token"]}, format="json")
        self.assertEqual(r.data["reason"], "buyer_must_differ")
        r = self.b.post(SA + "/accept", {"token": sale["token"]}, format="json")
        self.assertEqual(r.status_code, 200)
        r = _api(_user("Late")).post(SA + "/accept", {"token": sale["token"]}, format="json")
        self.assertEqual((r.status_code, r.data["reason"]), (409, "closed"))
        self.assertEqual(self.s.post("%s/%d/confirm" % (SA, sale["id"])).status_code, 200)

    def test_new_sale_cancels_old_and_cancel_and_expiry(self):
        first = self._start()
        second = self._start()
        self.assertEqual(VehicleSale.objects.filter(tracker=self.t, state="open").count(), 1)
        self.assertEqual(self.b.post(SA + "/accept", {"code": first["code"]}, format="json").data["reason"],
                         "closed")
        self.assertEqual(self.s.post("%s/%d/cancel" % (SA, second["id"])).data["state"], "cancelled")
        third = self._start()
        VehicleSale.objects.filter(pk=third["id"]).update(expires_at=timezone.now() - timedelta(minutes=1))
        r = self.b.post(SA + "/accept", {"code": third["code"]}, format="json")
        self.assertEqual((r.status_code, r.data["reason"]), (410, "expired"))
        self.assertEqual(VehicleTracker.objects.get(pk=self.t.pk).owner_id, self.seller.id)
        self.assertEqual(self.b.post(SA + "/accept", {"code": "NOPE"}, format="json").status_code, 404)

    # ------------------------------------------------------------ theft guard
    def test_recent_theft_signal_blocks_start(self):
        VehicleAuditLog.objects.create(tracker=self.t, action="alert_device_alarm", imei=IMEI)
        r = self.s.post("%s/%d/sell" % (T, self.t.pk))
        self.assertEqual((r.status_code, r.data["reason"]), (423, "recent_theft_signal"))
        VehicleAuditLog.objects.filter(tracker=self.t).update(at=timezone.now() - timedelta(days=8))
        self.assertEqual(self.s.post("%s/%d/sell" % (T, self.t.pk)).status_code, 201)

    def test_theft_signal_after_start_blocks_accept(self):
        sale = self._start()
        VehicleCommand.objects.create(tracker=self.t, kind="engine_cut", state="queued")
        r = self.b.post(SA + "/accept", {"code": sale["code"]}, format="json")
        self.assertEqual((r.status_code, r.data["reason"]), (423, "recent_theft_signal"))
        self.assertEqual(VehicleTracker.objects.get(pk=self.t.pk).owner_id, self.seller.id)

    def test_theft_signal_between_buyer_and_seller_confirm_blocks_handover(self):
        sale = self._start()
        self.assertEqual(self.b.post(SA + "/accept", {"code": sale["code"]}, format="json").status_code, 200)
        VehicleAuditLog.objects.create(tracker=self.t, action="alert_device_alarm", imei=IMEI)
        r = self.s.post("%s/%d/confirm" % (SA, sale["id"]))
        self.assertEqual((r.status_code, r.data["reason"]), (423, "recent_theft_signal"))
        self.assertEqual(VehicleTracker.objects.get(pk=self.t.pk).owner_id, self.seller.id)

    def test_either_side_can_cancel_before_handover(self):
        sale = self._start()
        self.b.post(SA + "/accept", {"code": sale["code"]}, format="json")
        self.assertEqual(self.b.post("%s/%d/cancel" % (SA, sale["id"])).data["state"], "cancelled")
        self.assertEqual(self.s.post("%s/%d/confirm" % (SA, sale["id"])).data["reason"], "closed")

    def test_both_sides_get_a_dated_record_and_a_notice(self):
        from core.models import NotifEvent
        sale = self._start()
        self._handover(sale)
        for who, role in ((self.s, "seller"), (self.b, "buyer")):
            rec = who.get(SA + "/mine", HTTP_ACCEPT_LANGUAGE="en").json()["sales"][0]
            self.assertEqual((rec["role"], rec["state"]), (role, "accepted"))
            self.assertTrue(rec["record"].startswith("Handed over on"))
            self.assertTrue(rec["accepted_at"])
        seller_note = NotifEvent.objects.filter(user=self.seller, meta__kind="vehicle_sale_handed_over").get()
        self.assertIn("no longer get live location, alerts or engine cut-off", seller_note.body_en)
        self.assertTrue(NotifEvent.objects.filter(user=self.buyer, meta__kind="vehicle_sale_received").exists())
        self.assertTrue(NotifEvent.objects.filter(user=self.seller, meta__kind="vehicle_sale_buyer_ok").exists())
        # a stranger never sees the sale
        self.assertEqual(_api(_user("Nosy")).get("%s/%d" % (SA, sale["id"])).status_code, 404)

    # ------------------------------------------------------------ engine cut-off
    def test_cutoff_needs_label_check_after_hand_over(self):
        sale = self._start()
        self._handover(sale)
        t = VehicleTracker.objects.get(pk=self.t.pk)
        self.assertTrue(VSALE.cut_needs_reverify(t))
        with mock.patch("core.views_vehicle.engine_cut_on", return_value=True):
            r = self.b.post("%s/%d/commands" % (T, t.pk), {"kind": "engine_cut"}, format="json")
        self.assertEqual((r.status_code, r.data["reason"]), (409, "cut_reverify"))
        r = self.b.post("%s/%d/cut-verify" % (T, t.pk), {"label_tail": "000000"}, format="json")
        self.assertEqual(r.data["reason"], "bad_label")
        r = self.b.post("%s/%d/cut-verify" % (T, t.pk), {"label_tail": "৬৪৩৮০৯"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertFalse(VSALE.cut_needs_reverify(VehicleTracker.objects.get(pk=t.pk)))
        r = self.b.post("%s/%d/cut-verify" % (T, t.pk), {"label_tail": "643809"}, format="json")
        self.assertEqual(r.data["reason"], "not_needed")

    def test_label_check_locks_after_five_wrong_tries(self):
        sale = self._start()
        self._handover(sale)
        reasons = [self.b.post("%s/%d/cut-verify" % (T, self.t.pk), {"label_tail": "111111"},
                               format="json").data["reason"] for _ in range(6)]
        self.assertEqual(reasons, ["bad_label"] * 4 + ["locked", "locked"])
        r = self.b.post("%s/%d/cut-verify" % (T, self.t.pk), {"label_tail": "643809"}, format="json")
        self.assertEqual(r.data["reason"], "locked")

    def test_no_sale_no_change_to_cutoff(self):
        self.assertFalse(VSALE.cut_needs_reverify(self.t))

    def test_engine_cut_never_on_a_moving_vehicle_after_hand_over(self):
        from core import vehicle_service as VS
        sale = self._start()
        self._handover(sale)
        self.b.post("%s/%d/cut-verify" % (T, self.t.pk), {"label_tail": "643809"}, format="json")
        t = VehicleTracker.objects.get(pk=self.t.pk)
        now = timezone.now()
        # moving (speed > 0, fresh fix, online): refused
        t.last_seen_at = t.last_fix_at = now
        t.last_speed_kmh, t.ignition = 35.0, True
        t.save()
        ok, reason = VS.cutoff_gate(t, now)
        self.assertFalse(ok)
        self.assertEqual(reason, "moving")
        # stopped now, but the seller's fixes were wiped: no proof it is parked -> still refused
        t.last_speed_kmh = 0.0
        t.save()
        ok, reason = VS.cutoff_gate(t, now)
        self.assertFalse(ok, reason)


class SwitchOffKeepsEngineCutPathTests(TestCase):
    """Lead 26 Dec: with vehicle_safe_sale OFF the engine-cut path does no
    sale lookup at all (same queries as main), even for a vehicle that was
    handed over while the switch was on."""

    def setUp(self):
        self.owner = _user("Owner")
        self.t = VehicleTracker.objects.create(owner=self.owner, imei=IMEI, state="paired")

    def tearDown(self):
        FF.invalidate()

    def test_no_query_and_false_when_off(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        _flag("vehicle_safe_sale", on=False)
        VehicleSale.objects.create(tracker=self.t, seller=_user("Old"), buyer=self.owner, code="ABCDEFGH",
                                   token="t" * 32, state="accepted", accepted_at=timezone.now(),
                                   expires_at=timezone.now())
        FF.rows()   # warm per-process cache, as on a live worker
        with CaptureQueriesContext(connection) as q:
            self.assertFalse(VSALE.cut_needs_reverify(self.t))
        self.assertEqual(len(q), 0)

    def test_engine_cut_request_not_refused_for_reverify_when_off(self):
        _flag("vehicle_safe_sale", on=False)
        VehicleSale.objects.create(tracker=self.t, seller=_user("Old2"), buyer=self.owner, code="HGFEDCBA",
                                   token="u" * 32, state="accepted", accepted_at=timezone.now(),
                                   expires_at=timezone.now())
        with mock.patch("core.views_vehicle.engine_cut_on", return_value=True):
            r = _api(self.owner).post("%s/%d/commands" % (T, self.t.pk), {"kind": "engine_cut"}, format="json")
        self.assertNotEqual(r.data.get("reason"), "cut_reverify")

    def test_on_but_never_sold_is_false(self):
        _flag("vehicle_safe_sale")
        self.assertFalse(VSALE.cut_needs_reverify(self.t))

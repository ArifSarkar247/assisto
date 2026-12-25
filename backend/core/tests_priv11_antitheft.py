"""rows-3-11 — privacy of board row 11 (anti-theft & lost phone).

Each test below FAILED on the code before the fix (pre-branch run named in
owner_actions/ROWS_3_11_BN.md):

  * security/lost-phone gave a circle member helping while the phone is lost
    the IMEIs, the thief's photos (as bearer media links) and the new SIM's
    number; the owner's own answer carried a bearer link too (the app loads
    photos through the auth-checked security/event/<id>/photo);
  * the trusted contact's timeline / web page showed raw device data (ICCID,
    IMEI, numbers) and, on the web page, the owner's own test alarm;
  * every repeated "lost mode on" told the whole circle again;
  * the old evidence upload took a file of any size or type and any number
    of events in one batch;
  * the old path's evidence photos / events and location trail stayed for
    ever on a phone that never checked in again.

Made-up people, numbers and photos only.
"""
import shutil
import tempfile
from datetime import timedelta

from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone

from core import views_antitheft as atv
from core.models import (AntiTheftEngine, AntiTheftEvent, CapturedEvent,
                         FamilyAlert, NotifEvent, PhoneHeartbeat)
from core.tests_b6_antitheft import _Base, _jpeg

LOST = "/api/v1/security/lost-phone"
NEW_SIM = "01911112222"
ICCID = "8988010000000000017"


class _Media(_Base):
    def setUp(self):
        super().setUp()
        self.media = tempfile.mkdtemp(prefix="priv11-")
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        p = override_settings(MEDIA_ROOT=self.media)
        p.enable()
        self.addCleanup(p.disable)

    def lost(self):
        self.phone.armed = True
        self.phone.lost_mode = True
        self.phone.lost_since = timezone.now()
        self.phone.save()

    def legacy_photo(self):
        ev = CapturedEvent(phone=self.phone, kind="intruder_photo", data={})
        ev.photo.save("thief.jpg", ContentFile(_jpeg()), save=True)
        return ev

    def get_as(self, user, path):
        self.client.force_authenticate(user)
        return self.client.get(path)


class LostPhoneViewPrivacyTests(_Media):
    def setUp(self):
        super().setUp()
        self.lost()
        self.photo = self.legacy_photo()
        CapturedEvent.objects.create(
            phone=self.phone, kind="sim_change",
            data={"new_sim": NEW_SIM, "operator": "GP", "iccid": ICCID})

    def test_circle_helper_never_gets_photos_imeis_or_numbers(self):
        r = self.get_as(self.family, LOST + "?phone_id=%d" % self.phone.id)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["viewer"], "circle")
        body = r.content.decode()
        for leak in ("351111111111111", NEW_SIM, ICCID, "thief", "/api/v1/m/"):
            self.assertNotIn(leak, body)
        self.assertIsNone(r.data["imei1"])
        self.assertFalse([e for e in r.data["events"] if e["kind"] == "intruder_photo"])
        self.assertEqual(r.data["sim_change"]["operator"], "GP")
        # where the phone is stays visible to the helper (that is the point)
        self.assertIn("trail", r.data)

    def test_owner_sees_everything_but_no_bearer_photo_link(self):
        r = self.get_as(self.owner, LOST)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["imei1"], "351111111111111")
        self.assertEqual(r.data["sim_change"]["new_sim"], NEW_SIM)
        photos = [e for e in r.data["events"] if e["kind"] == "intruder_photo"]
        self.assertEqual(len(photos), 1)
        self.assertIsNone(photos[0]["photo_url"])
        self.assertNotIn("/api/v1/m/", r.content.decode())
        self.assertTrue(photos[0]["has_photo"])
        # the app's path: the auth-checked owner-only stream by event id
        url = "/api/v1/security/event/%d/photo" % photos[0]["id"]
        self.assertEqual(self.get_as(self.owner, url).status_code, 200)
        self.assertEqual(self.get_as(self.family, url).status_code, 404)


class TrustedContactViewTests(_Media):
    def setUp(self):
        super().setUp()
        self.eng = AntiTheftEngine.objects.create(
            phone=self.phone, enabled=True, enabled_at=timezone.now(),
            alert_member_ids=[self.member.id])
        now = timezone.now()
        self.ev = AntiTheftEvent.objects.create(
            phone=self.phone, client_id="sim-1", kind="sim_change", at=now,
            data={"state": "inserted", "carrier": "GP", "iccid": ICCID,
                  "number": NEW_SIM, "imei": "351111111111111"},
            alerted=True, alerted_at=now, recipients=1)

    def test_family_timeline_has_no_device_ids_or_numbers(self):
        r = self.get_as(self.family, "/api/v1/security/engine/timeline?phone_id=%d"
                        % self.phone.id)
        self.assertEqual(r.status_code, 200)
        row = [e for e in r.data["events"] if e["id"] == self.ev.id][0]
        self.assertEqual(row["data"], {"state": "inserted", "carrier": "GP"})
        for leak in (ICCID, NEW_SIM, "351111111111111"):
            self.assertNotIn(leak, r.content.decode())
        own = self.get_as(self.owner, "/api/v1/security/engine/timeline")
        row = [e for e in own.data["events"] if e["id"] == self.ev.id][0]
        self.assertEqual(row["data"]["iccid"], ICCID)    # the owner keeps it all

    def test_web_watch_page_lists_only_what_the_contact_may_see(self):
        now = timezone.now()
        AntiTheftEvent.objects.create(
            phone=self.phone, client_id="t-1", kind="test", at=now,
            alerted=True, alerted_at=now, recipients=1)
        AntiTheftEvent.objects.create(
            phone=self.phone, client_id="on-1", kind="online", at=now,
            alerted=True, alerted_at=now, recipients=1)
        tok = atv.watch_token(self.phone, self.family)
        self.client.force_authenticate(None)
        r = self.client.get("/w/phone/%s?lang=en" % tok)
        self.assertEqual(r.status_code, 200)
        page = r.content.decode()
        self.assertIn("SIM changed", page)          # a real alert stays
        self.assertNotIn("Test alert", page)        # the owner's own test
        self.assertNotIn("Back online", page)       # a silent ping


class LostModeAlertOnceTests(_Media):
    def _counts(self):
        return (NotifEvent.objects.filter(user=self.family).count(),
                FamilyAlert.objects.filter(user=self.owner).count())

    def test_second_lost_mode_on_does_not_tell_the_circle_again(self):
        self.client.force_authenticate(self.owner)
        r = self.client.post("/api/v1/security/lost-mode", {"on": True}, format="json")
        self.assertEqual(r.status_code, 200)
        first = self._counts()
        self.assertGreater(first[0], 0)
        for msg in ("Please call me", "Please call me again"):
            r = self.client.post("/api/v1/security/lost-mode",
                                 {"on": True, "message": msg}, format="json")
            self.assertEqual(r.status_code, 200)
        self.assertEqual(self._counts(), first)
        self.phone.refresh_from_db()
        self.assertEqual(self.phone.lost_message, "Please call me again")


class EvidenceUploadBoundsTests(_Media):
    URL = "/api/v1/security/events"

    def test_photo_must_be_a_small_image(self):
        self.client.force_authenticate(self.owner)
        big = SimpleUploadedFile("big.jpg", _jpeg(6 * 1024 * 1024), "image/jpeg")
        r = self.client.post(self.URL, {"kind": "intruder_photo", "file": big},
                             format="multipart")
        self.assertEqual(r.status_code, 413)
        self.assertEqual(r.data["reason"], "photo_too_large")
        txt = SimpleUploadedFile("a.jpg", b"#!/bin/sh\necho made-up\n", "image/jpeg")
        r = self.client.post(self.URL, {"kind": "intruder_photo", "file": txt},
                             format="multipart")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data["reason"], "not_a_photo")
        self.assertFalse(CapturedEvent.objects.filter(phone=self.phone).exists())
        ok = SimpleUploadedFile("ok.jpg", _jpeg(), "image/jpeg")
        r = self.client.post(self.URL, {"kind": "intruder_photo", "file": ok},
                             format="multipart")
        self.assertEqual(r.status_code, 200)

    def test_one_batch_is_bounded(self):
        self.client.force_authenticate(self.owner)
        r = self.client.post(self.URL, {"events": [
            {"kind": "failed_unlock", "data": {"count": i}} for i in range(120)]},
            format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["stored"], 50)
        self.assertEqual(CapturedEvent.objects.filter(phone=self.phone).count(), 50)


class LegacyRetentionTests(_Media):
    def test_old_evidence_and_trail_expire_on_a_silent_phone(self):
        now = timezone.now()
        ev = self.legacy_photo()
        path = ev.photo.path
        CapturedEvent.objects.filter(pk=ev.pk).update(created_at=now - timedelta(days=40))
        fresh = CapturedEvent.objects.create(phone=self.phone, kind="failed_unlock")
        old_hb = PhoneHeartbeat.objects.create(phone=self.phone, lat=23.7, lng=90.4)
        PhoneHeartbeat.objects.filter(pk=old_hb.pk).update(at=now - timedelta(days=2))
        new_hb = PhoneHeartbeat.objects.create(phone=self.phone, lat=23.71, lng=90.41)
        atv.prune_expired(now=now)
        self.assertFalse(CapturedEvent.objects.filter(pk=ev.pk).exists())
        self.assertTrue(CapturedEvent.objects.filter(pk=fresh.pk).exists())
        import os
        self.assertFalse(os.path.exists(path))
        self.assertFalse(PhoneHeartbeat.objects.filter(pk=old_hb.pk).exists())
        self.assertTrue(PhoneHeartbeat.objects.filter(pk=new_hb.pk).exists())

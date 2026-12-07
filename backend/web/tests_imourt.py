"""imou-rt (owner 6 Dec): the owner's REAL Imou camera test is recorded step
by step for HIS OWN camera and shown in Owner Admin -> Imou test cameras
(checklist + log + a report to copy), so a failure is debuggable without the
owner explaining. Everything runs against the simulated Imou cloud
(core.logic.cctv_connect.mocks) — never the real Imou API.

1. link (OK / wrong code) + camera online land in the log; the code never does
2. live + playback through the app's stream endpoint (HLS vs honest sdk_only)
3. an alarm push (person, photo, latency) -> alert row; checklist all green
4. a push for a camera that is not imported -> "push_unlinked"
5. a CUSTOMER's camera never writes the log and never shows on the page
6. report text: codes and numbers only (no signed URL, no code, no key)
7. pure logic: eligibility, checklist states, the 10-second bar
"""
import json
import os
import time
from unittest import mock

from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from core import integrations
from core.logic import cctv_realtest as RT
from core.logic.cctv_connect import mocks as M
from core.models import CctvCloudLink, Integration, ShopCamera, ShopSite
from web.tests_o2_owner_admin import OwnerBase

_KEY = Fernet.generate_key().decode()
SN, CODE = "SIMRANGER2C", "L2C3D4"


def setUpModule():
    os.environ["INTEGRATIONS_FERNET_KEY"] = _KEY
    integrations._FERNET = None


def tearDownModule():
    integrations._FERNET = None


def _jpeg():
    from io import BytesIO
    from PIL import Image
    b = BytesIO()
    Image.new("RGB", (640, 360), (90, 120, 150)).save(b, "JPEG")
    return b.getvalue()


def _push(serial, human=True, age_s=2.0, alarm_id="a1"):
    """A capabilityEvent push shaped like open.imoulife.com's sample."""
    return {"msgType": "detection.motion.detected", "deviceId": serial, "channelId": "0",
            "time": int(time.time() - age_s), "alarmId": alarm_id,
            "labelType": "humanAlarm" if human else "",
            "picUrlArray": ["https://pic.easy4ip.com/a/%s.jpg?sig=SECRETQUERY" % alarm_id]}


class _Base(OwnerBase):
    def setUp(self):
        super().setUp()
        from core.logic import imou as IM
        IM._token_cache.clear()
        self.sim = M.VendorSims()
        self.sim.add_device("imou", SN, CODE, channels=1)
        for p in (mock.patch("core.logic.cctv_connect.base.default_http", self.sim.http),
                  mock.patch("core.shop_views._included_cameras", return_value=4),
                  mock.patch("core.callback_links.token_ok", return_value=True),
                  mock.patch("core.logic.imou.fetch_snapshot", return_value=_jpeg())):
            p.start()
            self.addCleanup(p.stop)
        Integration.objects.create(slug="imou", status="working",
                                   enc_blob=integrations._encrypt(self.sim.cfg("imou")))

    def link(self, code=CODE):
        self.ready()
        return self.post("/owner/imou-devices", {"action": "add", "serial": SN, "code": code,
                                                 "consent": "1", "name": "Desk"})

    def owner_events(self):
        out = []
        for s in ShopSite.objects.filter(owner=self.owner):
            out.extend(RT.events(s))
        return out

    def callback(self, msg):
        return APIClient().post("/api/v1/shop/imou/callback/anytoken", json.dumps(msg),
                                content_type="application/json")


class RealTestFlowTests(_Base):
    def test_full_owner_test_is_recorded_and_shown(self):
        self.assertEqual(self.link().status_code, 302)
        steps = [(e["step"], e["ok"]) for e in self.owner_events()]
        self.assertIn(("link", True), steps)
        self.assertIn(("online", True), steps)
        cam = ShopCamera.objects.get(site__owner=self.owner)
        api = APIClient()
        api.force_authenticate(self.owner)
        # live (HLS from the simulated cloud) and playback (sim has no record
        # HLS -> honest sdk_only = a FAIL row with the reason)
        r = api.post("/api/v1/cctv/connect/cameras/%d/stream" % cam.id, {"kind": "live"},
                     format="json")
        self.assertEqual(r.status_code, 200, r.data)
        r = api.post("/api/v1/cctv/connect/cameras/%d/stream" % cam.id,
                     {"kind": "playback", "start": time.time() - 600, "end": time.time() - 540},
                     format="json")
        self.assertEqual(r.status_code, 200, r.data)
        # a person walks past: the push arrives 2 s after the camera saw it
        r = self.callback(_push(SN))
        self.assertTrue(r.data["events"][0]["raised"], r.data)
        evs = self.owner_events()
        alert = [e for e in evs if e["step"] == "alert"][-1]
        self.assertTrue(alert["ok"] and alert["human"] and alert["photo"])
        self.assertLess(alert["latency_s"], RT.FAST_ALERT_S)
        play = [e for e in evs if e["step"] == "playback"][-1]
        self.assertEqual((play["ok"], play.get("code")), (False, "sdk_only"))
        live = [e for e in evs if e["step"] == "live"][-1]
        self.assertTrue(live["ok"])
        self.assertEqual(live["host"], "hls.easy4ip.com")          # host only
        chk = RT.checklist(evs)
        for c in ("link", "online", "live", "alert", "alert_person", "alert_photo", "alert_fast"):
            self.assertTrue(chk[c]["ok"], c)
        self.assertFalse(chk["playback_hls"]["ok"])
        # Owner Admin shows it, with the reason, and leaks nothing
        html = self.c.get("/owner/imou-devices").content.decode()
        self.assertIn('id="rt-checks"', html)
        self.assertIn('data-check="alert_fast" data-state="pass"', html)
        self.assertIn('data-check="playback_hls" data-state="fail"', html)
        self.assertIn('id="rt-report"', html)
        blob = html + json.dumps(evs)
        for secret in (CODE, "SECRETQUERY", "ims", "?sig="):
            self.assertNotIn(secret, blob, secret)
        self.assertNotIn(SN, json.dumps(evs))                      # serial: last 4 only
        # a fresh test empties the log
        self.assertEqual(self.post("/owner/imou-devices", {"action": "clear_rt"}).status_code, 302)
        self.assertEqual(self.owner_events(), [])

    def test_owner_admin_playback_probe(self):
        self.link()
        cam = ShopCamera.objects.get(site__owner=self.owner)
        r = self.post("/owner/imou-devices", {"action": "test_playback", "camera": cam.id})
        self.assertEqual(r.status_code, 302)
        e = [x for x in self.owner_events() if x["step"] == "playback"][-1]
        # the simulated cloud lists the SD recording but gives no record HLS
        self.assertEqual((e["ok"], e["code"], e["decision"], e["records"]),
                         (False, "sdk_only", "admin_probe", 1))
        # with a record HLS (as the real Imou API documents) it passes
        from core.logic import imou as IM
        with mock.patch.object(IM.ImouClient, "record_hls",
                               return_value="https://cmgw.easy4ip.com/r/x.m3u8?sig=SECRETQUERY"):
            self.post("/owner/imou-devices", {"action": "test_playback", "camera": cam.id})
        e = [x for x in self.owner_events() if x["step"] == "playback"][-1]
        self.assertEqual((e["ok"], e["proto"], e["source"], e["host"]),
                         (True, "hls", "sd", "cmgw.easy4ip.com"))
        self.assertNotIn("SECRETQUERY", json.dumps(self.owner_events()))
        # another owner's camera id is ignored
        self.assertEqual(self.post("/owner/imou-devices",
                                   {"action": "test_playback", "camera": 999999}).status_code, 302)

    def test_wrong_code_is_a_failed_link_with_the_reason(self):
        self.link(code="WRONG1")
        e = [x for x in self.owner_events() if x["step"] == "link"][-1]
        self.assertFalse(e["ok"])
        self.assertIn(e["code"], ("DV1003", "wrong_code", "vendor_wrong_code"))
        self.assertTrue(RT.hint(e["code"], "en").startswith("Safety Code wrong"))
        html = self.c.get("/owner/imou-devices").content.decode()
        self.assertIn('data-check="link" data-state="fail"', html)
        self.assertNotIn("WRONG1", html + json.dumps(self.owner_events()))

    def test_push_for_a_camera_not_imported_yet(self):
        self.ready()
        site = ShopSite.objects.create(owner=self.owner, name="Owner test (Imou)", kind="home")
        CctvCloudLink.objects.create(site=site, provider="imou", mode="device_code",
                                     label="Imou", serials=["SIMNOTIMPORTED"], status="active")
        self.callback(_push("SIMNOTIMPORTED", alarm_id="u1"))
        e = [x for x in RT.events(ShopSite.objects.get(pk=site.pk))
             if x["step"] == "push_unlinked"]
        self.assertEqual(len(e), 1)
        self.assertEqual((e[0]["ok"], e[0]["code"], e[0]["sn"]), (False, "unknown_camera", "…RTED"))

    def test_customer_camera_never_writes_the_log(self):
        U = get_user_model()
        cust = U.objects.create_user(name="Customer", phone="01710009111", password="pw")
        site = ShopSite.objects.create(owner=cust, name="Shop", kind="shop")
        ShopCamera.objects.create(site=site, name="Gate", vendor="imou",
                                  vendor_ref="SIMCUST0001:0", enabled=True)
        r = self.callback(_push("SIMCUST0001", alarm_id="c1"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(RT.events(ShopSite.objects.get(pk=site.pk)), [])
        self.assertIsNone(RT.record(site, "live", True))
        self.ready()
        self.assertNotIn("SIMCUST0001", self.c.get("/owner/imou-devices").content.decode())


class RealTestLogicTests(TestCase):
    def test_checklist_states_and_fast_bar(self):
        evs = [{"step": "alert", "ok": True, "human": False, "photo": True, "latency_s": 14.0},
               {"step": "playback", "ok": True, "proto": "hls"}]
        c = RT.checklist(evs)
        self.assertTrue(c["alert"]["ok"] and c["alert_photo"]["ok"] and c["playback_hls"]["ok"])
        self.assertFalse(c["alert_person"]["ok"])
        self.assertFalse(c["alert_fast"]["ok"])          # 14 s > 10 s bar
        self.assertIsNone(c["live"]["ok"])               # not tried
        c = RT.checklist(evs + [{"step": "alert", "ok": True, "human": True, "latency_s": 3.0}])
        self.assertTrue(c["alert_fast"]["ok"] and c["alert_person"]["ok"])

    def test_meta_is_whitelisted_and_report_is_clean(self):
        U = get_user_model()
        boss = U.objects.create_superuser(name="Owner", phone="01710009222", password="pw")
        site = ShopSite.objects.create(owner=boss, name="Home", kind="home")
        e = RT.record(site, "live", False, "TK1002?x=1", serial="ABCDEFG12345",
                      url="https://x.easy4ip.com/l.m3u8?token=SECRET", app_secret="S3",
                      host=RT.host_of("https://x.easy4ip.com/l.m3u8?token=SECRET"))
        self.assertEqual(e["code"], "TK1002x1")
        self.assertEqual(e["sn"], "…2345")
        self.assertEqual(e["host"], "x.easy4ip.com")
        self.assertNotIn("url", e)
        self.assertNotIn("app_secret", e)
        txt = RT.report_text(RT.events(ShopSite.objects.get(pk=site.pk)), "bn")
        self.assertIn("লাইভ খুলল", txt)
        self.assertNotIn("SECRET", txt)
        self.assertNotIn("ABCDEFG", txt)
        self.assertIsNone(RT.record(site, "not_a_step", True))
        for i in range(RT.MAX_EVENTS + 5):                 # ring buffer
            RT.record(site, "online", True)
        self.assertEqual(len(RT.events(ShopSite.objects.get(pk=site.pk))), RT.MAX_EVENTS)


class RecordingsTests(_Base):
    """imou-rt (6 Dec): "Past clips" lists the camera's SD recordings from the
    (simulated) Imou cloud by time; the phone only ever gets our short-lived
    HLS link, never an Imou token; honest states; the owner's checklist."""

    def setUp(self):
        super().setUp()
        self.assertEqual(self.link().status_code, 302)
        self.cam = ShopCamera.objects.get(site__owner=self.owner)
        self.api = APIClient()
        self.api.force_authenticate(self.owner)

    def get(self, day=""):
        return self.api.get("/api/v1/cctv/connect/cameras/%d/recordings%s"
                            % (self.cam.id, "?day=" + day if day else ""))

    def test_list_then_play_and_checklist(self):
        r = self.get()
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["state"], "ok")
        seg = r.data["segments"][0]
        self.assertGreater(seg["end"], seg["start"])
        self.assertGreaterEqual(seg["minutes"], 1)
        self.assertNotIn("token", json.dumps(r.data).lower())          # never an Imou token
        from core.logic import imou as IM
        with mock.patch.object(IM.ImouClient, "record_hls",
                               return_value="https://cmgw.easy4ip.com/r/x.m3u8?sig=ABC"):
            p = self.api.post("/api/v1/cctv/connect/cameras/%d/stream" % self.cam.id,
                              {"kind": "playback", "start": seg["start"],
                               "end": min(seg["end"], seg["start"] + 600)}, format="json")
        self.assertEqual((p.status_code, p.data["proto"]), (200, "hls"))
        self.assertEqual(p.data["expires_s"], 600)
        chk = RT.checklist(self.owner_events())
        self.assertTrue(chk["recordings"]["ok"])
        self.assertTrue(chk["playback_hls"]["ok"])
        html = self.c.get("/owner/imou-devices").content.decode()
        self.assertIn('data-check="recordings" data-state="pass"', html)

    def test_newest_first_and_100_cap(self):
        from core.logic import imou as IM
        rows = [{"beginTime": "2026-12-01 %02d:00:00" % h, "endTime": "2026-12-01 %02d:30:00" % h}
                for h in range(8, 11)]
        with mock.patch.object(IM.ImouClient, "local_records", return_value=rows) as m:
            r = self.get("2026-12-01")
        self.assertEqual(m.call_args[0][-1], "1-100")
        starts = [s["start"] for s in r.data["segments"]]
        self.assertEqual(starts, sorted(starts, reverse=True))
        # 10:00 Dhaka = 04:00 UTC
        from datetime import datetime, timezone as tz
        self.assertEqual(datetime.fromtimestamp(starts[0], tz.utc).hour, 4)
        self.assertEqual(r.data["segments"][0]["minutes"], 30)
        self.assertFalse(r.data["more"])

    def test_honest_states(self):
        from core.logic import imou as IM
        with mock.patch.object(IM.ImouClient, "local_records", return_value=[]):
            self.assertEqual(self.get().data["state"], "none")
        with mock.patch.object(IM.ImouClient, "local_records",
                               side_effect=IM.ImouError("DV1007", "offline")):
            r = self.get()
        self.assertEqual(r.data["state"], "offline")
        evs = [e for e in self.owner_events() if e["step"] == "recordings"]
        self.assertFalse(evs[-1]["ok"])
        CctvCloudLink.objects.update(status="revoked")
        self.assertEqual(self.get().data["state"], "relink")

    def test_other_people_and_viewers_without_live(self):
        U = get_user_model()
        stranger = U.objects.create_user(name="Other", phone="01710009333", password="pw")
        api = APIClient()
        api.force_authenticate(stranger)
        r = api.get("/api/v1/cctv/connect/cameras/%d/recordings" % self.cam.id)
        self.assertEqual(r.status_code, 404)
        from core.models import ShopSiteViewer
        ShopSiteViewer.objects.create(site=self.cam.site, user=stranger, live_ok=False)
        self.assertEqual(api.get("/api/v1/cctv/connect/cameras/%d/recordings"
                                 % self.cam.id).status_code, 404)


class PlaybackMeterTests(_Base):
    """imou-rt (7 Dec): recording playback is cloud video like live — the
    owner's monthly cap applies, and the watched seconds reach his meter
    through the same session as live (touch / end)."""

    def setUp(self):
        super().setUp()
        self.assertEqual(self.link().status_code, 302)
        self.cam = ShopCamera.objects.get(site__owner=self.owner)
        self.api = APIClient()
        self.api.force_authenticate(self.owner)

    def get(self):
        return self.api.get("/api/v1/cctv/connect/cameras/%d/recordings" % self.cam.id)

    def play(self):
        from core.logic import imou as IM
        seg = self.get().data["segments"][0]
        with mock.patch.object(IM.ImouClient, "record_hls",
                               return_value="https://cmgw.easy4ip.com/r/x.m3u8?sig=ABC"):
            return self.api.post("/api/v1/cctv/connect/cameras/%d/stream" % self.cam.id,
                                 {"kind": "playback", "start": seg["start"],
                                  "end": min(seg["end"], seg["start"] + 600)}, format="json")

    def test_playback_opens_a_metered_session_and_end_counts_it(self):
        from datetime import timedelta
        from django.utils import timezone
        from core import cctv_traffic as CTR
        r = self.play()
        self.assertEqual(r.status_code, 200, r.data)
        vid = r.data["id"]
        self.assertTrue(r.data["estimate"])
        self.assertEqual(r.data["kbps"], 512)
        t = self.api.post("/api/v1/watchman/cameras/%d/vendor_live/%s/touch" % (self.cam.id, vid),
                          {}, format="json")
        self.assertEqual(t.status_code, 200, t.data)
        secs, _ref = CTR.vendor_end(self.cam, vid, 120,
                                    now=timezone.now() + timedelta(seconds=150))
        self.assertEqual(secs, 120)
        doc = CTR.month_doc(self.cam.site.owner_id)
        self.assertEqual(doc["vsess"][vid]["secs"], 120)

    def test_monthly_cap_blocks_playback_honestly(self):
        with mock.patch("core.cctv_traffic.relay_decision",
                        return_value={"allow": False, "pct": 100, "level": "paused"}):
            r = self.play()
        self.assertEqual((r.status_code, r.data.get("error")), (402, "relay_cap"))
        e = [x for x in self.owner_events() if x["step"] == "playback"][-1]
        self.assertEqual((e["ok"], e["code"]), (False, "relay_cap"))

    def test_live_kind_is_not_metered_here(self):
        r = self.api.post("/api/v1/cctv/connect/cameras/%d/stream" % self.cam.id,
                          {"kind": "live"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertNotIn("id", r.data)

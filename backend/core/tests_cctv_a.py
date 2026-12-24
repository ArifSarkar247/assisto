"""cctv-a (owner order 004 A, 24 Dec): EZVIZ and Dahua DoLynk at Imou's level
for "Past clips", the data meter / brand quota counted for all three brand
clouds, and the 40 % worst case (tiers + 7-day trial) with DoLynk inside.

Everything runs against recorded fixtures (testdata/cctv_traces) and the
simulated brand clouds (core.logic.cctv_connect.mocks) — never a real camera
credential, never a real provider API.

1. Fixtures: the EZVIZ "video files by time" answer and the DoLynk "local
   device videos" answer parse to {start, end} epochs, newest first, broken
   rows skipped.
2. Adapters on the simulated clouds: EZVIZ / DoLynk (Open IoT) / DoLynk
   (Open ARC) list a day's recordings; a window that crosses the device's
   midnight is clamped (EZVIZ refuses two days); offline is said honestly;
   "no recording" is an empty day, not an error.
3. End to end through the API (owner logged in): link -> import -> the
   recordings day list (ok / none / offline) -> the clips page names the
   brand ("recordings_brand") while the old Imou-only "cloud_playback"
   field stays false for them -> a Dahua playback is metered (meter id, end
   with seconds -> the owner's month meter AND the DoLynk free-quota
   counter, counted once) -> a paused cap refuses Dahua playback (402).
4. Money: DoLynk in the profit table, the worst camera stays EZVIZ, every
   tier and every trial row >= 40 %, a real DoLynk price that breaks 40 %
   is flagged by the Profit Guard warnings, and the table says when the
   worst case is only an assumption (caps not enforced, DoLynk unverified).
"""
import json
import time
from datetime import timedelta
from unittest import mock

from django.test import SimpleTestCase
from django.utils import timezone

from core import integrations
from core import tests_e2e_cctv as E2E
from core.logic import cctv_connect as CC
from core.logic import cctv_plan as CP
from core.logic.cctv_connect import mocks as M
from core.tests_cctv_traces import trace
from core.tests_cctvconnect import _clear_caches, _enable, setUpModule, tearDownModule  # noqa: F401

BD = 6 * 3600


def _day_bounds(days_back=1, now=None):
    """(start, end) epoch of a whole Dhaka day `days_back` days ago."""
    now = now or time.time()
    midnight = (now + BD) // 86400 * 86400 - BD
    start = midnight - days_back * 86400
    return start, start + 86400 - 1


# ====================================================================== 1
class FixtureTests(SimpleTestCase):
    def setUp(self):
        _clear_caches()

    def test_ezviz_video_by_time_fixture(self):
        body = trace("ezviz_video_by_time.json")
        seen = []

        def http(url, form, timeout, headers=None):
            seen.append((url, dict(form)))
            if url.endswith("/api/lapp/token/get"):
                return 200, json.dumps({"code": "200", "data": {
                    "accessToken": "at.fx", "expireTime": int((time.time() + 3600) * 1000),
                    "areaDomain": "https://isgpopen.ezvizlife.com"}})
            return 200, body
        a = CC.adapter("ezviz", http=http, cfg={"app_key": "k", "app_secret": "s"})
        # 2027-01-01 Dhaka day
        start = 1798740000.0
        res = a.recordings({"serials": ["SIMEZTRACE1"]}, "SIMEZTRACE1", 1, start, start + 86399)
        self.assertEqual([(s["start"], s["end"]) for s in res["segments"]],
                         [(1798765800.0, 1798767600.0), (1798762200.0, 1798762500.0)])
        self.assertEqual(res["segments"][1]["type"], "ALARM")
        self.assertFalse(res["more"])
        url, form = seen[-1]
        self.assertTrue(url.endswith("/api/lapp/video/by/time"), url)
        self.assertEqual((form["recType"], form["channelNo"]), (2, 1))
        self.assertEqual(form["startTime"], int(start * 1000))
        self.assertEqual(form["accessToken"], "at.fx")

    def test_dolynk_local_records_fixture(self):
        a = CC.adapter("dolynk", cfg={"access_key": "a", "secret_key": "s",
                                      "product_id": "1", "api_base": "https://open-api-sg.dolynkcloud.com"})
        recs = json.loads(trace("dolynk_query_local_records.json"))["data"]["records"]
        with mock.patch.object(type(a), "_records", return_value=recs), \
                mock.patch.object(type(a), "_client", return_value=None):
            res = a.recordings({"serials": ["X"]}, "X", 0, 1798740000.0, 1798826399.0)
        # device-local (Dhaka) 11:30-12:00 and 10:30-10:35 -> epochs, newest first
        self.assertEqual([(s["start"], s["end"]) for s in res["segments"]],
                         [(1798781400.0, 1798783200.0), (1798777800.0, 1798778100.0)])
        self.assertEqual(res["segments"][0]["type"], "All")
        self.assertFalse(res["more"])


# ====================================================================== 2
class AdapterRecordingsTests(SimpleTestCase):
    def setUp(self):
        _clear_caches()
        self.sim = M.VendorSims()
        self.sim.add_device("ezviz", "SIMEZREC1", "ABC123", channels=2)
        self.sim.add_device("dolynk", "SIMDLREC1", "ABC123", channels=2)

    def ad(self, v):
        return CC.adapter(v, http=self.sim.http, cfg=self.sim.cfg(v))

    def test_ezviz_lists_a_day_and_clamps_midnight(self):
        a = self.ad("ezviz")
        g = a.link_device("SIMEZREC1", "ABC123")
        start, end = _day_bounds(1)
        res = a.recordings(g, "SIMEZREC1", 1, start, end)
        self.assertEqual(len(res["segments"]), 2)
        self.assertGreater(res["segments"][0]["start"], res["segments"][1]["start"])
        for s in res["segments"]:
            self.assertEqual(s["end"] - s["start"], 120)
            self.assertTrue(start <= s["start"] < end)
        # a window from 23:00 the day before: clamped to the end day, no error
        res = a.recordings(g, "SIMEZREC1", 1, start - 3600, start + 3000)
        self.assertTrue(res["segments"])
        self.assertTrue(all(s["start"] >= start for s in res["segments"]))

    def test_ezviz_offline_and_empty_day(self):
        a = self.ad("ezviz")
        g = a.link_device("SIMEZREC1", "ABC123")
        start, end = _day_bounds(1)
        self.sim.devs["ezviz"]["SIMEZREC1"].no_records = True
        self.assertEqual(a.recordings(g, "SIMEZREC1", 1, start, end),
                         {"segments": [], "more": False})
        self.sim.devs["ezviz"]["SIMEZREC1"].online = False
        with self.assertRaises(CC.ConnectError) as e:
            a.recordings(g, "SIMEZREC1", 1, start, end)
        self.assertEqual(e.exception.hint, "offline")

    def test_dolynk_iot_lists_a_day(self):
        a = self.ad("dolynk")
        g = a.link_device("SIMDLREC1", "ABC123")
        start, end = _day_bounds(1)
        res = a.recordings(g, "SIMDLREC1", 0, start, end)
        self.assertEqual(len(res["segments"]), 2)
        self.assertEqual(res["segments"][-1]["start"], start)
        self.assertGreater(res["segments"][0]["start"], res["segments"][1]["start"])
        # midnight-crossing window starts at the end day's 00:00
        res = a.recordings(g, "SIMDLREC1", 0, start - 7200, start + 600)
        self.assertEqual(res["segments"][-1]["start"], start)
        self.assertIn("/open-api/api-iot/device/queryLocalRecords", self.sim.dl_calls)

    def test_dolynk_no_recording_is_an_empty_day(self):
        a = self.ad("dolynk")
        with mock.patch.object(type(a), "_records",
                               side_effect=CC.ConnectError("IDV0127", "Record video does not exist",
                                                           "no_stream")):
            self.assertEqual(a.recordings({"serials": ["SIMDLREC1"]}, "SIMDLREC1", 0, *_day_bounds(1)),
                             {"segments": [], "more": False})
        with mock.patch.object(type(a), "_records",
                               side_effect=CC.ConnectError("IDV002", "offline", "offline")):
            with self.assertRaises(CC.ConnectError):
                a.recordings({"serials": ["SIMDLREC1"]}, "SIMDLREC1", 0, *_day_bounds(1))

    def test_dolynk_arc_lists_a_shared_device(self):
        self.sim.devs["dolynk"]["SIMDLREC1"].arc_account = "rahim.shop@dmss.test"
        a = self.ad("dolynk_arc")
        start, end = _day_bounds(1)
        res = a.recordings({"serials": ["SIMDLREC1"]}, "SIMDLREC1", 0, start, end)
        self.assertEqual(len(res["segments"]), 1)
        self.assertEqual(res["segments"][0]["start"], start)

    def test_every_brand_cloud_with_live_can_list_recordings(self):
        for pid in ("imou", "ezviz", "dolynk", "dolynk_arc"):
            self.assertTrue(hasattr(CC.ADAPTERS[pid], "recordings"), pid)


# ====================================================================== 3
class RecordingsApiE2ETests(E2E._Base):
    def setUp(self):
        super().setUp()
        _clear_caches()
        self.sim = M.VendorSims()
        for v in ("ezviz", "dolynk", "imou"):
            self.sim.add_device(v, "SIM%sDVR1" % v[:2].upper(), "ABC123", channels=2)
        for p in (mock.patch("core.logic.cctv_connect.base.default_http", self.sim.http),
                  mock.patch("core.shop_views._included_cameras", return_value=10),
                  mock.patch("core.cctv_connect_views._fetch_picture", return_value=E2E._jpeg())):
            p.start()
            self.addCleanup(p.stop)
        self.sid = self.site["id"]
        self.owner.is_staff = True          # developer-account binds = owner test devices
        self.owner.save(update_fields=["is_staff"])

    def connect(self, v):
        serial = "SIM%sDVR1" % v[:2].upper()
        _enable(v, self.sim.cfg(v))
        r = self.client.post("/api/v1/cctv/connect/%s/link" % v,
                             {"site": self.sid, "serial": serial, "code": "ABC123", "consent": True},
                             format="json")
        self.assertEqual(r.status_code, 201, r.data)
        link = r.data["link"]
        r = self.client.get("/api/v1/cctv/connect/links/%d/devices" % link["id"])
        ch = r.data["devices"][0]["channels"][0]["no"]
        r = self.client.post("/api/v1/cctv/connect/links/%d/import" % link["id"],
                             {"items": [{"serial": serial, "channel": ch, "name": "Gate %s" % v}]},
                             format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.last_ch = int(ch)
        return serial, r.data["added"][0]

    def day(self):
        return (timezone.localtime(timezone.now()) - timedelta(days=1)).date().isoformat()

    def recordings(self, cam_id, day=None):
        r = self.client.get("/api/v1/cctv/connect/cameras/%d/recordings?day=%s"
                            % (cam_id, day or self.day()))
        self.assertEqual(r.status_code, 200, r.data)
        return r.data

    def clips_cameras(self):
        r = self.client.get("/api/v1/shop/watchman/clips?site=%d" % self.sid)
        self.assertEqual(r.status_code, 200, r.data)
        return {c["id"]: c for c in r.data["cameras"]}

    def test_ezviz_past_clips_day_list_offline_and_brand(self):
        serial, cam = self.connect("ezviz")
        d = self.recordings(cam["id"])
        self.assertEqual(d["state"], "ok", d)
        self.assertEqual(len(d["segments"]), 2)
        self.assertEqual(d["segments"][0]["minutes"], 2)
        self.assertEqual(d["day"], self.day())
        rows = self.clips_cameras()
        self.assertEqual(rows[cam["id"]]["recordings_brand"], "ezviz")
        # the old field stays Imou-only: older apps word that screen for Imou
        self.assertFalse(rows[cam["id"]]["cloud_playback"])
        # an empty day / the camera offline are said plainly
        self.sim.devs["ezviz"][serial].no_records = True
        self.assertEqual(self.recordings(cam["id"])["state"], "none")
        self.sim.devs["ezviz"][serial].online = False
        self.assertEqual(self.recordings(cam["id"])["state"], "offline")
        # a family member without live permission gets nothing
        from rest_framework.test import APIClient
        fam = APIClient()
        fam.force_authenticate(self.family)
        self.assertEqual(fam.get("/api/v1/cctv/connect/cameras/%d/recordings" % cam["id"]).status_code,
                         404)

    def test_dahua_past_clips_and_metered_playback_counted_once(self):
        from core import cctv_traffic as CT
        from core.models import CctvVendorUsage
        serial, cam = self.connect("dolynk")
        d = self.recordings(cam["id"])
        self.assertEqual(d["state"], "ok", d)
        self.assertEqual(len(d["segments"]), 2)
        self.assertEqual(self.clips_cameras()[cam["id"]]["recordings_brand"], "dahua")
        seg = d["segments"][-1]
        r = self.client.post("/api/v1/cctv/connect/cameras/%d/stream" % cam["id"],
                             {"kind": "playback", "start": int(seg["start"]) + 5,
                              "end": int(seg["start"]) + 65}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["proto"], "hls")
        self.assertTrue(r.data.get("id"), "Dahua playback must open a meter session: %r" % r.data)
        self.assertTrue(r.data.get("estimate"))
        # no up-front estimate: counted once, at the end, from the seconds
        self.assertFalse(CctvVendorUsage.objects.filter(provider="dolynk", traffic_mb__gt=0).exists())
        vid = r.data["id"]

        def back(doc):          # the recording played for 2 minutes
            vs = dict(doc.get("vsess") or {})
            vs[vid] = dict(vs[vid], start=vs[vid]["start"] - 120)
            doc["vsess"] = vs
            return doc
        CT._update(self.owner.pk, timezone.now(), back)
        r = self.client.post("/api/v1/watchman/cameras/%d/vendor_live/%s/end" % (cam["id"], vid),
                             {"seconds": 60}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertGreater(r.data["seconds"], 0)
        doc = CT.month_doc(self.owner.pk)
        self.assertGreater(int(doc["cams"][str(cam["id"])].get("vendor_est_bytes") or 0), 0)
        u = CctvVendorUsage.objects.get(provider="dolynk")
        self.assertGreater(u.traffic_mb, 0)
        mb = u.traffic_mb
        # a second end of the same view adds nothing (idempotent)
        self.client.post("/api/v1/watchman/cameras/%d/vendor_live/%s/end" % (cam["id"], vid),
                         {"seconds": 60}, format="json")
        u.refresh_from_db()
        self.assertEqual(u.traffic_mb, mb)

    def test_dahua_playback_refused_at_a_paused_cap(self):
        serial, cam = self.connect("dolynk")
        with mock.patch("core.cctv_traffic.cfg",
                        return_value={"confirmed": True, "relay_mb": 0, "trial_relay_mb": 0}):
            r = self.client.post("/api/v1/cctv/connect/cameras/%d/stream" % cam["id"],
                                 {"kind": "playback"}, format="json")
        self.assertEqual(r.status_code, 402, r.data)
        self.assertEqual(r.data["error"], "relay_cap")

    def test_real_test_log_gets_ezviz_and_dahua_alerts(self):
        """The owner's real-test checklist ("alert" lines) for EZVIZ (poll)
        and Dahua (DoLynk sync), not only the Imou callback."""
        from core import cashguard_views as CGV
        from core import cctv_connect_views as V
        from core.logic import cctv_realtest as RT
        from core.logic import ezviz as EZ
        from core.models import ShopSite, ShopEvent
        from datetime import timedelta as _td
        ShopSite.objects.filter(pk=self.sid).update(
            away={"until": (timezone.now() + _td(days=1)).isoformat()})   # armed at any CI hour
        ez_serial, ez_cam = self.connect("ezviz")
        dl_serial, dl_cam = self.connect("dolynk")
        self.sim.push_alarm("dolynk", dl_serial, self.last_ch, "human")
        V.sync_all()
        client = EZ.EzvizClient("ezk", "ezs", http=lambda u, f, t: self.sim.http(u, f, t, {}))
        self.sim.push_alarm("ezviz", ez_serial, 1, "human")
        self.assertEqual(CGV.poll_ezviz(client=client, getter=lambda url: E2E._jpeg()), 1)
        self.assertTrue(ShopEvent.objects.filter(camera_id=ez_cam["id"]).exists())
        evs = [e for e in RT.events(ShopSite.objects.get(pk=self.sid)) if e["step"] == "alert"]
        by = {e["vendor"]: e for e in evs}
        self.assertIn("dahua", by, evs)
        self.assertIn("ezviz", by, evs)
        for v in ("dahua", "ezviz"):
            self.assertTrue(by[v]["ok"], by[v])
            self.assertTrue(by[v]["human"], by[v])
            self.assertIn("latency_s", by[v])
            self.assertEqual(by[v]["sn"][-4:], (dl_serial if v == "dahua" else ez_serial)[-4:])
        for v in ("dahua", "ezviz"):
            chk = RT.checklist(evs, v)
            self.assertTrue(chk["alert"]["ok"], v)
            self.assertTrue(chk["alert_person"]["ok"], v)
            self.assertTrue(chk["alert_photo"]["ok"], v)

    def test_imou_keeps_both_fields(self):
        serial, cam = self.connect("imou")
        rows = self.clips_cameras()
        self.assertTrue(rows[cam["id"]]["cloud_playback"])
        self.assertEqual(rows[cam["id"]]["recordings_brand"], "imou")

    def test_unlinked_camera_has_no_recordings_entry(self):
        from core.models import ShopCamera
        c = ShopCamera.objects.create(site_id=self.sid, name="Old EZVIZ", vendor="ezviz",
                                      kind="edge_webhook", vendor_ref="EZ:SIMNOLINK:1")
        rows = self.clips_cameras()
        self.assertEqual(rows[c.id]["recordings_brand"], "")
        self.assertEqual(self.recordings(c.id)["state"], "relink")


# ====================================================================== 4
class ProfitFortyTests(SimpleTestCase):
    def test_dolynk_in_the_table_and_worst_camera_unchanged(self):
        t = CP.profit_table()
        vendors = {r["vendor"]: r for r in t["per_vendor"]}
        self.assertEqual(set(vendors), {"ezviz", "imou", "dahua", "phone"})
        self.assertLess(vendors["dahua"]["total"], vendors["ezviz"]["total"])
        self.assertAlmostEqual(t["per_camera_cost"], vendors["ezviz"]["total"], places=2)
        self.assertGreaterEqual(t["min_pct"], 40.0)
        self.assertTrue(t["ok"])

    def test_trial_rows_include_dahua_and_stay_40(self):
        t = CP.trial_profit_rows()
        dahua = [r for r in t["rows"] if r["vendor"] == "dahua"]
        self.assertEqual([r["cameras"] for r in dahua], [1, CP.BASE_CAMERAS])
        for r in dahua:
            self.assertGreaterEqual(r["pct"], 40.0, r)
        self.assertEqual(t["below"], [])
        self.assertTrue(t["ok"])

    def test_a_real_dolynk_price_that_breaks_40_is_flagged(self):
        from core.logic import pricing as P
        dear = {"dolynk_device_usd_year": 9.0, "dolynk_traffic_usd_gb": 0.4}
        self.assertFalse(CP.profit_table(dear)["ok"])
        self.assertFalse(CP.trial_profit_rows(dear)["ok"])
        self.assertIn(("dahua", CP.BASE_CAMERAS), CP.trial_profit_rows(dear)["below"])
        cfg = P.DEFAULTS()
        cfg["cctv_plan"] = dict(cfg["cctv_plan"], **dear)
        codes = [w["code"] for w in P.margin_warnings(cfg)]
        self.assertIn("cctv_below_40", codes)
        self.assertIn("cctv_trial_below_40", codes)
        # today's defaults raise neither
        codes = [w["code"] for w in P.margin_warnings(P.DEFAULTS())]
        self.assertNotIn("cctv_trial_below_40", codes)
        self.assertNotIn("cctv_below_40", codes)

    def test_table_says_when_the_worst_case_is_an_assumption(self):
        t = CP.profit_table()
        self.assertFalse(t["worst_case_guaranteed"])         # caps only counted, not enforced
        self.assertEqual(t["assumed_costs"], ["dahua"])
        t = CP.profit_table({"limits_owner_confirmed": True, "dolynk_cost_verified": True})
        self.assertTrue(t["worst_case_guaranteed"])
        self.assertEqual(t["assumed_costs"], [])
        # junk in the new fields falls back to the safe defaults
        c = CP.normalize_cfg({"dolynk_device_usd_year": "x", "dolynk_traffic_usd_gb": 99,
                              "dolynk_cost_verified": "yes"})
        self.assertEqual(c["dolynk_device_usd_year"], 3.0)
        self.assertEqual(c["dolynk_traffic_usd_gb"], 10.0)
        self.assertIs(c["dolynk_cost_verified"], False)

    def test_quota_provider_for_every_metered_brand(self):
        from core import cctv_connect_views as V
        from core.logic.cctv_connect import quota as Q
        for vendor in ("imou", "ezviz", "dahua"):
            self.assertIn(V.QUOTA_PROVIDER[vendor], Q.FREE, vendor)


# ====================================================================== 5
class OneTileServerMirrorTests(SimpleTestCase):
    """The owner's default home shortcuts (server mirror of the Dart
    catalog): Shop Box is not a tile of its own any more; a stored default
    that still names it gets the CCTV tile, never two camera tiles."""

    def test_shop_box_maps_to_cctv(self):
        from core.logic import home_defaults as HD
        self.assertNotIn("shop_box", HD.CATALOG)
        self.assertIn("watchman", HD.CATALOG)
        out = HD.normalize(["shop_box", "money", "watchman", "notes", "family", "tax"])
        self.assertEqual(out.count("watchman"), 1)
        self.assertNotIn("shop_box", out)
        self.assertEqual(len(out), HD.COUNT)
        self.assertEqual(HD.validate(["shop_box", "money", "notes", "ai_chat", "family", "tax"]), [])
        self.assertIn("home_quick_duplicate",
                      HD.validate(["shop_box", "watchman", "notes", "ai_chat", "family", "tax"]))

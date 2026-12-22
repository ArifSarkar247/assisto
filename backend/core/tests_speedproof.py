"""speedproof: the Guard Box live-request fast path, the CI-only timing
middleware, and the screen-speed regression guard (tools/speedproof/guard.py)."""
import importlib.util
import json
import os
import tempfile
from datetime import timedelta
from pathlib import Path
from unittest import mock

from django.db import connection
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.http import HttpResponse

from core import ci_timing
from core.tests_shop_ops import _Base

ROOT = Path(__file__).resolve().parents[2]


class LivePollTests(_Base):
    def _online(self):
        r = self.dev().post("/api/v1/shop/heartbeat",
                            {"camera_token": self.cam.camera_token, "caps": ["live"]},
                            format="json")
        self.assertEqual(r.status_code, 200)
        return r

    def _pending(self):
        return self.dev().get("/api/v1/shop/live/pending",
                              HTTP_X_SHOP_TOKEN=self.cam.camera_token)

    def test_heartbeat_tells_the_phone_how_often_to_poll(self):
        self.assertEqual(self._online().data["live_poll_s"], 4)
        with override_settings(SHOP_LIVE_POLL_S=0):
            self.assertEqual(self._online().data["live_poll_s"], 0)
        with override_settings(SHOP_LIVE_POLL_S=999):
            self.assertEqual(self._online().data["live_poll_s"], 60)

    def test_empty_poll_is_cheap(self):
        self._online()
        with CaptureQueriesContext(connection) as q:
            r = self._pending()
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["sessions"], [])
        self.assertEqual(r.data["poll_s"], 4)
        # token -> camera (1) + one EXISTS; no sweep UPDATEs, no ICE config
        self.assertLessEqual(len(q.captured_queries), 3, [x["sql"] for x in q.captured_queries])
        self.assertFalse(any(x["sql"].lstrip().upper().startswith("UPDATE")
                             for x in q.captured_queries))

    def test_poll_sees_a_new_live_request_at_once(self):
        self._online()
        with mock.patch("core.logic.rtc.throttle_decision",
                        return_value={"throttled": False, "reason": ""}):
            s = self.client.post("/api/v1/shop/live/start", {"camera": self.cam.id},
                                 format="json")
            self.assertEqual(s.status_code, 201, s.data)
            p = self._pending()
        self.assertEqual([x["id"] for x in p.data["sessions"]], [s.data["id"]])
        self.assertIn("ice", p.data["sessions"][0])

    def test_expired_request_is_not_offered(self):
        from core.models import ShopLiveSession
        self._online()
        with mock.patch("core.logic.rtc.throttle_decision",
                        return_value={"throttled": False, "reason": ""}):
            sid = self.client.post("/api/v1/shop/live/start", {"camera": self.cam.id},
                                   format="json").data["id"]
        ShopLiveSession.objects.filter(pk=sid).update(
            expires_at=ShopLiveSession.objects.get(pk=sid).created - timedelta(seconds=1))
        self.assertEqual(self._pending().data["sessions"], [])

    def test_bad_token_refused(self):
        r = self.dev().get("/api/v1/shop/live/pending", HTTP_X_SHOP_TOKEN="nope")
        self.assertIn(r.status_code, (401, 403))


class CiTimingTests(SimpleTestCase):
    def test_line_format(self):
        line = ci_timing.timing_line("GET", "/api/v1/circle/chats?x=1", 200, 12.345, 7, now_ms=5)
        self.assertEqual(line, "CITIMING 5 GET /api/v1/circle/chats 200 12.3 7\n")

    def test_middleware_writes_only_api_requests(self):
        with tempfile.TemporaryDirectory() as d:
            log = os.path.join(d, "t.log")
            with override_settings(CI_TIMING_LOG=log):
                mw = ci_timing.CiTimingMiddleware(lambda r: HttpResponse("ok"))
                rf = RequestFactory()
                mw(rf.get("/api/v1/me"))
                mw(rf.get("/static/x.css"))
            rows = open(log).read().splitlines()
        self.assertEqual(len(rows), 1)
        p = rows[0].split()
        self.assertEqual(p[0:3], ["CITIMING", p[1], "GET"])
        self.assertEqual(p[3:5], ["/api/v1/me", "200"])

    def test_off_without_a_log_file(self):
        with override_settings(CI_TIMING_LOG=""):
            mw = ci_timing.CiTimingMiddleware(lambda r: HttpResponse("ok"))
            self.assertEqual(mw(RequestFactory().get("/api/v1/me")).status_code, 200)

    def test_not_in_production_settings(self):
        from django.conf import settings
        self.assertNotIn("core.ci_timing.CiTimingMiddleware", settings.MIDDLEWARE)


def _guard():
    spec = importlib.util.spec_from_file_location("sp_guard", ROOT / "tools/speedproof/guard.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class SpeedGuardTests(SimpleTestCase):
    BASE = {"slack_pct": 20, "floor_ms": 50,
            "screens": {"home_cold": 1000, "chat_open_warm": 400, "quran_ayah_cold": 600}}

    def test_more_than_20_percent_slower_fails(self):
        g = _guard()
        bad = g.compare(self.BASE, {"home_cold": 1300, "chat_open_warm": 400, "quran_ayah_cold": 600})
        self.assertEqual([b["screen"] for b in bad], ["home_cold"])

    def test_within_20_percent_or_noise_floor_passes(self):
        g = _guard()
        # exactly +20%, +10%, and faster
        ok = g.compare(self.BASE, {"home_cold": 1200, "chat_open_warm": 440, "quran_ayah_cold": 500})
        self.assertEqual(ok, [])

    def test_small_screen_needs_both_percent_and_floor(self):
        g = _guard()
        base = {"slack_pct": 20, "floor_ms": 50, "screens": {"x": 100}}
        self.assertEqual(g.compare(base, {"x": 145}), [])      # +45%, only +45 ms
        self.assertEqual(len(g.compare(base, {"x": 151})), 1)  # +51 ms and +51%

    def test_missing_or_timed_out_screen_fails(self):
        g = _guard()
        bad = g.compare(self.BASE, {"home_cold": 900, "chat_open_warm": None})
        self.assertEqual(sorted(b["screen"] for b in bad), ["chat_open_warm", "quran_ayah_cold"])

    def test_extract_from_perf_json(self):
        g = _guard()
        perf = {"flows": [{"id": "s03_circle", "opens": {
            "circle_list_cold": {"ready_ms": 420, "timed_out": False},
            "circle_list_warm": {"ready_ms": 380, "timed_out": False},
            "chat_open_cold": {"ready_ms": None, "timed_out": True}}}]}
        got = g.measured(perf)
        self.assertEqual(got["circle_list_cold"], 420)
        self.assertIsNone(got["chat_open_cold"])

    def test_baseline_is_the_median_of_every_run_and_pass(self):
        g = _guard()
        run1 = {"flows": [{"id": "s08_plans", "opens": {
            "credits_warm": {"ready_ms": 517, "timed_out": False, "samples": [534, 336, 517]},
            "plans_cold": {"ready_ms": None, "timed_out": True}}}],
            "route_cold": {"summary": {"plans": {"frame_ms_median": 16}}}}
        run2 = {"flows": [{"id": "s08_plans", "opens": {
            "credits_warm": {"ready_ms": 380, "timed_out": False},
            "plans_cold": {"ready_ms": 341, "timed_out": False}}}]}
        b = g.baseline_from([run1, run2], ["1", "2"])
        self.assertEqual(b["screens"]["credits_warm"], 450)   # median(336,380,517,534)=448.5 -> 450
        self.assertEqual(b["screens"]["plans_cold"], 350)     # the timeout is not a sample
        self.assertEqual(b["screens"]["proc_plans"], 20)
        self.assertEqual(b["samples_per_screen"]["credits_warm"], 4)
        self.assertEqual(b["run_id"], "1,2")

    def test_committed_baseline_is_valid(self):
        b = json.loads((ROOT / "tools/speedproof/baseline.json").read_text())
        self.assertEqual(b["slack_pct"], 20)
        self.assertTrue(b["screens"])
        self.assertTrue(all(isinstance(v, int) and v > 0 for v in b["screens"].values()))


def _collect():
    spec = importlib.util.spec_from_file_location("p2_collect", ROOT / "tools/perf2gb/collect.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class RepeatPassMedianTests(SimpleTestCase):
    """run_perf.sh PERF_REPEATS: every timed screen is the MEDIAN of its
    passes (one emulator hiccup is not a regression; a screen that hangs in
    most passes still fails the guard)."""

    def _write(self, d, name, vals):
        opens = {k: ({"ready_ms": v, "timed_out": False} if v is not None
                     else {"ready_ms": None, "timed_out": True}) for k, v in vals.items()}
        (d / "device" / name).write_text(json.dumps({"flows": [{"id": "s11_cctv", "opens": opens}]}))

    def test_median_and_timeouts(self):
        c = _collect()
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / "device").mkdir()
            self._write(d, "perf.json", {"a": 510, "b": None, "c": 300, "d": 400})
            self._write(d, "perf_pass2.json", {"a": 336, "b": None, "c": None})
            self._write(d, "perf_pass3.json", {"a": 340, "b": 335, "c": 320})
            f = {x["id"]: x for x in c.parse_flows(d)}["s11_cctv"]["opens"]
        self.assertEqual((f["a"]["ready_ms"], f["a"]["samples"]), (340, [510, 336, 340]))
        self.assertTrue(f["b"]["timed_out"])          # 2 of 3 passes timed out
        self.assertIsNone(f["b"]["ready_ms"])
        self.assertEqual(f["c"]["ready_ms"], 320)     # 1 timeout = the slowest sample
        self.assertEqual(f["d"]["ready_ms"], 400)     # not repeated: as measured
        self.assertNotIn("samples", f["d"])

    def test_no_repeat_files_leave_the_single_pass_alone(self):
        c = _collect()
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / "device").mkdir()
            self._write(d, "perf.json", {"a": 510})
            f = c.parse_flows(d)[0]["opens"]["a"]
        self.assertEqual(f, {"ready_ms": 510, "timed_out": False})


class MemAndRasterVerdictTests(SimpleTestCase):
    """perfmem (22 Dec): s-flows now take a dumpsys sample (PERF_MEM
    <id>__after), so their PSS bar is measured; on the CI emulator (software
    rendering) raster is shown but marked, and the UI thread is graded. The
    bars themselves never change."""

    EMU = {"ro.product.model": "Android SDK built for x86_64", "ro.hardware.egl": "emulation"}
    PHONE = {"ro.product.model": "RMX3491", "ro.hardware.egl": "mali"}

    def _flow(self, raster_p90=47.5, ui_p90=5.2, ui_jank=4.5):
        fr = {"frames": 60, "frame_ms_p90": raster_p90, "janky_pct": 54.2,
              "build_ms_p90": ui_p90, "janky_ui_pct": ui_jank}
        return {"id": "s15_quran", "ok": True,
                "opens": {"quran_ayah_cold": {"ready_ms": 525, "timed_out": False, "frames": fr}}}

    def test_bars_unchanged(self):
        c = _collect()
        self.assertEqual((c.TARGET["frame_p90_ms"], c.TARGET["janky_pct"], c.TARGET["pss_mb"]),
                         (16.0, 5.0, 250))

    def test_s_flow_memory_is_measured_from_its_after_sample(self):
        c = _collect()
        no = c.verdict_flow(self._flow(), {}, sw_raster=True)
        self.assertFalse(no["mem_measured"])
        self.assertFalse(no["ok_mem"])                       # no sample is never a pass
        mem = {"s15_quran__after": {"pss_mb": 231.4}}
        v = c.verdict_flow(self._flow(), mem, sw_raster=True)
        self.assertTrue(v["mem_measured"])
        self.assertEqual(v["peak_pss_mb"], 231.4)
        self.assertTrue(v["ok_mem"])
        self.assertFalse(c.verdict_flow(self._flow(), {"s15_quran__after": {"pss_mb": 251}},
                                        sw_raster=True)["ok_mem"])
        with tempfile.TemporaryDirectory() as t:     # the dumpsys file the host writes
            d = Path(t)
            (d / "mem").mkdir()
            (d / "mem" / "s15_quran__after.txt").write_text(
                "App Summary\n  Java Heap:  20000\n  TOTAL PSS:   236954  TOTAL RSS:  300000\n")
            self.assertEqual(c.parse_mem(d)["s15_quran__after"]["pss_mb"], 231.4)

    def test_emulator_grades_ui_thread_and_marks_raster(self):
        c = _collect()
        self.assertTrue(c.software_raster(self.EMU))
        self.assertFalse(c.software_raster(self.PHONE))
        mem = {"s15_quran__after": {"pss_mb": 231.4}}
        v = c.verdict_flow(self._flow(), mem, sw_raster=True)
        self.assertFalse(v["ok_jank"])                       # raster still measured + failing
        self.assertTrue(v["ok_jank_ui"])
        self.assertTrue(v["pass"])
        self.assertFalse(v["pass_incl_raster"])
        self.assertFalse(v["raster_graded"])
        self.assertIn("not a real-phone number", v["raster_note"])
        # UI thread over the same bar still fails
        self.assertFalse(c.verdict_flow(self._flow(ui_p90=20.3, ui_jank=13.0), mem,
                                        sw_raster=True)["pass"])
        # a real GPU: raster is graded exactly as before
        p = c.verdict_flow(self._flow(), mem, sw_raster=False)
        self.assertFalse(p["pass"])
        self.assertTrue(p["raster_graded"])

    def test_report_labels_raster_on_the_emulator(self):
        c = _collect()
        mem = {"s15_quran__after": {"pss_mb": 231.4}}
        f = self._flow()
        f["verdict"] = c.verdict_flow(f, mem, sw_raster=True)
        r = {"profile": "2gb", "run_id": "1", "device": self.EMU, "software_raster": True,
             "cold": {"summary": {k: {"runs": 0, "am_total_ms_median": None,
                                      "first_frame_ms_median": None, "screen_ms_median": None}
                                  for k in ("fresh", "home")}},
             "cold_ok": False, "flows": [f], "mem": mem, "rss_peak_mb": None,
             "lmk": {"lmkd_kills": 0, "exit_info_low_memory": 0, "app_deaths_during_flows": []}}
        md = c.render_md(r)
        self.assertIn("emulator software rendering - not a real-phone number", md)
        self.assertIn("231.4 MB", md)
        self.assertIn("47.5 ms (SW)", md)


# ---------------------------------------------------------------- chat seen
from core.tests_c3_msg import _Base as _C3Base  # noqa: E402


class ChatSeenBulkTests(_C3Base):
    def test_opening_a_delivered_chat_is_a_few_queries_not_one_per_message(self):
        from core.models import CircleReceipt
        from core.views_c3_msg import sync_delivered
        ids = [self.send(self.cb, self.ba, "sp%d" % i) for i in range(60)]
        sync_delivered(self.a)       # A's phone got them: delivered, not seen
        self.assertEqual(CircleReceipt.objects.filter(
            user=self.a, message_id__in=ids, seen_at__isnull=True).count(), 60)
        with CaptureQueriesContext(connection) as q:
            r = self.ca.post("/api/v1/circle/%d/seen" % self.ab.id, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["updated"], 60)
        self.assertLess(len(q.captured_queries), 45, len(q.captured_queries))
        self.assertEqual(CircleReceipt.objects.filter(
            user=self.a, message_id__in=ids, seen_at__isnull=True).count(), 0)
        # B (the sender) sees read ticks
        self.assertEqual(self.status_of(self.cb, self.ba, ids[-1]), "read")

    def test_query_count_does_not_grow_with_messages(self):
        from core.views_c3_msg import sync_delivered
        for i in range(10):
            self.send(self.cb, self.ba, "a%d" % i)
        sync_delivered(self.a)
        with CaptureQueriesContext(connection) as q1:
            self.ca.post("/api/v1/circle/%d/seen" % self.ab.id, format="json")
        for i in range(50):
            self.send(self.cb, self.ba, "b%d" % i)
        sync_delivered(self.a)
        with CaptureQueriesContext(connection) as q2:
            self.ca.post("/api/v1/circle/%d/seen" % self.ab.id, format="json")
        self.assertLessEqual(len(q2.captured_queries), len(q1.captured_queries) + 3)


# ---------------------------------------------------------------- payments catalog
class CatalogMemoTests(TestCase):
    def test_products_normalizes_the_config_once(self):
        from core.logic import pricing
        from core.payments import catalog
        c = pricing.normalize({})
        real = pricing.normalize
        with mock.patch.object(pricing, "normalize", side_effect=real) as n:
            out = catalog.products("gateway", "en", cfg=c)
        # was one normalize per helper call per sku (dozens); now the given
        # dict once (+ at most a couple inside pricing helpers)
        self.assertLessEqual(n.call_count, 3, n.call_count)
        self.assertEqual(out, catalog.products("gateway", "en", cfg=pricing.normalize({})))

    def test_a_raw_dict_is_still_normalized(self):
        from core.payments import catalog
        raw = {"plans": {"premium": {"price": "123"}}}
        self.assertEqual(catalog._cfg(raw)["plans"]["premium"]["price"], 123)
        self.assertNotIn("payments", raw)   # never mutated


# ---------------------------------------------------------------- Family night preview
from core.tests_fcbrain import V as _FV, cl as _fcl, Base as _FcBase  # noqa: E402


class NightPreviewCacheTests(_FcBase):
    def test_second_open_reuses_the_preview(self):
        from core import family_brain as FB
        FB.ping(self.kid, {"battery": 60})
        r1 = _fcl(self.mom).get("%s/family/brain/night-news" % _FV)
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.json()["card"]["source"], "preview")
        with CaptureQueriesContext(connection) as q1:
            _fcl(self.mom).get("%s/family/brain/night-news" % _FV)
        from django.core.cache import cache
        cache.clear()
        with CaptureQueriesContext(connection) as q2:
            r3 = _fcl(self.mom).get("%s/family/brain/night-news" % _FV)
        self.assertLess(len(q1.captured_queries), len(q2.captured_queries))
        self.assertEqual(r3.json()["card"], r1.json()["card"])

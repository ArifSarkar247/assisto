"""cctvprivacy (row 9, 14 Dec) — privacy zones ("privacy mask").

The owner draws a privacy zone; every alert photo of that camera is stored
with it blacked out (one choke point: shop_views._ingest_event), the zone is
saved without schedule / options, and a photo that cannot be masked is never
stored unmasked.
"""
import io

from django.core.files.base import ContentFile
from django.test import SimpleTestCase
from django.utils import timezone

from core import tests_e2e_cctv as E2E
from core.logic import cctv_privacy as PRIV
from core.logic import watchman as WM

LEFT_HALF = [[0, 0], [0.5, 0], [0.5, 1], [0, 1]]


def _bright_jpeg(w=320, h=180):
    from PIL import Image
    im = Image.new("RGB", (w, h), (230, 200, 120))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=90)
    return b.getvalue()


def _mean(raw, box):
    from PIL import Image
    im = Image.open(io.BytesIO(raw)).convert("L")
    w, h = im.size
    x1, y1, x2, y2 = box
    crop = im.crop((int(x1 * w), int(y1 * h), int(x2 * w), int(y2 * h)))
    px = list(crop.getdata())
    return sum(px) / len(px)


class PurePrivacyTests(SimpleTestCase):
    def test_polys_only_privacy_zones_of_a_v2_config(self):
        cfg = {"v": 2, "zones": [{"id": "z1", "type": "restricted", "points": LEFT_HALF},
                                 {"id": "z2", "type": "privacy", "points": LEFT_HALF},
                                 {"id": "z3", "type": "privacy", "points": [[0, 0], [1, 1]]}]}
        self.assertEqual(PRIV.privacy_polys(cfg), [[(0.0, 0.0), (0.5, 0.0), (0.5, 1.0), (0.0, 1.0)]])
        self.assertEqual(PRIV.privacy_polys({"zones": cfg["zones"]}), [])   # legacy config
        self.assertEqual(PRIV.privacy_polys(None), [])

    def test_mask_blacks_out_inside_and_keeps_outside(self):
        out = PRIV.mask_jpeg(_bright_jpeg(), [[(0, 0), (0.5, 0), (0.5, 1), (0, 1)]])
        self.assertLess(_mean(out, (0.02, 0.05, 0.45, 0.95)), 8)
        self.assertGreater(_mean(out, (0.6, 0.05, 0.98, 0.95)), 150)

    def test_no_polys_is_a_no_op_and_garbage_is_none(self):
        raw = _bright_jpeg()
        self.assertIs(PRIV.mask_jpeg(raw, []), raw)
        self.assertIsNone(PRIV.mask_jpeg(b"not a picture", [[(0, 0), (1, 0), (1, 1)]]))

    def test_normalize_keeps_privacy_always_on(self):
        clean = WM.normalize_zone_config({"zones": [{
            "type": "privacy", "points": LEFT_HALF,
            "schedule": {"days": [0], "start": "09:00", "end": "10:00"},
            "opts": {"dwell_s": 30}}]})
        z = clean["zones"][0]
        self.assertEqual(z["type"], "privacy")
        self.assertNotIn("schedule", z)
        self.assertNotIn("opts", z)
        with self.assertRaises(WM.ZoneError):
            WM.normalize_zone_config({"zones": [{"type": "privacy", "points": [[0, 0], [1, 1]]}]})


class PrivacyIngestTests(E2E._Base):
    def setUp(self):
        super().setUp()
        from core.models import ShopCamera
        self.cam = ShopCamera.objects.get(pk=self.add_camera("onvif", "Yard")["id"])

    def save_zones(self, zones):
        r = self.client.post("/api/v1/shop/cameras/%d/zones" % self.cam.id,
                             {"zone_config": {"zones": zones, "schedule": None,
                                              "sensitivity": "medium", "quiet_hours": None}},
                             format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.cam.refresh_from_db()
        return r

    def ingest(self, raw, etype="person_detected"):
        from core import shop_views as SV
        return SV._ingest_event(self.cam.site, self.cam,
                                {"type": etype, "signals": {"person": True, "conf": 0.8}},
                                timezone.now(), ContentFile(raw, name="s.jpg"))

    def test_alert_photo_is_stored_with_the_privacy_zone_black(self):
        r = self.save_zones([{"type": "privacy", "points": LEFT_HALF, "label": "Neighbour"}])
        self.assertEqual(r.data["zone_config"]["zones"][0]["type"], "privacy")
        decision, ev = self.ingest(_bright_jpeg())
        self.assertIsNotNone(ev, decision)
        ev.snapshot.open("rb")
        stored = ev.snapshot.read()
        self.assertLess(_mean(stored, (0.02, 0.05, 0.45, 0.95)), 8)
        self.assertGreater(_mean(stored, (0.6, 0.05, 0.98, 0.95)), 150)
        # the owner still gets the alert (push) — only the picture is masked
        self.assertTrue(self.shop_pushes())

    def test_without_privacy_zone_the_photo_is_untouched(self):
        decision, ev = self.ingest(_bright_jpeg())
        self.assertIsNotNone(ev, decision)
        ev.snapshot.open("rb")
        self.assertGreater(_mean(ev.snapshot.read(), (0.02, 0.05, 0.45, 0.95)), 150)

    def test_unreadable_photo_is_never_stored_unmasked(self):
        from unittest import mock
        self.save_zones([{"type": "privacy", "points": LEFT_HALF}])
        with mock.patch.object(PRIV, "mask_jpeg", return_value=None):
            decision, ev = self.ingest(_bright_jpeg())
        self.assertIsNotNone(ev, decision)
        self.assertFalse(ev.snapshot)

"""cctvprivacy (row 9, 14 Dec) — PRIVACY ZONES ("privacy mask", as Hik-Connect /
EZVIZ / Imou call it): the owner draws an area on the camera's picture (a
neighbour's window, a bathroom door, the road) and

  * every alert photo of that camera is stored with the area BLACKED OUT —
    the server masks it before the photo is ever saved, so the push, the
    alert card, the family's phones and the evidence pack never show it
    (one choke point for every source: phone camera, Guard Box, Shop Box,
    camera webhooks, brand clouds);
  * the phone camera ignores movement and people inside it (the app side,
    app/lib/cctv/phone_zone_watch.dart).

Live video and recorded clips are NOT masked here (honest, said in the app):
for those the camera's own privacy mask is the tool.

Pure helpers + one Django-free JPEG function (Pillow). Points are normalised
0..1 on the stored photo, exactly as the zone editor draws them.
"""
import io

PRIVACY = "privacy"
MAX_PX = 4096


def privacy_polys(zone_config):
    """The privacy polygons ([[x, y], ...], 0..1) of a v2 zone config."""
    if not isinstance(zone_config, dict) or zone_config.get("v") != 2:
        return []
    out = []
    for z in zone_config.get("zones") or []:
        if not isinstance(z, dict) or z.get("type") != PRIVACY:
            continue
        pts = z.get("points") or []
        poly = []
        for p in pts:
            try:
                x, y = float(p[0]), float(p[1])
            except (TypeError, ValueError, IndexError, KeyError):
                poly = []
                break
            poly.append((min(max(x, 0.0), 1.0), min(max(y, 0.0), 1.0)))
        if len(poly) >= 3:
            out.append(poly)
    return out


def mask_jpeg(raw, polys, quality=80):
    """JPEG/PNG bytes -> JPEG bytes with every polygon filled black, or None
    when the bytes are not a readable image. No polygons -> the input as is."""
    if not polys:
        return raw
    try:
        from PIL import Image, ImageDraw
        im = Image.open(io.BytesIO(raw))
        im = im.convert("RGB")
        if max(im.size) > MAX_PX:
            im.thumbnail((MAX_PX, MAX_PX))
        w, h = im.size
        d = ImageDraw.Draw(im)
        for poly in polys:
            d.polygon([(x * (w - 1), y * (h - 1)) for x, y in poly], fill=(0, 0, 0))
        out = io.BytesIO()
        im.save(out, "JPEG", quality=quality, optimize=True)
        return out.getvalue()
    except Exception:
        return None


def mask_snapshot(cam, snapshot):
    """The event photo of `cam` with its privacy zones blacked out.

    `snapshot` is a Django File (ContentFile) or None. When the camera has
    privacy zones and the photo cannot be read, the photo is DROPPED (never
    stored unmasked) — the alert itself still goes out."""
    if snapshot is None or cam is None:
        return snapshot
    polys = privacy_polys(getattr(cam, "zone_config", None))
    if not polys:
        return snapshot
    from django.core.files.base import ContentFile
    try:
        snapshot.seek(0)
    except Exception:
        pass
    try:
        raw = snapshot.read()
    except Exception:
        return None
    masked = mask_jpeg(raw, polys)
    if not masked:
        return None
    name = getattr(snapshot, "name", None) or "snapshot.jpg"
    return ContentFile(masked, name=name)

"""
ezviz.py — a small client for the EZVIZ Open Platform (open.ezvizlife.com /
open.ys7.com international) for the Smart Cash Guard (owner order 28 Oct,
item 4). KEY-GATED: nothing runs until the owner saves appKey + appSecret in
Owner Admin -> Integrations -> "EZVIZ Open Platform" and the test passes.
Tests inject `http` (no network). NOT YET PROVEN against the real platform —
the request/response shapes follow EZVIZ's public HTTP API docs:

  token      POST https://open.ezvizlife.com/api/lapp/token/get
             form appKey, appSecret -> {"code": "200", "data": {"accessToken",
             "expireTime" (epoch ms), "areaDomain"}}; later calls go to the
             returned areaDomain (tokens are region-bound).
  add        POST <areaDomain>/api/lapp/device/add  accessToken, deviceSerial,
             validateCode (the 6-letter "Verification Code" on the label)
             errors: 20010 wrong code, 20013 added by someone else,
             20017 already in this account, 10002 token expired
  alarms     POST <areaDomain>/api/lapp/alarm/device/list  accessToken,
             deviceSerial, startTime/endTime (ms), status 2, alarmType -1,
             pageSize -> data [{alarmId, alarmType, alarmName, alarmTime,
             alarmPicUrl, isEncrypt, channelNo}]
  capture    POST <areaDomain>/api/lapp/device/capture -> data {picUrl}
  records    POST <areaDomain>/api/lapp/video/by/time  accessToken,
             deviceSerial, channelNo, startTime/endTime (ms, one day),
             recType (2 = local SD / disk) -> data [{startTime, endTime, recType}]

Real-time PUSH needs a separate EZVIZ approval ("message subscription",
applied for by work order) — until then the server POLLS the alarm list once
a minute (command ezviz_poll_alarms) for linked cameras only. Pictures the
device encrypts (isEncrypt = 1, keyed by the verification code we never
store) are NOT downloaded: the alert then carries no photo (honest).
Video: never streamed through the server — EXCEPT (cctvevidence, W7) the
10-s SD-card clip around a person alert for a camera with the paid video
add-on (playback_hls, sub-stream, <= 900 KB), sealed in cctv_store.
"""
import time
from urllib.parse import urlparse

DEFAULT_API_BASE = "https://open.ezvizlife.com"
SNAPSHOT_HOST_SUFFIXES = (".ezvizlife.com", ".ezviz.com", ".ys7.com",
                          ".ezvizru.com", ".hik-connect.com")
TIMEOUT_S = 8
_HUMAN_WORDS = ("human", "person", "people", "pedestrian", "人形", "人体")

_token_cache = {}   # appKey -> (token, area_domain, expires_epoch)

ERROR_HINTS = {
    "20010": "wrong_code", "20013": "taken", "20017": "already_mine",
    "10002": "token_expired", "20002": "no_device", "20007": "offline",
}


class EzvizError(Exception):
    def __init__(self, code, msg=""):
        super().__init__("%s %s" % (code, msg))
        self.code = str(code)
        self.msg = str(msg or "")[:200]

    @property
    def hint(self):
        return ERROR_HINTS.get(self.code, "network" if self.code == "network" else "other")


def _default_http(url, form, timeout):
    import requests
    r = requests.post(url, data=form, timeout=timeout, allow_redirects=False)
    return r.status_code, r.text


def _domain_ok(url):
    try:
        u = urlparse(url)
    except ValueError:
        return False
    host = (u.hostname or "").lower()
    return u.scheme == "https" and any(host.endswith(s) for s in SNAPSHOT_HOST_SUFFIXES)


class EzvizClient:
    def __init__(self, app_key, app_secret, api_base=None, http=None, now=None):
        self.app_key = str(app_key or "").strip()
        self.app_secret = str(app_secret or "").strip()
        self.api_base = (api_base or DEFAULT_API_BASE).rstrip("/")
        self.http = http or _default_http
        self.now = now or time.time

    @classmethod
    def from_integration(cls, http=None):
        from .. import integrations as I
        cfg = I.get("ezviz")
        if not cfg.get("app_key") or not cfg.get("app_secret"):
            return None
        return cls(cfg["app_key"], cfg["app_secret"], cfg.get("api_base"), http=http)

    def _post(self, base, path, form):
        import json
        try:      # cctvconnect: every call counts toward the free trial's daily calls
            from .cctv_connect import quota as _Q
            _Q.bump("ezviz", api=1)
        except Exception:  # noqa: BLE001
            pass
        try:
            status, text = self.http(base + path, form, TIMEOUT_S)
        except Exception as e:  # noqa: BLE001
            raise EzvizError("network", str(e)[:120])
        if status != 200:
            raise EzvizError("http_%s" % status)
        try:
            res = json.loads(text) or {}
        except ValueError:
            raise EzvizError("bad_json")
        code = str(res.get("code", ""))
        if code != "200":
            raise EzvizError(code or "unknown", res.get("msg"))
        return res.get("data")

    def _record(self, ok, code=""):
        """imou-real: a real token result on the Owner Admin EZVIZ card (only
        for the saved app key). Never raises."""
        try:
            from .. import integrations as I
            if (I.get("ezviz") or {}).get("app_key") == self.app_key:
                I.record_check("ezviz", ok, code, "token")
        except Exception:  # noqa: BLE001
            pass

    def token(self):
        hit = _token_cache.get(self.app_key)
        if hit and hit[2] > self.now() + 60:
            return hit[0], hit[1]
        try:
            data = self._post(self.api_base, "/api/lapp/token/get",
                              {"appKey": self.app_key, "appSecret": self.app_secret}) or {}
            tok = data.get("accessToken")
            if not tok:
                raise EzvizError("no_token")
        except EzvizError as e:
            self._record(False, e.code)
            raise
        self._record(True)
        area = str(data.get("areaDomain") or self.api_base).rstrip("/")
        if not _domain_ok(area + "/"):
            area = self.api_base       # never follow a foreign host
        try:
            exp = float(data.get("expireTime")) / 1000.0
        except (TypeError, ValueError):
            exp = self.now() + 3600
        _token_cache[self.app_key] = (tok, area, exp)
        return tok, area

    def call(self, path, form):
        tok, area = self.token()
        try:
            return self._post(area, path, dict(form, accessToken=tok))
        except EzvizError as e:
            if e.code != "10002":
                raise
            _token_cache.pop(self.app_key, None)          # expired: once more
            tok, area = self.token()
            return self._post(area, path, dict(form, accessToken=tok))

    def add_device(self, serial, verification_code):
        return self.call("/api/lapp/device/add",
                         {"deviceSerial": serial, "validateCode": verification_code})

    def delete_device(self, serial):
        """cctvprice: release a device from OUR developer account (official
        open API /api/lapp/device/delete) when the CCTV plan ended unpaid."""
        return self.call("/api/lapp/device/delete", {"deviceSerial": serial})

    def alarms(self, serial, since_ms, until_ms, page_size=20):
        data = self.call("/api/lapp/alarm/device/list", {
            "deviceSerial": serial, "startTime": int(since_ms),
            "endTime": int(until_ms), "status": 2, "alarmType": -1,
            "pageStart": 0, "pageSize": int(page_size)})
        return data if isinstance(data, list) else []

    def is_online(self, serial):
        """cctvx: /api/lapp/device/info -> data.status (1 online, 0 offline).
        No documented call sounds an EZVIZ siren, so there is none here."""
        data = self.call("/api/lapp/device/info", {"deviceSerial": serial}) or {}
        v = data.get("status") if isinstance(data, dict) else None
        if v in (1, "1"):
            return True
        if v in (0, "0"):
            return False
        return None

    def capture(self, serial, channel=1):
        data = self.call("/api/lapp/device/capture",
                         {"deviceSerial": serial, "channelNo": int(channel)}) or {}
        return data.get("picUrl") or ""

    # ---- cctvevidence (W7): SD card + playback (official Open API) ----
    def sd_status(self, serial):
        """/api/lapp/device/format/status -> [{index, name, status,
        formattingRate}] (status 0 normal, 1 error, 2 not formatted,
        3 formatting). EZVIZ does not report the card SIZE here."""
        data = self.call("/api/lapp/device/format/status", {"deviceSerial": serial})
        if isinstance(data, dict):        # cctvalerts: tolerate a wrapped list
            data = data.get("storageStatus") or data.get("list") or []
        return data if isinstance(data, list) else []

    def playback_hls(self, serial, channel, start_str, stop_str):
        """/api/lapp/v2/live/address/get type=2 (the camera's LOCAL = SD-card
        recording) protocol=2 (HLS), quality=2 (smooth / sub-stream) for the
        window -> the HLS url ("" when none). Times "YYYY-MM-DD HH:MM:SS"
        in the device's local time."""
        data = self.call("/api/lapp/v2/live/address/get", {
            "deviceSerial": serial, "channelNo": int(channel or 1),
            "protocol": 2, "type": 2, "quality": 2, "expireTime": 300,
            "startTime": start_str, "stopTime": stop_str}) or {}
        url = data.get("url") if isinstance(data, dict) else ""
        return url if isinstance(url, str) and _domain_ok(url) else ""


    def records_by_time(self, serial, channel, start_ms, end_ms, rec_type=2):
        """cctv-a (owner 24 Dec, "Past clips" for EZVIZ): the stored video
        list of ONE device day — /api/lapp/video/by/time with deviceSerial,
        channelNo, startTime / endTime (epoch ms; EZVIZ refuses a window
        crossing midnight) and recType (0 = cloud first then local, 1 =
        cloud, 2 = the camera's own SD card / DVR disk). -> data [{startTime,
        endTime (ms), recType, ...}]; an empty day comes back as data null
        or []. Never streams anything."""
        data = self.call("/api/lapp/video/by/time", {
            "deviceSerial": serial, "channelNo": int(channel or 1),
            "startTime": int(start_ms), "endTime": int(end_ms), "recType": int(rec_type)})
        if isinstance(data, dict):        # tolerate a wrapped list (version 2.0 paging)
            data = data.get("files") or data.get("list") or []
        return [r for r in data if isinstance(r, dict)] if isinstance(data, list) else []

    def live_address(self, serial, channel=1, hd=False, expire_s=600):
        """cctvguard (order G): an HLS live address — quality 2 (fluent/SD)
        by default, 1 (HD) only on tap; the address itself expires after
        expire_s (min 30 s). /api/lapp/v2/live/address/get, protocol 2 = HLS."""
        data = self.call("/api/lapp/v2/live/address/get", {
            "deviceSerial": serial, "channelNo": int(channel), "protocol": 2,
            "quality": 1 if hd else 2, "expireTime": max(30, int(expire_s))}) or {}
        url = str(data.get("url") or "") if isinstance(data, dict) else ""
        if not url or not _domain_ok(url):
            raise EzvizError("no_stream")
        return url


def sd_state(rows):
    """EZVIZ format-status rows -> one of cctv_video_addon.SD_STATES."""
    if not rows:
        return "none"
    st = str((rows[0] or {}).get("status", ""))
    return {"0": "ok", "1": "error", "2": "unformatted",
            "3": "formatting"}.get(st, "unknown")


def parse_alarm(row):
    """One alarm-list row -> {serial, channel, human, alarm_id, at_ms, pic}
    or None. `pic` is None when the picture is device-encrypted."""
    if not isinstance(row, dict):
        return None
    serial = str(row.get("deviceSerial") or "").strip().upper()
    if not serial:
        return None
    try:
        at_ms = int(float(row.get("alarmTime") or 0))
    except (TypeError, ValueError):
        at_ms = 0
    name = ("%s %s" % (row.get("alarmName") or "", row.get("alarmType") or "")).lower()
    pic = row.get("alarmPicUrl")
    enc = str(row.get("isEncrypt") or "0") == "1"
    return {"serial": serial[:40],
            "channel": str(row.get("channelNo") or "1")[:4],
            "human": any(w in name for w in _HUMAN_WORDS),
            "alarm_id": str(row.get("alarmId") or "")[:64],
            "at_ms": at_ms,
            "pic": pic if (isinstance(pic, str) and not enc and _domain_ok(pic)) else None,
            "encrypted_pic": enc}


def snapshot_url_allowed(url):
    return _domain_ok(url)

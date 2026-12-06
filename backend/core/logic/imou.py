"""
imou.py — a small client for the Imou Open Platform (open.imoulife.com) used by
the Home & shop watchman (cctv1) for an Imou camera's OWN alarms (motion /
human) + their snapshot URL. KEY-GATED: nothing here runs until the owner saves
appId + appSecret in Owner Admin → Integrations → "Imou Open Platform" and the
test passes. Tests inject `http` (no network).

Protocol (Imou Open API v1): POST <api_base>/<method> with JSON
  {"system": {"ver": "1.0", "appId", "time", "nonce",
              "sign": md5("time:<t>,nonce:<n>,appSecret:<secret>")},
   "params": {...}, "id": "<uuid>"}
answer {"result": {"code": "0", "msg", "data": {...}}}. code "0" = success.

Used methods: accessToken, bindDevice (deviceId + the label's safety code),
setMessageCallback (alarm push to our callback URL), getAlarmMessage (poll
fallback), setDeviceSnapEnhanced (a still for the zone editor).

Video is never fetched: only alarm metadata + at most one still per alarm.
"""
import hashlib
import json
import time
import uuid
from datetime import datetime, timedelta
from urllib.parse import urlparse

DEFAULT_API_BASE = "https://openapi.easy4ip.com/openapi"
# snapshot URLs we are willing to download (SSRF guard): Imou / Dahua clouds
SNAPSHOT_HOST_SUFFIXES = (".easy4ip.com", ".imoulife.com", ".lechange.cn",
                          ".lechange.com", ".easy4ipcloud.com")
MAX_SNAPSHOT_BYTES = 2 * 1024 * 1024
TIMEOUT_S = 8

_token_cache = {}   # appId -> (token, expires_epoch)
# imou-real: alarm (legacy), deviceStatus, capabilityEvent (person / motion on
# current models: msgType e.g. "detection.motion.detected", labelType "humanAlarm")
CALLBACK_FLAGS = "alarm,deviceStatus,capabilityEvent"
# iotEvent content.event codes (open.imoulife.com message format)
IOT_PERSON_EVENTS = ("33000",)
IOT_MOTION_EVENTS = ("32000", "312200")


class ImouError(Exception):
    def __init__(self, code, msg=""):
        super().__init__("%s %s" % (code, msg))
        self.code = str(code)
        self.msg = str(msg or "")[:200]


def sign(ts, nonce, app_secret):
    raw = "time:%d,nonce:%s,appSecret:%s" % (int(ts), nonce, app_secret)
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


def sign_v2(ts, nonce, app_secret):
    """cctvconnect: the current Open API signature (open.imoulife.com
    book/05-api/01.conventions/02.sign): password = hex(SHA-256(secret)),
    sign = Base64(HMAC-SHA256(key=password, "time:..,nonce:..,appSecret:..")).
    Used for OAuth-project calls; the app keeps the md5 form that works."""
    import base64
    import hmac
    raw = "time:%d,nonce:%s,appSecret:%s" % (int(ts), nonce, app_secret)
    pw = hashlib.sha256(app_secret.encode("utf-8")).hexdigest().lower()
    return base64.b64encode(hmac.new(pw.encode("utf-8"), raw.encode("utf-8"),
                                     hashlib.sha256).digest()).decode("ascii")


def _default_http(url, body, timeout):
    import requests
    r = requests.post(url, data=body, timeout=timeout,
                      headers={"Content-Type": "application/json"})
    return r.status_code, r.text


class ImouClient:
    def __init__(self, app_id, app_secret, api_base=None, http=None, now=None):
        self.app_id = str(app_id or "").strip()
        self.app_secret = str(app_secret or "").strip()
        self.api_base = (api_base or DEFAULT_API_BASE).rstrip("/")
        self.http = http or _default_http
        self.now = now or time.time
        # cctvconnect: signature function + which free quota a call counts against
        self.signer = sign
        self.quota_provider = "imou"
        # cctvconnect: a same-family cloud (Dahua DoLynk) may name a method
        # differently — {"ourName": "theirName"} from Owner Admin
        self.method_map = {}

    @classmethod
    def from_integration(cls, http=None):
        """A client from the saved integration, or None when keys are missing."""
        from .. import integrations as I
        cfg = I.get("imou")
        if not cfg.get("app_id") or not cfg.get("app_secret"):
            return None
        return cls(cfg["app_id"], cfg["app_secret"], cfg.get("api_base"),
                   http=http)

    def call(self, method, params=None):
        """imou-real: a cached access token Imou says is expired / invalid
        (TK1002) is dropped and fetched again ONCE, then the call retried."""
        try:
            return self._call_once(method, params)
        except ImouError as e:
            p = params or {}
            if (e.code != "TK1002" or method == "accessToken" or "token" not in p
                    or type(self).token is not ImouClient.token):
                raise
            hit = _token_cache.get(self.app_id)
            if not hit or hit[0] != p.get("token"):
                raise
            _token_cache.pop(self.app_id, None)
            return self._call_once(method, dict(p, token=self.token()))

    def _call_once(self, method, params=None):
        method = self.method_map.get(method, method)
        ts = int(self.now())
        nonce = uuid.uuid4().hex
        body = json.dumps({
            "system": {"ver": "1.0", "appId": self.app_id, "time": ts,
                       "nonce": nonce, "sign": self.signer(ts, nonce, self.app_secret)},
            "params": params or {}, "id": uuid.uuid4().hex})
        try:      # cctvconnect: every call counts toward the free monthly quota
            from .cctv_connect import quota as _Q
            _Q.bump(self.quota_provider, api=1)
        except Exception:  # noqa: BLE001
            pass
        try:
            status, text = self.http("%s/%s" % (self.api_base, method), body,
                                     TIMEOUT_S)
        except Exception as e:  # noqa: BLE001 - network: honest error code
            raise ImouError("network", str(e)[:120])
        if status != 200:
            raise ImouError("http_%s" % status)
        try:
            res = (json.loads(text) or {}).get("result") or {}
        except (ValueError, AttributeError):
            raise ImouError("bad_json")
        code = str(res.get("code", ""))
        if code != "0":
            raise ImouError(code or "unknown", res.get("msg"))
        return res.get("data") or {}

    def token(self):
        hit = _token_cache.get(self.app_id)
        if hit and hit[1] > self.now() + 60:
            return hit[0]
        try:
            data = self.call("accessToken")
            tok = data.get("accessToken")
            if not tok:
                raise ImouError("no_token")
        except ImouError as e:
            self._record(False, e.code)
            raise
        self._record(True)
        ttl = int(data.get("expireTime") or 3600)
        _token_cache[self.app_id] = (tok, self.now() + ttl)
        return tok

    def _record(self, ok, code=""):
        """imou-real: a real token result shows on the Owner Admin card (only
        for the saved developer app, never an end user's OAuth project)."""
        if self.quota_provider != "imou" or type(self).token is not ImouClient.token:
            return
        try:
            from .. import integrations as I
            if (I.get("imou") or {}).get("app_id") == self.app_id:
                I.record_check("imou", ok, code, "token")
        except Exception:  # noqa: BLE001
            pass

    def bind_device(self, device_id, safety_code):
        return self.call("bindDevice", {"token": self.token(),
                                        "deviceId": device_id,
                                        "code": safety_code})

    def unbind_device(self, device_id):
        """cctvprice: release a device from OUR developer account (official
        open API `unBindDevice`) when the CCTV plan ended unpaid. The user
        can bind it again in the Imou Life app (or in Assisto after paying)."""
        return self.call("unBindDevice", {"token": self.token(),
                                          "deviceId": device_id})

    def device_online(self, device_id):
        """Succeeds only when THIS account can see the device."""
        return self.call("deviceOnline", {"token": self.token(),
                                          "deviceId": device_id})

    def set_callback(self, url, flags=None):
        # imou-real: newer cameras push person / motion as capabilityEvent
        # (open.imoulife.com setMessageCallback callbackFlag table)
        flags = flags or CALLBACK_FLAGS
        return self.call("setMessageCallback", {
            "token": self.token(), "callbackFlag": flags,
            "callbackUrl": url, "status": "on"})

    def alarms(self, device_id, channel_id="0", since_minutes=10, count=20):
        end = datetime.utcfromtimestamp(self.now()) + timedelta(hours=8)
        begin = end - timedelta(minutes=since_minutes)
        fmt = "%Y-%m-%d %H:%M:%S"
        data = self.call("getAlarmMessage", {
            "token": self.token(), "deviceId": device_id,
            "channelId": str(channel_id), "beginTime": begin.strftime(fmt),
            "endTime": end.strftime(fmt), "count": int(count),
            "nextAlarmId": "-1"})
        return data.get("alarms") or []

    def siren(self, device_id, channel_id="0", on=True):
        """cctvx: sound (or stop) the camera's own siren — Imou Open API
        setDeviceCameraStatus with enableType "siren" (open.imoulife.com
        book/http/device/config/ability/setDeviceCameraStatus). A model
        without a siren answers an error code -> ImouError (honest)."""
        return self.call("setDeviceCameraStatus", {
            "token": self.token(), "deviceId": device_id,
            "channelId": str(channel_id), "enableType": "siren",
            "enable": bool(on)})

    def is_online(self, device_id):
        """cctvx: True / False from deviceOnline's `onLine` ("1" online,
        "0" offline, "3" upgrading, "4" sleeping -> treated as online)."""
        data = self.device_online(device_id) or {}
        v = str(data.get("onLine", data.get("online", "")))
        if v in ("1", "3", "4", "True", "true"):
            return True
        if v in ("0", "False", "false"):
            return False
        return None

    def snapshot_url(self, device_id, channel_id="0"):
        data = self.call("setDeviceSnapEnhanced", {
            "token": self.token(), "deviceId": device_id,
            "channelId": str(channel_id)})
        return data.get("url") or ""

    # ---- cctvevidence (W7): SD card (official Open API) ----
    def sd_status(self, device_id):
        """deviceSdcardStatus -> data.status: "empty" (no card) | "normal" |
        "abnormal" | "recovering" (formatting)."""
        data = self.call("deviceSdcardStatus", {"token": self.token(),
                                                "deviceId": device_id}) or {}
        return str(data.get("status") or "")

    def sd_storage(self, device_id):
        """deviceStorage -> {"totalBytes", "usedBytes"} of the SD card."""
        return self.call("deviceStorage", {"token": self.token(),
                                           "deviceId": device_id}) or {}

    def local_records(self, device_id, channel_id, begin_str, end_str, query_range="1-10"):
        """queryLocalRecords: the SD-card recordings in the window (proves a
        recording exists). The Open HTTP API has NO download of an SD
        recording (playback needs the Imou SDK in the app), so no clip
        bytes come from here — said honestly in the app."""
        data = self.call("queryLocalRecords", {
            "token": self.token(), "deviceId": device_id,
            "channelId": str(channel_id), "beginTime": begin_str,
            "endTime": end_str, "type": "All", "queryRange": query_range}) or {}
        return data.get("records") or []


    def record_hls(self, device_id, channel_id, begin_str, end_str, record_type="localRecord",
                   hd=False):
        """imou-real: createDeviceRecordHls (open.imoulife.com, module "Device
        live broadcast") — an HLS playback address for a recorded window of
        ONE day (begin/end "yyyy-MM-dd HH:mm:ss", device time); recordType
        localRecord (SD card) | cloudRecord. SD stream (1) by default.
        Returns the URL (it expires: use it at once) or raises."""
        data = self.call("createDeviceRecordHls", {
            "token": self.token(), "deviceId": device_id, "channelId": str(channel_id),
            "streamId": 0 if hd else 1, "beginTime": begin_str, "endTime": end_str,
            "recordType": record_type}) or {}
        url = str(data.get("url") or "")
        if not url:
            raise ImouError("no_stream")
        return url

    def live_hls(self, device_id, channel_id="0", hd=False):
        """cctvguard (order G): an HLS live address — SD = sub stream
        (streamId 1) by default, HD = main stream (0) only on tap. Imou Open
        API bindDeviceLive; when a live address already exists for the
        channel (LV1001) getLiveStreamInfo returns it. -> (url, liveToken)."""
        want = 0 if hd else 1
        try:
            data = self.call("bindDeviceLive", {
                "token": self.token(), "deviceId": device_id,
                "channelId": str(channel_id), "streamId": want})
        except ImouError as e:
            if e.code != "LV1001":
                raise
            data = self.call("getLiveStreamInfo", {
                "token": self.token(), "deviceId": device_id,
                "channelId": str(channel_id)})
        streams = data.get("streams") or []
        pick = [x for x in streams if str(x.get("streamId")) == str(want)] or streams
        for x in pick:
            url = str(x.get("hls") or "")
            if url and snapshot_url_allowed(url):
                return url, str(x.get("liveToken") or data.get("liveToken") or "")
        raise ImouError("no_stream")

    def unbind_live(self, live_token):
        """Stop the cloud live address (frees Imou stream quota)."""
        return self.call("unbindLive", {"token": self.token(),
                                        "liveToken": str(live_token)})


# ---------------------------------------------------------------- parsing
_HUMAN_WORDS = ("human", "humanoid", "people", "person", "body",
                # newer PTZ / AI models report human detection as
                # "e_multiVideoAiPerArea" (per = person) instead of "human"
                "aiper")
# msgType values that are NOT alarms: device status / privacy-mode toggles
# ("openCamera"/"closeCamera" = the owner switched the lens on/off in the
# Imou app) — acting on them would raise false alerts.
_NOT_ALARM = ("devicestatus", "online", "offline", "status", "heartbeat",
              "opencamera", "closecamera", "devicereboot", "sdcardstatus")


def sd_state(status):
    return {"normal": "ok", "abnormal": "error", "empty": "none",
            "recovering": "formatting"}.get(str(status or "").lower(), "unknown")


def parse_alarm(msg):
    """Normalise one Imou alarm (callback body or getAlarmMessage row) ->
    {"device_id", "channel", "human": bool, "alarm_id", "pic": url|None} or
    None for non-alarm messages (device status etc.)."""
    if not isinstance(msg, dict):
        return None
    mtype = str(msg.get("msgType") or "").lower()
    if mtype in _NOT_ALARM:
        return None
    did = str(msg.get("did") or msg.get("deviceId") or "").strip()
    if not did:
        return None
    cid = str(msg.get("cid") if msg.get("cid") is not None
              else msg.get("channelId") if msg.get("channelId") is not None
              else "0")
    blob = json.dumps({k: msg.get(k) for k in
                       ("labelType", "type", "msgType", "name", "alarmType", "aiTag")},
                      default=str).lower()
    human = any(w in blob for w in _HUMAN_WORDS)
    content = msg.get("content") if isinstance(msg.get("content"), dict) else {}
    ev_code = str(content.get("event") or "")
    if mtype == "iotevent":
        # imou-real: model devices — only the documented person / motion codes alert
        if ev_code not in IOT_PERSON_EVENTS + IOT_MOTION_EVENTS:
            return None
        human = human or ev_code in IOT_PERSON_EVENTS
    pics = (msg.get("picUrlArray") or msg.get("picurlArray") or msg.get("picUrls")
            or [])
    if isinstance(pics, str):
        pics = [pics]
    pic = None
    for u in list(pics) + [msg.get("thumbUrl"), msg.get("picurl")]:
        if isinstance(u, str) and u.startswith("https://"):
            pic = u
            break
    return {"device_id": did[:64], "channel": cid[:8], "human": human,
            "alarm_id": str(msg.get("alarmId") or msg.get("id") or "")[:64],
            "pic": pic, "at": event_epoch(msg)}


def push_latency(at, now_epoch):
    """imou-real: seconds from the camera's event to our callback, or None
    when the event time is missing / not believable (clock > 1 day off)."""
    try:
        d = float(now_epoch) - float(at)
    except (TypeError, ValueError):
        return None
    if at is None or d < -120 or d > 86400:
        return None
    return round(max(0.0, d), 1)


def event_epoch(msg):
    """imou-real: when the camera saw it (epoch seconds) or None. Documented
    forms: "time" Unix seconds (ms tolerated); iotEvent "utcTime"
    "yyyyMMddTHHmmss" (UTC). Used for the push latency only."""
    if not isinstance(msg, dict):
        return None
    t = msg.get("time")
    try:
        v = float(t)
        if v > 1e12:
            v /= 1000.0
        if 1e9 < v < 1e10:          # a 14-digit "yyyyMMddHHmmss" is NOT epoch
            return v
    except (TypeError, ValueError):
        pass
    u = str(msg.get("utcTime") or "").replace("T", "")
    if len(u) == 14 and u.isdigit():
        try:
            from datetime import timezone as _tz
            return datetime.strptime(u, "%Y%m%d%H%M%S").replace(tzinfo=_tz.utc).timestamp()
        except ValueError:
            return None
    return None


def snapshot_url_allowed(url):
    try:
        u = urlparse(url)
    except ValueError:
        return False
    host = (u.hostname or "").lower()
    return u.scheme == "https" and any(
        host.endswith(s) or host == s.lstrip(".") for s in SNAPSHOT_HOST_SUFFIXES)


def fetch_snapshot(url, getter=None):
    """Download ONE still from an allowed Imou host (<= 2 MB), else None."""
    if not url or not snapshot_url_allowed(url):
        return None
    try:
        if getter is not None:
            raw = getter(url)
        else:
            import requests
            r = requests.get(url, timeout=TIMEOUT_S, stream=True,
                             allow_redirects=False)
            if r.status_code != 200:
                return None
            ctype = (r.headers.get("Content-Type") or "").lower()
            if ctype and not ctype.startswith("image/"):
                return None
            raw = r.raw.read(MAX_SNAPSHOT_BYTES + 1, decode_content=True)
        if not raw or len(raw) > MAX_SNAPSHOT_BYTES:
            return None
        return raw
    except Exception:  # noqa: BLE001
        return None


def callback_token(app_id, secret_key):
    """The unguessable path segment of our Imou callback URL."""
    return hashlib.sha256(("imou-cb:%s:%s" % (app_id, secret_key)).encode()
                          ).hexdigest()[:32]

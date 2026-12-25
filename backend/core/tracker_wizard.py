"""tracker-wizard — the self-serve "Add a tracker" wizard (owner-approved
mockup 29, owner orders 17-18 Nov + inbox 013 of 24 Dec).

The user buys a tracker, puts a SIM in it and sets it up HIMSELF: the app
never reads or sends an SMS — it only opens the phone's SMS app with each
setup command already written (`sms:` link) and the user taps Send.

This module is the server half:

  * MODELS     the per-model CAPABILITY TABLE (only models our tracker
               listener speaks; "testing" / "early" honest status): protocol,
               network, the id printed on the label, the default device
               password, the reply to wait for, and whether the model's
               server command accepts a DOMAIN or needs the raw IP.
  * OPERATORS  Bangladesh SIM operator -> public internet APN (sources below).
  * server_target(model)  DNS name vs IP for one model (inbox 013 cond. 1).
  * plan(model, operator) the exact SMS commands, in order. The command
               FORMATS are the existing ones of vehicle100.setup_guide (one
               builder, so the wizard and the older setup sheet never drift).

DNS vs IP (inbox 013 condition 1): the owner wants a name we control
(gps.lifeassisto.com) in the server SMS wherever the model takes a domain,
so a future server move never strands customer trackers. The record does not
exist yet, so the name is used only when settings.TRACKER_DNS_READY is on
(env TRACKER_DNS_READY=1, flipped by the lead after `manage.py
tracker_dns_check` passes). Until then — and always for models that need an
IP — the SMS carries settings.TRACKER_PUBLIC_IP. Name and IP point to the
SAME listener (`python -m tracker`, settings.TRACKER_PUBLIC_PORT).

APN (inbox 013 condition 2) follows the SIM operator picked in step 4.
Public APNs, checked 24 Dec 2026 against two independent public carrier
databases (both agree on every operator):
  [1] GNOME mobile-broadband-provider-info, serviceproviders.xml, country "bd"
      https://gitlab.gnome.org/GNOME/mobile-broadband-provider-info/-/raw/main/serviceproviders.xml
      (its Teletalk entry cites https://www.teletalk.com.bd/internet/supporting-information)
  [2] LineageOS apns-conf.xml (Android's APN list), MCC 470
      https://github.com/LineageOS/android_vendor_lineage/blob/lineage-22.1/prebuilt/common/etc/apns-conf.xml
  Grameenphone 470-01 gpinternet [1][2] · Robi 470-02 internet [1][2] ·
  Banglalink 470-03 blweb [1][2] · Teletalk 470-04 wap [1][2] ·
  Airtel 470-07 internet [1][2] (Airtel is part of Robi; same APN).
  Teletalk: some newer third-party blogs name "internet.teletalk.com.bd";
  neither database lists it, so it is only the honest fallback the help
  screen offers if "wap" gets no data (`alt_apn`).
"""
import ipaddress

from django.conf import settings

from . import vehicle100 as V1

# ------------------------------------------------------------------ operators

OPERATORS = (
    # id, display name, short name, MCC-MNC, internet APN, fallback APN
    {"id": "gp", "name": "Grameenphone", "short": "GP", "mccmnc": "470-01",
     "apn": "gpinternet", "alt_apn": ""},
    {"id": "robi", "name": "Robi", "short": "Robi", "mccmnc": "470-02",
     "apn": "internet", "alt_apn": ""},
    {"id": "airtel", "name": "Airtel", "short": "Airtel", "mccmnc": "470-07",
     "apn": "internet", "alt_apn": ""},
    {"id": "banglalink", "name": "Banglalink", "short": "BL", "mccmnc": "470-03",
     "apn": "blweb", "alt_apn": ""},
    {"id": "teletalk", "name": "Teletalk", "short": "Teletalk", "mccmnc": "470-04",
     "apn": "wap", "alt_apn": "internet.teletalk.com.bd"},
)
OPERATOR_BY_ID = {o["id"]: o for o in OPERATORS}

# ------------------------------------------------------------------ models
# accepts_domain — the model's server command takes a host NAME:
#   * Concox GT06N  "SERVER,<mode>,<host>,<port>,0#" — mode 1 = domain,
#     mode 0 = IP (Concox GT06N SMS command list; deploy/tracker/INSTALL.md).
#   * Teltonika FMB parameter 2004 "Domain" takes a name or an IP.
#   * SinoTrack "804<pass> <ip> <port>": the manual and our first-test sheet
#     say IP (owner_actions/ST906_FIRST_TEST_BN.md: every firmware takes the
#     IP; a domain works only on some) -> IP.
#   * Coban TK103 "adminip<pass> <ip> <port>": IP only.
# id_kind — what the label shows and pairing needs (vehicle_service.imei_valid):
#   id_10 = SinoTrack 10-digit device ID (NOT the 15-digit IMEI);
#   imei_15 = 15-digit IMEI with a Luhn check digit.
MODELS = (
    {"id": "st906", "name": "SinoTrack ST-906 4G", "brand": "sinotrack",
     "protocol": "h02", "network": "4G", "form": "bike_car", "status": "testing",
     "accepts_domain": False, "id_kind": "id_10", "password": "0000"},
    {"id": "st901", "name": "SinoTrack ST-901 / 901L", "brand": "sinotrack",
     "protocol": "h02", "network": "2G", "form": "bike_car", "status": "testing",
     "accepts_domain": False, "id_kind": "id_10", "password": "0000"},
    {"id": "st903", "name": "SinoTrack ST-903", "brand": "sinotrack",
     "protocol": "h02", "network": "2G", "form": "portable", "status": "testing",
     "accepts_domain": False, "id_kind": "id_10", "password": "0000"},
    {"id": "gt06n", "name": "Concox GT06N", "brand": "concox",
     "protocol": "gt06", "network": "2G", "form": "bike_car", "status": "early",
     "accepts_domain": True, "id_kind": "imei_15", "password": ""},
    {"id": "tk103", "name": "Coban TK103", "brand": "coban",
     "protocol": "tk103", "network": "2G", "form": "bike_car", "status": "early",
     "accepts_domain": False, "id_kind": "imei_15", "password": "123456"},
    {"id": "fmb", "name": "Teltonika FMB", "brand": "teltonika",
     "protocol": "teltonika", "network": "2G", "form": "car", "status": "early",
     "accepts_domain": True, "id_kind": "imei_15", "password": ""},
)
MODEL_BY_ID = {m["id"]: m for m in MODELS}
STATUSES = ("testing", "early")


def _is_ip(host):
    try:
        ipaddress.ip_address(str(host))
        return True
    except ValueError:
        return False


def server_config():
    """The lead-controlled server settings (never hard-coded here)."""
    ip = str(getattr(settings, "TRACKER_PUBLIC_IP", "") or "").strip()
    dns = str(getattr(settings, "TRACKER_DNS_HOST", "") or "").strip().lower()
    ready = bool(getattr(settings, "TRACKER_DNS_READY", False))
    port = int(getattr(settings, "TRACKER_PUBLIC_PORT", 5023) or 5023)
    # a "DNS host" that is really an IP, or empty, can never switch to DNS
    if not dns or _is_ip(dns):
        ready = False
    return {"ip": ip, "dns_host": dns, "dns_ready": ready, "port": port}


def server_target(model, cfg=None):
    """{'address', 'kind': 'dns'|'ip', 'port', 'reason'} for one model."""
    cfg = cfg or server_config()
    m = MODEL_BY_ID[model] if isinstance(model, str) else model
    if m["accepts_domain"] and cfg["dns_ready"]:
        return {"address": cfg["dns_host"], "kind": "dns", "port": cfg["port"],
                "reason": "domain"}
    return {"address": cfg["ip"], "kind": "ip", "port": cfg["port"],
            "reason": "dns_not_ready" if m["accepts_domain"] else "model_needs_ip"}


def model_json(m):
    return {k: m[k] for k in ("id", "name", "brand", "protocol", "network", "form",
                              "status", "accepts_domain", "id_kind")}


def operator_json(o):
    return dict(o)


def plan(model_id, operator_id, password=""):
    """The SMS commands for one model + SIM operator, in send order, or None
    for an unknown model / operator. `sends_sms` is always False: the app only
    opens the phone's SMS app; nothing is sent by Assisto."""
    m = MODEL_BY_ID.get(model_id)
    o = OPERATOR_BY_ID.get(operator_id)
    if m is None or o is None:
        return None
    cfg = server_config()
    target = server_target(m, cfg)
    g = V1.setup_guide(m["brand"], o["id"], target["address"], target["port"],
                       ip=target["address"], password=str(password or "")[:12])
    # one builder: the APN in the commands must be the operator's APN
    assert g["apn"] == o["apn"], (g["apn"], o["apn"])
    steps = [{"n": i + 1, "sms": s["sms"], "what": s["what"]}
             for i, s in enumerate(g["steps"])]
    return {"model": model_json(m), "operator": operator_json(o),
            "apn": o["apn"], "alt_apn": o["alt_apn"],
            "server": {**target, "dns_host": cfg["dns_host"], "ip": cfg["ip"],
                       "dns_ready": cfg["dns_ready"]},
            "protocol": m["protocol"], "id_kind": m["id_kind"],
            "reply_ok": g["reply_ok"], "steps": steps, "sends_sms": False}

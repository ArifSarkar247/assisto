"""tracker-wizard (mockup 29, owner inbox 013): the self-serve Add-a-tracker
wizard's server half.

  * capability table: every model maps to a protocol the listener speaks,
    its label id kind matches pairing validation, domain vs IP per model;
  * per-model SMS builder: exact command strings (same formats as the
    existing setup guide + docs), APN from the SIM operator picked in step 4;
  * APN map: the public APN of all five Bangladesh operators;
  * DNS / IP fallback: the IP until settings.TRACKER_DNS_READY, the name only
    for models that accept a domain, nothing hard-coded; the DNS check;
  * owner-only binding: one device id = one account; nobody else can bind,
    list, open or poll it;
  * no SMS is ever sent by the server (fake gateway stays empty).
"""
import socket
from datetime import timedelta
from io import StringIO
from unittest import mock

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from core import tracker_wizard as TW
from core import vehicle100 as V1
from core import vehicle_service as VS
from core.management.commands import tracker_dns_check as DNSCHK
from core.models import User, VehicleTracker
from core.tests_v1_vehicle import luhn_imei

IP = "16.4.105.173"
DNS = "gps.lifeassisto.com"
OFF = dict(TRACKER_PUBLIC_IP=IP, TRACKER_DNS_HOST=DNS, TRACKER_DNS_READY=False,
           TRACKER_PUBLIC_PORT=5023)
ON = dict(OFF, TRACKER_DNS_READY=True)


def sms(model, op, **kw):
    return [s["sms"] for s in TW.plan(model, op, **kw)["steps"]]


class ApnMapTests(SimpleTestCase):
    def test_public_apn_per_operator(self):
        want = {"gp": "gpinternet", "robi": "internet", "airtel": "internet",
                "banglalink": "blweb", "teletalk": "wap"}
        self.assertEqual({o["id"]: o["apn"] for o in TW.OPERATORS}, want)
        # the older setup sheet uses the very same map
        self.assertEqual(V1.APN, want)
        self.assertEqual([o["id"] for o in TW.OPERATORS],
                         ["gp", "robi", "airtel", "banglalink", "teletalk"])

    def test_operator_names_and_codes(self):
        self.assertEqual({o["id"]: o["mccmnc"] for o in TW.OPERATORS},
                         {"gp": "470-01", "robi": "470-02", "banglalink": "470-03",
                          "teletalk": "470-04", "airtel": "470-07"})
        self.assertEqual(TW.OPERATOR_BY_ID["teletalk"]["alt_apn"], "internet.teletalk.com.bd")
        for o in TW.OPERATORS:
            if o["id"] != "teletalk":
                self.assertEqual(o["alt_apn"], "")

    @override_settings(**OFF)
    def test_apn_follows_the_operator_for_every_model(self):
        for m in TW.MODELS:
            for o in TW.OPERATORS:
                p = TW.plan(m["id"], o["id"])
                self.assertEqual(p["apn"], o["apn"])
                self.assertEqual(p["operator"]["id"], o["id"])
                apn_steps = [s for s in p["steps"] if s["what"] == "apn"]
                self.assertEqual(len(apn_steps), 1, m["id"])
                self.assertTrue(apn_steps[0]["sms"].rstrip("#").endswith(o["apn"]),
                                (m["id"], o["id"], apn_steps[0]["sms"]))


class CapabilityTableTests(SimpleTestCase):
    def test_models_are_unique_and_supported(self):
        ids = [m["id"] for m in TW.MODELS]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(ids[:3], ["st906", "st901", "st903"])   # mockup order
        protos = {p for p, _ in VehicleTracker.PROTOCOLS}
        from tracker import protocols as P
        import importlib
        for m in TW.MODELS:
            self.assertIn(m["protocol"], protos, m["id"])
            self.assertIsNotNone(importlib.import_module("tracker.protocols." + m["protocol"]))
            self.assertIn(m["status"], TW.STATUSES)
            self.assertIn(m["id_kind"], ("id_10", "imei_15"))
            self.assertEqual(V1.BRAND_PROTOCOL[m["brand"]], m["protocol"])
        self.assertTrue(P)

    def test_domain_capability_per_model(self):
        cap = {m["id"]: m["accepts_domain"] for m in TW.MODELS}
        self.assertEqual(cap, {"st906": False, "st901": False, "st903": False,
                               "gt06n": True, "tk103": False, "fmb": True})

    def test_label_id_kind_matches_pairing_validation(self):
        good = {"id_10": "9170012345", "imei_15": luhn_imei("35933907700391")}
        for m in TW.MODELS:
            self.assertTrue(VS.imei_valid(good[m["id_kind"]], m["protocol"]), m["id"])
        # a 15-digit number with a wrong check digit is never an IMEI
        bad = luhn_imei("35933907700391")[:-1] + "0"
        if bad == luhn_imei("35933907700391"):
            bad = bad[:-1] + "1"
        self.assertFalse(VS.imei_valid(bad, "gt06"))


@override_settings(**OFF)
class SmsBuilderTests(SimpleTestCase):
    """Exact strings — the formats of vehicle100.setup_guide, the tracker
    docs (deploy/tracker/INSTALL.md, ST906_FIRST_TEST_BN.md) and mockup 29."""

    def test_sinotrack_all_three_models(self):
        for m in ("st906", "st901", "st903"):
            self.assertEqual(sms(m, "gp"),
                             ["8030000 gpinternet", "8040000 16.4.105.173 5023", "7100000"])
        self.assertEqual(sms("st906", "robi"),
                         ["8030000 internet", "8040000 16.4.105.173 5023", "7100000"])
        self.assertEqual(sms("st901", "teletalk", password="1234"),
                         ["8031234 wap", "8041234 16.4.105.173 5023", "7101234"])
        p = TW.plan("st906", "gp")
        self.assertEqual((p["protocol"], p["id_kind"], p["reply_ok"]), ("h02", "id_10", "SET OK"))
        self.assertEqual([s["what"] for s in p["steps"]], ["apn", "server", "gprs_on"])
        self.assertEqual([s["n"] for s in p["steps"]], [1, 2, 3])

    def test_concox_gt06n_ip_mode(self):
        self.assertEqual(sms("gt06n", "gp"),
                         ["APN,gpinternet#", "SERVER,0,16.4.105.173,5023,0#",
                          "GPRSON,1#", "TIMER,10,180#"])
        self.assertEqual(sms("gt06n", "banglalink", password="666666")[:2],
                         ["APN,666666,blweb#", "SERVER,666666,0,16.4.105.173,5023,0#"])

    def test_coban_tk103(self):
        self.assertEqual(sms("tk103", "banglalink"),
                         ["begin123456", "apn123456 blweb", "adminip123456 16.4.105.173 5023",
                          "gprs123456", "t030s***n123456"])

    def test_teltonika_fmb(self):
        self.assertEqual(sms("fmb", "airtel"),
                         ["  setparam 2001:internet",
                          "  setparam 2004:16.4.105.173;2005:5023;2006:0"])

    def test_same_builder_as_the_setup_guide(self):
        for m in TW.MODELS:
            for o in TW.OPERATORS:
                tgt = TW.server_target(m)
                g = V1.setup_guide(m["brand"], o["id"], tgt["address"], tgt["port"],
                                   ip=tgt["address"])
                self.assertEqual(sms(m["id"], o["id"]), [s["sms"] for s in g["steps"]])

    def test_unknown_choice_is_none_and_never_sends(self):
        self.assertIsNone(TW.plan("iphone", "gp"))
        self.assertIsNone(TW.plan("st906", "jio"))
        self.assertFalse(TW.plan("st906", "gp")["sends_sms"])

    def test_old_setup_guide_concox_domain_mode_unchanged(self):
        g = V1.setup_guide("concox", "gp", "track.lifeassisto.com", 5023)
        self.assertEqual(g["steps"][1]["sms"], "SERVER,1,track.lifeassisto.com,5023,0#")


class DnsFallbackTests(SimpleTestCase):
    def test_settings_come_from_the_env_and_default_to_the_ip(self):
        # never hard-coded: the lead flips TRACKER_DNS_READY in the server env
        # after `manage.py tracker_dns_check`; the default is OFF (IP).
        import os
        src = open(os.path.join(settings.BASE_DIR, "assisto_backend", "settings.py"),
                   encoding="utf-8").read()
        self.assertIn('TRACKER_DNS_READY = env_bool("TRACKER_DNS_READY", False)', src)
        self.assertIn('TRACKER_DNS_HOST = os.getenv("TRACKER_DNS_HOST", "gps.lifeassisto.com")', src)
        self.assertIn('TRACKER_PUBLIC_IP = os.getenv("TRACKER_PUBLIC_IP", "16.4.105.173")', src)
        for k in ("TRACKER_DNS_READY", "TRACKER_DNS_HOST", "TRACKER_PUBLIC_IP", "TRACKER_PUBLIC_PORT"):
            self.assertTrue(hasattr(settings, k), k)
        # the wizard module itself carries no address
        tw = open(TW.__file__, encoding="utf-8").read()
        code = "\n".join(ln for ln in tw.splitlines() if not ln.lstrip().startswith("#"))
        body = code.split('"""', 2)[2]          # skip the module docstring
        self.assertNotIn(IP, body)
        self.assertNotIn(DNS, body)

    @override_settings(**OFF)
    def test_dns_not_ready_every_model_gets_the_ip(self):
        for m in TW.MODELS:
            t = TW.server_target(m)
            self.assertEqual((t["address"], t["kind"], t["port"]), (IP, "ip", 5023))
            self.assertEqual(t["reason"],
                             "dns_not_ready" if m["accepts_domain"] else "model_needs_ip")
        p = TW.plan("gt06n", "gp")
        self.assertEqual(p["server"]["kind"], "ip")
        self.assertFalse(p["server"]["dns_ready"])

    @override_settings(**ON)
    def test_dns_ready_domain_models_get_the_name(self):
        self.assertEqual(sms("gt06n", "gp")[1], "SERVER,1,gps.lifeassisto.com,5023,0#")
        self.assertEqual(sms("fmb", "gp")[1],
                         "  setparam 2004:gps.lifeassisto.com;2005:5023;2006:0")
        # models that need the IP keep it — same listener, same port
        self.assertEqual(sms("st906", "gp")[1], "8040000 16.4.105.173 5023")
        self.assertEqual(sms("tk103", "gp")[2], "adminip123456 16.4.105.173 5023")
        kinds = {m["id"]: TW.server_target(m)["kind"] for m in TW.MODELS}
        self.assertEqual(kinds, {"st906": "ip", "st901": "ip", "st903": "ip",
                                 "gt06n": "dns", "tk103": "ip", "fmb": "dns"})
        ports = {TW.server_target(m)["port"] for m in TW.MODELS}
        self.assertEqual(ports, {5023})

    @override_settings(**dict(ON, TRACKER_DNS_HOST="", TRACKER_PUBLIC_IP="10.9.8.7",
                              TRACKER_PUBLIC_PORT=5099))
    def test_empty_dns_host_never_switches_and_ip_comes_from_settings(self):
        self.assertFalse(TW.server_config()["dns_ready"])
        self.assertEqual(sms("gt06n", "gp")[1], "SERVER,0,10.9.8.7,5099,0#")
        self.assertEqual(sms("st906", "gp")[1], "8040000 10.9.8.7 5099")

    @override_settings(**dict(ON, TRACKER_DNS_HOST="16.4.105.173"))
    def test_ip_as_dns_host_is_not_dns(self):
        self.assertFalse(TW.server_config()["dns_ready"])
        self.assertEqual(TW.server_target("gt06n")["kind"], "ip")


class DnsCheckCommandTests(SimpleTestCase):
    def _ai(self, *ips):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (a, 0)) for a in ips]

    def test_points_at_the_tracker_ip(self):
        with mock.patch.object(DNSCHK.socket, "getaddrinfo", return_value=self._ai(IP)):
            ok, lines = DNSCHK.check(DNS, IP, 5023)
        self.assertTrue(ok)
        self.assertIn("TRACKER_DNS_READY=1", lines[-1])

    def test_wrong_ip_or_missing_record_fails(self):
        with mock.patch.object(DNSCHK.socket, "getaddrinfo", return_value=self._ai("1.2.3.4")):
            self.assertFalse(DNSCHK.check(DNS, IP, 5023)[0])
        with mock.patch.object(DNSCHK.socket, "getaddrinfo",
                               return_value=self._ai(IP, "1.2.3.4")):
            self.assertFalse(DNSCHK.check(DNS, IP, 5023)[0])
        with mock.patch.object(DNSCHK.socket, "getaddrinfo",
                               side_effect=socket.gaierror(-2, "Name or service not known")):
            ok, lines = DNSCHK.check(DNS, IP, 5023)
        self.assertFalse(ok)
        self.assertIn("does not resolve", lines[0])
        self.assertFalse(DNSCHK.check("", IP, 5023)[0])

    def test_connect_is_opt_in_and_faked(self):
        with mock.patch.object(DNSCHK.socket, "getaddrinfo", return_value=self._ai(IP)), \
                mock.patch.object(DNSCHK.socket, "create_connection",
                                  side_effect=OSError("refused")) as cc:
            self.assertTrue(DNSCHK.check(DNS, IP, 5023)[0])
            cc.assert_not_called()
            self.assertFalse(DNSCHK.check(DNS, IP, 5023, connect=True)[0])
            cc.assert_called_once()

    @override_settings(**OFF)
    def test_command_exit_codes(self):
        out = StringIO()
        with mock.patch.object(DNSCHK.socket, "getaddrinfo", return_value=self._ai(IP)):
            call_command("tracker_dns_check", stdout=out)
        self.assertIn("TRACKER_DNS_READY is now off", out.getvalue())
        with mock.patch.object(DNSCHK.socket, "getaddrinfo",
                               side_effect=socket.gaierror(-2, "x")):
            with self.assertRaises(CommandError):
                call_command("tracker_dns_check", stdout=StringIO())


@override_settings(**OFF)
class WizardApiTests(APITestCase):
    def setUp(self):
        mk = User.objects.create_user
        self.owner = mk(name="Owner", phone="01710007001", password="pw")
        self.owner.ai_credits = 500
        self.owner.save()
        self.other = mk(name="Other", phone="01710007002", password="pw")
        self.other.ai_credits = 500
        self.other.save()
        self.client.force_authenticate(self.owner)
        # a fake SMS gateway: the wizard must never send anything
        p = mock.patch("core.sms_service.send_sms")
        self.sent = p.start()
        self.addCleanup(p.stop)

    def test_login_required(self):
        self.client.force_authenticate(None)
        for path in ("/api/v1/vehicle/wizard/models",
                     "/api/v1/vehicle/wizard/plan?model=st906&operator=gp",
                     "/api/v1/vehicle/wizard/status/1"):
            self.assertIn(self.client.get(path).status_code, (401, 403), path)

    def test_models_endpoint(self):
        d = self.client.get("/api/v1/vehicle/wizard/models").data
        self.assertEqual([m["id"] for m in d["models"]],
                         ["st906", "st901", "st903", "gt06n", "tk103", "fmb"])
        self.assertEqual([o["id"] for o in d["operators"]],
                         ["gp", "robi", "airtel", "banglalink", "teletalk"])
        self.assertTrue(all(m["server"]["kind"] == "ip" for m in d["models"]))
        self.assertFalse(d["sends_sms"])
        self.assertIn("pair_window_min", d)

    def test_plan_endpoint(self):
        r = self.client.get("/api/v1/vehicle/wizard/plan?model=st906&operator=gp")
        self.assertEqual(r.status_code, 200)
        self.assertEqual([s["sms"] for s in r.data["steps"]],
                         ["8030000 gpinternet", "8040000 16.4.105.173 5023", "7100000"])
        self.assertEqual((r.data["apn"], r.data["operator"]["name"]), ("gpinternet", "Grameenphone"))
        self.assertEqual(r.data["server"]["address"], IP)
        self.assertEqual(self.client.get("/api/v1/vehicle/wizard/plan?model=x&operator=gp")
                         .status_code, 400)
        self.assertEqual(self.client.get("/api/v1/vehicle/wizard/plan?model=st906")
                         .status_code, 400)
        with override_settings(**ON):
            r = self.client.get("/api/v1/vehicle/wizard/plan?model=gt06n&operator=robi")
        self.assertEqual(r.data["steps"][1]["sms"], "SERVER,1,gps.lifeassisto.com,5023,0#")
        self.assertEqual(r.data["server"]["kind"], "dns")
        self.sent.assert_not_called()

    def _bind(self, user, dev="9170012345", protocol="h02"):
        self.client.force_authenticate(user)
        return self.client.post("/api/v1/vehicle/trackers",
                                {"imei": dev, "name": "Bike", "protocol": protocol},
                                format="json")

    def test_owner_only_binding_and_privacy(self):
        r = self._bind(self.owner)
        self.assertEqual(r.status_code, 201)
        tid = r.data["tracker"]["id"]
        # someone else can never bind the same device to their account
        r2 = self._bind(self.other)
        self.assertEqual((r2.status_code, r2.data["reason"]), (409, "imei_taken"))
        self.assertEqual(VehicleTracker.objects.get(pk=tid).owner_id, self.owner.id)
        # ... nor see it anywhere
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get("/api/v1/vehicle/trackers").data["trackers"], [])
        self.assertEqual(self.client.get("/api/v1/vehicle/trackers/%d" % tid).status_code, 404)
        r3 = self.client.get("/api/v1/vehicle/wizard/status/%d" % tid)
        self.assertEqual((r3.status_code, r3.data["reason"]), (404, "not_found"))
        self.assertNotIn("9170012345", str(r3.data) + str(r2.data))
        # the owner polls the wizard status
        self.client.force_authenticate(self.owner)
        s = self.client.get("/api/v1/vehicle/wizard/status/%d" % tid).data
        self.assertEqual((s["state"], s["connected"], s["has_fix"]), ("pending", False, False))
        self.assertIsNotNone(s["started_at"])
        self.assertIsNone(s["setup_s"])
        self.sent.assert_not_called()

    def test_status_after_first_packet_and_expiry(self):
        tid = self._bind(self.owner).data["tracker"]["id"]
        t = VehicleTracker.objects.get(pk=tid)
        later = timezone.now() + timedelta(minutes=3)
        self.assertEqual(VS.on_device_connect(t.imei, "h02", now=later), (tid, "newly_paired"))
        self.client.force_authenticate(self.owner)
        s = self.client.get("/api/v1/vehicle/wizard/status/%d" % tid).data
        self.assertEqual((s["state"], s["connected"], s["has_fix"]), ("paired", True, False))
        VS.ingest({tid: {"fixes": [{"at": later + timedelta(seconds=60), "lat": 23.78,
                                    "lng": 90.41, "speed_kmh": 0, "valid": True}]}},
                  now=later + timedelta(seconds=61))
        s = self.client.get("/api/v1/vehicle/wizard/status/%d" % tid).data
        self.assertTrue(s["has_fix"])
        self.assertTrue(170 <= s["setup_s"] <= 250, s["setup_s"])
        # a second tracker whose pairing window passed reads "expired"
        tid2 = self._bind(self.owner, dev=luhn_imei("35933907700391"), protocol="gt06") \
            .data["tracker"]["id"]
        VehicleTracker.objects.filter(pk=tid2).update(
            pair_expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.client.get("/api/v1/vehicle/wizard/status/%d" % tid2)
                         .data["state"], "expired")
        self.sent.assert_not_called()

    def test_family_viewer_cannot_poll_wizard_status(self):
        from core.models import CircleMember, VehicleAccessGrant
        tid = self._bind(self.owner).data["tracker"]["id"]
        CircleMember.objects.create(user=self.owner, name="Other", state="accepted",
                                    peer_user=self.other)
        VehicleAccessGrant.objects.create(tracker_id=tid, grantee=self.other, kind="family")
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get("/api/v1/vehicle/trackers/%d" % tid).status_code, 200)
        r = self.client.get("/api/v1/vehicle/wizard/status/%d" % tid)
        self.assertEqual((r.status_code, r.data["reason"]), (403, "forbidden"))

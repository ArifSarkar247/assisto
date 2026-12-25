"""ops-alerts (owner 24 Dec): run by migration/set_alert_contacts.sh after the
owner saves OWNER_ALERT_EMAIL + OPS_DEADMAN_URL. Sends ONE test email to
OWNER_ALERT_EMAIL through the same path the ops alerts use (company sender
when connected, else Django mail — core.email_sender.send_notice, the path of
core.push.notify_owner) and ONE Healthchecks.io ping, then prints OK or an
honest error. Also shows whether the 5-minute watch would ping right now.

  manage.py ops_alert_test            # email + ping
  manage.py ops_alert_test --no-email # ping only

Exit code 0 only when every requested step worked. Never prints the URL.
"""
import os

from django.core.management.base import BaseCommand


def send_test_email(addr, sender=None):
    """-> (ok, reason). One email, one recipient."""
    from core import email_sender, email_templates as ET
    from django.utils import timezone
    title = "Test alert"
    body = ("This is a test of Assisto's owner alerts (%s). If you can read this, "
            "server alerts (disk full, services down, stuck jobs) will reach this "
            "address. No action needed."
            % timezone.now().strftime("%Y-%m-%d %H:%M UTC"))
    body_bn = ("এটি Assisto মালিক-সতর্কতার একটি পরীক্ষা। এই মেইল পেলে সার্ভারের "
               "সতর্কতা (ডিস্ক ভরা, সার্ভিস বন্ধ, আটকে থাকা কাজ) এই ঠিকানায় আসবে। কিছু "
               "করতে হবে না।")
    subj, text, html = ET.render_notice("en", "পরীক্ষা সতর্কতা", title, body_bn, body,
                                        subject="Assisto owner: %s" % title)
    r = (sender or email_sender.send_notice)([addr], subj, text, html=html,
                                             purpose="owner_alert")
    if r.get("sent", 0) >= 1:
        return True, "sent"
    reason = ""
    for x in r.get("results") or []:
        reason = x.get("reason") or reason
    return False, reason or "not sent"


class Command(BaseCommand):
    help = "Send one test owner-alert email and one dead-man ping; print OK or the error."

    def add_arguments(self, parser):
        parser.add_argument("--no-email", action="store_true")
        parser.add_argument("--no-ping", action="store_true")

    def handle(self, *args, **o):
        from core import ops_deadman as D
        errors = []
        if not o["no_email"]:
            addr = (os.getenv("OWNER_ALERT_EMAIL") or "").strip().split(",")[0].strip()
            if not addr:
                errors.append("email: OWNER_ALERT_EMAIL is empty")
            else:
                try:
                    ok, why = send_test_email(addr)
                except Exception as e:  # noqa: BLE001
                    ok, why = False, type(e).__name__
                if ok:
                    self.stdout.write("email: test alert sent to %s" % _mask(addr))
                else:
                    errors.append("email: NOT sent (%s) — check Owner Admin -> "
                                  "Integrations -> Email" % why)
        if not o["no_ping"]:
            if not D.deadman_url():
                errors.append("ping: OPS_DEADMAN_URL is empty")
            else:
                r = D.ping()
                if r == "ok":
                    self.stdout.write("ping: Healthchecks.io answered OK")
                else:
                    errors.append("ping: FAILED (the URL must start with https:// and "
                                  "be reachable; check the URL in Healthchecks.io)")
            try:
                from core import ops_health as H
                gate = D.health_gate(H.snapshot())
                if gate["healthy"]:
                    self.stdout.write("watch: server healthy now — the 5-minute watch "
                                      "will keep pinging")
                else:
                    self.stdout.write("watch: server NOT fully healthy now, so the "
                                      "5-minute watch will NOT ping until fixed: "
                                      + "; ".join(gate["problems"])[:400])
            except Exception as e:  # noqa: BLE001
                self.stdout.write("watch: health check could not run (%s)" % type(e).__name__)
        for e in errors:
            self.stdout.write("ERROR " + e)
        if errors:
            raise SystemExit(1)
        self.stdout.write("OK")


def _mask(addr):
    try:
        from core.email_sender import mask_email
        return mask_email(addr)
    except Exception:  # noqa: BLE001
        return "***"

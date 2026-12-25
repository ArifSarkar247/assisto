"""tracker-wizard: may the server SMS switch from the IP to the DNS name?

    python manage.py tracker_dns_check            # DNS lookup only
    python manage.py tracker_dns_check --connect  # + one TCP connect to name:port

Passes (exit 0) only when settings.TRACKER_DNS_HOST resolves, every address
it resolves to is settings.TRACKER_PUBLIC_IP (so the name and the IP reach the
SAME tracker listener), and — with --connect — the port answers. Then the lead
sets TRACKER_DNS_READY=1 in the server env and restarts the API; until then
the wizard keeps sending the IP. Read-only: it changes nothing itself.
"""
import socket

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


def resolve(host):
    infos = socket.getaddrinfo(host, None, socket.AF_INET, socket.SOCK_STREAM)
    return sorted({i[4][0] for i in infos})


def check(host, ip, port, connect=False, timeout=5.0):
    """(ok, lines). Pure apart from DNS / one optional TCP connect."""
    lines = []
    if not host:
        return False, ["TRACKER_DNS_HOST is empty"]
    try:
        got = resolve(host)
    except OSError as e:
        return False, ["%s does not resolve yet (%s) — keep TRACKER_DNS_READY=0" % (host, e)]
    lines.append("%s -> %s" % (host, ", ".join(got) or "nothing"))
    if not got or any(a != ip for a in got):
        lines.append("expected only %s (TRACKER_PUBLIC_IP) — keep TRACKER_DNS_READY=0" % ip)
        return False, lines
    if connect:
        try:
            socket.create_connection((host, port), timeout).close()
            lines.append("TCP %s:%d answers" % (host, port))
        except OSError as e:
            lines.append("TCP %s:%d failed (%s) — keep TRACKER_DNS_READY=0" % (host, port, e))
            return False, lines
    lines.append("OK: set TRACKER_DNS_READY=1 in the server env and restart the API")
    return True, lines


class Command(BaseCommand):
    help = "Check that the tracker DNS name points at the tracker IP before using it in setup SMS."

    def add_arguments(self, parser):
        parser.add_argument("--connect", action="store_true",
                            help="also open one TCP connection to the tracker port")

    def handle(self, *args, **opts):
        host = str(getattr(settings, "TRACKER_DNS_HOST", "") or "")
        ip = str(getattr(settings, "TRACKER_PUBLIC_IP", "") or "")
        port = int(getattr(settings, "TRACKER_PUBLIC_PORT", 5023) or 5023)
        ok, lines = check(host, ip, port, connect=opts["connect"])
        for ln in lines:
            self.stdout.write(ln)
        self.stdout.write("TRACKER_DNS_READY is now %s"
                          % ("on" if getattr(settings, "TRACKER_DNS_READY", False) else "off"))
        if not ok:
            raise CommandError("DNS not ready")

"""share (runs inside `manage.py minute_jobs`, no own cron line) — the
Assisto Share backstop: post events whose thread died, retry decision
deliveries to Assisto Share, VIP reminders (3 days / 1 day) and removal at
expiry, re-seal recent cards for new group members. Idle = a few reads."""
from django.core.management.base import BaseCommand

from core.ops_health import track_job


class Command(BaseCommand):
    help = "Assisto Share: stuck events, decision delivery, VIP sweep, re-seal."
    requires_system_checks = []   # runs every minute inside minute_jobs

    def add_arguments(self, parser):
        parser.add_argument("--quiet", action="store_true")

    @track_job("share_tick")
    def handle(self, *args, **opts):
        from core import share
        out = share.tick()
        if not opts.get("quiet"):
            self.stdout.write(" ".join("%s=%s" % kv for kv in sorted(out.items())))

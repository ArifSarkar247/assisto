"""mock07 — Job alerts: check every switched-ON saved Job Hunter search whose
slot is due (daily 09:00 / Friday 09:00 Dhaka) against the approved sources
and push the NEW jobs once (core/career_alerts.run). First check of a search
is a baseline (nothing pushed). Max 300 searches per run, 3 job pushes per
user per day, quiet hours 22:00-08:00 (user switch). One run at a time.

Crontab (core.ops_health JOBS, hourly at :40):
    40 * * * * ubuntu cd /home/ubuntu/assisto/backend && flock -n /tmp/assisto-career-alerts-tick.lock nice -n15 ionice -c3 /home/ubuntu/assisto/.venv/bin/python manage.py career_alerts_tick --quiet
"""
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.ops_health import track_job  # ops-watch heartbeat


class Command(BaseCommand):
    help = "Job alerts: check due saved searches, push new jobs once (capped; quiet hours)."

    def add_arguments(self, parser):
        parser.add_argument("--quiet", action="store_true",
                            help="print only when something happened")

    @track_job("career_alerts_tick")
    def handle(self, *args, **opts):
        from core import career_alerts
        stats = career_alerts.run()
        busy = {k: v for k, v in stats.items() if v}
        if busy or not opts.get("quiet"):
            self.stdout.write("%s career_alerts_tick %s" % (
                timezone.now().isoformat(timespec="seconds"),
                " ".join("%s=%s" % kv for kv in sorted(busy.items())) or "idle"))

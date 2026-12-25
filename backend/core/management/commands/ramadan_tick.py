"""vision-5: Ramadan upkeep inside `manage.py minute_jobs` (no own cron line).
On the evening before the OFFICIAL 1 Ramadan (the date the owner set in Owner
Admin -> Daily info and services), from 16:00 Dhaka until the quiet hours
begin, it pushes "Ramadan starts tomorrow" once per user (resumable, 500 users
a minute). Idle minutes = one indexed read."""
from django.core.management.base import BaseCommand

from core.ops_health import track_job


class Command(BaseCommand):
    help = "Ramadan: the evening-before push for the official start date."
    requires_system_checks = []

    def add_arguments(self, parser):
        parser.add_argument("--quiet", action="store_true")

    @track_job("ramadan_tick")
    def handle(self, *args, **opts):
        from core import ramadan_official
        n = ramadan_official.eve_push()
        if not opts.get("quiet") or n:
            self.stdout.write("ramadan_tick: %d push(es)" % n)

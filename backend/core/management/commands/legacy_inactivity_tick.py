"""legacy-inactivity (row 60) — one run of the "if I don't respond" ladder.

Idempotent and overlap-safe (row lock per rule + unique send claims): safe to
run every few minutes. Does NOTHING while settings.LEGACY_INACTIVITY_ENABLED
is off (the default). NOT in the production cron until the owner's yes; then:
  */5 * * * *  nice -n10 <venv>/python manage.py legacy_inactivity_tick
Gaps longer than 30 minutes between runs are credited back to every user.
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Advance the digital-legacy inactivity ladder (off by default)."
    requires_system_checks = []

    def handle(self, *args, **opts):
        from core import legacy_inactivity as L
        out = L.tick()
        self.stdout.write("legacy_inactivity_tick: %s" % out)

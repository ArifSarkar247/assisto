"""design-1-batch-b (owner 40): monthly re-check of the Probashi helpline
numbers on their official pages (READ-ONLY web fetch; no call is placed).

  manage.py helpline_check

A number missing from a page that loaded -> the app hides its Call button and
shows the source instead. A page that did not load keeps the last result.
"""
from django.core.management.base import BaseCommand

from core.ops_health import track_job


class Command(BaseCommand):
    help = "Re-check every Probashi helpline number on its official source page (read-only)."

    @track_job("helpline_check")
    def handle(self, *args, **opts):
        from core import helpline_checks as HC
        for hid, outcome in HC.run():
            self.stdout.write("[helpline_check] %s %s" % (hid, outcome))

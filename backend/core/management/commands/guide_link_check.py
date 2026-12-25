"""design-1-batch-c (owner 44): monthly re-check of every Service guide link
on its official .gov.bd page (READ-ONLY GET; nothing is posted).

  manage.py guide_link_check

Prints one line per link (ok / broken / unreachable) for the ops log; the
result is kept in PricingConfig key 'guide_link_checks'.
"""
from django.core.management.base import BaseCommand

from core.ops_health import track_job


class Command(BaseCommand):
    help = "Re-check every Service guide link on its official .gov.bd page (read-only)."

    @track_job("guide_link_check")
    def handle(self, *args, **opts):
        from core import guide_link_checks as GL
        for url, outcome in GL.run():
            self.stdout.write("[guide_link_check] %s %s" % (outcome, url))

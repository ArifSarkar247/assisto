"""mock08-20 (owner 24 Dec, inbox 003): Market seller-verification documents
are deleted 90 days after the owner's decision — the encrypted files and the
sealed wallet number go; the decision (and so the badge) stays.

Scheduled: it runs inside `manage.py minute_jobs` -> market_pool_sweep
(every 30 min; owner: no new cron lines). `manage.py market_verify_purge`
purges now (e.g. after a restore)."""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Delete Market seller documents decided more than 90 days ago."

    def handle(self, *args, **opts):
        from core import market_verify as MV
        n = MV.purge_due()
        self.stdout.write("market_verify_purge purged=%d" % n)

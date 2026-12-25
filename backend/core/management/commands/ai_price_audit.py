"""ai-price-audit: the 40 % worst-case profit check of every credit-charging
AI feature on the LIVE router config and price table (core.ai_price_audit).
Read-only: no AI call, no charge, nothing saved. Owner-run on the server:

  cd /home/ubuntu/assisto/backend && ../.venv/bin/python manage.py ai_price_audit
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "40 % worst-case profit of every paid AI feature on the live router (read-only)."

    def handle(self, *args, **opts):
        from core import ai_price_audit as A
        from core import ai_router as R
        conf = R.cfg()
        rows = A.audit(conf)
        self.stdout.write(A.table(rows))
        bad = [r for r in rows if not r["ok"]]
        self.stdout.write("\n%d of %d features below 40 %% in the worst case." % (len(bad), len(rows)))
        for r in bad:
            o = A.options(r, conf)
            self.stdout.write("- %s: now %s credits; keep the model -> %s credits; %s on "
                              "Sonnet -> %s, on Haiku -> %s" % (
                                  r["id"], r["credits"], o["raise_to"], o["slot"],
                                  o["claude-sonnet-5-5"]["needed"],
                                  o["claude-haiku-5-5"]["needed"]))

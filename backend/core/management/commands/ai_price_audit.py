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
            alt = ", ".join("%s on %s -> %s" % (o["slot"], m, o[m]["needed"])
                            for m in A.OPTION_MODELS if m in o)
            self.stdout.write("- %s: now %s credits; keep the model -> %s credits; %s" % (
                r["id"], r["credits"], o["raise_to"], alt or "no cheaper Anthropic model"))
        self.stdout.write("\nCut-off risk (thinking + answer share max_tokens; low effort):")
        self.stdout.write(A.cutoff_table(A.cutoff_rows(conf)))

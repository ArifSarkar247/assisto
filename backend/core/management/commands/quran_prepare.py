"""speed-slow3 (runs inside `manage.py minute_jobs`, no own cron line): keep
the Quran verse page's server answers prepared (core/quran_prepare.py) — the
QuranEnc version check renewed before it runs out, every surah's meaning text
and pronunciation in the shared disk copy. A few seconds a minute; once all
is there a run is small file checks only, no request.

  manage.py quran_prepare              # one bounded run (3 s)
  manage.py quran_prepare --all        # everything now (a fresh server / CI)
"""
from django.core.management.base import BaseCommand

from core.ops_health import track_job


class Command(BaseCommand):
    help = "Prepare the Quran verse page's server answers (meaning + pronunciation)."
    requires_system_checks = []   # runs every minute inside minute_jobs

    def add_arguments(self, parser):
        parser.add_argument("--seconds", type=float, default=3.0,
                            help="time budget of this run (default 3 s)")
        parser.add_argument("--all", action="store_true",
                            help="no time budget: prepare everything now")
        parser.add_argument("--quiet", action="store_true")

    @track_job("quran_prepare")
    def handle(self, *args, **opts):
        from core import quran_prepare as QPR
        out = QPR.prepare(budget_s=None if opts.get("all") else opts.get("seconds"))
        busy = out["versions"] or out["texts"] or out["pron"] or out["errors"]
        if not opts.get("quiet") or busy:
            self.stdout.write("quran_prepare: versions=%(versions)d texts=%(texts)d "
                              "pron=%(pron)d still_missing=%(missing)d errors=%(errors)d" % out)

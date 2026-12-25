"""speed-slow3 (runs inside `manage.py minute_jobs`, no own cron line): keep
the Quran verse page's server answers prepared (core/quran_prepare.py) — the
QuranEnc version check renewed before it runs out, every surah's meaning text
and pronunciation in the shared disk copy. A few seconds a minute; once all
is there a run is small file checks only, no request.

  manage.py quran_prepare              # one bounded run (3 s)
  manage.py quran_prepare --all        # everything now (a fresh server)
  manage.py quran_prepare --all --surahs 1-3   # CI: only what the perf flow opens
                                               # (gentle on QuranEnc: 6 downloads)
"""
from django.core.management.base import BaseCommand

from core.ops_health import track_job


def _surahs(spec):
    """"1-3,36" -> (1, 2, 3, 36); "" -> None (all)."""
    out = []
    for part in [p.strip() for p in spec.split(",") if p.strip()]:
        a, _, b = part.partition("-")
        lo, hi = int(a), int(b or a)
        out += [n for n in range(lo, hi + 1) if 1 <= n <= 114]
    return tuple(dict.fromkeys(out)) or None


class Command(BaseCommand):
    help = "Prepare the Quran verse page's server answers (meaning + pronunciation)."
    requires_system_checks = []   # runs every minute inside minute_jobs

    def add_arguments(self, parser):
        parser.add_argument("--seconds", type=float, default=3.0,
                            help="time budget of this run (default 3 s)")
        parser.add_argument("--all", action="store_true",
                            help="no time budget: prepare everything now")
        parser.add_argument("--surahs", default="",
                            help="only these surahs, e.g. 1-3,36 (default: all 114)")
        parser.add_argument("--quiet", action="store_true")

    @track_job("quran_prepare")
    def handle(self, *args, **opts):
        from core import quran_prepare as QPR
        out = QPR.prepare(budget_s=None if opts.get("all") else opts.get("seconds"),
                          surahs=_surahs(opts.get("surahs") or ""))
        busy = out["versions"] or out["texts"] or out["pron"] or out["errors"]
        if not opts.get("quiet") or busy:
            self.stdout.write("quran_prepare: versions=%(versions)d texts=%(texts)d "
                              "pron=%(pron)d still_missing=%(missing)d errors=%(errors)d" % out)

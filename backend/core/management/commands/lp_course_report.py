"""lpteach: write owner_actions/LANGUAGE_PROGRESS_BN.md — the owner's honest
course progress table (levels, units, lessons, items, validated %), computed
from the course files by the same validators that decide what goes live.

    python manage.py lp_course_report            # writes the file
    python manage.py lp_course_report --check    # exit 1 if the file is stale (CI)
    python manage.py lp_course_report --stdout
"""
import os

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from core.logic import lp_course as C

class Command(BaseCommand):
    help = "Write owner_actions/LANGUAGE_PROGRESS_BN.md from the course files."

    def add_arguments(self, parser):
        parser.add_argument("--check", action="store_true")
        parser.add_argument("--stdout", action="store_true")
        parser.add_argument("--out", default="")

    def handle(self, *a, **o):
        out = o["out"] or os.path.join(str(settings.BASE_DIR.parent), "owner_actions", "LANGUAGE_PROGRESS_BN.md")
        text = C.progress_markdown()
        if o["stdout"]:
            self.stdout.write(text)
            return
        if o["check"]:
            try:
                cur = open(out, encoding="utf-8").read()
            except OSError:
                cur = ""
            if cur != text:
                raise CommandError("LANGUAGE_PROGRESS_BN.md is stale: run python manage.py lp_course_report")
            self.stdout.write("up to date")
            return
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(text)
        self.stdout.write("wrote " + out)

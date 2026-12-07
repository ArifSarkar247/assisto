"""hzteam: put the "HalalAdz Help" bot into ONE group of the official
HalalAdz community (the "Help and questions" group).

    python manage.py halaladz_bot --group <community group id>
    python manage.py halaladz_bot --status
    python manage.py halaladz_bot --poll     (cron: escalated -> team answer)
    python manage.py halaladz_bot --ask "question" [--ask ...]
        a TEST / preparation question (always marked test; never a member's)

Needs HALALADZ_SUPPORT_SECRET (bin/set-secret HALALADZ_SUPPORT_SECRET, then
restart). Idempotent. Adds the honest "the bot reads this group" line to the
group's rules. Prints ids and the bot key id only — never a secret.
"""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Set up the HalalAdz Help bot in one official-community group."

    def add_arguments(self, p):
        p.add_argument("--group", type=int, default=0)
        p.add_argument("--status", action="store_true")
        p.add_argument("--poll", action="store_true")
        p.add_argument("--ask", action="append", default=[])

    def handle(self, *a, **o):
        from core import halaladz as HZ
        from core import halaladz_bot as B
        if o["ask"]:
            import time
            for i, q in enumerate(o["ask"], 1):
                r = B.ask("prep-%d-%d" % (int(time.time()), i), q,
                          community_id=getattr(HZ.official(), "community_id", None),
                          test=True)
                self.stdout.write("%d. %s" % (i, "no answer (error / limit)" if r is None
                                  else "%s #%s: %s" % (r["status"], r["question_id"],
                                                       (r["answer"] or "")[:300])))
            return
        if o["poll"]:
            self.stdout.write("posted=%d" % B.poll_escalated())
            return
        if o["status"] or not o["group"]:
            off = HZ.official()
            self.stdout.write("enabled=%s help_group=%s bot_user=%s" % (
                B.enabled(), getattr(off, "help_group_id", None),
                getattr(off, "bot_user_id", None)))
            return
        try:
            with transaction.atomic():
                bot, cg = B.setup(o["group"])
        except ValueError as e:
            raise CommandError(str(e))
        _, kid = B.public_identity()
        self.stdout.write("bot user=%s in group=%s (circle group=%s) key_id=%s" % (
            bot.id, cg.id, cg.circle_group_id, kid))

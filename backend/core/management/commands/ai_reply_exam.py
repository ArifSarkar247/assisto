"""ai-replies (14 Dec): the AI REPLY exam, LIVE (owner, on the server).
  manage.py ai_reply_exam --live --yes     ~25 cheap calls (~$0.05), real router
The offline replay runs in CI (core.tests_ai_reply_exam). Uses one exam
account (no real user), its own credits; prints a scorecard + p95 latency.
No message text is printed, stored or logged."""
import json
from unittest import mock

from django.core.management.base import BaseCommand, CommandError

from core import ai_reply_exam as X


class Command(BaseCommand):
    help = "AI reply exam (live, owner-run)."
    requires_system_checks = []

    def add_arguments(self, p):
        p.add_argument("--live", action="store_true")
        p.add_argument("--yes", action="store_true", help="confirm the (small) AI cost")

    def handle(self, *a, **o):
        if not (o["live"] and o["yes"]):
            raise CommandError("live only: --live --yes (the offline exam runs in CI)")
        from core import credits as CR
        from core.models import User
        u, _ = User.objects.get_or_create(phone="00000000000", defaults={
            "name": "AI reply exam", "language": "en", "is_active": False})
        CR.grant(u, CR.FREE, 40, reason="grant", note="ai_reply_exam")
        with mock.patch("core.ai_reply.flag_on", return_value=True), \
                mock.patch("core.ai_reply.is_child", return_value=False):
            rows, card = X.run(u, fake=False)
        card["p95_ok"] = card["p95_ms"] <= X.LIVE_P95_MS
        self.stdout.write(json.dumps({"card": card, "rows": [
            {"id": r["id"], "n": r["n"], "ms": r["ms"], "faults": r["faults"]} for r in rows]},
            ensure_ascii=False, indent=1))

"""seed_rel_rows — the E2E seed for the reliability proofs of board rows 33
(Probashi / Budget & Remittance), 36 (task manager, estimator, planner) and 39
(Document vault), e2e.yml group start+relrows, AFTER seed_e2e. CI database
only (throw-away user A of seed_reality).

    python manage.py seed_rel_rows --settings=assisto_backend.settings_e2eproof --out x.json

Runs seed_rel33 and seed_rel36 (each self-checks) and adds the vault part:
  * none of A's documents from an earlier run of the r39 flows (titles carry a
    run tag, so this only keeps the list short), A's storage meter recounted
    from what is left (a re-run never starts "full").
Self-check -> --out; the workflow fails before the emulator when red.
"""
import json
import os
import tempfile

from django.core.management import call_command
from django.core.management.base import BaseCommand

PHONE_A = "01700000001"


class Command(BaseCommand):
    help = "Seed the rows 33/36/39 reliability E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_rel_rows.json")

    def _sub(self, name, opts):
        fd, path = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        try:
            call_command(name, out=path)
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
        except Exception as e:  # a broken sub-seed is a red seed, never silent
            return {"failed_critical": ["%s crashed: %s" % (name, e)]}
        finally:
            try:
                os.remove(path)
            except OSError:
                pass

    def handle(self, *args, **opts):
        from core import billing
        from core.models import Document
        from core.phone import find_user

        out = {"failed_critical": [], "parts": {}}
        for name in ("seed_rel33", "seed_rel36"):
            d = self._sub(name, opts)
            out["parts"][name] = d
            out["failed_critical"] += ["%s: %s" % (name, x) for x in d.get("failed_critical", [])]

        a = find_user(PHONE_A)
        gone = 0
        for doc in Document.objects.filter(user=a, title__regex=r"^((NID|Passport) r39|পাসপোর্ট) [0-9০-৯]+$"):
            try:
                if doc.file:
                    doc.file.delete(save=False)
            except Exception:
                pass
            doc.delete()
            gone += 1
        used = 0
        for doc in Document.objects.filter(user=a).exclude(file=""):
            try:
                used += doc.file.size
            except Exception:
                pass
        st = billing.storage_state(a)
        if st["used"] >= st["quota_bytes"] > 0:
            billing.add_storage(a, -(st["used"] - used))
        st = billing.storage_state(a)
        checks = {"user A exists": a is not None, "A's storage is not full": not st["full"]}
        out["failed_critical"] += [k for k, v in checks.items() if not v]
        out["vault"] = {"old_flow_docs_removed": gone, "storage": st, "checks": checks}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
        self.stdout.write(json.dumps(out, ensure_ascii=False, default=str))

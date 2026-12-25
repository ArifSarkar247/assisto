"""
vault_encrypt_at_rest — ONE-SHOT (owner decision 017, 25 Dec): seal every
existing PLAIN Document Vault file on the server with envelope encryption
(core/vault_at_rest.py: one random AES-256-GCM data key per file, wrapped by
the server key; owner + document bound as AAD) and give it a random name.

SAFE TO RE-RUN / RESUME: a file already sealed is only checked, never sealed
twice; an end-to-end document (Document.e2e, sealed on the phone) is never
touched. Each file: read -> seal -> write under a NEW random name -> read back
and open -> compare SHA-256 with the original -> point the row at the new name
(only if the row still points at the old one) -> delete the old plain file.
Any failure leaves the row and the old file exactly as they were.

PRIVACY: prints counts and document ids only — never a file name, title or
byte. It also removes document titles from old "document.create" /
"document.delete" audit-log rows (newer rows never carry one).

    # 0) BACKUP FIRST (DB + media/vault) — see owner_actions/VAULT_AT_REST_RUNBOOK.md
    # 1) what WOULD happen (nothing written)
    python manage.py vault_encrypt_at_rest --dry-run
    # 2) for real, low priority (resumable: re-run after any stop)
    nice -n15 ionice -c3 python manage.py vault_encrypt_at_rest
    # 3) proof: every file sealed + opens, no plain file left (exit 1 if not)
    python manage.py vault_encrypt_at_rest --verify
    # 4) optional: shred plain files under vault/ that no document points at
    python manage.py vault_encrypt_at_rest --shred-orphans --dry-run
    python manage.py vault_encrypt_at_rest --shred-orphans
"""
import hashlib
import os

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError

AUDIT_ACTIONS = ("document.create", "document.delete")


def _docs(start_after=0, limit=0):
    from core.models import Document
    qs = (Document.objects.exclude(file="").exclude(file=None)
          .filter(pk__gt=int(start_after or 0)).order_by("pk")
          .only("id", "user_id", "file", "e2e"))
    if limit:
        qs = qs[:int(limit)]
    return qs.iterator(chunk_size=200)


def seal_one(doc, dry_run=False):
    """'e2e' | 'sealed' | 'missing' | 'would_seal' | 'done' | 'raced' |
    'failed' | 'bad_e2e' | 'bad_seal' for one document. Never raises."""
    from core import vault_at_rest as V
    from core.models import Document
    raw = V.read_raw(doc)
    if raw is None:
        return "missing"
    if doc.e2e:
        return "e2e" if raw.startswith(V.E2E_MAGIC) else "bad_e2e"
    if V.is_sealed(raw):
        try:
            V.open_blob(raw, doc.user_id, doc.pk)
            return "sealed"
        except V.AtRestError:
            return "bad_seal"
    if dry_run:
        return "would_seal"
    storage = doc.file.storage
    old = doc.file.name
    want = hashlib.sha256(raw).digest()
    new = None
    try:
        new = storage.save(V.new_name(), ContentFile(V.seal(raw, doc.user_id, doc.pk)))
        with storage.open(new, "rb") as fh:
            back = V.open_blob(fh.read(), doc.user_id, doc.pk)
        if hashlib.sha256(back).digest() != want:
            raise V.AtRestError("mismatch")
        n = Document.objects.filter(pk=doc.pk, file=old).update(file=new)
        if n != 1:                       # deleted / changed meanwhile
            storage.delete(new)
            return "raced"
    except Exception:  # noqa: BLE001 - the old file stays untouched
        if new:
            try:
                storage.delete(new)
            except Exception:  # noqa: BLE001
                pass
        return "failed"
    # the row now points at the sealed copy: remove the plain one (unless
    # another row still points at the very same file)
    if not Document.objects.filter(file=old).exists():
        try:
            storage.delete(old)
        except Exception:  # noqa: BLE001 - reported by --verify as an orphan
            pass
    return "done"


def scrub_audit(dry_run=False):
    """Remove `title` from old document audit rows. Returns rows changed."""
    from core.models import AuditLog
    n = 0
    for row in AuditLog.objects.filter(action__in=AUDIT_ACTIONS).only("id", "detail").iterator():
        d = row.detail if isinstance(row.detail, dict) else {}
        if "title" in d:
            n += 1
            if not dry_run:
                d = {k: v for k, v in d.items() if k != "title"}
                AuditLog.objects.filter(pk=row.pk).update(detail=d)
    return n


def _vault_dir():
    return os.path.join(os.path.realpath(settings.MEDIA_ROOT), "vault")


def orphans():
    """Plain files under media/vault/ that NO document points at (e.g. left by
    an interrupted run, or a file delete that failed long ago). Yields storage
    names; never reads beyond the first 4 bytes."""
    from core import vault_at_rest as V
    from core.models import Document
    root = _vault_dir()
    if not os.path.isdir(root):
        return
    media = os.path.realpath(settings.MEDIA_ROOT)
    used = set(Document.objects.exclude(file="").exclude(file=None)
               .values_list("file", flat=True))
    for dirpath, _dirs, files in os.walk(root):
        for fn in files:
            if fn.startswith("."):
                continue
            path = os.path.join(dirpath, fn)
            name = os.path.relpath(path, media).replace(os.sep, "/")
            if name in used:
                continue
            try:
                with open(path, "rb") as fh:
                    head = fh.read(4)
            except OSError:
                continue
            if head not in (V.MAGIC, V.E2E_MAGIC):
                yield name


def verify():
    """{"checked", "sealed", "e2e", "plain", "missing", "bad", "orphans"}."""
    from core import vault_at_rest as V
    out = {"checked": 0, "sealed": 0, "e2e": 0, "plain": 0, "missing": 0,
           "bad": [], "orphans": 0}
    for doc in _docs():
        out["checked"] += 1
        raw = V.read_raw(doc)
        if raw is None:
            out["missing"] += 1
            continue
        if doc.e2e:
            if raw.startswith(V.E2E_MAGIC):
                out["e2e"] += 1
            else:
                out["bad"].append(doc.pk)
            continue
        if not V.is_sealed(raw):
            out["plain"] += 1
            out["bad"].append(doc.pk)
            continue
        try:
            plain = V.open_blob(raw, doc.user_id, doc.pk)
        except V.AtRestError:
            out["bad"].append(doc.pk)
            continue
        if plain == raw or not str(doc.file.name).endswith(V.SUFFIX):
            out["bad"].append(doc.pk)
            continue
        out["sealed"] += 1
    out["orphans"] = sum(1 for _ in orphans())
    return out


class Command(BaseCommand):
    help = ("Encrypt every existing Document Vault file at rest (envelope, "
            "idempotent, resumable). --dry-run, --verify, --shred-orphans.")

    def add_arguments(self, p):
        p.add_argument("--dry-run", action="store_true", help="write nothing, only count")
        p.add_argument("--verify", action="store_true",
                       help="check every file is sealed and opens; exit 1 if not")
        p.add_argument("--shred-orphans", action="store_true",
                       help="delete plain files under media/vault/ no document points at")
        p.add_argument("--start-after", type=int, default=0, help="resume after this document id")
        p.add_argument("--limit", type=int, default=0, help="stop after N documents")

    def _lock(self):
        import fcntl
        os.makedirs(_vault_dir(), exist_ok=True)
        fh = open(os.path.join(_vault_dir(), ".at_rest.lock"), "w")
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            fh.close()
            raise CommandError("another vault_encrypt_at_rest run is active")
        return fh

    def handle(self, *a, **o):
        dry = bool(o["dry_run"])
        if o["verify"]:
            r = verify()
            self.stdout.write(
                "verify checked=%(checked)d sealed=%(sealed)d e2e=%(e2e)d plain=%(plain)d "
                "missing=%(missing)d orphans=%(orphans)d" % r +
                " bad=%d" % len(r["bad"]))
            if r["bad"]:
                self.stdout.write("bad document ids: %s" % ",".join(map(str, r["bad"][:200])))
            if r["bad"] or r["orphans"]:
                raise CommandError("vault at rest NOT complete")
            self.stdout.write("OK: every vault file is encrypted at rest")
            return
        lock = self._lock()
        try:
            if o["shred_orphans"]:
                from django.core.files.storage import default_storage
                names = list(orphans())
                if not dry:
                    for n in names:
                        default_storage.delete(n)
                self.stdout.write("orphans %s=%d" % ("would_shred" if dry else "shredded",
                                                     len(names)))
                return
            counts, last = {}, int(o["start_after"] or 0)
            for doc in _docs(o["start_after"], o["limit"]):
                res = seal_one(doc, dry_run=dry)
                counts[res] = counts.get(res, 0) + 1
                last = doc.pk
                if res in ("failed", "bad_seal", "bad_e2e"):
                    self.stdout.write("problem id=%d result=%s" % (doc.pk, res))
            audit = scrub_audit(dry_run=dry)
            line = " ".join("%s=%d" % kv for kv in sorted(counts.items())) or "nothing"
            self.stdout.write("%s %s audit_titles_%s=%d last_id=%d" % (
                "DRY-RUN" if dry else "DONE", line,
                "would_scrub" if dry else "scrubbed", audit, last))
        finally:
            lock.close()

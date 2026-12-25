"""vault_at_rest — server copies of Document Vault files are ENCRYPTED AT REST
(owner decision 017, 25 Dec: "existing server copies: encrypted at rest and
readable by no admin screen or log", before the phone-first rebuild).

ENVELOPE ENCRYPTION, one random data key per file:

    blob = b"AVR1" | kid(1) | wnonce(12) | AESGCM(KEK).encrypt(DEK, aad)  (48)
                   | dnonce(12) | AESGCM(DEK).encrypt(file, aad)
    aad  = b"assisto-vault-at-rest:v1:<user_id>:<document_id>"

KEK = settings.VAULT_AT_REST_KEY (32 bytes, base64 or hex; env) or — until the
owner sets one — a key derived from SECRET_KEY under its own label: the same
server-key mechanism as the other encrypted server files (CCTV objects in
core/logic/cctv_store.py, seller-verification documents, intruder photos).
The owner + document id are bound as AAD, so a blob copied onto another
document or account never opens. NOTE for the lead: rotating SECRET_KEY
without first setting VAULT_AT_REST_KEY to the old derived value would make
the files unreadable (see owner_actions/VAULT_AT_REST_RUNBOOK.md).

Files on disk get a RANDOM name (vault/<32 hex>.avr): the user's original
file name never stays on the server.

End-to-end sealed documents (Document.e2e, file starts with b"AVE1") are
already ciphertext the server cannot open (the key lives on the phone); they
are stored exactly as the phone sent them and never wrapped again.

Who can read: ONLY the owner's authenticated request (DocumentFileView) and a
family member the owner explicitly shared that document with (FamilyDocShare,
revocable, owner's own choice). Not staff, not superusers, not Django admin
(Document is not registered there), not Owner Admin, not the signed-media
path (/api/v1/m/vault/... refuses a sealed vault object), never a log line:
nothing here logs a file name, title or byte.
"""
import base64
import binascii
import hashlib
import logging
import os
import secrets
import uuid

from django.conf import settings
from django.core.files.base import ContentFile

log = logging.getLogger("assisto.vault_at_rest")

MAGIC = b"AVR1"
KID = 1
E2E_MAGIC = b"AVE1"
NONCE = 12
WRAPPED = 32 + 16
HEADER = len(MAGIC) + 1 + NONCE + WRAPPED + NONCE      # 77
PREFIX = "vault/"
SUFFIX = ".avr"


class AtRestError(Exception):
    pass


# ------------------------------------------------------------------ keys
def _kek():
    raw = (getattr(settings, "VAULT_AT_REST_KEY", "") or
           os.getenv("VAULT_AT_REST_KEY", "") or "").strip()
    if raw:
        for dec in (base64.b64decode, bytes.fromhex):
            try:
                k = dec(raw)
            except (ValueError, binascii.Error):
                continue
            if len(k) == 32:
                return k
        log.error("VAULT_AT_REST_KEY is not 32 bytes (base64/hex) - using derived key")
    return hashlib.sha256(b"assisto-vault-at-rest-v1:" + settings.SECRET_KEY.encode()).digest()


def aad_for(user_id, doc_id):
    return b"assisto-vault-at-rest:v1:%d:%d" % (int(user_id), int(doc_id))


# ------------------------------------------------------------------ crypto
def seal(data, user_id, doc_id):
    """Plain bytes -> envelope blob bound to (owner, document)."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    aad = aad_for(user_id, doc_id)
    dek = secrets.token_bytes(32)
    wn, dn = secrets.token_bytes(NONCE), secrets.token_bytes(NONCE)
    wrapped = AESGCM(_kek()).encrypt(wn, dek, aad)
    ct = AESGCM(dek).encrypt(dn, bytes(data), aad)
    return MAGIC + bytes([KID]) + wn + wrapped + dn + ct


def is_sealed(blob):
    return (isinstance(blob, (bytes, bytearray)) and bytes(blob[:4]) == MAGIC
            and len(blob) >= HEADER + 16)


def open_blob(blob, user_id, doc_id):
    """Envelope blob -> plain bytes. Raises AtRestError when it does not open
    (another owner / document, wrong key, tampered)."""
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if not is_sealed(blob):
        raise AtRestError("not_sealed")
    blob = bytes(blob)
    if blob[4] != KID:
        raise AtRestError("unknown_kid")
    aad = aad_for(user_id, doc_id)
    i = 5
    wn = blob[i:i + NONCE]
    i += NONCE
    wrapped = blob[i:i + WRAPPED]
    i += WRAPPED
    dn = blob[i:i + NONCE]
    i += NONCE
    try:
        dek = AESGCM(_kek()).decrypt(wn, wrapped, aad)
        return AESGCM(dek).decrypt(dn, blob[i:], aad)
    except InvalidTag:
        raise AtRestError("bad_tag")


# ------------------------------------------------------------------ files
def new_name():
    return "%s%s%s" % (PREFIX, uuid.uuid4().hex, SUFFIX)


def read_raw(doc):
    """The bytes on disk (sealed or legacy plain), or None."""
    if not doc.file:
        return None
    try:
        with doc.file.open("rb") as fh:
            return fh.read()
    except (OSError, ValueError):
        return None


def needs_seal(doc, raw=None):
    """True when this document's server file is still plain on disk."""
    if not doc.file or getattr(doc, "e2e", False):
        return False
    raw = read_raw(doc) if raw is None else raw
    return raw is not None and not is_sealed(raw)


def store_sealed(doc, data):
    """Write `data` sealed for `doc` under a random name and point the row at
    it WITHOUT touching updated_at. Returns the new storage name. The caller
    removes any old file (after its own checks)."""
    from .models import Document
    storage = doc.file.storage
    name = storage.save(new_name(), ContentFile(seal(data, doc.user_id, doc.pk)))
    Document.objects.filter(pk=doc.pk).update(file=name)
    doc.file.name = name
    return name


def save_upload(doc, upload):
    """New upload (normal, not e2e) -> sealed file on the row. Never logs."""
    upload.seek(0)
    data = upload.read()
    store_sealed(doc, data)
    return len(data)


def plain_bytes(doc):
    """Plain file bytes for an ALREADY AUTHORISED request (owner / owner's own
    share), or None. A legacy plain file (before the at-rest command ran) is
    returned as is; an e2e file is returned as the phone sealed it."""
    raw = read_raw(doc)
    if raw is None:
        return None
    if is_sealed(raw):
        try:
            return open_blob(raw, doc.user_id, doc.pk)
        except AtRestError as e:
            log.error("vault at-rest open failed doc=%s reason=%s", doc.pk, e)
            return None
    return raw


_SNIFF = ((b"\xff\xd8\xff", "image/jpeg"), (b"\x89PNG\r\n\x1a\n", "image/png"),
          (b"%PDF", "application/pdf"), (b"GIF8", "image/gif"))


def sniff_mime(data):
    head = bytes(data[:16])
    for magic, mime in _SNIFF:
        if head.startswith(magic):
            return mime
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    if head[4:8] == b"ftyp" and head[8:12] in (b"heic", b"heix", b"mif1", b"heim"):
        return "image/heic"
    return "application/octet-stream"


def response_for(doc):
    """HttpResponse with the plain bytes, or None (caller answers 404).
    No file name header, no cache, no sniffing."""
    from django.http import HttpResponse
    data = plain_bytes(doc)
    if data is None:
        return None
    resp = HttpResponse(data, content_type=sniff_mime(data))
    resp["Cache-Control"] = "private, no-store"
    resp["X-Content-Type-Options"] = "nosniff"
    resp["X-Robots-Tag"] = "noindex, noimageindex, noarchive"
    return resp


def is_sealed_storage_name(name):
    """Signed-media guard: True when a vault/ name on disk is an at-rest
    sealed object (never served through /api/v1/m/)."""
    if not str(name).startswith(PREFIX):
        return False
    root = os.path.realpath(settings.MEDIA_ROOT)
    path = os.path.realpath(os.path.join(root, name))
    if not path.startswith(root + os.sep) or not os.path.isfile(path):
        return False
    try:
        with open(path, "rb") as fh:
            return fh.read(4) == MAGIC
    except OSError:
        return False


def accounted_size(doc):
    """Bytes this document counts on the user's storage meter: the PLAIN file
    size (the envelope's ~93 bytes of overhead are never charged)."""
    try:
        if not doc.file:
            return 0
        size = int(doc.file.size)
    except (OSError, ValueError):
        return 0
    if getattr(doc, "e2e", False):
        return size
    try:
        with doc.file.open("rb") as fh:
            head = fh.read(4)
    except (OSError, ValueError):
        return size
    if head == MAGIC and size >= HEADER + 16:
        return size - HEADER - 16
    return size

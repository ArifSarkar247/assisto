"""mock08-20 (owner mockup 08_market_seller_verify, board row 24) — Assisto
Market SELLER VERIFICATION in four steps:

  1. nid         national ID card, both sides (photo)
  2. trade       trade licence (photo or PDF)
  3. shop_photo  a LIVE photo of the shop with its signboard — the app opens
                 the camera only (no gallery); the server refuses an upload
                 that does not say it came from the camera
  4. wallet      the bKash / Nagad number in the seller's own name: an SMS
                 code proves the number. While no SMS gateway is connected
                 the step stays "pending_sms" — never faked as checked.

Privacy (owner rules): every file is Fernet-ENCRYPTED before it touches the
disk (even a leaked storage path serves ciphertext); the wallet number is
sealed too. Only the Owner Admin review page decrypts (audited, no-store);
buyers and other users never see a document or the number — the public sees
only the badges: `verified` (NID + live shop photo + wallet approved by
the owner) and, separately, `licence_verified` (the optional licence). Nothing here is ever
logged. Files are deleted 90 days after the owner's review (purge_due, in
the market sweep) or at once when the seller asks (delete_all). Deleting a
row (account deletion cascade included) deletes its files.
"""
import base64
import hashlib
import re
import uuid
from datetime import timedelta

from django.conf import settings
from django.core.files.base import ContentFile
from django.utils import timezone

STEPS = ("nid", "trade", "shop_photo", "wallet")
# owner 24 Dec (inbox 003): NID, live shop photo and wallet number are
# REQUIRED for the "Verified seller" badge; the trade licence is OPTIONAL and
# gives its own "licence verified" badge. Review within 48 hours.
REQUIRED = ("nid", "shop_photo", "wallet")
REVIEW_HOURS = 48
PROVIDERS = ("bkash", "nagad")
MAX_BYTES = 6 * 1024 * 1024
PURGE_DAYS = 90
OTP_PURPOSE = "seller_wallet"


def _m():
    from . import models
    return models


# ------------------------------------------------------------------ crypto
def _fernet():
    from cryptography.fernet import Fernet
    raw = getattr(settings, "MKT_VERIFY_KEY", "") or settings.SECRET_KEY
    material = hashlib.sha256(("assisto-mkt-verify:" + raw).encode()).digest()
    return Fernet(base64.urlsafe_b64encode(material))


def seal(data: bytes) -> bytes:
    return _fernet().encrypt(data)


def unseal(token: bytes) -> bytes:
    return _fernet().decrypt(token)


def sniff(data: bytes):
    """-> mime of an accepted file, else ''. JPEG / PNG / WebP photos; PDF
    only where a step allows it."""
    if len(data) < 8:
        return ""
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[:5] == b"%PDF-":
        return "application/pdf"
    return ""


# ------------------------------------------------------------------ state
def seller_of(user):
    return _m().MarketSeller.objects.filter(user=user).select_related("business").first()


def docs_of(seller):
    return {d.step: d for d in _m().MarketSellerDoc.objects.filter(seller=seller)}


def level_of(docs):
    """Approved REQUIRED steps (0..3); 3 = verified."""
    return sum(1 for s in REQUIRED if docs.get(s) is not None and docs[s].state == "approved")


def licence_ok(docs):
    d = docs.get("trade")
    return bool(d is not None and d.state == "approved")


def sync_level(seller):
    """Keep MarketSeller.verify_level (what the public badge reads) in step."""
    docs = docs_of(seller)
    lvl, lic = level_of(docs), licence_ok(docs)
    if seller.verify_level != lvl or seller.licence_verified != lic:
        seller.verify_level, seller.licence_verified = lvl, lic
        type(seller).objects.filter(pk=seller.pk).update(verify_level=lvl, licence_verified=lic)
    return lvl


def sms_ready():
    from . import otp
    return otp.sms_available()


def mask_number(canon):
    d = re.sub(r"\D", "", canon or "")[-11:]
    return (d[:3] + "•" * max(0, len(d) - 7) + d[-4:]) if len(d) >= 7 else ""


def payload(seller, lang="bn"):
    """What the SELLER sees about their own verification (never file bytes)."""
    docs = docs_of(seller)
    steps = []
    for s in STEPS:
        d = docs.get(s)
        row = {"step": s, "state": d.state if d else "none", "required": s in REQUIRED,
               "note": (d.note if d and d.state == "rejected" else ""),
               "has_files": bool(d and (d.file1 or d.file2)),
               "submitted_at": d.submitted_at.isoformat() if d else None}
        if s == "wallet" and d:
            row["provider"] = d.wallet_provider
            row["last4"] = d.wallet_last4
            row["proven"] = d.wallet_proven_at is not None
        steps.append(row)
    todo = [r["step"] for r in steps if r["state"] in ("none", "rejected")]
    nxt = next((x for x in todo if x in REQUIRED), None) or (todo[0] if todo else None)
    lvl = level_of(docs)
    biz = seller.business if seller.business_id else None
    from . import market as MK
    return {"steps": steps, "level": lvl, "verified": lvl == len(REQUIRED),
            "licence_verified": licence_ok(docs), "review_hours": REVIEW_HOURS,
            "next_step": nxt, "sms_ready": sms_ready(), "purge_days": PURGE_DAYS,
            "shop_name": (biz.shop_name if biz else "") or "",
            "area_label": MK.area_label(seller.area, lang),
            "category_label": ", ".join(MK.category_label(c, lang) for c in (seller.categories or [])),
            "seller_status": seller.status}


def _row(seller, step):
    D = _m().MarketSellerDoc
    d = D.objects.filter(seller=seller, step=step).first()
    return d or D(seller=seller, step=step)


def _drop_files(d):
    for f in (d.file1, d.file2):
        if f:
            try:
                f.delete(save=False)
            except Exception:  # noqa: BLE001
                pass


# ------------------------------------------------------------------ submit
def submit_files(user, step, files, source="", now=None):
    """files: list of (bytes) for this step. -> (doc, None) | (None, reason)."""
    if step not in ("nid", "trade", "shop_photo"):
        return None, "bad_step"
    seller = seller_of(user)
    if seller is None:
        return None, "not_applied"
    need = 2 if step == "nid" else 1
    files = [f for f in files if f]
    if len(files) < need:
        return None, "need_both_sides" if step == "nid" else "no_file"
    if step == "shop_photo" and source != "camera":
        return None, "camera_only"
    mimes = []
    for raw in files[:2]:
        if len(raw) > MAX_BYTES:
            return None, "too_large"
        mime = sniff(raw)
        if not mime or (mime == "application/pdf" and step != "trade"):
            return None, "bad_file"
        mimes.append(mime)
    d = _row(seller, step)
    if d.pk and d.state == "approved":
        return None, "already_approved"
    now = now or timezone.now()
    _drop_files(d)
    d.file1 = d.file2 = ""
    d.file1.save("%s.enc" % uuid.uuid4().hex, ContentFile(seal(files[0])), save=False)
    d.mime1 = mimes[0]
    if need == 2:
        d.file2.save("%s.enc" % uuid.uuid4().hex, ContentFile(seal(files[1])), save=False)
        d.mime2 = mimes[1]
    else:
        d.mime2 = ""
    d.state, d.note, d.submitted_at = "submitted", "", now
    d.reviewed_at = d.reviewed_by = d.purged_at = None
    d.save()
    return d, None


def wallet_start(user, provider, number, request=None, lang="bn", now=None):
    """Save the number (sealed). With the SMS gateway: send a code -> state
    stays as is until confirmed ('code_sent'). Without: honest 'pending_sms'.
    -> (dict, None) | (None, reason[, extra])."""
    from . import otp
    seller = seller_of(user)
    if seller is None:
        return None, "not_applied"
    if provider not in PROVIDERS:
        return None, "bad_provider"
    canon = otp.normalize_bd_phone(number)
    if not canon:
        return None, "bad_number"
    d = _row(seller, "wallet")
    if d.pk and d.state == "approved":
        return None, "already_approved"
    d.wallet_provider = provider
    d.wallet_number_enc = seal(canon.encode()).decode()
    d.wallet_last4 = canon[-4:]
    d.wallet_proven_at = None
    d.note = ""
    d.submitted_at = now or timezone.now()
    d.reviewed_at = d.reviewed_by = d.purged_at = None
    if not otp.sms_available():
        d.state = "pending_sms"
        d.save()
        return {"state": "pending_sms", "last4": d.wallet_last4}, None
    try:
        out = otp.issue(canon, OTP_PURPOSE, request=request, user=user, lang=lang)
    except otp.OtpError as e:
        if e.reason == "sms_not_configured":
            d.state = "pending_sms"
            d.save()
            return {"state": "pending_sms", "last4": d.wallet_last4}, None
        return None, "otp:" + e.reason
    d.state = "pending_sms"   # until the code is typed back
    d.save()
    return {"state": "code_sent", "last4": d.wallet_last4,
            "phone_masked": out.get("phone_masked", ""),
            "resend_in": out.get("resend_in")}, None


def wallet_number(d):
    if not d.wallet_number_enc:
        return ""
    try:
        return unseal(d.wallet_number_enc.encode()).decode()
    except Exception:  # noqa: BLE001
        return ""


def wallet_confirm(user, code, now=None):
    from . import otp
    seller = seller_of(user)
    if seller is None:
        return None, "not_applied"
    d = _m().MarketSellerDoc.objects.filter(seller=seller, step="wallet").first()
    canon = wallet_number(d) if d else ""
    if not canon:
        return None, "no_number"
    if d.state == "approved":
        return None, "already_approved"
    try:
        raw = otp.verify(canon, OTP_PURPOSE, code)
    except otp.OtpError as e:
        return None, "otp:" + e.reason
    if not otp.consume_proof(raw, OTP_PURPOSE, phone=canon):
        return None, "otp:invalid_code"
    d.wallet_proven_at = now or timezone.now()
    d.state = "submitted"           # proven number -> the owner checks the name
    d.save(update_fields=["wallet_proven_at", "state"])
    return d, None


def delete_all(user):
    """The seller asks: every document and the number are deleted now. The
    badge goes with them (verification starts again)."""
    seller = seller_of(user)
    if seller is None:
        return 0
    n = 0
    for d in _m().MarketSellerDoc.objects.filter(seller=seller):
        d.delete()          # post_delete removes the files
        n += 1
    sync_level(seller)
    return n


# ------------------------------------------------------------------ owner
def review(owner, doc_id, decision, note=""):
    if decision not in ("approved", "rejected"):
        return None, "bad_decision"
    d = _m().MarketSellerDoc.objects.filter(pk=doc_id).select_related("seller").first()
    if d is None or d.step not in STEPS:
        return None, "not_found"
    if d.purged_at is not None and decision == "approved" and d.state != "approved":
        return None, "purged"
    if decision == "approved":
        if d.step == "wallet" and d.wallet_proven_at is None:
            return None, "wallet_not_proven"    # needs the SMS code, never faked
        if d.step != "wallet" and not d.file1:
            return None, "no_file"
    d.state = decision
    d.note = (note or "")[:300]
    d.reviewed_at = timezone.now()
    d.reviewed_by = owner
    d.save(update_fields=["state", "note", "reviewed_at", "reviewed_by"])
    lvl = sync_level(d.seller)
    try:
        from . import push
        u = d.seller.user
        if decision == "rejected":
            push.push_to_user(u, "market", "যাচাইয়ের একটি ধাপ আবার দিন",
                              "Please redo one verification step",
                              (note or "কারণ দেখতে Market খুলুন।")[:140],
                              (note or "Open Market to see why.")[:140],
                              data={"route": "market", "tab": "sell"})
        elif lvl == len(REQUIRED) and d.step in REQUIRED:
            push.push_to_user(u, "market", "আপনি এখন যাচাই করা বিক্রেতা",
                              "You are now a verified seller",
                              "ক্রেতারা আপনার অফারে 'যাচাই করা বিক্রেতা' দেখবেন।",
                              "Buyers will see 'Verified seller' on your offers.",
                              data={"route": "market", "tab": "sell"})
    except Exception:  # noqa: BLE001
        pass
    return d, None


def file_bytes(d, n):
    f = d.file1 if n == 1 else d.file2
    mime = d.mime1 if n == 1 else d.mime2
    if not f:
        return None, ""
    try:
        with f.open("rb") as fh:
            return unseal(fh.read()), mime or "application/octet-stream"
    except Exception:  # noqa: BLE001
        return None, ""


def purge_due(now=None, limit=200):
    """Files + number of documents reviewed more than 90 days ago are deleted
    (the review result stays, so the badge does not change)."""
    now = now or timezone.now()
    D = _m().MarketSellerDoc
    n = 0
    for d in D.objects.filter(purged_at__isnull=True, reviewed_at__isnull=False,
                              reviewed_at__lt=now - timedelta(days=PURGE_DAYS))[:limit]:
        _drop_files(d)
        d.file1 = d.file2 = ""
        d.wallet_number_enc = ""
        d.purged_at = now
        d.save(update_fields=["file1", "file2", "wallet_number_enc", "purged_at"])
        n += 1
    return n


def _on_delete(sender, instance, **kw):
    _drop_files(instance)


def connect():
    from django.db.models.signals import post_delete
    post_delete.connect(_on_delete, sender=_m().MarketSellerDoc,
                        dispatch_uid="mkt_seller_doc_files")

"""amarket (3 Nov): Owner Admin -> Market. Two jobs:
1. Seller applications — v1 verification = an existing Business account +
   the OWNER's manual approve here (no documents collected; the document
   rules are an owner decision). Approve / suspend / reject / back to
   pending; suspending withdraws the seller's open offers at once.
2. Market reports — needs, offers and sellers people reported
   (ModerationItem kinds mkt_need / mkt_bid / mkt_seller). Remove hides the
   need / offer (or suspends the seller); Restore makes it visible again.
Every action is audited (OwnerAudit + ModerationAudit)."""
from django.http import Http404
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from . import security as S
from .base import done, owner_view, page

KINDS = ("mkt_need", "mkt_bid", "mkt_seller")


def _label(it):
    from core.models import MarketBid, MarketNeed, User
    tid = int(it.target_id) if str(it.target_id).isdigit() else 0
    if it.target_kind == "mkt_need":
        n = MarketNeed.objects.filter(pk=tid).first()
        return ("%s — %s" % (n.title, (n.description or "")[:120])) if n else "—"
    if it.target_kind == "mkt_bid":
        b = MarketBid.objects.filter(pk=tid).select_related("need").first()
        return ("৳%s/unit · %s · %s" % (b.unit_price // 100, b.need.title[:60], b.notes[:100])) if b else "—"
    u = User.objects.filter(pk=tid).first()
    return ("%s (#%s)" % (u.name or "—", u.pk)) if u else "—"


@require_http_methods(["GET"])
@owner_view()
def market(request):
    from core import market as MK
    from core.models import (MarketDeal, MarketNeed, MarketSeller,
                             ModerationItem)
    st = request.GET.get("status") or "pending"
    sellers = MarketSeller.objects.select_related("user", "business")
    sellers = sellers.filter(status=st) if st in MarketSeller.STATUSES else sellers
    rows = list(sellers.order_by("-applied_at")[:200])
    for s in rows:
        s.area_label = MK.area_label(s.area, getattr(request, "owner_lang", "bn"))
        s.cat_labels = ", ".join(MK.category_label(c, getattr(request, "owner_lang", "bn"))
                                 for c in (s.categories or []))
    reports = list(ModerationItem.objects.filter(target_kind__in=KINDS)
                   .exclude(queue_state="resolved")
                   .order_by("-severe", "-report_count", "-opened_at")[:100])
    for r in reports:
        r.label = _label(r)
    stats = {
        "pending": MarketSeller.objects.filter(status="pending").count(),
        "approved": MarketSeller.objects.filter(status="approved").count(),
        "open_needs": MarketNeed.objects.filter(status="open").count(),
        "deals": MarketDeal.objects.count(),
        "delivered": MarketDeal.objects.filter(status="delivered").count(),
    }
    # mock08-20: seller verification queue (documents decrypted only when
    # the owner opens one; wallet steps without the SMS proof can't be approved)
    from core import market_verify as MV
    from core.models import MarketSellerDoc
    docs = list(MarketSellerDoc.objects.filter(state__in=("submitted", "pending_sms"),
                                               purged_at__isnull=True)
                .select_related("seller", "seller__user", "seller__business")
                .order_by("submitted_at")[:100])
    now = timezone.now()
    for d in docs:
        # owner 24 Dec: decide within 48 hours — waiting time, overdue marked
        d.wait_h = max(0, int((now - d.submitted_at).total_seconds() // 3600)) if d.submitted_at else 0
        d.overdue = d.state == "submitted" and d.wait_h >= MV.REVIEW_HOURS
        d.optional = d.step not in MV.REQUIRED
        d.wallet_full = MV.wallet_number(d) if d.step == "wallet" else ""
        d.can_approve = (d.wallet_proven_at is not None) if d.step == "wallet" else bool(d.file1)
        d.n_files = (1 if d.file1 else 0) + (1 if d.file2 else 0)
    stats["docs"] = len(docs)
    stats["docs_overdue"] = sum(1 for d in docs if d.overdue)
    return page(request, "owner/market.html",
                {"rows": rows, "st": st, "reports": reports, "stats": stats,
                 "statuses": MarketSeller.STATUSES, "docs": docs,
                 "sms_ready": MV.sms_ready(), "purge_days": MV.PURGE_DAYS,
                 "review_hours": MV.REVIEW_HOURS},
                nav="market")


@require_http_methods(["POST"])
@owner_view()
def market_doc_act(request, pk):
    """mock08-20: approve / reject ONE verification step (audited)."""
    from core import market_verify as MV
    from core.models import MarketSellerDoc
    d = MarketSellerDoc.objects.filter(pk=pk).first()
    if d is None:
        raise Http404
    decision = request.POST.get("decision")
    if decision not in ("approved", "rejected"):
        raise Http404
    before = {"state": d.state}
    doc, err = MV.review(request.owner, pk, decision, request.POST.get("note", ""))
    if err:
        return done("/owner/market", "invalid")
    S.audit(request, request.owner, "market_doc.%s" % decision,
            "market_doc:%s:%s" % (pk, d.step), before=before, after={"state": doc.state})
    return done("/owner/market")


@require_http_methods(["GET"])
@owner_view()
def market_doc_file(request, pk, n):
    """mock08-20: the owner opens one document — decrypted in memory for
    this response only (no-store), every view audited. Never a public URL."""
    from django.http import HttpResponse
    from core import market_verify as MV
    from core.models import MarketSellerDoc
    d = MarketSellerDoc.objects.filter(pk=pk).first()
    if d is None or n not in (1, 2):
        raise Http404
    data, mime = MV.file_bytes(d, n)
    if data is None:
        raise Http404
    S.audit(request, request.owner, "market_doc.view", "market_doc:%s:%s:%s" % (pk, d.step, n))
    resp = HttpResponse(data, content_type=mime)
    resp["Content-Disposition"] = "inline"
    resp["Cache-Control"] = "private, no-store"
    return resp


@require_http_methods(["POST"])
@owner_view()
def market_seller_act(request, pk):
    from core import market as MK
    from core.models import MarketSeller
    s = MarketSeller.objects.filter(pk=pk).first()
    if s is None:
        raise Http404
    decision = request.POST.get("decision")
    if decision not in MarketSeller.STATUSES:
        raise Http404
    before = {"status": s.status}
    MK.decide_seller(request.owner, pk, decision, request.POST.get("note", ""))
    S.audit(request, request.owner, "market_seller.%s" % decision,
            "market_seller:%s" % pk, before=before, after={"status": decision})
    return done("/owner/market")


@require_http_methods(["POST"])
@owner_view()
def market_report_act(request, pk):
    from core import market as MK
    from core.logic import msg_moderation as mmod
    from core.models import ModerationAudit, ModerationItem
    it = ModerationItem.objects.filter(pk=pk, target_kind__in=KINDS).first()
    if it is None:
        raise Http404
    action = request.POST.get("action")
    if action not in (mmod.A_REMOVE, mmod.A_RESTORE):
        raise Http404
    reason = (request.POST.get("reason") or "").strip()[:300] or "owner review"
    before = {"content_status": it.content_status}
    new_item, audit = mmod.apply_admin_action(
        {"id": it.id, "target_kind": it.target_kind, "target_id": it.target_id,
         "content_status": it.content_status, "legal_retention": it.legal_retention},
        action, request.owner.id, reason)
    it.content_status = new_item["content_status"]
    it.queue_state = new_item["queue_state"]
    it.decision = new_item["decision"]
    it.resolved_at = timezone.now()
    it.save(update_fields=["content_status", "queue_state", "decision", "resolved_at"])
    MK.apply_status(it.target_kind, it.target_id, it.content_status)
    ModerationAudit.objects.create(
        actor=request.owner, action=audit["action"], target_kind=audit["target_kind"],
        target_id=str(audit["target_id"]), reason=audit["reason"],
        extra={"via": "owner_admin_market"})
    S.audit(request, request.owner, "market_report.%s" % action,
            "moderation:%s" % it.pk, before=before,
            after={"content_status": it.content_status})
    return done("/owner/market")

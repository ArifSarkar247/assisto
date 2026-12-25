"""amarket — Assisto Market v1 endpoints (/api/v1/market/...). Logic lives in
core/market.py. Every route is per-user, server-checked and behind the flag
`assisto_market` (default OFF; owner / staff / allow-listed testers preview).
Errors carry {reason, detail} — `detail` is ready-to-show bn/en text."""
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from . import feature_flags as FF
from . import market as MK
from .i18n import is_play_flavour, pick, req_lang

_MSG = {
    "off": ("Assisto Market এখনো চালু হয়নি।", "Assisto Market is not open yet."),
    "not_found": ("পাওয়া যায়নি।", "Not found."),
    "bad_category": ("একটা ক্যাটাগরি বাছুন।", "Pick a category."),
    "title_required": ("কী লাগবে, অন্তত ৩ অক্ষরে লিখুন।", "Write what you need (at least 3 letters)."),
    "banned_item": ("এই জিনিস Assisto Market-এ চাওয়া বা বিক্রি করা যায় না।",
                    "This item can't be asked for or sold on Assisto Market."),
    "bad_quantity": ("পরিমাণ ঠিক নয় (১ থেকে ১,০০,০০০)।", "Quantity must be 1 to 100,000."),
    "bad_unit": ("একক বাছুন।", "Pick a unit."),
    "dhaka_only": ("এখন শুধু ঢাকার এলাকা — তালিকা থেকে এলাকা বাছুন।",
                   "Dhaka areas only for now — pick an area from the list."),
    "bad_budget": ("বাজেট ঠিক নয় (কম থেকে বেশি, টাকায়)।", "The budget is not valid (low to high, in taka)."),
    "bad_deadline": ("শেষ সময় ১ ঘণ্টা থেকে ৩০ দিনের মধ্যে দিন।", "Pick a deadline between 1 hour and 30 days."),
    "rate_limited": ("আজকের সীমা শেষ। কাল আবার চেষ্টা করুন।", "Today's limit is reached. Try again tomorrow."),
    "too_many_open": ("একসাথে ১০টির বেশি চাহিদা খোলা রাখা যায় না — পুরনো একটা বন্ধ করুন।",
                      "You can keep at most 10 needs open — close an old one."),
    "not_open": ("এটা আর খোলা নেই।", "This is no longer open."),
    "own_need": ("এটা আপনার নিজের চাহিদা।", "This is your own need."),
    "need_business": ("বিক্রেতা হতে আগে Business চালু করুন (ড্রয়ার → Business)।",
                      "Turn on Business first to become a seller (menu → Business)."),
    "not_seller": ("অফার দিতে Owner Admin-এর অনুমোদন লাগে — আবেদন অপেক্ষায় আছে।",
                   "Offers need the owner's approval — your application is waiting."),
    "not_your_category": ("এই ক্যাটাগরি আপনার বিক্রেতা-তালিকায় নেই।",
                          "This category is not in your seller list."),
    "bad_price": ("প্রতি এককের দাম টাকায় লিখুন।", "Write the price per unit in taka."),
    "bad_delivery": ("কত ঘণ্টায় ডেলিভারি দেবেন লিখুন (১–৭২০)।", "Write delivery time in hours (1–720)."),
    "bid_gone": ("এই অফার আর নেই — অন্য একটা বাছুন।", "This offer is no longer available — pick another."),
    "bad_action": ("ঠিক কাজ নয়।", "Not a valid action."),
    "bad_rating": ("১ থেকে ৫ তারা দিন।", "Give 1 to 5 stars."),
    "chat_blocked": ("চ্যাট খোলা গেল না — কেউ একজন ব্লক করেছেন।",
                     "Chat could not open — one of you has blocked the other."),
    "bad_report": ("রিপোর্ট ঠিক নয়।", "Not a valid report."),
    "own_item": ("নিজেকে রিপোর্ট করা যায় না।", "You can't report yourself."),
    # bizai (owner 4 Nov): verified sellers, bulk tiers, negotiation
    "need_business_plan": ("Market-এ বিক্রেতা হতে Business প্ল্যান লাগে (যাচাই করা বিক্রেতা)।",
                           "Selling on Market needs the Business plan (verified sellers)."),
    "advance_in_notes": ("Assisto Market-এ শুধু ক্যাশ অন ডেলিভারি — নোটে অগ্রিম টাকা চাওয়া যাবে না। \"অগ্রিম লাগবে না\" লিখতে পারেন।",
                         "Assisto Market is cash on delivery only — the note can't ask for an advance. You may write \"no advance needed\"."),
    "contact_in_need": ("চাহিদায় ফোন নম্বর লিখবেন না — অফার নেওয়ার আগে বিক্রেতারা আপনার নম্বর দেখেন না, নিলে চ্যাট খোলে।",
                        "Don't write a phone number in the need — sellers don't see your number before you accept; then a chat opens."),
    "contact_in_notes": ("নোটে ফোন নম্বর দেবেন না — ক্রেতা অফার নিলে চ্যাট খোলে, তখন কথা বলুন।",
                         "Don't put a phone number in the note — a chat opens when the buyer takes your offer."),
    "bad_bulk": ("বাল্ক দাম একক দামের চেয়ে কম আর কমপক্ষে ২টি পরিমাণ দিন।",
                 "The bulk price must be lower than the single price, from at least 2 pieces."),
    "need_budget": ("দাম কমাতে বলার আগে চাহিদায় সর্বোচ্চ বাজেট দিন।",
                    "Add your highest budget to the need before asking for a lower price."),
    # mock08-20: seller verification (core/market_verify.py)
    "not_applied": ("আগে Market-এ বিক্রেতা হিসেবে আবেদন করুন।",
                    "Apply as a Market seller first."),
    "bad_step": ("এই ধাপ নেই।", "There is no such step."),
    "no_file": ("একটি ছবি দিন।", "Add a photo."),
    "need_both_sides": ("জাতীয় পরিচয়পত্রের দুই পাশের ছবিই দিন।",
                        "Add photos of both sides of the national ID."),
    "camera_only": ("দোকানের ছবি এখনই ক্যামেরায় তুলতে হবে — গ্যালারির ছবি নেওয়া হয় না।",
                    "The shop photo must be taken now with the camera — gallery photos are not accepted."),
    "too_large": ("ফাইলটি খুব বড় (৬ MB পর্যন্ত)।", "The file is too large (up to 6 MB)."),
    "bad_file": ("শুধু ছবি (JPG, PNG) — ট্রেড লাইসেন্সে PDF-ও চলে।",
                 "Photos only (JPG, PNG) — the trade licence may also be a PDF."),
    "already_approved": ("এই ধাপ আগেই অনুমোদিত।", "This step is already approved."),
    "bad_provider": ("bKash বা Nagad বেছে নিন।", "Pick bKash or Nagad."),
    "bad_number": ("বাংলাদেশের মোবাইল নম্বর লিখুন (০১…)।", "Write a Bangladesh mobile number (01…)."),
    "no_number": ("আগে নম্বরটি দিন।", "Add the number first."),
    "otp:invalid_code": ("কোড মেলেনি — আবার দেখে লিখুন।", "The code did not match — check and try again."),
    "otp:expired": ("কোডের মেয়াদ শেষ — নতুন কোড নিন।", "The code has expired — get a new one."),
    "otp:locked": ("অনেকবার ভুল হয়েছে — কিছুক্ষণ পরে আবার চেষ্টা করুন।",
                   "Too many wrong tries — please try again later."),
    "otp:rate_limited": ("একটু পরে আবার কোড চান।", "Please ask for a code again a little later."),
    "otp:no_active_code": ("কোনো চালু কোড নেই — নতুন কোড নিন।", "No active code — get a new one."),
}

_CODE = {"off": 404, "not_found": 404, "rate_limited": 429, "too_many_open": 429,
         "not_applied": 403, "too_large": 413, "already_approved": 409,
         "otp:locked": 423, "otp:rate_limited": 429,
         "not_seller": 403, "need_business": 403, "not_your_category": 403,
         "need_business_plan": 402,
         "not_open": 409, "bid_gone": 409, "chat_blocked": 409}


def refuse(request, reason):
    bn, en = _MSG.get(reason) or (_MSG["otp:invalid_code"] if reason.startswith("otp:")
                                  else _MSG["not_found"])
    return Response({"reason": reason, "detail": pick(req_lang(request), bn, en)},
                    status=_CODE.get(reason, status.HTTP_400_BAD_REQUEST))


class _Base(APIView):
    """Flag gate for every Market route."""

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        self.lang = req_lang(request)

    def off(self, request):
        return not FF.is_on(MK.FLAG, request.user, is_play_flavour(request))

    def handle(self, request, fn):
        if self.off(request):
            return refuse(request, "off")
        return fn()


class OverviewView(_Base):
    def get(self, request):
        def go():
            s = MK.seller_row(request.user)
            return Response({
                **MK.catalogue(self.lang),
                "has_business": MK.biz_of(request.user) is not None,
                "seller": MK.seller_payload(s, self.lang),
                "needs": MK.my_needs(request.user, self.lang),
                "cod_only": True,
                # bizai: the deal fee is paid by the SELLER (never the buyer)
                "fee": 0, "seller_fee": {"single_pct": 1.5, "group_pct": 2.0,
                                         "collected_in_app": False},
            })
        return self.handle(request, go)


class NeedsView(_Base):
    def post(self, request):
        def go():
            need, err = MK.create_need(request.user, request.data)
            if err:
                return refuse(request, err)
            return Response({"need": MK.need_payload(need, request.user, self.lang)},
                            status=status.HTTP_201_CREATED)
        return self.handle(request, go)


class NeedDetailView(_Base):
    def get(self, request, pk):
        def go():
            from .models import MarketBid, MarketNeed
            n = MarketNeed.objects.filter(pk=pk).first()
            if n is None:
                return refuse(request, "not_found")
            me = request.user
            mine = n.buyer_id == me.pk
            joined = n.joins.filter(user=me).exists()
            srow = MK.seller_row(me)      # speed-23-29: read once (was up to 3 times)
            seller_ok = bool(srow and srow.status == "approved") and \
                n.category in (srow.categories or [])
            if not (mine or joined):
                if MK.blocked_between(me.pk, n.buyer_id) or not MK._visible(n):
                    return refuse(request, "not_found")
                if not (seller_ok or (n.group_open and n.status == "open")):
                    return refuse(request, "not_found")
            p = MK.need_payload(n, me, self.lang, with_bids=True)
            if not (mine or joined):
                b = MarketBid.objects.filter(need=n, seller=me).first()
                p["my_bid"] = MK.bid_payload(b) if b else None
                p["can_bid"] = seller_ok and MK.bidding_open(n)
                p["km"] = MK.distance_km(srow.area, n.area) if srow else None
            return Response({"need": p})
        return self.handle(request, go)


class NeedActView(_Base):
    """POST market/needs/<pk>/<action>: cancel | accept | join | leave | bid |
    withdraw."""

    def post(self, request, pk, action):
        def go():
            d = request.data or {}
            u = request.user
            if action == "cancel":
                _, err = MK.cancel_need(u, pk)
            elif action == "accept":
                deals, err = MK.accept_bid(u, pk, MK._int(d.get("bid_id")))
                if not err:
                    return Response({"ok": True, "deals": [MK.deal_payload(x, u, self.lang)
                                                           for x in deals if x.buyer_id == u.pk]})
            elif action == "join":
                _, err = MK.join_need(u, pk, d.get("quantity"))
            elif action == "leave":
                err = MK.leave_need(u, pk)
            elif action == "bid":
                b, err = MK.place_bid(u, pk, d)
                if not err:
                    return Response({"ok": True, "bid": MK.bid_payload(b)})
            elif action == "withdraw":
                err = MK.withdraw_bid(u, pk)
            elif action == "negotiate":      # bizai: ask sellers to meet my limit
                n, err = MK.negotiate(u, pk)
                if not err:
                    return Response({"ok": True, "asked": n})
            elif action == "counter":        # bizai: seller meets the buyer's ask
                b, err = MK.accept_counter(u, pk)
                if not err:
                    return Response({"ok": True, "bid": MK.bid_payload(b)})
            else:
                err = "bad_action"
            if err:
                return refuse(request, err)
            return Response({"ok": True})
        return self.handle(request, go)


class GroupFeedView(_Base):
    def get(self, request):
        def go():
            area = str(request.query_params.get("area", "")).strip()
            return Response({"needs": MK.group_feed(request.user, area, self.lang)})
        return self.handle(request, go)


class SellView(_Base):
    def get(self, request):
        def go():
            s = MK.seller_row(request.user)
            return Response({"seller": MK.seller_payload(s, self.lang),
                             "has_business": MK.biz_of(request.user) is not None,
                             "needs": MK.seller_feed(request.user, self.lang, srow=s)})
        return self.handle(request, go)


class SellerApplyView(_Base):
    def post(self, request):
        def go():
            d = request.data or {}
            cats = d.get("categories") or []
            if not isinstance(cats, list):
                cats = []
            s, err = MK.apply_seller(request.user, str(d.get("area", "")).strip(), cats,
                                     invite=str(d.get("invite") or "")[:40])
            if err:
                return refuse(request, err)
            return Response({"seller": MK.seller_payload(s, self.lang)})
        return self.handle(request, go)


class DealsView(_Base):
    def get(self, request):
        return self.handle(request, lambda: Response(
            {"deals": MK.my_deals(request.user, self.lang)}))


class DealActView(_Base):
    def post(self, request, pk):
        def go():
            d = request.data or {}
            deal, err = MK.deal_act(request.user, pk, str(d.get("action", "")), d.get("rating"))
            if err:
                return refuse(request, err)
            return Response({"deal": MK.deal_payload(deal, request.user, self.lang)})
        return self.handle(request, go)


class DealChatView(_Base):
    """Open (or re-open) the My Circle chat with the other side of a deal."""

    def post(self, request, pk):
        def go():
            from .views_module5 import _member_dict
            edge, err = MK.deal_chat_edge(request.user, pk)
            if err:
                return refuse(request, err)
            return Response({"member": _member_dict(edge), "state": edge.state})
        return self.handle(request, go)


class ReportView(_Base):
    def post(self, request):
        def go():
            d = request.data or {}
            _, err = MK.report(request.user, str(d.get("kind", "")), d.get("id"),
                               str(d.get("category", "other")), str(d.get("note", "")))
            if err:
                return refuse(request, err)
            return Response({"ok": True})
        return self.handle(request, go)


class BlockView(_Base):
    def post(self, request):
        def go():
            d = request.data or {}
            err = MK.block(request.user, str(d.get("kind", "")), d.get("id"))
            if err:
                return refuse(request, err)
            return Response({"ok": True})
        return self.handle(request, go)


class SellerInviteView(_Base):
    """bizai: POST market/invites {n} — Assisto owner/staff makes a seller
    invite link for his community (the seller is approved on applying)."""
    def post(self, request):
        def go():
            if not request.user.is_staff:
                return refuse(request, "not_found")
            n = MK._int((request.data or {}).get("n")) or 1
            return Response({"code": MK.invite_code(n), "link": MK.invite_link(n)})
        return self.handle(request, go)


# ---- mock08-20 ---- seller verification (owner mockup 08_market_seller_verify)
class SellerVerifyView(_Base):
    """GET market/verify -> my four steps (states only, never file bytes).
    DELETE market/verify (or POST market/verify/delete) -> every document and
    the number deleted at once (the seller's right; the badge goes too)."""

    def get(self, request):
        def go():
            from . import market_verify as MV
            s = MV.seller_of(request.user)
            if s is None:
                return refuse(request, "not_applied")
            return Response(MV.payload(s, self.lang))
        return self.handle(request, go)

    def delete(self, request):
        def go():
            from . import market_verify as MV
            if MV.seller_of(request.user) is None:
                return refuse(request, "not_applied")
            n = MV.delete_all(request.user)
            return Response({"ok": True, "deleted": n,
                             **MV.payload(MV.seller_of(request.user), self.lang)})
        return self.handle(request, go)


class SellerVerifyStepView(_Base):
    """POST market/verify/<step>:
         nid         multipart file (front) + file2 (back)
         trade       multipart file (photo or PDF)
         shop_photo  multipart file + source=camera (the app opens the camera only)
         wallet      JSON {provider: bkash|nagad, number}
         wallet/confirm is its own route; delete = DELETE market/verify."""

    def post(self, request, step):
        def go():
            from . import market_verify as MV
            u = request.user
            if step == "delete":
                if MV.seller_of(u) is None:
                    return refuse(request, "not_applied")
                n = MV.delete_all(u)
                return Response({"ok": True, "deleted": n, **MV.payload(MV.seller_of(u), self.lang)})
            if step == "wallet":
                d = request.data or {}
                out, err = MV.wallet_start(u, str(d.get("provider") or ""),
                                           str(d.get("number") or ""), request=request,
                                           lang=self.lang)
                if err:
                    return refuse(request, err)
                return Response({"ok": True, **out, **MV.payload(MV.seller_of(u), self.lang)})
            if step not in ("nid", "trade", "shop_photo"):
                return refuse(request, "bad_step")
            files = []
            for k in ("file", "file2"):
                f = request.FILES.get(k)
                if f is None:
                    continue
                if f.size and f.size > MV.MAX_BYTES:
                    return refuse(request, "too_large")
                files.append(f.read(MV.MAX_BYTES + 1))
            doc, err = MV.submit_files(u, step, files,
                                       source=str(request.data.get("source") or ""))
            if err:
                return refuse(request, err)
            return Response({"ok": True, **MV.payload(doc.seller, self.lang)},
                            status=status.HTTP_201_CREATED)
        return self.handle(request, go)


class SellerVerifyWalletConfirmView(_Base):
    def post(self, request):
        def go():
            from . import market_verify as MV
            d, err = MV.wallet_confirm(request.user, str((request.data or {}).get("code") or ""))
            if err:
                return refuse(request, err)
            return Response({"ok": True, **MV.payload(d.seller, self.lang)})
        return self.handle(request, go)

"""seed_mkt_market — the E2E seed for board rows 23 (marketing engine
"প্রচার") and 24 (Assisto Market), e2e.yml group start+mktmarket, AFTER
seed_e2e. CI database only (throw-away users A/B/D/E of seed_reality).

    python manage.py seed_mkt_market --settings=assisto_backend.settings_e2eproof --out x.json

Marketing (A = Rahim Store's owner):
  * a clean start: A's questionnaire answers + plan rows are removed;
  * A on the Business plan (retention follow-ups need it) + test credits;
  * flags marketing_engine / retention_auto / business_agent allowed for A,
    retention_auto for the customers B and E (in-app follow-ups need it);
  * a Bangla product "মিনিকেট চাল ৫ কেজি" ৳৩৫০ + two sales 2.5 days ago to
    customers B (01700000002) and E (01700000006) -> the thank-you follow-up
    is due for both; E said STOP (opt-out recorded) -> E must get NOTHING.
Market:
  * mock08-20: no offer codes / seller documents left from an earlier run;
  * A and B are owner-approved grocery sellers (Business plan, own shops);
  * D (buyer) has one open need "সয়াবিন তেল ৫ লিটার" that A sees in Sell;
  * old Market rows of A/B/D/E are removed (re-runnable).
Self-check -> --out; the workflow fails before the emulator when red.
"""
import json
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

PHONES = {"a": "01700000001", "b": "01700000002", "d": "01700000004", "e": "01700000006"}


class Command(BaseCommand):
    help = "Seed the marketing engine + Assisto Market E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_mkt_market.json")

    def handle(self, *args, **opts):
        from core import ai
        from core import credits as CR
        from core import feature_flags as FF
        from core import market as MK
        from core import retention_service as RS
        from core.logic import msg_guard as MG
        from core.models import (BusinessProfile, Customer, FeatureFlag, MarketBid, MarketBlock,
                                 MarketDeal, MarketJoin, MarketNeed, MarketSeller,
                                 PaCollectionItem, Product, RetentionAutomation, RetentionSend,
                                 Sale, SaleLine)
        from core.phone import find_user

        u = {k: find_user(p) for k, p in PHONES.items()}
        a, b, d, e = u["a"], u["b"], u["d"], u["e"]
        now = timezone.now()
        FF.ensure_seeded()

        def allow(key, users):
            row = FeatureFlag.objects.filter(key=key).first()
            if row is None:
                return False
            ids = list(row.allow_user_ids or [])
            for x in users:
                if x.id not in ids:
                    ids.append(x.id)
            row.allow_user_ids = ids
            row.save(update_fields=["allow_user_ids", "updated_at"])
            return True

        flags = {
            "marketing_engine": allow("marketing_engine", [a]),
            "retention_auto": allow("retention_auto", [a, b, e]),
            "business_agent": allow("business_agent", [a]),
            "assisto_market": allow("assisto_market", [a, b, d, e]),
        }
        FF.invalidate()

        # ---- plans + credits (throw-away CI DB only)
        for x in (a, b):
            x.plan, x.plan_until = "business", now + timedelta(days=30)
            x.save(update_fields=["plan", "plan_until"])
        from core import billing
        for x in (a, b):
            # the Business plan's monthly pool lands NOW, not in the middle of
            # a flow's "charged exactly once" check
            billing.ensure_monthly_pool(x)
        a.refresh_from_db()
        if (a.ai_credits or 0) < 60:
            CR.grant(a, CR.FREE, 80, note="e2e-23-24 seed (CI DB only)")

        # ---- marketing: A's shop
        biz = BusinessProfile.objects.filter(user=a).order_by("id").first()
        if biz is None:
            biz = BusinessProfile.objects.create(user=a, shop_name="Rahim Store")
        if not (biz.shop_name or "").strip():
            biz.shop_name = "Rahim Store"
            biz.save(update_fields=["shop_name"])
        PaCollectionItem.objects.filter(user=a, collection__in=["mkt_profile", "mkt_plan"]).delete()
        RetentionSend.objects.filter(business=biz).delete()
        RetentionAutomation.objects.filter(business=biz).delete()
        rice, _ = Product.objects.get_or_create(
            user=a, business=biz, name="মিনিকেট চাল ৫ কেজি",
            defaults={"price": Decimal("350"), "stock": 40})
        Product.objects.filter(pk=rice.pk).update(price=Decimal("350"), stock=40)
        custs = {}
        for k in ("b", "e"):
            c, _ = Customer.objects.get_or_create(
                user=a, business=biz, phone_key=PHONES[k],
                defaults={"name": u[k].name, "phone": PHONES[k]})
            custs[k] = c
        Sale.objects.filter(business=biz, customer__in=list(custs.values())).delete()
        for k, c in custs.items():
            s = Sale.objects.create(user=a, business=biz, customer=c, total=70000)
            SaleLine.objects.create(sale=s, product=rice, product_name=rice.name, qty=2,
                                    unit_price=35000)
            Sale.objects.filter(pk=s.pk).update(created_at=now - timedelta(days=2, hours=12))
        MG.record_opt_out(biz.id, PHONES["e"], "in_app")

        # ---- market
        people = [a, b, d, e]
        MarketDeal.objects.filter(buyer__in=people).delete()
        MarketDeal.objects.filter(seller__in=people).delete()
        MarketJoin.objects.filter(user__in=people).delete()
        MarketNeed.objects.filter(buyer__in=people).delete()
        MarketBid.objects.filter(seller__in=people).delete()
        MarketBlock.objects.filter(user__in=people).delete()
        # mock08-20: a clean start for offer codes + seller verification
        # (instance deletes, so the encrypted files go too)
        from core.models import MarketSellerDoc, OfferCode
        for doc in MarketSellerDoc.objects.filter(seller__user__in=people):
            doc.delete()
        MarketSeller.objects.filter(user__in=people).update(verify_level=0, licence_verified=False)
        OfferCode.objects.filter(business__user__in=people).delete()
        bbiz = BusinessProfile.objects.filter(user=b).order_by("id").first() or \
            BusinessProfile.objects.create(user=b, shop_name="Karim Traders")
        for x, xb, area in ((a, biz, "mirpur"), (b, bbiz, "badda")):
            s, _ = MarketSeller.objects.get_or_create(user=x, defaults={
                "business": xb, "area": area, "categories": ["grocery"]})
            s.business, s.area, s.categories = xb, area, ["grocery"]
            s.status, s.decided_at = "approved", now
            s.rating_sum, s.rating_count = 0, 0
            s.save()
        dneed, err = MK.create_need(d, {"category": "grocery", "title": "সয়াবিন তেল ৫ লিটার",
                                        "description": "বোতল, ভালো ব্র্যান্ড", "quantity": 3,
                                        "unit": "litre" if "litre" in MK.UNITS else "piece",
                                        "area": "badda", "deadline_hours": 48})

        a.refresh_from_db()
        checks = [
            ("flags allowed", all(flags.values())),
            ("marketing_engine on for A", FF.is_on("marketing_engine", a, False)),
            ("retention on for A, B, E", all(RS.flag_on(x) for x in (a, b, e))),
            ("A may run follow-ups (plan)", RS.plan_ok(a)),
            ("E opted out at A's shop", PHONES["e"] in MG.opted_out_keys(biz.id)),
            ("B not opted out", PHONES["b"] not in MG.opted_out_keys(biz.id)),
            ("market on for A, B, D, E", all(FF.is_on(MK.FLAG, x, False) for x in people)),
            ("A + B approved sellers", MK.is_approved(a) and MK.is_approved(b)),
            ("D's need open", dneed is not None and err is None),
            ("AI router available (CI fake)", bool(ai.available())),
            ("A has test credits", (a.ai_credits or 0) >= 20),
        ]
        failed = [n for n, ok in checks if not ok]
        out = {"checks": [{"name": n, "ok": bool(ok)} for n, ok in checks],
               "failed_critical": failed, "credits": a.ai_credits, "business_id": biz.id,
               "d_need": getattr(dneed, "pk", None), "err": err}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=str, ensure_ascii=False)
        self.stdout.write(json.dumps(out, default=str, ensure_ascii=False))

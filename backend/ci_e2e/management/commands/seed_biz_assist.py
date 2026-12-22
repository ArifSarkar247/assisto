"""seed_biz_assist — the E2E seed for P2 #8, the business assistant (board
rows 14 AI sales replies, 15 CRM, 25 COD confirmation, 26 booking bot),
e2e.yml group start+bizasst, AFTER seed_e2e. CI database only (throw-away
user A of seed_reality).

    python manage.py seed_biz_assist --settings=assisto_backend.settings_e2eproof --out x.json

Real Facebook Pages need Meta App Review (owner item), so the shop's
Messenger channel here is a TEST-MODE channel: the real webhook view, the
real signature check (HMAC-SHA256 with the channel's own CI-only test key,
the same scheme Meta uses), the real agent / COD / booking code — only the
Graph send is recorded instead of sent, and the AI words come from
ci_e2e/fakes.py (fake_sales_reply: OFFER-CI = the model invents a 5 %
discount, LOWCONF-CI = an unsure draft).

A's shop ("Rahim Store"):
  * A on the Business plan; flags business_agent + booking_bot for A;
  * AI sales agent ON, starter plan (fresh month, 0 replies used);
  * products: "সুতি পাঞ্জাবি" ৳1200 stock 10, "চেক লুঙ্গি" ৳450 stock 0;
    delivery ৳60 inside Dhaka / ৳120 outside;
  * Messenger test channel CI-PAGE-BIZASST (+ its CI test key);
  * a customer chat (PSID CI-PSID-COD, Bangla, written just now) with a
    PHOTO DRAFT order: 2 × পাঞ্জাবি, status new, stock untouched;
  * booking page ON, chat bot ON, 1 seat, every day 10:00-12:00 Dhaka,
    one service "চুল কাটা" (30 min);
  * old chats / orders / bookings of this seed are removed (re-runnable).
Self-check -> --out; the workflow fails before the emulator when red.
"""
import json
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

PHONE_A = "01700000001"
PAGE_ID = "CI-PAGE-BIZASST"
# CI-only HMAC key of the TEST-MODE channel (never a Meta app secret; the
# integration_test flow signs its webhooks with the same constant)
TEST_KEY = "ci-bizasst-webhook-key-throwaway"
PSID_COD = "CI-PSID-COD"


class Command(BaseCommand):
    help = "Seed the business assistant E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_biz_assist.json")

    def handle(self, *args, **opts):
        from core import billing
        from core import bizagent_service as S
        from core import booking_service as BKS
        from core import feature_flags as FF
        from core.models import (Booking, BookingService, BusinessProfile, ChatThread,
                                 FeatureFlag, Message, Order, OwnerPolicy, Product,
                                 SellerChannel)
        from core.phone import find_user

        a = find_user(PHONE_A)
        now = timezone.now()
        FF.ensure_seeded()

        def allow(key):
            row = FeatureFlag.objects.filter(key=key).first()
            if row is None:
                return False
            ids = list(row.allow_user_ids or [])
            if a.id not in ids:
                ids.append(a.id)
            row.allow_user_ids = ids
            row.save(update_fields=["allow_user_ids", "updated_at"])
            return True

        flags = {"business_agent": allow("business_agent"), "booking_bot": allow(BKS.FLAG)}
        FF.invalidate()
        a.plan, a.plan_until = "business", now + timedelta(days=30)
        a.save(update_fields=["plan", "plan_until"])
        billing.ensure_monthly_pool(a)

        biz = BusinessProfile.objects.filter(user=a).order_by("id").first()
        if biz is None:
            biz = BusinessProfile.objects.create(user=a, shop_name="Rahim Store")
        if not (biz.shop_name or "").strip():
            biz.shop_name = "Rahim Store"
            biz.save(update_fields=["shop_name"])

        # ---- clean re-run
        old = SellerChannel.objects.filter(external_id=PAGE_ID)
        ChatThread.objects.filter(seller_channel__in=old).delete()
        Order.objects.filter(business=biz, channel="messenger", via_agent=True).delete()
        Booking.objects.filter(business=biz).delete()

        def product(name, price, stock):
            p, _ = Product.objects.get_or_create(user=a, business=biz, name=name,
                                                 defaults={"price": Decimal(price), "stock": stock})
            Product.objects.filter(pk=p.pk).update(price=Decimal(price), stock=stock,
                                                   min_price=Decimal(price))
            return p
        panjabi = product("সুতি পাঞ্জাবি", 1200, 10)
        product("চেক লুঙ্গি", 450, 0)
        pol = OwnerPolicy.objects.filter(business=biz).first() or \
            OwnerPolicy.objects.create(user=a, business=biz)
        pol.delivery_inside, pol.delivery_outside = Decimal("60"), Decimal("120")
        pol.save()

        ag = S.agent_for(biz)
        ag.ai_enabled = True
        ag.plan = "starter"
        ag.period_start, ag.period_end = now, now + timedelta(days=30)
        ag.replies_used = 0
        ag.approve_all = False
        ag.save()

        ch, _ = SellerChannel.objects.get_or_create(kind="messenger", external_id=PAGE_ID,
                                                    defaults={"business": biz})
        ch.business = biz
        ch.test_mode = True
        ch.enabled = True
        ch.status = "connected"
        ch.display_name = "Rahim Store (CI test page)"
        ch.test_secret_enc = S.enc({"secret": TEST_KEY})
        ch.connected_at = now
        ch.save()

        # ---- a Bangla chat with a photo DRAFT order (stock untouched)
        t = S.thread_for(ch, PSID_COD, "ক্রেতা কবির")
        t.lang = "bn"
        t.last_inbound_at = t.last_message_at = now
        t.save(update_fields=["lang", "last_inbound_at", "last_message_at"])
        Message.objects.create(thread=t, direction="in", text="এই পাঞ্জাবিটা ২টা চাই",
                               status="received", kind="text")
        o = Order.objects.create(
            user=a, business=biz, thread=t, customer_name="ক্রেতা কবির",
            customer_phone="01711000222", address="বাড়ি ১২, মিরপুর ১০, ঢাকা", status="new",
            payment="cod", channel="messenger", via_agent=True, total=Decimal("2400"),
            items=[{"product_id": panjabi.pk, "name": panjabi.name, "qty": 2, "price": "1200",
                    "variant": "", "source": "image"}])

        # ---- booking: 1 seat, every day 10:00-12:00 Dhaka, one service
        page = BKS.page_for(biz)
        page.enabled, page.chat_bot, page.auto_confirm = True, True, True
        page.capacity, page.min_notice_min = 1, 0
        page.weekly_hours = {str(d): [["10:00", "12:00"]] for d in range(7)}
        page.days_off = []
        page.save()
        BookingService.objects.filter(business=biz).update(active=False)
        svc, _ = BookingService.objects.get_or_create(business=biz, name="চুল কাটা",
                                                      defaults={"duration_min": 30})
        BookingService.objects.filter(pk=svc.pk).update(active=True, duration_min=30,
                                                        buffer_min=0)

        checks = {
            "flags": all(flags.values()),
            "agent_on": S.agent_for(biz).ai_enabled,
            "channel_live": S.find_channel("messenger", PAGE_ID) is not None,
            "test_key": S.channel_test_secret(ch) == TEST_KEY,
            "draft_order": Order.objects.filter(pk=o.pk, status="new").exists(),
            "stock_10": Product.objects.get(pk=panjabi.pk).stock == 10,
            "booking_on": BKS.page_for(biz, create=False).enabled,
        }
        failed = [k for k, v in checks.items() if not v]
        out = {"failed_critical": failed, "checks": checks, "business_id": biz.pk,
               "page_id": PAGE_ID, "cod_thread_id": t.pk, "cod_order_id": o.pk,
               "panjabi_id": panjabi.pk, "service_id": svc.pk}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
        self.stdout.write(json.dumps(out, ensure_ascii=False))

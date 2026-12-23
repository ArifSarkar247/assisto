"""seed_crm_sec — the E2E seed for board rows 15 (CRM + CRM automation) and
17 (Personal secretary), e2e.yml group start+crmsec, AFTER seed_e2e. CI
database only (throw-away users A, B, E of seed_reality).

    python manage.py seed_crm_sec --settings=assisto_backend.settings_e2eproof --out x.json

A's shop ("Rahim Store", Business plan):
  * flags for A: business_agent, retention_auto, booking_bot, marketing_engine,
    ps_secretary (+ retention_auto for B and E, so a skipped send is never
    "recipient not enabled" — only STOP or "not on Assisto");
  * win-back 30-60 days (two purchases each, last one ~40 days ago):
      - "রহিমা বেগম"  = B's phone 01700000002 (an Assisto user, language bn)
      - "করিম মিয়া"   = 01811000301 (NOT on Assisto)
      - "সালমা খাতুন" = E's phone 01700000006 (an Assisto user) who said STOP
    -> the ladder's honest reach for wb30 is "1 of 2" (the STOP is not counted);
  * khata: "Selim (khata)" owes ৳১,০০০ since 15 days, "করিম মিয়া" ৳৫০০ since 3
    days -> the daily summary's "who to chase" rows;
  * booking page ON: one service "চুল কাটা" 30 min, capacity 3, every day
    08:00-22:00 Dhaka, no notice, SMS reminders off (the flow books by phone);
  * customer chats: 6 messages at 15:10 Dhaka on 6 days + 2 at 10:00 -> the
    shop's best posting hour from REAL chats is 3 pm (বিকেল ৩টা);
  * nothing of A's old CRM-automation / booking rows (re-runnable).
Self-check -> --out; the workflow fails before the emulator when red.
"""
import json
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

PHONES = {"a": "01700000001", "b": "01700000002", "e": "01700000006"}
KARIM = "01811000301"
SELIM_KHATA = "01700000021"   # seed_reality's khata customer "Selim (khata)"


class Command(BaseCommand):
    help = "Seed the CRM + Personal Secretary E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_crm_sec.json")

    def handle(self, *args, **opts):
        from core import billing
        from core import bizai_crm as C
        from core import booking_service as BKS
        from core import feature_flags as FF
        from core import retention_service as RS
        from core.logic import msg_guard as MG
        from core.models import (BizOptOut, Booking, BookingService, BusinessProfile, ChatThread,
                                 Customer, FeatureFlag, KhataEntry, KhataParty, Message, Product,
                                 RetentionAutomation, RetentionSend, Sale, SaleLine)
        from core.phone import find_user

        u = {k: find_user(p) for k, p in PHONES.items()}
        a, b, e = u["a"], u["b"], u["e"]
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
            "business_agent": allow("business_agent", [a]),
            "retention_auto": allow("retention_auto", [a, b, e]),
            "booking_bot": allow(BKS.FLAG, [a]),
            "marketing_engine": allow("marketing_engine", [a]),
            "ps_secretary": allow("ps_secretary", [a]),
        }
        FF.invalidate()
        a.plan, a.plan_until = "business", now + timedelta(days=30)
        a.save(update_fields=["plan", "plan_until"])
        billing.ensure_monthly_pool(a)
        b.language = "bn"            # B reads the owner's BANGLA words
        b.save(update_fields=["language"])

        biz = BusinessProfile.objects.filter(user=a).order_by("id").first()
        if biz is None:
            biz = BusinessProfile.objects.create(user=a, shop_name="Rahim Store")
        if not (biz.shop_name or "").strip():
            biz.shop_name = "Rahim Store"
            biz.save(update_fields=["shop_name"])

        # ---- clean re-run
        RetentionSend.objects.filter(business=biz).delete()
        RetentionAutomation.objects.filter(business=biz).delete()
        BizOptOut.objects.filter(business=biz).delete()
        Booking.objects.filter(business=biz).delete()

        # ---- win-back customers: two purchases each, the last ~40 days ago
        cloth, _ = Product.objects.get_or_create(
            user=a, business=biz, name="সুতি থ্রি-পিস", defaults={"price": 1500, "stock": 20})
        wb = (("b", "রহিমা বেগম", PHONES["b"], 40), ("k", "করিম মিয়া", KARIM, 42),
              ("e", "সালমা খাতুন", PHONES["e"], 41))
        custs = {}
        for k, name, phone, days in wb:
            c, _ = Customer.objects.get_or_create(user=a, business=biz, phone_key=phone,
                                                  defaults={"name": name, "phone": phone})
            Customer.objects.filter(pk=c.pk).update(name=name, phone=phone)
            custs[k] = c
            Sale.objects.filter(business=biz, customer=c).delete()
            for ago in (days, days + 12):
                s = Sale.objects.create(user=a, business=biz, customer=c, total=150000,
                                        subtotal=150000, paid=150000)
                SaleLine.objects.create(sale=s, product=cloth, product_name=cloth.name, qty=1,
                                        unit_price=150000)
                Sale.objects.filter(pk=s.pk).update(created_at=now - timedelta(days=ago))
        MG.record_opt_out(biz.id, PHONES["e"], "sms_link")

        # ---- khata: who to chase tomorrow
        selim = KhataParty.objects.filter(business=biz, book="customer", phone=SELIM_KHATA).first()
        if selim is None:
            selim = KhataParty.objects.create(business=biz, book="customer", name="Selim (khata)",
                                              phone=SELIM_KHATA)
        karim_k, _ = KhataParty.objects.get_or_create(business=biz, book="customer", phone=KARIM,
                                                      defaults={"name": "করিম মিয়া"})
        KhataEntry.objects.filter(party__in=[selim, karim_k]).delete()
        KhataEntry.objects.create(party=selim, direction="gave", amount_poisha=100000,
                                  note="চাল ও ডাল", at=now - timedelta(days=15))
        KhataEntry.objects.create(party=karim_k, direction="gave", amount_poisha=50000,
                                  note="থ্রি-পিস", at=now - timedelta(days=3))

        # ---- booking page (the flow books by phone on the owner's side)
        page = BKS.page_for(biz)
        page.enabled, page.chat_bot, page.auto_confirm = True, False, True
        page.capacity, page.min_notice_min, page.step_min = 3, 0, 30
        page.weekly_hours = {str(d): [["08:00", "22:00"]] for d in range(7)}
        page.days_off, page.sms_reminders = [], False
        page.save()
        BookingService.objects.filter(business=biz).update(active=False)
        svc, _ = BookingService.objects.get_or_create(business=biz, name="চুল কাটা",
                                                      defaults={"duration_min": 30})
        BookingService.objects.filter(pk=svc.pk).update(active=True, duration_min=30,
                                                        buffer_min=0, staff_ids=[])

        # ---- customer chats -> the best posting hour (bizai_prochar.best_hours)
        from datetime import datetime as _dt, timezone as _tz
        ChatThread.objects.filter(business=biz, customer_name="CI প্রচার চ্যাট").delete()
        t = ChatThread.objects.create(user=a, business=biz, customer_phone="01811000309",
                                      customer_name="CI প্রচার চ্যাট", lang="bn")
        dhaka = _tz(timedelta(hours=6))
        today = now.astimezone(dhaka).date()
        stamps = [(d, 15, 10) for d in range(1, 7)] + [(2, 10, 0), (4, 10, 0)]
        for d, h, mi in stamps:
            day = today - timedelta(days=d)
            at = _dt(day.year, day.month, day.day, h, mi, tzinfo=dhaka)
            m = Message.objects.create(thread=t, direction="in", text="দাম কত?", status="received")
            Message.objects.filter(pk=m.pk).update(created_at=at)
        from core import bizai_prochar as BP
        best = BP.best_hours(biz)

        lad = {s["stage"]: s for s in C.ladder(biz, "bn")["stages"]}
        a.refresh_from_db()
        checks = {
            "flags": all(flags.values()),
            "retention on for A, B, E": all(RS.flag_on(x) for x in (a, b, e)),
            "A may switch the ladder on (plan)": RS.plan_ok(a),
            "E said STOP": PHONES["e"] in MG.opted_out_keys(biz.id),
            "wb30 audience 2 (STOP not counted)": lad["wb30"]["audience"] == 2,
            "wb30 on Assisto 1 of 2": lad["wb30"]["on_assisto"] == 1,
            "booking page on": BKS.page_for(biz, create=False).enabled,
            "best posting hour 15 from the chats": bool(best) and best[0] == 15,
        }
        failed = [k for k, v in checks.items() if not v]
        out = {"failed_critical": failed, "checks": checks, "business_id": biz.pk,
               "service_id": svc.pk, "selim_party": selim.pk, "karim_party": karim_k.pk,
               "wb30": {k: lad["wb30"].get(k) for k in ("audience", "on_assisto")},
               "best_hours": best}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
        self.stdout.write(json.dumps(out, ensure_ascii=False, default=str))

"""speed-23-29 — characterization of the main GET endpoints of board rows
23 (Prochar marketing engine), 24 (Assisto Market), 25 (COD confirmation),
26 (booking bot), 27 (Job Hunter) and 29 (mock interview).

A speed change must not change ONE byte of what these endpoints return. For
seeded data (made-up people only, no real user data) on a frozen clock this
test snapshots, per endpoint:

  * the raw response bytes of the first GET and of a second GET;
  * the SQL count of the second (steady-state) GET — asserted as a ceiling
    (assertLessEqual) so it can only go down;
  * the number of INSERT/UPDATE/DELETE statements of the second GET.

Goldens: core/test_goldens/speed2329/snapshots.json. They were recorded by
CI on the UNCHANGED code (commit 1 of ci/speed-23-29): when a scenario has
no golden yet, the test prints it as one `SPEED2329-GOLDEN <name> <b64>`
line (zlib + base64 JSON) and passes; the lines were copied into the file.
"""
import base64
import json
import time
import zlib
from datetime import datetime, timedelta, timezone as dt_tz
from decimal import Decimal
from pathlib import Path
from unittest import mock

from django.core.cache import cache
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from core import feature_flags as FF
from core.models import (BizOptOut, Booking, BookingContact, BookingService, BookingStaff,
                         BusinessProfile, ChatThread, FeatureFlag, MarketBid, MarketDeal,
                         MarketJoin, MarketNeed, MarketSeller, Message, Order,
                         PaCollectionItem, PhoneVerification, SellerChannel, User)

GOLDEN = Path(__file__).resolve().parent / "test_goldens" / "speed2329" / "snapshots.json"
T0 = datetime(2026, 12, 22, 4, 0, 0, tzinfo=dt_tz.utc)      # 10:00 Dhaka

# steady-state (second GET) SQL count per endpoint, before speed-23-29
# (the unchanged code; CI run 51351947081)
QUERIES_BEFORE = {
    "booking_biz": 15,
    "booking_biz_past": 39,
    "booking_biz_slots": 5,
    "booking_biz_today_en": 12,
    "booking_biz_upcoming": 62,
    "booking_mine": 10,
    "booking_public": 4,
    "booking_public_days": 31,
    "booking_public_days_staff": 31,
    "booking_public_slots": 5,
    "career_search_cold": 3,
    "career_status": 4,
    "cod_order": 5,
    "cod_order_new": 5,
    "cod_thread": 22,
    "interview_role": 0,
    "interview_roles": 0,
    "market_deals_buyer": 9,
    "market_deals_seller": 9,
    "market_group": 21,
    "market_group_joiner": 33,
    "market_need_buyer": 11,
    "market_need_joiner": 13,
    "market_need_seller": 11,
    "market_overview_buyer": 27,
    "market_overview_seller_en": 4,
    "market_sell": 50,
    "prochar_mkt": 7,
    "prochar_mkt_en": 7,
    "prochar_weekly": 23,
}
# ceilings after speed-23-29 (the count may only go down)
QUERIES = {
    "booking_biz": 8,
    "booking_biz_past": 5,
    "booking_biz_slots": 5,
    "booking_biz_today_en": 5,
    "booking_biz_upcoming": 5,
    "booking_mine": 3,
    "booking_public": 4,
    "booking_public_days": 5,
    "booking_public_days_staff": 5,
    "booking_public_slots": 5,
    "career_search_cold": 3,
    "career_status": 4,
    "cod_order": 5,
    "cod_order_new": 5,
    "cod_thread": 15,
    "interview_role": 0,
    "interview_roles": 0,
    "market_deals_buyer": 2,
    "market_deals_seller": 2,
    "market_group": 4,
    "market_group_joiner": 4,
    "market_need_buyer": 9,
    "market_need_joiner": 9,
    "market_need_seller": 9,
    "market_overview_buyer": 5,
    "market_overview_seller_en": 4,
    "market_sell": 8,
    "prochar_mkt": 7,
    "prochar_mkt_en": 7,
    "prochar_weekly": 18,
}
# the only steady-state GET that writes: the owner opening a chat = read mark
STEADY_WRITES = {"cod_thread": 1}


def _gold():
    try:
        return json.loads(GOLDEN.read_text())
    except (OSError, ValueError):
        return {}


class _Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


def _flag(key, on=True):
    FF.ensure_seeded()
    FeatureFlag.objects.filter(key=key).update(enabled_all=on, enabled_play=on)
    FF.invalidate()


class _Snap(TestCase):
    def setUp(self):
        self.clock = _Clock(T0 - timedelta(days=2))
        p = mock.patch("django.utils.timezone.now", side_effect=lambda: self.clock())
        p.start()
        self.addCleanup(p.stop)
        for target in ("core.push.push_to_user", "core.push.safe_push"):
            q = mock.patch(target, return_value=1)
            q.start()
            self.addCleanup(q.stop)
        self.addCleanup(FF.invalidate)
        cache.clear()
        self.n = 0

    def tick(self, minutes=1):
        self.clock.t = self.clock.t + timedelta(minutes=minutes)

    def user(self, name, plan="", **kw):
        self.n += 1
        u = User.objects.create_user(name=name, phone="0171800%04d" % self.n, password="x", **kw)
        if plan:
            u.plan = plan
            u.plan_until = T0 + timedelta(days=60)
            u.save(update_fields=["plan", "plan_until"])
        return u

    def client_for(self, u):
        c = APIClient()
        if u is not None:
            c.force_authenticate(u)
        return c

    def snap(self, name, client, url, lang="bn", before=None):
        """GET `url` twice; compare (or record) bytes, assert the SQL ceiling."""
        hdr = {"HTTP_ACCEPT_LANGUAGE": lang}
        if before:
            before()
        r1 = client.get(url, **hdr)
        if before:
            before()
        with CaptureQueriesContext(connection) as q:
            t = time.perf_counter()
            r2 = client.get(url, **hdr)
            ms = (time.perf_counter() - t) * 1000
        writes = sum(1 for x in q.captured_queries
                     if x["sql"].split(" ", 1)[0] in ("INSERT", "UPDATE", "DELETE"))
        out = {"status": [r1.status_code, r2.status_code],
               "first": r1.content.decode(), "second": r2.content.decode()}
        n = len(q.captured_queries)
        print("\nSPEED2329-QUERIES %s %s" % (name, json.dumps(
            {"queries": n, "writes": writes, "ms": round(ms, 1), "bytes": len(r2.content)})))
        # the statements themselves (truncated), for reading the CI log
        sql = base64.b64encode(zlib.compress("\n".join(
            x["sql"][:160] for x in q.captured_queries).encode(), 9)).decode()
        print("\nSPEED2329-SQL %s %s" % (name, sql))
        gold = _gold().get(name)
        if gold is None:
            blob = base64.b64encode(zlib.compress(json.dumps(out, ensure_ascii=False)
                                                  .encode(), 9)).decode()
            print("\nSPEED2329-GOLDEN %s %s" % (name, blob))
        else:
            self.assertEqual(out["status"], gold["status"], name)
            self.assertEqual(out["first"], gold["first"], "%s first GET bytes changed" % name)
            self.assertEqual(out["second"], gold["second"], "%s second GET bytes changed" % name)
        self.assertIn(r2.status_code, (200,), "%s %s" % (name, r2.content[:300]))
        if name in QUERIES:
            self.assertLessEqual(n, QUERIES[name], name)
        # a steady-state GET writes nothing (opening a chat marks it read)
        self.assertLessEqual(writes, STEADY_WRITES.get(name, 0), name)
        return r2


# ===================================================================== row 24 Market
class MarketSpeedTests(_Snap):
    def setUp(self):
        super().setUp()
        from core import market as MK
        _flag(MK.FLAG)
        self.buyer = self.user("Buyer Rahim")
        self.joiner = self.user("Joiner Karim")
        self.other = self.user("Other Buyer")
        self.sellers = []
        for i, (shop, area) in enumerate((("Rahim Store", "mirpur"), ("Karim Traders", "uttara"),
                                          ("Nodi Bazar", "dhanmondi"))):
            s = self.user("Seller %d" % i, plan="business")
            biz = BusinessProfile.objects.create(user=s, shop_name=shop)
            MarketSeller.objects.create(user=s, business=biz, area=area, categories=["grocery"],
                                        status="approved", rating_sum=9 * i, rating_count=2 * i)
            self.sellers.append(s)
        self.tick()
        self.mine = []
        for i in range(8):
            n = MarketNeed.objects.create(
                buyer=self.buyer, category="grocery", title="মিনিকেট চাল %d" % i,
                description="ভালো মানের", quantity=10 + i, unit="kg",
                area=("mirpur", "uttara", "banani")[i % 3], deadline=T0 + timedelta(hours=48 + i),
                group_open=i % 2 == 0, budget_max=200000 + i * 1000, show_budget=i % 3 == 0)
            self.mine.append(n)
            self.tick()
            for j, s in enumerate(self.sellers[: 1 + i % 3]):
                MarketBid.objects.create(need=n, seller=s, unit_price=8000 + 100 * j + i,
                                         delivery_hours=24 + j, notes="fresh" if j else "",
                                         bulk_price=7500 if j == 1 else None,
                                         bulk_min_qty=20 if j == 1 else 0)
                self.tick()
            if n.group_open:
                MarketJoin.objects.create(need=n, user=self.joiner, quantity=3 + i)
                self.tick()
        self.others = []
        for i in range(6):
            n = MarketNeed.objects.create(
                buyer=self.other, category="grocery", title="সয়াবিন তেল %d" % i,
                quantity=5 + i, unit="litre", area=("gulshan", "mirpur")[i % 2],
                deadline=T0 + timedelta(hours=30 + i), group_open=True,
                budget_max=90000, show_budget=i % 2 == 1)
            self.others.append(n)
            self.tick()
            if i % 2:
                MarketJoin.objects.create(need=n, user=self.joiner, quantity=2)
                self.tick()
            if i % 3 == 0:
                MarketBid.objects.create(need=n, seller=self.sellers[0], unit_price=15000 + i,
                                         delivery_hours=12)
                self.tick()
        for i, n in enumerate(self.mine[:4]):
            b = MarketBid.objects.filter(need=n).order_by("id").first()
            MarketDeal.objects.create(need=n, bid=b, buyer=self.buyer, seller=b.seller,
                                      quantity=n.quantity, unit_price=b.unit_price,
                                      total=b.unit_price * n.quantity,
                                      status=("confirmed", "delivered")[i % 2],
                                      rating=5 if i == 3 else None)
            self.tick()
        self.clock.t = T0

    def test_buyer_overview(self):
        self.snap("market_overview_buyer", self.client_for(self.buyer), "/api/v1/market")

    def test_seller_overview_en(self):
        self.snap("market_overview_seller_en", self.client_for(self.sellers[0]),
                  "/api/v1/market", lang="en")

    def test_group_feed(self):
        self.snap("market_group", self.client_for(self.buyer), "/api/v1/market/group?area=mirpur")

    def test_group_feed_joiner(self):
        self.snap("market_group_joiner", self.client_for(self.joiner), "/api/v1/market/group")

    def test_sell_feed(self):
        self.snap("market_sell", self.client_for(self.sellers[0]), "/api/v1/market/sell")

    def test_deals_buyer(self):
        self.snap("market_deals_buyer", self.client_for(self.buyer), "/api/v1/market/deals")

    def test_deals_seller(self):
        self.snap("market_deals_seller", self.client_for(self.sellers[0]), "/api/v1/market/deals",
                  lang="en")

    def test_need_detail_buyer(self):
        self.snap("market_need_buyer", self.client_for(self.buyer),
                  "/api/v1/market/needs/%d" % self.mine[6].pk)

    def test_need_detail_joiner(self):
        self.snap("market_need_joiner", self.client_for(self.joiner),
                  "/api/v1/market/needs/%d" % self.mine[2].pk)

    def test_need_detail_seller(self):
        self.snap("market_need_seller", self.client_for(self.sellers[1]),
                  "/api/v1/market/needs/%d" % self.mine[5].pk)


# ===================================================================== row 26 booking
ALL_WEEK = {str(d): [["09:00", "21:00"]] for d in range(7)}


class BookingSpeedTests(_Snap):
    def setUp(self):
        super().setUp()
        from core import booking_service as S
        from core.logic import booking as L
        _flag(S.FLAG)
        self.owner = self.user("Salon Owner", plan="business")
        self.biz = BusinessProfile.objects.create(user=self.owner, shop_name="Rupa Salon")
        page = S.page_for(self.biz)
        page.slug = "rupa-salon"
        page.weekly_hours = ALL_WEEK
        page.enabled = True
        page.auto_confirm = True
        page.min_notice_min = 0
        page.max_days_ahead = 13
        page.save()
        self.st = [BookingStaff.objects.create(business=self.biz, name=n) for n in ("Mina", "Lima")]
        self.svc = BookingService.objects.create(business=self.biz, name="Haircut", duration_min=30,
                                                 buffer_min=10, price_bdt=300)
        self.svc2 = BookingService.objects.create(business=self.biz, name="Facial", duration_min=60,
                                                  price_bdt=800, staff_ids=[self.st[1].pk])
        self.cust = self.user("Karim")
        PhoneVerification.objects.create(user=self.cust, phone="01810000002")
        self.tick()
        local0 = L.local(T0).date()
        phones = ["01810000002", "01710000011", "01710000012", "01710000013", "01910000014"]
        statuses = ["confirmed", "requested", "confirmed", "cancelled", "done", "confirmed"]
        for i in range(36):
            day = local0 + timedelta(days=(i % 12) - 3)
            hh = 9 + (i * 2) % 11
            start = datetime(day.year, day.month, day.day, hh, (i % 2) * 30, tzinfo=L.TZ)
            svc = self.svc if i % 3 else self.svc2
            end = start + timedelta(minutes=svc.duration_min)
            Booking.objects.create(
                business=self.biz, service=svc, service_name=svc.name,
                staff=self.st[i % 2] if i % 4 else None,
                customer_user=self.cust if i % 5 == 0 else None,
                customer_name="Customer %d" % i, customer_phone=phones[i % 5], start=start,
                end=end, block_end=end + timedelta(minutes=svc.buffer_min),
                status=statuses[i % 6], channel=("app", "web", "manual", "whatsapp_cloud")[i % 4],
                note="note %d" % i if i % 4 == 2 else "", reminders_sent=i % 3)
            self.tick()
        BookingContact.objects.create(business=self.biz, phone="01710000012", blocked=True)
        BookingContact.objects.create(business=self.biz, phone="01710000013", stop=True)
        BizOptOut.objects.create(business=self.biz, key="01910000014", source="sms_link")
        self.clock.t = T0

    def test_biz_page(self):
        self.snap("booking_biz", self.client_for(self.owner), "/api/v1/booking/biz")

    def test_biz_bookings_upcoming(self):
        self.snap("booking_biz_upcoming", self.client_for(self.owner),
                  "/api/v1/booking/biz/bookings?scope=upcoming")

    def test_biz_bookings_today_en(self):
        self.snap("booking_biz_today_en", self.client_for(self.owner),
                  "/api/v1/booking/biz/bookings?scope=today", lang="en")

    def test_biz_bookings_past(self):
        self.snap("booking_biz_past", self.client_for(self.owner),
                  "/api/v1/booking/biz/bookings?scope=past")

    def test_biz_slots(self):
        self.snap("booking_biz_slots", self.client_for(self.owner),
                  "/api/v1/booking/biz/slots?service=%d&day=2026-12-23" % self.svc.pk)

    def test_public_page(self):
        self.snap("booking_public", self.client_for(None), "/api/v1/booking/p/rupa-salon")

    def test_public_days(self):
        self.snap("booking_public_days", self.client_for(None),
                  "/api/v1/booking/p/rupa-salon/days?service=%d" % self.svc.pk)

    def test_public_days_staff_service(self):
        self.snap("booking_public_days_staff", self.client_for(self.cust),
                  "/api/v1/booking/p/rupa-salon/days?service=%d" % self.svc2.pk, lang="en")

    def test_public_slots(self):
        self.snap("booking_public_slots", self.client_for(None),
                  "/api/v1/booking/p/rupa-salon/slots?service=%d&day=2026-12-24" % self.svc.pk)

    def test_mine(self):
        self.snap("booking_mine", self.client_for(self.cust), "/api/v1/booking/mine")


# ===================================================================== row 25 COD
class CodSpeedTests(_Snap):
    def setUp(self):
        super().setUp()
        from core import bizagent_cod as COD
        from core.views_bizai import FLAG as BIZ_FLAG
        _flag(BIZ_FLAG)
        self.owner = self.user("Shop Owner", plan="business")
        self.biz = BusinessProfile.objects.create(user=self.owner, shop_name="Rupa Fashion")
        other = self.user("Other Shop", plan="business")
        obiz = BusinessProfile.objects.create(user=other, shop_name="Nodi Store")
        ch = SellerChannel.objects.create(business=self.biz, kind="whatsapp_cloud", external_id="1065400001",
                                          display_name="Rupa WA", status="connected",
                                          connected_at=T0 - timedelta(days=30))
        self.t = ChatThread.objects.create(user=self.owner, business=self.biz, seller_channel=ch,
                                           channel="whatsapp_cloud", customer_phone="8801712345678",
                                           external_user_id="8801712345678", customer_name="Rahim",
                                           last_inbound_at=self.clock(), last_message_at=self.clock())
        self.tick()
        for i in range(12):
            Message.objects.create(thread=self.t, direction="in" if i % 2 == 0 else "out",
                                   text="msg %d" % i, status="received" if i % 2 == 0 else "sent",
                                   is_ai=i % 2 == 1, reply_source="ai" if i % 2 else "")
            self.tick()
        # earlier parcels of the same number in BOTH shops (the risk counts)
        for i in range(14):
            Order.objects.create(user=self.owner if i % 2 else other,
                                 business=self.biz if i % 2 else obiz,
                                 customer_name="Rahim", customer_phone=("01712345678", "+8801712345678",
                                                                        "8801712345678")[i % 3],
                                 total=Decimal("1200.00"), status=("delivered", "returned")[i % 4 == 0])
            self.tick()
        self.orders = []
        for i in range(3):
            o = Order.objects.create(user=self.owner, business=self.biz, thread=self.t,
                                     customer_name="Rahim", customer_phone="01712345678",
                                     items=[{"name": "Lungi", "qty": 1 + i, "price": 450}],
                                     total=Decimal("450.00") * (1 + i), status="new", payment="cod",
                                     via_agent=True, channel="whatsapp")
            self.orders.append(o)
            self.tick()
        for i, o in enumerate(self.orders[:2]):
            Message.objects.create(thread=self.t, direction="out", kind=COD.KIND_ASK, status="sent",
                                   text="অর্ডার নিশ্চিত করবেন?",
                                   meta={"cod_order": o.pk, "cod_stage": ("asked", "reminded")[i],
                                         "reminded_at": None if i == 0 else self.clock().isoformat(),
                                         "reminded_ts": None if i == 0 else self.clock().timestamp()})
            self.tick()
        self.clock.t = T0

    def test_thread_detail(self):
        self.snap("cod_thread", self.client_for(self.owner), "/api/v1/bizagent/threads/%d" % self.t.pk)

    def test_order_cod(self):
        self.snap("cod_order", self.client_for(self.owner),
                  "/api/v1/bizagent/orders/%d/cod" % self.orders[1].pk, lang="en")

    def test_order_cod_new(self):
        self.snap("cod_order_new", self.client_for(self.owner),
                  "/api/v1/bizagent/orders/%d/cod" % self.orders[2].pk)


# ===================================================================== row 23 Prochar
class ProcharSpeedTests(_Snap):
    def setUp(self):
        super().setUp()
        from core import mktengine_service as MS
        from core.tests_mktengine import ANSWERS
        from core.views_bizai import FLAG as BIZ_FLAG
        _flag(MS.FLAG)
        _flag(BIZ_FLAG)
        self.owner = self.user("Rina", plan="business")
        self.biz = BusinessProfile.objects.create(user=self.owner, shop_name="Rina Store")
        MS.save_answers(self.owner, self.biz, ANSWERS)
        self.tick()
        plan, problem = MS.generate(self.owner, self.biz, "bn")
        self.assertIsNone(problem)
        self.tick()
        from core import bizai_prochar as BP
        refs = list(BP.refs_for(self.biz))[:3]
        t = ChatThread.objects.create(user=self.owner, business=self.biz, channel="whatsapp_cloud",
                                      customer_phone="8801712345670", source_ref=refs[0] if refs else "")
        for i in range(9):
            self.clock.t = T0 - timedelta(days=i % 6, hours=(i * 5) % 13)
            Message.objects.create(thread=t, direction="in", text="দাম কত %d" % i)
        for i, ref in enumerate(refs):
            self.clock.t = T0 - timedelta(days=1 + i)
            Order.objects.create(user=self.owner, business=self.biz, thread=t, customer_phone="01712345670",
                                 total=Decimal("350.00") * (i + 1), status="confirmed", source_ref=ref,
                                 via_agent=True)
        self.clock.t = T0

    def test_mkt_overview(self):
        self.snap("prochar_mkt", self.client_for(self.owner), "/api/v1/mkt")

    def test_mkt_overview_en(self):
        self.snap("prochar_mkt_en", self.client_for(self.owner), "/api/v1/mkt", lang="en")

    def test_weekly_report(self):
        self.snap("prochar_weekly", self.client_for(self.owner), "/api/v1/bizai/prochar")


# ===================================================================== rows 27 + 29 career
GH_DOC = {"jobs": [{"title": "Officer (CI) %d" % i, "absolute_url": "https://jobs.example/acme/%d" % i,
                    "location": {"name": ("Dhaka", "Chattogram")[i % 2]},
                    "updated_at": "2026-12-%02dT10:00:00Z" % (10 + i)} for i in range(6)]}
FETCH_DELAY = 0.25


def _fake_fetch(url, **kw):
    time.sleep(FETCH_DELAY)
    if "down-ci" in url:
        return {"status": 503, "body": b"", "final_url": url, "ctype": "", "hops": 0}
    doc = dict(GH_DOC)
    doc["jobs"] = [dict(j, absolute_url=j["absolute_url"] + "?b=" + url.rsplit("/", 2)[-2])
                   for j in GH_DOC["jobs"]]
    return {"status": 200, "body": json.dumps(doc).encode(), "final_url": url,
            "ctype": "application/json", "hops": 0}


class CareerSpeedTests(_Snap):
    def setUp(self):
        super().setUp()
        from core import career_service as S
        _flag(S.FLAG)
        self.u = self.user("Job Seeker")
        for i, (kind, value) in enumerate((("greenhouse", "acme-ci"), ("greenhouse", "beta-ci"),
                                           ("greenhouse", "down-ci"), ("link", "https://bdjobs.example/x"),
                                           ("greenhouse", "gamma-ci"))):
            PaCollectionItem.objects.create(user=self.u, collection="career/sources",
                                            data={"kind": kind, "value": value, "label": "Board %d" % i})
            self.tick()
        PaCollectionItem.objects.create(user=self.u, collection="career/searches",
                                        data={"q": "officer", "loc": "dhaka"})
        p = mock.patch("core.link_preview.safe_fetch", side_effect=_fake_fetch)
        p.start()
        self.addCleanup(p.stop)
        self.clock.t = T0

    def test_status(self):
        self.snap("career_status", self.client_for(self.u), "/api/v1/career/status")

    def test_job_search_cold(self):
        # every GET starts with an empty cache = the sources are really read
        r = self.snap("career_search_cold", self.client_for(self.u),
                      "/api/v1/career/jobs/search?q=officer&loc=dhaka", before=cache.clear)
        self.assertEqual(len(r.json()["sources"]), 5)   # + Careerjet "not_connected"

    def test_job_search_cold_wall_time(self):
        """4 readable sources x 0.25 s each: read one after another this is
        >= 1 s; read side by side well under that."""
        c = self.client_for(self.u)
        cache.clear()
        t = time.perf_counter()
        r = c.get("/api/v1/career/jobs/search?q=officer")
        ms = (time.perf_counter() - t) * 1000
        print("\nSPEED2329-WALL career_search_cold_4src %s" % json.dumps({"ms": round(ms, 1)}))
        self.assertEqual(r.status_code, 200)
        # one after another = 4 x 250 ms >= 1000 ms (1013 ms before speed-23-29)
        self.assertLess(ms, 900)

    def test_interview_roles(self):
        self.snap("interview_roles", self.client_for(self.u), "/api/v1/career/interview/roles?lang=bn")

    def test_interview_role(self):
        from core.logic import career_content as CC
        self.snap("interview_role", self.client_for(self.u),
                  "/api/v1/career/interview/roles/%s?lang=en" % CC.ROLES[0]["id"])

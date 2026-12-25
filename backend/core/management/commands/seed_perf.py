"""seed_perf — bulk data for the 2 GB performance run (.github/workflows/perf2gb.yml).

    python manage.py seed_perf --settings=assisto_backend.settings_ci [--out f.json]

Runs AFTER seed_reality (same demo user A = 01700000001) and adds the volumes
a busy real user has, so list screens are measured with real-sized data:
500 reminders, 300 money transactions, 500 till customers, 500 khata
(ledger) customers with one entry each, a CRM org with 500 leads, a connected
seller page with 150 AI-sales chats (3 messages each), and A allow-listed on
the default-off launch flags measured here (budget_remittance, home_watchman)
so they open instead of the "not available" page. The 200 My Circle messages are sent by the test itself (they must be
REALLY encrypted to A's key).

Same refusal rule as seed_reality: only the CI sqlite file or the CI
throw-away Postgres inside GitHub Actions — never a real database.
Idempotent: rows are tagged "[perf]" and re-created on every run.
"""
import json
import os
from datetime import date, timedelta
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

TAG = "[perf]"
N_REMINDERS = 500
N_TXNS = 300
N_CUSTOMERS = 500
N_KHATA = 500
N_LEADS = 500
N_THREADS = 150
# speed359: + child emergency audio + career tools (ON in production; perf flow sx29/sx59)
PERF_FLAGS = ("budget_remittance", "home_watchman", "child_emergency_audio", "career_plus",
              # rel-17-18: Personal Secretary's Today brief (perf flow sy17)
              "ps_secretary",
              # city-blood-best: Blood donor hub (perf flow sz46)
              "blood_donors")
N_PS_MEETINGS = 8
N_PS_FOLLOWUPS = 30
# speed-53-61: made-up Nearby emergency places around Dhaka (perf flow sz53)
N_NEARBY = 3500
# city-blood-best: made-up blood donors (perf flow sz46) — the same volume as
# the row-46 server speed test (3,000 across the country + 220 near Dhaka)
N_BLOOD_FAR, N_BLOOD_NEAR = 3000, 220

# rows-3-11: anti-theft history of user A + other protected phones (perf flow sw11)
N_AT_EVENTS = 200
N_AT_OTHERS = 300

FIRST = ["Rahim", "Karim", "Salma", "Nasrin", "Jamal", "Rupa", "Tanvir", "Mitu",
         "Arif", "Shila", "Habib", "Lima", "Sohel", "Nipa", "Babul", "Ruma"]
LAST = ["Hossain", "Ahmed", "Akter", "Islam", "Khan", "Begum", "Uddin", "Sarkar"]


def _name(i):
    return f"{FIRST[i % len(FIRST)]} {LAST[(i // len(FIRST)) % len(LAST)]} {i + 1}"


def _phone(i, base=1800000000):
    return f"0{base + i}"


def assert_ci_db():
    """Raise unless the active DB is the CI throw-away one (see module doc)."""
    db = settings.DATABASES["default"]
    engine = db["ENGINE"]
    ci_pg = (
        "postgresql" in engine
        and os.environ.get("GITHUB_ACTIONS") == "true"
        and os.environ.get("ASSISTO_CI_PG_NAME")
        and db.get("NAME") == os.environ["ASSISTO_CI_PG_NAME"]
        and db.get("HOST") in ("127.0.0.1", "localhost")
    )
    if "sqlite" not in engine and not ci_pg:
        raise CommandError("seed_perf only runs against the CI database "
                           f"(got {engine}); refusing to touch a real database.")


class Command(BaseCommand):
    help = "Bulk perf data for user A on the CI database (sqlite / CI Postgres only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default=str(Path(settings.BASE_DIR) / "ci_perf_seed.json"))
        parser.add_argument("--phone", default="01700000001")

    def handle(self, *args, **opts):
        assert_ci_db()
        from core.models import (Account, BusinessProfile, ChatThread, Customer,
                                 FeatureFlag, KhataEntry, KhataParty, Message,
                                 Reminder, SellerChannel, Transaction)
        from core.phone import find_user
        from core import feature_flags as FF

        user = find_user(opts["phone"])
        if user is None:
            raise CommandError("user A not found — run seed_reality first")
        from core.test_accounts import RealAccountRefused, refuse_real_account
        try:
            refuse_real_account(user, tool="seed_perf")   # sjp0: never the owner's account
        except RealAccountRefused as e:
            raise CommandError(str(e))
        now = timezone.now()
        out = {"user_id": user.id}

        # ---------------------------------------------------- feature flags
        FF.ensure_seeded()
        n = 0
        # only the launch features that are OFF by default and measured here
        # (allow-listing every flag changed the sign-in path on run 40540444789)
        for ff in FeatureFlag.objects.filter(key__in=PERF_FLAGS):
            ids = [i for i in (ff.allow_user_ids or []) if i != user.id] + [user.id]
            ff.allow_user_ids = ids
            ff.save(update_fields=["allow_user_ids", "updated_at"])
            n += 1
        FF.invalidate()
        out["flags_allow_listed"] = n

        # ---------------------------------------------------- reminders
        Reminder.objects.filter(user=user, title__startswith=TAG).delete()
        Reminder.objects.bulk_create([
            Reminder(user=user, title=f"{TAG} Reminder {i + 1}: pay bill / call {_name(i)}",
                     notes="perf seed", due_at=now + timedelta(hours=3 * i + 1),
                     recurrence=("none", "daily", "weekly", "monthly")[i % 4])
            for i in range(N_REMINDERS)])
        out["reminders"] = Reminder.objects.filter(user=user).count()

        # ---------------------------------------------------- PS secretary
        # rel-17-18 (perf flow sy17): today's meetings on the emulator's clock
        # (UTC wall time; two overlap) + follow-ups due -3..+3 days
        from core.models import PaCollectionItem
        old = [it.id for it in PaCollectionItem.objects.filter(
                   user=user, collection__in=["schedule", "followups"])
               if str((it.data or {}).get("title", "")).startswith(TAG)]
        PaCollectionItem.objects.filter(id__in=old).delete()
        day0 = now.replace(hour=8, minute=0, second=0, microsecond=0)
        PaCollectionItem.objects.bulk_create([
            PaCollectionItem(user=user, collection="schedule", data={
                "title": f"{TAG} Meeting {i + 1} with {_name(i)}", "kind": "meeting",
                "start": (day0 + timedelta(minutes=90 * i - (45 if i == 3 else 0)))
                .replace(tzinfo=None).isoformat(timespec="minutes"),
                "duration_min": 60, "place": ("Gulshan", "Motijheel", "")[i % 3],
                "people": [_name(i)], "status": "confirmed"})
            for i in range(N_PS_MEETINGS)] + [
            PaCollectionItem(user=user, collection="followups", data={
                "title": f"{TAG} Follow-up {i + 1}: quotation", "counterpart": _name(i + 40),
                "status": "waiting" if i % 3 else "replied", "nudge": "off",
                "due_at": (now + timedelta(hours=6 * i - 72)).isoformat().replace("+00:00", "Z")})
            for i in range(N_PS_FOLLOWUPS)])
        out["ps_items"] = PaCollectionItem.objects.filter(
            user=user, collection__in=["schedule", "followups"]).count()

        # ---------------------------------------------------- money
        acc = Account.objects.filter(user=user).first() or Account.objects.create(
            user=user, name="Cash wallet", acc_type="cash", opening_balance=5000)
        Transaction.objects.filter(user=user, note__startswith=TAG).delete()
        cats = ["food", "transport", "bills", "shopping", "health", "education"]
        Transaction.objects.bulk_create([
            Transaction(user=user, account=acc, kind="expense" if i % 7 else "income",
                        amount=50 + (i * 37) % 900, category=cats[i % len(cats)],
                        note=f"{TAG} {i + 1}", date=date.today() - timedelta(days=i % 90))
            for i in range(N_TXNS)])
        out["transactions"] = Transaction.objects.filter(user=user).count()

        # ---------------------------------------------------- business
        biz = BusinessProfile.objects.filter(user=user).first()
        if biz is None:
            biz = BusinessProfile.objects.create(user=user, shop_name="Rahim Store")
        Customer.objects.filter(user=user, notes=TAG).delete()
        Customer.objects.bulk_create([
            Customer(user=user, business=biz, name=_name(i), phone=_phone(i),
                     phone_key=f"88{_phone(i)}", area=("Mirpur", "Uttara", "Dhanmondi")[i % 3],
                     notes=TAG, vip=(i % 25 == 0))
            for i in range(N_CUSTOMERS)], ignore_conflicts=True)
        out["customers"] = Customer.objects.filter(user=user).count()

        KhataParty.objects.filter(business=biz, note=TAG).delete()
        KhataParty.objects.bulk_create([
            KhataParty(business=biz, book="customer", name=_name(i),
                       phone=_phone(i, 1900000000), area="Mirpur", note=TAG)
            for i in range(N_KHATA)])
        parties = list(KhataParty.objects.filter(business=biz, note=TAG).order_by("id"))
        KhataEntry.objects.bulk_create([
            KhataEntry(party=p, direction="gave" if i % 3 else "got",
                       amount_poisha=(100 + (i * 53) % 5000) * 100, note=f"{TAG} bill",
                       at=now - timedelta(days=i % 60))
            for i, p in enumerate(parties)])
        out["khata_parties"] = len(parties)

        # ---------------------------------------------------- CRM
        try:
            from crm.models import CrmMember, CrmOrg, Lead
            org = CrmOrg.objects.filter(owner=user, name="Perf Sales Org").first()
            if org is None:
                org = CrmOrg.objects.create(owner=user, name="Perf Sales Org",
                                            industry="retail", team_size="small")
            CrmMember.objects.get_or_create(org=org, user=user, defaults={"role": "owner"})
            Lead.objects.filter(org=org).delete()
            sts = ["new", "contacted", "demo", "proposal", "won", "lost"]
            Lead.objects.bulk_create([
                Lead(org=org, name=_name(i), company=f"Company {i + 1} Ltd",
                     industry=("rmg", "pharma", "retail", "other")[i % 4],
                     phone=_phone(i, 1700500000), status=sts[i % len(sts)],
                     score=(i * 7) % 100, priority="high" if i % 9 == 0 else "normal",
                     notes=TAG)
                for i in range(N_LEADS)])
            out["crm_org_id"] = org.id
            out["crm_leads"] = Lead.objects.filter(org=org).count()
        except Exception as e:  # CRM app missing in some branch = recorded, not fatal
            out["crm_error"] = repr(e)[:200]

        # ---------------------------------------------------- AI sales inbox
        ch, _ = SellerChannel.objects.get_or_create(
            kind="messenger", external_id="perf-page-1",
            defaults={"business": biz, "display_name": "Rahim Store (perf)",
                      "status": "connected", "test_mode": True, "connected_at": now})
        ChatThread.objects.filter(business=biz, external_user_id__startswith="perf-").delete()
        ChatThread.objects.bulk_create([
            ChatThread(user=user, business=biz, seller_channel=ch, channel="messenger",
                       external_user_id=f"perf-{i}", customer_name=_name(i),
                       customer_phone=_phone(i, 1600000000), lang="bn",
                       last_inbound_at=now - timedelta(minutes=7 * i),
                       last_message_at=now - timedelta(minutes=7 * i))
            for i in range(N_THREADS)])
        threads = list(ChatThread.objects.filter(business=biz, external_user_id__startswith="perf-"))
        msgs = []
        for t in threads:
            msgs += [Message(thread=t, direction="in", text="দাম কত? Price please", status="received"),
                     Message(thread=t, direction="out", text="৳450, delivery 2 days", is_ai=True,
                             status="sent", reply_source="rule"),
                     Message(thread=t, direction="in", text="ঠিক আছে, অর্ডার করবো", status="received")]
        Message.objects.bulk_create(msgs)
        out["sales_threads"] = len(threads)

        # ---------------------------------------------------- City Service
        # speedproof: route results need a city network; the CI DB gets the
        # small sample Dhaka network the backend tests use (made-up stops).
        try:
            from core import city_service as CS
            from core.tests_city import blob as city_blob
            CS.import_city("dhaka", city_blob(), b"", {"top50": {"pass": 1, "total": 1}})
            out["city_dataset"] = "dhaka (test sample network)"
        except Exception as e:  # recorded, not fatal: the route screen then shows "no data"
            out["city_error"] = repr(e)[:200]

        # ---------------------------------------------------- Nearby (row 53)
        # speed-53-61: Assisto's own emergency list needs a real-sized area:
        # MADE-UP places (no real hospital / thana) in the 3 x 3-degree box
        # around Dhaka the phone downloads (BD lists ~7,700 places in all),
        # most within ~15 km of the perf user's spot (Farmgate), so flow sz53
        # opens, sorts and caches a ~300 KB area like a phone in Dhaka.
        try:
            import random
            from core.models import NearbyPlace
            NearbyPlace.objects.filter(source="osm", src_id__startswith="perf-").delete()
            rng = random.Random(5361)
            cats = (("pharmacy", "ফার্মেসি", 40), ("clinic", "ক্লিনিক", 20),
                    ("hospital", "হাসপাতাল", 15), ("police", "থানা", 12),
                    ("ambulance", "অ্যাম্বুলেন্স", 8), ("fire", "ফায়ার স্টেশন", 5))
            pool = [c for c in cats for _ in range(c[2])]
            rows = []
            for i in range(N_NEARBY):
                cat, bn, _w = pool[rng.randrange(len(pool))]
                if rng.random() < 0.7:
                    lat = 23.7577 + rng.uniform(-0.14, 0.14)
                    lon = 90.3897 + rng.uniform(-0.14, 0.14)
                else:
                    lat, lon = rng.uniform(22.0, 24.999), rng.uniform(89.0, 91.999)
                rows.append(NearbyPlace(
                    country="BD", category=cat, source="osm", src_id=f"perf-{i}",
                    name=f"{bn} {i + 1}" if i % 3 else "",
                    name_en=f"Perf {cat.title()} {i + 1:04d}",
                    lat=round(lat, 6), lon=round(lon, 6),
                    phone=_phone(i, 1900000000) if i % 4 == 0 else "", refreshed_at=now))
            NearbyPlace.objects.bulk_create(rows, batch_size=500)
            out["nearby_places"] = len(rows)
        except Exception as e:  # recorded, not fatal: the list then shows "none nearby"
            out["nearby_error"] = repr(e)[:200]

        # ---------------------------------------------------- Blood donor (row 46)
        # city-blood-best: A is a B+ donor in Dhaka (so the hub searches by
        # itself) + 3,220 MADE-UP donors (no real person; phones are 019...
        # test numbers, private), most of the near ones around Farmgate.
        try:
            import random
            from core.logic import blood_rules as BR
            from core.models import BloodDonor, User
            BloodDonor.objects.filter(user__username__startswith="perfblood").delete()
            User.objects.filter(username__startswith="perfblood").delete()
            rng = random.Random(46)
            today = timezone.localdate()
            users = [User(username=f"perfblood{i}", name=f"{_name(i)} {TAG}",
                          phone=_phone(i, 1950000000), password="!")
                     for i in range(N_BLOOD_FAR + N_BLOOD_NEAR)]
            User.objects.bulk_create(users, batch_size=500)
            users = list(User.objects.filter(username__startswith="perfblood").order_by("id"))
            donors = []
            for i, u in enumerate(users):
                if i < N_BLOOD_NEAR:
                    lat = round(23.7577 + rng.uniform(-0.05, 0.05), 2)
                    lng = round(90.3897 + rng.uniform(-0.05, 0.05), 2)
                    dist = "dhaka"
                else:
                    lat, lng, dist = round(rng.uniform(20.9, 26.4), 2), round(rng.uniform(88.2, 92.4), 2), ""
                donors.append(BloodDonor(
                    user=u, enabled=True, consent_at=now, consent_version=BR.CONSENT_VERSION,
                    blood_group=rng.choice(BR.BLOOD_GROUPS), sex=rng.choice("mf"), district=dist,
                    area_text="Perf area", lat=lat, lng=lng, available=rng.random() > 0.1,
                    last_donation=(today - timedelta(days=rng.randint(10, 300))) if rng.random() > 0.4 else None))
            BloodDonor.objects.bulk_create(donors, batch_size=500)
            me = BloodDonor.objects.filter(user=user).first() or BloodDonor(user=user)
            me.enabled, me.consent_at, me.consent_version = True, now, BR.CONSENT_VERSION
            me.blood_group, me.sex, me.district, me.area_text = "B+", "m", "dhaka", "Farmgate"
            me.lat, me.lng = 23.76, 90.39
            me.save()
            out["blood_donors"] = len(donors)
        except Exception as e:  # recorded, not fatal: the hub then shows "no donors near you"
            out["blood_error"] = repr(e)[:200]

        # ---------------------------------------------------- Anti-theft (row 11)
        # rows-3-11: a protected phone with a month of made-up history (200
        # engine events, a 20-hour trail, 20 legacy events) so the anti-theft
        # screens (perf flow sw11) open with real-sized data; A is the trusted
        # contact of B's phone ("phones I watch"), and 300 made-up owners
        # elsewhere have protection on (the watch list must not scan them).
        # A's own engine stays OFF: no native engine is started on the CI phone.
        try:
            from core.models import (AntiTheftEngine, AntiTheftEvent, CapturedEvent,
                                     CircleMember, PhoneHeartbeat, User)
            from core.views_security import _primary_phone
            ph = _primary_phone(user)
            ph.imei1, ph.model_name = "350000000000017", "Perf Phone 9"
            ph.last_lat, ph.last_lng, ph.last_heartbeat_at = 23.7577, 90.3897, now
            ph.save(update_fields=["imei1", "model_name", "last_lat", "last_lng",
                                   "last_heartbeat_at", "updated_at"])
            eng, _ = AntiTheftEngine.objects.get_or_create(phone=ph)
            b = find_user("01700000002")
            ab = CircleMember.objects.filter(user=user, peer_user=b).first() if b else None
            eng.alert_member_ids = [ab.id] if ab else []
            eng.save(update_fields=["alert_member_ids"])
            AntiTheftEvent.objects.filter(phone=ph, client_id__startswith="perf-").delete()
            kinds = ("low_battery", "offline", "online", "sim_change", "snatch",
                     "failed_unlock", "went_dark", "boot", "shutdown")
            evs = []
            for i in range(N_AT_EVENTS):
                at_ = now - timedelta(hours=3 * i + 1)
                k = kinds[i % len(kinds)]
                evs.append(AntiTheftEvent(
                    phone=ph, client_id=f"perf-{i}", kind=k, at=at_,
                    data={"carrier": "GP"} if k == "sim_change" else {},
                    lat=23.7577 + (i % 7) * 0.001, lng=90.3897 + (i % 5) * 0.001,
                    accuracy_m=25, battery=80 - i % 60, alerted=k != "online",
                    alerted_at=at_ if k != "online" else None,
                    recipients=1 if k != "online" else None, fix_at=at_))
            AntiTheftEvent.objects.bulk_create(evs, batch_size=200)
            PhoneHeartbeat.objects.filter(phone=ph).delete()
            for i in range(40):
                hb = PhoneHeartbeat.objects.create(
                    phone=ph, lat=23.7577 + i * 0.0005, lng=90.3897 + i * 0.0004,
                    battery=90 - i, network="wifi")
                PhoneHeartbeat.objects.filter(pk=hb.pk).update(
                    at=now - timedelta(minutes=30 * i))
            CapturedEvent.objects.filter(phone=ph, data__perf=True).delete()
            CapturedEvent.objects.bulk_create([
                CapturedEvent(phone=ph, kind=("failed_unlock", "low_battery_loc")[i % 2],
                              data={"perf": True, "count": 3}, at=now - timedelta(hours=5 * i))
                for i in range(20)])
            out["antitheft_events"] = AntiTheftEvent.objects.filter(phone=ph).count()
            if b is not None:
                phb = _primary_phone(b)
                phb.model_name = "Perf Phone B"
                phb.last_lat, phb.last_lng, phb.last_heartbeat_at = 23.80, 90.41, now
                phb.save(update_fields=["model_name", "last_lat", "last_lng",
                                        "last_heartbeat_at", "updated_at"])
                engb, _ = AntiTheftEngine.objects.get_or_create(phone=phb)
                ba = CircleMember.objects.filter(user=b, peer_user=user).first()
                engb.enabled = True
                engb.enabled_at = now
                engb.alert_member_ids = [ba.id] if ba else []
                engb.save(update_fields=["enabled", "enabled_at", "alert_member_ids"])
                out["antitheft_watching"] = bool(ba)
            # 300 made-up owners elsewhere with protection on (not A's circle)
            User.objects.filter(username__startswith="perfat-").delete()
            User.objects.bulk_create([
                User(username=f"perfat-{i}", phone=_phone(i, 1850000000),
                     name=_name(i), password="!perf") for i in range(N_AT_OTHERS)],
                batch_size=300)
            from core.models import ProtectedPhone
            owners = list(User.objects.filter(username__startswith="perfat-"))
            ProtectedPhone.objects.bulk_create([ProtectedPhone(owner=o) for o in owners],
                                               batch_size=300)
            AntiTheftEngine.objects.bulk_create([
                AntiTheftEngine(phone=p, enabled=True, enabled_at=now)
                for p in ProtectedPhone.objects.filter(owner__in=owners)], batch_size=300)
            out["antitheft_other_engines"] = len(owners)
        except Exception as e:  # recorded, not fatal: the screens then show empty states
            out["antitheft_error"] = repr(e)[:200]

        Path(opts["out"]).write_text(json.dumps(out, indent=2))
        self.stdout.write("seed_perf: " + json.dumps(out))

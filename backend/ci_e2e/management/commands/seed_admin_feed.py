"""seed_admin_feed — the E2E seed for board rows 51 (Owner Admin, all pages)
and 38 (home Today feed: dollar, gold, sports), e2e.yml group
start+adminfeed, AFTER seed_e2e. CI database only (ci_e2e refuses any other).

    python manage.py seed_admin_feed --settings=assisto_backend.settings_e2eproof --out x.json

1. a CI OWNER account (superuser, the demo password) already enrolled in the
   panel's 2FA with a THROW-AWAY TOTP seed derived from a public constant
   (the flow computes the same codes; this account exists only in the CI DB);
2. a CI "victim" user for the suspend / unblock proof;
3. fake sports keys (cricket + football) marked "working" — the key text is a
   marker the flow must NEVER find on any Owner Admin page (no secret shown);
4. the Today feed from the CI fake sources (ci_e2e/world_sim.py): currency,
   weather, news, cricket fresh; football's last good copy 2 h old (stale,
   labelled); gold + Bangladesh Bank USD NOT entered yet (the flow enters them
   through Owner Admin and the phone must show them);
5. self-check.
"""
import base64
import json

from django.core.management.base import BaseCommand

OWNER_PHONE = "01700000077"
VICTIM_PHONE = "01700000088"
TOTP_RAW = b"assisto-ci-owner-2fa"          # 20 bytes, public, CI-only
SPORTS_KEY_MARKER = "ci-fake-sports-key-NEVER-SHOWN-5138"


class Command(BaseCommand):
    help = "Seed the Owner Admin + Today feed E2E (CI only)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="seed_admin_feed.json")

    def handle(self, *args, **opts):
        from django.utils import timezone

        from core import integrations as I
        from core import world_service as W
        from core.management.commands.seed_reality import DEMO_PASSWORD
        from core.models import (Integration, OwnerSession, OwnerTOTP, User, WorldAdminValue,
                                 WorldFeed)
        from core.phone import find_user
        from web.owner import security as S

        def user(phone, name, superuser=False):
            u = find_user(phone)
            if u is None:
                u = (User.objects.create_superuser if superuser else User.objects.create_user)(
                    name=name, phone=phone, password=DEMO_PASSWORD)
            u.is_active = True
            u.is_superuser = superuser
            u.is_staff = superuser
            if hasattr(u, "account_status"):
                u.account_status = "active"
            u.set_password(DEMO_PASSWORD)
            u.save()
            return u

        owner = user(OWNER_PHONE, "CI Owner", superuser=True)
        victim = user(VICTIM_PHONE, "CI Victim")
        OwnerSession.objects.filter(user=owner).delete()
        OwnerTOTP.objects.update_or_create(user=owner, defaults={
            "secret_enc": S.encrypt(base64.b32encode(TOTP_RAW).decode()),
            "confirmed_at": timezone.now(), "last_counter": 0, "recovery_hashes": []})

        for slug in ("sports_cricket", "sports_football"):
            I.save(slug, {"api_key": SPORTS_KEY_MARKER, "cost_per_call_usd": "0"})
            Integration.objects.filter(slug=slug).update(status="working")

        WorldFeed.objects.all().delete()
        WorldAdminValue.objects.filter(key__startswith="gold_").delete()
        WorldAdminValue.objects.filter(key="fx_usd_bb").delete()
        from ci_e2e import world_sim
        world_sim.install()          # the server process installs it too (E2E_WORLD_SIM=1)
        world_sim.op_up({})
        got = world_sim.op_refresh({})
        world_sim.op_age({"slug": "sports_football", "minutes": 120})

        t = W.today(victim, "bn")
        cards, hidden = t["cards"], t["hidden"]
        checks = [
            ("owner is a superuser", User.objects.get(pk=owner.pk).is_superuser),
            ("owner 2FA enrolled", OwnerTOTP.objects.filter(user=owner, confirmed_at__isnull=False).exists()),
            ("victim is a normal active user", not victim.is_superuser and victim.is_active),
            ("currency fetched from the CI fake", got.get("fx") is True and "currency" in cards),
            ("weather fetched from the CI fake", got.get("weather") is True and "weather" in cards),
            ("cricket live from the CI fake", got.get("cricket") is True and bool(cards.get("cricket", {}).get("matches"))),
            ("football copy 2 h old = stale, still shown", cards.get("football", {}).get("stale") is True),
            ("gold not entered yet", hidden.get("gold") == "not_entered"),
            ("no official USD yet", "official" not in cards.get("currency", {})),
        ]
        failed = [n for n, ok in checks if not ok]
        out = {"checks": [{"name": n, "ok": bool(ok)} for n, ok in checks],
               "failed_critical": failed, "owner_id": owner.pk, "victim_id": victim.pk,
               "refresh": {k: v for k, v in got.items() if k != "news"}}
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=str, ensure_ascii=False)
        self.stdout.write(json.dumps(out, default=str, ensure_ascii=False))

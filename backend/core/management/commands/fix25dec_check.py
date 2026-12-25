"""fix-25dec deploy check (owner order 25 Dec 2026) — run by the lead AFTER
the deploy. Net effect on the database: NOTHING.

  (a) + (b) run on throwaway sample accounts / a sample official community
      created INSIDE a transaction that is always rolled back (no real user
      data is read or changed; the rows never commit, so no push is sent):
      (a) a hidden manager's POST circle/groups/N/seen is still refused
          (403 use_official_profile) but his unread becomes 0 and he gets
          no CircleReceipt and no delivered_to;
      (b) an ordinary member's seen still writes a receipt (seen) + read_by.
  (c) one existing Share signal card, rendered exactly as its state_url
      (GET /api/v1/share/cards/<id>) returns it, in bn and en: disclaimer in
      one language (no "{'bn': ...}" text), prices at most 2 decimals, no
      stop-loss line, status_text null, no "Target 1" line before a hit.
      Read-only.
  --owner-report <user id> [--since <ISO time>]: READ-ONLY counts for a real
      hidden manager (e.g. the owner, user 3, after he opened a HalalAdz group
      on his phone): per hidden group his unread count and how many receipts
      he got since --since (must be 0), plus his admin rows (must stay admin).
      Ids and counts only — never message content.

  cd /home/ubuntu/assisto/backend && ../.venv/bin/python manage.py fix25dec_check
  ... manage.py fix25dec_check --owner-report 3 --since 2026-12-25T10:00:00+06:00

Exit code 0 = every check PASS, 1 = a FAIL (the lines say which)."""
import re
import secrets

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

MANY_DECIMALS = re.compile(r"\d\.\d{3,}")


class _Rollback(Exception):
    pass


def _free_phone(User):
    for _ in range(20):
        p = "0199%07d" % secrets.randbelow(10 ** 7)
        if not User.objects.filter(phone=p).exists():
            return p
    raise RuntimeError("no free sample phone")


def _two_decimals(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return True
    return abs(round(v, 2) - v) < 1e-9


class Command(BaseCommand):
    help = "fix-25dec deploy check (hidden-manager seen + Share signal card); no net DB change."

    def add_arguments(self, parser):
        parser.add_argument("--card-id", type=int, default=None,
                            help="Share card to check (default: the newest signal card)")
        parser.add_argument("--owner-report", type=int, default=None,
                            help="READ-ONLY counts for this real hidden manager's user id")
        parser.add_argument("--since", default=None,
                            help="ISO time (the deploy time) for --owner-report receipts")

    def handle(self, *args, **o):
        self.fails = 0
        try:
            with transaction.atomic():
                self._seen_checks()
                raise _Rollback()
        except _Rollback:
            self.stdout.write("  (sample rows rolled back — nothing kept)")
        self._card_check(o.get("card_id"))
        if o.get("owner_report"):
            self._owner_report(o["owner_report"], o.get("since"))
        self.stdout.write("RESULT: %s" % ("PASS" if not self.fails else
                                          "FAIL (%d)" % self.fails))
        if self.fails:
            raise SystemExit(1)

    def _ok(self, name, cond, detail=""):
        if not cond:
            self.fails += 1
        self.stdout.write("%s %s%s" % ("PASS" if cond else "FAIL", name,
                                       (" — " + detail) if detail else ""))

    # ------------------------------------------------------------ (a) + (b)
    def _seen_checks(self):
        from rest_framework import exceptions
        from rest_framework.test import APIRequestFactory

        from core import b2_badges as B2
        from core import channels_service as CS
        from core import halaladz as HZ
        from core import hidden_admins as HA
        from core import views_c3_msg as C3
        from core.models import (CircleGroup, CircleMessage, CircleReceipt,
                                 Community, CommunityGroup, CommunityMember,
                                 ManagedProfileManager, User)

        def mk(name):
            return User.objects.create_user(name=name, phone=_free_phone(User),
                                            password=secrets.token_urlsafe(24))
        team = mk("fix25dec sample profile")
        boss = mk("fix25dec sample hidden manager")
        member = mk("fix25dec sample member")
        c = Community.objects.create(creator=team, name="fix25dec sample community",
                                     invite_code="fx" + secrets.token_hex(4))
        g = CommunityGroup.objects.create(community=c, creator=team, kind="topic",
                                          name="fix25dec sample group")
        CommunityMember.objects.create(community=c, group=g, member=team, role="admin")
        CS.ensure_circle_group(g)
        g.refresh_from_db()
        ManagedProfileManager.objects.create(profile=team, manager=boss)
        HZ.join_now(g, boss)
        HZ.join_now(g, member)
        cg = CircleGroup.objects.get(pk=g.circle_group_id)
        msgs = [CircleMessage.objects.create(group=cg, sender=team,
                                             ciphertext="fix25dec-sample")
                for _ in range(2)]

        # (a) hidden manager
        before = B2.group_unread(boss, cg)
        req = APIRequestFactory().post("/api/v1/circle/groups/%d/seen" % cg.id, {},
                                       format="json")
        try:
            HA.check_request(req, boss)
            refused = False
        except exceptions.PermissionDenied as e:
            refused = "use_official_profile" in str(e.detail)
        after = B2.group_unread(boss, cg)
        rc = CircleReceipt.objects.filter(user=boss).count()
        for x in msgs:
            x.refresh_from_db()
        dl = any(boss.id in (x.delivered_to or []) for x in msgs)
        self._ok("(a) hidden manager seen: still 403 use_official_profile", refused)
        self._ok("(a) hidden manager unread %d -> 0" % before, before == 2 and after == 0,
                 "after=%d" % after)
        self._ok("(a) hidden manager: no receipt, no delivered_to", rc == 0 and not dl,
                 "receipts=%d delivered_to=%s" % (rc, dl))
        # (b) ordinary member
        C3.mark_chat_seen(member, "group", cg.id)
        got = CircleReceipt.objects.filter(user=member, message__in=msgs,
                                           seen_at__isnull=False).count()
        self._ok("(b) ordinary member seen: receipt per message + unread 0",
                 got == len(msgs) and B2.group_unread(member, cg) == 0,
                 "receipts=%d/%d" % (got, len(msgs)))

    # ------------------------------------------------------------ (c)
    def _card_check(self, card_id):
        from core import share as SH
        from core import share_v2 as V2
        from core.models import ShareCard
        if card_id:
            card = ShareCard.objects.filter(pk=card_id).first()
        else:
            card = None
            for c in ShareCard.objects.filter(kind="signal", deleted=False).order_by("-id")[:50]:
                if (c.data or {}).get("v2"):
                    card = c
                    break
            card = card or ShareCard.objects.filter(kind="signal").order_by("-id").first()
        if card is None:
            self._ok("(c) a Share signal card exists", False, "none found")
            return
        d = card.data or {}
        self.stdout.write("  card %d (v2=%s) state_url /api/v1/share/cards/%d" % (
            card.id, bool(d.get("v2")), card.id))
        for lang in ("bn", "en"):
            out = SH.card_dict(card, None, lang, role="member")
            disc = out.get("disclaimer") or ""
            self._ok("(c) %s disclaimer one language" % lang,
                     disc and "{" not in disc and "'bn'" not in disc and "'en'" not in disc)
            texts = [ln.get("text") or "" for ln in out.get("lines") or []]
            blob = " ".join(texts) + " " + (out.get("fallback_text") or "")
            nums = list((out.get("levels") or {}).values())
            sg = out.get("signal") or {}
            nums += [sg.get(k) for k in ("buy_zone_low", "buy_zone_high", "entry", "stop_loss")]
            for k in ("targets",):
                nums += list((out.get("levels") or {}).get(k) or []) + list(sg.get(k) or [])
            self._ok("(c) %s prices at most 2 decimals" % lang,
                     not MANY_DECIMALS.search(blob) and all(_two_decimals(v) for v in nums))
            if d.get("v2"):
                self._ok("(c) %s no stop-loss line, status_text null" % lang,
                         not [t for t in texts if "Stop loss" in t or "স্টপ লস" in t]
                         and out.get("status_text") is None)
                if V2.targets_hit(d) == 0:
                    self._ok("(c) %s no Target 1 line before a hit" % lang,
                             not [t for t in texts if t.startswith(("Target 1:", "টার্গেট ১:"))])

    # ------------------------------------------------------------ owner (read-only)
    def _owner_report(self, uid, since):
        from core import b2_badges as B2
        from core import hidden_admins as HA
        from core.models import (CircleGroup, CircleGroupMember, CircleReceipt,
                                 CommunityGroup, CommunityMember, User)
        user = User.objects.filter(pk=uid).first()
        if user is None:
            self._ok("owner-report user exists", False)
            return
        t = parse_datetime(since) if since else None
        if t is not None and timezone.is_naive(t):
            t = timezone.make_aware(t)
        gids = list(CircleGroupMember.objects.filter(member_id=uid, status="active")
                    .values_list("group_id", flat=True))
        hidden = sorted(HA.hidden_circle_groups(uid, gids))
        self.stdout.write("  owner-report user %d: %d hidden-manager group(s)" % (uid, len(hidden)))
        for gid in hidden:
            g = CircleGroup.objects.get(pk=gid)
            q = CircleReceipt.objects.filter(user_id=uid, message__group_id=gid)
            new = q.filter(delivered_at__gte=t).count() if t else None
            cgm = CircleGroupMember.objects.filter(group_id=gid, member_id=uid).values_list(
                "role", "status").first()
            cg = CommunityGroup.objects.filter(circle_group_id=gid).first()
            cm = (CommunityMember.objects.filter(group=cg, member_id=uid)
                  .values_list("role", flat=True).first() if cg else None)
            self.stdout.write("    group %d (community %s): unread=%d receipts_since=%s "
                              "circle_role=%s community_role=%s" % (
                                  gid, cg.community_id if cg else "-",
                                  B2.group_unread(user, g),
                                  "-" if new is None else new, cgm, cm))
            if new is not None:
                self._ok("owner-report group %d: no receipt since %s" % (gid, since), new == 0)

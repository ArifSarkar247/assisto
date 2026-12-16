"""share: create (or refresh) the three Assisto Share groups — idempotent.

    python manage.py share_setup [--owner 3] [--repost-offer]

Run by the LEAD on production after a backup and AFTER the owner ran
migration/set_share_keys.sh (+ service restart), so the bot key exists.
Nothing is duplicated on a re-run. It reuses the existing engines:

  * official profile "Assisto Share" (no password; nobody signs in as it) —
    the creator of both communities; the owner (user 3 by default) is its
    manager, so he is a HIDDEN full admin of every group (core/hidden_admins,
    the same mechanism as the HalalAdz community — that one is not touched);
  * community "Assisto Share": announcements group "Assisto Share Market
    Analysis" (open join, only admins post) + topic group "Assisto Share VIP"
    (joined only by buying VIP; core/share.join_block);
  * community "Assisto Share Admin" (private, no invite): its announcements
    group "Assisto Share Admin" (owner + admins he adds in Owner Admin);
  * the bot "Assisto Share Bot" (no password, key derived from
    SHARE_BOT_SECRET) — a visible admin of all three groups;
  * the pinned VIP card in the Market Analysis group (hidden in the app
    while the Owner Admin switch is OFF).
The switch (ShareConfig.enabled) is never changed here: it stays OFF until
the owner's test passes.
"""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

COMMUNITY = "Assisto Share"
ADMIN_COMMUNITY = "Assisto Share Admin"
PUBLIC = "Assisto Share Market Analysis"
VIP = "Assisto Share VIP"
ADMIN = "Assisto Share Admin"
SIZE = 1024
RULES = ("এই গ্রুপে শুধু Assisto Share Bot ও অ্যাডমিনরা পোস্ট করেন। "
         "বিনিয়োগ পরামর্শ নয়; DSE-এর তথ্য দেরিতে আসতে পারে।\n"
         "Only Assisto Share Bot and admins post here. Not investment advice; "
         "DSE market data may be delayed.")
DESC = {PUBLIC: "DSE বাজার বিশ্লেষণ ও দিনের সেরা সিগন্যাল (ফ্রি)। Free DSE market analysis.",
        VIP: "সব সিগন্যাল সাথে সাথে — শুধু VIP সদস্যদের জন্য। Every signal at once, VIP only.",
        ADMIN: "সিগন্যাল রিভিউ — শুধু অ্যাডমিন। Signal review, admins only."}


def _user(email, name):
    from core.models import User
    u = User.objects.filter(email=email).first()
    if u is None:
        u = User.objects.create_user(name=name, email=email, password=None)
    u.set_unusable_password()
    u.name = name
    u.save()
    return u


def _community(team, name, current, public_desc):
    from core import channels_service as CS
    from core.models import Community
    c = current or Community.objects.filter(creator=team, name=name).first()
    if c is None:
        c = Community.objects.create(creator=team, name=name, description=public_desc,
                                     is_public=False, invite_code=CS.new_code(Community))
    return c


def _group(c, team, name, kind, join_mode, current):
    from core import channels_service as CS
    from core.models import CommunityGroup
    g = current or CommunityGroup.objects.filter(community=c, name=name).first()
    if g is None and kind == "announcements":
        g = CommunityGroup.objects.filter(community=c, kind="announcements").first()
    if g is None:
        g = CommunityGroup.objects.create(
            community=c, creator=team, kind=kind, name=name, description=DESC[name],
            join_mode=join_mode, size_limit=SIZE, announcements_only=True, rules=RULES)
    fields = []
    for k, v in (("name", name), ("join_mode", join_mode), ("announcements_only", True),
                 ("rules", RULES), ("description", DESC[name])):
        if getattr(g, k) != v:
            setattr(g, k, v)
            fields.append(k)
    if fields:
        g.save(update_fields=fields)
    cgrp = CS.ensure_circle_group(g)
    if cgrp is not None and (cgrp.name != name or not cgrp.announcements_only):
        cgrp.name, cgrp.announcements_only = name, True
        cgrp.save(update_fields=["name", "announcements_only"])
    return g


def _admin(g, user):
    from core import channels_service as CS
    from core.models import CommunityMember
    CommunityMember.objects.update_or_create(
        group=g, member=user, defaults={"community": g.community, "role": "admin",
                                        "status": "active"})
    CS.mirror_member(g, user.id, "admin", "active")


class Command(BaseCommand):
    help = "Create / refresh the Assisto Share groups, bot and VIP card (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument("--owner", default="3",
                            help="Owner's user id or phone (hidden full admin)")
        parser.add_argument("--repost-offer", action="store_true",
                            help="Post (and pin) the VIP card again")

    def handle(self, *args, **opts):
        from core import e2_keys
        from core import share as SH
        from core.management.commands.halaladz_community import find_owner
        from core.models import ManagedProfileManager, ShareCard, ShareConfig
        owner = find_owner(opts["owner"])
        if owner is None or not owner.is_active:
            raise CommandError("owner not found (give the user id or phone number)")
        with transaction.atomic():
            c, _ = ShareConfig.objects.select_for_update().get_or_create(pk=1)
            team = c.team_user or _user(SH.TEAM_EMAIL, SH.TEAM_NAME)
            ManagedProfileManager.objects.get_or_create(
                profile=team, manager=owner, defaults={"added_by": owner})
            com = _community(team, COMMUNITY, c.community, DESC[PUBLIC])
            acom = _community(team, ADMIN_COMMUNITY, c.admin_community, DESC[ADMIN])
            pub = _group(com, team, PUBLIC, "announcements", "open", c.public_group)
            vip = _group(com, team, VIP, "topic", "request", c.vip_group)
            adm = _group(acom, team, ADMIN, "announcements", "request", c.admin_group)
            bot = c.bot_user
            if SH.bot_secret():
                bot = bot or _user(SH.BOT_EMAIL, SH.BOT_NAME)
                pub_b64, kid = SH.public_identity()
                e2_keys.publish(bot, pub_b64, kid, SH.SCHEME)
            else:
                self.stderr.write("SHARE_BOT_SECRET is not set: groups made, bot NOT "
                                  "ready (run migration/set_share_keys.sh, restart, re-run).")
            for g in (pub, vip, adm):
                for u in (team, owner) + ((bot,) if bot else ()):
                    _admin(g, u)
            c.team_user, c.bot_user = team, bot
            c.community, c.admin_community = com, acom
            c.public_group, c.vip_group, c.admin_group = pub, vip, adm
            c.save()
        posted = "kept"
        if bot is not None and (c.offer_card_id is None or opts["repost_offer"]
                                or c.offer_card.message_id is None):
            card = c.offer_card
            if card is None or opts["repost_offer"]:
                card = ShareCard.objects.create(kind="vip_offer", channel="public",
                                                group=pub.circle_group, data={})
            msg = SH.post_card(card, c, pin=True)
            c.offer_card = card
            c.save(update_fields=["offer_card"])
            posted = "posted #%s" % (msg.id if msg else "none (no member keys yet)")
        for label, g in (("public", pub), ("vip", vip), ("admin", adm)):
            self.stdout.write("%-6s community_group #%s circle_group #%s %s" % (
                label, g.id, g.circle_group_id, g.name))
        self.stdout.write("bot     %s" % ("#%s" % bot.id if bot else "NOT READY"))
        self.stdout.write("team    #%s (owner #%s is its hidden manager)" % (team.id, owner.id))
        self.stdout.write("vip card %s" % posted)
        self.stdout.write("switch  %s (Owner Admin -> Assisto Share)" % (
            "ON" if c.enabled else "OFF"))
        for ch in SH.CHANNELS:
            self.stdout.write("webhook %-6s %s" % (ch, SH.webhook_url(ch)))

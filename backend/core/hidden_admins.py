"""hidden-admin (owner 7 Dec, privacy): a community whose creator is a
MANAGED official profile (e.g. "HalalAdz Team") shows only that profile.
Its managers (ManagedProfileManager) may stay members with their PERSONAL
account as HIDDEN admins — like Telegram's "remain anonymous":

  * they see the community in their Community tab and manage it (approve,
    remove, edit groups) — those actions never carry the actor's name;
  * every list another person can read leaves them out: member list, group
    rosters (also the E2E seal list, so no user id or key leaks), member
    counts, the web invite page;
  * their personal account cannot post, react, vote, call, mark "seen" or
    ask to join in those groups (403 use_official_profile) — anything that
    would show their name. Posting is done AS the profile (account switch).
"""
import re

from rest_framework import exceptions

_CIRCLE_GROUP_WRITE = re.compile(r"^/api(?:/v1)?/circle/groups/(\d+)(?:/|$)")
_CIRCLE_GROUP_SEEN = re.compile(r"^/api(?:/v1)?/circle/groups/(\d+)/seen/?$")


def _managers_of(profile_id):
    from .models import ManagedProfileManager
    return set(ManagedProfileManager.objects.filter(
        profile_id=profile_id).values_list("manager_id", flat=True))


def is_hidden_manager(community, user_id):
    if community is None or not user_id:
        return False
    return user_id in _managers_of(community.creator_id)


def hidden_ids(community):
    """User ids nobody else may see in `community`."""
    return _managers_of(community.creator_id) if community is not None else set()


def hidden_circle_groups(user_id, circle_group_ids):
    """fix-25dec: the circle group ids among `circle_group_ids` where
    `user_id` is a HIDDEN manager (manager of the official profile that
    created the group's community). ONE query (the manager list is a
    subquery)."""
    gids = {int(g) for g in (circle_group_ids or ()) if g}
    if not user_id or not gids:
        return set()
    return set(hidden_circle_groups_q(user_id).filter(
        circle_group_id__in=sorted(gids)).values_list("circle_group_id", flat=True))


def hidden_circle_groups_q(user_id):
    """The CommunityGroup rows (circle_group_id set) where `user_id` is a
    hidden manager — a lazy queryset, usable as a subquery
    (`.values("circle_group_id")`) so callers add no extra round trip."""
    from .models import CommunityGroup, ManagedProfileManager
    return CommunityGroup.objects.filter(
        circle_group_id__isnull=False,
        community__creator_id__in=ManagedProfileManager.objects.filter(
            manager_id=user_id).values("profile_id"))


def community_of_circle_group(circle_group_id):
    from .models import CommunityGroup
    cg = CommunityGroup.objects.filter(circle_group_id=circle_group_id).select_related(
        "community").first()
    return cg.community if cg is not None else None


def hidden_ids_for_circle_group(circle_group_id):
    return hidden_ids(community_of_circle_group(circle_group_id))


def check_request(request, user):
    """Called by the token authentication: a hidden manager's personal
    account may only READ an official community's group chats."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    m = _CIRCLE_GROUP_WRITE.match(getattr(request, "path", "") or "")
    if m is None:
        return
    gid = int(m.group(1))
    if user.id in hidden_ids_for_circle_group(gid):
        # fix-25dec (owner 25 Dec): opening the chat still clears HIS unread
        # badge — read_by only, never a receipt anyone can see (mark()
        # skips receipts / delivered_to / realtime for hidden managers).
        # The 403 stays: the installed app shows the hidden-admin note on it.
        if request.method == "POST" and _CIRCLE_GROUP_SEEN.match(
                getattr(request, "path", "") or ""):
            try:
                from .views_c3_msg import mark_chat_seen
                mark_chat_seen(user, "group", gid)
            except Exception:
                pass
        raise exceptions.PermissionDenied("use_official_profile")

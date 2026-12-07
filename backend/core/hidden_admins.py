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
    if user.id in hidden_ids_for_circle_group(int(m.group(1))):
        raise exceptions.PermissionDenied("use_official_profile")

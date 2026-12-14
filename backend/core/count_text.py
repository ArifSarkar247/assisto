"""cm-invite-count (6 Dec): one place for "N members" / "N followers" text.

English is plural-correct ("1 member", "2 members", "1,250 members");
Bangla has no plural form and uses Bangla digits ("১ জন সদস্য")."""

_BN_ZERO = 0x09E6
_BN_MEMBER = "জন সদস্য"  # jon sodossho
_BN_FOLLOWER = "জন ফলোয়ার"


def bn_digits(v):
    return "".join(chr(_BN_ZERO + ord(c) - 48) if "0" <= c <= "9" else c
                   for c in str(v))


def _num(n, lang):
    try:
        n = int(n or 0)
    except (TypeError, ValueError):
        n = 0
    s = "{:,}".format(n)
    return n, (bn_digits(s) if lang == "bn" else s)


def member_count_text(n, lang="en"):
    n, s = _num(n, lang)
    if lang == "bn":
        return "%s %s" % (s, _BN_MEMBER)
    return ("%s member" if n == 1 else "%s members") % s


def follower_count_text(n, lang="en"):
    n, s = _num(n, lang)
    if lang == "bn":
        return "%s %s" % (s, _BN_FOLLOWER)
    return ("%s follower" if n == 1 else "%s followers") % s

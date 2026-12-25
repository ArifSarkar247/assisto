"""Interactive Owner Admin password reset (owner inbox 022, 25 Dec).

Run ONLY over an interactive terminal (ssh -t), via
migration/reset_owner_password.sh. Lists the usernames / emails of the
accounts that may enter /owner/ (the owner + active staff roles) and nothing
else, asks which one, reads the new password twice with hidden input
(getpass), enforces Django's password validators plus a 12-character
minimum, never prints or logs the password, ends every Owner Admin web
session of that account and records an audit row (without the password).
2FA (the authenticator code) is NOT touched — it stays on.
"""
import getpass
import sys

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

MIN_LEN = 12


class Command(BaseCommand):
    help = "Reset an Owner Admin login password (interactive, hidden input)."

    def handle(self, *args, **opts):
        if not sys.stdin.isatty():
            raise CommandError("Run this in an interactive terminal (ssh -t ...).")
        from web.owner import security as S
        from core.models import OwnerSession, OwnerAudit
        User = get_user_model()
        rows = []
        for u in User.objects.filter(is_active=True).order_by("id"):
            role = S.panel_role(u)
            if role:
                rows.append((u, role))
        if not rows:
            raise CommandError("No account can enter Owner Admin.")
        self.stdout.write("Accounts that can sign in to Owner Admin:")
        for i, (u, role) in enumerate(rows, 1):
            extra = "" if u.email in ("", u.username) else "  " + u.email
            self.stdout.write("  %d) %s%s  (%s)" % (i, u.username, extra, role))
        pick = input("Which one? Type the number: ").strip()
        if not pick.isdigit() or not 1 <= int(pick) <= len(rows):
            raise CommandError("No change made (not a number from the list).")
        user, role = rows[int(pick) - 1]
        for _ in range(3):
            p1 = getpass.getpass("New password (hidden): ")
            p2 = getpass.getpass("Same password again (hidden): ")
            if p1 != p2:
                self.stdout.write("The two passwords are not the same. Try again.")
                continue
            if len(p1) < MIN_LEN:
                self.stdout.write("Too short: use at least %d characters." % MIN_LEN)
                continue
            try:
                validate_password(p1, user=user)
            except ValidationError as e:
                self.stdout.write("Not strong enough: " + " ".join(e.messages))
                continue
            break
        else:
            raise CommandError("No change made (3 tries).")
        user.set_password(p1)
        user.save(update_fields=["password"])
        p1 = p2 = None
        ended = OwnerSession.objects.filter(user=user).delete()[0]
        app_out = input("Also sign this account out of the phone app? [y/N]: ").strip().lower() == "y"
        if app_out:
            try:
                from rest_framework.authtoken.models import Token
                Token.objects.filter(user=user).delete()
            except Exception:  # noqa: BLE001
                pass
        try:
            OwnerAudit.objects.create(actor=None, action="owner.password_reset_cli",
                                      target="user:%s" % user.pk,
                                      before=None, after={"sessions_ended": ended, "app_signout": app_out},
                                      ok=True, ip="", ua="reset_owner_password")
        except Exception:  # noqa: BLE001
            pass
        self.stdout.write("OK: password changed for %s. %d old Owner Admin session(s) ended." % (user.username, ended))
        self.stdout.write("2FA stays ON: after the password, the login still asks for your authenticator code "
                          "(or a recovery code if the phone with the authenticator is lost).")

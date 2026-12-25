"""inbox 022: the interactive Owner Admin password reset command."""
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase


class ResetOwnerPasswordTests(TestCase):
    def setUp(self):
        U = get_user_model()
        self.owner = U.objects.create_user(username="boss_ci", email="boss@example.com",
                                           password="old-Passw0rd-xyz")
        self.owner.is_superuser = True
        self.owner.is_staff = True
        self.owner.save()
        U.objects.create_user(username="plain_user", email="p@example.com", password="x-Passw0rd-xyz")

    def _run(self, inputs, passwords):
        out = StringIO()
        with mock.patch("sys.stdin.isatty", return_value=True), \
                mock.patch("builtins.input", side_effect=inputs), \
                mock.patch("getpass.getpass", side_effect=passwords):
            call_command("reset_owner_password", stdout=out)
        return out.getvalue()

    def test_lists_only_panel_accounts_and_never_prints_the_password(self):
        new = "Very-Strong-Pass-2027!"
        out = self._run(["1", "n"], [new, new])
        self.assertIn("boss@example.com", out)
        self.assertNotIn("p@example.com", out)
        self.assertEqual(out.count("boss@example.com"), 2)  # list line + OK line, never doubled
        self.assertNotIn(new, out)
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.check_password(new))

    def test_weak_or_mismatched_password_changes_nothing(self):
        with self.assertRaises(CommandError):
            self._run(["1"], ["short", "short", "Abc-1234567x", "Abc-1234567y", "password1234", "password1234"])
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.check_password("old-Passw0rd-xyz"))

    def test_ends_owner_admin_sessions(self):
        from core.models import OwnerSession
        from django.utils import timezone
        OwnerSession.objects.create(user=self.owner, key_hash="a" * 64, stage="full", csrf="c" * 32, last_seen=timezone.now())
        new = "Very-Strong-Pass-2027!"
        out = self._run(["1", "n"], [new, new])
        self.assertIn("1 old Owner Admin session", out)
        self.assertFalse(OwnerSession.objects.filter(user=self.owner).exists())

    def test_refuses_without_a_terminal(self):
        with mock.patch("sys.stdin.isatty", return_value=False):
            with self.assertRaises(CommandError):
                call_command("reset_owner_password", stdout=StringIO())

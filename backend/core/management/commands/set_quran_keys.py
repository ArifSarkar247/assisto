"""qfkeys (owner 24 Dec): store the Quran Foundation keys from a terminal —
the fallback to Owner Admin -> Integrations -> "Quran Foundation".

Reads ONE JSON object from STDIN (never from the command line, which other
users could see in `ps`): {"client_id": "...", "client_secret": "...",
"env": "prelive"|"production"}. An empty value keeps the saved one. Writes
through core.integrations.save() — the same encrypted store as the card —
then (unless --no-test) runs the same Test as the card button. Prints only
which fields are saved and the Test result; never a secret or a token.

    migration/set_quran_keys.sh   (asks with hidden input, then calls this)
"""
import json
import sys

from django.core.management.base import BaseCommand, CommandError

SLUG = "quran_foundation"


class Command(BaseCommand):
    help = "Save the Quran Foundation keys (JSON on stdin) into the encrypted integration store."

    def add_arguments(self, parser):
        parser.add_argument("--no-test", action="store_true",
                            help="save only; do not run the connection test")

    def handle(self, *args, **opts):
        from core import integrations as I
        raw = sys.stdin.read()
        try:
            data = json.loads(raw or "{}")
        except ValueError:
            raise CommandError("stdin is not a JSON object")
        finally:
            raw = None
        if not isinstance(data, dict):
            raise CommandError("stdin is not a JSON object")
        keys = {f["key"] for f in I.REGISTRY[SLUG]["fields"]}
        clean = {k: str(v).strip() for k, v in data.items()
                 if k in keys and v is not None and str(v).strip()}
        data = None
        if "env" not in clean and not I.get(SLUG).get("env"):
            clean["env"] = "prelive"     # first keys from the console are pre-live keys
        if clean:
            try:
                I.save(SLUG, clean)
            except ValueError:
                raise CommandError("environment must be prelive or production")
            except RuntimeError:
                raise CommandError("INTEGRATIONS_FERNET_KEY missing on this server")
        saved = I.get(SLUG)
        filled = [k for k in ("client_id", "client_secret", "env") if saved.get(k)]
        clean = None
        self.stdout.write("Saved fields: %s" % (", ".join(filled) or "none"))
        self.stdout.write("Environment: %s" % (saved.get("env") or "production (default)"))
        saved = None
        if opts["no_test"]:
            return
        status, detail = I.test(SLUG)       # redacted like the card's Test
        self.stdout.write("Test: %s — %s" % (status, detail))

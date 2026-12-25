#!/bin/bash
# Owner inbox 022: reset an Owner Admin password. Run it with an interactive
# terminal:  ssh -t <server> "bash ~/assisto/migration/reset_owner_password.sh"
# Hidden input, nothing is printed or logged; 2FA stays on.
set -u
cd "$HOME/assisto/backend" || exit 1
exec ../.venv/bin/python manage.py reset_owner_password

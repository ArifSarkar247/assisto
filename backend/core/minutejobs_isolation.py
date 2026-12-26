"""Test support (26 Dec): run `manage.py minute_jobs` in a test without
touching any shared file — every job that keeps a lock, state or report file
writes into a private directory (or is mocked), never into backend/logs,
/tmp/assisto-*.lock or the home directory that other parallel test processes
(and the live server's own run) share.

    isolate(testcase, directory)   # in setUp; undone by addCleanup

Covered (grep the jobs for open(..., "w") / atomic_write / os.replace when
a new minute job keeps a file — add it here):
* every job's flock          -> <dir>/<job>.lock      (ops_health.lock_path)
* live_monitor report         -> <dir>/livemon/         (LIVE_MONITOR_DIR)
* push_due_reminders markers  -> <dir>/push_reminders.json
* turn_monitor                -> mocked (real ss / STUN probe / coturn log,
                                 state file fixed under backend/logs)
* quran_prepare shared copy   -> off (QURAN_QE_DISK_DIR = "")
"""
import os
from unittest import mock

from django.test import override_settings


def isolate(tc, directory):
    patches = [
        mock.patch("core.ops_health.lock_path",
                   lambda name: os.path.join(directory, name + ".lock")),
        mock.patch.dict(os.environ, {"PUSH_REMINDER_STATE_FILE":
                                     os.path.join(directory, "push_reminders.json")}),
        mock.patch("core.turn_monitor.run_once", return_value=(mock.Mock(), [], {})),
        mock.patch("core.turn_monitor.load_state", return_value={}),
        mock.patch("core.turn_monitor.save_state"),
    ]
    for p in patches:
        p.start()
        tc.addCleanup(p.stop)
    s = override_settings(LIVE_MONITOR_DIR=os.path.join(directory, "livemon"),
                          QURAN_QE_DISK_DIR="")
    s.enable()
    tc.addCleanup(s.disable)

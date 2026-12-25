"""ops-watch: every 5 minutes — is every scheduled job running on time and
succeeding, is every system service up, is the 7-day crash / ANR rate under
the owner's bars, is the monthly backup-restore drill done? Alerts ONLY the
owner admin (core.push.notify_owner: active superusers, push + email), once
when a check turns bad, a reminder at most once a day while it stays bad, and
a recovery message. Dedupe state: core.OpsAlertState. Read-only towards the
system (systemctl show, crontab -l, /etc/cron.d).

  */5 * * * * ubuntu cd /home/ubuntu/assisto/backend && flock -n /tmp/assisto-ops-watch.lock nice -n15 /home/ubuntu/assisto/.venv/bin/python manage.py ops_watch >> /home/ubuntu/assisto/backend/logs/ops_watch.log 2>&1

--dry-run: print the checks, change nothing, alert nobody.
OPS_DEADMAN_URL (~/.assisto_ops.env via migration/set_alert_contacts.sh, or
backend/.env; optional): an https Healthchecks.io ping URL. ops-alerts (owner
24 Dec): it is pinged ONLY when the box is fully healthy — API (local + public),
database, assisto / photo-worker / tracker services, tracker port, photo
queue moving, no stuck job and no frequent job late/failing
(core.ops_deadman.health_gate). A dead server or a stuck job stops the pings
and Healthchecks.io emails the owner.
Also every run: root disk >= 85 % -> owner alert at most once per 6 h, and
logs/ops_line.txt = one line (disk, load5, API ms, health) for STATUS.
"""
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.ops_health import track_job


def deadman_ping(url=None, opener=None):
    """cronbar: ping OPS_DEADMAN_URL (https only). -> "ok" | "failed" | ""
    (not configured). Never raises; 5 s timeout. ops_watch calls it only
    through the health gate (core.ops_deadman.gated_ping)."""
    from core import ops_deadman
    return ops_deadman.ping(url, opener=opener)


class Command(BaseCommand):
    help = "Watch cron jobs, services, crash/ANR rate; alert the owner on change."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")

    @track_job("ops_watch")
    def handle(self, *args, **opts):
        from core import crash_rate, ops_health as H
        snap = H.snapshot()
        checks = H.checks_from(snap)
        try:
            checks += crash_rate.alert_checks()
        except Exception as e:  # noqa: BLE001 — a stats error never stops the watch
            self.stdout.write("crash-rate check skipped (%s)" % type(e).__name__)
        try:
            # AF-8: agent run failure / invalid plans / planner + per-tool p95 /
            # per-tool errors / cost per successful task (thresholds: Owner Admin)
            from core.agentcore import observability as AO
            checks += AO.alert_checks()
        except Exception as e:  # noqa: BLE001
            self.stdout.write("agent checks skipped (%s)" % type(e).__name__)
        stamp = timezone.now().isoformat(timespec="seconds")
        bad = [c for c in checks if c[1]]
        if opts.get("dry_run"):
            for key, is_bad, detail, _ in checks:
                self.stdout.write("%s %s" % ("BAD " if is_bad else "ok  ", detail))
            return
        new_bad, remind, recovered = H.evaluate(checks)
        msg = H.compose(new_bad, remind, recovered)
        sent = None
        if msg:
            from core.push import notify_owner
            sent = notify_owner(*msg)
        pinged, line = self._deadman_disk_line(snap)
        self.stdout.write("%s ops_watch checks=%d bad=%d new=%d remind=%d recovered=%d%s%s" % (
            stamp, len(checks), len(bad), len(new_bad), len(remind), len(recovered),
            (" sent=%s" % sent) if sent else "", (" deadman=%s" % pinged) if pinged else ""))
        if line:
            self.stdout.write(line)

    def _deadman_disk_line(self, snap):
        """ops-alerts: health-gated dead-man ping + 85 % disk alert + the
        STATUS line. Off in tests (settings_test OPS_LIVE_PROBES=False).
        -> (ping result, summary line)."""
        from django.conf import settings
        from core import ops_deadman as D
        if not getattr(settings, "OPS_LIVE_PROBES", True):
            return "", ""
        try:
            gate = D.health_gate(snap)
        except Exception as e:  # noqa: BLE001 — no gate = no ping
            gate = {"healthy": False, "problems": ["gate error %s" % type(e).__name__],
                    "api_ms": None}
        pinged = D.gated_ping(gate)
        disk = D.disk_pct()
        D.disk_crit_check(disk)
        line = D.summary_line(gate, disk, pinged)
        D.write_summary(line)
        return pinged, line

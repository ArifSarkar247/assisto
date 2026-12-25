# minute_jobs fold — switch-over steps for the lead (25 Dec)

Branch `ci/minute-jobs-fold`. After it, the five per-minute jobs below no longer boot
their own Django process: `manage.py minute_jobs` runs them (one boot per minute).

Order inside minute_jobs: **calls_sweep first**, journey/antitheft/school, shop_guard_tick,
push_due_reminders, ...the existing jobs..., bizagent_process, turn_monitor, agent_core_run last.
Each job: own flock (`/tmp/assisto-<job>.lock`, the same file the old `flock -n` lines used),
own heartbeat, own time budget (default 10 s; shop_guard / push / bizagent 15 s), the whole
run ends within 40 s. Note: the folded jobs now run at nice 10 (was 15 for push, turn_monitor,
bizagent) inside the one process, and write to `backend/logs/<job>.log` (push was
`push_reminders.log`; shop_guard_tick and bizagent_process were in `/home/ubuntu/assisto/logs/`).

## 1. Install the code FIRST
Merge + deploy as usual (backup first). Cron starts a fresh process every minute, so the
next minute's `minute_jobs` already runs the five jobs. Do NOT remove lines before the code
is live (old minute_jobs does not know them = a missed minute).

## 2. Then, in the same minute window, remove the old stand-alone lines
From `/etc/cron.d/assisto-app` delete these 4 lines (match on the command name):
```
... manage.py push_due_reminders ...
... manage.py calls_sweep ...
... manage.py turn_monitor ...
... flock -n /tmp/assisto-shop-guard-tick.lock ... manage.py shop_guard_tick ...
```
From the ubuntu user crontab (`crontab -e`) delete:
```
* * * * * sleep 3 && cd /home/ubuntu/assisto/backend && nice -n15 ... manage.py bizagent_process ...
```
Keep the `manage.py minute_jobs` line. Recommended (optional): change its offset from
`sleep 15 &&` to `sleep 3 &&` so calls_sweep runs early in the minute — it is now the
only every-minute line. Full recommended file: `manage.py ops_cron_file` (every recurring
line has a fixed `sleep N && ` offset, 3-51 s; sub-hourly lines never share a second).

A minute where both the old line and minute_jobs run is safe: shop_guard_tick shares the
flock file; push_due_reminders has its own locked sent-marker file; calls_sweep and
bizagent_process only move rows between states (events are claimed); turn_monitor at worst
stores one extra sample.

## 3. Verify (after 2-3 minutes)
```
cd /home/ubuntu/assisto/backend
../.venv/bin/python manage.py ops_cron_file --diff
#   DOUBLE (0) and OLD STAND-ALONE LINES (0)   <- any folded job listed = a line left over
tail -5 logs/minute_jobs_timing.log            # or: journalctl -t assisto-minute-jobs --since "-10min"
#   minute_jobs total=1.84s calls_sweep=41ms journey_sweep=12ms ... bizagent_process=60ms turn_monitor=210ms ...
#   every job "=<ms>ms"; ":timeout" / ":fail" = look at logs/<job>.log; ":late" = skipped (budget used)
pgrep -fc 'manage.py (calls_sweep|push_due_reminders|turn_monitor|shop_guard_tick|bizagent_process)'
#   0 (outside a manual run)
```
ops_watch (Owner Admin > System health, every 5 min): no `double_run`, and the five jobs stay
`ok` with fresh heartbeats. Then check API p95 at the busy minutes (:00, :05, :15, :30).

## Rollback
Put the five old lines back and revert the merge commit (both together; with the new code
plus the old lines the five jobs run twice a minute and ops_watch says `double_run`).

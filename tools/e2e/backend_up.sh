#!/usr/bin/env bash
# e2eproof: throw-away Django for the proof flows (settings_e2eproof = settings_ci
# + the ci_e2e fakes). Migrate, seed + self-check, then serve on :8700.
# Needs: REALITY_OUT, ASSISTO_CI_PG_* (the job's postgres service).
set -euo pipefail
cd "$(dirname "$0")/../../backend"
export E2E_OUTBOX="${E2E_OUTBOX:-$REALITY_OUT/outbox.jsonl}"
# push_due_reminders keeps its "already pushed" state here (default is a server path)
export PUSH_REMINDER_STATE_FILE="${PUSH_REMINDER_STATE_FILE:-$REALITY_OUT/push_reminders_state.json}"
S=--settings=assisto_backend.settings_e2eproof
mkdir -p "$REALITY_OUT"
timeout 600 python manage.py migrate $S -v 0
timeout 300 python manage.py seed_e2e $S --out "$REALITY_OUT/seed_e2e.json" --reality-out "$REALITY_OUT/seed.json"
python3 - <<'PY'
import json, os, sys
d = json.load(open(os.environ["REALITY_OUT"] + "/seed_e2e.json"))
print(json.dumps(d["flags"]))
if d["failed_critical"]:
    print("::error::e2e seed self-check failed: %s" % d["failed_critical"]); sys.exit(1)
print("seed_e2e OK")
PY
# camflows: a feature E2E may add its own seed (+ self-check) here.
# tl-gaps G1: a Test Lab bundle passes several, comma separated (one name = as before).
_seeds="${E2E_EXTRA_SEED:-}"
for EXTRA_SEED in ${_seeds//,/ }; do
  timeout 300 python manage.py "$EXTRA_SEED" $S --out "$REALITY_OUT/$EXTRA_SEED.json"
  python3 - "$REALITY_OUT/$EXTRA_SEED.json" <<'PY2'
import json, sys
d = json.load(open(sys.argv[1]))
if d["failed_critical"]:
    print("::error::%s self-check failed: %s" % (sys.argv[1], d["failed_critical"])); sys.exit(1)
print("extra seed OK")
PY2
done
# e2e-22-37: the Photo Studio worker process, like production (assisto-photo-worker)
if [ "${PHOTO_WORKER:-}" = "1" ]; then
  nohup python manage.py photo_worker $S --idle 0.5 > "$REALITY_OUT/photo_worker.log" 2>&1 &
  echo $! > "$REALITY_OUT/photo_worker.pid"
  echo "photo worker started"
fi
nohup python manage.py runserver 0.0.0.0:8700 --noreload $S > "$REALITY_OUT/django.log" 2>&1 &
echo $! > "$REALITY_OUT/django.pid"
for i in $(seq 1 60); do
  curl -fsS -m 5 http://127.0.0.1:8700/api/v1/health >/dev/null && { echo "django up"; exit 0; }
  sleep 2
done
echo "::error::Django did not come up"; tail -50 "$REALITY_OUT/django.log"; exit 1

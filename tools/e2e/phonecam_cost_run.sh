#!/usr/bin/env bash
# cctv-c: runs INSIDE android-emulator-runner (phonecam-cost.yml). Installs the
# PROFILE test APK of integration_test/phone_intrusion_cost_test.dart, starts
# it and waits for PHONE_COST_DONE (or COST_MAX_S). Evidence in $E2E_DIR.
set -uo pipefail
OUT="${E2E_DIR:-/tmp/assisto-cost-e2e}"
PKG=com.assisto.assisto
APK="${COST_APK:?}"
MAX="${COST_MAX_S:-900}"
mkdir -p "$OUT"
A() { timeout "${T:-60}" adb "$@"; }
A shell getprop ro.build.version.sdk > "$OUT/device.txt" 2>&1
A shell cat /proc/meminfo | head -3 >> "$OUT/device.txt" 2>&1
A shell cat /proc/cpuinfo | grep -m1 "model name" >> "$OUT/device.txt" 2>&1
cat "$OUT/device.txt"
T=300 A install -r -t "$APK" | tail -1
A logcat -c || true
(timeout $((MAX + 60)) adb logcat -v time > "$OUT/logcat.txt" 2>&1 &)
T=30 A shell monkey -p "$PKG" -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1 || true
start=$(date +%s)
while :; do
  now=$(( $(date +%s) - start ))
  grep -q "PHONE_COST_DONE" "$OUT/logcat.txt" 2>/dev/null && { echo "done after ${now}s"; break; }
  [ "$now" -ge "$MAX" ] && { echo "TIMEOUT"; break; }
  sleep 15
done
sleep 3
grep -h "PHONE_COST" "$OUT/logcat.txt" | sed 's/^.*\(PHONE_COST\)/\1/' > "$OUT/cost_lines.txt" || true
grep -iE "FATAL EXCEPTION|OutOfMemory|ANR in $PKG" "$OUT/logcat.txt" | head -30 > "$OUT/crash_lines.txt" || true
cat "$OUT/cost_lines.txt"
exit 0

#!/usr/bin/env bash
# Reality audit — runs INSIDE the android-emulator-runner (emulator already
# booted, Django already serving on the runner at :8700 = 10.0.2.2:8700 from
# the emulator). Every adb call is wrapped in `timeout` (a hung `adb logcat -d`
# once held a run for 6h). Never fails the step itself: the verdict comes from
# the per-flow results (tools/reality/summarize.py), so the evidence always uploads.
#
# 22 Oct (qa1) root causes of "NO RESULTS":
#  1. the in-app screenshot (RenderRepaintBoundary.toImage = GPU read-back under
#     Impeller/GLES) killed the whole swiftshader emulator at the first shot of
#     flow 01, on every run -> screenshots are now host-side `adb screencap`
#     (see harness.dart shot() and the watcher below);
#  2. the hosted emulator still dies after a few minutes of UI work (run
#     39849437970: 10 flows ran, then the emulator process exited during flow
#     11) -> flows run in GROUPS, one `flutter drive` per group, and a dead
#     emulator is restarted before the next group, so one crash costs one group
#     instead of every flow after it. App data survives (same AVD, no wipe):
#     later groups stay logged in.
set -u
OUT="${REALITY_OUT:-$PWD/reality_out}"
PKG=com.assisto.assisto
DEV=/sdcard/Android/data/$PKG/files/reality
# antitheft-nine: background watchers live this long (the battery hour needs more)
LIVE_S="${REALITY_LIVE_SECONDS:-3000}"
EMU_OPTS="${REALITY_EMU_OPTS:--no-snapshot -no-window -gpu swiftshader_indirect -noaudio -no-boot-anim}"
# rt2: the matrix job builds ONE debug test APK (start + its group baked in via
# --dart-define=REALITY_ONLY) BEFORE the emulator boots; `flutter drive
# --use-application-binary` then only installs it, so no Gradle daemon (GBs of
# host RAM) runs next to the emulator. Unset = old behaviour (drive builds).
APK="${REALITY_APK:-}"
mkdir -p "$OUT/shots" "$OUT/device"
cd app

A() { timeout "${T:-60}" adb "$@"; }
# dev_put <local file> <device path> [timeout]: put a file into the app's
# external dir THROUGH `adb shell` (the shell creates it via the /sdcard FUSE
# view, like the `touch` acks, so it gets the app's SELinux label). Never
# `adb push` there: once adbd runs as ROOT (atnine/atbattery, `adb root`
# below) a pushed file lands as u:object_r:storage_file without the app's
# MLS categories -> the app cannot even stat it ("avc: denied { getattr }
# ... tclass=file", run 51698601465) and waits forever for the ack ("the CI
# host never did unplug"). Written to .tmp then renamed, so the app (which
# polls for the final name) never reads a half-written file.
dev_put() {
  timeout "${3:-20}" adb shell "cat > '$2.tmp' && mv -f '$2.tmp' '$2'" < "$1"
}
alive() { [ "$(T=10 A shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = "1" ]; }

prep_device() {
  # antitheft-nine: the FCM wake-up proof hands the push to the phone the way
  # Play services does (c2dm RECEIVE broadcast) -> needs adbd as root, BEFORE
  # the logcat reader starts (adb root restarts adbd). google_apis image.
  case ",${REALITY_ONLY:-}," in *atnine*|*atbattery*)
    timeout 30 adb root >/dev/null 2>&1 || true; sleep 3
    timeout 60 adb wait-for-device >/dev/null 2>&1 || true ;;
  esac
  # antitheft-nine: the emulator reports "on the charger" and the server
  # (rightly) ignores a grab of a CHARGING phone -> every anti-theft run
  # starts unplugged, like a phone in a pocket / on a shop counter.
  case ",${REALITY_ONLY:-}," in *atproof*|*atnine*|*atbattery*)
    timeout 10 adb shell dumpsys battery unplug >/dev/null 2>&1 || true
    # antitheft-nine: location ON (the google_apis image can start with it off;
    # then no event carries a location)
    timeout 10 adb shell cmd location set-location-enabled true >/dev/null 2>&1 || true ;;
  esac
  # rf1: NO soft keyboard. Run 40205920547: 4 of 6 emulator deaths came seconds
  # after "showSoftInput ... show(ime())" (the IME window + the app's viewport
  # resize -> 6-18 s frames -> host emulator Segmentation fault under
  # swiftshader). The flows type with tester.enterText (framework-side), so
  # the IME window is never needed; without it the layout is also the full
  # screen a user sees before tapping a field.
  for ime in $(T=10 A shell ime list -s 2>/dev/null | tr -d '\r'); do
    T=10 A shell ime disable "$ime" >/dev/null 2>&1 || true
  done
  T=10 A shell pm disable-user --user 0 com.android.inputmethod.latin >/dev/null 2>&1 || true
  T=10 A shell settings put secure show_ime_with_hard_keyboard 0 >/dev/null 2>&1 || true
  { echo "== IME state $(date +%T)"; T=10 A shell ime list -s; T=10 A shell settings get secure default_input_method; } \
    >> "$OUT/ime_state.txt" 2>&1 || true
  A shell settings put global window_animation_scale 0 || true
  A shell settings put global transition_animation_scale 0 || true
  A shell settings put global animator_duration_scale 0 || true
  # live logcat (APPENDS across emulator restarts; the shot watcher and
  # summarize.py read it)
  ( timeout $LIVE_S adb logcat -v time >> "$OUT/live_logcat.txt" 2>&1 ) &
  # pre-grant runtime permissions once the app is installed
  ( for _ in $(seq 1 120); do
      if timeout 10 adb shell pm list packages 2>/dev/null | grep -q "$PKG"; then
        for p in POST_NOTIFICATIONS RECORD_AUDIO CAMERA ACCESS_FINE_LOCATION ACCESS_COARSE_LOCATION READ_MEDIA_IMAGES READ_MEDIA_VIDEO READ_CONTACTS; do
          timeout 10 adb shell pm grant $PKG android.permission.$p >/dev/null 2>&1 || true
        done
        break
      fi; sleep 2; done ) &
}

host_diag() {  # why did the device go away? (host OOM kill vs emulator crash)
  {
    echo "== host diagnostics ($(date +%T)) after: $1"
    free -m
    pgrep -fa qemu-system | cut -c1-200 || echo "qemu-system: not running"
    (sudo -n dmesg -T 2>/dev/null || dmesg -T 2>/dev/null) | grep -iE "killed process|out of memory|oom|qemu|segfault" | tail -20
    ls -la /tmp/android-runner/ 2>/dev/null | tail -5
  } >> "$OUT/host_diag.log" 2>&1
}

restart_emulator() {
  host_diag "emulator gone"
  echo "== emulator is gone — restarting it ($(date +%T))" | tee -a "$OUT/drive.log"
  timeout 20 adb -s emulator-5554 emu kill >/dev/null 2>&1 || true
  pkill -f "qemu-system" 2>/dev/null || true
  sleep 3
  nohup "$ANDROID_HOME/emulator/emulator" -port 5554 -avd test $EMU_OPTS \
    > "$OUT/emulator_restart.log" 2>&1 &
  timeout 60 adb wait-for-device || true
  for _ in $(seq 1 90); do alive && break; sleep 5; done
  alive || { echo "restart failed" | tee -a "$OUT/drive.log"; return 1; }
  sleep 30   # let the boot broadcast storm settle
  prep_device
  return 0
}

echo "== device"; A shell getprop ro.build.version.sdk || true
A logcat -c || true
: > "$OUT/live_logcat.txt"
prep_device

# Host-side screenshots: the app prints `REALITY_SHOT <file>`; grab the real
# screen and touch an ack in the app's external dir so the flow continues at
# once (the app gives up after 6 s if the ack never lands).
( timeout $LIVE_S tail -n +1 -F "$OUT/live_logcat.txt" 2>/dev/null \
    | grep --line-buffered -oE 'REALITY_SHOT [A-Za-z0-9_.-]+\.png' \
    | while read -r _ f; do
        timeout 20 adb exec-out screencap -p > "$OUT/shots/$f" 2>/dev/null || true
        [ -s "$OUT/shots/$f" ] || rm -f "$OUT/shots/$f"
        timeout 10 adb shell "mkdir -p $DEV/acks && touch $DEV/acks/$f" >/dev/null 2>&1 || true
        echo "$(date +%T) $f $( [ -s "$OUT/shots/$f" ] && echo ok || echo MISSING)" >> "$OUT/shots.log"
      done ) &

# offline1st: REAL airplane mode for the offline proof (e2e9_offline_first).
# The app prints `REALITY_NET off|on <file>`; the host switches the emulator's
# network with adb (adb itself is not affected) and acks like a screenshot.
net_mode() {  # $1 = off|on
  if [ "$1" = off ]; then
    timeout 20 adb shell cmd connectivity airplane-mode enable >/dev/null 2>&1 || true
    timeout 10 adb shell svc wifi disable >/dev/null 2>&1 || true
    timeout 10 adb shell svc data disable >/dev/null 2>&1 || true
  else
    timeout 20 adb shell cmd connectivity airplane-mode disable >/dev/null 2>&1 || true
    timeout 10 adb shell svc wifi enable >/dev/null 2>&1 || true
    timeout 10 adb shell svc data enable >/dev/null 2>&1 || true
    timeout 10 adb emu network speed full >/dev/null 2>&1 || true  # flag-cctv-e2e
    sudo -n iptables -D INPUT -i lo -p tcp --dport 8700 -j REJECT --reject-with tcp-reset >/dev/null 2>&1 || true  # flag-cctv-e2e
    sudo -n iptables -D INPUT -i lo -p tcp --dport 8700 -j DROP >/dev/null 2>&1 || true  # home-slownet
    sudo -n tc qdisc del dev lo root >/dev/null 2>&1 || true  # cctv-preview: never leave 2G on
  fi
}
( timeout $LIVE_S tail -n +1 -F "$OUT/live_logcat.txt" 2>/dev/null \
    | grep --line-buffered -oE 'REALITY_NET (off|on) [A-Za-z0-9_.-]+' \
    | while read -r _ mode f; do
        net_mode "$mode"
        timeout 10 adb shell "mkdir -p $DEV/acks && touch $DEV/acks/$f" >/dev/null 2>&1 || true
        echo "$(date +%T) net $mode $f" >> "$OUT/net.log"
      done ) &

# flag-cctv-e2e: the CCTV alert flow asks for a slow network and for the
# notification shade. `REALITY_NETSPEED <gprs|edge|full> <file>` sets the
# emulator's modem speed + latency (adb emu; adb itself is not throttled);
# `REALITY_SHADE <open|close> <file>` pulls the shade down / up so the next
# REALITY_SHOT shows the real notification. Both ack like a screenshot.
( timeout 3000 tail -n +1 -F "$OUT/live_logcat.txt" 2>/dev/null \
    | grep --line-buffered -oE 'REALITY_(NETSPEED|SHADE) [a-z]+ [A-Za-z0-9_.-]+' \
    | while read -r cmd arg f; do
        case "$cmd:$arg" in
          REALITY_NETSPEED:full) timeout 10 adb emu network speed full >/dev/null 2>&1 || true
                                 timeout 10 adb emu network delay none >/dev/null 2>&1 || true
                                 for _ in 1 2 3; do sudo -n iptables -D INPUT -i lo -p tcp --dport 8700 -j DROP >/dev/null 2>&1 || break; done  # home-slownet
                                 sudo -n tc qdisc del dev lo root >/dev/null 2>&1 || true ;;
          # home-slownet: a BLACK-HOLED network (weak cell, captive Wi-Fi):
          # packets to the backend are silently dropped — no reset, so the
          # emulator's NAT keeps the phone's connection open and no byte
          # ever comes back. "full" removes it.
          REALITY_NETSPEED:blackhole) sudo -n iptables -I INPUT -i lo -p tcp --dport 8700 -j DROP >> "$OUT/net.log" 2>&1 || echo "blackhole failed" >> "$OUT/net.log" ;;
          # block = the phone cannot reach the test backend at all. Done on
          # the RUNNER (the emulator's 10.0.2.2:8700 is the host's loopback
          # :8700): airplane mode and an in-device iptables (no su on this
          # image) both left it reachable (runs 44181292975, 44219548996).
          # Real TCP resets; unblock removes the rule.
          REALITY_NETSPEED:block)   sudo -n iptables -I INPUT -i lo -p tcp --dport 8700 -j REJECT --reject-with tcp-reset >> "$OUT/net.log" 2>&1 || echo "block failed" >> "$OUT/net.log" ;;
          REALITY_NETSPEED:unblock) for _ in 1 2 3; do sudo -n iptables -D INPUT -i lo -p tcp --dport 8700 -j REJECT --reject-with tcp-reset >/dev/null 2>&1 || break; done ;;
          # cctv-preview: `adb emu network speed` did NOT slow the app's
          # traffic to 10.0.2.2 (run 44247913973: /shop/events in 78 ms on
          # "gprs"). The real limit is on the runner: everything the backend
          # (:8700) sends to the phone goes through netem (rate + delay);
          # adb, the emulator console and the shot watcher are untouched.
          # 2g = 64 kbit/s down, 300 ms each way (a busy 2G / weak EDGE cell).
          REALITY_NETSPEED:*)    timeout 10 adb emu network speed "$arg" >/dev/null 2>&1 || true
                                 timeout 10 adb emu network delay gprs >/dev/null 2>&1 || true
                                 case "$arg" in edge) rate=200kbit ;; flaky) rate=200kbit ;; *) rate=64kbit ;; esac
                                 # home-slownet: flaky = a weak cell (jitter + 10 % packets lost)
                                 case "$arg" in flaky) extra="delay 300ms 100ms loss 10%" ;; *) extra="delay 300ms" ;; esac
                                 sudo -n tc qdisc del dev lo root >/dev/null 2>&1 || true
                                 { sudo -n tc qdisc add dev lo root handle 1: prio bands 3 &&
                                   sudo -n tc qdisc add dev lo parent 1:3 handle 30: netem $extra rate "$rate" &&
                                   sudo -n tc filter add dev lo protocol ip parent 1:0 prio 1 u32 match ip sport 8700 0xffff flowid 1:3 &&
                                   sudo -n tc filter add dev lo protocol ip parent 1:0 prio 1 u32 match ip dport 8700 0xffff flowid 1:3 ; } >> "$OUT/net.log" 2>&1 \
                                   || echo "tc netem failed" >> "$OUT/net.log" ;;
          REALITY_SHADE:open)    timeout 10 adb shell cmd statusbar expand-notifications >/dev/null 2>&1 || true ;;
          REALITY_SHADE:close)   timeout 10 adb shell cmd statusbar collapse >/dev/null 2>&1 || true ;;
        esac
        timeout 10 adb shell "mkdir -p $DEV/acks && touch $DEV/acks/$f" >/dev/null 2>&1 || true
        echo "$(date +%T) $cmd $arg $f" >> "$OUT/net.log"
      done ) &

# sjproof: FAKE GPS for the Safe Journey proof. The app prints
# `REALITY_GEO <lat> <lng> <file>`; the host moves the emulator's GPS
# (`adb emu geo fix` takes longitude first; works in airplane mode too) and acks.
( timeout $LIVE_S tail -n +1 -F "$OUT/live_logcat.txt" 2>/dev/null \
    | grep --line-buffered -oE 'REALITY_GEO -?[0-9.]+ -?[0-9.]+ [A-Za-z0-9_.-]+' \
    | while read -r _ lat lng f; do
        timeout 10 adb shell cmd location set-location-enabled true >/dev/null 2>&1 || true
        # antitheft-nine: Android 8 (API 26) has no `cmd location`; switch GPS
        # on the old way, and repeat the fix (the old image keeps its default
        # location until a fix arrives while a provider is listening)
        timeout 10 adb shell settings put secure location_providers_allowed +gps >/dev/null 2>&1 || true
        for _ in 1 2 3; do timeout 10 adb emu geo fix "$lng" "$lat" >/dev/null 2>&1 || true; sleep 1; done
        timeout 10 adb shell "mkdir -p $DEV/acks && touch $DEV/acks/$f" >/dev/null 2>&1 || true
        echo "$(date +%T) geo $lat $lng $f" >> "$OUT/geo.log"
      done ) &

# circle-screenshare: Android's screen-capture consent for the screen-share
# proof. The app prints `REALITY_PROJECTION <file>` just before it asks; the
# host pre-allows PROJECT_MEDIA (API <= 33 then skips the dialog) and taps
# the SystemUI "Start now" if the dialog still shows (tools/reality/
# projection_tap.py), then acks. The flow itself waits for frames, not acks.
( timeout $LIVE_S tail -n +1 -F "$OUT/live_logcat.txt" 2>/dev/null \
    | grep --line-buffered -oE 'REALITY_PROJECTION [A-Za-z0-9_.-]+' \
    | while read -r _ f; do
        timeout 10 adb shell appops set $PKG PROJECT_MEDIA allow >/dev/null 2>&1 || true
        tapped=none
        for _i in $(seq 1 15); do
          timeout 15 adb shell uiautomator dump /sdcard/ss_ui.xml >/dev/null 2>&1 || true
          timeout 10 adb pull /sdcard/ss_ui.xml "$OUT/ss_ui.xml" >/dev/null 2>&1 || true
          t=$(python3 tools/reality/projection_tap.py "$OUT/ss_ui.xml" 2>/dev/null || true)
          if [ -n "$t" ]; then
            set -- $t
            timeout 10 adb shell input tap "$1" "$2" >/dev/null 2>&1 || true
            tapped="$t"
            break
          fi
          sleep 1
        done
        timeout 10 adb shell "mkdir -p $DEV/acks && touch $DEV/acks/$f" >/dev/null 2>&1 || true
        echo "$(date +%T) projection $f tapped=$tapped" >> "$OUT/projection.log"
      done ) &

# antitheft-e2e: generic host actions for the anti-theft E2E. The app prints
# `REALITY_HOST <verb> <file>`; the host does it with adb and pushes the
# command output as the ack file (the app reads it). Verbs:
#   traces      push the labelled sensor traces (test/fixtures) to <out>/traces
#   pin_on      set the emulator's SECURE screen lock (PIN 1379)
#   lock_unlock screen off -> on -> unlock WITH the PIN (real USER_PRESENT)
#   lockshot    a PIN lock for the moment (else an emulator with no lock goes
#               straight back to the app), screen off -> on, screenshot the
#               LOCK SCREEN to shots/<file>.png, unlock with the PIN, PIN off
#   unplug      the emulator stops "charging" (a grab on the charger is ignored
#               by design, and the emulator always reports AC power)
#   battery_reset  the real (emulated) battery state again
#   pin_off     remove the PIN again (always run by the flow's cleanup)
AT_PIN=1379
at_unlock() {
  timeout 10 adb shell input keyevent KEYCODE_WAKEUP >/dev/null 2>&1 || true; sleep 1
  timeout 10 adb shell wm dismiss-keyguard >/dev/null 2>&1 || true; sleep 1
  timeout 10 adb shell input keyevent 82 >/dev/null 2>&1 || true; sleep 1
  # antitheft-nine: Android 8's `locksettings verify` does not say
  # "verified" -> also trust our own marker (set by pin_on / lockshot)
  if [ -f "$OUT/.at_pin" ] || timeout 10 adb shell locksettings verify --old "$AT_PIN" 2>/dev/null | grep -qi 'verified\|success'; then
    timeout 10 adb shell input text "$AT_PIN" >/dev/null 2>&1 || true
    timeout 10 adb shell input keyevent KEYCODE_ENTER >/dev/null 2>&1 || true
  fi
  sleep 2
}
host_verb() {  # $1 = verb, $2 = file; prints the output for the ack
  case "$1" in
    traces)
      timeout 30 adb shell "mkdir -p $DEV/traces" 2>&1
      for t in test/fixtures/sensor_traces/fa_*.csv; do
        dev_put "$t" "$DEV/traces/$(basename "$t")" 30 >/dev/null 2>&1 && echo "pushed $(basename "$t")"
      done ;;
    pin_on) timeout 20 adb shell locksettings set-pin "$AT_PIN" 2>&1; touch "$OUT/.at_pin" ;;
    pin_off) timeout 20 adb shell locksettings clear --old "$AT_PIN" 2>&1; rm -f "$OUT/.at_pin" ;;
    lock_unlock)
      timeout 10 adb shell input keyevent KEYCODE_SLEEP >/dev/null 2>&1 || true; sleep 3
      at_unlock
      timeout 10 adb shell dumpsys window 2>/dev/null | grep -E 'mDreamingLockscreen|isKeyguardShowing|mShowingLockscreen' | head -3 ;;
    unplug)
      timeout 10 adb shell dumpsys battery unplug 2>&1
      timeout 10 adb shell dumpsys battery set status 3 2>&1   # DISCHARGING
      echo unplugged ;;
    battery_reset) timeout 10 adb shell dumpsys battery reset 2>&1; echo reset ;;
    lockshot)
      timeout 20 adb shell locksettings set-pin "$AT_PIN" >/dev/null 2>&1 || true
      touch "$OUT/.at_pin"
      timeout 10 adb shell input keyevent KEYCODE_SLEEP >/dev/null 2>&1 || true; sleep 3
      timeout 10 adb shell input keyevent KEYCODE_WAKEUP >/dev/null 2>&1 || true; sleep 2
      timeout 20 adb exec-out screencap -p > "$OUT/shots/$2.png" 2>/dev/null || true
      [ -s "$OUT/shots/$2.png" ] && echo "shot $2.png" || echo "shot MISSING"
      timeout 10 adb shell dumpsys notification --noredact 2>/dev/null | grep -c 'assisto_lost_message' | sed 's/^/lost_notif_records=/'
      at_unlock
      timeout 20 adb shell locksettings clear --old "$AT_PIN" >/dev/null 2>&1 || true
      rm -f "$OUT/.at_pin" ;;
    # antitheft-nine verbs:
    #   admin_on   make Assisto the device admin (the owner's "lock" switch)
    #   doze_on    unplug + screen off + force Doze (deep idle)
    #   doze_off   undo, screen on, unlock
    #   fcm_wake   deliver the server's silent "at_command" push as Google
    #              Play services does (c2dm RECEIVE, high priority, root)
    #   alarm_state  is an ALARM-usage player active? (dumpsys audio)
    #   cam_info   the emulated cameras + Assisto's camera permission
    #   batt_start / batt_end   the battery hour (dumpsys batterystats)
    admin_on)
      timeout 20 adb shell dpm set-active-admin --user 0 "$PKG/com.assisto.assisto.AssistoDeviceAdminReceiver" 2>&1 | tail -2 ;;
    doze_on)
      timeout 10 adb shell dumpsys battery unplug >/dev/null 2>&1 || true
      timeout 10 adb shell input keyevent KEYCODE_SLEEP >/dev/null 2>&1 || true; sleep 3
      timeout 20 adb shell dumpsys deviceidle force-idle 2>&1 | tail -1
      timeout 10 adb shell dumpsys deviceidle get deep 2>&1 | sed 's/^/deep=/'
      timeout 10 adb shell dumpsys power 2>/dev/null | grep -m1 -E 'mWakefulness=' ;;
    doze_off)
      timeout 20 adb shell dumpsys deviceidle unforce >/dev/null 2>&1 || true
      timeout 10 adb shell dumpsys battery unplug >/dev/null 2>&1 || true   # stay off the charger
      at_unlock
      timeout 10 adb shell dumpsys deviceidle get deep 2>&1 | sed 's/^/deep=/' ;;
    fcm_wake)
      MS=$(( $(date +%s) * 1000 ))
      timeout 30 adb shell am broadcast -p "$PKG" -a com.google.android.c2dm.intent.RECEIVE \
        --es kind at_command --es silent 1 \
        --es google.delivered_priority high --es google.original_priority high --es google.priority high \
        --es google.message_id "0:${MS}%atnine" --es google.sent_time "$MS" --es from atnine 2>&1 | tail -2
      timeout 10 adb shell dumpsys power 2>/dev/null | grep -m1 -E 'mWakefulness=' ;;
    alarm_state)
      timeout 15 adb shell dumpsys audio 2>/dev/null | grep -iE 'usage=USAGE_ALARM|AudioPlaybackConfiguration' | grep -ci 'USAGE_ALARM' | sed 's/^/alarm_players=/'
      timeout 10 adb shell dumpsys audio 2>/dev/null | grep -iE 'usage=USAGE_ALARM' | grep -m2 -oiE 'state:[a-z]+' | tr '\n' ' '; echo
      timeout 10 adb shell dumpsys power 2>/dev/null | grep -m1 -E 'mWakefulness=' ;;
    cam_info)
      timeout 15 adb shell dumpsys media.camera 2>/dev/null | grep -m4 -E 'Number of camera devices|Facing' | tr -s ' '
      timeout 10 adb shell dumpsys package "$PKG" 2>/dev/null | grep -m1 'android.permission.CAMERA: granted' || echo 'CAMERA not granted'
      timeout 10 adb shell cmd appops get "$PKG" CAMERA 2>&1 | head -2 | tr '\n' ' '; echo
      timeout 10 adb shell dumpsys sensor_privacy 2>/dev/null | grep -iE 'enabled|camera' | head -3 | tr -s ' ' | tr '\n' ' '; echo
      timeout 10 adb shell dumpsys activity processes 2>/dev/null | grep -A2 "$PKG" | grep -m1 -oE 'procState=[A-Z_0-9]+|curProcState=[0-9]+|mCurCapability=[0-9a-zA-Z]+' | head -2 | tr '\n' ' '; echo ;;
    batt_start)
      timeout 10 adb shell dumpsys battery unplug >/dev/null 2>&1 || true
      timeout 20 adb shell dumpsys batterystats --reset 2>&1 | tail -1
      timeout 10 adb shell input keyevent KEYCODE_SLEEP >/dev/null 2>&1 || true
      date +%s > "$OUT/.batt_t0"
      echo "uid=$(timeout 10 adb shell dumpsys package "$PKG" 2>/dev/null | grep -m1 -oE 'userId=[0-9]+')" ;;
    batt_end)
      T0=$(cat "$OUT/.batt_t0" 2>/dev/null || date +%s)
      timeout 60 adb shell dumpsys batterystats "$PKG" > "$OUT/batterystats_app.txt" 2>&1 || true
      timeout 90 adb shell dumpsys batterystats --checkin > "$OUT/batterystats_checkin.txt" 2>&1 || true
      timeout 20 adb shell dumpsys alarm > "$OUT/alarm_dump.txt" 2>&1 || true
      timeout 10 adb shell dumpsys battery reset >/dev/null 2>&1 || true
      at_unlock
      python3 "$GITHUB_WORKSPACE/tools/e2e/at_battery.py" "$OUT" "$PKG" "$(( $(date +%s) - T0 ))" 2>&1 | tail -6 ;;
    # e2e-19-54 ("Hey Assisto" wake word): what Android itself says about the
    # microphone service — the foreground service + its notification
    # (id 7310) + who records right now; Battery Saver on/off; and the
    # assist entry the service starts on a detection (AssistEntryActivity).
    wake_dump|wake_saver)
      echo "svc_records=$(timeout 15 adb shell dumpsys activity services "$PKG/com.assisto.assisto.voice.WakeWordService" 2>/dev/null | grep -c 'ServiceRecord{')"
      timeout 15 adb shell dumpsys activity services "$PKG/com.assisto.assisto.voice.WakeWordService" 2>/dev/null \
        | grep -m3 -oE 'isForeground=[a-z]+|foregroundServiceType=0x[0-9a-f]+|types=[A-Za-z_|]+' | sed 's/^/svc_/'
      timeout 20 adb shell dumpsys notification --noredact > "$OUT/.wake_notif.txt" 2>/dev/null || true
      echo "notif7310=$(grep -c "|$PKG|7310|" "$OUT/.wake_notif.txt")"
      grep -A60 "|$PKG|7310|" "$OUT/.wake_notif.txt" | grep -m1 -oE 'android.title=[^)]*\)' | sed 's/^/notif_/'
      grep -A60 "|$PKG|7310|" "$OUT/.wake_notif.txt" | grep -m1 -oE 'flags=0x[0-9a-fA-F]+' | sed 's/^/notif_/'
      UID_=$(timeout 10 adb shell dumpsys package "$PKG" 2>/dev/null | grep -m1 -oE 'userId=[0-9]+' | cut -d= -f2)
      timeout 15 adb shell dumpsys audio 2>/dev/null | sed -n '/RecordActivityMonitor/,/^$/p' > "$OUT/.wake_rec.txt" || true
      echo "rec_lines_uid=$(grep -cE "uid:? ?$UID_\b" "$OUT/.wake_rec.txt")"
      head -8 "$OUT/.wake_rec.txt" | tr -s ' ' | sed 's/^/rec: /'
      if [ "$1" = wake_saver ]; then
        timeout 10 adb shell dumpsys battery unplug >/dev/null 2>&1 || true
        timeout 10 adb shell settings put global low_power 1 >/dev/null 2>&1 || true
        timeout 10 adb shell cmd power set-mode 1 >/dev/null 2>&1 || true
        echo "low_power=$(timeout 10 adb shell settings get global low_power 2>/dev/null | tr -d '\r')"
      fi ;;
    saver_off)
      timeout 10 adb shell cmd power set-mode 0 >/dev/null 2>&1 || true
      timeout 10 adb shell settings put global low_power 0 >/dev/null 2>&1 || true
      timeout 10 adb shell dumpsys battery reset >/dev/null 2>&1 || true
      echo "low_power=$(timeout 10 adb shell settings get global low_power 2>/dev/null | tr -d '\r')" ;;
    assist)
      timeout 20 adb shell am start -a android.intent.action.ASSIST -n "$PKG/com.assisto.assisto.voice.AssistEntryActivity" 2>&1 | tail -2 ;;
    # mock-02 (wk3): the synthetic wake-word clips made by e2e.yml with
    # tools/wakeword/proof/make_clips.py (eSpeak voices, no real person):
    # the English "Hey/Hi/Okay Assisto" positives + two near-miss phrases
    # ("Hey assistant, ...", Bangla "he Asif, ...").
    wake_clips)
      D="${WAKE_CLIPS_DIR:-$RUNNER_TEMP/wakeclips}"
      timeout 20 adb shell "mkdir -p $DEV/wakeclips" >/dev/null 2>&1 || true
      n=0
      for c in "$D"/pos_*_en-*.raw "$D"/neg_00_*.raw "$D"/neg_12_*.raw; do
        [ -f "$c" ] || continue
        timeout 30 adb push "$c" "$DEV/wakeclips/" >/dev/null 2>&1 && n=$((n + 1))
      done
      echo "pushed=$n" ;;
    # rows 18 + 59 (ci/rows-18-59): money from notifications, the after-call
    # note and the child's emergency audio with the REAL listener / shade /
    # modem (tools/reality/notif_host.py; sample SMS texts, no real data).
    #   cm_access   Notification access for Assisto (what the user grants in
    #               Settings) + notification permission for the SMS app
    #   cm_live     wait until Android has BOUND Assisto's listener
    #   cm_sms_bkash / cm_sms_bkash_again (same TrxID) / cm_sms_otp: an SMS
    #               at the modem; waits for (or proves the absence of) the
    #               "save to khata?" prompt and measures it
    #   cm_tap_money   pull the shade down, tap the ৳500 prompt
    #   cm_call_tap    a 12 s SIM call (rings, answered, hung up) -> the
    #                  "Call ended — anything to remember?" prompt -> tap it
    #   kau_notice     the emergency-audio foreground notice (title + Stop)
    #   kau_tap_stop   tap Stop on that notice in the shade
    #   app_bgfg       Home, then Assisto again from the launcher (a resume)
    cm_access)
      SMSAPP=$(timeout 10 adb shell settings get secure sms_default_application 2>/dev/null | tr -d '\r')
      [ "$SMSAPP" = null ] && SMSAPP=""
      # API 33 keeps the SMS role out of that setting: the role dump names it
      [ -z "$SMSAPP" ] && SMSAPP=$(timeout 20 adb shell dumpsys role 2>/dev/null | tr -d '\r' | grep -A3 'android.app.role.SMS' | grep -m1 -oE 'holders=[A-Za-z0-9_.]+' | cut -d= -f2)
      for p in "$SMSAPP" com.google.android.apps.messaging com.android.messaging; do
        [ -n "$p" ] && timeout 10 adb shell pm grant "$p" android.permission.POST_NOTIFICATIONS >/dev/null 2>&1
      done
      timeout 10 adb shell pm grant "$PKG" android.permission.POST_NOTIFICATIONS >/dev/null 2>&1
      g=0
      for i in $(seq 1 10); do
        timeout 15 adb shell cmd notification allow_listener "$PKG/$PKG.notiflisten.AssistoNotifListener" >/dev/null 2>&1
        sleep 1
        g=$(timeout 10 adb shell settings get secure enabled_notification_listeners 2>/dev/null | grep -c AssistoNotifListener)
        [ "$g" -ge 1 ] && break
        sleep 2
      done
      echo "sms_app=$SMSAPP"
      echo "dialer=$(timeout 10 adb shell telecom get-default-dialer 2>/dev/null | tr -d '\r')"
      echo "granted=$g" ;;
    cm_live)
      CM_COMP="$PKG/$PKG.notiflisten.AssistoNotifListener"
      live=0
      for i in $(seq 1 25); do
        if timeout 40 adb shell dumpsys notification 2>/dev/null | grep -A40 'Live notification listeners' | grep -q AssistoNotifListener; then live=1; break; fi
        if [ "$i" = 8 ] || [ "$i" = 16 ]; then
          timeout 15 adb shell cmd notification disallow_listener "$CM_COMP" >/dev/null 2>&1; sleep 2
          timeout 15 adb shell cmd notification allow_listener "$CM_COMP" >/dev/null 2>&1
        fi
        sleep 2
      done
      echo "listener_live=$live" ;;
    cm_sms_bkash|cm_sms_bkash_again)
      timeout 90 python3 "$GITHUB_WORKSPACE/tools/reality/notif_host.py" sms 16247 \
        "আপনি ০১৭১২৩৪৫৬৭৮ নম্বর থেকে ৫০০ টাকা পেয়েছেন। ফি ০ টাকা। ব্যালেন্স ১,২৫০ টাকা। TrxID 9JK7AB12CD" \
        '৳(৫০০|500)' 40 2>&1 ;;
    cm_sms_otp)
      timeout 60 python3 "$GITHUB_WORKSPACE/tools/reality/notif_host.py" sms 16247 \
        "Your bKash verification code is 482913. Never share it with anyone. Balance Tk 500" \
        '৳(৪৮২|482|৫০০|500)' 15 2>&1 ;;
    cm_tap_money)
      timeout 90 python3 "$GITHUB_WORKSPACE/tools/reality/notif_host.py" tap "$OUT/shots/$2.png" \
        '৳(৫০০|500)' 2>&1 ;;
    cm_call_tap)
      timeout 150 python3 "$GITHUB_WORKSPACE/tools/reality/notif_host.py" simcall 01811000555 12 \
        'কল শেষ|Call ended' 40 2>&1
      timeout 90 python3 "$GITHUB_WORKSPACE/tools/reality/notif_host.py" tap "$OUT/shots/$2.png" \
        'কল শেষ|Call ended' 2>&1 | sed 's/^/tap_/' ;;
    kau_notice)
      timeout 60 python3 "$GITHUB_WORKSPACE/tools/reality/notif_host.py" notif \
        'জরুরি অবস্থায় বাবা/মা শুনছেন|Emergency: your parent is listening' 2>&1 ;;
    kau_tap_stop)
      timeout 90 python3 "$GITHUB_WORKSPACE/tools/reality/notif_host.py" tap "$OUT/shots/$2.png" \
        '^(বন্ধ করুন|Stop|STOP)$' 'জরুরি অবস্থায় বাবা/মা শুনছেন|Emergency: your parent is listening' 2>&1 ;;
    app_bgfg)
      timeout 60 python3 "$GITHUB_WORKSPACE/tools/reality/notif_host.py" bgfg 2>&1 ;;
    *) echo "unknown verb $1" ;;
  esac
}
( timeout $LIVE_S tail -n +1 -F "$OUT/live_logcat.txt" 2>/dev/null \
    | grep --line-buffered -oE 'REALITY_HOST [a-z_]+ [A-Za-z0-9_.-]+' \
    | while read -r _ verb f; do
        # </dev/null: no adb call inside may eat the queued REALITY_HOST lines
        host_verb "$verb" "$f" > "$OUT/.host_$f.txt" 2>&1 </dev/null
        timeout 10 adb shell "mkdir -p $DEV/acks" >/dev/null 2>&1 || true
        dev_put "$OUT/.host_$f.txt" "$DEV/acks/$f" >/dev/null 2>&1 || true
        echo "$(date +%T) host $verb $f: $(tr '\n' ' ' < "$OUT/.host_$f.txt" | head -c 300)" >> "$OUT/host.log"
      done ) &

# train-real: the get-off alarm with the SCREEN OFF (a sleeping passenger).
# The app prints `REALITY_ALARMOFF <lat> <lng> <file>`: the host turns the
# screen off, moves the GPS onto the stop, waits up to 180 s for the alarm to
# wake the screen, then records what the passenger would notice — screen on
# (power), the alarm on top (activity), its full-screen notification
# (channel dest_alarm_ring), sound on the ALARM stream — and a screenshot,
# then wakes the phone again. The record is the ack (the app reads it).
( timeout 3000 tail -n +1 -F "$OUT/live_logcat.txt" 2>/dev/null \
    | grep --line-buffered -oE 'REALITY_ALARMOFF -?[0-9.]+ -?[0-9.]+ [A-Za-z0-9_.-]+' \
    | while read -r _ lat lng f; do
        {
          timeout 10 adb shell input keyevent KEYCODE_SLEEP >/dev/null 2>&1 || true; sleep 4
          echo "before=$(timeout 10 adb shell dumpsys power 2>/dev/null | grep -oE 'mWakefulness=[A-Za-z]+' | head -1)"
          timeout 10 adb emu geo fix "$lng" "$lat" >/dev/null 2>&1 || true
          woke=0
          for i in $(seq 1 60); do
            sleep 3
            if timeout 10 adb shell dumpsys power 2>/dev/null | grep -q 'mWakefulness=Awake'; then woke=$((i * 3)); break; fi
            [ $((i % 5)) -eq 0 ] && { timeout 10 adb emu geo fix "$lng" "$lat" >/dev/null 2>&1 || true; }
          done
          sleep 3
          echo "woke_after_s=$woke"
          echo "after=$(timeout 10 adb shell dumpsys power 2>/dev/null | grep -oE 'mWakefulness=[A-Za-z]+' | head -1)"
          echo "keyguard=$(timeout 10 adb shell dumpsys window 2>/dev/null | grep -oE 'isKeyguardShowing=(true|false)|mShowingLockscreen=(true|false)' | head -1)"
          echo "top=$(timeout 10 adb shell dumpsys activity activities 2>/dev/null | grep -E 'topResumedActivity|mResumedActivity' | head -1 | tr -s ' ')"
          timeout 10 adb shell dumpsys notification --noredact > "$OUT/.notif_$f.txt" 2>/dev/null || true
          echo "alarm_notif=$(grep -c 'dest_alarm_ring' "$OUT/.notif_$f.txt")"
          echo "fullscreen=$(grep -A60 'dest_alarm_ring' "$OUT/.notif_$f.txt" | grep -ci 'fullscreenintent=PendingIntent')"
          echo "alarm_audio=$(timeout 10 adb shell dumpsys audio 2>/dev/null | grep 'usage=USAGE_ALARM' | grep -c 'state:started')"
          timeout 20 adb exec-out screencap -p > "$OUT/shots/$f.png" 2>/dev/null || true
          [ -s "$OUT/shots/$f.png" ] && echo "shot=$f.png" || echo "shot=MISSING"
          timeout 10 adb shell input keyevent KEYCODE_WAKEUP >/dev/null 2>&1 || true
          timeout 10 adb shell wm dismiss-keyguard >/dev/null 2>&1 || true
        } > "$OUT/.alarmoff_$f.txt" 2>&1
        timeout 10 adb shell "mkdir -p $DEV/acks" >/dev/null 2>&1 || true
        dev_put "$OUT/.alarmoff_$f.txt" "$DEV/acks/$f" >/dev/null 2>&1 || true
        echo "$(date +%T) alarmoff $f: $(tr '\n' ' ' < "$OUT/.alarmoff_$f.txt" | head -c 400)" >> "$OUT/host.log"
      done ) &

echo "== settle 60 s after boot"; sleep 60
# rt2: a "+" joins groups into ONE drive / app process (the matrix job runs
# "start+personal": log in, then the group, on a fresh emulator).
GROUPS_ALL="start home personal family circle business docs sweep"
GROUPS_RUN="${REALITY_ONLY:-$GROUPS_ALL}"
GROUPS_RUN="${GROUPS_RUN//,/ }"
DEADLINE=$(( $(date +%s) + ${REALITY_TOTAL_SECONDS:-4200} ))
run_group() {  # $1 = group, $2 = attempt label
  local g=$1 left
  left=$(( DEADLINE - $(date +%s) ))
  [ "$left" -gt 120 ] || { echo "== out of time before group $g" | tee -a "$OUT/drive.log"; return 2; }
  if ! alive; then restart_emulator || return 2; fi
  # offline1st: a flow that died offline never leaves the network off
  # (proof-ledger: except drive 2 of "ledger", which must START offline)
  [ -n "${LEDGER_KEEP_NET:-}" ] || net_mode on
  local bin=() att="$OUT/.attempt.log"
  [ -n "$APK" ] && [ -f "$APK" ] && [ "${3:-}" != "build" ] && bin=(--use-application-binary "$APK")
  echo "== flutter drive group=$g$2 ($(date +%T), ${left}s left) ${bin[*]:-(builds)}" | tee -a "$OUT/drive.log"
  : > "$att"
  REALITY_OUT="$OUT" timeout "$(( left < ${REALITY_DRIVE_SECONDS:-1500} ? left : ${REALITY_DRIVE_SECONDS:-1500} ))" flutter drive \
    --driver=test_driver/integration_test.dart \
    --target=integration_test/reality_all_test.dart \
    -d emulator-5554 \
    "${bin[@]}" \
    --dart-define=REALITY_API_BASE=http://10.0.2.2:8700 \
    --dart-define=REALITY_ONLY="${g//+/,}" \
    --dart-define=REALITY_FLOW_IDS="${REALITY_FLOW_IDS:-}" \
    --keep-app-running \
    > "$att" 2>&1
  local rc=$?
  cat "$att" >> "$OUT/drive.log"
  echo "group $g$2 drive exit=$rc" | tee -a "$OUT/drive.log"
  # The prebuilt binary could not even start the flows (no REALITY_RESULT
  # printed, device still alive): fall back ONCE to a normal building drive.
  if [ "$rc" -ne 0 ] && [ ${#bin[@]} -gt 0 ] && alive && ! grep -q "REALITY_RESULT" "$att"; then
    echo "== prebuilt APK produced no results — retrying group $g with a building drive" | tee -a "$OUT/drive.log"
    run_group "$g" "$2 (build)" build
    return $?
  fi
  [ "$rc" -ne 0 ] && ! alive && host_diag "group $g$2 drive exit=$rc"
  return $rc
}

# rf1: resumable retries. Before, a retry re-ran the WHOLE group and died at
# the same spot (run 40205920547: every retry of family/circle/business/
# personal hit the same flow again, so 6 flows never got a verdict). Now:
#  * the flow that was running when the drive died is recorded in
#    device_deaths.txt (emulator gone = "emulator", device alive = "app");
#  * the next attempt skips every flow that already has a verdict (the app
#    reads <ext files>/reality/skip_ids.txt) and a flow that killed the
#    emulator twice — summarize.py reports it as D "crashed DURING this flow",
#    never as passed. Start flows (01-03) always re-run (they log in).
ATTEMPTS="${REALITY_ATTEMPTS:-6}"
SKIP_LOCAL="$OUT/skip_ids.txt"
: > "$SKIP_LOCAL"
: > "$OUT/device_deaths.txt"
T=10 A shell rm -f "$DEV/skip_ids.txt" >/dev/null 2>&1 || true

done_ids() {  # flow ids whose REALITY_RESULT was printed completely
  cat "$OUT/live_logcat.txt" "$OUT/drive.log" 2>/dev/null \
    | grep -oE 'REALITY_RESULT [A-Za-z0-9_]+ [0-9]+/[0-9]+' \
    | awk '{split($3,a,"/"); if (a[1]==a[2]) print $2}' | sort -u
}
running_id() {  # last flow (or sweep item) STARTED in this attempt
  # harness prints "REALITY_FLOW_START <id>" (sweep: one per drawer item);
  # fallback: the test runner's "mm:ss +N: <name>" progress line
  tr -d '\r' < "$OUT/.attempt.log" 2>/dev/null \
    | grep -oE 'REALITY_FLOW_START [A-Za-z0-9_]+$| [0-9]+:[0-9]+ \+[0-9]+( -[0-9]+)?: [A-Za-z0-9_]+$' \
    | tail -1 | awk '{print $NF}'
}
push_skips() {  # keep the skip list on the device while the drive installs
  ( for _ in $(seq 1 40); do
      timeout 10 adb shell "mkdir -p $DEV" >/dev/null 2>&1
      dev_put "$SKIP_LOCAL" "$DEV/skip_ids.txt" 10 >/dev/null 2>&1
      sleep 3
    done ) &
}

# proof-ledger: group "ledger" = TWO drives with a REAL app kill between them.
# Drive 1 logs in and types khata / cashbox / mess rows in airplane mode
# (ldg1, ends with the network still OFF); then `am force-stop` kills the app
# process; drive 2 is a NEW process that starts offline (ldg2: rows still on
# the phone -> online -> synced once; ldg3 mess month close; ldg4 invoices).
if [ "$GROUPS_RUN" = "start+ledger" ]; then
  # drive 1: NO skip push before the app's first run — adb would create the
  # evidence dir as the shell user and the app could not write results.json
  # (run 44244818882: "Permission denied"). The app registers only ldg1
  # until the host's marker file exists.
  : > "$SKIP_LOCAL"
  run_group "start+ledger" " (ledger drive 1)"
  echo "== ledger: killing the app for real (am force-stop $PKG); airplane mode stays as drive 1 left it" | tee -a "$OUT/drive.log"
  T=20 A shell am force-stop "$PKG" >/dev/null 2>&1 || true
  sleep 3
  echo "pidof after force-stop: '$(T=10 A shell pidof "$PKG" 2>/dev/null | tr -d '\r')'" | tee -a "$OUT/drive.log"
  T=10 A shell "echo after-kill > $DEV/ledger_phase2" >/dev/null 2>&1 || true
  printf '%s\n' 01_language 02_login 03_onboarding > "$SKIP_LOCAL"
  push_skips
  LEDGER_KEEP_NET=1 run_group "start+ledger" " (ledger drive 2, after the kill)"
  net_mode on
  GROUPS_RUN=""
fi

for g in $GROUPS_RUN; do
  n=1
  while :; do
    run_group "$g" "$( [ $n -gt 1 ] && echo " (attempt $n)" )"
    rc=$?
    [ "$rc" -eq 2 ] && break 2
    [ "$rc" -eq 0 ] && break
    kind=app; alive || kind=emulator
    rid=$(running_id)
    if [ -n "$rid" ] && ! done_ids | grep -qx "$rid"; then
      printf '%s\t%s\t%s\n' "$rid" "$kind" "$n" >> "$OUT/device_deaths.txt"
      echo "== drive died during flow $rid ($kind, attempt $n)" | tee -a "$OUT/drive.log"
    fi
    # nothing started at all on a live device = a real infrastructure fault
    [ -z "$rid" ] && [ "$kind" = app ] && break
    n=$((n + 1))
    [ "$n" -gt "$ATTEMPTS" ] && { echo "== group $g: $ATTEMPTS attempts used" | tee -a "$OUT/drive.log"; break; }
    {
      done_ids | grep -vE '^0[123]_'
      # an app crash is a verdict (C); an emulator crash gets ONE more try
      awk -F'\t' '$2=="app"{print $1} $2=="emulator"{c[$1]++} END{for(k in c) if(c[k]>=2) print k}' "$OUT/device_deaths.txt"
    } | sort -u > "$SKIP_LOCAL"
    echo "== group $g attempt $n skips: $(tr '\n' ' ' < "$SKIP_LOCAL")" | tee -a "$OUT/drive.log"
    if ! alive; then restart_emulator || break 2; fi
    push_skips
  done
done
tail -40 "$OUT/drive.log" || true

echo "== pull evidence"
if alive; then
  T=180 A pull "$DEV" "$OUT/device/" >/dev/null 2>&1 || true
  T=60 A logcat -d -t 20000 > "$OUT/logcat.txt" 2>/dev/null || true
fi
[ -s "$OUT/logcat.txt" ] || cp "$OUT/live_logcat.txt" "$OUT/logcat.txt" 2>/dev/null || true
grep -E "FATAL|AndroidRuntime|has died|ANR in|signal [0-9]+ \\(SIG" "$OUT/live_logcat.txt" 2>/dev/null | tail -40 || true
grep -c "REALITY_RESULT" "$OUT/live_logcat.txt" 2>/dev/null || true
# The step must END: background logcat/tail/watchers would otherwise hold it
# open until their own timeouts (run 39849437970 idled 50 min here).
pkill -f "tail -n +1 -F $OUT/live_logcat.txt" 2>/dev/null || true
pkill -f "adb logcat -v time" 2>/dev/null || true
jobs -p | xargs -r kill 2>/dev/null || true
pkill -f "timeout $LIVE_S" 2>/dev/null || true
# rt2: run 39895738392 — the flows ended at 03:48 but the step hung until it
# was cancelled: after the action's own `adb emu kill` the emulator never
# exited (netsim "GOAWAY"), and run 39884806316 idled 26 min the same way.
# Stop it here, hard, so the step ends with the flows.
timeout 20 adb emu kill >/dev/null 2>&1 || true
sleep 5
pkill -9 -f qemu-system 2>/dev/null || true
pkill -9 -f netsimd 2>/dev/null || true
exit 0

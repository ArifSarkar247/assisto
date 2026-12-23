#!/usr/bin/env python3
"""notif_host — host-side helpers for the rows 18 + 59 emulator flows
(tools/reality/run_flows.sh host_verb cm_* / kau_*). Real Android only:
SMS arrive at the emulator MODEM, SIM calls come from the emulator console,
notifications are read from `dumpsys notification` and tapped with a real
`input tap` on the shade (uiautomator finds where). Prints key=value lines
(the flow reads them from its ack file). Never fakes a result: a value it
could not measure is printed as -1.

  sms SENDER TEXT TITLE_RE TIMEOUT      send an SMS, wait for Assisto's prompt
  simcall NUMBER SECONDS TITLE_RE TIMEOUT
                                        incoming SIM call, answered, hung up
                                        after SECONDS; wait for Assisto's prompt
  notif TITLE_RE                        Assisto notifications now (title/actions)
  tap SHOT TEXT_RE [EXPAND_RE]          pull the shade down, tap the node whose
                                        text matches TEXT_RE (an action button
                                        is shown by expanding EXPAND_RE first)
  bgfg                                  Home, then Assisto again from the launcher
"""
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

PKG = "com.assisto.assisto"
ADB = os.environ.get("ADB", "adb")


def adb(*args, timeout=30):
    try:
        r = subprocess.run([ADB, *args], capture_output=True, timeout=timeout)
        return (r.stdout or b"").decode("utf-8", "replace") + (r.stderr or b"").decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        return "TIMEOUT"


def sh(cmd, timeout=30):
    return adb("shell", cmd, timeout=timeout)


def devnow():
    """Device wall clock in ms (the app's DateTime.now() uses the same clock)."""
    for cmd in ("date +%s%3N", "echo $EPOCHREALTIME"):
        out = sh(cmd, timeout=10).strip()
        m = re.fullmatch(r"(\d{10})(\d{3})", out)
        if m:
            return int(out)
        m = re.fullmatch(r"(\d{10})[.,](\d{3})\d*", out)
        if m:
            return int(m.group(1) + m.group(2))
    return -1


def records(pkg=PKG):
    """[(title, block)] of the posted notifications of [pkg]."""
    out = sh("dumpsys notification --noredact", timeout=60)
    res = []
    for block in out.split("NotificationRecord(")[1:]:
        if f"pkg={pkg}" not in block[:300]:
            continue
        m = re.search(r"android\.title=\S+ \((.*?)\)\n", block)
        res.append(((m.group(1) if m else ""), block))
    return res


def sms_default():
    """The default SMS app (API 33 has no `cmd role get-role-holders`)."""
    v = sh("settings get secure sms_default_application").strip()
    if v and v != "null" and " " not in v:
        return v
    m = re.search(r"android\.app\.role\.SMS.{0,400}?holders=([A-Za-z0-9_.]+)", sh("dumpsys role", timeout=20), re.S)
    return m.group(1) if m else ""


def created_ms(block):
    """Android's own post time (wall clock) of a record, or -1. Only values
    that look like a wall clock (2020..2100) count — some fields are
    elapsed-realtime and would give nonsense latencies."""
    for k in ("mCreationTimeMs", "creationTimeMs", "postTime", "mUpdateTimeMs"):
        for m in re.finditer(k + r"=(\d{12,})", block):
            v = int(m.group(1))
            if 1577836800000 <= v <= 4102444800000:
                return v
    return -1


def wait_title(title_re, t0, timeout, before):
    """Poll until an Assisto notification whose title matches appears that
    was not there before. -> (title, block, device ms when seen) or None."""
    rx = re.compile(title_re)
    end = time.time() + timeout
    while time.time() < end:
        for title, block in records():
            if rx.search(title) and title + "|" + str(created_ms(block)) not in before:
                return title, block, devnow()
        time.sleep(0.25)
    return None


def snapshot(title_re):
    rx = re.compile(title_re)
    return {t + "|" + str(created_ms(b)) for t, b in records() if rx.search(t)}


def report_wait(prefix, t0, got):
    if not got:
        print(f"{prefix}found=0")
        print(f"{prefix}ms=-1")
        return
    title, block, seen = got
    c = created_ms(block)
    print(f"{prefix}found=1")
    print(f"{prefix}title={title}")
    # posted (Android's own record time) - start; and when the host first saw it
    ok = c > 0 and t0 > 0 and -2000 <= c - t0 <= 300000
    print(f"{prefix}posted_ms={(c - t0) if ok else -1}")
    print(f"{prefix}seen_ms={(seen - t0) if (seen > 0 and t0 > 0) else -1}")


def cmd_sms(sender, text, title_re, timeout):
    before = snapshot(title_re)
    sms_app = sms_default()
    t0 = devnow()
    adb("emu", "sms", "send", sender, text)
    got = wait_title(title_re, t0, float(timeout), before)
    print(f"sms_app={sms_app}")
    print(f"t0={t0}")
    # the SMS app's own notification: how much of the time was Android + SMS app
    sms_c = -1
    if sms_app:
        for _t, b in records(sms_app):
            c = created_ms(b)
            if c >= t0 - 1000:
                sms_c = max(sms_c, c)
    print(f"sms_app_posted_ms={(sms_c - t0) if sms_c > 0 and t0 > 0 and sms_c - t0 <= 300000 else -1}")
    report_wait("", t0, got)
    print(f"assisto_titles={' | '.join(t for t, _ in records())}")


def call_state():
    """Android's own call state: 0 idle, 1 ringing, 2 off-hook (answered)."""
    m = re.search(r"mCallState=(\d)", sh("dumpsys telephony.registry", timeout=20))
    return m.group(1) if m else "?"


def cmd_simcall(number, seconds, title_re, timeout):
    before = snapshot(title_re)
    adb("emu", "gsm", "call", number)
    ringing = False
    for _ in range(20):
        if call_state() == "1":
            ringing = True
            break
        time.sleep(0.5)
    time.sleep(1.5)
    sh("input keyevent KEYCODE_CALL")
    active = False
    for i in range(16):
        if call_state() == "2":
            active = True
            break
        time.sleep(0.5)
        if i == 6:
            sh("input keyevent KEYCODE_HEADSETHOOK")
    time.sleep(float(seconds))
    still = call_state()
    t_end = devnow()
    adb("emu", "gsm", "cancel", number)
    got = wait_title(title_re, t_end, float(timeout), before)
    print(f"ringing={1 if ringing else 0}")
    print(f"answered={1 if active else 0}")
    print(f"offhook_before_hangup={1 if still == '2' else 0}")
    print(f"t_end={t_end}")
    report_wait("", t_end, got)
    print(f"assisto_titles={' | '.join(t for t, _ in records())}")


def cmd_notif(title_re):
    rx = re.compile(title_re)
    hits = [(t, b) for t, b in records() if rx.search(t)]
    print(f"found={1 if hits else 0}")
    for t, b in hits[:3]:
        flags = re.search(r"flags=(0x[0-9a-fA-F]+)", b)
        acts = re.findall(r'\[\d+\] "([^"]*)"', b)
        print(f"title={t}")
        print(f"flags={flags.group(1) if flags else '?'}")
        print(f"actions={' | '.join(acts)}")
        text = re.search(r"android\.text=\S+ \((.*?)\)\n", b)
        print(f"text={text.group(1) if text else ''}")
    print(f"assisto_titles={' | '.join(t for t, _ in records())}")


def top():
    return sh("dumpsys activity activities | grep -m1 -E 'mResumedActivity|topResumedActivity'").strip()[:160]


def _dump():
    sh("uiautomator dump /sdcard/reality_nt.xml", timeout=40)
    raw = sh("cat /sdcard/reality_nt.xml", timeout=20)
    i = raw.find("<?xml")
    try:
        return ET.fromstring(raw[i:] if i >= 0 else raw)
    except ET.ParseError:
        return None


def _bounds(n):
    m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", n.get("bounds", ""))
    if not m:
        return None
    x1, y1, x2, y2 = map(int, m.groups())
    return (x1 + x2) // 2, (y1 + y2) // 2


def _find(root, rx):
    for n in root.iter("node"):
        for k in ("text", "content-desc"):
            v = n.get(k) or ""
            if v and rx.search(v):
                return n, v
    return None, ""


def cmd_tap(shot, text_re, expand_re=""):
    rx = re.compile(text_re)
    sh("cmd statusbar expand-notifications")
    time.sleep(2)
    node, val = None, ""
    for attempt in range(5):
        root = _dump()
        if root is None:
            time.sleep(1)
            continue
        node, val = _find(root, rx)
        if node is not None:
            break
        if expand_re:
            # an action button shows once its notification is expanded:
            # a two-finger-free way is a downward drag on the notification
            tnode, _v = _find(root, re.compile(expand_re))
            c = _bounds(tnode) if tnode is not None else None
            if c:
                sh(f"input swipe {c[0]} {c[1]} {c[0]} {c[1] + 400} 300")
                time.sleep(1.5)
                continue
        if attempt == 1:
            sh("cmd statusbar expand-notifications")
        time.sleep(1.5)
    if shot:
        try:
            r = subprocess.run([ADB, "exec-out", "screencap", "-p"], capture_output=True, timeout=30)
            if r.stdout:
                with open(shot, "wb") as fh:
                    fh.write(r.stdout)
        except Exception:
            pass
    c = _bounds(node) if node is not None else None
    if not c:
        print("found=0")
        print("tapped=0")
        sh("cmd statusbar collapse")
        return
    before = devnow()
    sh(f"input tap {c[0]} {c[1]}")
    after = devnow()
    time.sleep(1.5)
    print("found=1")
    print("tapped=1")
    print(f"tapped_text={val[:120]}")
    print(f"tap_dev_ms_before={before}")
    print(f"tap_dev_ms_after={after}")
    print("top=" + top())


def cmd_bgfg():
    sh("input keyevent KEYCODE_HOME")
    time.sleep(3)
    t0 = devnow()
    sh(f"monkey -p {PKG} -c android.intent.category.LAUNCHER 1")
    time.sleep(1.5)
    print(f"front_dev_ms={t0}")
    print("top=" + top())


def main(argv):
    if not argv:
        print("usage: notif_host.py sms|simcall|notif|tap|bgfg ...")
        return 2
    c, a = argv[0], argv[1:]
    if c == "sms":
        cmd_sms(a[0], a[1], a[2], a[3] if len(a) > 3 else "30")
    elif c == "simcall":
        cmd_simcall(a[0], a[1], a[2], a[3] if len(a) > 3 else "30")
    elif c == "notif":
        cmd_notif(a[0])
    elif c == "tap":
        cmd_tap(a[0], a[1], a[2] if len(a) > 2 else "")
    elif c == "bgfg":
        cmd_bgfg()
    else:
        print(f"unknown {c}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""circle-extras — FLOATING CHAT BUBBLE proof on the CI emulator (board row 47).

Same rig as the closed-app notification proof (tools/notifproof/np_driver.py,
whose helpers this imports): throw-away Django with the REAL push code ->
mock FCM -> the exact FCM message handed to the phone as the Play-services
broadcast; the real app (app/integration_test/notifproof_app.dart = lib/main.dart
+ a one-time sign-in of CI account A). The second CI account (B) sends an
end-to-end encrypted My Circle message while A is using ANOTHER app (Settings).

Assisto uses the Play-compliant Android Bubbles API (Android 11+), never
SYSTEM_ALERT_WINDOW: the user's "grant" is the phone's bubble setting for
Assisto ("All conversations can bubble"), which this driver sets with
`cmd notification set_bubbles` exactly like the user's switch.

Cases
  b1_blocked   phone-wide bubbles OFF (what ColorOS / some brands do) and
               Assisto not allowed -> a NORMAL message notification, no bubble
               flag, the app does not crash
  b2_floats    the user allows bubbles -> the notification carries FLAG_BUBBLE
               and a round bubble floats over Settings (Settings stays in front)
  b3_tap_opens tap the bubble -> the chat opens inside the bubble and shows
               the decrypted message
  b4_dismiss   drag the bubble to the dismiss target -> it is gone, no crash

Writes $NP_OUT/bubbleproof.json + .md (+ step summary) and screenshots.
Exit 1 unless every case passed. Never fakes a pass.
"""
import base64
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "notifproof"))
import np_driver as NP  # noqa: E402

PKG = NP.PKG
NP.RESULT["not_proven"] = [
    "real OEM skins: ColorOS / MIUI may hide the bubble setting entirely — "
    "simulated here by the phone-wide switch OFF (case b1); the owner's "
    "Realme test covers the real skin",
    "Android 10 and below: no bubbles exist; case b0 shows the normal "
    "notification on the API 29 leg of the matrix",
    "Google's FCM servers (local mock FCM; same message as Play services)",
]
TAG = int(time.time()) % 100000
# h1-nightly (row 47 "with Bangla UI"): cx-bubble.yml builds the app with
# NOTIFPROOF_LANG=bn and sets CX_LANG=bn; then the opened chat (in the bubble,
# or from the notification on Android 8-10) must show the app's OWN labels in
# Bangla, not only the (Bangla) message text B typed.
CX_LANG = os.environ.get("CX_LANG", "")
BN = re.compile("[\u0980-\u09FF]")


def bangla_ui_labels(texts, typed):
    """App labels in Bengali script that are NOT the text B typed."""
    return [t for t in texts if BN.search(t) and typed not in t]
FLAG_BUBBLE = 0x1000


def log(*a):
    print("[bubbleproof]", *a, flush=True)


def ui_dump_all():
    """Every window, not only the focused one: the bubble lives in WM
    Shell's own "Bubbles!" overlay window, which a plain `uiautomator dump`
    (active window only) never contains — run 49689025928 had the bubble on
    the screenshot yet found no node."""
    for _ in range(3):
        out = NP.sh("rm -f /sdcard/bb_ui.xml; uiautomator dump --windows /sdcard/bb_ui.xml >/dev/null 2>&1; "
                    "cat /sdcard/bb_ui.xml 2>/dev/null",
                    timeout=60)
        i = out.find("<?xml")
        if i >= 0:
            try:
                return NP.ET.fromstring(out[i:].strip())
            except NP.ET.ParseError:
                pass
        time.sleep(2)
    return NP.ui_dump()


def shows_all_windows(needles, timeout=40):
    """Like NP.app_shows, over every window (the expanded bubble is an
    embedded task inside WM Shell's overlay)."""
    end = time.time() + timeout
    texts = []
    while time.time() < end:
        time.sleep(3)
        texts = NP.ui_texts(ui_dump_all(), pkg=PKG)
        blob = "\n".join(texts)
        if texts and all(n in blob for n in needles):
            return True, texts
    return False, texts


def bubbles_window():
    """WM-level evidence: the "Bubbles!" overlay window and its visibility."""
    out = NP.sh("dumpsys window windows", timeout=60)
    keep = []
    blocks = re.split(r"\n(?=  Window #)", out)
    for b in blocks:
        if "Bubbles!" in b.split("\n", 1)[0]:
            keep.append(b.split("\n", 1)[0].strip())
            keep += [ln.strip() for ln in b.split("\n") if "mViewVisibility" in ln or "isVisible" in ln][:3]
    return "\n".join(keep)


def _area(n):
    m = re.findall(r"\d+", n.get("bounds") or "")
    if len(m) != 4:
        return 0
    x1, y1, x2, y2 = map(int, m)
    return max(0, x2 - x1) * max(0, y2 - y1)


def bubble_nodes(root):
    out = []
    for n in NP.ui_nodes(root):
        if n.get("package") != "com.android.systemui":
            continue
        # linkchan: Android 11 keeps a collapsed / dismissed bubble's views in
        # the dump with an empty box (run 50914422669) — not on screen
        if _area(n) == 0:
            continue
        rid = n.get("resource-id") or ""
        if ("bubble" in rid or " from Assisto" in (n.get("content-desc") or "")) and n.get("bounds"):
            out.append(n)
    return out


def bubble_icon(root):
    """The collapsed bubble itself (not the expanded container)."""
    nodes = bubble_nodes(root)
    for n in nodes:
        if (n.get("resource-id") or "").endswith(":id/bubble_view"):
            return n
    for n in nodes:   # a bubble's description: "<chat> from Assisto" (never the
        # status-bar icon "Assisto notification: ...")
        if " from Assisto" in (n.get("content-desc") or ""):
            return n
    for n in nodes:
        rid = n.get("resource-id") or ""
        if "bubble" in rid and "expanded" not in rid and "manage" not in rid:
            return n
    return None


def fatal_in_logcat():
    lc = NP.adb("logcat", "-d", "-b", "crash", timeout=60)
    return [ln for ln in lc.splitlines() if PKG in ln][-5:]


def other_app_in_front():
    NP.sh("input keyevent KEYCODE_HOME")
    time.sleep(1)
    NP.sh("am start -W -a android.settings.SETTINGS", timeout=60)
    time.sleep(2)


def send(B, edge_b, text):
    """B -> A encrypted text; returns the FCM message the backend built."""
    import ticks_proof as TP
    st, kj = B.req("GET", "/circle/keys/peer/%d" % edge_b)
    a_pub = base64.b64decode(kj.get("public_key") or "") if st == 200 else b""
    if len(a_pub) != 32:
        raise RuntimeError("A has no published key: %s" % kj)
    if not getattr(send, "kb", None):
        send.kb = TP.Identity()
        B.req("POST", "/circle/keys", {"public_key": base64.b64encode(send.kb.pub).decode(),
                                       "key_id": send.kb.kid, "scheme": TP.SCHEME})
    env = TP.encrypt(send.kb, a_pub, text)
    env.update(content_type="text", client_msg_id="bb-%d" % int(time.time() * 1000))
    n0 = len(NP.fcm_calls())
    st, j = B.req("POST", "/circle/%d/messages" % edge_b, env)
    if st != 201:
        raise RuntimeError("send HTTP %s %s" % (st, j))
    return NP.wait_fcm(NP.a_tokens_cache, "message", n0)


def chat_records():
    return [r for r in NP.notif_records()[0] if r["channel"] in ("chat_msg_v2", "messages")]


def case_blocked(B, edge_b):
    c = NP.Case("b1_blocked", [47], "phone blocks bubbles (ColorOS-like) -> normal notification, no crash; also the first message right after the user dismissed the bubble (run 49694495086: it was silent)")
    NP.sh("settings put secure notification_bubbles 0")
    NP.sh("cmd notification set_bubbles %s 0" % PKG)
    other_app_in_front()
    text = "বাবল বন্ধ ফোন %d" % TAG
    m = send(B, edge_b, text)
    c.check("backend sent the message push", m is not None, "")
    if m is None:
        return c.done()
    NP.deliver(m)
    rec, _ = NP.wait_notif(lambda r: r["channel"] in ("chat_msg_v2", "messages"), timeout=60)
    c.check("a normal message notification is posted", rec is not None, [r["channel"] for r in NP.notif_records()[0]])
    time.sleep(8)  # BubbleHelper retries for a few seconds
    recs = chat_records()
    c.check("no bubble flag while the phone blocks bubbles",
            recs and all(not (r["flags"] & FLAG_BUBBLE) for r in recs), [hex(r["flags"]) for r in recs])
    root = ui_dump_all()
    c.check("no bubble on screen", bubble_icon(root) is None, [n.get("resource-id") for n in bubble_nodes(root)])
    NP.shot("b1_blocked_settings_front")
    node, root = NP.shade_find(text, timeout=20)
    NP.shot("b1_blocked_shade")
    c.check("the shade shows the decrypted text (normal notification)", node is not None,
            NP.ui_texts(root, pkg="com.android.systemui")[:20])
    NP.sh("cmd statusbar collapse")
    c.check("no crash (crash buffer has no Assisto entry)", not fatal_in_logcat(), fatal_in_logcat())
    c.check("app process still alive", bool(NP.pid()), "")
    return c.done()


def case_old_android(B, edge_b):
    """Android 8-10: no Bubbles API. The app must never ask for bubbles there,
    and a message is a normal notification that opens the chat."""
    c = NP.Case("b0_old_android", [47], "Android 8-10: no bubbles -> a normal message notification, "
                "tap opens the chat, no crash")
    other_app_in_front()
    text = "পুরনো অ্যান্ড্রয়েড %d" % TAG
    m = send(B, edge_b, text)
    c.check("backend sent the message push", m is not None, "")
    if m is None:
        return c.done()
    NP.deliver(m)
    rec, _ = NP.wait_notif(lambda r: r["channel"] in ("chat_msg_v2", "messages"), timeout=60)
    c.check("a normal message notification is posted", rec is not None,
            [r["channel"] for r in NP.notif_records()[0]])
    time.sleep(6)
    recs = chat_records()
    c.check("no bubble flag (the phone has no bubbles)",
            recs and all(not (r["flags"] & FLAG_BUBBLE) for r in recs), [hex(r["flags"]) for r in recs])
    node, root = NP.shade_find(text, timeout=25)
    NP.shot("b0_old_android_shade")
    c.check("the shade shows the decrypted text", node is not None,
            NP.ui_texts(root, pkg="com.android.systemui")[:20])
    if node is not None:
        NP.tap_node(node)
        ok, texts = NP.app_shows([text], timeout=60)
        NP.shot("b0_old_android_opened")
        c.check("a tap opens the chat with the message", ok, texts[:30])
        if CX_LANG == "bn":
            lab = bangla_ui_labels(texts, text)
            c.r["bangla_ui"] = lab[:10]
            c.check("the chat's own labels are in Bangla (Bangla UI)", bool(lab), texts[:30])
    NP.sh("cmd statusbar collapse")
    c.check("no crash", not fatal_in_logcat(), fatal_in_logcat())
    c.check("app process alive", bool(NP.pid()), "")
    return c.done()


def case_floats(B, edge_b):
    c = NP.Case("b2_floats", [47], "user allows bubbles -> a bubble floats over another app")
    NP.sh("settings put secure notification_bubbles 1")
    NP.sh("cmd notification set_bubbles %s 1" % PKG)
    c.r["pref"] = NP.sh("cmd notification get_bubbles %s 2>/dev/null" % PKG).strip()[:80]
    other_app_in_front()
    text = "ভাসমান বাবল %d" % TAG
    case_floats.text = text
    m = send(B, edge_b, text)
    c.check("backend sent the message push", m is not None, "")
    if m is None:
        return c.done()
    NP.deliver(m)
    rec = None
    end = time.time() + 60
    while time.time() < end:
        recs = chat_records()
        rec = next((r for r in recs if r["flags"] & FLAG_BUBBLE), None)
        if rec:
            break
        time.sleep(2)
    c.check("the message notification carries FLAG_BUBBLE (Android bubble)", rec is not None,
            [hex(r["flags"]) for r in chat_records()])
    root = None
    node = None
    for _ in range(8):
        root = ui_dump_all()
        node = bubble_icon(root)
        if node is not None:
            break
        time.sleep(2)
    NP.shot("b2_bubble_over_settings")
    if root is not None:
        NP.save("b2_ui.xml", NP.ET.tostring(root, encoding="unicode"))
    win = bubbles_window()
    c.r["bubbles_window"] = win[:400]
    c.check("WM shows the \"Bubbles!\" overlay window", "Bubbles!" in win, win[:300])
    c.check("a bubble is on screen (systemui bubble view)", node is not None,
            [(n.get("resource-id"), n.get("content-desc")) for n in bubble_nodes(root)][:10])
    front = NP.resumed_activity()
    c.r["front"] = front
    c.check("Settings stays in front (the bubble floats, it does not take over)",
            "settings" in front.lower(), front)
    case_floats.node = node
    if node is not None:
        c.r["bubble_desc"] = node.get("content-desc")
    return c.done()


def case_tap(B, edge_b):
    c = NP.Case("b3_tap_opens", [47], "tap the bubble -> the chat opens in the bubble")
    node = getattr(case_floats, "node", None)
    if node is None:
        root = ui_dump_all()
        node = bubble_icon(root)
    if not c.check("a bubble to tap", node is not None, ""):
        return c.done()
    NP.tap_node(node)
    time.sleep(6)
    # linkchan: Android 11 and 16 show their one-time "Chat using bubbles"
    # card on the first tap (run 50903124140, API 30 + 36) instead of opening
    # the bubble; a person reads it and taps the bubble again — so do we.
    for _ in range(2):
        r0 = ui_dump_all()
        if r0 is None or NP.ui_find(r0, "Chat using bubbles") is None:
            break
        c.r["system_bubble_intro"] = True
        NP.shot("b3_system_bubble_intro")
        again = bubble_icon(r0) or node
        NP.tap_node(again)
        time.sleep(6)
    ok, texts = shows_all_windows([getattr(case_floats, "text", "ভাসমান বাবল")], timeout=40)
    NP.shot("b3_bubble_expanded")
    r3 = ui_dump_all()
    if r3 is not None:
        NP.save("b3_ui.xml", NP.ET.tostring(r3, encoding="unicode"))
    c.check("the bubble's Flutter engine started (no entrypoint error)",
            "Could not resolve main entrypoint" not in NP.adb("logcat", "-d", "-s", "flutter:E", timeout=60), "")
    acts = NP.sh("dumpsys activity activities | grep -E 'BubbleActivity' | head -3")
    c.r["bubble_activity"] = acts.strip()[:300]
    c.check("the expanded bubble runs Assisto's BubbleActivity", "BubbleActivity" in acts, acts[:300])
    c.check("the decrypted message is shown inside the bubble", ok, texts[:30])
    if CX_LANG == "bn":
        lab = bangla_ui_labels(texts, getattr(case_floats, "text", "ভাসমান বাবল"))
        c.r["bangla_ui"] = lab[:10]
        c.check("the bubble chat's own labels are in Bangla (Bangla UI)", bool(lab), texts[:30])
    c.check("no crash", not fatal_in_logcat(), fatal_in_logcat())
    return c.done()


def case_dismiss(B, edge_b):
    c = NP.Case("b4_dismiss", [47], "drag the bubble to the dismiss target -> gone")
    # Android 11 shows a second one-time card ("Control bubbles anytime" /
    # "Got it") that takes the next key press (run 50914422669) — read it
    # like a person: "Got it"
    r0 = ui_dump_all()
    got = NP.ui_find(r0, "Got it") if r0 is not None else None
    if got is not None:
        c.r["system_manage_intro"] = True
        NP.shot("b4_system_manage_intro")
        NP.tap_node(got)
        time.sleep(2)
    NP.sh("input keyevent KEYCODE_BACK")  # collapse the expanded bubble
    time.sleep(2)
    root = ui_dump_all()
    if root is not None:
        NP.save("b4_ui_after_back.xml", NP.ET.tostring(root, encoding="unicode"))
    c.r["collapse_by"] = "back"

    def expanded(r):
        return any("bubble_expanded_view" in (n.get("resource-id") or "") for n in bubble_nodes(r))

    if root is not None and expanded(root):
        # linkchan: on Android 11 (API 30) an adb BACK did not reach the
        # expanded bubble (run 50909960208: still open); tapping the bubble
        # itself is Android's other collapse gesture. Recorded, not hidden.
        NP.shot("b4_still_expanded_after_back")
        ic = bubble_icon(root)
        if ic is not None:
            NP.tap_node(ic)
            time.sleep(3)
            root = ui_dump_all()
            c.r["collapse_by"] = "tap on the bubble (BACK left it open)"
    c.check("the bubble collapses", root is not None and not expanded(root),
            [n.get("resource-id") for n in bubble_nodes(root)][:10])
    node = bubble_icon(root)
    if not c.check("collapsed bubble present before dismiss", node is not None,
                   [n.get("resource-id") for n in bubble_nodes(root)][:10]):
        return c.done()
    m = re.findall(r"\d+", node.get("bounds") or "")
    x1, y1, x2, y2 = map(int, m)
    size = NP.sh("wm size").strip()
    wh = re.findall(r"(\d+)x(\d+)", size)
    w, h = (int(wh[-1][0]), int(wh[-1][1])) if wh else (1080, 2340)
    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
    # a slow drag (long swipe) to the bottom-centre dismiss target
    NP.sh("input swipe %d %d %d %d 1800" % (cx, cy, w // 2, h - 160))
    time.sleep(3)
    gone = False
    for _ in range(4):
        root = ui_dump_all()
        if bubble_icon(root) is None:
            gone = True
            break
        time.sleep(2)
    NP.shot("b4_after_dismiss")
    c.check("the bubble is gone after the drag-to-dismiss", gone,
            [n.get("resource-id") for n in bubble_nodes(root)][:10])
    c.check("no crash", not fatal_in_logcat(), fatal_in_logcat())
    c.check("app process still alive (dismiss never kills the app)", bool(NP.pid()), "")
    return c.done()


def case_channel_push(B, edge_b):
    """linkchan (row 48): a channel post pushed to a FOLLOWER's phone — the
    real push code -> mock FCM -> the phone; reality.yml's cx1 could never
    show this (its backend has no push at all)."""
    c = NP.Case("ch1_channel_push", [48], "a new channel post reaches the follower's phone as a "
                "notification (channel name + text), a tap opens the channel; muted = no push")
    A = NP.Client("A", "bubbleproof-host-a")
    A.login(NP.PHONE_A)
    name = "LK চ্যানেল %d" % TAG
    st, ch = B.req("POST", "/channels", {"name": name, "description": "bazar"})
    if not c.check("B creates a channel", st == 201, (st, ch)):
        return c.done()
    cid = ch["id"]
    st, _ = A.req("POST", "/channels/%d/follow" % cid, {})
    c.check("A follows it", st == 200, st)
    other_app_in_front()
    text = "আজ চাল ৭২ টাকা %d" % TAG
    n0 = len(NP.fcm_calls())
    st, post = B.req("POST", "/channels/%d/posts" % cid, {"kind": "text", "text": text})
    c.check("B posts (201, pushed to 1 follower)", st == 201 and post.get("notified") == 1, (st, post))
    m = NP.wait_fcm(NP.a_tokens_cache, "channel_post", n0)
    c.check("the backend sent a channel_post push to A's phone", m is not None, "")
    if m is None:
        return c.done()
    d = m.get("data") or {}
    c.check("the push names the channel + post", d.get("channel_id") == str(cid), d)
    NP.deliver(m)
    rec, _ = NP.wait_notif(lambda r: text in r["raw"] or name in r["raw"], timeout=40)
    c.check("a notification for the channel is posted", rec is not None,
            [(r["channel"], r["key"][-40:]) for r in NP.notif_records()[0]])
    node, root = NP.shade_find(text, timeout=30)
    NP.shot("ch1_channel_shade")
    c.check("the shade shows the post text (Bangla)", node is not None,
            NP.ui_texts(root, pkg="com.android.systemui")[:20])
    c.check("the shade shows the channel name", root is not None and NP.ui_find(root, name, pkg="com.android.systemui") is not None,
            NP.ui_texts(root, pkg="com.android.systemui")[:20])
    if node is not None:
        NP.tap_node(node)
        ok, texts = NP.app_shows([text], timeout=60)
        NP.shot("ch1_channel_opened")
        c.check("a tap opens the channel with the post", ok, texts[:30])
    NP.sh("cmd statusbar collapse")
    st, _ = A.req("POST", "/channels/%d/mute" % cid, {"muted": True})
    st2, chd = A.req("GET", "/channels/%d" % cid)
    c.check("A mutes the channel (server keeps it)", st == 200 and (chd.get("channel") or chd).get("my_muted") is True,
            (st, st2, (chd.get("channel") or chd).get("my_muted")))
    n1 = len(NP.fcm_calls())
    st, post = B.req("POST", "/channels/%d/posts" % cid, {"kind": "text", "text": "মিউটের পরে %d" % TAG})
    m2 = NP.wait_fcm(NP.a_tokens_cache, "channel_post", n1, timeout=12)
    c.check("muted: no push to A's phone", st == 201 and m2 is None and post.get("notified") == 0, (st, post))
    c.check("no crash", not fatal_in_logcat(), fatal_in_logcat())
    return c.done()


def report():
    cases = NP.RESULT["cases"]
    ok = bool(cases) and all(c["status"] == "pass" for c in cases)
    NP.RESULT["status"] = "pass" if ok else "fail"
    NP.RESULT["run_url"] = "%s/%s/actions/runs/%s" % (os.environ.get("GITHUB_SERVER_URL", ""),
                                                      os.environ.get("GITHUB_REPOSITORY", ""),
                                                      os.environ.get("GITHUB_RUN_ID", ""))
    with open(os.path.join(NP.OUT, "bubbleproof.json"), "w", encoding="utf-8") as f:
        json.dump(NP.RESULT, f, ensure_ascii=False, indent=1)
    L = ["### Floating chat bubble (row 47) + channel push (row 48) — %s" % ("PASS" if ok else "FAIL"), "",
         "Emulator API %s Google APIs; app UI language: %s; B's encrypted message arrives while Settings is in front; "
         "real push code -> mock FCM -> Play-services broadcast. FCM token: %s." %
         (NP.RESULT["setup"].get("sdk", "?"), CX_LANG or "account default (en)",
          NP.RESULT["setup"].get("fcm_token", "?")), "",
         "| case | result | failed checks |", "|---|---|---|"]
    for c in cases:
        bad = "; ".join(x["check"] for x in c["checks"] if not x["ok"]) or "—"
        L.append("| %s | %s | %s |" % (c["id"], c["status"].upper(), bad))
    L += ["", "**Not proven here:** " + " · ".join(NP.RESULT["not_proven"])]
    md = "\n".join(L) + "\n"
    NP.save("bubbleproof.md", md)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(md)
    print(md)
    return ok


def main():
    try:
        A, Bu, tokens, edge_b = NP.setup()
        if not tokens:
            raise RuntimeError("A has no push token row")
        NP.a_tokens_cache = tokens
        B = NP.Client("B", "bubbleproof-host-b")
        B.login(NP.PHONE_B)
        NP.adb("logcat", "-b", "crash", "-c")
        # floats/tap/dismiss first on a fresh conversation, then the blocked
        # (ColorOS-like) phone with bubbles switched off
        # linkchan: Android 8-10 have no bubbles at all -> only the honest
        # fallback (normal notification, no bubble flag, no crash) + the
        # channel push; 11+ get every bubble case.
        sdk = int((NP.sh("getprop ro.build.version.sdk").strip() or "0"))
        NP.RESULT["setup"]["sdk"] = sdk
        cases = ((case_floats, case_tap, case_dismiss, case_blocked) if sdk >= 30
                 else (case_old_android,)) + (case_channel_push,)
        for fn in cases:
            try:
                fn(B, edge_b)
            except Exception as e:
                NP.RESULT["cases"].append({"id": fn.__name__, "board_rows": [47], "status": "fail",
                                           "checks": [{"check": "case crashed", "ok": False,
                                                       "detail": repr(e)[:400]}]})
                log("case", fn.__name__, "crashed:", repr(e))
    except Exception as e:
        NP.RESULT["setup"]["error"] = repr(e)[:400]
        log("setup failed:", repr(e))
    finally:
        NP.save("logcat.txt", NP.adb("logcat", "-d", "-v", "time", timeout=120))
        NP.save("notif_dump.txt", NP.notif_records()[2][:200000])
    sys.exit(0 if report() else 1)


if __name__ == "__main__":
    main()

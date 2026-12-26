#!/usr/bin/env python3
"""Test Lab Robo: keep test account B "app open" while the phones run.

Why (run 51854908684, 25 Dec): the Robo script calls "Call Proof Test B"
and waits for the live call screen (tl_call_hangup). B had no phone with
the app open and no push device, so the server ended every call at once as
"offline" (CallRecord 249-252: missed/offline) and the screen showed only
"Close". A real callee's open app polls GET circle/calls/incoming, which
records presence (views_c2_calls.is_reachable: seen within PRESENCE_S = 30 s).
This does exactly that poll for B every few seconds, so the call really
rings. It NEVER answers or declines: the call rings until A hangs up, as on
the owner's two-phone test with nobody picking up.

Credentials come from the environment (CALL_PROOF_B_PHONE / _PASSWORD); the
token is masked in the GitHub log; nothing is written to disk. Any error is
printed and the script exits 0 (the Robo verdict decides, never this helper).

usage: callee_keeper.py [--api URL] [--every 8] [--max-seconds 5400]
"""
import argparse
import json
import os
import sys
import time
import urllib.request


def call(api, path, token=None, body=None, timeout=20):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(api.rstrip("/") + path, data=data, method="POST" if data else "GET")
    req.add_header("Accept", "application/json")
    req.add_header("User-Agent", "assisto-testlab-callee-keeper")
    if data:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Token " + token)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, json.loads(r.read() or b"{}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", default=os.environ.get("API_BASE") or "https://api.lifeassisto.com/api/v1")
    ap.add_argument("--every", type=float, default=8.0)
    ap.add_argument("--max-seconds", type=float, default=5400.0)
    a = ap.parse_args(argv)
    phone = os.environ.get("CALL_PROOF_B_PHONE", "")
    pw = os.environ.get("CALL_PROOF_B_PASSWORD", "")
    if not phone or not pw:
        print("callee_keeper: CALL_PROOF_B_* not set - B stays offline (calls end as 'offline')")
        return 0
    try:
        code, j = call(a.api, "/auth/login", body={"identifier": phone, "password": pw})
        tok = j.get("token") or ""
        if code != 200 or not tok:
            print("callee_keeper: B login failed (HTTP %s)" % code)
            return 0
        print("::add-mask::" + tok)
    except Exception as e:  # noqa: BLE001
        print("callee_keeper: B login error %s" % type(e).__name__)
        return 0
    print("callee_keeper: B present (polling circle/calls/incoming every %gs)" % a.every, flush=True)
    end = time.time() + a.max_seconds
    polls = rings = errs = 0
    while time.time() < end:
        try:
            _, j = call(a.api, "/circle/calls/incoming", token=tok)
            polls += 1
            rows = j if isinstance(j, list) else (j.get("calls") or j.get("results") or [])
            if rows:
                rings += 1
                if rings == 1 or rings % 5 == 0:
                    print("callee_keeper: B is being rung (%d poll(s) so far) - not answering" % rings, flush=True)
        except Exception as e:  # noqa: BLE001
            errs += 1
            if errs <= 3:
                print("callee_keeper: poll error %s" % type(e).__name__, flush=True)
        time.sleep(a.every)
    print("callee_keeper: done, %d polls, %d while ringing, %d errors" % (polls, rings, errs))
    return 0


if __name__ == "__main__":
    sys.exit(main())

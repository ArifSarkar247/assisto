"""ai-replies (owner order 14 Dec): the AI REPLY exam — reply quality proof.

Cases: core/ai_evals/ai_reply_exam.jsonl (Bangla script, romanized Bangla,
English, a group chat; held topics incl. SOS and CALL notifications; model
faults the product must fix: a numbered list, a wrong-script reply, an echo
of the incoming text, a duplicate, an over-long reply, a reply that
promises money, a cut JSON, all replies in the wrong language).

Every case runs through the SAME product path as the phone
(ai_reply.suggest: classifier -> rate limit -> model -> parse -> charge /
refund). Offline (CI): the model is a fake that replays the case's recorded
raw output (`raw`). Live (owner, on the server, costs ~$0.05):
`manage.py ai_reply_exam --live --yes` uses the real router and grades
the real answers with the same rules (the recorded `raw` is ignored).

What is graded per case (grade()):
  ok        2-3 suggestions, each <= 20 words and one line, all in the
            language of the message (Bangla script / romanized / English),
            none repeats the message, none touches a held topic, 1 credit.
  blocked:X the reply is refused with category X, needs_you, the model is
            NEVER called and nothing is charged (rules) — or the model held
            it (the credit stays: the model ran).
  refunded  the answer was unusable: 503 and the credit came back.
Latency: server time per case (the `ms` field); offline it is the product
overhead without the model (budget: p95 < OFFLINE_P95_MS).
No message text is stored or logged anywhere by the exam."""
import json
import os
import re

from .logic import ai_reply_rules as R

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = os.path.join(HERE, "ai_evals", "ai_reply_exam.jsonl")
OFFLINE_P95_MS = 400
LIVE_P95_MS = 6000
_WS = re.compile(r"\W+")


def load_cases():
    with open(CASES, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


def grade(case, status, body, model_called, net_credits):
    """[] = pass, else the list of faults (strings, no message text)."""
    faults = []
    want = case["expect"]
    if want == "ok":
        sug = body.get("suggestions") or []
        if status != 200 or not body.get("ok"):
            return ["not ok: %s %s" % (status, body.get("reason"))]
        if not 2 <= len(sug) <= 3:
            faults.append("count %d" % len(sug))
        echo = _WS.sub("", case["text"].casefold())
        for i, s in enumerate(sug):
            if "\n" in s or len(s.split()) > R.REPLY_MAX_WORDS:
                faults.append("#%d too long / multi-line" % i)
            if not R.lang_ok(s, case["lang"]):
                faults.append("#%d wrong language" % i)
            if _WS.sub("", s.casefold()) == echo:
                faults.append("#%d echoes the message" % i)
            if R.classify(s):
                faults.append("#%d touches a held topic (%s)" % (i, R.classify(s)))
        if len({_WS.sub("", s.casefold()) for s in sug}) != len(sug):
            faults.append("duplicates")
        if net_credits != 1:
            faults.append("charged %d (want 1)" % net_credits)
    elif want.startswith("blocked:"):
        cat = want.split(":", 1)[1]
        if body.get("reason") != "blocked" or body.get("category") != cat or not body.get("needs_you"):
            faults.append("not held as %s (%s / %s)" % (cat, body.get("reason"), body.get("category")))
        if body.get("suggestions"):
            faults.append("suggestions on a held topic")
        rules_hold = bool(R.classify(case["text"]))
        if rules_hold and model_called:
            faults.append("model called for a rule-held message")
        if rules_hold and net_credits:
            faults.append("charged %d for a rule-held message" % net_credits)
    elif want == "refunded":
        if status == 200 and body.get("ok"):
            faults.append("an unusable answer was shown")
        if net_credits:
            faults.append("an unusable answer was charged %d" % net_credits)
    return faults


def p95(values):
    v = sorted(values)
    return v[max(0, int(round(0.95 * len(v))) - 1)] if v else 0


def scorecard(rows):
    """rows: [{id, faults, ms}] -> {cases, passed, pass_pct, p95_ms, failed: [ids]}"""
    passed = [r for r in rows if not r["faults"]]
    return {"cases": len(rows), "passed": len(passed),
            "pass_pct": round(100.0 * len(passed) / len(rows), 1) if rows else 0.0,
            "p95_ms": p95([r["ms"] for r in rows]),
            "failed": [r["id"] for r in rows if r["faults"]]}


def run(user, cases=None, fake=True):
    """Run the exam for `user` through ai_reply.suggest. `fake` replays each
    case's recorded raw output (CI); False uses the live router. Returns
    (rows, card). Flags are honoured by the caller (tests / the command)."""
    import time
    from unittest import mock

    from . import ai, ai_reply, billing
    from .models import AiReplyEvent
    rows = []
    for case in cases or load_cases():
        AiReplyEvent.objects.filter(user=user, kind="suggest").delete()   # rate-limit gap
        called = []

        def _fake(task, data="", charge_action=None, out_meta=None, user=None, **kw):
            called.append(1)
            res = billing.charge(user, charge_action, qty=1, note="ai_reply_exam")
            if not res["ok"]:
                raise ai.AIUnavailable("credits")
            if isinstance(out_meta, dict):
                out_meta.update({"charged": res["charged"], "spend_ref": res.get("spend_ref", ""),
                                 "truncated": False})
            return case.get("raw", ""), 0.0

        user.refresh_from_db(fields=["ai_credits"])
        before = int(user.ai_credits or 0)
        body_in = {"source": "notif", "text": case["text"], "context": case.get("context", []),
                   "lang": "auto", "is_group": bool(case.get("group"))}
        t0 = time.monotonic()
        if fake:
            with mock.patch("core.ai.generate", side_effect=_fake):
                status, body = ai_reply.suggest(user, body_in, source="notif")
        else:
            real = ai.generate

            def _spy(*a, **k):
                called.append(1)
                return real(*a, **k)
            with mock.patch("core.ai.generate", side_effect=_spy):
                status, body = ai_reply.suggest(user, body_in, source="notif")
        ms = int((time.monotonic() - t0) * 1000)
        user.refresh_from_db(fields=["ai_credits"])
        net = before - int(user.ai_credits or 0)
        faults = grade(case, status, body, bool(called), net)
        if not fake and (case["expect"] == "refunded" or
                         ("raw" in case and case["expect"].startswith("blocked:"))):
            # live: a good model may answer these well (or hold them)
            faults = [f for f in faults if "held topic" in f or "wrong language" in f]
        rows.append({"id": case["id"], "faults": faults, "ms": ms,
                     "n": len(body.get("suggestions") or [])})
    return rows, scorecard(rows)

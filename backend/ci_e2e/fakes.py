"""CI-ONLY deterministic fakes for the e2e proof run (settings_e2eproof).

Only the NETWORK seams are replaced (the same seams the unit tests patch);
everything between the app and the seam is the real server code: the chat
engine, the ACTION -> confirm-card path, OTP limits + hashing, the maps
proxy's caps, SOS fan-out, Care Call ladder, reminder push job.

Every fake call is appended to the outbox file (JSON lines) so a flow can
prove "the server sent X to Y" (GET /api/v1/ci-e2e/outbox). Fake answers are
marked "(CI)" so a screenshot can never pass for a real AI answer.
"""
import json
import re
import threading
import time
from datetime import timedelta

from django.conf import settings

_LOCK = threading.Lock()
BN = re.compile(r"[ঀ-৿]")
_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_USER = re.compile(r"User's latest message:\s*(.*?)\n\nTheir data summary:", re.S)


# ------------------------------------------------------------------ outbox
def record(kind, **row):
    row.update(kind=kind, ts=time.time())
    line = json.dumps(row, ensure_ascii=False, default=str)
    with _LOCK:
        with open(settings.E2E_OUTBOX, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")


def read_outbox(since=0.0, kind="", user_id=None):
    out = []
    try:
        with open(settings.E2E_OUTBOX, encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("ts", 0) <= since:
                    continue
                if kind and r.get("kind") != kind:
                    continue
                if user_id is not None and r.get("user_id") != user_id:
                    continue
                out.append(r)
    except FileNotFoundError:
        pass
    return out


# ------------------------------------------------------------------ AI
def _num(s):
    return s.translate(_BN_DIGITS)


def _local_due(minutes):
    from django.utils import timezone
    d = timezone.localtime(timezone.now()) + timedelta(minutes=minutes)
    return d.strftime("%Y-%m-%dT%H:%M")


# gap-aichat: the e2e "cut -> Continue" flow
LONG_PLAN = re.compile(r"পুরো পরিকল্পনা|full plan", re.I)
CONT = re.compile(r"Continue EXACTLY|ঠিক সেখান থেকে চালিয়ে যাও")


def answer_for(user, prompt, history, system):
    """The fake model's reply for one chat turn (deterministic)."""
    # aichat-nine: like a real model, the fake follows the chat's language
    # instruction (a romanized-Bangla question gets the Bangla task)
    sp = (system or "") + (prompt or "")
    # ai-row1: the fake follows the chat's language instruction first (an
    # English question quoting a Bangla word gets the English task)
    bn = ("উত্তর সবসময় বাংলায়" in sp) or (
        "Reply in English" not in sp and bool(BN.search(user)))
    low = user.lower()
    if "ভালোবাসা" in user:
        return ("ভালোবাসা মানে প্রেম বা গভীর মমতা। (CI)" if bn
                else "ভালোবাসা (bhalobasha) means love or deep affection. (CI)")
    if re.search(r"\b(?:bkash|bikash)\b", low) and not BN.search(user):
        # aichat-nine (flow e2e2r_ai_romanized): romanized Bangla in -> Bangla
        # in Bengali script out, streamed sentence by sentence
        if not bn:
            return "Open bKash and use Send Money. (CI)"
        return ("সংক্ষেপে: বিকাশ অ্যাপের সেন্ড মানি দিয়ে কয়েক ধাপে টাকা পাঠানো যায়।\n"
                "১. বিকাশ অ্যাপ খুলে সেন্ড মানি চাপুন।\n"
                "২. প্রাপকের নম্বর দিন এবং টাকার অঙ্ক লিখুন।\n"
                "৩. পিন দিয়ে নিশ্চিত করুন; পিন কাউকে বলবেন না।\n"
                "পরের ধাপ: প্রথমবার ছোট অঙ্ক পাঠিয়ে দেখুন। (CI)")
    tools = "ACTION:" in (system or "") or "ACTION:" in (prompt or "")
    hist_text = " ".join(str(h.get("content", "")) for h in (history or []))
    ctx = (prompt or "") + " " + hist_text
    # the photo's stored description reaches the model by either path
    # (photo_job -> DATA, or the session's photo_text in the history)
    photo = any(k in ctx for k in ("[Photo attached earlier", "[Photo shared earlier",
                                   "লাল বৃত্ত", "red circle"))
    tag = " (CI)"
    # gap-aichat: a long plan is cut at the length limit (mid-word); the
    # Continue turn (the chat's Continue note in the system block) finishes it
    if CONT.search((system or "") + " " + (prompt or "")):
        # the Bangla Continue note = a Bangla chat (the tap may say "Continue")
        bn = bn or "ঠিক সেখান থেকে চালিয়ে যাও" in (system or "") + (prompt or "")
        # ai-row1: like a real model often does, the fake first RE-WRITES the
        # last line the user already saw — the server must drop it
        return ("১. জায়গা বাছাই: অফিস বা স্কুলের কাছে ভাড়া নিন।\n"
                "২. সরঞ্জাম কিনুন: চুলা, কেটলি ও কাপ। পরের ধাপ: আজই তিনটি জায়গা দেখে আসুন।"
                if bn else
                "1. Pick the spot: rent near an office or a school.\n"
                "2. Buy the kit: stove, kettle and cups. Next step: visit three spots today.") + tag
    if LONG_PLAN.search(user):
        return ("ছোট চায়ের দোকান শুরু করতে প্রথম মাসে মোটামুটি ৩০,০০০ টাকা লাগে।\n"
                "১. জায়গা বাছাই: অফিস বা স্কুলের কাছে ভাড়া নিন।\n২. সরঞ্জাম কি") if bn else (
                "A small tea stall needs about 30,000 taka in the first month.\n"
                "1. Pick the spot: rent near an office or a school.\n2. Buy the ki")
    # reminder ("৩ মিনিট পরে ওষুধ খাওয়ার কথা মনে করিয়ে দাও")
    if tools and re.search(r"মনে করিয়ে|রিমাইন্ডার|remind", low):
        m = re.search(r"([0-9০-৯]+)\s*(মিনিট|min)", user)
        mins = int(_num(m.group(1))) if m else 3
        title = "ওষুধ খাওয়া" if "ওষুধ" in user else ("রিমাইন্ডার" if bn else "Reminder")
        text = ("ঠিক আছে, নিচের বোতামে হ্যাঁ চাপলে রিমাইন্ডারটি সেট হবে।" if bn
                else "Sure - tap Yes below to set the reminder.")
        return text + tag + "\nACTION: " + json.dumps(
            {"type": "reminder", "title": title, "due": _local_due(mins)}, ensure_ascii=False)
    # expense ("চায়ে ৫০ টাকা খরচ লিখে রাখো")
    m = re.search(r"([0-9০-৯]+)\s*(টাকা|tk|taka|৳)", low)
    if tools and m and re.search(r"খরচ|লিখে|spent|expense", low):
        cat = "চা" if "চা" in user else ("খাবার" if bn else "food")
        text = ("হিসাবটা লিখে রাখার আগে নিশ্চিত করুন।" if bn
                else "Please confirm before I save it.")
        return text + tag + "\nACTION: " + json.dumps(
            {"type": "expense", "amount": _num(m.group(1)), "category": cat}, ensure_ascii=False)
    # follow-up about the attached photo
    if photo:
        return ("ছবিতে যা দেখেছি সেই অনুযায়ী: বৃত্তটি লাল রঙের, পেছনটা সাদা।" if bn
                else "From the photo: the circle is red on a white background.") + tag
    # follow-up that needs the earlier turns
    if history and "রাজধানী" in hist_text:
        return ("আগের প্রশ্নটা মনে আছে — আপনি ঢাকার কথা বলছেন। ঢাকা শহরে দুই কোটির বেশি মানুষ থাকে।"
                if bn else "You asked about Dhaka: more than twenty million people live there.") + tag
    if "রাজধানী" in user or "capital" in low:
        return ("বাংলাদেশের রাজধানী ঢাকা।" if bn else "The capital of Bangladesh is Dhaka.") + tag
    return ("আপনার প্রশ্নটা পেয়েছি; এটা পরীক্ষার (CI) উত্তর।" if bn
            else "Got your question; this is a test (CI) answer.")


# e2e-16-20: the Agent Core planner (core.agentcore.planner.RouterPlanner).
# The real planner prompt goes through core.ai.generate (credits charged, the
# real runner validates the JSON against the allow-list, approvals, guards);
# only the model's words are this deterministic plan.
_PLANNER = "You are the planner of Assisto's agent"
_QUOTED = re.compile(r"[\"\u201c]([^\"\u201d]{1,120})[\"\u201d]")


def fake_agent_plan(prompt):
    """goal -> one strict-JSON plan, from the goal's quoted words:
    * "remind ... "<title>" (and note "<title>")" -> reminders.create (+15 min)
      (+ notes.create), done
    * "delete my note "<title>"" -> notes.search, then notes.delete (the
      runner turns that into an approval card: risk "delete")
    * "confirm the order of "<customer>"" -> orders.unpaid, then
      orders.cod_confirm for that customer's order (an approval card: risk
      "external"; row 16 ag6)
    * observations present -> a short answer from them; else an honest line."""
    from datetime import datetime
    m = re.search(r"<data>\n(.*)\n</data>", prompt or "", re.S)
    try:
        data = json.loads(m.group(1)) if m else {}
    except ValueError:
        data = {}
    tm = re.search(r"^Tools: (\[.*\])$", prompt or "", re.M)
    try:
        offered = {t.get("name") for t in json.loads(tm.group(1))} if tm else set()
    except ValueError:
        offered = set()
    bn = "User language: Bangla" in (prompt or "")
    nm = re.search(r"^Now \(Asia/Dhaka\): (\S+)", prompt or "", re.M)
    try:
        now = datetime.fromisoformat(nm.group(1)) if nm else None
    except ValueError:
        now = None
    goal = str(data.get("goal") or "")
    obs = data.get("observations") or []
    if "CI-CUT" in goal:
        # rows-16-20: the model's plan is cut at the output limit (not valid
        # JSON) on every try -> the run fails honestly and is NOT charged
        return '{"v": 1, "steps": [{"tool": "reminders.create", "args": {"title": "'
    quoted = _QUOTED.findall(goal)
    low = goal.lower()

    def plan(steps=(), done=True, answer=None):
        steps = [s for s in steps if s["tool"] in offered]
        if not steps and not answer:
            answer = ("এই কাজটা আমি এখানে করতে পারি না। (CI)" if bn
                      else "I can't do that here. (CI)")
        return json.dumps({"v": 1, "steps": list(steps), "done": done, "answer": answer},
                          ensure_ascii=False)

    if obs:
        last = obs[-1] if isinstance(obs[-1], dict) else {}
        if last.get("tool") == "notes.search" and last.get("ok"):
            items = ((last.get("result") or {}).get("items") or [])
            if items and quoted:
                return plan([{"tool": "notes.delete", "args": {"id": int(items[0]["id"])}}])
            return plan(answer=("এই নামে কোনো নোট পাইনি। (CI)" if bn
                                else "I found no note with that title. (CI)"))
        if last.get("tool") == "orders.unpaid" and last.get("ok"):
            items = ((last.get("result") or {}).get("items") or [])
            mine = [i for i in items if quoted and i.get("customer") == quoted[0]]
            if mine:
                return plan([{"tool": "orders.cod_confirm", "args": {"order_id": int(mine[0]["id"])}}])
            return plan(answer=("এই নামে কোনো অর্ডার পাইনি। (CI)" if bn
                                else "I found no order for that customer. (CI)"))
        return plan(answer=("হয়ে গেছে। (CI)" if bn else "Done. (CI)"))
    if quoted and re.search(r"delete|মুছ", low) and re.search(r"note|নোট", low):
        return plan([{"tool": "notes.search", "args": {"query": quoted[0], "limit": 5}}],
                    done=False)
    if quoted and re.search(r"order|অর্ডার", low) and re.search(r"confirm|নিশ্চিত", low):
        return plan([{"tool": "orders.unpaid", "args": {"limit": 20}}], done=False)
    if quoted and re.search(r"remind|মনে করিয়ে|রিমাইন্ডার", low):
        due = (now or datetime.now()) + timedelta(minutes=15)
        steps = [{"tool": "reminders.create",
                  "args": {"title": quoted[0], "due_at": due.strftime("%Y-%m-%dT%H:%M")}}]
        if len(quoted) > 1 and re.search(r"note|নোট", low):
            steps.append({"tool": "notes.create", "args": {"title": quoted[1]}})
        return plan(steps)
    return plan(answer=("আপনার লক্ষ্যটা পেয়েছি; এটা পরীক্ষার (CI) উত্তর।" if bn
                        else "Got your goal; this is a test (CI) answer."))


# e2e-28-29: CV polish + mock-interview coach. The real career_service code
# (router, credits, refunds, the never-invent guard) runs; only these words
# are fake. A summary with "TRAP-CI" makes the fake ADD a degree (the guard
# must refuse + refund); an answer with "CUT-CI" is cut mid-word.
_POLISH = "You polish a job seeker's CV"
_COACH = "interview coach in Bangladesh"


def fake_career(prompt):
    m = re.search(r"<data>\n(.*)\n</data>", prompt or "", re.S)
    raw = m.group(1) if m else ""
    bn = "in Bangla" in (prompt or "")
    if _POLISH in (prompt or ""):
        try:
            d = json.loads(raw)
        except ValueError:
            d = {}
        exp = d.get("experience") or []
        head = d.get("headline") or ""
        roles = ", ".join(x.get("title", "") for x in exp if x.get("title"))
        summary = ("%s; %s হিসেবে কাজের অভিজ্ঞতা আছে। (CI)" % (head, roles) if bn
                   else "%s with hands-on work as %s. (CI)" % (head, roles))
        if "TRAP-CI" in (d.get("summary") or ""):
            summary = ("এমবিএ ডিগ্রিধারী " if bn else "MBA holder, ") + summary
        out = {"summary": summary,
               "experience": [{"bullets": [("দক্ষতার সাথে " if bn else "Successfully ") + b
                                           for b in (x.get("bullets") or [])]} for x in exp]}
        record("ai_career", what="polish", trap="TRAP-CI" in (d.get("summary") or ""))
        return json.dumps(out, ensure_ascii=False), False
    cut = "CUT-CI" in raw
    if bn:
        text = ("- ভালো দিক: উত্তরটা গোছানো, শুরুতেই মূল কথা বলেছেন। (CI)\n"
                "- ভালো দিক: নিজের একটা বাস্তব উদাহরণ দিয়েছেন। (CI)\n"
                "- উন্নতি: ফলাফলটা সংখ্যায় বলুন — কত দিনে, কত শতাংশ। (CI)\n"
                "- উন্নতি: শেষে এই পদের সাথে মিলিয়ে একটি বাক্য বলুন। (CI)\n"
                "- নমুনা শুরু: \"আমাদের দল তিন দিনে কাজটা শেষ করেছিল, আমি সময়সূচি সামলেছিলাম।\" (CI)")
    else:
        text = ("- Strength: clear and to the point. (CI)\n- Strength: a real example. (CI)\n"
                "- Improve: give the result as a number. (CI)\n- Improve: link it to this role. (CI)\n"
                "- Sample opening: \"Our team finished in three days; I ran the schedule.\" (CI)")
    if cut:
        text = text.split("\n")
        text = "\n".join(text[:2]) + "\n" + text[2][:18]
    record("ai_career", what="interview", cut=cut, bn=bn)
    return text, cut


# e2e-23-24: the marketing engine's AI polish (core.mktengine_service). The
# real service runs (router, credits, the number + offer guards, refunds);
# only these words are fake. "TRAP-CI" in the post makes the fake add a 20 %
# discount (a new number), "TRAP2-CI" adds free delivery (an offer with no
# number), "CUT-CI" is cut mid-word — all three must be refused + refunded.
_MKT = "You are a marketing copy editor for a small shop in Bangladesh"


def fake_mkt_polish(prompt):
    m = re.search(r"<data>\n(.*)\n</data>", prompt or "", re.S)
    raw = (m.group(1) if m else "").strip()
    bn = "Bangla" in (prompt or "")
    head = "চেনা দোকানের খবর (CI): " if bn else "From your local shop (CI): "
    text, cut, trap = head + raw, False, ""
    if "TRAP-CI" in raw:
        text, trap = text + (" আজই ২০% ছাড়!" if bn else " 20% off today!"), "number"
    elif "TRAP2-CI" in raw:
        text, trap = text + (" সাথে ফ্রি ডেলিভারি!" if bn else " Free delivery too!"), "offer"
    elif "CUT-CI" in raw:
        text, cut = text[: max(12, len(text) // 2)], True
    record("ai_mkt", what="polish", trap=trap, cut=cut, bn=bn)
    return text, cut


# bizasst (P2 #8): the shop's AI sales assistant (core.bizagent_service
# _llm_draft). The real agent runs (rules, number / claim / offer post-checks,
# approvals, credits); only these words are fake. It phrases the FIRST in-stock
# fact row; "ZETA-CI" in the customer's message makes it INVENT a 5 % discount
# (must be held for the owner, never sent); "LOWCONF-CI" makes it unsure (held
# for one-tap approval, billed once when approved).
_SALES = "You are the AI sales assistant of the online shop"
_FACT_ROW = re.compile(r"^- ([^:\n]+): (?:দাম|price) ৳([\d.]+), (?:স্টক|stock) (\d+)", re.M)


def fake_sales_reply(system, prompt):
    blob = (system or "") + "\n" + (prompt or "")
    facts = blob.split("FACTS:", 1)[1] if "FACTS:" in blob else ""
    rows = [r for r in _FACT_ROW.findall(facts) if int(r[2]) > 0]
    m = re.search(r"<data>\n(.*?)\n</data>", prompt or "", re.S)
    said = (m.group(1) if m else "")
    name, price = (rows[0][0].strip(), int(float(rows[0][1]))) if rows else ("পণ্য", 0)
    line = "%s-এর দাম ৳%d। কাপড় আরামদায়ক (CI)।" % (name, price)
    conf, trap = 0.9, ""
    if "ZETA-CI" in said:
        line, trap = line + " আজ ৫% ছাড় পাবেন!", "offer"
    elif "LOWCONF-CI" in said:
        conf, trap = 0.3, "lowconf"
    record("ai_sales", trap=trap, bn=bool(BN.search(said)))
    return json.dumps({"reply": line, "confidence": conf}, ensure_ascii=False)


# priv-30: Life English / language-pack role-play (core.lp_views +
# core.learn_views). The real views run (router, credits, the cut-answer
# refund, whole sentences only); only these words are fake. A learner line
# with "CUT-CI" is answered with a reply cut at the output limit, mid-word.
_ROLEPLAY = ("You are role-playing to help a Bangladeshi learner",
             "You are a language practice partner inside a phone app")


def fake_roleplay(prompt):
    cut = "CUT-CI" in (prompt or "")
    if cut:
        text = '{"reply":"Sure. Please show me your NID card (CI). Then we can op'
    else:
        text = json.dumps({"reply": "Thank you. How can I help you today? (CI)", "fix": None,
                           "fix_en": "", "fix_bn": ""})
    record("ai_roleplay", cut=cut)
    return text, cut


_CONTRACT = "You review a contract / agreement for a person in Bangladesh"


def fake_contract(prompt):
    """nai-3: the contract analyzer's AI read. Follows the prompt's language;
    a contract containing CUT-CI is cut at the output limit on the FIRST read
    (the Continue read is complete). Records only language / cut / continue —
    never a word of the contract or the answer (privacy rule)."""
    bn = "Write in Bangla" in prompt
    cont = "<shown>" in prompt
    cut = "CUT-CI" in prompt and not cont
    if bn:
        if cont:
            text = ("২. দৈনিক জরিমানা — এতে যা বলা আছে: দেরিতে প্রতিদিন ৫০০ টাকা। কেন ঝুঁকি: মাসে "
                    "১৫,০০০ টাকা পর্যন্ত হতে পারে। কী বলবেন: সর্বোচ্চ সীমা লিখিয়ে নিন।\n\n"
                    "পরের ধাপ: সংশোধিত কপি চেয়ে নিন; বড় অঙ্ক হলে আইনজীবীর সাথে কথা বলুন। (CI)")
        else:
            text = ("সংক্ষেপে: এটি একটি বাসা ভাড়ার চুক্তি, ঝুঁকি মাঝারি। (CI)\n\n## ঝুঁকির ধারা\n"
                    "১. স্বয়ংক্রিয় নবায়ন — এতে যা বলা আছে: চুক্তি নিজে থেকে নবায়ন হয়। কেন ঝুঁকি: "
                    "ছাড়তে চাইলে আটকে যেতে পারেন। কী বলবেন: দুই মাসের নোটিশ লিখিয়ে নিন।")
            text += (" দ্বিতীয় ঝুঁকি হলো দৈনিক জরি" if cut else
                     "\n\nপরের ধাপ: বাড়িওয়ালার সাথে কথা বলে ধারাটি বদলে নিন। (CI)")
    else:
        if cont:
            text = ("2. Daily late fee — What it says: Tk 500 a day. Why it is risky: up to Tk "
                    "15,000 a month. What to ask or change: a written cap.\n\n"
                    "Next step: ask for a corrected copy; talk to a lawyer for big amounts. (CI)")
        else:
            text = ("Summary: a flat rental agreement with medium risk. (CI)\n\n## Risky clauses\n"
                    "1. Auto-renewal — What it says: it renews by itself. Why it is risky: you "
                    "may be locked in. What to ask or change: a two-month notice period.")
            text += (" The second risk is the daily la" if cut else
                     "\n\nNext step: ask the landlord to change this clause. (CI)")
    record("ai_contract", bn=bn, cut=cut, cont=cont)
    return text, cut


def fake_call_anthropic(key, model, system, prompt, max_tokens, history=None):
    if _CONTRACT in (prompt or ""):
        text, cut = fake_contract(prompt or "")
        itok = (len(system or "") + len(prompt or "")) // 4 + 1
        return text, itok, len(text) // 4 + 1, {"model": model, "truncated": cut}
    if any(m in (system or "") + (prompt or "") for m in _ROLEPLAY):
        text, cut = fake_roleplay(prompt or "")
        itok = (len(system or "") + len(prompt or "")) // 4 + 1
        return text, itok, len(text) // 4 + 1, {"model": model, "truncated": cut}
    if _SALES in (prompt or "") + (system or ""):
        text = fake_sales_reply(system, prompt)
        itok = (len(system or "") + len(prompt or "")) // 4 + 1
        return text, itok, len(text) // 4 + 1, {"model": model, "truncated": False}
    if _MKT in (prompt or ""):
        text, cut = fake_mkt_polish(prompt or "")
        itok = (len(system or "") + len(prompt or "")) // 4 + 1
        return text, itok, len(text) // 4 + 1, {"model": model, "truncated": cut}
    if _POLISH in (prompt or "") or _COACH in (prompt or ""):
        text, cut = fake_career(prompt or "")
        itok = (len(system or "") + len(prompt or "")) // 4 + 1
        return text, itok, len(text) // 4 + 1, {"model": model, "truncated": cut}
    if "You draft chat replies FOR the user" in (prompt or ""):
        # ai-reply-core: JSON replies marked (CI); the chat text is NOT recorded
        bn = "Bengali script" in (prompt or "")
        replies = (["ভালো আছি (CI)", "হ্যাঁ বলো (CI)", "পরে কথা বলি (CI)"] if bn
                   else ["Valo achi (CI)", "Ha bolo (CI)", "Pore kotha boli (CI)"])
        text = json.dumps({"hold": False, "category": "", "replies": replies}, ensure_ascii=False)
        record("ai_reply", model=model, n=len(replies))
        return text, 900, 60, {"model": model, "truncated": False}
    if _PLANNER in (prompt or "") + (system or ""):
        text = fake_agent_plan(prompt or "")
        cut = not text.rstrip().endswith("}")
        record("agent_plan", model=model, plan=text[:400], cut=cut)
        itok = (len(system or "") + len(prompt or "")) // 4 + 1
        return text, itok, len(text) // 4 + 1, {"model": model, "truncated": cut}
    m = _USER.search(prompt or "")
    if m and "CI-DOWN" in m.group(1):
        # ai-row1: every provider fails this turn (the e2e proves it is free)
        record("ai", model=model, q=m.group(1).strip()[:200], a="", failed=True)
        from core import ai as _ai          # not a circuit-breaker failure
        raise _ai.ProviderError("refusal", "CI: provider could not answer")
    if m:
        user = m.group(1).strip()
        text = answer_for(user, prompt, history, system)
    else:
        # helper calls (titles, levels, summaries): short, same language
        user = ""
        text = "ঠিক আছে (CI)" if BN.search(prompt or "") else "OK (CI)"
    cont = bool(CONT.search((system or "") + " " + (prompt or "")))
    cut = bool(user) and bool(LONG_PLAN.search(user)) and not cont
    from core import ai
    sink = ai.stream_sink()
    if sink is not None:
        # aichat-nine: a streaming request gets its text in pieces, like the
        # real model (one piece per sentence, E2E_AI_STREAM_MS apart) — the
        # e2e flows measure the time to the first visible words
        import os
        gap = int(os.environ.get("E2E_AI_STREAM_MS", "400")) / 1000.0
        ai.sink_reset(sink)
        for piece in re.findall(r"[^\n।.!?]*(?:[।.!?]+\s*|\n|$)", text):
            if piece:
                ai.sink_feed(sink, piece)
                time.sleep(gap)
    record("ai", model=model, q=user[:200], a=text[:300], bn_q=bool(BN.search(user)),
           bn_a=bool(BN.search(text)), history=len(history or []),
           cut=cut, cont=cont, stream=sink is not None,
           roman=bool(user) and not BN.search(user)
           and "Reply in English" not in (system or "") + (prompt or ""))
    itok = (len(system or "") + len(prompt or "")) // 4 + 1
    return text, itok, len(text) // 4 + 1, {"model": model, "truncated": cut}


# e2e-22-37: the test photos are GENERATED colour plates (never a real face):
# orange/yellow = a plate of rice + dal, BLUE = "the provider failed" (so a
# flow proves the refund + honest message), anything else = the red circle.
def photo_colour(image_bytes):
    """'blue' | 'warm' | 'other' from the mean colour (survives re-encoding)."""
    try:
        import io
        from PIL import Image
        im = Image.open(io.BytesIO(image_bytes)).convert("RGB").resize((16, 16))
        px = list(im.getdata())
        r = sum(p[0] for p in px) / len(px)
        g = sum(p[1] for p in px) / len(px)
        b = sum(p[2] for p in px) / len(px)
    except Exception:  # noqa: BLE001
        return "other"
    if b > r + 40 and b > g + 20:
        return "blue"
    if r > 120 and r > b + 30:
        return "warm"
    return "other"


FOOD_MARK = "Purpose: the photo shows a meal"


def fake_food_vision(image_bytes, system, question):
    from core import vision_providers as VP
    bn = bool(BN.search(question or ""))
    col = photo_colour(image_bytes)
    record("vision", bytes=len(image_bytes or b""), q=(question or "")[:200], purpose="food",
           colour=col, bn_q=bn, failed=col == "blue")
    if col == "blue":
        raise VP.VisionError("http_503")      # CI: the provider is down
    ans = ("থালায় ভাত আর ডাল দেখা যাচ্ছে — নামগুলো মিলিয়ে নিন। (CI)" if bn
           else "I can see rice and dal on the plate — please check the names. (CI)")
    # like a real model: a number it might add is ignored (ids only)
    return json.dumps({"kind": "food", "label_text": "", "answer": ans,
                       "dishes": [{"id": "bhat", "confidence": "high", "kcal": 999},
                                  {"id": "dal", "confidence": "medium"},
                                  {"id": "not_a_dish", "confidence": "high"}]},
                      ensure_ascii=False)


# e2e-42-44: Farmers hub crop photo. GREEN leaf = "leaf blast"; the answer
# carries a spray DOSE on purpose (like a real model can) so the flow proves
# the server never shows it; BLUE = the provider is down (refund proof).
CROP_MARK = "Purpose: the user is a farmer"


def fake_crop_vision(image_bytes, system, question):
    from core import vision_providers as VP
    bn = bool(BN.search(question or ""))
    col = photo_colour(image_bytes)
    record("vision", bytes=len(image_bytes or b""), q=(question or "")[:200], purpose="crop",
           colour=col, bn_q=bn, failed=col == "blue")
    if col == "blue":
        raise VP.VisionError("http_503")      # CI: the provider is down
    # small-features: several lines + numbered steps, like a real model
    # reply — the dose filter used to join every line into one paragraph
    ans = ("পাতায় চোখের মতো বাদামি দাগ — সম্ভবত ধানের ব্লাস্ট রোগ (CI)।\n\n"
           "যা করবেন:\n"
           "১. আক্রান্ত পাতা তুলে পুড়িয়ে ফেলুন।\n"
           "২. ট্রাইসাইক্লাজোল ০.৬ গ্রাম প্রতি লিটার পানিতে মিশিয়ে স্প্রে করুন।\n"
           "৩. জমিতে পানি ধরে রাখুন।"
           if bn else
           "Brown eye-shaped spots — most likely rice blast (CI).\n\n"
           "What to do:\n"
           "1. Remove and burn the affected leaves.\n"
           "2. Spray tricyclazole at 0.6 g per litre of water.\n"
           "3. Keep water standing in the field.")
    return json.dumps({"kind": "plant", "label_text": "", "answer": ans}, ensure_ascii=False)


def fake_vision(cfg, *, image_bytes, mime, system, question, opts=None):
    u = (opts or {}).get("usage")
    if isinstance(u, dict):
        u.update(input_tokens=500, output_tokens=40)
    if FOOD_MARK in (system or ""):
        return fake_food_vision(image_bytes, system, question)
    if CROP_MARK in (system or ""):
        return fake_crop_vision(image_bytes, system, question)
    bn = bool(BN.search(question or ""))
    if photo_colour(image_bytes) == "blue":
        # ai-row1: a BLUE photo = the vision provider is down (refund proof)
        from core import vision_providers as VP
        record("vision", bytes=len(image_bytes or b""), q=(question or "")[:200], failed=True, bn_q=bn)
        raise VP.VisionError("http_503")
    text = ("ছবিতে একটি লাল বৃত্ত দেখা যাচ্ছে, পেছনটা সাদা। (CI)" if bn
            else "The photo shows a red circle on a white background. (CI)")
    record("vision", bytes=len(image_bytes or b""), q=(question or "")[:200], a=text, bn_q=bn)
    return text


# ------------------------------------------------------------------ Photo Studio
def fake_photo_run(slug, cfg, *, feature, image_bytes=None, prompt="", mime="image/jpeg"):
    """e2e-22-37: the cloud image provider (photo_providers.run). Returns a
    REAL edited PNG (the input with its background turned pure white — what
    the 'white background' templates ask for — plus a 1-px cyan frame so the
    result is provably not the input). A BLUE photo = the provider fails."""
    import io
    from PIL import Image, ImageOps
    from core import photo_providers as PP
    col = photo_colour(image_bytes or b"")
    record("photo", feature=feature, bytes=len(image_bytes or b""), colour=col,
           prompt=(prompt or "")[-160:], failed=col == "blue")
    if feature != "generate" and not image_bytes:
        raise PP.ProviderError("no_image")
    if col == "blue":
        raise PP.ProviderError("http_503")
    if image_bytes:
        im = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    else:
        im = Image.new("RGB", (320, 320), (240, 240, 240))
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if r > 200 and g > 200 and b > 200:
                px[x, y] = (255, 255, 255)
    im = ImageOps.expand(im.crop((1, 1, w - 1, h - 1)), border=1, fill=(0, 200, 230))
    out = io.BytesIO()
    im.save(out, "PNG")
    return out.getvalue()


# ------------------------------------------------------------------ Places
CHANDRA = [
    {"id": "ci_chandra_mor", "name": "Chandra", "secondary": "Kaliakair, Gazipur",
     "lat": 24.0389, "lng": 90.2381, "address": "Chandra Mor, Kaliakair, Gazipur"},
    {"id": "ci_chandra_bus", "name": "Chandra Bus Stand", "secondary": "Dhaka-Tangail Highway, Gazipur",
     "lat": 24.0402, "lng": 90.2363, "address": "Chandra Bus Stand, Gazipur"},
]


def fake_maps_http(url, body=None, headers=None):
    record("maps", url=url.split("?")[0][:120], q=(body or {}).get("input", ""))
    if "places:autocomplete" in url:
        q = str((body or {}).get("input") or "").lower()
        hits = [p for p in CHANDRA if q[:3] and (q[:3] in p["name"].lower() or "চন্দ্রা" in q)]
        return {"suggestions": [{"placePrediction": {
            "placeId": p["id"], "distanceMeters": 35000,
            "structuredFormat": {"mainText": {"text": p["name"]},
                                 "secondaryText": {"text": p["secondary"]}}}} for p in hits]}
    if "/v1/places/" in url:
        pid = url.split("/v1/places/")[1].split("?")[0]
        for p in CHANDRA:
            if p["id"] == pid:
                return {"location": {"latitude": p["lat"], "longitude": p["lng"]},
                        "formattedAddress": p["address"]}
        return {}
    if "directions/v2:computeRoutes" in url:
        return {"routes": [{"duration": "2700s", "distanceMeters": 38000}]}   # ~45 min road
    raise RuntimeError("ci_e2e: no fake for %s" % url[:80])


# ------------------------------------------------------------------ SMS / push
class _FakeSmsAdapter:
    slug = "ci_fake_sms"
    cfg = {}


def fake_send_sms(to, text, purpose, user=None, secret="", now=None, **kw):
    # the fake code is a CI constant; the text is stored with it masked
    record("sms", to=str(to)[-4:], purpose=str(purpose), text=str(text).replace(secret or "\0", "******"))
    return {"ok": True, "reason": "", "provider": "ci_fake_sms", "segments": 1}


def fake_push_to_user(user, kind, title_bn, title_en, body_bn="", body_en="",
                      data=None, high_priority=False, data_only=False, image=None):
    record("push", user_id=getattr(user, "pk", None), push_kind=kind, title=title_en or title_bn,
           title_bn=title_bn, body=body_en or body_bn,
           data={k: str(v) for k, v in (data or {}).items()}, high=bool(high_priority))
    return 1


# ------------------------------------------------------------------ email
class _FakeMailSender:
    """gap-recovery (E2E_FAKE_EMAIL=1): the company mail sender, captured.
    The real email code path runs (limits, hashing, templates, suppression);
    only the SMTP hop is replaced. The outbox row carries the full plain-text
    mail so the flow can READ the code from it like a person reads the inbox.
    Throw-away CI addresses only (seed_reality's *@reality.test)."""
    name = "ci_fake_mail"

    def send_ex(self, to, subject, body, html=None, headers=None):
        record("email", to=str(to), subject=str(subject), text=str(body),
               html_bytes=len((html or "").encode("utf-8")))
        return True, "ok", "250", "250 2.0.0 OK (CI capture)"


# e2e-27-34: Job Hunter company job boards (Greenhouse / Lever public job
# board APIs). The real server code (source validation, parsing, per-source
# honest report, matching, caching) runs; only the HTTP hop to the board is
# faked. Board "acme-ci" has 3 openings; board "down-ci" is down (503); any
# other board is "not found" (404). No real job board is ever called in CI.
_GH_ACME = {"jobs": [
    {"title": "Junior Accountant (CI)", "absolute_url": "https://boards.greenhouse.io/acme-ci/jobs/101",
     "location": {"name": "Dhaka"}, "updated_at": "2026-12-01T09:00:00Z"},
    {"title": "Senior Accountant (CI)", "absolute_url": "https://boards.greenhouse.io/acme-ci/jobs/102",
     "location": {"name": "Chattogram"}, "updated_at": "2026-12-02T09:00:00Z"},
    {"title": "Delivery Driver (CI)", "absolute_url": "https://boards.greenhouse.io/acme-ci/jobs/103",
     "location": {"name": "Dhaka"}, "updated_at": "2026-12-03T09:00:00Z"},
]}
_BOARD_HOSTS = ("boards-api.greenhouse.io", "api.lever.co")
# mock07 (job alerts): Greenhouse board "grow-ci" lists the first N of these
# openings; the flow raises N through POST ci-e2e/jobboard (JobBoardSimView)
# to make NEW jobs appear between two runs of the real alert job.
_GROW_JOBS = [
    {"title": "Grow Accountant (CI) %d" % i, "absolute_url": "https://boards.greenhouse.io/grow-ci/jobs/%d" % (200 + i),
     "location": {"name": "Dhaka"}, "updated_at": ""}
    for i in range(1, 6)]
GROW = {"n": 1}


def grow_set(n):
    """CI only: the grow-ci board now lists `n` openings (0..5); its cached
    copy is dropped so the next real read sees the change."""
    import hashlib
    from django.core.cache import cache
    GROW["n"] = max(0, min(len(_GROW_JOBS), int(n)))
    url = "https://boards-api.greenhouse.io/v1/boards/grow-ci/jobs"
    cache.delete("career:src:" + hashlib.sha1(url.encode()).hexdigest())
    return GROW["n"]


def _wrap_safe_fetch(real):
    def fake_safe_fetch(url, *a, **kw):
        from urllib.parse import urlparse
        u = urlparse(url)
        if u.hostname not in _BOARD_HOSTS:
            return real(url, *a, **kw)
        board = "acme-ci" if "/acme-ci" in u.path else ("down-ci" if "/down-ci" in u.path else (
            "grow-ci" if "/grow-ci" in u.path else ""))
        status = 200 if board in ("acme-ci", "grow-ci") and u.hostname.startswith("boards-api") else (
            503 if board == "down-ci" else 404)
        record("jobboard", host=u.hostname, board=board or u.path[-40:], status=status)
        doc = {"jobs": _GROW_JOBS[:GROW["n"]]} if board == "grow-ci" else _GH_ACME
        body = json.dumps(doc).encode() if status == 200 else b"{}"
        return {"final_url": url, "status": status, "ctype": "application/json",
                "body": body, "hops": []}
    return fake_safe_fetch


# careermkt: CI-only fake ReliefWeb jobs API (api.reliefweb.int/v2/jobs). Only
# the HTTP hop (world_service._fetch) is replaced for THAT host; the real
# adapter (appname check, Bangladesh filter, parsing, link-only, per-source
# report, cache) runs. appname "assisto-ci" is "approved"; any other gets 403
# like the real API. A query containing "officer" has 2 openings; anything
# else has none. Closing dates are always 20 days ahead (so the deadline
# reminders are in the future).
RELIEFWEB_APPNAME = "assisto-ci"


def reliefweb_doc(query, now=None):
    from datetime import timedelta
    from django.utils import timezone
    now = now or timezone.now()
    close = (now + timedelta(days=20)).date().isoformat() + "T00:00:00+00:00"
    made = now.date().isoformat() + "T00:00:00+00:00"
    if "officer" not in (query or "").lower():
        return {"count": 0, "data": []}
    return {"count": 2, "data": [
        {"id": 9001, "fields": {"title": "Protection Officer (CI)",
                                "url": "https://reliefweb.int/node/9001",
                                "url_alias": "https://reliefweb.int/job/9001/protection-officer-ci",
                                "source": [{"name": "UNHCR (CI)"}], "city": [{"name": "Cox's Bazar"}],
                                "country": [{"name": "Bangladesh"}],
                                "date": {"created": made, "closing": close}}},
        {"id": 9002, "fields": {"title": "Field Officer (CI)",
                                "url": "https://reliefweb.int/job/9002/field-officer-ci",
                                "source": [{"name": "BRAC (CI)"}], "city": [{"name": "Dhaka"}],
                                "country": [{"name": "Bangladesh"}],
                                "date": {"created": made, "closing": close}}}]}


def _wrap_ws_fetch(real):
    def fake_fetch(method, url, headers=None, body=None, *a, **kw):
        from urllib.parse import parse_qs, urlparse
        u = urlparse(url)
        if u.hostname != "api.reliefweb.int":
            return real(method, url, headers, body, *a, **kw)
        q = parse_qs(u.query)
        ok = (q.get("appname") or [""])[0] == RELIEFWEB_APPNAME and \
            (q.get("filter[value]") or [""])[0] == "BGD"
        record("jobboard", host=u.hostname, board="reliefweb", status=200 if ok else 403)
        if not ok:
            return 403, b'{"error":{"message":"appname not approved"}}'
        return 200, json.dumps(reliefweb_doc((q.get("query[value]") or [""])[0])).encode()
    return fake_fetch


# ------------------------------------------------------------------ install
def install():
    from core import ai, maps_cost, otp, push, sms_gateway, sms_service, vision_providers
    ai._call_anthropic = fake_call_anthropic
    vision_providers._claude = fake_vision
    from core import photo_providers
    photo_providers.run = fake_photo_run      # e2e-22-37 (Photo Studio cloud edits)
    maps_cost.HTTP = fake_maps_http
    code = str(settings.E2E_TEST_OTP)
    otp._gen_code = lambda: code
    otp.sms_available = lambda: True
    sms_gateway.active = lambda: [_FakeSmsAdapter()]
    sms_service.send_sms = fake_send_sms
    import os
    if os.environ.get("E2E_REAL_FCM") == "1":
        # notifproof: the REAL push code runs (to the local mock FCM); the
        # outbox still gets one "push" row per call so the evidence matches.
        real_push = push.push_to_user

        def recorded_push(user, kind, *a, **kw):
            n = real_push(user, kind, *a, **kw)
            record("push", user_id=getattr(user, "pk", None), push_kind=kind, real_fcm=True, sent=n)
            return n
        push.push_to_user = recorded_push
    else:
        push.is_available = lambda: True
        push.push_to_user = fake_push_to_user
    # antitheft-nine: the alert-SPEED flow measures many grabs in a row; the
    # 10-min "one alert per kind" cooldown (a product rule) would hide all but
    # the first. Only when e2e.yml sets it (group atnine); never otherwise.
    cd = os.environ.get("E2E_AT_COOLDOWN_MIN", "")
    if cd.strip().isdigit():
        from core.logic import antitheft as at_logic
        at_logic.ALERT_COOLDOWN_MIN = int(cd)
    # gap-recovery: captured company email (the recovery proof only — the
    # other proof flows keep "email not configured", as they were written for)
    if os.environ.get("E2E_FAKE_EMAIL") == "1":
        from core import email_sender
        email_sender.configured = lambda: True
        email_sender._sender = lambda: _FakeMailSender()
        # production today: the SMS gateway is OFF, so the login screen offers
        # "Sign in with an email code" (with SMS on it offers SMS instead)
        otp.sms_available = lambda: False
    # plans-credits: the fake payment gateway (OFF until a flow turns it on)
    from core import link_preview
    link_preview.safe_fetch = _wrap_safe_fetch(link_preview.safe_fetch)   # e2e-27-34
    from core import world_service
    world_service._fetch = _wrap_ws_fetch(world_service._fetch)         # careermkt (ReliefWeb)
    from . import fake_gateway
    fake_gateway.install()
    # camflows: the fake vendor clouds (CCTV brand-cloud E2E only)
    import os
    if os.environ.get("E2E_VENDOR_SIM") == "1":
        from . import vendor_sim
        vendor_sim.install()
    # e2e-51-38: fake Today-feed sources (currency / weather / sports / news)
    if os.environ.get("E2E_WORLD_SIM") == "1":
        from . import world_sim
        world_sim.install()

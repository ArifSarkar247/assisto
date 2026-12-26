"""ai-price-audit (25 Dec): the owner's 40 % worst-case profit rule, checked
for EVERY credit-charging AI feature against the models the LIVE router may
really pick — never a hard-coded cheaper model.

Why: the contract analyzer's old 40 % test priced its answer on Sonnet while
the router's medium slot is Opus (twice the price). Any feature can have the
same blind spot, so this module recomputes every paid call site from:

  * the router config (core.ai_router.cfg(): models per slot, prices, effort)
  * the class the router derives for the site's tier + feature
    (ai_config.task_class — a cheap-tier "chat" / "business.reply" is MAIN
    class, i.e. the Anthropic MEDIUM slot)
  * EVERY provider in that class's failover order (any of them may answer),
    unknown model = the dearest price row
  * input counted high (core.logic.meeting.est_tokens: Bangla 1.25 tokens a
    character) — the shared system prompt + the site's worst task/data
    + 600 tokens of wrapping
  * every output token + the thinking headroom the router adds for the
    configured effort (ai.anthropic_request)
  * the price the user really pays (billing.cfg() action table, or the
    feature's own price function)

PASS = credits x ৳0.6692 (the most AI cost one credit may carry and keep
>= 40 % profit after VAT, the Play fee and overheads — plan_book) >= the
worst-case cost at >= ৳125 a dollar. Pure reads: nothing is charged, nothing
is saved. `manage.py ai_price_audit` prints the table for the LIVE config.

Not here (priced by their own worst-case code, tested where they live):
answer LEVELS (ai_levels: fixed model + hard caps + computed credits), the
pricing-40 MODES (off by default; hard caps), Language Practice scoring
(lp_service.score_plan reads the router), the meeting minutes and the
contract analyzer price functions are re-checked below; photo answers
(vision providers: owner-typed cost per image) are listed in the owner doc.
"""
DEFAULT_IN_TOKENS = 2500      # the site's task + the user's data, worst case
SLACK_TOKENS = 600            # injection guard, PII token note, <data> wrapping

# id, Bangla name, router feature, tier, charge action (None = the tier's
# action), max output tokens, worst task+data input tokens, call site,
# task_class override (None = the router's own mapping)
SITES = [
    ("chat_cheap", "AI চ্যাট (লেভেল বন্ধ থাকলে) — সাধারণ", "chat", "cheap", None, 1500, 4000,
     "core/views_chat.py _produce_reply (levels off)", None),
    ("chat_medium", "AI চ্যাট (লেভেল বন্ধ) — মাঝারি", "chat", "medium", None, 1500, 4000,
     "core/views_chat.py _produce_reply (levels off)", None),
    ("chat_strong", "AI চ্যাট (লেভেল বন্ধ) — শক্তিশালী", "chat", "strong", None, 1500, 4000,
     "core/views_chat.py _produce_reply (levels off)", None),
    ("agent_plan", "এজেন্ট কোর — পরিকল্পনা", "agent:plan", "medium", "agent_plan", 700, 4000,
     "core/agentcore/planner.py", "main"),
    ("ai_reply", "My Circle AI রিপ্লাই (সাজেশন/অটো)", "ai_reply", "cheap", "ai_reply_suggest", 220,
     1500, "core/ai_reply.py _run_model", "cheap"),
    ("bill_guide", "বিল পড়া", "bill_guide", "cheap", None, 300, DEFAULT_IN_TOKENS,
     "core/bills.py", None),
    ("bizai_crm_draft", "ব্যবসা AI — CRM খসড়া", "bizai.crm_draft", "cheap", None, 300,
     DEFAULT_IN_TOKENS, "core/bizai_crm.py", None),
    ("business_reply", "ব্যবসার অটো-রিপ্লাই", "business.reply", "cheap", None, 300,
     DEFAULT_IN_TOKENS, "core/business.py", None),
    ("business_ai_reply", "ব্যবসার AI ড্রাফট রিপ্লাই", "business.ai_reply", "cheap", None, 300,
     DEFAULT_IN_TOKENS, "core/business_views.py", None),
    ("call_note", "কলের নোট", "call_note", "cheap", None, 400, DEFAULT_IN_TOKENS,
     "core/callnote_views.py", None),
    ("career_cv_polish", "CV পলিশ (ক্যারিয়ার)", "career.cv_polish", "cheap", None, 1800, 4000,
     "core/career_service.py", None),
    ("career_interview", "মক ইন্টারভিউ ফিডব্যাক", "career.interview", "cheap", None, 900,
     DEFAULT_IN_TOKENS, "core/career_service.py", None),
    ("cctv_ask", "CCTV-কে প্রশ্ন", "cctv_ask", "cheap", None, 200, DEFAULT_IN_TOKENS,
     "core/cctv_act_views.py", "cheap"),
    ("ielts_writing", "IELTS রাইটিং চেক", "ielts.writing", "medium", None, 900, 3000,
     "core/ielts_views.py", None),
    ("ielts_speaking", "IELTS স্পিকিং চেক", "ielts.speaking", "medium", None, 900, 3000,
     "core/ielts_views.py", None),
    ("jobs_cv", "চাকরির CV", "jobs.cv", "medium", None, 700, 3000, "core/jobs.py", None),
    ("jobs_cover", "কভার লেটার", "jobs.cover", "medium", None, 500, 3000, "core/jobs.py", None),
    ("learn_roleplay", "ভাষা শেখা — রোলপ্লে (পেইড)", "learn.roleplay", "cheap", None, 400,
     DEFAULT_IN_TOKENS, "core/lp_views.py", None),
    ("briefing", "সকালের ব্রিফিং", "briefing", "cheap", None, 300, DEFAULT_IN_TOKENS,
     "core/views.py / generate_briefings", None),
    ("mktengine", "মার্কেটিং ইঞ্জিন — AI পলিশ", "mktengine", "cheap", None, 700,
     DEFAULT_IN_TOKENS, "core/mktengine_service.py", None),
    ("studio", "AI টুলস স্টুডিও", "studio.letter", "medium", None, 900, 3000,
     "core/views.py AgentStudioView", None),
    ("group_ai", "গ্রুপ চ্যাট সারাংশ/অনুবাদ", "group_ai_summary", "cheap", None, 700, 7500,
     "core/views_m1_messenger.py", None),
    ("day_planner", "AI দৈনিক পরিকল্পনা", "day_planner", "cheap", "day_plan_polish", 400,
     DEFAULT_IN_TOKENS, "core/views_p2plan.py", None),
    ("circle_ask", "My Circle @Assisto — প্রশ্ন", "circle_assisto_ask", "cheap", None, 400,
     1000, "core/views_p3_circle.py", None),
    ("circle_summarize", "My Circle @Assisto — সারাংশ", "circle_assisto_summarize", "cheap",
     None, 400, 7500, "core/views_p3_circle.py", None),
    ("circle_translate", "My Circle @Assisto — অনুবাদ", "circle_assisto_translate", "cheap",
     None, 500, 7500, "core/views_p3_circle.py", None),
    ("vehicle_summary", "গাড়ির ট্রিপ সারাংশ", "vehicle_summary", "cheap", None, 250,
     DEFAULT_IN_TOKENS, "core/views_vehicle.py", None),
    ("voice_route", "ভয়েস কমান্ড বোঝা", "voice_route", "cheap", None, 160, 1000,
     "core/voice_router.py", "cheap"),
    ("world_web_answer", "World — ওয়েব উত্তর", "world_web_answer", "cheap", "web_answer", 700,
     4000, "core/world_service.py web_answer", None),
    ("world_hub", "World হাব AI", "world_probashi", "cheap", None, 1400, DEFAULT_IN_TOKENS,
     "core/world_service.py hub_ai", None),
    ("crm_sentiment", "CRM — মনোভাব", "crm.sentiment", "cheap", None, 5, 1500,
     "crm/logic.py", None),
    ("crm_insight", "CRM — ইনসাইট", "crm.insight", "cheap", None, 120, DEFAULT_IN_TOKENS,
     "crm/logic.py", None),
    ("crm_followup", "CRM — ফলো-আপ খসড়া", "crm.followup", "cheap", None, 200,
     DEFAULT_IN_TOKENS, "crm/logic.py", None),
    ("crm_proposal", "CRM — প্রস্তাব", "crm.proposal", "medium", None, 1200, 3000,
     "crm/logic.py", None),
    ("crm_scoring", "CRM — লিড স্কোর", "crm.scoring", "cheap", None, 120, DEFAULT_IN_TOKENS,
     "crm/scoring.py", None),
]

# Every file with a PAID tier-path ai.generate call must be covered by SITES
# (or listed in NOT_TIER_PATH with why) — tests_ai_price_audit scans for it.
COVERED_FILES = {
    "core/views_chat.py", "core/agentcore/planner.py", "core/ai_reply.py", "core/bills.py",
    "core/bizai_crm.py", "core/business.py", "core/business_views.py",
    "core/callnote_views.py", "core/career_service.py", "core/cctv_act_views.py",
    "core/ielts_views.py", "core/jobs.py", "core/lp_views.py", "core/learn_views.py",
    "core/management/commands/generate_briefings.py", "core/views.py",
    "core/mktengine_service.py", "core/views_m1_messenger.py", "core/views_p2plan.py",
    "core/views_p3_circle.py", "core/views_vehicle.py", "core/voice_router.py",
    "core/world_service.py", "crm/logic.py", "crm/scoring.py",
}
NOT_TIER_PATH = {
    "core/views_meetings.py": "own worst-case price (price_of_input, tests_meeting)",
    "core/ai_exam.py": "the owner's nightly AI exam (owner budget, not a user feature)",
}

# Features whose worst case is BELOW 40 % on the default router today and
# wait for the OWNER's money decision (owner_actions/AI_PRICE_AUDIT_BN.md).
# Prices are never changed here. Any feature NOT listed that falls below 40 %
# (a router / price change) fails CI; a listed one that passes is reported.
KNOWN_GAPS = {
    # MAIN class on the Opus medium slot at the old flat tier prices
    "chat_cheap", "chat_medium", "chat_strong", "agent_plan", "business_reply",
    "business_ai_reply", "ielts_writing", "ielts_speaking", "jobs_cv", "jobs_cover",
    "studio", "circle_ask", "crm_proposal", "contract_ai",
    # cheap class, but a long answer (1,800 tokens) for one credit
    "career_cv_polish",
}


def _tok(text):
    from .logic import meeting as M
    return M.est_tokens(text)


def system_tokens():
    from . import ai_prompt as P
    return _tok(P.system_prompt(P.PII_TOKEN_NOTE))


def route(feature, tier, conf, task_class=None):
    """[(provider, model, effort-or-None)] the router may use for this call,
    in its failover order (EVERY provider of the class — any may be on)."""
    from . import ai_config as C
    klass = task_class if task_class in C.CLASSES else C.task_class(tier, feature, conf)
    out = []
    for prov in C.ORDER[klass]:
        model = C.model_for(conf, prov, tier, klass)
        eff = (C.model_effort(model, C.effort_for(conf, tier, klass))
               if model in C.EFFORT_MODELS else None)
        out.append((prov, model, eff))
    return klass, out


def call_cost_usd(model, effort, in_tokens, out_tokens, prices):
    """USD of one call: input at the dearer of plain input / cache write,
    output = the cap + the router's thinking headroom for `effort`."""
    from . import ai as AI
    from .logic import ai_levels as AL
    from .logic import meeting as M
    out = int(out_tokens)
    if effort:
        out = min(AI._MAX_TOKENS_CAP, out + AI._THINK_HEADROOM.get(
            effort, max(AI._THINK_HEADROOM.values())))
    return M.job_cost_usd(in_tokens, out, AL.price_of(model, prices))


def rates(bcfg=None):
    from . import billing
    from .logic import plan_book as BOOK
    bcfg = bcfg or billing.cfg()
    return max(float(bcfg.get("usd_bdt") or 0), BOOK.SAFETY_USD_BDT), bcfg


def profit_pct(credits, cost_bdt):
    """Worst-case profit % of the credits' floor price (৳2.80 a credit)."""
    from .logic import plan_book as BOOK
    price = float(credits) * BOOK.MIN_BDT_PER_CREDIT
    if price <= 0:
        return -100.0
    return round(100.0 * (BOOK.NET_PCT - BOOK.OVERHEAD_PCT - cost_bdt / price), 1)


def needed_credits(cost_usd, usd_bdt):
    from .logic import plan_book as BOOK
    return BOOK.level_credits(cost_usd, usd_bdt)


def site_row(site, conf, bcfg=None, sys_tok=None):
    from .logic import plan_book as BOOK
    from .logic import pricing
    sid, name_bn, feature, tier, action, max_out, in_tok, call_site, tclass = site
    usd_bdt, bcfg = rates(bcfg)
    action = action or pricing.TIER_ACTION.get(tier, "ai_msg_cheap")
    credits = pricing.credit_cost(action, bcfg)
    tin = (sys_tok if sys_tok is not None else system_tokens()) + in_tok + SLACK_TOKENS
    klass, models = route(feature, tier, conf, tclass)
    prices = conf.get("prices") or {}
    per = [{"provider": p, "model": m, "effort": e,
            "cost_usd": round(call_cost_usd(m, e, tin, max_out, prices), 6)}
           for p, m, e in models]
    worst = max(per, key=lambda r: r["cost_usd"])
    cost_bdt = worst["cost_usd"] * usd_bdt
    return {"id": sid, "name_bn": name_bn, "feature": feature, "tier": tier, "klass": klass,
            "action": action, "credits": credits, "in_tokens": tin, "max_out": max_out,
            "models": per, "worst_model": worst["model"], "worst_usd": worst["cost_usd"],
            "worst_bdt": round(cost_bdt, 3), "profit_pct": profit_pct(credits, cost_bdt),
            "needed": needed_credits(worst["cost_usd"], usd_bdt),
            "ok": credits * BOOK.CREDIT_AI_CAP_BDT + 1e-9 >= cost_bdt, "call_site": call_site}


def with_model(conf, slot, model):
    """A copy of the router config with one slot's model replaced (for the
    owner's "use a cheaper model for that tier" option)."""
    c = dict(conf)
    c["models"] = dict(conf["models"], **{slot: model})
    return c


def own_priced_rows(conf, bcfg=None):
    """Features that compute their own price, re-checked with the same
    worst-case method: the contract analyzer (one full Bangla page). (The
    meeting minutes price IS this method — core/views_meetings.price_of_input,
    tested in tests_meeting against the router's real table.)"""
    from .logic import plan_book as BOOK
    usd_bdt, bcfg = rates(bcfg)
    rows = []
    # contract analyzer: one full Bangla page (3,000 characters), its price
    from . import contract_ai as CA
    from . import ai_config as C
    text = "অ" * (CA.CHARS_PER_PAGE - 1)
    q = CA.quote(1, text=text, lang="bn") if _quote_takes_text(CA) else CA.quote(1)
    rules = CA.CA.analyze(text)
    tin = system_tokens() + _tok(CA._task("bn", rules) + "\n\n<data>\n" + text + "\n</data>") \
        + SLACK_TOKENS
    prices = conf.get("prices") or {}
    per = []
    for p in C.ORDER["main"]:
        m = C.model_for(conf, p, "medium", "main")
        e = (C.model_effort(m, C.effort_for(conf, "medium", "main"))
             if m in C.EFFORT_MODELS else None)
        per.append({"provider": p, "model": m, "effort": e,
                    "cost_usd": round(call_cost_usd(m, e, tin, CA._max_tokens(1), prices), 6)})
    worst = max(per, key=lambda r: r["cost_usd"])
    cost_bdt = worst["cost_usd"] * usd_bdt
    rows.append({"id": "contract_ai", "name_bn": "চুক্তি বিশ্লেষক (১ পাতা বাংলা)",
                 "feature": "contract.ai", "tier": "medium", "klass": "main",
                 "action": "contract_ai", "credits": q["credits"], "in_tokens": tin,
                 "max_out": CA._max_tokens(1), "models": per, "worst_model": worst["model"],
                 "worst_usd": worst["cost_usd"], "worst_bdt": round(cost_bdt, 3),
                 "profit_pct": profit_pct(q["credits"], cost_bdt),
                 "needed": needed_credits(worst["cost_usd"], usd_bdt),
                 "ok": q["credits"] * BOOK.CREDIT_AI_CAP_BDT + 1e-9 >= cost_bdt,
                 "call_site": "core/contract_ai.py analyze"})
    return rows


def _quote_takes_text(mod):
    import inspect
    try:
        return "text" in inspect.signature(mod.quote).parameters
    except (TypeError, ValueError):
        return False


def audit(conf=None, bcfg=None):
    """Every row (router-priced sites + own-priced features)."""
    from . import ai_router as R
    conf = conf or R.cfg()
    st = system_tokens()
    rows = [site_row(s, conf, bcfg, st) for s in SITES]
    rows += own_priced_rows(conf, bcfg)
    return rows


def options(row, conf, bcfg=None):
    """The owner's two options for a row below 40 %: the price that keeps
    40 % on today's models, and the price if its tier ran on a cheaper
    Anthropic model (Sonnet / Haiku, only when cheaper than today's) in the
    slot that answers it."""
    from . import ai_config as C
    if row["id"] == "contract_ai":
        slot = "anthropic_medium"
    else:
        site = next(s for s in SITES if s[0] == row["id"])
        slot = "anthropic_" + C.anthropic_slot(site[3], row["klass"])
    from .logic import ai_levels as AL
    out = {"raise_to": row["needed"], "slot": slot}
    prices = conf.get("prices") or {}
    now = AL.price_of(conf["models"][slot], prices)
    for m in OPTION_MODELS:
        p = AL.price_of(m, prices)
        if float(p.get("out", 0)) >= float(now.get("out", 0)) or m == conf["models"][slot]:
            continue          # only a CHEAPER model is an option
        c2 = with_model(conf, slot, m)
        if row["id"] == "contract_ai":
            r2 = next(r for r in own_priced_rows(c2, bcfg) if r["id"] == "contract_ai")
        else:
            r2 = site_row(next(s for s in SITES if s[0] == row["id"]), c2, bcfg)
        out[m] = {"needed": r2["needed"], "ok_at_current": r2["ok"],
                  "profit_pct": r2["profit_pct"]}
    return out


# ---------------------------------------------------------------- thinking
# router-5-6 (owner orders 033/034): the worst case above is already
# thinking-aware — call_cost_usd() bills the WHOLE request ceiling
# (max_tokens + the router's thinking headroom for the effort, i.e. the
# max_tokens the API really gets, thinking + answer together) at the output
# price. The table below adds the CUT-OFF risk: thinking and the answer share
# that ceiling, so a long think leaves less room for the answer.

OPTION_MODELS = ("claude-sonnet-5-6", "claude-sonnet-5-5", "claude-haiku-5-5")
THINK_SHARES = (0.3, 0.5, 0.7)

# Typical answer length in output tokens, estimated from each prompt's format
# (Bangla ~0.75 tokens a character; the measurement command replaces these
# with real numbers once the owner allows a sample run).
TYPICAL_ANSWER = {
    "chat_cheap": (900, "summary + 4-6 numbered steps + next step (owner answer rule)"),
    "chat_medium": (900, "summary + 4-6 numbered steps + next step (owner answer rule)"),
    "chat_strong": (1100, "a longer, deeper answer in the same format"),
    "agent_plan": (350, "a JSON plan of 3-6 steps"),
    "ielts_writing": (650, "band estimate + 4 criteria, each in English AND Bangla"),
    "ielts_speaking": (650, "band estimate + 4 criteria, each in English AND Bangla"),
    "jobs_cv": (600, "a one-page CV"),
    "jobs_cover": (400, "a 250-300 word letter"),
    "studio": (600, "a letter / e-mail / caption set"),
    "crm_proposal": (900, "a short proposal with sections"),
    "contract_ai": (1500, "1 page: summary + 4-6 clauses x 3 lines + BD context + next step"),
    "business_reply": (150, "a 2-4 sentence shop reply"),
    "business_ai_reply": (150, "a 2-4 sentence draft reply"),
    "circle_ask": (200, "at most 6 short sentences"),
}
# medium-slot features on Sonnet 5.6, the three 1-credit replies on Haiku 5.5
CUTOFF_MODEL = {"business_reply": "claude-haiku-5-5", "business_ai_reply": "claude-haiku-5-5",
                "circle_ask": "claude-haiku-5-5"}
CUTOFF_DEFAULT_MODEL = "claude-sonnet-5-6"


def ceiling(model, max_out, effort="low"):
    """The max_tokens the API gets: the answer cap + the thinking headroom
    for effort models (thinking + answer share it)."""
    from . import ai as AI
    from . import ai_config as C
    if model not in C.EFFORT_MODELS:
        return int(max_out)
    eff = C.model_effort(model, effort)
    return min(AI._MAX_TOKENS_CAP, int(max_out) + AI._THINK_HEADROOM[eff])


def _round_up(n, step=100):
    return int(-(-int(n) // step) * step)


def cutoff_rows(conf=None, bcfg=None, effort="low"):
    """For each medium-slot feature and the three 1-credit replies: the
    answer room left when thinking takes 30 / 50 / 70 % of the ceiling, the
    typical answer, the risk, and a max_tokens that keeps the answer whole
    at 50 % thinking (and its price on that model)."""
    from . import ai as AI
    from . import ai_config as C
    from . import ai_router as R
    conf = conf or R.cfg()
    usd_bdt, bcfg = rates(bcfg)
    prices = conf.get("prices") or {}
    rows = {r["id"]: r for r in audit(conf, bcfg)}
    out = []
    for sid, (typical, why) in TYPICAL_ANSWER.items():
        r = rows.get(sid)
        if r is None:
            continue
        model = CUTOFF_MODEL.get(sid, CUTOFF_DEFAULT_MODEL)
        eff = C.model_effort(model, effort) if model in C.EFFORT_MODELS else None
        ceil_now = ceiling(model, r["max_out"], effort)
        rooms = {int(sh * 100): int(ceil_now * (1 - sh)) for sh in THINK_SHARES}
        risk = [pct for pct, room in rooms.items() if room < typical]
        head = AI._THINK_HEADROOM[eff] if eff else 0
        safe50 = max(r["max_out"], _round_up(typical / 0.5 - head))
        safe70 = max(r["max_out"], _round_up(typical / 0.3 - head))
        cost_now = call_cost_usd(model, eff, r["in_tokens"], r["max_out"], prices)
        cost50 = call_cost_usd(model, eff, r["in_tokens"], safe50, prices)
        out.append({"id": sid, "model": model, "effort": eff, "max_out": r["max_out"],
                    "ceiling": ceil_now, "room": rooms, "typical": typical, "why": why,
                    "cut_risk_at": risk, "propose_max_tokens": safe50,
                    "max_tokens_safe_70": safe70, "credits_now": r["credits"],
                    "needed_now": needed_credits(cost_now, usd_bdt),
                    "needed_at_proposal": needed_credits(cost50, usd_bdt),
                    "profit_now": profit_pct(r["credits"], cost_now * usd_bdt)})
    return out


def cutoff_table(rows):
    lines = ["| id | model | max_tokens → ceiling | room @30/50/70 % thinking | typical | "
             "cut risk | propose max_tokens (70 % safe) | credits now / needed / at proposal |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append("| %s | %s | %d → %d | %d / %d / %d | %d | %s | %d (%d) | %d / %d / %d |" % (
            r["id"], r["model"], r["max_out"], r["ceiling"], r["room"][30], r["room"][50],
            r["room"][70], r["typical"],
            ("@" + ",".join("%d%%" % p for p in r["cut_risk_at"])) if r["cut_risk_at"] else "none",
            r["propose_max_tokens"], r["max_tokens_safe_70"], r["credits_now"], r["needed_now"],
            r["needed_at_proposal"]))
    return "\n".join(lines)


def table(rows):
    """Markdown table (CI log / management command)."""
    lines = ["| id | tier/class | credits | worst model | worst ৳ | profit % | needed | ok |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append("| %s | %s/%s | %s | %s | %.2f | %.1f | %s | %s |" % (
            r["id"], r["tier"], r["klass"], r["credits"], r["worst_model"], r["worst_bdt"],
            r["profit_pct"], r["needed"], "yes" if r["ok"] else "NO"))
    return "\n".join(lines)


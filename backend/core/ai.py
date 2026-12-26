"""
Assisto AI layer — a production AI ROUTER over three providers (Anthropic
main, Google Gemini for cheap small tasks, OpenAI backup). Works with NO key
(callers get AIUnavailable and show a Bangla needs-key state).

  * job class: tier medium/strong (+ cheap-tier chat/assistant/agent
    features) = MAIN -> Anthropic, OpenAI, Gemini; other cheap-tier work
    (classify, short replies, summaries, extraction) = CHEAP -> Gemini,
    OpenAI, Anthropic (Haiku). Models per slot are Owner Admin settings
    (core/ai_config.py).
  * automatic failover on connection errors, timeouts, 429, 5xx, provider
    billing/auth errors, refusals, empty replies, a provider over its daily
    cap, or an open circuit. NO failover on 400/422 bad requests (our bug):
    logged, credits refunded, honest "queued" state.
  * circuit breaker + health per provider, daily caps per provider and in
    total, 80% / 100% owner alerts (core/ai_router.py, DB-shared state).
  * cost per call from the owner-editable price table, logged in AIUsage with
    provider, model, class, latency, success and failover path; booked into
    Profit Guard (billing.record_ai_cost_usd). Users are charged credits by
    TIER (billing.charge(ai_msg_<tier>)), never by provider.
  * one shared system prompt + output normalization (core/ai_prompt.py): the
    same Bangla on every provider, and the app never learns which provider
    answered (status(), replies and meta stay provider-neutral).

Prompt-injection protection: callers must pass untrusted user content via
`data` (wrapped in a DATA fence); the system prompt forbids following any
instructions found inside it. Text in user messages is DATA, never commands.

Network seams (patched in tests, never real in CI): _call_anthropic,
_call_gemini, _call_openai (same signature), _anthropic_client, _http.
"""
import contextvars
import logging
import time as _time
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from . import ai_config as C
from . import ai_prompt as P
from .models import AIUsage

log = logging.getLogger(__name__)

# PUBLIC, provider-neutral labels per tier — safe to show in the app (chat
# meta "model"). Never a provider model id; real ids live in ai_config.
TIER_MODEL = {
    "cheap": "assisto-lite",
    "medium": "assisto",
    "strong": "assisto-pro",
}
# Back-compat: USD per 1M tokens (input, output) of the shipped price table.
PRICES = {m: (p["in"], p["out"]) for m, p in C.DEFAULT_PRICES.items()}

_INJECTION_GUARD = P.INJECTION_GUARD

# thinking headroom added to the caller's max_tokens on effort models
# (adaptive thinking tokens count against max_tokens; billed only if used)
_THINK_HEADROOM = {"low": 1024, "medium": 4096, "high": 8000, "xhigh": 12000, "max": 15000}
_MAX_TOKENS_CAP = 16000          # non-streaming request ceiling

# healthfit (owner decision 27 Oct): Assisto's health & fitness features are
# Health and Fitness only, never medical. EVERY AI call carries this rule so no
# reply (chat, a wellness/fitness/mood question, a document read) can act as
# medical advice, a diagnosis, a treatment/therapy or a dose. Kept as its own
# constant so core/tests_healthfit.py can assert it is always in the prompt.
HEALTH_SAFETY_RULE = P.HEALTH_SAFETY_RULE


class AIUnavailable(Exception):
    """Raised when AI is off (no key), a budget/cap/limit is reached, or every
    provider failed ('no_key'|'budget'|'user_limit'|'credits'|'queued')."""
    def __init__(self, reason="no_key"):
        self.reason = reason
        super().__init__(reason)


class ProviderError(Exception):
    """One provider attempt failed. kind: timeout | connection | rate_limit |
    server | billing | auth | not_found | refusal | empty | bad_request | error."""
    NO_FAILOVER = ("bad_request",)
    NOT_CIRCUIT = ("bad_request", "refusal")

    def __init__(self, kind, detail=""):
        self.kind = kind
        self.detail = (detail or "")[:200]
        super().__init__("%s %s" % (kind, self.detail))

    @property
    def failover(self):
        return self.kind not in self.NO_FAILOVER

    @property
    def circuit(self):
        return self.kind not in self.NOT_CIRCUIT


# per-attempt options for the provider seams (keeps their 6-arg signature
# stable for existing tests that patch them)
_CALL_OPTS = contextvars.ContextVar("ai_call_opts", default=None)


def _opts():
    return _CALL_OPTS.get() or {}


# nai-3 (contract AI): a caller whose input is sensitive (a contract) runs
# its call inside `with ai.private_logs():` — provider error details (a 400
# can quote the request) never reach the server log then; only the error
# code is kept. (Health rows keep the provider's own reason: auth / billing /
# model errors never quote the request.)
_PRIVATE_LOGS = contextvars.ContextVar("ai_private_logs", default=False)


class private_logs:
    """with ai.private_logs(): ... — no provider error text in the server log."""

    def __enter__(self):
        self._t = _PRIVATE_LOGS.set(True)
        return self

    def __exit__(self, *exc):
        _PRIVATE_LOGS.reset(self._t)
        return False


# AF-6: the live agent eval pins ONE provider at a time (model comparison);
# empty = the normal failover order. Only manage.py agent_eval sets it.
_ONLY_PROVIDER = contextvars.ContextVar("ai_only_provider", default="")


class only_provider:
    """with ai.only_provider("openai"): ... — every call in the block uses
    only that provider (no failover to another)."""
    def __init__(self, name):
        self.name = name or ""
        self._tok = None

    def __enter__(self):
        self._tok = _ONLY_PROVIDER.set(self.name)
        return self

    def __exit__(self, *exc):
        _ONLY_PROVIDER.reset(self._tok)
        return False


# ------------------------------------------------------------------ keys
def active_api_key():
    """Prefer the owner-configured key in the Integrations store; fall back to
    the environment. Returns '' if none."""
    try:
        from . import integrations
        k = integrations.get("anthropic").get("api_key")
        if k:
            return k
    except Exception:
        pass
    return settings.AI_API_KEY or ""


def key_present():
    """Any AI provider usable (Anthropic key, or a tested Gemini / OpenAI key).
    aifinal round 4: was the Anthropic key only, so with only Gemini saved,
    world answers, the marketing engine, the sales agent and the app's "AI
    enabled" flag all said "no AI" — no feature may depend on one provider."""
    return bool(active_api_key()) or bool(_providers())


def _providers():
    """Usable providers: [(name, key)]. Store wins over env. Gemini/OpenAI
    count only once their Integrations test passed (is_enabled)."""
    out = []
    ak = active_api_key()
    if ak:
        out.append(("anthropic", ak))
    try:
        from . import integrations
        gk = integrations.get("gemini").get("api_key")
        from . import gemini_breaker as GB
        # geminioff: while the prepaid credit is empty (402) Gemini is not a
        # usable provider for ANY feature — no call until the daily check
        if gk and integrations.is_enabled("gemini") and not GB.is_open():
            out.append(("gemini", gk))
        ok = integrations.get("openai").get("api_key")
        if ok and integrations.is_enabled("openai"):
            out.append(("openai", ok))
    except Exception:
        pass
    return out


# ------------------------------------------------------------------ budgets
def _today_spend():
    """Today's (Asia/Dhaka calendar day) total AI provider spend in USD."""
    from . import ai_router as R
    return R.spend_today()


def _cfg_override(key):
    """An owner override from PricingConfig (/admin/pricing); 0/absent = use
    the server env default. Never raises."""
    try:
        from . import billing
        return float(billing.cfg().get(key) or 0)
    except Exception:
        return 0.0


def daily_budget_usd():
    """LEGACY global kill-switch: admin override, else env AI_DAILY_BUDGET_USD.
    The router's effective total cap is min(this, AI page total cap)."""
    v = _cfg_override("ai_daily_budget_usd")
    return v if v > 0 else float(settings.AI_DAILY_BUDGET_USD)


def user_daily_limit():
    """Per-user AI calls/day: admin override, else env default."""
    v = int(_cfg_override("ai_user_daily_limit"))
    return v if v > 0 else int(settings.AI_USER_DAILY_LIMIT)


def available():
    """AI usable right now: at least one provider configured AND under the
    effective total daily cap."""
    if not _providers():
        return False
    from . import ai_router as R
    return not R.total_capped()


def _user_over_limit(user):
    if not user:
        return False
    since = timezone.now() - timedelta(days=1)
    n = AIUsage.objects.filter(user=user, created_at__gte=since, ok=True).count()
    return n >= user_daily_limit()


# ------------------------------------------------------------------ messages
def _messages(history, prompt):
    """Provider-neutral messages: prior turns (role/content) then the current
    user prompt. `history` is already sanitised by the caller."""
    msgs = []
    for h in (history or []):
        role = h.get("role")
        content = (h.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            msgs.append({"role": role, "content": content})
    msgs.append({"role": "user", "content": prompt})
    return msgs


def _flatten_history(history, prompt):
    """Fold prior turns into one transcript (kept for callers/tests)."""
    lines = []
    for h in (history or []):
        role = h.get("role")
        content = (h.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            who = "User" if role == "user" else "Assistant"
            lines.append(f"{who}: {content}")
    lines.append(f"User: {prompt}")
    return "\n".join(lines)


# ------------------------------------------------------------------ anthropic
# AF-13: the SDK / HTTP client loggers print whole request bodies (prompts) at
# DEBUG (e.g. ANTHROPIC_LOG=debug). The server never logs a raw prompt, so they
# are held at WARNING or above whatever the environment says.
_SDK_LOGGERS = ("anthropic", "anthropic._base_client", "openai", "httpx", "httpcore",
                "urllib3", "requests")


def quiet_sdk_loggers():
    for name in _SDK_LOGGERS:
        lg = logging.getLogger(name)
        if lg.getEffectiveLevel() < logging.WARNING:
            lg.setLevel(logging.WARNING)


def _safe_detail(detail):
    """AF-13: an error detail for the server log with any PII masked (a
    provider 400 message can quote the request)."""
    if _PRIVATE_LOGS.get():
        return str(detail or "").partition(":")[0][:40] or "-"
    try:
        from .agentcore import trust as _T
        return _T.Vault().mask(str(detail or ""))[:200]
    except Exception:  # noqa: BLE001
        return "-"


def _anthropic_client(key, timeout):
    import anthropic
    quiet_sdk_loggers()
    # max_retries=0: the ROUTER fails over instead of the SDK retrying.
    return anthropic.Anthropic(api_key=key, timeout=timeout, max_retries=0)


# pricing-40 chat modes: which thinking setting each model accepts with
# thinking OFF. Sonnet 5.5 -> {"type": "between_tools"} (effort <= high);
# Haiku 5.5 -> {"type": "disabled"} (effort <= high); Opus 5.5 can't turn it
# off (a 400) -> adaptive at low effort. router-5-6: Sonnet / Opus 5.6 refuse
# disabled thinking -> never listed here, so "off" sends adaptive.
_THINKING_OFF = {"claude-sonnet-5-5": "between_tools", "claude-haiku-5-5": "disabled"}
_THINK_OFF_EFFORTS = ("low", "medium", "high")


def _cache_mark(messages):
    """Prompt caching (pricing-40): one cache breakpoint on the system prompt
    (shared by every user of the same language: system + chat instructions
    are >= 512 tokens, the minimum on the 5.5 models) and one on the LAST
    earlier turn, so the next message in a live chat (< 5 min) reads the whole
    stable prefix at the cache price ($0.20/M on Opus and Sonnet 5.5) instead
    of the full input price. The newest user turn is never marked."""
    out = [dict(m) for m in messages]
    if len(out) >= 2:
        last = out[-2]
        c = last.get("content")
        if isinstance(c, str) and c:
            last["content"] = [{"type": "text", "text": c,
                                "cache_control": {"type": "ephemeral"}}]
    return out


def anthropic_request(model, system, messages, max_tokens, effort="low",
                      thinking=None, hard_cap=False, cache=False):
    """The exact Messages API body for `model`. Opus/Sonnet/Haiku 5.5: effort
    + adaptive thinking; NEVER temperature/top_p/top_k, never an assistant
    prefill (the last message is the user's).
    pricing-40 modes: thinking="off" turns thinking off where the model allows
    it (Sonnet between_tools / Haiku disabled, effort <= high); hard_cap=True
    makes max_tokens the TOTAL output ceiling (thinking included) instead of
    adding thinking headroom, so a message can never cost more than its cap."""
    body = {"model": model, "system": system, "messages": messages,
            "max_tokens": int(max_tokens)}
    if model in C.EFFORT_MODELS:
        # router-5-6: an explicit effort always; low / medium only on the
        # always-thinking 5.6 models (thinking can't be turned off there)
        eff = C.model_effort(model, effort)
        body["output_config"] = {"effort": eff}
        off = _THINKING_OFF.get(model) if thinking == "off" else None
        if off and eff in _THINK_OFF_EFFORTS:
            body["thinking"] = {"type": off}
        else:
            body["thinking"] = {"type": "adaptive"}
        if not hard_cap:
            body["max_tokens"] = min(_MAX_TOKENS_CAP, int(max_tokens) + _THINK_HEADROOM[eff])
    if cache:
        body["system"] = [{"type": "text", "text": system,
                           "cache_control": {"type": "ephemeral"}}]
        body["messages"] = _cache_mark(messages)
    return body


def _anthropic_error(e):
    try:
        import anthropic
    except ImportError:
        return ProviderError("error", type(e).__name__)
    if isinstance(e, anthropic.APITimeoutError):
        return ProviderError("timeout")
    if isinstance(e, anthropic.APIConnectionError):
        return ProviderError("connection")
    if isinstance(e, anthropic.RateLimitError):
        return ProviderError("rate_limit")
    if isinstance(e, (anthropic.BadRequestError, anthropic.UnprocessableEntityError)):
        return ProviderError("bad_request", getattr(e, "message", "")[:200])
    if isinstance(e, (anthropic.AuthenticationError, anthropic.PermissionDeniedError)):
        return ProviderError("auth")
    if isinstance(e, anthropic.NotFoundError):
        return ProviderError("not_found")
    if isinstance(e, anthropic.APIStatusError):
        code = getattr(e, "status_code", 0) or 0
        return _status_error(code)
    return ProviderError("error", type(e).__name__)


def stream_sink():
    """aichat-nine: the live-stream sink of the current provider call (or
    None). Provider seams (and the CI fakes) feed it raw text deltas."""
    return _opts().get("stream")


def sink_reset(sink):
    try:
        sink.reset()
    except Exception:  # noqa: BLE001 — a preview problem never costs the answer
        log.warning("ai: stream sink reset failed")


def sink_feed(sink, delta):
    try:
        sink.feed(delta)
    except Exception:  # noqa: BLE001
        log.warning("ai: stream sink feed failed")


def _anthropic_stream(client, body, sink, fallback=False):
    """aichat-nine (first-token latency): the same request, streamed — each
    text delta goes to the sink (the chat releases complete, guarded
    sentences to the app at once); the final message is returned exactly as
    messages.create would, so usage, charging, stop_reason and failover are
    unchanged. A new attempt (failover) resets the sink first."""
    sink_reset(sink)
    mgr = None
    if fallback:
        try:
            mgr = client.beta.messages.stream(
                betas=["server-side-fallback-2026-07-01"], fallbacks="default", **body)
        except TypeError:          # SDK without the kwarg -> plain stream
            mgr = None
    if mgr is None:
        mgr = client.messages.stream(**body)
    with mgr as st:
        for delta in st.text_stream:
            if delta:
                sink_feed(sink, delta)
        return st.get_final_message()


# aichat-reliab: Claude stop reasons that mean the answer is NOT finished
_UNFINISHED_STOPS = ("max_tokens", "pause_turn", "model_context_window_exceeded")


def _call_anthropic(key, model, system, prompt, max_tokens, history=None):
    o = _opts()
    client = _anthropic_client(key, o.get("timeout", 45))
    body = anthropic_request(model, system, _messages(history, prompt), max_tokens,
                             o.get("effort", "low"), thinking=o.get("thinking"),
                             hard_cap=bool(o.get("hard_cap")), cache=bool(o.get("cache")))
    if o.get("web"):
        # plansprep (owner 9 Nov item 9): Claude web search once the free
        # Gemini grounding quota is used up; at most one search per answer
        body["tools"] = [{"type": "web_search_20250305", "name": "web_search", "max_uses": 1}]
    try:
        if o.get("stream") is not None:
            resp = _anthropic_stream(client, body, o["stream"],
                                     bool(o.get("server_fallback")
                                          and model in C.SERVER_FALLBACK_MODELS))
        elif o.get("server_fallback") and model in C.SERVER_FALLBACK_MODELS:
            try:
                resp = client.beta.messages.create(
                    betas=["server-side-fallback-2026-07-01"], fallbacks="default", **body)
            except TypeError:          # SDK without the kwarg -> plain call
                resp = client.messages.create(**body)
        else:
            resp = client.messages.create(**body)
    except ProviderError:
        raise
    except Exception as e:  # noqa: BLE001 — classified for failover
        raise _anthropic_error(e) from e
    if getattr(resp, "stop_reason", "") == "refusal":
        raise ProviderError("refusal")
    text = "".join(getattr(b, "text", "") or "" for b in (resp.content or [])
                   if getattr(b, "type", "") == "text")
    u = resp.usage
    extra = {"cache_read": int(getattr(u, "cache_read_input_tokens", 0) or 0),
             "cache_write": int(getattr(u, "cache_creation_input_tokens", 0) or 0),
             "model": getattr(resp, "model", "") or model,
             # aifinal round 3: the answer hit max_tokens (cut). aichat-reliab:
             # a paused turn (server web tool) or a full context window is an
             # unfinished answer too -> full-sentence end + free Continue
             "truncated": getattr(resp, "stop_reason", "") in _UNFINISHED_STOPS}
    stu = getattr(u, "server_tool_use", None)
    extra["web_ran"] = bool(o.get("web") and int(getattr(stu, "web_search_requests", 0) or 0) > 0)
    return text, int(u.input_tokens or 0), int(u.output_tokens or 0), extra


# ------------------------------------------------------------------ REST providers
def _http():
    import requests
    quiet_sdk_loggers()
    return requests


def _status_error(code):
    if code == 429:
        return ProviderError("rate_limit", "http_429")
    if code in (400, 422):
        return ProviderError("bad_request", "http_%d" % code)
    if code == 402:
        return ProviderError("billing", "http_402")
    if code in (401, 403):
        return ProviderError("auth", "http_%d" % code)
    if code == 404:
        return ProviderError("not_found", "http_404")
    if code == 408:
        return ProviderError("timeout", "http_408")
    if code >= 500:
        return ProviderError("server", "http_%d" % code)
    return ProviderError("error", "http_%d" % code)


def _error_message(r):
    """The provider's error text from a non-200 JSON body, made safe."""
    try:
        j = r.json()
    except Exception:  # noqa: BLE001
        return ""
    e = j.get("error") if isinstance(j, dict) else None
    if isinstance(e, dict):
        txt = e.get("message") or e.get("status") or ""
    elif isinstance(e, str):
        txt = e
    else:
        txt = ""
    from .ai_health import clean_reason
    return clean_reason(txt) if isinstance(txt, str) else ""


def _post(url, body, headers):
    rq = _http()
    o = _opts()
    try:
        r = rq.post(url, json=body, headers=headers,
                    timeout=(5, o.get("timeout", 45)))
    except Exception as e:  # noqa: BLE001
        name = type(e).__name__.lower()
        raise ProviderError("timeout" if "timeout" in name else "connection", type(e).__name__)
    if r.status_code != 200:
        err = _status_error(r.status_code)
        msg = _error_message(r)
        if msg:
            # geminifix: keep the provider's own reason ("model ... no longer
            # available to new users", billing) — masked, never the key
            err.detail = ("%s: %s" % (err.detail, msg))[:200]
        raise err
    try:
        return r.json()
    except Exception:
        raise ProviderError("server", "bad_json")


def _call_gemini(key, model, system, prompt, max_tokens, history=None):
    from . import gemini_breaker as GB
    if GB.is_open():
        raise ProviderError("billing", "http_402: gemini off (breaker)")
    contents = []
    for m in _messages(history, prompt):
        contents.append({"role": "model" if m["role"] == "assistant" else "user",
                         "parts": [{"text": m["content"]}]})
    gen = {"maxOutputTokens": int(max_tokens)}
    from .gemini_models import thinking_off_config
    off = thinking_off_config(model)
    if off and (_opts().get("klass") == "cheap" or _opts().get("no_thinking")):
        gen["thinkingConfig"] = off     # cheap tasks: no thinking (3.x: minimal by default)
    body = {"systemInstruction": {"parts": [{"text": system}]},
            "contents": contents, "generationConfig": gen}
    if _opts().get("web"):
        body["tools"] = [{"google_search": {}}]      # owner 01:12: grounding
    url = ("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent"
           % model)
    r = _post(url, body, {"x-goog-api-key": key, "content-type": "application/json"})
    if (r.get("promptFeedback") or {}).get("blockReason"):
        raise ProviderError("refusal", "blocked")
    cands = r.get("candidates") or []
    if cands and str(cands[0].get("finishReason", "")).upper() in (
            "SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII", "RECITATION"):
        raise ProviderError("refusal", cands[0].get("finishReason", ""))
    text = ""
    if cands:
        text = "".join(p.get("text", "") for p in
                       ((cands[0].get("content") or {}).get("parts") or [])
                       if not p.get("thought"))
    u = r.get("usageMetadata") or {}
    cached = int(u.get("cachedContentTokenCount", 0) or 0)
    itok = max(0, int(u.get("promptTokenCount", 0) or 0) - cached)
    otok = int(u.get("candidatesTokenCount", 0) or 0) + int(u.get("thoughtsTokenCount", 0) or 0)
    trunc = bool(cands) and str(cands[0].get("finishReason", "")).upper() == "MAX_TOKENS"
    if cands and _opts().get("web"):
        gm = cands[0].get("groundingMetadata") or {}
        links = []
        for ch in (gm.get("groundingChunks") or [])[:3]:
            w = ch.get("web") or {}
            if w.get("uri"):
                links.append("[%s](%s)" % ((w.get("title") or "source")[:40], w["uri"]))
        if links:
            text = text.rstrip() + "\n\n" + " · ".join(links)
    web_ran = bool(cands and _opts().get("web") and (
        (cands[0].get("groundingMetadata") or {}).get("webSearchQueries")))
    return text, itok, otok, {"cache_read": cached, "cache_write": 0, "model": model,
                              "truncated": trunc, "web_ran": web_ran}


# AF-13 provider retention hygiene: the request options each provider's API
# offers for "do not keep / do not train". OpenAI Chat Completions: store=False
# (never kept for distillation / evals / the dashboard log). Anthropic: no
# training on API data by default and no per-request retention switch (zero
# data retention is an account agreement). Gemini API: no per-request switch
# either — paid-tier (billing on) data is not used to improve Google products;
# the free tier IS. See owner_actions/AI_PROVIDER_RETENTION_BN.md.
OPENAI_NO_STORE = {"store": False}


def _call_openai(key, model, system, prompt, max_tokens, history=None):
    body = {"model": model,
            "messages": [{"role": "system", "content": system}] + _messages(history, prompt),
            "max_completion_tokens": int(max_tokens), **OPENAI_NO_STORE}
    r = _post("https://api.openai.com/v1/chat/completions", body,
              {"authorization": "Bearer %s" % key, "content-type": "application/json"})
    choices = r.get("choices") or []
    if not choices:
        raise ProviderError("empty")
    msg = choices[0].get("message") or {}
    if msg.get("refusal") or choices[0].get("finish_reason") == "content_filter":
        raise ProviderError("refusal")
    u = r.get("usage") or {}
    cached = int(((u.get("prompt_tokens_details") or {}).get("cached_tokens", 0)) or 0)
    itok = max(0, int(u.get("prompt_tokens", 0) or 0) - cached)
    return (msg.get("content") or ""), itok, int(u.get("completion_tokens", 0) or 0), \
        {"cache_read": cached, "cache_write": 0, "model": model,
         "truncated": choices[0].get("finish_reason") == "length"}


def _classify(e):
    if isinstance(e, ProviderError):
        return e
    try:
        import anthropic
        if isinstance(e, anthropic.APIError):
            return _anthropic_error(e)
    except ImportError:
        pass
    name = type(e).__name__.lower()
    if "timeout" in name:
        return ProviderError("timeout", type(e).__name__)
    if "connection" in name:
        return ProviderError("connection", type(e).__name__)
    return ProviderError("error", type(e).__name__)


def _unpack(res, model):
    """Provider seam result -> (text, in, out, cache_read, cache_write, model).
    Accepts the legacy 3-tuple (tests) or the 4-tuple with an extras dict."""
    text, itok, otok = res[0], int(res[1] or 0), int(res[2] or 0)
    extra = res[3] if len(res) > 3 and isinstance(res[3], dict) else {}
    used = extra.get("model") or model
    return (text or ""), itok, otok, int(extra.get("cache_read", 0) or 0), \
        int(extra.get("cache_write", 0) or 0), used


# ------------------------------------------------------------------ health
def health_probe(name, key, timeout=10):
    """Free reachability + auth check (list-models endpoints; no tokens).
    Returns (ok, detail)."""
    try:
        if name == "anthropic":
            client = _anthropic_client(key, timeout)
            client.models.list(limit=1)
            return True, "ok"
        rq = _http()
        if name == "openai":
            r = rq.get("https://api.openai.com/v1/models",
                       headers={"authorization": "Bearer %s" % key}, timeout=timeout)
        else:
            from . import gemini_breaker as GB
            if GB.is_open():
                return False, "billing_off"     # geminioff: daily probe only
            r = rq.get("https://generativelanguage.googleapis.com/v1beta/models?pageSize=1",
                       headers={"x-goog-api-key": key}, timeout=timeout)
        if r.status_code == 200:
            return True, "ok"
        return False, "http_%d" % r.status_code
    except Exception as e:  # noqa: BLE001
        return False, _classify(e).kind


# ------------------------------------------------------------------ generate
def mask_for_provider(task, data="", history=None, extra_system="", pii=None):
    """AF-2: -> (vault|None, task, data, history, extra_system). pii falsy =
    unchanged; True = a new trust Vault; a Vault = shared with the caller.
    The ONE masking step every pii=True call (and its CI eval) goes through."""
    if not pii:
        return None, task, data, history, extra_system
    from .agentcore import trust as _T
    vault = pii if isinstance(pii, _T.Vault) else _T.Vault()
    task, data, history, extra_system = vault.mask_request(task, data, history, extra_system)
    return vault, task, data, history, extra_system


def _web_search_usd(provider):
    """The search fee itself (tokens are counted separately): Claude web
    search $10 / 1,000; a Gemini grounded prompt is free inside the daily
    quota (web_route keeps us inside it)."""
    return 0.01 if provider == "anthropic" else 0.0


def generate(task, data="", tier="cheap", max_tokens=800, feature="", user=None,
             extra_system="", history=None, charge_action=None, digits=None,
             task_class=None, mode=None, out_meta=None, upgrade=False, pii=None,
             level="", web=False, stream=None, charge_min_credits=0):
    """Run one AI job through the router. `task` is the trusted instruction;
    `data` is untrusted user content (wrapped safely). `history` is optional
    prior {"role","content"} turns. `digits='bn'` returns Bangla digits.
    `task_class` ('main'|'cheap') overrides the feature/tier mapping.
    Returns (text, cost_usd). Raises AIUnavailable('no_key'|'budget'|
    'user_limit'|'credits'|'queued') — callers show a clean Bangla state.

    pricing-40: `mode` ('quick'|'smart'|'pro') is honoured ONLY while the
    PricingConfig credit_model block is enabled (owner approval); then the
    mode fixes the Anthropic model, effort, thinking, the hard input/output
    caps and the credits (ai_chat_<mode>; quick is free up to the daily
    quota). Disabled -> `mode` is ignored and nothing changes. `out_meta`
    (a dict) receives {"charged", "mode", "upgraded"}. `upgrade=True` (the
    caller's free hard-question check said so) runs a smart message on the
    pro model/caps — still charged as smart — while the user's plan has
    Opus auto-upgrades left this calendar month.

    AF-2 `pii`: True (or an agentcore.trust.Vault to share tokens with the
    caller) masks phones (Latin + Bangla digits), NID, account/card numbers
    and e-mails in task, data, history and extra_system with reversible
    tokens BEFORE any provider sees them, and puts the originals back into
    the returned text. The vault never leaves this server. `out_meta` gets
    {"pii_masked": n}."""
    from . import ai_router as R
    vault, task, data, history, extra_system = mask_for_provider(task, data, history,
                                                                 extra_system, pii)
    if vault is not None and isinstance(out_meta, dict):
        out_meta["pii_masked"] = len(vault.t2v)
    if vault is not None and vault.t2v:
        # the model is told what a token is, so it copies it instead of
        # guessing the hidden value (the router puts the real value back)
        extra_system = (extra_system + "\n" if extra_system else "") + P.PII_TOKEN_NOTE
    providers = _providers()
    if _ONLY_PROVIDER.get():
        providers = [p for p in providers if p[0] == _ONLY_PROVIDER.get()]
    if not providers:
        raise AIUnavailable("no_key")
    conf = R.cfg()
    if R.total_capped(conf):
        raise AIUnavailable("budget")
    if _user_over_limit(user):
        raise AIUnavailable("user_limit")
    # Plan credits: config-driven, per-model-TIER cost (never per provider),
    # ATOMIC pre-charge; refunded below if no provider answers.
    spec = None
    if mode:
        try:
            from . import billing
            from .logic import pricing_40 as P40
            cm = billing.cfg().get("credit_model") or {}
            if cm.get("enabled") and mode in P40.MODE_IDS:
                spec = P40.mode_spec(cm, mode)
                spec["quota"] = int(cm.get("quick_free_per_day") or 0)
        except Exception:  # noqa: BLE001 — a bad block never breaks AI
            spec = None
    if spec is None:
        mode = None
    # aifinal PART 3: the user's answer level (owner switch). It replaces the
    # mode path: fixed model + hard caps + its own credit price; never an
    # auto-upgrade; fallback only to the same or a cheaper model.
    lvl = None
    if level:
        try:
            from . import ai_levels_service as ALS
            if ALS.enabled():
                lvl = ALS.spec(level)
        except Exception:  # noqa: BLE001 — a bad block never breaks AI
            lvl = None
    if lvl is not None:
        spec, mode, upgrade = None, None, False
        from . import ai_levels_service as ALS
        if ALS.over_daily_limit(user, lvl["id"]):
            raise AIUnavailable("user_limit")
    if user is None:
        # aifinal PART 4: a call with no payer must be on the documented
        # free list; anything else is logged loudly (CI audits every caller)
        try:
            from . import ai_levels_service as ALS
            if not ALS.exempt(feature):
                log.warning("ai: call without a payer (feature=%s)", (feature or "-")[:40])
        except Exception:  # noqa: BLE001
            pass
    upgraded = False
    if spec is not None and mode == "smart" and upgrade and user is not None:
        try:
            from . import billing, plans
            from .logic import pricing_40 as P40
            cm = billing.cfg().get("credit_model") or {}
            cap = P40.upgrades_allowed(cm, plans.effective_plan(user))
            if cap > 0:
                now = timezone.localtime()
                month0 = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                used = AIUsage.objects.filter(user=user, ok=True, feature="chat.upgrade",
                                              created_at__gte=month0).count()
                if used < cap:
                    up = P40.mode_spec(cm, "pro")
                    spec.update({k: up[k] for k in ("model", "effort", "thinking", "in_cap",
                                                    "out_cap", "history_turns")})
                    upgraded = True
                    feature = "chat.upgrade"
        except Exception:  # noqa: BLE001 — never block the smart answer
            upgraded = False
    charged = 0
    spend_ref = ""
    web_extra = 0
    ad_fund = False
    if user is not None and lvl is not None:
        from . import billing
        # aimoney (owner 10 Nov, part G): an answer paid with rewarded-ad
        # credits runs at Normal with the shorter output, no web search
        try:
            from . import ad_money_service as AMS
            lvl, ad_fund = AMS.ad_level(user, lvl)
        except Exception:  # noqa: BLE001 — never breaks the answer
            ad_fund = False
        if ad_fund:
            web = False
            if isinstance(out_meta, dict):
                out_meta["ad_funded"] = True
        if web:
            # plansprep: the search is paid AFTER the answer and only when a
            # search really ran; no search for a balance that cannot pay it
            from . import ai_levels_service as ALS
            web_extra = ALS.web_credits()
            if int(getattr(user, "ai_credits", 0) or 0) < lvl["credits"] + web_extra:
                web = False
        res = billing.charge(user, "ai_level_" + lvl["id"], qty=1, note=feature or lvl["id"],
                             exact=lvl["credits"], paid_only=not lvl["free_ok"])
        if not res["ok"]:
            raise AIUnavailable("budget" if res.get("reason") == "guard_over" else "credits")
        charged = res["charged"]
        spend_ref = res.get("spend_ref", "")
    elif user is not None and spec is not None:
        from . import billing
        from .logic import pricing_40 as P40
        action = P40.MODE_ACTION[mode]
        if action not in billing.cfg()["action_costs"]:
            action = "ai_msg_medium"        # never free by accident
        free = False
        if mode == "quick" and spec["quota"] > 0:
            used = AIUsage.objects.filter(user=user, feature=(feature or "")[:40], ok=True,
                                          credits_charged=0,
                                          created_at__gte=R.day_start()).count()
            free = used < spec["quota"]
        if not free:
            res = billing.charge(user, action, qty=1, note=feature or action)
            if not res["ok"]:
                raise AIUnavailable("budget" if res.get("reason") == "guard_over"
                                    else "credits")
            charged = res["charged"]
            spend_ref = res.get("spend_ref", "")
    elif user is not None:
        from . import billing
        from .logic import pricing
        # Profit-guard model-downgrade hook: a FREE user's action under a
        # 'near' guard drops one rung (strong->medium->cheap).
        tier = billing.effective_tier(user, tier)
        action = pricing.TIER_ACTION.get(tier, "ai_msg_cheap")
        if charge_action:      # e.g. web_answer prices search + LLM as one action
            action = charge_action
        # meetings: a caller that priced the job's WORST case through Profit
        # Guard (and showed that price first) raises the charge to it
        extra = ({"min_credits": int(charge_min_credits)}
                 if charge_min_credits else {})
        res = billing.charge(user, action, qty=1, note=feature or action,
                             **extra)
        if not res["ok"]:
            raise AIUnavailable("budget" if res.get("reason") == "guard_over"
                                else "credits")
        charged = res["charged"]
        spend_ref = res.get("spend_ref", "")

    klass = task_class if task_class in C.CLASSES else C.task_class(tier, feature, conf)
    keys = dict(providers)
    order = [p for p in C.ORDER[klass] if p in keys]
    # (provider, model-or-None) pairs; None = the router's model for the slot
    pairs = [(p, None) for p in order]
    if lvl is not None:
        pairs = [(p, m) for p, m in [(lvl["provider"], lvl["model"])] + lvl["fallbacks"]
                 if p in keys]
        if web and "gemini" in keys:
            # plansprep (item 9): the free daily Gemini grounding quota first
            from . import ai_levels_service as ALS
            try:
                gm = ALS.gemini_web_model()
                if ALS.gemini_web_left() > 0:
                    pairs = [("gemini", gm)] + [x for x in pairs if x != ("gemini", gm)]
                else:
                    pairs = [x for x in pairs if x[0] != "gemini"] or pairs
            except Exception:  # noqa: BLE001 — routing never breaks the answer
                pass
        order = [p for p, _ in pairs]
    system = P.system_prompt(extra_system)
    prompt = task + (f"\n\n<data>\n{data}\n</data>" if data else "")
    if not task:
        prompt = prompt.lstrip()
    opts = {"timeout": conf["timeouts_s"][klass], "klass": klass,
            "effort": C.effort_for(conf, tier, klass),
            "server_fallback": conf["server_fallback"]}
    if stream is not None:
        opts["stream"] = stream          # aichat-nine: live sentences to the chat
    if spec is not None:
        from .logic import pricing_40 as P40
        prompt, history = P40.fit_input(system, prompt, history, spec["in_cap"],
                                        spec["history_turns"])
        max_tokens = spec["out_cap"]
        opts.update({"effort": spec["effort"], "hard_cap": True,
                     "thinking": "off" if spec["thinking"] != "adaptive" else None,
                     "cache": bool(spec.get("cache", True))})
    if lvl is not None:
        from .logic import pricing_40 as P40
        prompt, history = P40.fit_input(system, prompt, history, lvl["in_cap"],
                                        lvl["history_turns"])
        max_tokens = lvl["out_cap"]
        opts.update({"effort": "low", "hard_cap": True, "thinking": "off",
                     "no_thinking": True, "cache": True, "web": bool(web)})

    attempts = []
    skipped_cap = 0
    stop_kind = ""
    t_all = _time.monotonic()
    from . import ai_health as AH
    from .gemini_models import resolve as _gemini_resolve
    for name, fixed_model in pairs:
        if R.provider_capped(name, conf):
            attempts.append(name + ":cap")
            skipped_cap += 1
            continue
        model = fixed_model or C.model_for(conf, name, tier, klass)
        if name == "gemini" and fixed_model:
            model = _gemini_resolve(model, "text", conf["prices"])
        if spec is not None and name == "anthropic":
            model = spec["model"]
        # geminifix: a 404 (model retired) / 402 (billing) / 401-403 key is
        # skipped for down_min minutes — straight to the next same-or-cheaper
        # provider, no doomed call, nothing charged for it
        if AH.is_down(name, model):
            attempts.append(name + ":down")
            continue
        if not R.allow(name, conf):
            attempts.append(name + ":circuit")
            continue
        fn = globals()["_call_" + name]
        call_max = max_tokens
        if lvl is not None and lvl.get("fallback_out_cap") and (name, fixed_model) != (
                lvl["provider"], lvl["model"]) and name != "gemini":
            # plansprep (item 13): Better on its Haiku fallback gets the
            # longer answer budget (still 1 credit by the formula)
            call_max = int(lvl["fallback_out_cap"])
        token = _CALL_OPTS.set(opts)
        t0 = _time.monotonic()
        try:
            out = fn(keys[name], model, system, prompt, call_max, history=history)
            text, itok, otok, cr, cw, used = _unpack(out, model)
            truncated = bool(len(out) > 3 and isinstance(out[3], dict) and out[3].get("truncated"))
            text = P.normalize_output(text, digits)
            if not text:
                raise ProviderError("empty")
        except Exception as e:  # noqa: BLE001 — classified below
            err = _classify(e)
            attempts.append("%s:%s" % (name, err.kind))
            if err.circuit:
                R.record(name, False, conf, error=err.kind)
            if err.kind in AH.HARD_KINDS:
                code, _, why = (err.detail or "").partition(": ")
                AH.mark_down(name, model, err.kind, code, why, conf)
            elif name == "gemini":
                # geminioff: "prepayment credits depleted" can come as a 429
                from . import gemini_breaker as GB
                code, _, why = (err.detail or "").partition(": ")
                GB.note_failure(code, why)
            if not err.failover:
                log.error("ai: %s %s bad request (no failover): %s", name, model,
                          _safe_detail(err.detail))
                stop_kind = err.kind
                break
            continue
        finally:
            _CALL_OPTS.reset(token)
        latency = int((_time.monotonic() - t0) * 1000)
        R.record(name, True, conf, slow=latency > conf["slow_ms"][klass])
        cost = C.cost_usd(conf, used, itok, otok, cr, cw)
        web_ran = bool(len(out) > 3 and isinstance(out[3], dict) and out[3].get("web_ran"))
        if web_ran:
            cost += _web_search_usd(name)
        hops = len(attempts)
        attempts.append(name + (":ok:web" if web_ran else ":ok"))
        if web_ran and user is not None and lvl is not None and web_extra > 0:
            try:
                from . import billing
                wr = billing.charge(user, "ai_web_search", qty=1, note="web:" + name,
                                    exact=web_extra, paid_only=False)
                if wr.get("ok"):
                    charged += int(wr.get("charged") or 0)
            except Exception:  # noqa: BLE001 — the answer is already given
                log.warning("ai: web search charge failed")
        AIUsage.objects.create(
            user=user, feature=(feature or "")[:40], model=used[:40],
            input_tokens=itok, output_tokens=otok, cost_usd=cost,
            provider=name, tier=tier, task_class=klass, latency_ms=latency,
            ok=True, hops=hops,
            attempts="|".join(attempts + (["adfund"] if ad_fund else []))[:240],
            cache_read_tokens=cr, cache_write_tokens=cw, credits_charged=charged,
            level=(level or "")[:10])
        if isinstance(out_meta, dict):
            out_meta.update({"charged": charged, "mode": mode or "", "upgraded": upgraded,
                             "truncated": truncated,
                             # aiqual: what really answered (the AI exam
                             # checks Claude-only while Gemini is off, and
                             # the +web credits only when a search ran)
                             "provider": name, "model": used, "web_ran": web_ran,
                             "spend_ref": spend_ref})   # aileft: Stop returns the same lots
        try:
            from . import billing
            billing.record_ai_cost_usd(cost)     # Profit Guard (USD -> ৳ ledger)
        except Exception:
            pass
        R.check_alerts(conf)
        if vault is not None:
            text = vault.unmask(text)
        return text, cost

    # every provider failed / was skipped -> honest state, never a fake answer
    all_capped = bool(order) and skipped_cap == len(order)
    kind = "budget" if all_capped else (stop_kind or "all_failed")
    try:
        AIUsage.objects.create(
            user=user, feature=(feature or "")[:40], model="", cost_usd=0.0,
            tier=tier, task_class=klass, ok=False, hops=len(attempts),
            attempts="|".join(attempts)[:240], error_kind=kind[:30],
            latency_ms=int((_time.monotonic() - t_all) * 1000),
            level=(level or "")[:10], credits_charged=charged,
            refunded=charged if (user is not None and charged) else 0)
    except Exception:
        pass
    if user is not None and charged:
        from . import billing
        # billing-v2 rule N: back to the SAME bucket(s) the charge came from
        billing.credit(user, "adjust", charged, note="ai_refund", spend_ref=spend_ref)
    raise AIUnavailable("budget" if all_capped else "queued")


def status():
    """Public (AllowAny) AI state — provider-neutral on purpose."""
    return {
        "enabled": key_present() or bool(_providers()),
        "available": available(),
        "today_spend_usd": round(_today_spend(), 4),
        "daily_budget_usd": daily_budget_usd(),
    }

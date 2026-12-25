"""legacy-price (owner 24 Dec, mockup 06_legacy_inactivity): Profit Guard rule
for the PAID steps of the digital-legacy "if I stop responding" ladder.

Owner decision: push, email and in-app steps are FREE. The SMS and call steps
run ONLY when
  (1) the SMS gateway is set up (core.sms_service.ready()), and
  (2) their worst-case cost is covered inside the ONE-TIME legacy price with
      the company's margin kept (Profit Guard: at least `min_margin`, never
      below the 40 % owner rule).

Owner Admin -> Pricing -> "legacy" edits these flat numbers (pricing config
block "legacy"). The default one-time price is 0 (digital legacy is not sold
as a paid product yet), so SMS/call steps stay OFF and the app says so
honestly — the free steps still run.

Worst case per user = `cycles_covered` ladders x (SMS parts to the owner x the
real cost of one SMS part + calls to the owner x the cost of one call). The
price counted is what the company keeps after the store/gateway cut and VAT.
"""

DEFAULTS = {
    "one_time_price_bdt": 0.0,     # 0 = not sold yet -> paid steps OFF
    "sms_parts_per_cycle": 2,      # one Bangla SMS to the owner (Unicode = 2 parts)
    "calls_per_cycle": 1,          # one call to the owner
    "call_cost_bdt": 2.5,          # worst-case cost of one short call (৳)
    "cycles_covered": 3,           # the owner may go quiet more than once
    "min_margin": 0.40,            # Profit Guard: never below the 40 % rule
}

_BOUNDS = {
    "one_time_price_bdt": (0.0, 100000.0),
    "sms_parts_per_cycle": (0, 10),
    "calls_per_cycle": (0, 5),
    "call_cost_bdt": (0.0, 100.0),
    "cycles_covered": (1, 20),
    "min_margin": (0.40, 0.95),
}
_INTS = ("sms_parts_per_cycle", "calls_per_cycle", "cycles_covered")


def defaults():
    return dict(DEFAULTS)


def normalize_cfg(raw):
    raw = raw if isinstance(raw, dict) else {}
    out = {}
    for k, d in DEFAULTS.items():
        lo, hi = _BOUNDS[k]
        try:
            v = float(raw.get(k, d))
        except (TypeError, ValueError):
            v = float(d)
        if v != v:            # NaN
            v = float(d)
        v = max(lo, min(hi, v))
        out[k] = int(v) if k in _INTS else round(v, 2)
    return out


def net_price_bdt(cfg):
    """What the company keeps from the one-time price (worst cut: the larger
    of the store fee and the gateway fee, then VAT)."""
    lg = normalize_cfg((cfg or {}).get("legacy"))
    cut = max(float((cfg or {}).get("play_fee") or 0), float((cfg or {}).get("gateway_fee") or 0))
    vat = float((cfg or {}).get("vat") or 0)
    return max(0.0, lg["one_time_price_bdt"] * (1 - cut - vat))


def worst_cost_bdt(cfg, kind):
    """Worst-case lifetime cost of the `kind` ('sms' | 'call') steps."""
    lg = normalize_cfg((cfg or {}).get("legacy"))
    if kind == "sms":
        part = float(((cfg or {}).get("sms") or {}).get("default_cost_per_segment_bdt") or 0.35)
        per = lg["sms_parts_per_cycle"] * part
    else:
        per = lg["calls_per_cycle"] * lg["call_cost_bdt"]
    return round(per * lg["cycles_covered"], 2)


def covered(cfg, kind):
    """True when the SMS + call steps' worst case (both together: they go
    out in the same step) fits inside the price with the margin kept."""
    lg = normalize_cfg((cfg or {}).get("legacy"))
    need = worst_cost_bdt(cfg, "sms") + worst_cost_bdt(cfg, "call")
    budget = net_price_bdt(cfg) * (1 - lg["min_margin"])
    return lg["one_time_price_bdt"] > 0 and need <= budget

"""farm-feed — REMAINING_WORK new-6 part 1 (mockup 83). The livestock feed
calculator. Owner condition (inbox 031): it is released ONLY when real
figures from the Department of Livestock Services (DLS) guide are in, with
the source and its date — never an estimate, never a placeholder. Until the
table file exists (and is complete), `guide()` says unavailable, the API
refuses, and the app hides the calculator.

Table file: backend/core/data/dls_feed_guide.json (NOT shipped; whoever has
the published DLS figures adds it with the source line and date):
  {"source": "<publication name>", "date": "YYYY-MM-DD", "url": "<optional>",
   "animals": [{"key": "cow_milking", "label_bn": "...", "label_en": "...",
                "items": [{"key": "green_fodder", "label_bn": "...", "label_en": "...",
                           "kg_per_100kg_bw": 0.0, "kg_per_litre_milk": 0.0}]}]}
"""
import json
import os
from datetime import date

PATH = os.path.join(os.path.dirname(__file__), "data", "dls_feed_guide.json")
MAX_WEIGHT = 1200
MAX_MILK = 60


def _load(path=None):
    p = path or PATH
    try:
        with open(p, encoding="utf-8") as f:
            t = json.load(f)
    except (OSError, ValueError):
        return None
    try:
        if not str(t.get("source") or "").strip():
            return None
        date.fromisoformat(str(t.get("date")))
        animals = t.get("animals") or []
        if not animals:
            return None
        for a in animals:
            if not a.get("key") or not a.get("items"):
                return None
            for it in a["items"]:
                if not it.get("key"):
                    return None
                float(it.get("kg_per_100kg_bw") or 0)
                float(it.get("kg_per_litre_milk") or 0)
    except (TypeError, ValueError, AttributeError):
        return None
    return t


def guide(lang="bn", path=None):
    """{available, source, date, animals:[{key, label}]} — available False
    until a complete, dated DLS table is in."""
    t = _load(path)
    if t is None:
        return {"available": False}
    return {"available": True, "source": t["source"], "date": t["date"], "url": t.get("url") or "",
            "animals": [{"key": a["key"], "label": a.get("label_bn" if lang != "en" else "label_en") or a["key"]}
                        for a in t["animals"]]}


def compute(animal, weight_kg, milk_l=0, lang="bn", path=None):
    """-> ({source, date, items:[{key, label, kg}]}, None) or (None, reason)."""
    t = _load(path)
    if t is None:
        return None, "not_available"
    a = next((x for x in t["animals"] if x["key"] == animal), None)
    if a is None:
        return None, "bad_animal"
    try:
        w = float(str(weight_kg).translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")))
        m = float(str(milk_l or 0).translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")))
    except (TypeError, ValueError):
        return None, "bad_number"
    if not (1 <= w <= MAX_WEIGHT) or not (0 <= m <= MAX_MILK):
        return None, "bad_number"
    items = []
    for it in a["items"]:
        kg = float(it.get("kg_per_100kg_bw") or 0) * w / 100 + float(it.get("kg_per_litre_milk") or 0) * m
        items.append({"key": it["key"], "label": it.get("label_bn" if lang != "en" else "label_en") or it["key"],
                      "kg": round(kg, 2)})
    return {"source": t["source"], "date": t["date"], "items": items}, None

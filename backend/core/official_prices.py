"""vision-8 (24 Dec, VISION_GAP_24DEC N-8): OFFICIAL market prices the OWNER
types in Owner Admin (CSV paste) — TCB's daily Dhaka retail list and DAM
(Department of Agricultural Marketing) prices. Nothing here reads a website:
the owner copies the figure the body published and names the date.

* ``parse_csv(text)`` — pasted lines -> (rows, problems). One line per price:
  ``source,item,unit,min,max,as_of[,code][,market]`` (a header line is
  skipped; Bangla digits are fine; ``max`` blank = ``min``).
* ``save_rows(owner, rows)`` — upsert by (source, item, unit, as_of).
* ``latest()`` — the newest row per (source, item, unit).
* ``merged_view(base)`` — what GET /prices/official serves: the TCB file
  view (core.tcb_prices) UNCHANGED when the owner entered nothing (byte-
  identical), else the owner's newest rows first (each with source + date +
  stale) followed by the file items they do not replace.
* ``resolver(today)(code, keywords, unit_words)`` — the cost estimator's official
  rate for a template line: {value, source, date, min, max} or None.

Stale: TCB publishes every working day (older than 4 days = stale, same rule
as core.tcb_prices); DAM weekly (older than 7 days = stale).
"""
import re
from datetime import date
from decimal import Decimal, InvalidOperation

from django.utils import timezone

SOURCES = ("TCB", "DAM")
STALE_DAYS = {"TCB": 4, "DAM": 7}
SOURCE_URL = {"TCB": "https://tcb.gov.bd/pages/daily-rmps", "DAM": "https://dam.gov.bd"}
MAX_ROWS = 400
MAX_PRICE = Decimal("1000000")
MAX_AGE_DAYS = 2 * 366
_CODE = re.compile(r"^[a-z0-9_]{1,32}$")
_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
HEADER_WORDS = ("source", "উৎস")


def _num(raw):
    s = str(raw or "").strip().translate(_BN_DIGITS).replace(",", "").replace("৳", "")
    if not s:
        return None
    try:
        n = Decimal(s)
    except InvalidOperation:
        return "bad"
    if not n.is_finite():
        return "bad"
    return n.quantize(Decimal("0.01"))


def _split(line):
    """CSV-ish split: commas, or tabs when the owner pasted from a sheet.
    Quotes around a cell are dropped ("Rice, coarse" stays one cell)."""
    import csv
    import io
    delim = "\t" if "\t" in line else ","
    try:
        return [c.strip() for c in next(csv.reader(io.StringIO(line), delimiter=delim))]
    except (StopIteration, csv.Error):
        return []


def parse_csv(text, today=None):
    """-> (rows, problems). rows: [{source, item, unit, min, max, as_of, code,
    market}]; problems: [(line_no, key)] with key in bad_source | no_item |
    bad_price | bad_range | bad_date | future_date | too_old | bad_code |
    too_many | too_few_cells. A line with a problem is NOT saved; the rest are."""
    today = today or timezone.localdate()
    rows, problems = [], []
    lines = str(text or "").splitlines()
    for no, raw in enumerate(lines, start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        cells = _split(line)
        if cells and cells[0].strip().lower() in HEADER_WORDS:
            continue
        if len(rows) >= MAX_ROWS:
            problems.append((no, "too_many"))
            break
        if len(cells) < 6:
            problems.append((no, "too_few_cells"))
            continue
        cells += [""] * 2
        src = cells[0].strip().upper()
        if src not in SOURCES:
            problems.append((no, "bad_source"))
            continue
        item = re.sub(r"\s+", " ", cells[1]).strip()[:80]
        if not item:
            problems.append((no, "no_item"))
            continue
        unit = re.sub(r"\s+", " ", cells[2]).strip()[:40]
        lo, hi = _num(cells[3]), _num(cells[4])
        if lo is None and hi not in (None, "bad"):
            lo = hi
        if hi is None and lo not in (None, "bad"):
            hi = lo
        if lo in (None, "bad") or hi in (None, "bad") or lo <= 0 or hi <= 0 \
                or hi > MAX_PRICE or lo > MAX_PRICE:
            problems.append((no, "bad_price"))
            continue
        if lo > hi:
            problems.append((no, "bad_range"))
            continue
        try:
            as_of = date.fromisoformat(cells[5].strip().translate(_BN_DIGITS))
        except ValueError:
            problems.append((no, "bad_date"))
            continue
        if as_of > today:
            problems.append((no, "future_date"))
            continue
        if (today - as_of).days > MAX_AGE_DAYS:
            problems.append((no, "too_old"))
            continue
        code = cells[6].strip().lower()
        if code and not _CODE.match(code):
            problems.append((no, "bad_code"))
            continue
        rows.append({"source": src, "item": item, "unit": unit, "min": lo, "max": hi,
                     "as_of": as_of, "code": code, "market": cells[7].strip()[:80]})
    return rows, problems


def save_rows(owner, rows):
    """Upsert; -> {"created": n, "updated": n}."""
    from .models import OfficialPrice
    created = updated = 0
    for r in rows:
        _obj, new = OfficialPrice.objects.update_or_create(
            source=r["source"], item=r["item"], unit=r["unit"], as_of=r["as_of"],
            defaults={"price_min": r["min"], "price_max": r["max"], "code": r["code"],
                      "market": r["market"], "updated_by": owner})
        created += int(new)
        updated += int(not new)
    return {"created": created, "updated": updated}


def delete_row(pk):
    """-> the deleted row as a dict (for the audit), or None."""
    from .models import OfficialPrice
    row = OfficialPrice.objects.filter(pk=pk).first()
    if row is None:
        return None
    before = row_dict(row)
    row.delete()
    return before


def _money(d):
    f = float(d)
    return int(f) if f == int(f) else round(f, 2)


def row_dict(row, today=None):
    today = today or timezone.localdate()
    return {"id": row.id, "source": row.source, "item": row.item, "unit": row.unit,
            "code": row.code, "market": row.market,
            "min": _money(row.price_min), "max": _money(row.price_max),
            "date": row.as_of.isoformat(),
            "stale": (today - row.as_of).days > STALE_DAYS.get(row.source, 4)}


def latest(today=None):
    """Newest row per (source, item, unit), TCB first then DAM, each in the
    order the owner's items were first entered. One query."""
    from .models import OfficialPrice
    seen, out = set(), []
    qs = OfficialPrice.objects.order_by("-as_of", "id").only(
        "id", "source", "item", "unit", "code", "market", "price_min", "price_max", "as_of")
    for row in qs[:5000]:
        key = (row.source, row.item, row.unit)
        if key in seen:
            continue
        seen.add(key)
        out.append(row)
    out.sort(key=lambda r: (SOURCES.index(r.source), r.item))
    return [row_dict(r, today) for r in out]


def owner_rows(limit=300):
    """Owner Admin list: every row, newest first."""
    from .models import OfficialPrice
    return [row_dict(r) for r in OfficialPrice.objects.order_by("-as_of", "source", "item")[:limit]]


def merged_view(base, today=None):
    """GET /prices/official. `base` = core.tcb_prices.public_view(). With no
    owner rows the base dict is returned AS IS (golden: byte-identical)."""
    rows = latest(today)
    if not rows:
        return base
    today = today or timezone.localdate()
    out = dict(base)
    owner_items = []
    replaced = set()
    for r in rows:
        owner_items.append({"name": r["item"], "unit": r["unit"], "group": "",
                            "min": r["min"], "max": r["max"],
                            "source": r["source"], "date": r["date"], "stale": r["stale"],
                            "market": r["market"], "entered": "owner"})
        if r["source"] == "TCB":
            replaced.add((r["item"], r["unit"]))
    file_items = [it for it in (base.get("items") or [])
                  if (it.get("name"), it.get("unit")) not in replaced]
    tcb_dates = [r["date"] for r in rows if r["source"] == "TCB"]
    top = max(tcb_dates) if tcb_dates else max(r["date"] for r in rows)
    if base.get("connected") and base.get("date") and base["date"] > top:
        top = base["date"]
    try:
        stale = (today - date.fromisoformat(top)).days > STALE_DAYS["TCB" if tcb_dates else "DAM"]
    except ValueError:
        stale = True
    # 019: every price carries "সূত্র: <body>, <date>" (its own body + date)
    from . import tcb_prices
    sl = tcb_prices.source_lines("TCB" if (tcb_dates or base.get("connected")) else "DAM", top)
    out.update({"connected": True, "date": top, "stale": stale,
                "source_line_bn": sl["bn"], "source_line_en": sl["en"],
                "items": tcb_prices.with_source_lines(owner_items, "TCB", top) + file_items,
                "owner_entries": len(owner_items)})
    return out


def _mid(lo, hi):
    v = (Decimal(str(lo)) + Decimal(str(hi))) / 2
    v = v.quantize(Decimal("0.01"))
    return int(v) if v == int(v) else float(v)


def resolver(today=None):
    """-> rate(code, keywords=(), unit_words=()) for the cost estimator. The
    owner rows (one query) and the TCB file are read ONCE per request, however
    many template lines ask. Owner rows by CODE first (the owner tagged the
    row, so the unit is the owner's responsibility), else a name keyword match
    on owner rows then on the TCB file list — and only when the unit names the
    same measure (kg / litre / ...). Fresh beats stale, newer beats older.
    rate(...) -> {value (mid of min–max), min, max, source, date, stale, item,
    unit} or None (never guessed)."""
    rows = latest(today)
    cache = {}

    def file_items():
        if "v" not in cache:
            from . import tcb_prices
            cache["v"] = tcb_prices.public_view(today)
        return cache["v"]

    def rate(code, keywords=(), unit_words=()):
        def unit_ok(u):
            u = (u or "").lower()
            return not unit_words or any(w in u for w in unit_words)

        picks = [r for r in rows if code and r["code"] == code]
        if not picks:
            picks = [r for r in rows if unit_ok(r["unit"])
                     and any(k in r["item"].lower() for k in keywords)]
        if not picks and keywords:
            view = file_items()
            if view.get("connected"):
                for it in view.get("items") or []:
                    name = str(it.get("name") or "").lower()
                    if unit_ok(it.get("unit")) and any(k in name for k in keywords):
                        picks.append({"source": "TCB", "min": it["min"], "max": it["max"],
                                      "date": view.get("date") or "",
                                      "stale": bool(view.get("stale")),
                                      "unit": it.get("unit", ""), "item": it.get("name")})
                        break
        if not picks:
            return None
        fresh = [r for r in picks if not r.get("stale")]
        best = max(fresh or picks, key=lambda r: r.get("date") or "")
        return {"value": _mid(best["min"], best["max"]), "min": best["min"],
                "max": best["max"], "source": best["source"], "date": best.get("date") or "",
                "stale": bool(best.get("stale")), "item": best.get("item", ""),
                "unit": best.get("unit", "")}
    return rate

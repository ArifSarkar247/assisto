"""নতুন-৫ (Ramadan 2027, deadline 31 Jan 2027): the OFFICIAL 64-district
sehri / iftar timetable the OWNER pastes in Owner Admin, and the switch that
makes every phone use it instead of the calculated table.

Why: until the owner switches it on, every sehri / iftar time in the app is
CALCULATED (core.logic.ramadan.ifb_times — NOAA sun position, dawn at 18 deg,
sehri 3 min before dawn, iftar 3 min after sunset, district headquarters
point) and labelled "calculated" everywhere (CALC_LABEL). Islamic Foundation
Bangladesh (IFB) publishes the official table (Ramadan 1448 / 2027: published
15 Dec 2026 on islamicfoundation.gov.bd, one table per district; its method
uses the district's easternmost point for sehri and westernmost point for
iftar, so it can differ from the calculation by a minute or two). Nothing here
reads a website: the owner copies the published table and names the source
and the publication date; both are shown with every official time.

Stored in core.models.AdminFlagState key KEY (no migration):
    state = {"on": bool, "source": str, "published": "YYYY-MM-DD",
             "rows": {district_code: {"YYYY-MM-DD": ["HH:MM", "HH:MM"]}}}
Every edit is audited by the Owner Admin view (OwnerAudit) and kept in the
row's own short audit list.

Paste format (``parse``): either CSV lines ``district,date,sehri,iftar`` (a
header line is skipped; tabs fine; Bangla digits fine), or the text copied
from a district's PDF: a line with only the district name, then one line per
day that holds a date (``2027-02-09``, ``09/02/2027`` or ``৯ ফেব্রুয়ারি``)
and two or three times (sehri, [fajr,] iftar — the first is sehri, the last
iftar; iftar is afternoon, so ``5:52`` means 17:52). Each row is checked
against the calculation: more than MAX_DIFF_MIN apart = a typo, refused with
its line number.
"""
import logging
import re
import threading
from datetime import date, timedelta

from django.utils import timezone

from .logic import ramadan as R

log = logging.getLogger(__name__)

KEY = "ramadan_table"
MAX_LINES = 4000             # 64 districts x 31 days = 1984 rows, plus headers
MAX_DIFF_MIN = 15            # official vs calculated; more = a typo
MAX_DAYS_AHEAD = 400
MAX_DAYS_PAST = 60
AUDIT_KEEP = 50
# Bangladesh all year: dawn ~03:40-05:25, sunset ~17:10-18:50 (Dhaka time)
SEHRI_RANGE = (3 * 60, 6 * 60)
IFTAR_RANGE = (16 * 60 + 45, 19 * 60 + 15)

CALC_LABEL = {
    "kind": "calculated", "official": False,
    "method": ("Calculated, not the official timetable: NOAA sun position for the "
               "district headquarters; dawn (Subh-e-Sadiq) = sun 18 deg below the "
               "horizon; sehri ends 3 minutes before dawn; iftar 3 minutes after sunset."),
    "checked": ("Checked against Islamic Foundation Bangladesh's published Dhaka times "
                "for Ramadan 2027 (published 15 Dec 2026): 9 Feb sehri 05:18 / iftar "
                "17:52, 10 Mar sehri 04:57 / iftar 18:07 — the calculation is within "
                "2 minutes and on the safe side (sehri earlier, iftar later)."),
    "follow": "If your district's Islamic Foundation timetable differs, follow it.",
}
# test-pinned (tests_ramadan2027): IFB Dhaka, Ramadan 1448, as reported by
# Prothom Alo and bdnews24 on 16 Dec 2026
IFB_2027_DHAKA_CHECK = (
    (date(2027, 2, 9), "05:18", "17:52"),
    (date(2027, 3, 10), "04:57", "18:07"),
)

_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_TIME = re.compile(r"(?<![\d])(\d{1,2})[:.](\d{2})(?![\d])\s*(am|pm|a\.m\.|p\.m\.)?", re.I)
_ISO = re.compile(r"(?<!\d)(\d{4})-(\d{1,2})-(\d{1,2})(?!\d)")
_DMY = re.compile(r"(?<!\d)(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})(?!\d)")
_MONTHS = (
    (1, ("জানু", "jan")), (2, ("ফেব্রু", "ফেব", "feb")), (3, ("মার্চ", "mar")),
    (4, ("এপ্রি", "apr")), (5, ("মে", "may")), (6, ("জুন", "jun")),
    (7, ("জুলা", "jul")), (8, ("আগ", "aug")), (9, ("সেপ্টে", "sep")),
    (10, ("অক্টো", "oct")), (11, ("নভে", "nov")), (12, ("ডিসে", "dec")),
)
_MONTH_RE = re.compile(
    r"(?<!\d)(\d{1,2})\s*(?:st|nd|rd|th)?\s*("
    + "|".join(sorted({re.escape(p) for _m, ps in _MONTHS for p in ps}, key=len, reverse=True))
    + r")", re.I)

_LOCK = threading.Lock()
_CACHE = {"at": None, "state": None}


# ------------------------------------------------------------------ helpers
def _districts():
    from .logic.missing_rules import DISTRICTS  # (code, en, bn, lat, lng)
    return DISTRICTS


def _norm(s):
    return re.sub(r"\s+", " ", str(s or "").strip().lower())


def _district_index():
    idx = {}
    for code, en, bn, _la, _ln in _districts():
        for k in (code, en, bn):
            idx[_norm(k)] = code
    # common spellings
    for alt, code in (("chittagong", "chattogram"), ("chattagram", "chattogram"),
                      ("comilla", "cumilla"), ("barisal", "barishal"),
                      ("jessore", "jashore"), ("bogra", "bogura"),
                      ("coxs bazar", "coxsbazar"), ("cox bazar", "coxsbazar"),
                      ("khagrachari", "khagrachhari"), ("jhalakathi", "jhalokati"),
                      ("chapai nawabganj", "chapainawabganj"), ("netrakona", "netrokona")):
        if any(c == code for c, *_r in _districts()):
            idx.setdefault(alt, code)
    return idx


def district_code(text):
    s = _norm(text).strip(" :-—|")
    for pre in ("district:", "district", "জেলা:", "জেলা"):
        if s.startswith(pre):
            s = s[len(pre):].strip(" :-—|")
    s = re.sub(r"\s*(জেলা|district)$", "", s).strip()
    return _district_index().get(s)


def _mins(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def _hhmm(total):
    return "%02d:%02d" % (total // 60, total % 60)


def _row_problem(code, d, sehri, iftar):
    """None, or a problem key, for one official row vs the calculation."""
    s, i = _mins(sehri), _mins(iftar)
    if not SEHRI_RANGE[0] <= s <= SEHRI_RANGE[1]:
        return "rt_sehri_range"
    if not IFTAR_RANGE[0] <= i <= IFTAR_RANGE[1]:
        return "rt_iftar_range"
    row = R.district_row(code)
    calc = R.ifb_times(d, row[3], row[4])
    if (abs(_mins(calc["sehri_end"]) - s) > MAX_DIFF_MIN
            or abs(_mins(calc["iftar"]) - i) > MAX_DIFF_MIN):
        return "rt_far"
    return None


def _infer_year(month, day, ref):
    for y in (ref.year - 1, ref.year, ref.year + 1):
        try:
            d = date(y, month, day)
        except ValueError:
            continue
        if d >= ref - timedelta(days=MAX_DAYS_PAST):
            return d
    return None


def _find_date(line, ref):
    """-> (date|None|"bad", line without the date text)."""
    for rx, order in ((_ISO, "ymd"), (_DMY, "dmy")):
        m = rx.search(line)
        if m:
            a, b, c = (int(x) for x in m.groups())
            y, mo, d = (a, b, c) if order == "ymd" else (c, b, a)
            try:
                return date(y, mo, d), line[:m.start()] + " " + line[m.end():]
            except ValueError:
                return "bad", line
    m = _MONTH_RE.search(line)
    if m:
        day = int(m.group(1))
        word = m.group(2).lower()
        month = next(n for n, ps in _MONTHS if any(word == p.lower() for p in ps))
        d = _infer_year(month, day, ref)
        rest = line[:m.start()] + " " + line[m.end():]
        return (d if d else "bad"), rest
    return None, line


def _times(text):
    out = []
    for m in _TIME.finditer(text):
        h, mi = int(m.group(1)), int(m.group(2))
        ap = (m.group(3) or "").lower().replace(".", "")
        if mi > 59 or h > 23:
            return "bad"
        if ap == "pm" and h < 12:
            h += 12
        if ap == "am" and h == 12:
            h = 0
        out.append((h, mi, bool(ap)))
    return out


def parse(text, today=None, ref=None):
    """Pasted text -> (rows, problems, ignored).

    rows = [(code, date, "HH:MM" sehri, "HH:MM" iftar)]; problems =
    [(line_no, key)]; ignored = lines without any time (PDF titles, notes)."""
    today = today or timezone.localdate()
    ref = ref or today
    rows, problems, ignored = [], [], 0
    lines = (text or "").splitlines()
    if len(lines) > MAX_LINES:
        return [], [(0, "rt_too_many")], 0
    current = None
    for n, raw in enumerate(lines, 1):
        line = raw.translate(_BN_DIGITS).strip()
        if not line:
            continue
        if not _TIME.search(line):
            c = district_code(line)    # a district heading line ("ঢাকা জেলা")
            if c:
                current = c
            else:
                ignored += 1           # a title, a header row, a note
            continue
        cells = [c.strip() for c in re.split(r"\t|,", line)]
        first = district_code(cells[0]) if len(cells) > 1 else None
        if (first is None and len(cells) >= 3 and re.search(r"[^\W\d_]", cells[0])
                and _find_date(cells[0], ref)[0] is None):
            problems.append((n, "rt_unknown_district"))   # "Dhka,2027-02-09,..."
            continue
        code = first or current
        rest = ",".join(cells[1:]) if first else line
        if code is None:
            problems.append((n, "rt_no_district"))
            continue
        d, rest = _find_date(rest, ref)
        if d is None or d == "bad":
            problems.append((n, "rt_bad_date"))
            continue
        if d < today - timedelta(days=MAX_DAYS_PAST) or d > today + timedelta(days=MAX_DAYS_AHEAD):
            problems.append((n, "rt_date_range"))
            continue
        ts = _times(rest)
        if ts == "bad" or len(ts) < 2:
            problems.append((n, "rt_need_times"))
            continue
        sh, sm, _ = ts[0]
        ih, im, iap = ts[-1]
        if ih < 12 and not iap:
            ih += 12                   # iftar is always afternoon ("5:52" = 17:52)
        sehri, iftar = _hhmm(sh * 60 + sm), _hhmm(ih * 60 + im)
        p = _row_problem(code, d, sehri, iftar)
        if p:
            problems.append((n, p))
            continue
        rows.append((code, d, sehri, iftar))
    return rows, problems, ignored


# ------------------------------------------------------------------ storage
def _row():
    from .models import AdminFlagState
    row, _ = AdminFlagState.objects.get_or_create(key=KEY, defaults={"state": {}})
    return row


def state():
    """The stored table (cached on the row's updated_at: one tiny read)."""
    from .models import AdminFlagState
    at = AdminFlagState.objects.filter(key=KEY).values_list("updated_at", flat=True).first()
    if at is None:
        return {}
    with _LOCK:
        if _CACHE["at"] == at and _CACHE["state"] is not None:
            return _CACHE["state"]
    st = AdminFlagState.objects.filter(key=KEY).values_list("state", flat=True).first() or {}
    with _LOCK:
        _CACHE.update(at=at, state=st)
    return st


def _save(owner, st, action, detail):
    row = _row()
    before = summary(row.state or {})
    row.state = st
    audit = list(row.audit or [])
    audit.insert(0, {"action": action, "by": getattr(owner, "id", None),
                     "at": timezone.now().isoformat(), **detail})
    row.audit = audit[:AUDIT_KEEP]
    row.save()
    return _brief(before), _brief(summary(st))


def _brief(sm):
    """A summary small enough for the audit log (no district list)."""
    out = {k: v for k, v in sm.items() if k != "missing"}
    out["missing_n"] = len(sm.get("missing") or ())
    return out


def add_rows(owner, rows, source, published):
    """Merge parsed rows (same district + date = replaced). Source and
    publication date are required and replace the stored ones."""
    st = dict(_row().state or {})
    table = {k: dict(v) for k, v in (st.get("rows") or {}).items()}
    for code, d, s, i in rows:
        table.setdefault(code, {})[d.isoformat()] = [s, i]
    st.update(rows=table, source=(source or "").strip()[:200],
              published=published.isoformat())
    st.setdefault("on", False)
    return _save(owner, st, "add", {"rows": len(rows)})


def validate_meta(source, published, today=None):
    today = today or timezone.localdate()
    probs = []
    if not (source or "").strip():
        probs.append("rt_need_source")
    if published is None:
        probs.append("rt_need_published")
    elif published > today:
        probs.append("rt_published_future")
    return probs


def set_on(owner, on):
    """-> (problems, before, after). On needs rows + source + date."""
    st = dict(_row().state or {})
    if on and not (st.get("rows") and st.get("source") and st.get("published")):
        return ["rt_need_rows"], None, None
    st["on"] = bool(on)
    before, after = _save(owner, st, "on" if on else "off", {})
    return [], before, after


def clear(owner):
    return _save(owner, {}, "clear", {})


def summary(st=None):
    """Owner Admin view of the table: coverage, date range, biggest gap vs
    the calculation, districts still missing."""
    st = state() if st is None else st
    rows = st.get("rows") or {}
    dates = sorted({d for v in rows.values() for d in v})
    names = {c: (bn, en) for c, en, bn, _a, _b in _districts()}
    max_diff = 0
    full = 0
    for code, days in rows.items():
        row = R.district_row(code)
        if row is None:
            continue
        if len(days) >= R.RAMADAN_MAX_DAYS - 1:
            full += 1
        for iso, (s, i) in days.items():
            c = R.ifb_times(date.fromisoformat(iso), row[3], row[4])
            max_diff = max(max_diff, abs(_mins(c["sehri_end"]) - _mins(s)),
                           abs(_mins(c["iftar"]) - _mins(i)))
    missing = [names[c] for c, *_r in _districts() if c not in rows]
    return {"on": bool(st.get("on")), "source": st.get("source", ""),
            "published": st.get("published", ""),
            "districts": len(rows), "full": full,
            "rows": sum(len(v) for v in rows.values()),
            "first": dates[0] if dates else "", "last": dates[-1] if dates else "",
            "max_diff": max_diff, "missing": missing,
            "total_districts": len(_districts())}


# ------------------------------------------------------------------ readers
def official_label(st):
    return {"kind": "official", "official": True,
            "authority": "Islamic Foundation Bangladesh",
            "source": st.get("source", ""), "published": st.get("published", "")}


def _live():
    try:
        st = state()
    except Exception:  # noqa: BLE001 — the calculation is always there
        log.warning("ramadan_table: read failed", exc_info=True)
        return None
    return st if st.get("on") and st.get("rows") else None


def apply_today(out, code, d):
    """/ramadan/times (IFB method): swap in the official row for (district,
    day) when the owner switched the table on; label the answer either way."""
    st = _live()
    hit = (st["rows"].get(code) or {}).get(d.isoformat()) if st else None
    if hit:
        out["sehri_end"], out["iftar"] = hit[0], hit[1]
        out["table"] = official_label(st)
    else:
        out["table"] = dict(CALC_LABEL)
    return out


def apply_month(tbl):
    """/ramadan/month: each day says where its times come from; official rows
    replace the calculated ones day by day (a day the official table lacks —
    e.g. the committee moved the start — stays calculated, labelled)."""
    st = _live()
    days = (st["rows"].get(tbl.get("district")) or {}) if st else {}
    n_off = 0
    for row in tbl.get("days", []):
        hit = days.get(row["date"])
        if hit:
            row["sehri_end"], row["iftar"] = hit[0], hit[1]
            row["kind"] = "official"
            n_off += 1
        else:
            row["kind"] = "calculated"
    tbl["table"] = official_label(st) if n_off else dict(CALC_LABEL)
    tbl["table"]["official_days"] = n_off
    tbl["calculated_label"] = dict(CALC_LABEL)
    return tbl


def expected_dates(today=None):
    """The start / end the official timetable assumes (IFB 2027: 9 Feb - 10
    Mar, "subject to moon sighting"), from the Dhaka rows — or None. Used as
    the APPROXIMATE dates until the owner types the committee's date."""
    st = _live()
    if not st:
        return None
    days = sorted((st["rows"].get("dhaka") or {}).keys()) or \
        sorted({d for v in st["rows"].values() for d in v})
    if len(days) < R.RAMADAN_MAX_DAYS - 1:
        return None
    start, end = date.fromisoformat(days[0]), date.fromisoformat(days[-1])
    if (end - start).days + 1 > R.RAMADAN_MAX_DAYS:
        end = start + timedelta(days=R.RAMADAN_MAX_DAYS - 1)
    today = today or timezone.localdate()
    if today > end:
        return None
    return {"start": start, "end": end, "source": st.get("source", ""),
            "published": st.get("published", "")}


def dhaka_check():
    """[(date, official sehri, calc sehri, official iftar, calc iftar)] for
    the published IFB 2027 Dhaka values (Owner Admin shows it)."""
    row = R.district_row("dhaka")
    out = []
    for d, s, i in IFB_2027_DHAKA_CHECK:
        c = R.ifb_times(d, row[3], row[4])
        out.append({"date": d.isoformat(), "sehri": s, "calc_sehri": c["sehri_end"],
                    "iftar": i, "calc_iftar": c["iftar"]})
    return out


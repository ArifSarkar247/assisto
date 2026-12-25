"""moneybar: official Dhaka retail market prices from TCB (Trading Corporation
of Bangladesh, a government body) for the Market price radar.

Source: https://tcb.gov.bd/pages/daily-rmps — TCB publishes one Excel file a
working day ("ঢাকা মহানগরীর নিত্য প্রয়োজনীয় পণ্যের দৈনিক খুচরা বাজার দর"):
item, unit, today's min / max, 1 week ago, 1 month ago, 1 year ago.

* ``latest_xlsx_url(html)`` — newest .xlsx link on the listing page. Only
  links on TCB's own object-storage host are accepted (ALLOWED_FILE_HOSTS).
* ``parse_xlsx(data)`` — rows -> items; group headers ("ডাল", "মসলাঃ") become
  each item's ``group``; rows with no price today (0 / blank / "#DIV/0!") are
  skipped — we never show a price TCB did not publish.
* ``fetch_and_store()`` — download + parse + atomic write of one JSON file
  (no DB table, no migration). Idempotent: the same file twice = same JSON.
* ``load()`` — what GET /prices/official serves; None when never fetched.

Politeness (owner order 019, 25 Dec 2026 — "TCB নামানো চলবে" with conditions):
  * at most ONE network attempt a Dhaka day (state file next to the list;
    the attempt is recorded BEFORE any request, so a crash still counts);
  * robots.txt of tcb.gov.bd and of the file host is read first; a rule
    that disallows our agent = no fetch (status 'robots_disallow'), the last
    list stays. 4xx robots = no rules (RFC 9309); 5xx / unreachable = treat
    as disallowed. Checked 25 Dec 2026: both hosts answer 404 (no rules), and
    no terms page on tcb.gov.bd forbids automated access;
  * an honest User-Agent naming Assisto with the support address;
  * the file is cached: same link as last time = no download; otherwise
    If-None-Match / If-Modified-Since are sent (304 = unchanged) and a file
    with the same SHA-256 is 'unchanged';
  * a failed attempt never touches the stored list; the app keeps showing
    its date (and "stale" after 4 days). Prices are never guessed.

TLS: tcb.gov.bd serves an incomplete certificate chain (Python cannot verify
it), so ONLY the listing page is read without verification — it yields just a
link, which must point at the pinned file host, and the file itself is
downloaded WITH verification. Nothing from the listing page is shown to users.
"""
import io
import json
import logging
import os
import re
import tempfile
from datetime import date, datetime
from urllib.parse import urlparse

from django.conf import settings
from django.utils import timezone

log = logging.getLogger(__name__)

LIST_URL = "https://tcb.gov.bd/pages/daily-rmps"
ALLOWED_FILE_HOSTS = ("objectstorage.ap-dcc-gazipur-1.oraclecloud15.com",)
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_ITEMS = 400
TIMEOUT_S = 25
STALE_DAYS = 4   # older than this -> the app says "TCB has not published since"

# 019: honest agent — names Assisto and the public support address
# (same address as core.logic.world_feeds.USER_AGENT and the website).
USER_AGENT = "AssistoBot/1.0 (+https://lifeassisto.com; support@lifeassisto.com) price-radar"
ROBOTS_AGENT = "AssistoBot"

_XLSX_RE = re.compile(r'href="(https://[^"\s]+\.xlsx)"', re.I)


def store_path():
    return getattr(settings, "TCB_PRICES_PATH",
                   os.path.join(str(settings.BASE_DIR), "logs", "tcb_prices.json"))


def state_path(path=None):
    """Fetch state (last attempt day, result, cache validators) — kept apart
    from the list so a failed attempt never rewrites the list."""
    return (path or store_path()) + ".state"


def load_state(path=None):
    try:
        with open(state_path(path), encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(state, path=None):
    _write_atomic(state_path(path), state)


def latest_xlsx_url(html):
    """First (= newest; the page lists newest first) .xlsx link on an allowed
    host, or None."""
    for url in _XLSX_RE.findall(html or ""):
        if urlparse(url).hostname in ALLOWED_FILE_HOSTS:
            return url
    return None


def _num(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(",", "")
    # Bangla digits -> Latin
    s = "".join(chr(ord(c) - 0x09E6 + 0x30) if "০" <= c <= "৯" else c for c in s)
    try:
        return float(s)
    except ValueError:
        return None


def _taka(v):
    """Price cell -> whole/decimal taka, or None when not published (0/blank)."""
    n = _num(v)
    if n is None or n <= 0:
        return None
    return int(n) if n == int(n) else round(n, 2)


def _clean(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def parse_rows(rows):
    """rows = iterable of tuples (one per sheet row). -> {date, items}."""
    items, group, day, markets = [], "", None, None
    header_seen = False
    seen = set()
    for row in rows:
        row = list(row or ()) + [None] * 12
        name, unit = _clean(row[0]), _clean(row[1])
        if isinstance(row[2], (datetime, date)) and day is None:
            d = row[2]
            day = (d.date() if isinstance(d, datetime) else d).isoformat()
            header_seen = True
            continue
        if not header_seen or not name:
            continue
        if name.startswith("যে সকল"):
            # end of the main table: the markets line, then a repeat summary
            if "বাজার" in name.split("হতে")[0] and markets is None:
                markets = _clean(" ".join(_clean(c) for c in row[1:12] if c))[:300]
            break
        if name.startswith("পণ্যের নাম"):
            continue
        if not unit and _taka(row[2]) is None and _taka(row[3]) is None:
            group = name.rstrip(":ঃ ").strip()   # a section header row
            continue
        lo, hi = _taka(row[2]), _taka(row[3])
        if lo is None and hi is None:
            continue   # not published today (e.g. imported onion = 0)
        key = (name, unit)
        if key in seen:
            continue
        seen.add(key)
        lo, hi = lo or hi, hi or lo
        if lo > hi:
            lo, hi = hi, lo
        items.append({
            "name": name[:80], "unit": unit[:40], "group": group[:40],
            "min": lo, "max": hi,
            "week_min": _taka(row[4]), "week_max": _taka(row[5]),
            "month_min": _taka(row[6]), "month_max": _taka(row[7]),
            "year_min": _taka(row[9]), "year_max": _taka(row[10]),
        })
        if len(items) >= MAX_ITEMS:
            break
    return {"date": day, "items": items, "markets": markets or ""}


def parse_xlsx(data):
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True, read_only=True)
    try:
        ws = wb.worksheets[0]
        return parse_rows(ws.iter_rows(values_only=True, max_col=12))
    finally:
        wb.close()


class NotModified(Exception):
    """The server answered 304 to our If-None-Match / If-Modified-Since."""


def _get(url, verify=True, headers=None, meta=None):
    """GET with the honest User-Agent. `headers` adds conditional headers;
    `meta` (a dict) receives the response's etag / last_modified."""
    import warnings
    import requests
    hdrs = {"User-Agent": USER_AGENT}
    hdrs.update(headers or {})
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")   # InsecureRequestWarning (listing page only)
        r = requests.get(url, timeout=TIMEOUT_S, verify=verify, stream=True,
                         headers=hdrs)
    if r.status_code == 304:
        raise NotModified(url)
    r.raise_for_status()
    if meta is not None:
        meta["etag"] = r.headers.get("ETag") or ""
        meta["last_modified"] = r.headers.get("Last-Modified") or ""
    buf = io.BytesIO()
    for chunk in r.iter_content(65536):
        buf.write(chunk)
        if buf.tell() > MAX_FILE_BYTES:
            raise ValueError("file too large")
    return buf.getvalue()


def _write_atomic(path, payload):
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tcb-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def robots_allows(url, fetch=None):
    """019: may AssistoBot fetch `url` under its host's robots.txt?
    fetch(robots_url) -> (status_code, text). 2xx = obey the rules; 4xx = no
    rules (allowed, RFC 9309 §2.3.1.3); 5xx or unreachable = disallowed."""
    from urllib import robotparser
    p = urlparse(url)
    robots_url = "%s://%s/robots.txt" % (p.scheme, p.netloc)
    try:
        code, text = (fetch or _fetch_robots)(robots_url)
    except Exception:   # noqa: BLE001 — unreachable = do not fetch
        log.warning("tcb_prices: robots.txt unreachable: %s", robots_url)
        return False
    if 400 <= code < 500:
        return True
    if not 200 <= code < 300:
        return False
    rp = robotparser.RobotFileParser()
    rp.parse((text or "").splitlines())
    return rp.can_fetch(ROBOTS_AGENT, url) and rp.can_fetch(USER_AGENT, url)


def _fetch_robots(robots_url):
    import warnings
    import requests
    # tcb.gov.bd's broken chain: only the RULES are read unverified (no data)
    verify = urlparse(robots_url).hostname in ALLOWED_FILE_HOSTS
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = requests.get(robots_url, timeout=TIMEOUT_S, verify=verify,
                         headers={"User-Agent": USER_AGENT}, allow_redirects=True)
    return r.status_code, (r.text or "")[:65536]


def fetch_and_store(getter=None, path=None, today=None, robots=None):
    """-> (status, payload). status: 'updated' | 'unchanged' | 'no_link' |
    'empty' | 'robots_disallow' | 'already_today'.

    Real network (getter None — the daily job, management command
    tcb_prices_fetch): the politeness rules of the module docstring apply —
    one attempt a Dhaka day ('already_today' = no request made), robots.txt
    first ('robots_disallow' = nothing downloaded), honest User-Agent, file
    cache. On any error the state records the failure and the stored list is
    left untouched. robots(url) -> bool overrides the robots.txt reader.

    getter(url, verify) -> bytes (tests inject one): the parse/store logic
    alone (robots asked only when `robots` is given)."""
    path = path or store_path()
    if getter is not None:
        return _fetch_core(getter, path, None, robots)
    today = (today or timezone.localdate()).isoformat()
    state = load_state(path)
    if state.get("last_attempt_day") == today:
        return "already_today", load(path)
    state.update({"last_attempt_day": today,
                  "last_attempt_at": timezone.now().isoformat(),
                  "last_result": "started"})
    save_state(state, path)   # BEFORE any request: a crash still counts

    def finish(result):
        state["last_result"] = result
        if result in ("updated", "unchanged"):
            state["last_ok_day"] = today
        save_state(state, path)

    allowed = robots or robots_allows
    if not allowed(LIST_URL):
        finish("robots_disallow")
        return "robots_disallow", load(path)
    try:
        status, payload = _fetch_core(None, path, state, allowed)
    except Exception:
        finish("error")
        raise
    finish(status)
    return status, payload


def _fetch_core(getter, path, state, robots):
    """Listing -> newest link -> file -> parse -> store. `state` (real
    network only) carries the file cache validators: the same link as the
    stored list = no download; else a conditional GET and a SHA-256 compare.
    `robots(url)` -> bool is asked for the file link's host too."""
    import hashlib
    get = getter or _get
    html = get(LIST_URL, verify=False).decode("utf-8", errors="replace")
    url = latest_xlsx_url(html)
    if not url:
        return "no_link", None
    old = load(path)
    if old and old.get("file_url") == url:
        return "unchanged", old   # cached: TCB publishes each day under a new link
    if robots is not None and not robots(url):
        return "robots_disallow", old
    cache = (state or {}).get("file") or {}
    if getter is None:
        headers = {}
        if cache.get("url") == url:
            if cache.get("etag"):
                headers["If-None-Match"] = cache["etag"]
            if cache.get("last_modified"):
                headers["If-Modified-Since"] = cache["last_modified"]
        meta = {}
        try:
            data = _get(url, verify=True, headers=headers, meta=meta)
        except NotModified:
            return "unchanged", old
    else:
        data, meta = get(url, verify=True), {}
    sha = hashlib.sha256(data).hexdigest()
    if state is not None:
        state["file"] = {"url": url, "sha256": sha, "etag": meta.get("etag", ""),
                         "last_modified": meta.get("last_modified", "")}
    if old and cache.get("sha256") == sha:
        return "unchanged", old
    parsed = parse_xlsx(data)
    if not parsed["items"] or not parsed["date"]:
        return "empty", None
    payload = {"source": "TCB", "source_url": LIST_URL, "file_url": url,
               "date": parsed["date"], "items": parsed["items"],
               "markets": parsed.get("markets", "")}
    if old and old.get("date") == payload["date"] and old.get("items") == payload["items"]:
        return "unchanged", old
    payload["fetched_at"] = timezone.now().isoformat()
    _write_atomic(path, payload)
    return "updated", payload


def load(path=None):
    try:
        with open(path or store_path(), encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) and data.get("items") else None
    except (OSError, ValueError):
        return None


_BN_MONTHS = ("জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন", "জুলাই",
              "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর", "ডিসেম্বর")
_EN_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct",
              "Nov", "Dec")


def source_lines(source, iso_date):
    """019: the line every shown price carries — {"bn": "সূত্র: TCB, ২৪
    ডিসেম্বর ২০২৬", "en": "Source: TCB, 24 Dec 2026"}. No date = no line
    (never a made-up date)."""
    try:
        d = date.fromisoformat(str(iso_date or ""))
    except ValueError:
        return {"bn": "", "en": ""}
    bn_digits = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
    bn = "%d %s %d" % (d.day, _BN_MONTHS[d.month - 1], d.year)
    return {"bn": "সূত্র: %s, %s" % (source, bn.translate(bn_digits)),
            "en": "Source: %s, %d %s %d" % (source, d.day, _EN_MONTHS[d.month - 1], d.year)}


def with_source_lines(items, source, iso_date):
    """Copy of `items` where each one carries source_line_bn / source_line_en
    (an item's own source + date win over the list's)."""
    out = []
    for it in items or []:
        it = dict(it)
        sl = source_lines(it.get("source") or source, it.get("date") or iso_date)
        it["source_line_bn"], it["source_line_en"] = sl["bn"], sl["en"]
        out.append(it)
    return out


def _attempt_info(path=None):
    """019: honest fetch status for the app — the last attempt day and
    whether it failed (the list then stays at its own, older date)."""
    st = load_state(path)
    day = st.get("last_attempt_day")
    if not day:
        return {}
    return {"last_attempt_day": day,
            "last_attempt_failed": st.get("last_result") not in ("updated", "unchanged",
                                                                 "started")}


def public_view(today=None):
    """What the app gets. Never invents: connected=False when nothing stored."""
    data = load()
    if not data:
        out = {"connected": False, "source": "TCB", "source_url": LIST_URL, "items": []}
        out.update(_attempt_info())
        return out
    today = today or timezone.localdate()
    stale = False
    try:
        stale = (today - date.fromisoformat(data["date"])).days > STALE_DAYS
    except (KeyError, ValueError, TypeError):
        stale = True
    sl = source_lines("TCB", data.get("date"))
    out = {"connected": True, "source": "TCB", "source_url": LIST_URL,
           "date": data.get("date"), "fetched_at": data.get("fetched_at"),
           "stale": stale, "markets": data.get("markets", ""),
           "source_line_bn": sl["bn"], "source_line_en": sl["en"],
           "items": with_source_lines(data.get("items", []), "TCB", data.get("date"))}
    out.update(_attempt_info())
    return out

"""design-1-batch-c (owner 44): monthly READ-ONLY check of every link the
Service guide shows (each service's official link, fee page and sources).

Rules (also pinned by tests_guide_links):
  * every link is https and on an official Bangladesh government host
    (a host ending in ".gov.bd") — a non-.gov.bd link fails CI, not this job;
  * once a month each page is fetched; the result per link is kept in one
    PricingConfig row (key='guide_link_checks', the same multi-key pattern as
    maps_cost / helpline_checks) so no migration is needed:
      data = {url: {"state": "ok"|"broken", "checked": "YYYY-MM-DD",
                    "tried": "YYYY-MM-DD"}}
  * a page that does not answer at all ("unreachable": our network, their
    outage) keeps the last state and only moves "tried".
Nothing is posted, no form is filled — GET only.
"""
import datetime
from urllib.parse import urlparse

KEY = "guide_link_checks"
UA = "AssistoGuideLinkCheck/1.0 (+https://lifeassisto.com)"


def is_official(url):
    """https + a host that is (a subdomain of) .gov.bd."""
    try:
        p = urlparse(url)
    except ValueError:
        return False
    host = (p.hostname or "").lower()
    return p.scheme == "https" and (host.endswith(".gov.bd"))


def guide_links():
    """Every link the guide can show, de-duplicated, in a stable order."""
    from core.logic import govt_guide as GG
    from core.logic import official_info as OI
    seen, out = set(), []

    def add(u):
        if isinstance(u, str) and u and u not in seen:
            seen.add(u)
            out.append(u)

    for s in GG.SERVICES:
        add(s.get("url"))
        for lang in ("bn", "en"):
            f = OI.guide_facts(s["key"], lang) or {}
            add(f.get("fee_page"))
            for src in f.get("sources") or []:
                if isinstance(src, dict):
                    add(src.get("url"))
    return out


def apply_check(prev, outcome, today):
    """Pure: the stored record after one check. outcome: ok|broken|unreachable."""
    rec = dict(prev or {})
    rec["tried"] = today
    if outcome in ("ok", "broken"):
        rec["state"] = outcome
        rec["checked"] = today
    else:
        rec.setdefault("state", "unchecked")
    return rec


def load():
    from core.models import PricingConfig
    row = PricingConfig.objects.filter(key=KEY).first()
    return dict(row.data or {}) if row else {}


def _save(data):
    from core.models import PricingConfig
    row, _ = PricingConfig.objects.get_or_create(key=KEY)
    row.data = data
    row.save(update_fields=["data", "updated_at"])


def _fetch(url):
    """HTTP status of a GET (redirects followed). Raises on no answer."""
    import requests
    r = requests.get(url, timeout=20, headers={"User-Agent": UA}, allow_redirects=True)
    return r.status_code


def run(fetch=None, today=None):
    """Check every guide link once; returns [(url, outcome)]. `fetch(url) ->
    status code` is injectable (tests never touch the network)."""
    fetch = fetch or _fetch
    today = today or datetime.date.today().isoformat()
    data = load()
    out = []
    for url in guide_links():
        try:
            code = fetch(url)
            outcome = "ok" if 200 <= int(code) < 400 else "broken"
        except Exception:  # noqa: BLE001 - any network failure
            outcome = "unreachable"
        data[url] = apply_check(data.get(url), outcome, today)
        out.append((url, outcome))
    _save(data)
    return out

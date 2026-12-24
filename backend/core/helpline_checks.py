"""design-1-batch-b (owner 40): monthly READ-ONLY re-check of every Probashi
helpline number against its official source page. Never dials anything.

State lives in one PricingConfig row (key='helpline_checks', the same
multi-key pattern as maps_cost) so no migration is needed:
  data = {helpline_id: {"state": "ok"|"missing"|"unchecked", "checked": "YYYY-MM-DD",
                        "tried": "YYYY-MM-DD"}}
The pure rules (what counts as found, what a failure does) are in
core.logic.official_info (number_on_page / apply_check / helpline_view).
"""
import datetime

from core.logic import official_info as OI

KEY = "helpline_checks"
UA = "AssistoHelplineCheck/1.0 (+https://lifeassisto.com)"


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
    import requests
    r = requests.get(url, timeout=20, headers={"User-Agent": UA})
    if r.status_code != 200:
        raise IOError("http_%d" % r.status_code)
    return r.text


def run(fetch=None, today=None):
    """Check every helpline once; returns [(id, outcome)]. `fetch(url) -> html`
    is injectable (tests never touch the network)."""
    fetch = fetch or _fetch
    today = today or datetime.date.today().isoformat()
    data = load()
    pages = {}
    out = []
    for h in OI.PROBASHI["helplines"]:
        url = h["source"]
        if url not in pages:
            try:
                pages[url] = fetch(url)
            except Exception:  # noqa: BLE001 - any network / http failure
                pages[url] = None
        html = pages[url]
        outcome = "unreachable" if html is None else (
            "ok" if OI.number_on_page(h["dial"], html) else "missing")
        data[h["id"]] = OI.apply_check(data.get(h["id"]), outcome, today)
        out.append((h["id"], outcome))
    _save(data)
    return out

"""Career tools glue (p2career, owner PART 2 rows 2.2-2.4; flag career_plus).

  * CV: ATS-friendly PDF (English, reportlab, one column, real text) and a
    signed 30-minute print page (any language — the browser shapes Bangla
    conjuncts correctly, so Bangla CVs go through "Save as PDF"), ATS check,
    AI polish through the existing router (ai.generate -> credits, PII masked).
  * Jobs: LEGAL sources only — Careerjet's official partner API (owner key),
    ReliefWeb's public jobs API (owner's pre-approved appname; NGO/UN jobs),
    company Greenhouse / Lever public job-board APIs and RSS/Atom feeds the
    USER adds. Server reads go through link_preview.safe_fetch (https/http
    only, private IPs blocked, size cap). Plain career PAGES are never read
    (that would be scraping) — they stay links. Bdjobs / BPSC / Teletalk have
    no open feed: link-out only (logic.world_content.JOB_PORTALS).
  * Deadline reminders: two Reminder rows (3 days before + the day, 09:00
    Dhaka) through the normal reminder pipeline.
  * Mock interview: rubric (logic.career_content) always; AI feedback via the
    router within a per-user daily cap on top of the credit charge.
"""
import base64
import hashlib
import html
import io
import json
import re
from datetime import datetime, time, timedelta
from datetime import timezone as dt_timezone

from django.core import signing
from django.utils import timezone

from .logic import career_content as CC

FLAG = "career_plus"
PRINT_SALT = "career.cv.print"
PRINT_TTL_S = 30 * 60
AI_INTERVIEW_DAILY_CAP = 20
AI_POLISH_DAILY_CAP = 10
MAX_USER_SOURCES = 10
MAX_PHOTO_B64 = 400_000
FEED_MAX_BYTES = 512 * 1024
SOURCE_KINDS = ("greenhouse", "lever", "rss", "link")
_SLUG = re.compile(r"^[A-Za-z0-9_.-]{2,64}$")


def flag_on(user, play=False):
    try:
        from . import feature_flags as FF
        return bool(FF.is_on(FLAG, user, play))
    except Exception:  # noqa: BLE001
        return False


# ======================================================================= CV
def cv_item(user):
    from .models import PaCollectionItem
    # e2e-28-29: the SAME row the app edits (it lists newest-first and uses
    # rows.first) — was order_by("id"): with two rows the PDF / print page /
    # ATS / AI polish read a stale CV the user no longer saw
    return PaCollectionItem.objects.filter(user=user, collection="cv").order_by(
        "-created_at", "-id").first()


def cv_row(user):
    it = cv_item(user)
    return dict(it.data or {}) if it else None


def cv_row_by_id(user_id, row_id):
    """h3-rel row 28: exactly the CV a print link was made for, or None
    when that CV was deleted (never another CV of the same account)."""
    from .models import PaCollectionItem
    it = PaCollectionItem.objects.filter(user_id=user_id, pk=row_id, collection="cv").first()
    return dict(it.data or {}) if it else None


def prefill(user):
    """Profile -> CV header fields (only what the user already gave us)."""
    return {"name": (user.name or "")[:120], "phone": (user.phone or "")[:40],
            "email": (user.email or "")[:120]}


def photo_bytes(row):
    """Optional photo stored in the CV row as a small data: URI -> JPEG/PNG
    bytes, or None. Anything that is not a real image is ignored."""
    raw = (row or {}).get("photo") or ""
    if not isinstance(raw, str) or not raw.startswith("data:image/") or len(raw) > MAX_PHOTO_B64:
        return None
    try:
        data = base64.b64decode(raw.split(",", 1)[1], validate=False)
        from PIL import Image
        Image.open(io.BytesIO(data)).verify()
        return data
    except Exception:  # noqa: BLE001
        return None


def cv_pdf(row, lang="en"):
    """ATS-friendly English PDF bytes: single column, real text (Inter, and
    any Bangla the user typed shaped right via core.pdf_bn), standard
    headings, no tables. Photo (optional) top-right."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas
    from . import pdf_bn
    cv = CC.normalize_cv(row)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle((cv["name"] or "CV") + " — CV")
    c.setAuthor(cv["name"] or "")
    w, h = A4
    left, right = 50, w - 50
    y = h - 56
    photo = photo_bytes(row)
    text_right = right
    if photo:
        try:
            c.drawImage(ImageReader(io.BytesIO(photo)), right - 80, h - 140, 80, 96,
                        preserveAspectRatio=True, mask="auto")
            text_right = right - 95
        except Exception:  # noqa: BLE001
            pass

    def line(txt, font="Helvetica", size=10.5, gap=14, indent=0, width=None):
        nonlocal y
        bold = font.endswith("Bold")
        if pdf_bn.has_bn(txt):
            gap = max(gap, size * 1.55)  # Bangla needs taller lines
        for part in pdf_bn.wrap(txt, size, (width or (right - left)) - indent, bold):
            if y < 60:
                c.showPage()
                y = h - 56
            pdf_bn.draw(c, left + indent, y, part, size, bold)
            y -= gap

    if cv["name"]:
        line(cv["name"], "Helvetica-Bold", 18, 22, width=text_right - left)
    if cv["headline"]:
        line(cv["headline"], "Helvetica", 11.5, 16, width=text_right - left)
    contact = CC.contact_line(cv)
    if contact:
        line(contact, "Helvetica", 10, 14, width=text_right - left)
    if photo:
        y = min(y, h - 150)
    for b in CC.cv_blocks(cv, "en"):
        y -= 8
        line(b["heading"].upper(), "Helvetica-Bold", 11.5, 15)
        c.setLineWidth(0.5)
        c.line(left, y + 10, right, y + 10)
        y -= 2
        if b["kind"] == "items":
            for it in b["items"]:
                if it["head"]:
                    line(it["head"], "Helvetica-Bold", 10.5, 14)
                for bl in it["bullets"]:
                    line("- " + bl, indent=10)
        elif b["kind"] == "list":
            for ln in b["lines"]:
                line("- " + ln, indent=4)
        else:
            for ln in b["lines"]:
                line(ln)
        if b["kind"] == "declaration":
            y -= 24
            line("Signature: ______________________        Date: ____________")
    c.showPage()
    c.save()
    return buf.getvalue()


def print_token(user, lang, row_id=None):
    """h3-rel row 28: the link names the CV row it was made for ("r"), so a
    deleted CV's link shows nothing — before, it showed whichever other CV
    row of the account was left (an older copy the user thought was gone)."""
    d = {"u": user.pk, "l": "bn" if lang == "bn" else "en"}
    if row_id:
        d["r"] = int(row_id)
    return signing.dumps(d, salt=PRINT_SALT, compress=True)


def read_print_token(token):
    """-> (user_id, lang) or (None, None) when bad / older than 30 minutes."""
    uid, lang, _rid = read_print_token_row(token)
    return uid, lang


def read_print_token_row(token):
    """-> (user_id, lang, cv row id | None) or (None, None, None)."""
    try:
        d = signing.loads(token, salt=PRINT_SALT, max_age=PRINT_TTL_S)
        rid = d.get("r")
        return int(d["u"]), d.get("l", "en"), (int(rid) if rid else None)
    except Exception:  # noqa: BLE001
        return None, None, None


def print_html(row, lang="en"):
    """A printable, single-column HTML CV (every value escaped). The page is
    noindex and says so: the link expires in 30 minutes."""
    cv = CC.normalize_cv(row)
    e = html.escape
    lang = "bn" if lang == "bn" else "en"
    photo = ""
    if photo_bytes(row):
        photo = '<img class="ph" alt="" src="%s">' % e(row.get("photo"))
    parts = []
    for b in CC.cv_blocks(cv, lang):
        parts.append("<h2>%s</h2>" % e(b["heading"]))
        if b["kind"] == "items":
            for it in b["items"]:
                if it["head"]:
                    parts.append("<h3>%s</h3>" % e(it["head"]))
                if it["bullets"]:
                    parts.append("<ul>%s</ul>" % "".join("<li>%s</li>" % e(x) for x in it["bullets"]))
        elif b["kind"] == "list":
            parts.append("<ul>%s</ul>" % "".join("<li>%s</li>" % e(x) for x in b["lines"]))
        else:
            parts.extend("<p>%s</p>" % e(x) for x in b["lines"])
        if b["kind"] == "declaration":
            sig = "স্বাক্ষর: ____________ &nbsp; তারিখ: ________" if lang == "bn" else \
                "Signature: ____________ &nbsp; Date: ________"
            parts.append('<p class="sig">%s</p>' % sig)
    btn = "PDF হিসেবে সেভ / প্রিন্ট" if lang == "bn" else "Save as PDF / Print"
    note = ("এই লিংক ৩০ মিনিট পরে বন্ধ হবে। কাউকে লিংকটা পাঠাবেন না — PDF সেভ করে পাঠান।"
            if lang == "bn" else
            "This link expires in 30 minutes. Do not share the link — save the PDF and share that.")
    return """<!doctype html><html lang="%(lang)s"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>%(title)s</title>
<style>
body{font-family:'Noto Sans Bengali','Noto Sans',Arial,sans-serif;color:#111;background:#fff;max-width:760px;margin:0 auto;padding:24px 16px;line-height:1.5}
h1{font-size:26px;margin:0}.hl{font-size:16px;margin:2px 0}.ct{font-size:14px;color:#333}
h2{font-size:15px;text-transform:uppercase;letter-spacing:.04em;border-bottom:1px solid #444;margin:20px 0 6px;padding-bottom:2px}
h3{font-size:14px;margin:8px 0 2px}ul{margin:2px 0 4px 20px;padding:0}li,p{font-size:14px;margin:2px 0}
.ph{float:right;width:96px;height:116px;object-fit:cover;border:1px solid #ccc;margin-left:12px}
.bar{background:#eef3ff;border-radius:8px;padding:12px;margin-bottom:16px;font-size:14px}
.bar button{font-size:16px;min-height:48px;padding:0 18px;border-radius:24px;border:0;background:#2950d6;color:#fff}
.sig{margin-top:28px}@media print{.bar{display:none}body{padding:0}}
</style></head><body>
<div class="bar"><button onclick="window.print()">%(btn)s</button><p>%(note)s</p></div>
%(photo)s<h1>%(name)s</h1><p class="hl">%(headline)s</p><p class="ct">%(contact)s</p>
%(body)s
</body></html>""" % {
        "lang": lang, "title": e((cv["name"] or "CV") + " — CV"), "btn": btn, "note": e(note),
        "photo": photo, "name": e(cv["name"]), "headline": e(cv["headline"]),
        "contact": e(CC.contact_line(cv)), "body": "\n".join(parts)}


def _ai_calls_today(user, feature):
    from .models import AIUsage
    since = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    return AIUsage.objects.filter(user=user, feature=feature, created_at__gte=since).count()


def _ai_unavailable(lang, reason):
    from .i18n import pick
    msgs = {
        "no_key": ("AI এখনো যুক্ত হয়নি — বাকি সব কাজ করে।", "AI is not connected yet — everything else works."),
        "credits": ("AI ক্রেডিট শেষ — ক্রেডিট নিন বা কাল আবার চেষ্টা করুন।", "Out of AI credits — top up or try again tomorrow."),
        "user_limit": ("আজকের AI সীমা শেষ — কাল আবার চেষ্টা করুন।", "Today's AI limit is used up — try again tomorrow."),
        "budget": ("AI আজ ব্যস্ত — একটু পরে চেষ্টা করুন।", "AI is busy today — please try later."),
        "queued": ("AI এখন সাড়া দিচ্ছে না — একটু পরে চেষ্টা করুন।", "AI is not responding right now — please try later."),
        "cap": ("এই কাজে আজকের AI সীমা শেষ — কাল আবার।", "Today's AI limit for this tool is used — try tomorrow."),
        "bad_reply": ("AI-র উত্তর ঠিকমতো আসেনি — কোনো ক্রেডিট কাটা হয়নি। আবার চেষ্টা করুন।",
                      "The AI reply did not come through properly — no credits were used. Please try again."),
        "cut": ("AI-র উত্তর মাঝপথে কেটে গেছে — কোনো ক্রেডিট কাটা হয়নি। আবার চেষ্টা করুন।",
                "The AI reply was cut short — no credits were used. Please try again."),
    }
    bn, en = msgs.get(reason, msgs["queued"])
    return {"ai_used": False, "reason": reason, "message": pick(lang, bn, en)}


def _refund(user, meta, why):
    """Give back what ai.generate charged for a reply we cannot use (cut,
    unreadable, or refused) — same lots as the charge (billing rule N)."""
    charged = int((meta or {}).get("charged") or 0)
    if user is not None and charged > 0:
        from . import billing
        billing.credit(user, "adjust", charged, note="ai_refund:" + why,
                       spend_ref=(meta or {}).get("spend_ref") or None)
    return charged


# e2e-28-29: facts the AI must never add. Degrees are matched across the two
# scripts (BBA == বিবিএ), numbers across digit sets and number words.
_DEGREES = {
    "mba": ("mba", "এমবিএ"), "bba": ("bba", "বিবিএ"), "bsc": ("bsc", "b.sc", "বিএসসি"),
    "msc": ("msc", "m.sc", "এমএসসি"), "phd": ("phd", "ph.d", "পিএইচডি", "ডক্টরেট"),
    "ba": ("b.a.", "বিএ পাস"), "ma": ("m.a.", "এমএ"), "masters": ("masters", "master's",
                                                              "মাস্টার্স", "স্নাতকোত্তর"),
    "diploma": ("diploma", "ডিপ্লোমা"), "hsc": ("hsc", "এইচএসসি"), "ssc": ("ssc", "এসএসসি"),
    "llb": ("llb", "এলএলবি"), "mbbs": ("mbbs", "এমবিবিএস"), "cse": ("cse", "সিএসই"),
    "ca": ("chartered accountant", "চার্টার্ড অ্যাকাউন্ট্যান্ট"), "acca": ("acca",),
}
_DEGREE_SHOW = {"mba": "MBA", "bba": "BBA", "bsc": "BSc", "msc": "MSc", "phd": "PhD",
                "ba": "BA", "ma": "MA", "masters": "Masters", "diploma": "Diploma",
                "hsc": "HSC", "ssc": "SSC", "llb": "LLB", "mbbs": "MBBS", "cse": "CSE",
                "ca": "CA", "acca": "ACCA"}
_NUM_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
              "eight": 8, "nine": 9, "ten": 10, "twelve": 12, "এক": 1, "দুই": 2, "তিন": 3,
              "চার": 4, "পাঁচ": 5, "ছয়": 6, "সাত": 7, "আট": 8, "নয়": 9, "দশ": 10, "বারো": 12}
_NUM = re.compile(r"\d+(?:[.,]\d+)*")
_BN_LETTER = r"\u0980-\u09FF"
_EN2BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _degree_ids(text):
    low = (text or "").lower()
    out = set()
    for k, forms in _DEGREES.items():
        for f in forms:
            if re.search(r"(?<![a-z%s])%s(?![a-z%s])" % (_BN_LETTER, re.escape(f), _BN_LETTER), low):
                out.add(k)
                break
    return out


def _numbers(text, words=False):
    t = (text or "").translate(CC._BN2EN)
    out = {n.replace(",", "") for n in _NUM.findall(t)}
    if words:
        low = t.lower()
        for w, n in _NUM_WORDS.items():
            if re.search(r"(?<![a-z%s])%s(?![a-z%s])" % (_BN_LETTER, re.escape(w), _BN_LETTER), low):
                out.add(str(n))
    return out


def _bn_form(k):
    return next((f for f in _DEGREES[k] if re.search("[\u0980-\u09FF]", f)), _DEGREE_SHOW[k])


def invented_facts(source, summary, bullets, lang="en"):
    """Degrees / numbers in the AI's text that the user's own CV data does
    not have. -> list of what to show ("MBA", "50"); [] when clean."""
    src = json.dumps(source, ensure_ascii=False)
    out_text = " ".join([summary or ""] + [b for bl in (bullets or []) for b in (bl or [])])
    bad = [(_bn_form(k) if lang == "bn" else _DEGREE_SHOW[k]) for k in sorted(_degree_ids(out_text) - _degree_ids(src),
                                            key=list(_DEGREES).index)]
    have = _numbers(src, words=True)
    nums = sorted(n for n in _numbers(out_text) if n not in have)
    bad += [n.translate(_EN2BN) for n in nums] if lang == "bn" else nums
    return bad


def polish_cv(user, row, lang="bn"):
    """AI polish of the summary + experience bullets. NEVER invents facts:
    a reply that adds a degree or a number the user never wrote is refused.
    A reply we cannot use (cut, unreadable, refused) is refunded.
    -> {ai_used, summary, experience:[{bullets}], charged} or the honest state."""
    from . import ai
    from .i18n import pick
    feature = "career.cv_polish"
    if _ai_calls_today(user, feature) >= AI_POLISH_DAILY_CAP:
        return _ai_unavailable(lang, "cap")
    cv = CC.normalize_cv(row)
    payload = {"summary": cv["summary"], "headline": cv["headline"],
               "experience": [{"title": x["title"], "org": x["org"], "dates": x["dates"],
                               "bullets": x["bullets"]} for x in cv["experience"]],
               "skills": cv["skills"], "education": cv["education"]}
    target = "Bangla" if lang == "bn" else "English"
    task = ("You polish a job seeker's CV for Bangladeshi employers and ATS software. "
            "Rewrite the summary (2-3 sentences) and each experience's bullets with "
            "strong action verbs, in %s. STRICT: use ONLY facts in the data; never add "
            "jobs, degrees, numbers, employers or skills that are not there. Keep the "
            "same number of experiences in the same order. Reply with JSON only: "
            '{"summary": "...", "experience": [{"bullets": ["..."]}]}' % target)
    meta = {}
    try:
        # e2e-28-29: 900 tokens cut most Bangla CVs mid-JSON (charged, unusable)
        out, _cost = ai.generate(task=task, data=json.dumps(payload, ensure_ascii=False),
                                 tier="cheap", feature=feature, max_tokens=1800,
                                 user=user, pii=True, out_meta=meta)
    except ai.AIUnavailable as e:
        return _ai_unavailable(lang, e.reason)
    if meta.get("truncated"):
        _refund(user, meta, "cv_polish_cut")
        return _ai_unavailable(lang, "cut")
    m = re.search(r"\{.*\}", out or "", re.S)
    try:
        d = json.loads(m.group(0)) if m else {}
    except ValueError:
        d = {}
    exp = d.get("experience") if isinstance(d.get("experience"), list) else []
    if not isinstance(d.get("summary"), str) or len(exp) != len(cv["experience"]):
        _refund(user, meta, "cv_polish_bad")
        return _ai_unavailable(lang, "bad_reply")
    summary = CC._s(d["summary"], 900)
    bullets = [CC._bullets((x or {}).get("bullets") if isinstance(x, dict) else []) for x in exp]
    bad = invented_facts(payload, summary, bullets, lang)
    if bad:
        _refund(user, meta, "cv_polish_invented")
        shown = ", ".join(bad[:4])
        return {"ai_used": False, "reason": "invented", "invented": bad[:8], "message": pick(
            lang,
            "AI এমন তথ্য যোগ করেছিল যা আপনার সিভিতে নেই (%s) — তাই কিছুই বদলানো হয়নি, "
            "কোনো ক্রেডিট কাটা হয়নি। আবার চেষ্টা করুন।" % shown,
            "The AI added facts that are not in your CV (%s) — nothing was changed and no "
            "credits were used. Please try again." % shown)}
    return {"ai_used": True, "summary": summary, "charged": int(meta.get("charged") or 0),
            "experience": [{"bullets": b} for b in bullets]}


# ===================================================================== JOBS
def source_url(kind, value):
    """Validate a user-added source -> the URL we may read, or None for a
    plain link (never fetched). Raises ValueError on bad input."""
    value = (value or "").strip()
    if kind == "greenhouse":
        if not _SLUG.match(value):
            raise ValueError("bad_board")
        return "https://boards-api.greenhouse.io/v1/boards/%s/jobs" % value
    if kind == "lever":
        if not _SLUG.match(value):
            raise ValueError("bad_board")
        return "https://api.lever.co/v0/postings/%s?mode=json" % value
    if kind in ("rss", "link"):
        if not re.match(r"^https://[^\s/]+\.[^\s]+$", value) or len(value) > 500:
            raise ValueError("bad_url")
        return value if kind == "rss" else None
    raise ValueError("bad_kind")


def parse_greenhouse(doc, company=""):
    out = []
    jobs = doc.get("jobs") if isinstance(doc, dict) else None
    for j in jobs if isinstance(jobs, list) else []:
        if not isinstance(j, dict):
            continue
        url = str(j.get("absolute_url") or "")
        title = CC._s(j.get("title"), 160)
        if title and url.startswith("https://"):
            loc = j.get("location") if isinstance(j.get("location"), dict) else {}
            out.append({"title": title, "company": company, "url": url,
                        "location": CC._s(loc.get("name"), 80),
                        "posted": CC._s(j.get("updated_at"), 40)})
    return out


def parse_lever(doc, company=""):
    out = []
    for j in doc if isinstance(doc, list) else []:
        if not isinstance(j, dict):
            continue
        url = str(j.get("hostedUrl") or "")
        title = CC._s(j.get("text"), 160)
        if title and url.startswith("https://"):
            cat = j.get("categories") if isinstance(j.get("categories"), dict) else {}
            posted = ""
            try:
                posted = datetime.fromtimestamp(int(j.get("createdAt")) / 1000,
                                                tz=dt_timezone.utc).date().isoformat()
            except (TypeError, ValueError, OverflowError):
                pass
            out.append({"title": title, "company": company, "url": url,
                        "location": CC._s(cat.get("location"), 80), "posted": posted})
    return out


def fetch_source(src, net=None):
    """Read ONE user source -> list of jobs. Raises on any failure (the
    caller reports it honestly per source). Cached 30 minutes. `net` (tests)
    = {"opener": fn, "resolver": fn} handed to link_preview.safe_fetch."""
    from django.core.cache import cache
    from . import link_preview as LP
    from .logic import world_feeds as WF
    kind, value = src.get("kind"), src.get("value", "")
    url = source_url(kind, value)
    if url is None:
        return []
    ck = "career:src:" + hashlib.sha1(url.encode()).hexdigest()
    if net is None:
        try:
            hit = cache.get(ck)
        except Exception:  # noqa: BLE001
            hit = None
        if hit is not None:
            return hit
    net = net or {}
    res = LP.safe_fetch(url, max_bytes=FEED_MAX_BYTES, opener=net.get("opener"),
                        resolver=net.get("resolver"))
    if res["status"] != 200:
        raise ValueError("HTTP %s" % res["status"])
    label = CC._s(src.get("label") or value, 80)
    if kind == "rss":
        rows = [{"title": r["title"], "company": label, "url": r["link"],
                 "location": "", "posted": (r.get("published") or "")[:10]}
                for r in WF.parse_rss(res["body"], label, limit=40)]
    else:
        try:
            doc = json.loads(res["body"].decode("utf-8", "replace"))
        except ValueError:
            raise ValueError("bad_json")
        rows = parse_greenhouse(doc, label) if kind == "greenhouse" else parse_lever(doc, label)
    rows = rows[:60]
    if not net:
        try:
            cache.set(ck, rows, 30 * 60)
        except Exception:  # noqa: BLE001
            pass
    return rows


def user_sources(user):
    from .models import PaCollectionItem
    out = []
    for it in PaCollectionItem.objects.filter(user=user, collection="career/sources").order_by("id")[:MAX_USER_SOURCES]:
        d = dict(it.data or {})
        d["id"] = it.id
        if d.get("kind") in SOURCE_KINDS:
            out.append(d)
    return out


def _match(job, words, location):
    hay = (job.get("title", "") + " " + job.get("company", "") + " " + job.get("location", "")).lower()
    if words and not all(w in hay for w in words):
        return False
    if location and location not in (job.get("location", "") + " " + job.get("title", "")).lower():
        return False
    return True


def careerjet_jobs(query, user_ip="", user_agent=""):
    """Careerjet official partner API (owner key) — None when not connected."""
    from django.core.cache import cache
    from . import integrations as I
    from . import world_service as WS
    if not WS.careerjet_ready():
        return None
    ck = "career:cj:" + hashlib.sha1(query.lower().encode()).hexdigest()
    try:
        hit = cache.get(ck)
    except Exception:  # noqa: BLE001
        hit = None
    if hit is not None:
        return hit
    rows = [{"title": r["title"], "company": r.get("company", ""), "url": r["url"],
             "location": r.get("location", ""), "posted": ""}
            for r in WS._careerjet_query(I.get("jobs_careerjet").get("api_key", ""), query,
                                         user_ip=user_ip, user_agent=user_agent, page_size=20)]
    try:
        cache.set(ck, rows, 6 * 3600)
    except Exception:  # noqa: BLE001
        pass
    return rows


# ------------------------------------------------------------- ReliefWeb (UN OCHA)
# careermkt: ReliefWeb's public API (api.reliefweb.int/v2/jobs) lists NGO / UN
# jobs per country — Bangladesh has many (Cox's Bazar response, BRAC partners,
# UN agencies). Its docs: "Every API URL needs a pre-approved appname";
# unapproved names get HTTP 403 since 1 Nov 2025; 10,000 calls/day, 1,000
# rows/call; "Materials may be owned by their original sources" — so we show
# title + hiring organisation + city + closing date and LINK to the ReliefWeb
# page (no description text is copied). Off until the owner pastes the
# approved appname in Owner Admin -> Integrations -> jobs_reliefweb.
RELIEFWEB_URL = "https://api.reliefweb.int/v2/jobs"
_APPNAME = re.compile(r"^[A-Za-z0-9_.:-]{3,100}$")


def reliefweb_ready():
    try:
        from . import integrations as I
        return I.is_enabled("jobs_reliefweb") and bool(
            _APPNAME.match(str(I.get("jobs_reliefweb").get("appname") or "")))
    except Exception:  # noqa: BLE001
        return False


def _first_name(v):
    if isinstance(v, list):
        v = v[0] if v else {}
    return CC._s(v.get("name") if isinstance(v, dict) else "", 80)


def parse_reliefweb(doc):
    """ReliefWeb v2 jobs JSON -> [{title, company, url, location, posted, deadline}]."""
    if not isinstance(doc, dict) or not isinstance(doc.get("data"), list):
        raise ValueError("bad_payload")
    out = []
    for it in doc["data"]:
        f = it.get("fields") if isinstance(it, dict) else None
        if not isinstance(f, dict):
            continue
        url = str(f.get("url_alias") or f.get("url") or "")
        title = CC._s(f.get("title"), 160)
        if not title or not url.startswith("https://reliefweb.int/"):
            continue
        d = f.get("date") if isinstance(f.get("date"), dict) else {}
        out.append({"title": title, "company": _first_name(f.get("source")), "url": url,
                    "location": _first_name(f.get("city")) or _first_name(f.get("country")),
                    "posted": CC._s(d.get("created"), 40)[:10],
                    "deadline": CC._s(d.get("closing"), 40)[:10]})
    return out


def _reliefweb_query(appname, query):
    from urllib.parse import urlencode
    from . import world_service as WS
    params = [("appname", appname), ("preset", "latest"), ("limit", "40"),
              ("filter[field]", "country.iso3"), ("filter[value]", "BGD"),
              ("fields[include][]", "city.name"), ("fields[include][]", "url_alias")]
    if query:
        params.append(("query[value]", query))
    st, raw = WS._fetch("GET", RELIEFWEB_URL + "?" + urlencode(params), {"Accept": "application/json"})
    if st != 200:
        raise ValueError("HTTP %s" % st)
    return parse_reliefweb(WS._json(raw))


def reliefweb_jobs(query):
    """None when not connected; cached 6 h per query (well under 10k/day)."""
    from django.core.cache import cache
    from . import integrations as I
    if not reliefweb_ready():
        return None
    ck = "career:rw:" + hashlib.sha1(query.lower().encode()).hexdigest()
    try:
        hit = cache.get(ck)
    except Exception:  # noqa: BLE001
        hit = None
    if hit is not None:
        return hit
    rows = _reliefweb_query(str(I.get("jobs_reliefweb").get("appname")), query)
    try:
        cache.set(ck, rows, 6 * 3600)
    except Exception:  # noqa: BLE001
        pass
    return rows


def test_reliefweb(cfg):
    name = str((cfg or {}).get("appname") or "")
    if not _APPNAME.match(name):
        return (False, "appname missing")
    try:
        rows = _reliefweb_query(name, "officer")
        return (True, "✓ কাজ করছে / working — %d jobs" % len(rows))
    except Exception as e:  # noqa: BLE001
        msg = str(e)[:200]
        if "403" in msg:
            msg = "appname not approved yet (HTTP 403) — wait for ReliefWeb's email"
        return (False, msg)


def _in_location(job, location):
    return not location or location in (job.get("location", "") + " " + job.get("title", "")).lower()


class _Done:
    """A finished read: .result() returns the rows or re-raises its error."""
    def __init__(self, fn):
        try:
            self.rows, self.err = fn(), None
        except Exception as e:  # noqa: BLE001 — re-raised by result()
            self.rows, self.err = None, e

    def result(self):
        if self.err is not None:
            raise self.err
        return self.rows


def _fetch_all(srcs, net=None):
    """speed-23-29: read the user's job sources SIDE BY SIDE (each up to the
    fetch timeout) instead of one after another — 5 slow boards took 5x the
    time of one. fetch_source touches no database (cache + HTTP + parsing),
    so threads are safe. One result per source, in the same order; each
    re-raises its own error, so the report stays per source."""
    if len(srcs) <= 1:
        return [_Done(lambda s=s: fetch_source(s, net=net)) for s in srcs]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=min(len(srcs), MAX_USER_SOURCES)) as pool:
        futs = [pool.submit(fetch_source, s, net) for s in srcs]
        return [_Done(f.result) for f in futs]


def search(user, query="", location="", net=None, user_ip="", user_agent=""):
    """-> {jobs:[{title, company, url, location, posted, source, source_kind}],
           sources:[{id, label, kind, ok, count, error}]}  — every job keeps
    an honest source label; failures are reported, never hidden."""
    words = [w for w in re.split(r"\s+", (query or "").lower().strip()) if w][:6]
    location = (location or "").lower().strip()[:60]
    jobs, report = [], []
    if words:
        try:
            cj = careerjet_jobs(" ".join(words), user_ip, user_agent)
            if cj is None:
                report.append({"id": "careerjet", "label": "Careerjet", "kind": "careerjet",
                               "ok": False, "count": 0, "error": "not_connected"})
            else:
                # careermkt: the location box was ignored for Careerjet (all
                # of Bangladesh came back for "Dhaka"); now filtered too
                cj = [j for j in cj if _in_location(j, location)]
                for j in cj:
                    jobs.append(dict(j, source="Careerjet", source_kind="careerjet"))
                report.append({"id": "careerjet", "label": "Careerjet", "kind": "careerjet",
                               "ok": True, "count": len(cj), "error": ""})
        except Exception:  # noqa: BLE001
            report.append({"id": "careerjet", "label": "Careerjet", "kind": "careerjet",
                           "ok": False, "count": 0, "error": "failed"})
    if words and reliefweb_ready():      # shown only once the owner connects it
        try:
            rw = [j for j in reliefweb_jobs(" ".join(words)) or [] if _in_location(j, location)]
            for j in rw:
                jobs.append(dict(j, source="ReliefWeb", source_kind="reliefweb"))
            report.append({"id": "reliefweb", "label": "ReliefWeb", "kind": "reliefweb",
                           "ok": True, "count": len(rw), "error": ""})
        except Exception:  # noqa: BLE001
            report.append({"id": "reliefweb", "label": "ReliefWeb", "kind": "reliefweb",
                           "ok": False, "count": 0, "error": "failed"})
    srcs = [src for src in user_sources(user) if src["kind"] != "link"]
    fetched = _fetch_all(srcs, net)
    for src, fut in zip(srcs, fetched):
        label = CC._s(src.get("label") or src.get("value"), 80)
        try:
            rows = [j for j in fut.result() if _match(j, words, location)]
            for j in rows:
                jobs.append(dict(j, source=label, source_kind=src["kind"]))
            report.append({"id": src["id"], "label": label, "kind": src["kind"],
                           "ok": True, "count": len(rows), "error": ""})
        except Exception:  # noqa: BLE001
            report.append({"id": src["id"], "label": label, "kind": src["kind"],
                           "ok": False, "count": 0, "error": "failed"})
    seen, uniq = set(), []
    for j in jobs:
        if j["url"] in seen:
            continue
        seen.add(j["url"])
        uniq.append(j)
    return {"jobs": uniq[:100], "sources": report}


def test_source(kind, value, label="", net=None):
    rows = fetch_source({"kind": kind, "value": value, "label": label}, net=net)
    return {"ok": True, "count": len(rows), "sample": [r["title"] for r in rows[:3]]}


def set_deadline(user, title, deadline, ref):
    """Replace this job's deadline reminders: 3 days before + the day, 09:00
    Dhaka (only the ones still in the future). -> list of due datetimes."""
    from .models import Reminder
    ref = CC._s(ref, 80)
    Reminder.objects.filter(user=user, link__type="career_deadline", link__ref=ref,
                            done=False).delete()
    if deadline is None:
        return []
    tz = timezone.get_current_timezone()
    now = timezone.now()
    made = []
    for days, tag in ((3, "3d"), (0, "day")):
        at = timezone.make_aware(datetime.combine(deadline - timedelta(days=days), time(9, 0)), tz)
        if at <= now:
            continue
        if getattr(user, "language", "bn") == "en":
            head = "Application deadline today: " if tag == "day" else "Application deadline in 3 days: "
        else:
            head = "আবেদনের শেষ দিন আজ: " if tag == "day" else "৩ দিন পরে আবেদনের শেষ দিন: "
        Reminder.objects.create(
            user=user, due_at=at, category="career", title=CC._s(head + title, 200),
            link={"type": "career_deadline", "ref": ref, "label": CC._s(title, 80)})
        made.append(at.isoformat())
    return made


# ================================================================ INTERVIEW
def interview_feedback(user, qid, answer, lang="bn", want_ai=False):
    rub = CC.rubric(qid, answer)
    if rub is None:
        return None
    out = {"rubric": rub, "ai": None}
    if not want_ai or not (answer or "").strip():
        return out
    from . import ai
    feature = "career.interview"
    if _ai_calls_today(user, feature) >= AI_INTERVIEW_DAILY_CAP:
        out["ai"] = _ai_unavailable(lang, "cap")
        return out
    _role, q = CC.find_question(qid)
    target = "Bangla" if lang == "bn" else "English"
    task = ("You are a fair, encouraging interview coach in Bangladesh. Give feedback in "
            "%s on the candidate's answer to the interview question: 2 strengths, 2 "
            "improvements, and one improved sample opening sentence. Plain text, short "
            "lines starting with '- '. Do not invent facts about the candidate." % target)
    data = "Question: %s\n\nAnswer: %s" % (q["en"] if lang != "bn" else q["bn"], CC._s(answer, 4000))
    meta = {}
    try:
        # e2e-28-29: 450 tokens cut most Bangla feedback mid-word (and charged it)
        txt, _cost = ai.generate(task=task, data=data, tier="cheap", feature=feature,
                                 max_tokens=900, user=user, pii=True, out_meta=meta)
    except ai.AIUnavailable as e:
        out["ai"] = _ai_unavailable(lang, e.reason)
        return out
    txt = (txt or "").strip()[:3000]
    if meta.get("truncated"):
        # owner rule: a cut answer is never charged and never ends mid-word —
        # keep only the whole lines, refund, say so
        _refund(user, meta, "interview_cut")
        whole = "\n".join(txt.split("\n")[:-1]).strip()
        if not whole:
            out["ai"] = _ai_unavailable(lang, "cut")
            return out
        from .i18n import pick
        out["ai"] = {"ai_used": True, "text": whole, "cut": True, "charged": 0, "message": pick(
            lang, "উত্তর মাঝপথে কেটে গিয়েছিল — যতটুকু পুরো এসেছে দেখানো হলো। কোনো ক্রেডিট কাটা হয়নি।",
            "The reply was cut short — the complete part is shown. No credits were used.")}
        return out
    out["ai"] = {"ai_used": True, "text": txt, "cut": False,
                 "charged": int(meta.get("charged") or 0)}
    return out

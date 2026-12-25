"""Quran Shikhi plug-in for the teaching engine (owner 24 Dec, inbox 004 C + 006).

Pure Python (no Django import), loaded by ``lp_course_check`` for the course
``qur`` (scale QURAN, script arabic). It adds what a Quran course needs on top
of the language-agnostic engine:

* **Quran text is never typed by hand.** Every Quran word or ayah in the course
  carries a reference ``quran: {s, a, w?: [from, to]}`` and its ``target`` must
  be BYTE-FOR-BYTE the same as the Tanzil Quran Text (Uthmani 1.1, CC BY 3.0),
  read from the verbatim, sha256-checked file ``app/assets/quran/
  quran-uthmani.txt.gz``. Any other Arabic string anywhere in the course must
  either be a Tanzil word sequence (byte-exact) or a short Qaida drill
  (a letter, a letter shape, a syllable) — longer free Arabic fails.
* **No Quran meaning is authored.** Ayah cards carry no Bangla/English text;
  the app shows the licensed QuranEnc translations (Abu Bakr Zakaria /
  Saheeh International, verbatim, with publisher + version) from
  ``/quran/meaning/<surah>``. Word cards may only carry one of the fixed
  rule/reading LABELS below (never a translation), so no Quran meaning can be
  written into the course at all.
* **Bangla pronunciation is rule-based** — for Quran words/ayat it must equal
  the deterministic tajweed engine (``core/quran_pron.py``) exactly, and every
  tajweed example must really show its rule in that engine. All Bangla
  pronunciation is labelled "যাচাই চলছে" (under review) until a qari approves.
* Speaking check: the phone's Arabic speech-to-text returns plain letters, so
  the score compares the LETTERS only (honest scope shown in the app) and
  gives ONE Bangla tip for the first letter the phone heard differently.
"""
from __future__ import annotations

import difflib
import gzip
import hashlib
import importlib.util
import os
import random
import re
from functools import lru_cache

HERE = os.path.dirname(os.path.abspath(__file__))
TANZIL_SHA256 = "7f30c647331a61100ebf24a80507dc0fcdd9f2df97f1312b5b2dfcb982a7f326"
TANZIL_LABEL = "Tanzil Quran Text (Uthmani 1.1), Tanzil Project, CC BY 3.0 — tanzil.net"
PRON_REVIEW = {"bn": "যাচাই চলছে", "en": "Under review",
               "note_bn": "বাংলা উচ্চারণ নিয়মভিত্তিক (AI নয়); একজন ক্বারি যাচাই না করা পর্যন্ত \"যাচাই চলছে\"।",
               "note_en": "Bangla pronunciation is rule-based (no AI); under review until a qari approves it."}
SPEAK_NOTE = {
    "bn": "ফোনের আরবি ভয়েস-চেনা শুধু হরফ মেলায় — যবর/যের/পেশ, মাদ্দের দৈর্ঘ্য, গুন্নাহ, কলকলা বা মাখরাজের "
          "সূক্ষ্মতা বোঝে না। এই নম্বর অনুশীলনের মাপ, শিক্ষকের বিকল্প নয়।",
    "en": "The phone's Arabic speech recognition matches LETTERS only — it cannot judge harakat, madd length, "
          "ghunnah, qalqalah or makhraj. The number is a practice measure, not a replacement for a teacher.",
}
TRACE_PASS = 70            # tracing: share of the letter's path covered (measured on the phone)
DRILL_MAX_LETTERS = 6      # a hand-written Qaida drill: at most 6 base letters …
DRILL_MAX_TOKENS = 3       # … in at most 3 space-separated pieces
# The 29 letter NAMES (how a letter is read aloud: ب is read باء). A run made
# only of letter names is a drill whatever its length (say the alphabet).
LETTER_NAMES = frozenset("ألف باء تاء ثاء جيم حاء خاء دال ذال راء زاي سين شين صاد ضاد طاء ظاء "
                         "عين غين فاء قاف كاف لام ميم نون واو هاء همزة ياء".split())

# --------------------------------------------------------------------- characters
_AR_LETTER = re.compile(r"[ء-غف-يٱ]")
_AR_ANY = re.compile(r"[؀-ۿࢠ-ࣿ]")
# an Arabic "run" inside a mixed string: Arabic chars, joined by single spaces
_AR_RUN = re.compile(r"[؀-ۿࢠ-ࣿ]+(?: [؀-ۿࢠ-ࣿ]+)*")
_AR_OK = re.compile(r"^[؀-ۿࢠ-ࣿ ]+$")

# --------------------------------------------------------------------- bidi
FSI, PDI = "\u2068", "\u2069"   # Unicode first-strong isolate / pop directional isolate
_LATIN_OR_BN = re.compile(r"[A-Za-z\u0980-\u09FF]")
_AR_TOKEN_RUN = re.compile(r"[\u0600-\u06FF\u08A0-\u08FF]+(?: [\u0600-\u06FF\u08A0-\u08FF]+)*")


def bidi_iso(s):
    """Arabic inside a Bangla/English sentence, isolated so it keeps its own
    order: a list or range of single letters (ا – خ, ا د ذ ر) has each letter
    isolated (reads first -> last, left to right like the sentence); a Quran
    word or phrase is isolated as one right-to-left unit. The Arabic itself is
    never changed (validators read the runs between the isolates)."""
    if not isinstance(s, str) or not _AR_ANY.search(s) or not _LATIN_OR_BN.search(s):
        return s

    def one(m):
        run = m.group(0)
        toks = run.split(" ")
        if all(len(_AR_LETTER.findall(t)) <= 1 for t in toks) and len(toks) > 1:
            return " ".join(FSI + t + PDI for t in toks)
        return FSI + run + PDI
    # only the parts outside existing isolates (idempotent; a label already
    # isolated inside a longer sentence is left as it is)
    parts = re.split("(" + FSI + "[^" + PDI + "]*" + PDI + ")", s)
    return "".join(p if p.startswith(FSI) else _AR_TOKEN_RUN.sub(one, p) for p in parts)


# Fixed labels for Quran WORD cards. A word card's bn/en must be exactly one of
# these (plus the rule name), so the course can never carry a written Quran
# meaning. Our own wording.
RULE_LABELS = {
    "reading": ("পড়ার অনুশীলন — হরফ ও হরকত মিলিয়ে", "Reading practice — letters with their vowel marks"),
    "lam_qamariyya": ("চাঁদের হরফ — ل পড়া হয়", "Moon letter — the ل is read"),
    "lam_shamsiyya": ("সূর্যের হরফ — ل পড়া হয় না, পরের হরফে তাশদীদ", "Sun letter — the ل is silent, the next letter doubles"),
    "lam_jalala_tafkhim": ("আল্লাহ শব্দের লাম মোটা", "Heavy lam in the word Allah"),
    "lam_jalala_tarqiq": ("আল্লাহ শব্দের লাম চিকন", "Light lam in the word Allah"),
    "ghunnah": ("গুন্নাহ — নূন/মীমে তাশদীদ, নাকে ২ মাত্রা", "Ghunnah — doubled nun/mim, 2 counts in the nose"),
    "izhar": ("ইযহার — নূন সাকিন/তানবীন পরিষ্কার", "Izhar — clear nun sakinah/tanween"),
    "idgham_ghunnah": ("ইদগাম গুন্নাহসহ — ي ن م و-এর আগে", "Idgham with ghunnah — before ي ن م و"),
    "idgham_no_ghunnah": ("ইদগাম গুন্নাহ ছাড়া — ل ر-এর আগে", "Idgham without ghunnah — before ل ر"),
    "iqlab": ("ইকলাব — ب-এর আগে নূন হয় মীম", "Iqlab — before ب the nun becomes mim"),
    "ikhfa": ("ইখফা — নূন নাকে লুকিয়ে", "Ikhfa — the nun hidden in the nose"),
    "izhar_shafawi": ("ইযহার শাফাবি — মীম সাকিন পরিষ্কার", "Izhar shafawi — clear mim sakinah"),
    "idgham_shafawi": ("ইদগাম শাফাবি — মীমে মীম মিশে", "Idgham shafawi — mim merges into mim"),
    "ikhfa_shafawi": ("ইখফা শাফাবি — ب-এর আগে মীম ঠোঁটে লুকিয়ে", "Ikhfa shafawi — mim hidden at the lips before ب"),
    "qalqalah": ("কলকলা — ق ط ب ج د-এ জযম, হালকা ধাক্কা", "Qalqalah — ق ط ب ج د with sukun, a slight bounce"),
    "qalqalah_kubra": ("বড় কলকলা — থামার সময় জোরালো ধাক্কা", "Strong qalqalah — a stronger bounce when stopping"),
    "ra_tafkhim": ("মোটা র (তাফখীম)", "Heavy ra (tafkhim)"),
    "ra_tarqiq": ("চিকন র (তারকীক)", "Light ra (tarqiq)"),
    "madd_tabii": ("মাদ্দে তাবঈ — স্বাভাবিক টান, ২ মাত্রা", "Madd tabii — natural stretch, 2 counts"),
    "madd_muttasil": ("মাদ্দে মুত্তাসিল — একই শব্দে হামযা, ৪–৫ মাত্রা", "Madd muttasil — hamza in the same word, 4-5 counts"),
    "madd_munfasil": ("মাদ্দে মুনফাসিল — পরের শব্দে হামযা, ৪–৫ মাত্রা", "Madd munfasil — hamza in the next word, 4-5 counts"),
    "madd_lazim": ("মাদ্দে লাযিম — ৬ মাত্রা", "Madd lazim — 6 counts"),
    "madd_arid": ("মাদ্দে আরিদ — থামার কারণে ২/৪/৬ মাত্রা", "Madd arid — stopping makes it 2/4/6 counts"),
    "madd_leen": ("মাদ্দে লীন — নরম আও/আই", "Madd leen — the soft aw/ay"),
    "madd_badal": ("মাদ্দে বাদাল — হামযার পরে মাদ্দ, ২ মাত্রা", "Madd badal — madd after a hamza, 2 counts"),
    "madd_iwad": ("মাদ্দে ইওয়াদ — দুই যবরে থামলে আ টান", "Madd iwad — stopping on fathatan gives a long a"),
    "madd_silah_sughra": ("ছোট সিলাহ — হা-এর পরে ২ মাত্রা", "Small silah — 2 counts after the pronoun ha"),
    "madd_silah_kubra": ("বড় সিলাহ — হামযার আগে ৪–৫ মাত্রা", "Big silah — 4-5 counts before a hamza"),
    "waqf": ("থামা (ওয়াকফ) — শেষ হরকত বাদ দিয়ে জযম", "Stopping (waqf) — drop the last vowel, end on sukun"),
}

# Bangla tips for the speak check: (letter expected, letter heard) -> tip.
# Our own wording; the makhraj notes come from the letter cards.
PAIR_TIPS = {
    ("ح", "ه"): ("ح গলার মাঝখান থেকে চাপা, ফিসফিসে 'হ' — হালকা ه নয়।", "ح is a narrowed, breathy h from the middle of the throat — not the light ه."),
    ("ه", "ح"): ("ه একেবারে গলার ভেতর থেকে হালকা 'হ' — চেপে বলবেন না।", "ه is a light h from the deepest throat — do not squeeze it."),
    ("ع", ""): ("ع গলার মাঝখান চেপে বলুন — শুধু 'আ' বললে হারিয়ে যায়।", "Squeeze ع from the middle of the throat — a plain 'a' loses it."),
    ("ق", "ك"): ("ق জিহ্বার একেবারে গোড়া থেকে মোটা 'ক্ব' — সামনের হালকা ك নয়।", "ق comes from the very back of the tongue, heavy — not the light front ك."),
    ("ك", "ق"): ("ك জিহ্বার গোড়ার একটু সামনে থেকে হালকা 'ক' — মোটা করবেন না।", "ك is light, a little in front of ق — do not make it heavy."),
    ("ص", "س"): ("ص মুখ ভরে মোটা 'স' — জিহ্বার পেছনটা তুলে বলুন।", "ص is a heavy, full-mouth s — raise the back of the tongue."),
    ("س", "ص"): ("س পাতলা, শিসের মতো 'স' — মোটা করবেন না।", "س is a thin, whistling s — keep it light."),
    ("ض", "د"): ("ض জিহ্বার পাশ উপরের মাড়ির দাঁতে লাগিয়ে মোটা আওয়াজ — হালকা د নয়।", "ض uses the side of the tongue on the upper molars, heavy — not a light د."),
    ("ط", "ت"): ("ط জিহ্বা উঁচু করে মোটা 'ত' — হালকা ت নয়।", "ط is a heavy t with the tongue raised — not the light ت."),
    ("ت", "ط"): ("ت হালকা 'ত' — জিহ্বা উঁচু করবেন না।", "ت is a light t — do not raise the tongue."),
    ("ظ", "ذ"): ("ظ জিহ্বার আগা দাঁতের মাথায়, মুখ ভরে মোটা।", "ظ: tongue tip on the teeth edges, with a heavy full mouth."),
    ("ظ", "ز"): ("ظ জিহ্বার আগা দাঁতের মাথায় রেখে মোটা — 'য' বা z নয়।", "ظ: tongue tip on the teeth edges, heavy — not a z."),
    ("ذ", "ز"): ("ذ জিহ্বার আগা উপরের দাঁতের মাথায় — ইংরেজি this-এর th; z নয়।", "ذ: tongue tip on the upper teeth edges — th as in 'this', not z."),
    ("ذ", "د"): ("ذ-এ জিহ্বার আগা দাঁতের মাথায় রেখে বাতাস ছাড়ুন — d-এর মতো বন্ধ করবেন না।", "ذ: tongue tip on the teeth edges, let air flow — do not stop it like d."),
    ("ث", "س"): ("ث জিহ্বার আগা দাঁতের মাথায় — ইংরেজি think-এর th; 'স' নয়।", "ث: tongue tip on the teeth edges — th as in 'think', not s."),
    ("ث", "ت"): ("ث-এ জিহ্বার আগা দাঁতের মাথায় রেখে বাতাস ছাড়ুন — ত নয়।", "ث: tongue tip on the teeth edges, let air flow — not t."),
    ("ز", "ج"): ("ز গুনগুনে z (zoo) — জিহ্বার আগা নিচের দাঁতের কাছে; 'জ' নয়।", "ز is a buzzing z (zoo) — not j."),
    ("خ", "ح"): ("خ গলার উপরের অংশ থেকে খসখসে মোটা 'খ'।", "خ is a rough, heavy kh from the top of the throat."),
    ("خ", "ه"): ("خ গলার উপরের অংশ থেকে খসখসে মোটা 'খ' — 'হ' নয়।", "خ is a rough, heavy kh from the top of the throat — not h."),
    ("غ", "ج"): ("غ গলার উপরের অংশ থেকে গড়গড়ে 'গ' — মোটা।", "غ is a gargled gh from the top of the throat — heavy."),
    ("غ", "ر"): ("غ গলার উপরের অংশ থেকে গড়গড়ে 'গ' — জিহ্বার র নয়।", "غ is a gargled gh from the throat — not a tongue r."),
    ("ش", "س"): ("ش জিহ্বার মাঝখান তালুর দিকে তুলে 'শ'।", "ش: raise the middle of the tongue towards the palate — sh."),
    ("ج", "ز"): ("ج জিহ্বার মাঝখান তালুতে লাগিয়ে 'জ'।", "ج: middle of the tongue against the palate — j."),
}
RULE_LABELS = {k: (bidi_iso(v[0]), bidi_iso(v[1])) for k, v in RULE_LABELS.items()}
PAIR_TIPS = {k: (bidi_iso(v[0]), bidi_iso(v[1])) for k, v in PAIR_TIPS.items()}
GENERAL_TIP = ("ধীরে শুনে (যদি অডিও থাকে) আবার পড়ুন; প্রতিটি হরফ নিজের মাখরাজ থেকে স্পষ্ট বলুন।",
               "Listen again slowly (when audio is available) and read again; say each letter clearly from its makhraj.")
NOTHING_TIP = ("ফোন কিছু চিনতে পারেনি — শান্ত জায়গায়, একটু জোরে ও ধীরে আবার বলুন।",
               "The phone recognised nothing — try again in a quiet place, a little louder and slower.")


def _ck():
    """lp_course_check (package import in Django; plain import when run as a script)."""
    try:
        from . import lp_course_check as CK
    except ImportError:
        import sys
        CK = sys.modules.get("__main__") if hasattr(sys.modules.get("__main__"), "check_course") else None
        if CK is None:
            import lp_course_check as CK  # noqa: E402
    return CK


# --------------------------------------------------------------------- Tanzil text
def tanzil_path():
    p = os.environ.get("QURAN_UTHMANI_PATH")
    if p:
        return p
    try:  # the same setting quran_pron uses on the server (when Django is configured)
        from django.conf import settings
        if settings.configured and getattr(settings, "QURAN_UTHMANI_PATH", ""):
            return settings.QURAN_UTHMANI_PATH
    except Exception:  # noqa: BLE001 — plain Python (no Django): the repo path below
        pass
    return os.path.normpath(os.path.join(HERE, "..", "..", "..", "app", "assets", "quran", "quran-uthmani.txt.gz"))


class TanzilError(Exception):
    pass


@lru_cache(maxsize=1)
def tanzil():
    """{(surah, ayah): text} from the verbatim Tanzil file — refuses a changed file."""
    with gzip.open(tanzil_path(), "rb") as fh:
        raw = fh.read()
    if hashlib.sha256(raw).hexdigest() != TANZIL_SHA256:
        raise TanzilError("Tanzil Uthmani file changed — refusing a modified Quran text")
    out = {}
    for line in raw.decode("utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        s, a, t = line.split("|", 2)
        out[(int(s), int(a))] = t
    return out


@lru_cache(maxsize=1)
def _word_index():
    """word -> [(ayah key, position)] over the whole Tanzil text."""
    idx = {}
    for key, line in tanzil().items():
        for i, w in enumerate(line.split(" ")):
            idx.setdefault(w, []).append((key, i))
    return idx


@lru_cache(maxsize=20000)
def is_tanzil_sequence(s):
    """True when ``s`` is, byte for byte, a whole-word sequence of one ayah
    (words split on Tanzil's single spaces)."""
    if not s or "|" in s:
        return False
    words = s.split(" ")
    idx = _word_index()
    lines = _split_lines()
    for key, i in idx.get(words[0], ()):
        if lines[key][i:i + len(words)] == words:
            return True
    return False


@lru_cache(maxsize=1)
def _split_lines():
    return {k: v.split(" ") for k, v in tanzil().items()}


def ref_text(ref):
    """Exact Tanzil text for {s, a, w?:[from, to]} (words split on single spaces)."""
    if not isinstance(ref, dict):
        raise TanzilError("bad quran ref")
    try:
        s, a = int(ref.get("s")), int(ref.get("a"))
    except (TypeError, ValueError):
        raise TanzilError("bad quran ref")
    line = tanzil().get((s, a))
    if line is None:
        raise TanzilError(f"no ayah {s}:{a}")
    w = ref.get("w")
    if w is None:
        return line
    words = line.split(" ")
    if not (isinstance(w, list) and len(w) == 2 and all(isinstance(x, int) for x in w)
            and 0 <= w[0] <= w[1] < len(words)):
        raise TanzilError(f"bad word range {w} for {s}:{a}")
    return " ".join(words[w[0]:w[1] + 1])


def base_letters(s):
    return len(_AR_LETTER.findall(s or ""))


def arabic_runs(s):
    return _AR_RUN.findall(s or "")


@lru_cache(maxsize=50000)
def arabic_string_problem(s):
    """None when every Arabic run in ``s`` is a Tanzil word sequence (byte-exact)
    or a short Qaida drill; else the reason."""
    for run in arabic_runs(s):
        if is_tanzil_sequence(run):
            continue
        toks = run.split(" ")
        if base_letters(run) <= DRILL_MAX_LETTERS and len(toks) <= DRILL_MAX_TOKENS:
            continue
        if all(t in LETTER_NAMES for t in toks):
            continue
        if all(base_letters(t) <= 1 for t in toks):
            continue          # a list of single letters (ا ب ت ث …)
        return f"Arabic text is neither a Tanzil word sequence nor a short drill: '{run[:40]}'"
    return None


# --------------------------------------------------------------------- pronunciation engine
@lru_cache(maxsize=1)
def pron_engine():
    """core/quran_pron.py loaded as a plain module (it has no Django import at
    module level), so this check also runs outside Django."""
    path = os.path.join(HERE, "..", "quran_pron.py")
    spec = importlib.util.spec_from_file_location("assisto_quran_pron", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@lru_cache(maxsize=20000)
def _engine_pron_cached(text):
    return pron_engine().transliterate(text)


def engine_pron(text):
    """Deterministic engine output (cached; callers must not mutate it)."""
    return _engine_pron_cached(text)


# --------------------------------------------------------------------- skeleton / speak
def skeleton(s, keep_alif=False):
    """Arabic letters only (what speech-to-text can return): marks, tatweel,
    alif and hamza forms dropped; ؤ->و, ئ/ى->ي, ة->ه. Same as the app's
    qlSkeleton (recite_check.dart). ``keep_alif``: alif/hamza kept as ا (for
    drills that are nothing but an alif or hamza, e.g. أَ)."""
    out = []
    for ch in s or "":
        o = ord(ch)
        if ch in "آأإاٱء":
            if keep_alif:
                out.append("ا")
            continue
        if ch == "ؤ":
            out.append("و")
        elif ch in "ئىی":
            out.append("ي")
        elif ch == "ة":
            out.append("ه")
        elif ch == "ک":
            out.append("ك")
        elif 0x0628 <= o <= 0x064A and o != 0x0640:
            out.append(ch)
        elif ch == " ":
            out.append(" ")
    return re.sub(r" +", " ", "".join(out)).strip()


def skel_words(s):
    return [w for w in skeleton(s).split(" ") if w]


def _lcs_ok(e, h):
    sm = difflib.SequenceMatcher(None, e, h, autojunk=False)
    ok = [False] * len(e)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            ok[blk.a + k] = True
    return ok, sm


def coverage(expected, heard):
    """Share of the expected letters heard, in order (0..1)."""
    e, h = skeleton(expected).replace(" ", ""), skeleton(heard).replace(" ", "")
    if not e:
        return 0.0
    ok, _ = _lcs_ok(e, h)
    return sum(ok) / len(e)


def pron_score(target, heard, also=None, tips=None):
    """Letter-level pronunciation estimate. -> {pct, words:[{w, ok}], tip}.
    ``also`` = other accepted readings (a letter's NAME: ب is read باء)."""
    words = [w for w in (target or "").split(" ") if skeleton(w)]
    e = "".join(skeleton(w) for w in words)
    h = skeleton(heard).replace(" ", "")
    if not e and skeleton(target, keep_alif=True):
        # an alif / hamza drill (أَ, إِ, أُ …): compare with the alif kept
        words = [w for w in (target or "").split(" ") if w]
        e = skeleton(target, keep_alif=True).replace(" ", "")
        h = skeleton(heard, keep_alif=True).replace(" ", "")

    def score(exp):
        if not exp or not h:
            return 0
        ok, _ = _lcs_ok(exp, h)
        hit = sum(ok)
        if len(exp) <= 3 and len(h) <= len(exp) + 2:
            return int(round(100 * hit / len(exp)))
        cover, precise = hit / len(exp), hit / len(h)
        return int(round(100 * min(cover, precise)))

    best, best_exp = score(e), e
    for a in also or []:
        sa = score(skeleton(a).replace(" ", ""))
        if sa > best:
            best, best_exp = sa, skeleton(a).replace(" ", "")
    ok, sm = _lcs_ok(e, h)
    out, k = [], 0
    whole = best >= 85
    alif_drill = bool(e) and not "".join(skeleton(w) for w in words)
    for w in words:
        n = len(skeleton(w, keep_alif=alif_drill))
        hit = sum(ok[k:k + n])
        k += n
        out.append({"w": w, "ok": whole or (n == 0) or hit * 4 >= n * 3})
    tip = None
    if best < 100:
        tip = speak_tip(best_exp, h, tips)
    return {"pct": best, "words": out, "tip": tip}


def speak_tip(exp, heard, tips=None):
    """ONE Bangla tip: the first letter the phone heard differently."""
    if not heard:
        return {"bn": NOTHING_TIP[0], "en": NOTHING_TIP[1], "id": "nothing"}
    sm = difflib.SequenceMatcher(None, exp, heard, autojunk=False)
    letter_tips = {t.get("match"): t for t in (tips or []) if t.get("match")}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        want = exp[i1:i2]
        got = heard[j1:j2] if tag == "replace" else ""
        for a in want:
            for b in (got or ""):
                if (a, b) in PAIR_TIPS:
                    bn, en = PAIR_TIPS[(a, b)]
                    return {"bn": bn, "en": en, "id": f"{a}>{b}"}
            if (a, "") in PAIR_TIPS:
                bn, en = PAIR_TIPS[(a, "")]
                return {"bn": bn, "en": en, "id": f"{a}>"}
            if a in letter_tips:
                t = letter_tips[a]
                return {"bn": t["bn"], "en": t["en"], "id": a}
        if tag == "insert":
            continue
    return {"bn": GENERAL_TIP[0], "en": GENERAL_TIP[1], "id": "general"}


# --------------------------------------------------------------------- write practice
def tiles(item):
    """Pieces for the 'build it' write practice: words of an ayah (a pause
    mark stays with its word), letters (+ marks) of a word."""
    t = item.get("target") or ""
    if item.get("type") == "ayah" or " " in t:
        out = []
        for w in t.split(" "):
            if out and not _AR_LETTER.search(w):
                out[-1] = out[-1] + " " + w
            else:
                out.append(w)
        return out
    out = []
    for ch in t:
        if out and not _AR_LETTER.match(ch) and ch not in "ـ":
            out[-1] += ch
        else:
            out.append(ch)
    return out


def shuffled_tiles(item, salt):
    ts = tiles(item)
    if len(ts) < 2:
        return ts
    seed = int(hashlib.sha256(f"tl|{salt}|{item.get('id')}".encode()).hexdigest()[:12], 16)
    rnd = random.Random(seed)
    out = ts[:]
    for _ in range(6):
        rnd.shuffle(out)
        if out != ts:
            break
    return out


def tiles_check(item, value):
    """value = the pieces in the learner's order (list) or the joined text."""
    ts = tiles(item)
    joiner = " " if (item.get("type") == "ayah" or " " in (item.get("target") or "")) else ""
    if isinstance(value, list):
        got = joiner.join(str(x) for x in value)
    else:
        got = str(value or "")
    exp = joiner.join(ts)
    ok = got == exp
    if ok:
        return {"ok": True, "exact": True, "almost": False, "tip": ""}
    r = difflib.SequenceMatcher(None, exp, got).ratio()
    return {"ok": False, "exact": False, "almost": r >= 0.8, "tip": "order"}


def trace_check(value):
    """value = {"trace": 0-100, "strokes": n} measured on the phone (finger path
    over the letter guide). Honest: the phone measures, the server records."""
    if not isinstance(value, dict):
        return {"ok": False, "exact": False, "almost": False, "tip": "trace", "trace": 0}
    try:
        pct = max(0, min(100, int(value.get("trace") or 0)))
        strokes = int(value.get("strokes") or 0)
    except (TypeError, ValueError):
        pct, strokes = 0, 0
    ok = pct >= TRACE_PASS and strokes >= 1
    return {"ok": ok, "exact": ok, "almost": 50 <= pct < TRACE_PASS, "tip": "" if ok else "trace", "trace": pct}


# --------------------------------------------------------------------- item check (validator)
ITEM_TYPES = ("letter", "sound", "word", "ayah")
DRILL_TYPES = ("letter", "sound")
_PRON_OK = re.compile(r"^[ঀ-৿\s\-'’‘()/·,.?!…:↔+‌‍—।∴]+$")


def _bi(v):
    if isinstance(v, dict):
        return str(v.get("bn") or "").strip(), str(v.get("en") or "").strip()
    return "", ""


def check_item(lang, item, lex, known_forms, rec):  # noqa: ARG001 — same signature as the generic check
    e, f = rec["errors"], rec["flags"]
    CK = _ck()
    for k in ("id", "type", "target", "pron_bn"):
        if not item.get(k):
            e.append(f"missing '{k}'")
    if e:
        return
    typ = item["type"]
    if typ not in ITEM_TYPES:
        e.append(f"bad type '{typ}'")
        return
    tgt = item["target"]
    if not _AR_OK.match(tgt):
        e.append("target must be Arabic script only")
    if not _PRON_OK.match(item["pron_bn"]):
        e.append("pron_bn must be Bangla letters only")
    ref = item.get("quran")
    if typ in DRILL_TYPES:
        if ref is not None:
            e.append("a letter/sound drill must not carry a Quran reference")
        toks = tgt.split(" ")
        if (base_letters(tgt) > DRILL_MAX_LETTERS or len(toks) > DRILL_MAX_TOKENS) and not all(t in LETTER_NAMES for t in toks) \
                and not all(base_letters(t) <= 1 for t in toks):
            e.append("drill too long — longer Arabic must be a Quran reference (Tanzil)")
        bn, en = _bi(item)
        if not bn or not en:
            e.append("drill needs a Bangla and English label")
        elif CK.bn_ratio(bn) < 0.35:
            e.append("Bangla label is not in Bangla script")
    else:
        # Quran word / ayah: the text comes ONLY from Tanzil, byte for byte
        try:
            exact = ref_text(ref)
        except TanzilError as x:
            e.append(f"Quran reference: {x}")
            exact = None
        if exact is not None and exact != tgt:
            e.append("target differs from the Tanzil text (must be byte-for-byte)")
        if exact is not None:
            try:
                eng = engine_pron(tgt)
            except Exception as x:  # noqa: BLE001
                e.append(f"pronunciation engine refused the text: {x}")
                eng = None
            if eng is not None:
                if eng["bn"] != item["pron_bn"]:
                    e.append("pron_bn differs from the rule-based engine (quran_pron)")
                rule = item.get("rule")
                if rule and rule not in eng["rules"]:
                    e.append(f"rule '{rule}' is not shown by the engine for this text")
        if typ == "ayah":
            if item.get("bn") or item.get("en") or item.get("meaning"):
                e.append("ayah cards carry no written meaning (QuranEnc text is shown from the licensed source)")
        else:
            rule = item.get("rule") or "reading"
            lab = RULE_LABELS.get(rule)
            if lab is None:
                e.append(f"unknown rule '{rule}'")
            elif (item.get("bn"), item.get("en")) != lab:
                e.append("word card label must be the fixed rule label (no written Quran meaning)")
    ex = item.get("example")
    if ex is not None:
        if not isinstance(ex, dict) or not ex.get("target") or not ex.get("pron_bn"):
            e.append("example needs target and pron_bn")
        else:
            try:
                if ref_text(ex.get("quran")) != ex["target"]:
                    e.append("example differs from the Tanzil text")
                elif engine_pron(ex["target"])["bn"] != ex["pron_bn"]:
                    e.append("example pron_bn differs from the engine")
            except Exception as x:  # noqa: BLE001
                e.append(f"example: {x}")
            if ex.get("bn") or ex.get("en"):
                e.append("example carries no written meaning")
    nb, ne = _bi(item.get("note"))
    if item.get("note") is not None and (not nb or not ne):
        e.append("note needs bn and en")
    forms = item.get("forms")
    if forms is not None:
        if not isinstance(forms, dict) or not all(isinstance(v, str) and _AR_OK.match(v) for v in forms.values()):
            e.append("forms must be Arabic strings")
    say = item.get("say")
    if say is not None and not (isinstance(say, str) and _AR_OK.match(say)):
        e.append("say must be Arabic")
    if item.get("write_mode") not in (None, "trace", "tiles"):
        e.append("write_mode must be trace or tiles")
    for s in CK._all_strings(item):
        p = arabic_string_problem(s)
        if p:
            e.append(p)
            break
        b = CK.banned(s)
        if b:
            e.append("text rule: " + "; ".join(b))
            break


def spelling(text):
    """Exercises: every Arabic run must be Tanzil-exact or a short drill."""
    p = arabic_string_problem(text)
    return [p] if p else []


def no_shape(_text, _is_sentence):
    return []


class NoLexicon:
    def add(self, _item):
        pass

    def grammar(self, _text):
        return []


def rules():
    """LANG_RULES entry for the Quran course."""
    return {
        "spelling": spelling,
        "shape": no_shape,
        "lexicon": NoLexicon,
        "neg": (),
        "gloss": {},
        "function": set(),
        "forms": lambda _it: set(),
        "reading_bn": lambda t: engine_pron(t)["bn"],
        "pron_min": 0.0,
        "check_item": check_item,
    }


def course_strings_problems(obj, where="course"):
    """Every string of a whole course file (items, exercises, tests, exams):
    Arabic must be Tanzil-exact or a short drill. -> [problem]."""
    CK = _ck()
    out = []
    # lesson items are already checked one by one (check_item) — scan the rest
    if isinstance(obj, dict) and isinstance(obj.get("lessons"), list):
        obj = dict(obj, lessons=[{k: v for k, v in les.items() if k != "items"} if isinstance(les, dict) else les
                                 for les in obj["lessons"]])
    for s in CK._all_strings(obj):
        p = arabic_string_problem(s)
        if p and f"{where}: {p}" not in out:
            out.append(f"{where}: {p}")
    return out

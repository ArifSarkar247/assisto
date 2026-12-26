"""Teaching-engine content validators (format ``assisto.lp.course/1``).

Pure Python — no Django import — so the same code runs in the Django suite
(``core.tests_lpteach``), in the management command ``lp_course_report`` and
by hand while content is written::

    python3 backend/core/logic/lp_course_check.py backend/core/data/courses/de

Every item gets one of three states:

* ``fail``  — a HARD check failed (structure, script, spelling rule, grammar
  rule, meaning-consistency rule, copyright marker). A level with any failing
  item is never served to learners (``lp_course.level_live``).
* ``flag``  — passed every hard check but a SOFT check asks for a human look
  (word outside the level list, Bangla pronunciation far from the rule-based
  reading, negation wording). Shown to learners (it is correct as far as the
  machine can tell) and listed for later human review.
* ``ok``    — passed everything.

``validated`` = not ``fail``. Nothing here claims human review: the
human-review state lives in ``<lang>/reviewed.json`` (empty until the owner's
reviewers sign items off) and is reported separately.

The engine is language-agnostic: per-language rules plug in through
``LANG_RULES`` (German is the first; scripts and scales for the next courses
are declared in ``SCRIPTS`` / ``SCALES``).
"""
from __future__ import annotations

import difflib
import json
import os
import re
import sys
import unicodedata

FORMAT_COURSE = "assisto.lp.course/1"
FORMAT_UNIT = "assisto.lp.unit/1"
FORMAT_EXAM = "assisto.lp.exam/1"

# Level scales the engine understands (low -> high). A course declares one.
SCALES = {
    "CEFR": ["A1", "A2", "B1", "B2", "C1", "C2"],
    "JLPT": ["N5", "N4", "N3", "N2", "N1"],
    "HSK": ["HSK1", "HSK2", "HSK3", "HSK4", "HSK5", "HSK6"],
    "TOPIK": ["T1", "T2", "T3", "T4", "T5", "T6"],
    "EPS-TOPIK": ["EPS"],
    "IELTS": ["B4", "B5", "B6", "B7", "B8", "B9"],
    # exam-preparation courses (e.g. IELTS-style preparation, course "iel"): steps of
    # a preparation path, never a band or a score
    "PREP": ["P1", "P2", "P3"],
    "QURAN": ["Q1", "Q2", "Q3", "Q4"],
}

# Scripts: how "Write" practice works and which characters a target may use.
# write: "type" = keyboard typing with tolerant compare; "trace" = letter
# tracing on screen (new scripts), then typing/choice once letters are known.
SCRIPTS = {
    "latin": {"write": "type", "rtl": False},
    "arabic": {"write": "trace", "rtl": True},
    "kana": {"write": "trace", "rtl": False},
    "kanji": {"write": "trace", "rtl": False},
    "hanzi": {"write": "trace", "rtl": False},
    "hangul": {"write": "trace", "rtl": False},
}

LESSON_KINDS = ("letters", "vocab", "phrases", "sentences", "grammar",
                "reading", "listening", "writing", "speaking", "ayat")
# Every unit must teach all of these (letters only where the course needs it).
REQUIRED_KINDS = ("vocab", "phrases", "sentences", "grammar", "reading",
                  "listening", "writing", "speaking")
ITEM_TYPES = ("letter", "sound", "word", "phrase", "sentence", "ayah")
POS = ("noun", "verb", "adj", "adv", "pron", "prep", "conj", "num", "art",
       "interj", "phrase", "sentence", "letter", "sound", "q")
EX_TYPES = ("mcq", "tf", "gap", "order", "listen_mcq", "type")
SKILLS = ("vocab", "grammar", "reading", "listening", "writing", "speaking")

_BN_RE = re.compile(r"[ঀ-৿]")
_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_BANNED = ("©", "copyright", "all rights reserved", "official paper",
           "goethe-zertifikat", "goethe-institut", "telc gmbh", "original exam")
_PRON_OK = re.compile(r"^[ঀ-৿\s\-'’()/·,.?!…:↔+]+$")


# --------------------------------------------------------------------------
# small text helpers
# --------------------------------------------------------------------------
def _txt(v):
    return v if isinstance(v, str) else ""


def _bi(v):
    """A {bn, en} pair -> (bn, en) or ('', '')."""
    if isinstance(v, dict):
        return _txt(v.get("bn")).strip(), _txt(v.get("en")).strip()
    return "", ""


def bn_ratio(s: str) -> float:
    letters = [c for c in s if c.isalpha() or _BN_RE.match(c)]
    if not letters:
        return 0.0
    return sum(1 for c in letters if _BN_RE.match(c)) / len(letters)


def words(s: str):
    return re.findall(r"[A-Za-zÄÖÜäöüßéèàç]+(?:-[A-Za-zÄÖÜäöüß]+)*", s or "")


def digits(s: str):
    return re.findall(r"\d+", (s or "").translate(_BN_DIGITS).replace(".", "").replace(",", ""))


# --------------------------------------------------------------------------
# German rules (LANG_RULES["de"])
# --------------------------------------------------------------------------
DE_CHARS = re.compile(r"^[A-Za-zÄÖÜäöüß0-9\s.,!?;:'’\"„“”()\-–—/…€%+&·↔=]+$")
# Learner misspellings we refuse outright (wrong form -> right form).
DE_MISSPELL = {
    "strasse": "Straße", "heisse": "heiße", "heisst": "heißt", "heissen": "heißen",
    "fussball": "Fußball", "gruss": "Gruß", "grüsse": "Grüße", "weiss": "weiß",
    "tschuss": "Tschüss", "tschüs": "Tschüss", "entschuldigen sie mir": "Entschuldigen Sie",
    "dass ist": "das ist", "wiedersehn": "Wiedersehen", "biite": "bitte",
    "danke schon": "danke schön", "gross": "groß", "spass": "Spaß", "fuss": "Fuß",
    "draussen": "draußen", "massnahme": "Maßnahme", "schliessen": "schließen",
    "fliessend": "fließend", "süss": "süß", "suess": "süß", "muede": "müde",
    "schoen": "schön", "fuer": "für", "ueber": "über", "koennen": "können",
    "moechte": "möchte", "muessen": "müssen", "spaet": "spät", "maedchen": "Mädchen",
    "kaese": "Käse", "broetchen": "Brötchen", "gemuese": "Gemüse", "zurueck": "zurück",
    "frueh": "früh", "fruehstueck": "Frühstück", "hoeren": "hören", "groesse": "Größe",
    "aerztin": "Ärztin", "arzttermin": None,
}
DE_ARTICLES = {"der": "m", "die": "f", "das": "n"}
# finite modal / auxiliary forms (a verb right after "ich" is then an infinitive)
DE_FINITE_AUX = set("""kann kannst könnt muss musst müsst will willst wollt möchte möchtest möchten darf darfst
dürft soll sollst sollt konnte konntest konnten musste musstest mussten wollte wolltest durfte durftest sollte
solltest würde würdest würden könnte könntest könnten hätte hättest hätten wäre wärst wären habe hast hat haben
habt bin bist ist sind seid werde wirst wird werden werdet""".split())
DE_NEG = ("nicht", "kein", "keine", "keinen", "keinem", "keiner", "keines",
          "nie", "niemals", "nichts", "niemand", "nein")
EN_NEG = ("not", "n't", "no", "never", "nothing", "nobody", "none", "neither", "cannot")
BN_NEG = ("না", "নয়", "নয়", "নেই", "নি", "নাই", "কখনো", "কখনোই", "নিষেধ", "নয়।")
DE_QWORDS = ("wer", "wie", "was", "wo", "woher", "wohin", "wann", "warum",
             "welche", "welcher", "welches", "wie viel", "wie viele")
# Closed trilingual glossary — if the German has the word, both meanings
# must carry it (meaning-consistency, hard rule). German -> (en, [bn...]).
DE_GLOSS = {
    "montag": ("monday", ["সোমবার"]), "dienstag": ("tuesday", ["মঙ্গলবার"]),
    "mittwoch": ("wednesday", ["বুধবার"]), "donnerstag": ("thursday", ["বৃহস্পতিবার"]),
    "freitag": ("friday", ["শুক্রবার"]), "samstag": ("saturday", ["শনিবার"]),
    "sonntag": ("sunday", ["রবিবার", "রোববার"]),
    "januar": ("january", ["জানুয়ারি", "জানুয়ারি"]), "februar": ("february", ["ফেব্রুয়ারি", "ফেব্রুয়ারি"]),
    "märz": ("march", ["মার্চ"]), "april": ("april", ["এপ্রিল"]), "mai": ("may", ["মে"]),
    "juni": ("june", ["জুন"]), "juli": ("july", ["জুলাই"]), "august": ("august", ["আগস্ট"]),
    "september": ("september", ["সেপ্টেম্বর"]), "oktober": ("october", ["অক্টোবর"]),
    "november": ("november", ["নভেম্বর"]), "dezember": ("december", ["ডিসেম্বর"]),
    "bangladesch": ("bangladesh", ["বাংলাদেশ"]), "deutschland": ("germany", ["জার্মানি"]),
    "dhaka": ("dhaka", ["ঢাকা"]), "berlin": ("berlin", ["বার্লিন"]),
}

DE_NUMBERS = {
    "null": 0, "eins": 1, "zwei": 2, "drei": 3, "vier": 4, "fünf": 5, "sechs": 6,
    "sieben": 7, "acht": 8, "neun": 9, "zehn": 10, "elf": 11, "zwölf": 12,
    "zwanzig": 20, "dreißig": 30, "vierzig": 40, "fünfzig": 50, "hundert": 100,
}

# Function words always allowed at every level (articles, pronouns, common
# particles, auxiliaries and their forms). Our own list.
DE_FUNCTION = set("""
der die das den dem des ein eine einen einem einer eines kein keine keinen keinem keiner
ich du er sie es wir ihr mich dich sich uns euch mir dir ihm ihnen ihn
mein meine meinen meinem meiner dein deine deinen deinem deiner sein seine seinen seinem seiner
ihr ihre ihren ihrem ihrer unser unsere unseren unserem euer eure Ihr Ihre Ihren Ihrem Ihrer Sie Ihnen
und oder aber denn sondern doch auch nur noch schon sehr ja nein nicht nie so dann da hier dort
in im ins an am ans auf aus bei mit nach von vom zu zum zur für um ohne durch gegen bis über unter vor hinter neben zwischen
bin bist ist sind seid war waren habe hast hat haben habt hatte hatten werde wirst wird werden
kann kannst können könnt muss musst müssen müsst will willst wollen möchte möchtest möchten mag magst mögen darf darfst dürfen soll sollst sollen
wer wie was wo woher wohin wann warum welche welcher welches welchen
ja bitte danke gern gerne mal man es gibt alle alles viel viele wenig etwas nichts
heute morgen jetzt immer oft manchmal wieder zusammen allein gut schlecht
dies diese dieser dieses diesen diesem jede jeder jedes jeden
""".split())


def de_forms_of(item):
    """All surface forms an item teaches (for the level-vocabulary check)."""
    out = set()
    tgt = _txt(item.get("target"))
    for w in words(tgt):
        out.add(w.lower())
    conj = item.get("conj")
    if isinstance(conj, dict):
        for f in conj.values():
            for w in words(_txt(f)):
                out.add(w.lower())
    for f in item.get("forms") or []:
        for w in words(_txt(f)):
            out.add(w.lower())
    if _txt(item.get("plural")):
        for w in words(item["plural"]):
            out.add(w.lower())
            out.add((w + "n").lower())
    pos = item.get("pos")
    head = (words(tgt) or [""])[-1].lower()
    if pos == "verb":
        # infinitive -> regular present forms (irregular ones come in "forms")
        for w in words(tgt):
            lw = w.lower()
            if lw.endswith("en") and len(lw) > 3:
                st = lw[:-2]
                out.update({st + "e", st + "st", st + "t", st + "en", st + "et", st + "est",
                            "ge" + st + "t"})
            elif lw.endswith("n") and len(lw) > 3:
                st = lw[:-1]
                out.update({st, st + "st", st + "t", st + "n"})
    elif pos == "adj" and head:
        out.update({head + e for e in ("e", "en", "er", "es", "em")})
    elif pos == "noun" and head:
        out.update({head + "n", head + "s", head + "es", head + "en", head + "e"})
    return out


def de_spelling(text: str):
    errs = []
    low = " " + text.lower() + " "
    for bad, good in DE_MISSPELL.items():
        if good is None:
            continue
        if re.search(r"(?<![a-zäöüß])" + re.escape(bad) + r"(?![a-zäöüß])", low):
            errs.append(f"spelling: '{bad}' -> '{good}'")
    if not DE_CHARS.match(text):
        bad = sorted({c for c in text if not DE_CHARS.match(c)})
        errs.append("spelling: characters not used in German: " + "".join(bad))
    if "  " in text:
        errs.append("spelling: double space")
    if re.search(r"\s[,.!?;:]", text):
        errs.append("spelling: space before punctuation")
    return errs


def de_sentence_shape(text: str, is_sentence: bool):
    errs = []
    t = text.strip()
    if not is_sentence or not t:
        return errs
    first = t.lstrip("„\"'(–- ")[:1]
    if first and first.isalpha() and not first.isupper() and first != "ß":
        errs.append("spelling: sentence must start with a capital letter")
    if t[-1] not in ".!?…\"“”)":
        errs.append("grammar: sentence must end with . ! or ?")
    lw = t.lower()
    for q in DE_QWORDS:
        if re.match(r"^[„\"]?" + q + r"\b", lw):
            if "," not in t and t[-1] not in "?!":
                errs.append("grammar: a W-question must end with '?'")
            break
    return errs


class DeLexicon:
    """Nouns (gender, plural), verbs (person forms) collected from the items
    of a course up to a level — the grammar checks only judge words the
    course itself teaches, so they never guess."""

    PERSONS = ("ich", "du", "er", "wir", "ihr", "sie_pl")

    def __init__(self):
        self.noun_gender = {}      # "tisch" -> "m"
        self.noun_plural = {}      # "tisch" -> {"tische", "tischen"}
        self.verb_forms = {}       # form -> set(person)

    def add(self, item):
        pos = item.get("pos")
        tgt = _txt(item.get("target"))
        if pos == "noun":
            ws = words(tgt)
            if len(ws) >= 2 and ws[0].lower() in DE_ARTICLES and item.get("gender") in ("m", "f", "n"):
                noun = ws[-1].lower()
                self.noun_gender[noun] = item["gender"]
                pl = {w.lower() for w in words(_txt(item.get("plural")))}
                self.noun_plural.setdefault(noun, set()).update(pl | {p + "n" for p in pl})
        elif pos == "verb":
            conj = item.get("conj") or {}
            if isinstance(conj, dict):
                for person, form in conj.items():
                    if person in self.PERSONS and isinstance(form, str):
                        self.verb_forms.setdefault(form.lower(), set()).add(person)

    def grammar(self, text: str):
        errs = []
        toks = re.findall(r"[A-Za-zÄÖÜäöüß]+|[.,!?;:·/↔—–=]", text)
        for i in range(len(toks) - 1):
            a, b = toks[i].lower(), toks[i + 1]
            bl = b.lower()
            # article + noun agreement (only nouns the course teaches)
            if b[:1].isupper() and bl in self.noun_gender:
                g = self.noun_gender[bl]
                plural = bl in self.noun_plural.get(bl, set())
                ok = True
                if a == "das" and g != "n":
                    ok = False
                elif a == "eine" and g != "f":
                    ok = False
                elif a == "einen" and g != "m":
                    ok = False
                elif a in ("ein",) and g == "f":
                    ok = False
                elif a == "die" and g != "f" and not plural:
                    ok = False
                elif a == "dem" and g == "f":
                    ok = False
                # "der Frau" (dative/genitive f) is correct German, so "der" +
                # feminine is not judged.
                if not ok and not (i > 0 and toks[i - 1].lower() in ("von", "mit") and a == "der"):
                    errs.append(f"grammar: '{toks[i]} {b}' — {b} is {'masculine' if g == 'm' else 'feminine' if g == 'f' else 'neuter'}")
        # subject pronoun + verb form (both word orders), only taught verbs
        pron_person = {"ich": "ich", "du": "du", "wir": "wir", "ihr": "ihr"}
        for i, t in enumerate(toks):
            p = pron_person.get(t.lower())
            if not p:
                continue
            for j in (i - 1, i + 1):
                # "Mina und ich lernen" — a compound subject takes the plural
                if j == i + 1 and i > 0 and toks[i - 1].lower() in ("und", "oder"):
                    continue
                # "Wo muss ich unterschreiben?" — the finite verb stands before
                # the pronoun; the word after it is an infinitive / participle
                if j == i + 1 and i > 0 and (toks[i - 1].lower() in DE_FINITE_AUX
                                             or toks[i - 1].lower() in self.verb_forms):
                    continue
                if 0 <= j < len(toks):
                    f = toks[j].lower()
                    persons = self.verb_forms.get(f)
                    if persons and p not in persons:
                        # "ihr" is also "her/their"; only judge ich/du/wir
                        if p == "ihr":
                            continue
                        # "wir" + infinitive-identical forms are fine
                        errs.append(f"grammar: '{t}' with verb form '{toks[j]}'")
                        break
        return errs


# --------------------------------------------------------------------------
# rule-based German -> Bangla reading (pronunciation helper check)
# --------------------------------------------------------------------------
_DE_BN = [
    ("tsch", "চ"), ("sch", "শ"), ("chs", "ক্স"), ("tion", "ৎসিওন"), ("ng", "ং"),
    ("nk", "ঙ্ক"), ("pf", "প্ফ"), ("ph", "ফ"), ("qu", "ক্ভ"), ("ck", "ক"), ("tz", "ৎস"),
    ("th", "ট"), ("ch", "খ"), ("ß", "স"), ("ss", "স"), ("ei", "আই"), ("ai", "আই"),
    ("ie", "ী"), ("eu", "অয়"), ("äu", "অয়"), ("au", "আউ"), ("ä", "এ"), ("ö", "ও"),
    ("ü", "উ"), ("a", "আ"), ("e", "এ"), ("i", "ই"), ("o", "ও"), ("u", "উ"), ("y", "ই"),
    ("b", "ব"), ("c", "ক"), ("d", "ড"), ("f", "ফ"), ("g", "গ"), ("h", "হ"), ("j", "য়"),
    ("k", "ক"), ("l", "ল"), ("m", "ম"), ("n", "ন"), ("p", "প"), ("r", "র"), ("s", "স"),
    ("t", "ট"), ("v", "ফ"), ("w", "ভ"), ("x", "ক্স"), ("z", "ৎস"),
]
# consonant classes treated as "the same sound" when comparing skeletons
_BN_EQ = str.maketrans({"য": "জ", "ঝ": "জ", "খ": "শ", "ষ": "শ", "স": "শ", "ভ": "ব",
                        "ঠ": "ট", "ত": "ট", "থ": "ট", "ৎ": "ট", "দ": "ড", "ধ": "ড", "ঢ": "ড",
                        "ঙ": "ং", "ণ": "ন", "ঞ": "ন", "হ": "",
                        "ঘ": "গ", "ছ": "চ", "ফ": "প", "ক": "ক"})
_BN_CONS = re.compile(r"[\u0995-\u09B9\u09CE\u0982]")


def de_reading_bn(text: str) -> str:
    """Rough rule-based Bangla reading of German (initial s+vowel = জ,
    sp/st at word start = শপ/শট, final b/d/g = প/ট/ক, -ig = -ইশ)."""
    out = []
    for w in re.findall(r"[A-Za-zÄÖÜäöüß]+", text or ""):
        lw = w.lower()
        s = []
        i = 0
        while i < len(lw):
            if i == 0 and lw.startswith(("sp", "st")):
                s.append("শ" + ("প" if lw[1] == "p" else "ট"))
                i += 2
                continue
            if i == 0 and lw[0] == "s" and len(lw) > 1 and lw[1] in "aeiouäöü":
                s.append("জ")
                i += 1
                continue
            if lw.endswith("ig") and i == len(lw) - 2:
                s.append("ইশ")
                break
            for k, v in _DE_BN:
                if lw.startswith(k, i):
                    if i == len(lw) - 1 and k in ("b", "d", "g"):
                        v = {"b": "প", "d": "ট", "g": "ক"}[k]
                    s.append(v)
                    i += len(k)
                    break
            else:
                i += 1
        out.append("".join(s))
    return " ".join(out)


def bn_skeleton(s: str) -> str:
    s = unicodedata.normalize("NFD", s or "")
    s = s.replace("\u09AF\u09BC", "").replace("\u09A1\u09BC", "\u09B0").replace("\u09A2\u09BC", "\u09B0")
    s = s.replace("\u09DF", "").replace("\u09DC", "\u09B0").replace("\u09DD", "\u09B0")
    return "".join(_BN_CONS.findall(s)).translate(_BN_EQ)


def pron_similarity(target: str, pron_bn: str) -> float:
    a, b = bn_skeleton(de_reading_bn(target)), bn_skeleton(pron_bn)
    if not a and not b:
        return 1.0
    return difflib.SequenceMatcher(None, a, b).ratio()


LANG_RULES = {
    "de": {
        "spelling": de_spelling,
        "shape": de_sentence_shape,
        "lexicon": DeLexicon,
        "neg": DE_NEG,
        "gloss": DE_GLOSS,
        "function": DE_FUNCTION,
        "forms": de_forms_of,
        "reading_bn": de_reading_bn,
        "pron_min": 0.45,
    },
}


def _quran_plugin():
    """The Quran Shikhi rules (lp_course_quran) — also when this file runs as a script."""
    try:
        from . import lp_course_quran as Q
    except ImportError:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import lp_course_quran as Q  # noqa: E402
    r = Q.rules()
    r["strings"] = Q.course_strings_problems
    return r


LANG_RULES["qur"] = _quran_plugin()


def _english_plugin():
    """English for Bangla speakers (lp_course_en) — also when this file runs as a script."""
    try:
        from . import lp_course_en as E
    except ImportError:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import lp_course_en as E  # noqa: E402
    return E.rules()


LANG_RULES["en"] = _english_plugin()
# IELTS-style preparation (course "iel") is English too: the same English rules
LANG_RULES["iel"] = LANG_RULES["en"]


# --------------------------------------------------------------------------
# meaning consistency (bn <-> en <-> target)
# --------------------------------------------------------------------------
def meaning_checks(lang: str, target: str, bn: str, en: str, where: str):
    errs, flags = [], []
    rules = LANG_RULES.get(lang, {})
    if not bn or not en:
        errs.append(f"{where}: needs both Bangla and English meaning")
        return errs, flags
    if bn_ratio(bn) < 0.35:
        errs.append(f"{where}: Bangla meaning is not in Bangla script")
    if _BN_RE.search(en):
        errs.append(f"{where}: English meaning contains Bangla letters")
    if bn.strip().lower() == en.strip().lower():
        errs.append(f"{where}: Bangla and English meaning are identical")
    # numbers must agree (digits) across the three texts
    td, bd, ed = digits(target), digits(bn), digits(en)
    if td and (sorted(td) != sorted(ed)):
        errs.append(f"{where}: numbers differ between German {td} and English {ed}")
    if td and (sorted(td) != sorted(bd)):
        errs.append(f"{where}: numbers differ between German {td} and Bangla {bd}")
    # question parity
    if target.strip().endswith("?") and "?" not in en:
        errs.append(f"{where}: German is a question but the English meaning is not")
    if target.strip().endswith("?") and "?" not in bn:
        errs.append(f"{where}: German is a question but the Bangla meaning is not")
    # closed glossary (days, months, countries...)
    tl = target.lower()
    for word, (en_w, bn_ws) in (rules.get("gloss") or {}).items():
        if re.search(r"(?<![a-zäöüß])" + re.escape(word) + r"(?![a-zäöüß])", tl):
            if en_w not in en.lower():
                errs.append(f"{where}: '{word}' must be '{en_w}' in the English meaning")
            if not any(b in bn for b in bn_ws):
                errs.append(f"{where}: '{word}' must be '{bn_ws[0]}' in the Bangla meaning")
    # negation (soft — wording can legitimately differ)
    neg = rules.get("neg") or ()
    t_neg = any(re.search(r"(?<![a-zäöüß])" + n + r"(?![a-zäöüß])", tl) for n in neg)
    e_neg = any(re.search(r"(?<![a-z])" + re.escape(n) + r"(?![a-z])", en.lower()) for n in EN_NEG) \
        or "n't" in en.lower()
    b_neg = any(b in bn for b in BN_NEG)
    if t_neg != e_neg:
        flags.append(f"{where}: negation differs between German and English")
    if t_neg and not b_neg:
        flags.append(f"{where}: German has a negation; check the Bangla meaning")
    return errs, flags


# Bangla glossary (same words as app/tool/bn_glossary_gate.py): one word
# for one concept in every learner-facing Bangla text.
BN_GLOSSARY = (("কিভাবে", "কীভাবে"), ("এখনও", "এখনো"), ("কখনও", "কখনো"), ("জরুরী", "জরুরি"),
               ("শ্রেণী", "শ্রেণি"), ("ঘন্টা", "ঘণ্টা"), ("পুনরায়", "আবার"), ("অনুগ্রহ করে", "দয়া করে"),
               ("লিঙ্ক", "লিংক"), ("ডাটা", "ডেটা"), ("ডিলিট", "মুছুন"))


def banned(s: str):
    low = (s or "").lower()
    out = [b for b in _BANNED if b in low]
    if s and _BN_RE.search(s):
        out += [f"Bangla glossary: '{w}' -> '{u}'" for w, u in BN_GLOSSARY if w in s]
    return out


# --------------------------------------------------------------------------
# items, exercises, lessons, units, exams
# --------------------------------------------------------------------------
class Result:
    def __init__(self):
        self.items = {}       # item id -> {"state", "errors", "flags", "level", "unit", "lesson"}
        self.errors = []      # structural errors (not tied to one item)
        self.flags = []
        self.levels = {}      # level -> summary dict

    def item(self, iid, level, unit, lesson):
        return self.items.setdefault(iid, {"state": "ok", "errors": [], "flags": [],
                                           "level": level, "unit": unit, "lesson": lesson})

    def to_dict(self):
        return {"items": self.items, "errors": self.errors, "flags": self.flags,
                "levels": self.levels}


def _all_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _all_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _all_strings(v)


def check_item(lang, item, lex, known_forms, rec):
    rules = LANG_RULES.get(lang, {})
    e, f = rec["errors"], rec["flags"]
    for k in ("id", "type", "target", "pron_bn", "bn", "en", "example"):
        if not item.get(k):
            e.append(f"missing '{k}'")
    if e:
        return
    if item["type"] not in ITEM_TYPES:
        e.append(f"bad type '{item['type']}'")
    pos = item.get("pos") or ("sentence" if item["type"] == "sentence" else "phrase" if item["type"] == "phrase" else "")
    if pos and pos not in POS:
        e.append(f"bad pos '{pos}'")
    tgt = item["target"].strip()
    if not _PRON_OK.match(item["pron_bn"]):
        e.append("pron_bn must be Bangla letters only")
    # spelling + shape
    if rules:
        e.extend(rules["spelling"](tgt))
        e.extend(rules["shape"](tgt, item["type"] == "sentence"))
        e.extend(lex.grammar(tgt))
        if pos == "noun" and item["type"] == "word" and not item.get("no_article"):
            ws = words(tgt)
            if len(ws) < 2 or ws[0].lower() not in DE_ARTICLES:
                e.append("noun must be written with its article (der/die/das)")
            else:
                if item.get("gender") not in ("m", "f", "n"):
                    e.append("noun needs gender m/f/n")
                elif DE_ARTICLES[ws[0].lower()] != item["gender"] and ws[0].lower() != "die":
                    e.append("article does not match gender")
                elif ws[0].lower() == "die" and item["gender"] != "f" and not item.get("plural_only"):
                    e.append("article does not match gender")
                if not ws[-1][:1].isupper():
                    e.append("spelling: German nouns start with a capital letter")
                if "plural" not in item:
                    e.append("noun needs 'plural' (use \"-\" when there is none)")
        if pos == "verb" and item["type"] == "word" and not isinstance(item.get("conj"), dict):
            e.append("verb needs 'conj' {ich, du, er, wir, ihr, sie_pl}")
    em, fm = meaning_checks(lang, tgt, item["bn"], item["en"], "meaning")
    e.extend(em)
    f.extend(fm)
    ex = item["example"]
    if not isinstance(ex, dict) or not all(_txt(ex.get(k)).strip() for k in ("target", "bn", "en")):
        e.append("example needs target, bn and en")
    else:
        et = ex["target"].strip()
        if rules:
            e.extend("example " + x for x in rules["spelling"](et))
            e.extend("example " + x for x in rules["shape"](et, True))
            e.extend("example " + x for x in lex.grammar(et))
        em, fm = meaning_checks(lang, et, ex["bn"], ex["en"], "example")
        e.extend(em)
        f.extend(fm)
        if rules and item["type"] in ("word", "phrase"):
            head = [w.lower() for w in words(tgt) if w.lower() not in DE_ARTICLES]
            ex_words = {w.lower() for w in words(et)}
            forms = rules["forms"](item)
            if head and not (ex_words & (forms - set(DE_ARTICLES))):
                f.append("example does not use the word itself")
        # level vocabulary (soft): every example word taught at this level or before
        # (letter/sound cards illustrate a letter, so they are not judged)
        if rules and item["type"] not in ("letter", "sound"):
            unknown = []
            for w in words(et):
                lw = w.lower()
                if lw in known_forms or lw in rules["function"] or w in rules["function"]:
                    continue
                if lw in DE_NUMBERS or w[:1].isupper() and lw not in known_forms and _is_name(w):
                    continue
                unknown.append(w)
            if unknown:
                f.append("words outside the level list: " + ", ".join(sorted(set(unknown))[:6]))
    # pronunciation helper (soft)
    if rules and item["type"] not in ("letter", "sound"):
        sim = pron_similarity(tgt, item["pron_bn"])
        if sim < rules["pron_min"]:
            f.append(f"Bangla pronunciation far from the rule reading ({sim:.2f}): "
                     f"rule says '{rules['reading_bn'](tgt)}'")
    for s in _all_strings(item):
        b = banned(s)
        if b:
            e.append("text rule: " + "; ".join(b))
            break


_NAMES = set("""Anna Ben Lena Paul Maria Tom Lisa Max Jonas Sara Sarah Mina Rafi Karim Nadia Rahim Rina Tania Tanvir
Sabbir Nusrat Farzana Akter Hossain Islam Ahmed Rahman Chowdhury Müller Schmidt Schneider Fischer Weber Meyer Wagner
Becker Hoffmann Klein Wolf Neumann Braun Zimmermann Krüger Hartmann Lange Werner Köhler Frau Herr Dhaka Berlin München
Hamburg Köln Frankfurt Bonn Leipzig Dresden Stuttgart Bremen Chittagong Sylhet Khulna Rajshahi Bangladesch Deutschland
Österreich Schweiz Indien England Amerika Europa Asien Rhein Bengalisch Deutsch Englisch Arabisch Hindi Urdu Euro Taka
Ayesha Imran Shila Rupa Arif Mehedi Jamal Fatema Sumi Nabil Selim Habib Ruma Liton Kamal Monir Shirin Jasim Polash
Laura Julia Jan Felix Emma Lukas Leon Mia Hannah Elias Noah Sophie Klara Martin Peter Thomas Andrea Petra Sabine Stefan
Michael Daniel Markus Nina Eva Ali Omar Yusuf Sophia Gülay Ahmet Mehmet Ivan Olga Nora Ida Karl Otto Hans Ines""".split())


def _is_name(w):
    return w in _NAMES


def check_exercise(lang, ex, rec, where):
    e = rec["errors"]
    t = ex.get("type")
    if t not in EX_TYPES:
        e.append(f"{where}: bad exercise type '{t}'")
        return
    if ex.get("skill") not in SKILLS:
        e.append(f"{where}: bad skill '{ex.get('skill')}'")
    pb, pe = _bi(ex.get("prompt"))
    if not pb or not pe:
        e.append(f"{where}: prompt needs bn and en")
    xb, xe = _bi(ex.get("explain"))
    if not xb or not xe:
        e.append(f"{where}: explain needs bn and en")
    if t in ("mcq", "listen_mcq"):
        opts = ex.get("options")
        if not isinstance(opts, list) or not (2 <= len(opts) <= 6):
            e.append(f"{where}: 2-6 options")
        elif len({json.dumps(o, ensure_ascii=False) for o in opts}) != len(opts):
            e.append(f"{where}: options must be different")
        elif not isinstance(ex.get("answer"), int) or not (0 <= ex["answer"] < len(opts)):
            e.append(f"{where}: answer must be an option index")
        if t == "listen_mcq" and not _txt(ex.get("tts")).strip():
            e.append(f"{where}: listening question needs 'tts' text")
    elif t == "tf":
        if not isinstance(ex.get("answer"), bool):
            e.append(f"{where}: true/false answer must be true or false")
    elif t == "gap":
        if "___" not in _txt(ex.get("target")):
            e.append(f"{where}: gap sentence needs ___")
        ans = ex.get("answer")
        if not (isinstance(ans, str) and ans.strip()) and not (isinstance(ans, list) and ans):
            e.append(f"{where}: gap answer text")
        else:
            full = _txt(ex.get("target")).replace("___", ans if isinstance(ans, str) else ans[0])
            if lang in LANG_RULES:
                e.extend(f"{where}: " + x for x in LANG_RULES[lang]["spelling"](full))
    elif t == "order":
        ans = ex.get("answer")
        if not isinstance(ans, list) or len(ans) < 3:
            e.append(f"{where}: order answer = list of ≥3 words")
        else:
            full = " ".join(ans)
            if lang in LANG_RULES:
                e.extend(f"{where}: " + x for x in LANG_RULES[lang]["spelling"](full))
    elif t == "type":
        ans = ex.get("answer")
        if not (isinstance(ans, str) and ans.strip()) and not (isinstance(ans, list) and ans):
            e.append(f"{where}: typed answer text")
    for s in _all_strings(ex):
        b = banned(s)
        if b:
            e.append(f"{where}: text rule: " + "; ".join(b))
            break


def _checks_ok(checks):
    if not isinstance(checks, list) or not checks:
        return False
    for c in checks:
        if not isinstance(c, dict) or not isinstance(c.get("any"), list) or not c["any"]:
            return False
        b, e = _bi(c)
        if not b or not e:
            return False
    return True


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def course_files(root):
    """{"course": dict, "levels": {level: {"units": [unit...], "exams": [exam...]}}}"""
    course = load_json(os.path.join(root, "course.json"))
    levels = {}
    for lvl in course.get("levels", []):
        d = os.path.join(root, lvl)
        units, exams = [], []
        if os.path.isdir(d):
            for fn in sorted(os.listdir(d)):
                if not fn.endswith(".json"):
                    continue
                data = load_json(os.path.join(d, fn))
                data["_file"] = f"{lvl}/{fn}"
                if data.get("format") == FORMAT_UNIT:
                    units.append(data)
                elif data.get("format") == FORMAT_EXAM:
                    exams.append(data)
        units.sort(key=lambda u: u.get("unit", 0))
        levels[lvl] = {"units": units, "exams": exams}
    return {"course": course, "levels": levels}


def check_exam(lang, level, exam, res, plan):
    where = exam.get("_file", exam.get("id", "exam"))
    rec = res.item(exam.get("id") or where, level, None, None)
    rec["kind"] = "exam"
    e = rec["errors"]
    tb, te = _bi(exam.get("title"))
    if not tb or not te:
        e.append("exam title bn/en")
    lb, le = _bi(exam.get("label"))
    if "practice" not in le.lower():
        e.append("exam label must say 'practice exam'")
    mods = exam.get("modules") or []
    need = plan.get("exam_modules") or {}
    got = {m.get("id"): m for m in mods}
    for mid, spec in need.items():
        m = got.get(mid)
        if not m:
            e.append(f"exam module '{mid}' missing")
            continue
        parts = m.get("parts") or []
        if len(parts) < spec.get("parts", 1):
            e.append(f"module {mid}: needs {spec.get('parts')} parts")
        nq = 0
        spell = LANG_RULES.get(lang, {}).get("spelling")
        for p in parts:
            txt = p.get("text") or {}
            if txt and spell:
                if not all(_txt(txt.get(k)).strip() for k in ("target", "bn", "en")):
                    e.append(f"{mid}/{p.get('id')}: text needs target/bn/en")
                else:
                    e.extend(f"{mid}/{p.get('id')}: text {x}" for x in spell(txt["target"].replace("\n", " ")))
            for q in p.get("questions") or []:
                if m.get("skill") == "listening" and not _txt(q.get("tts")).strip():
                    e.append(f"{mid}/{q.get('id')}: listening question needs 'tts'")
                if spell and _txt(q.get("tts")):
                    e.extend(f"{mid}/{q.get('id')}: tts {x}" for x in spell(q["tts"].replace("\n", " ")))
            if m.get("skill") in ("writing", "speaking") and not p.get("questions"):
                mo = p.get("model") or {}
                if not all(_txt(mo.get(k)).strip() for k in ("target", "bn", "en")):
                    e.append(f"{mid}/{p.get('id')}: model answer target/bn/en")
            pb, pe = _bi(p.get("instructions"))
            if not pb or not pe:
                e.append(f"{mid}/{p.get('id')}: instructions bn/en")
            for q in p.get("questions") or []:
                nq += 1
                check_exercise(lang, q, rec, f"{mid}/{q.get('id')}")
            if m.get("skill") in ("writing", "speaking") and not p.get("questions"):
                tb2, te2 = _bi(p.get("task"))
                if not tb2 or not te2:
                    e.append(f"{mid}/{p.get('id')}: task bn/en")
                if not _checks_ok(p.get("checks")):
                    e.append(f"{mid}/{p.get('id')}: checks [{{any, bn, en}}] needed for scoring")
        if nq < spec.get("questions", 0):
            e.append(f"module {mid}: needs ≥{spec['questions']} questions (has {nq})")
        if not isinstance(m.get("minutes"), int) or m["minutes"] <= 0:
            e.append(f"module {mid}: minutes")
    ids = [q.get("id") for m in mods for p in m.get("parts") or [] for q in p.get("questions") or []]
    ids += [p.get("id") for m in mods for p in m.get("parts") or [] if not p.get("questions")]
    if len(ids) != len(set(ids)):
        e.append("exam ids must be unique")
    if e:
        rec["state"] = "fail"


# Right-answer position balance (soft): with no option shuffling in the
# engine, a level whose right answer sits in one position too often can be
# passed by guessing that position. Lesson exercises, unit tests and exams
# of a level are counted together.
ANSWER_SKEW_MAX = 0.45
ANSWER_SKEW_MIN_QUESTIONS = 20


def _mc_questions(obj):
    if isinstance(obj, dict):
        if obj.get("type") in ("mcq", "listen_mcq") and isinstance(obj.get("answer"), int):
            yield obj
        for v in obj.values():
            yield from _mc_questions(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _mc_questions(v)


def answer_skew(docs):
    """-> (position, share, n) when one option position holds more than
    ANSWER_SKEW_MAX of the right answers, else None."""
    count = {}
    for q in _mc_questions(docs):
        count[q["answer"]] = count.get(q["answer"], 0) + 1
    n = sum(count.values())
    if n < ANSWER_SKEW_MIN_QUESTIONS:
        return None
    pos, top = max(count.items(), key=lambda kv: kv[1])
    share = top / n
    return (pos, round(share, 3), n) if share > ANSWER_SKEW_MAX else None


def check_course(root):
    files = course_files(root)
    course = files["course"]
    res = Result()
    lang = course.get("lang")
    if course.get("format") != FORMAT_COURSE:
        res.errors.append("course.json: format must be " + FORMAT_COURSE)
    if course.get("scale") not in SCALES:
        res.errors.append("course.json: unknown scale")
    if course.get("script") not in SCRIPTS:
        res.errors.append("course.json: unknown script")
    for k in ("stt_locale", "tts_locale"):
        if not re.match(r"^[a-z]{2}-[A-Z]{2}$", _txt(course.get(k))):
            res.errors.append(f"course.json: {k} like de-DE")
    plans = course.get("plan") or {}
    lex = (LANG_RULES.get(lang, {}).get("lexicon") or DeLexicon)()
    known = set()
    # a course that builds on another one (course.json "builds_on": "en") knows that
    # course's words: its examples may use them, and its grammar rules know its nouns/verbs
    base = course.get("builds_on")
    if base and re.match(r"^[a-z]{2,3}$", str(base)) and base != lang:
        broot = os.path.join(os.path.dirname(os.path.abspath(root)), base)
        if os.path.isfile(os.path.join(broot, "course.json")):
            bfiles = course_files(broot)
            for blv in bfiles["levels"].values():
                for u in blv["units"]:
                    for les in u.get("lessons") or []:
                        for it in les.get("items") or []:
                            lex.add(it)
                            if lang in LANG_RULES:
                                known |= LANG_RULES[lang]["forms"](it)
        else:
            res.errors.append(f"course.json: builds_on course '{base}' not found")
    seen_ids = set()
    seen_targets = {}
    for lvl in course.get("levels", []):
        plan = plans.get(lvl) or {}
        units = files["levels"][lvl]["units"]
        exams = files["levels"][lvl]["exams"]
        summ = {"units_planned": plan.get("units", 0), "units": len(units), "lessons": 0,
                "items": 0, "fail": 0, "flag": 0, "ok": 0, "tests": 0, "exams": len(exams),
                "exercises": 0, "complete": False, "errors": []}
        # pass 1: lexicon + known forms for the level (earlier levels kept)
        for u in units:
            for les in u.get("lessons") or []:
                for it in les.get("items") or []:
                    lex.add(it)
                    if lang in LANG_RULES:
                        known |= LANG_RULES[lang]["forms"](it)
        # pass 2: checks
        for u in units:
            uid = u.get("id", u.get("_file"))
            kinds = set()
            if u.get("level") != lvl or u.get("lang") != lang:
                summ["errors"].append(f"{uid}: lang/level mismatch")
            ub, ue = _bi(u.get("title"))
            if not ub or not ue:
                summ["errors"].append(f"{uid}: title bn/en")
            for les in u.get("lessons") or []:
                summ["lessons"] += 1
                lid = les.get("id")
                kind = les.get("kind")
                kinds.add(kind)
                if kind not in LESSON_KINDS:
                    summ["errors"].append(f"{lid}: bad kind {kind}")
                if lid in seen_ids:
                    summ["errors"].append(f"duplicate id {lid}")
                seen_ids.add(lid)
                lb, le = _bi(les.get("title"))
                if not lb or not le:
                    summ["errors"].append(f"{lid}: title bn/en")
                if kind == "grammar":
                    gb, ge = _bi(les.get("explain"))
                    if len(gb) < 60 or len(ge) < 40:
                        summ["errors"].append(f"{lid}: grammar needs a real Bangla + English explanation")
                if kind == "reading":
                    t = les.get("text") or {}
                    if not all(_txt(t.get(k)).strip() for k in ("target", "bn", "en")):
                        summ["errors"].append(f"{lid}: reading text target/bn/en")
                    elif lang in LANG_RULES:
                        for x in LANG_RULES[lang]["spelling"](t["target"]):
                            summ["errors"].append(f"{lid}: text {x}")
                if kind == "listening":
                    sc = les.get("script") or []
                    if len(sc) < 3 or not all(_txt(x.get("text")) and _txt(x.get("bn")) and _txt(x.get("en")) for x in sc):
                        summ["errors"].append(f"{lid}: listening script needs ≥3 lines with text/bn/en")
                    elif lang in LANG_RULES:
                        for x in sc:
                            for er in LANG_RULES[lang]["spelling"](x["text"]):
                                summ["errors"].append(f"{lid}: script {er}")
                if kind in ("writing", "speaking"):
                    tb, te = _bi(les.get("task"))
                    if not tb or not te:
                        summ["errors"].append(f"{lid}: task bn/en")
                    if not _checks_ok(les.get("checks")):
                        summ["errors"].append(f"{lid}: checks [{{any, bn, en}}]")
                    m = les.get("model") or {}
                    if not all(_txt(m.get(k)).strip() for k in ("target", "bn", "en")):
                        summ["errors"].append(f"{lid}: model answer target/bn/en")
                items = les.get("items") or []
                if not items:
                    summ["errors"].append(f"{lid}: no items")
                for it in items:
                    iid = it.get("id") or f"{lid}?"
                    rec = res.item(iid, lvl, uid, lid)
                    if iid in seen_ids:
                        rec["errors"].append("duplicate id")
                    seen_ids.add(iid)
                    (LANG_RULES.get(lang, {}).get("check_item") or check_item)(lang, it, lex, known, rec)
                    key = (it.get("type"), _txt(it.get("target")).strip().lower())
                    if key in seen_targets and it.get("type") in ("word", "phrase", "sentence"):
                        rec["flags"].append(f"same target already taught in {seen_targets[key]}")
                    else:
                        seen_targets[key] = iid
                    rec["state"] = "fail" if rec["errors"] else "flag" if rec["flags"] else "ok"
                    summ["items"] += 1
                    summ[rec["state"]] += 1
                for ex in les.get("exercises") or []:
                    summ["exercises"] += 1
                    rec = res.item(ex.get("id") or f"{lid}-ex?", lvl, uid, lid)
                    rec["kind"] = "exercise"
                    check_exercise(lang, ex, rec, ex.get("id") or lid)
                    if rec["errors"]:
                        rec["state"] = "fail"
                        summ["errors"].append(f"{ex.get('id')}: " + "; ".join(rec["errors"][:2]))
            missing = [k for k in (plan.get("required_kinds") or REQUIRED_KINDS) if k not in kinds]
            if missing:
                summ["errors"].append(f"{uid}: missing lesson kinds {missing}")
            test = u.get("test") or {}
            qs = test.get("questions") or []
            if len(qs) < plan.get("test_questions", 12):
                summ["errors"].append(f"{uid}: unit test needs ≥{plan.get('test_questions', 12)} questions")
            if len({q.get("skill") for q in qs}) < 3:
                summ["errors"].append(f"{uid}: unit test must cover ≥3 skills")
            for q in qs:
                rec = res.item(q.get("id") or f"{uid}-t?", lvl, uid, "test")
                rec["kind"] = "test"
                check_exercise(lang, q, rec, q.get("id") or uid)
                if q.get("id") in seen_ids:
                    rec["errors"].append("duplicate id")
                seen_ids.add(q.get("id"))
                if rec["errors"]:
                    rec["state"] = "fail"
                    summ["errors"].append(f"{q.get('id')}: " + "; ".join(rec["errors"][:2]))
            if qs:
                summ["tests"] += 1
        strings = LANG_RULES.get(lang, {}).get("strings")
        if strings:
            for doc in list(units) + list(exams):
                summ["errors"].extend(strings(doc, doc.get("_file") or doc.get("id") or "file"))
        for ex in exams:
            check_exam(lang, lvl, ex, res, plan)
            r = res.items.get(ex.get("id") or ex.get("_file"))
            if r and r["errors"]:
                summ["errors"].extend(f"{ex.get('id')}: {x}" for x in r["errors"][:20])
        skew = answer_skew(list(units) + list(exams))
        summ["warnings"] = []
        if skew:
            msg = (f"{lvl}: right answer in option position {skew[0] + 1} for {skew[1]:.0%} of "
                   f"{skew[2]} multiple-choice questions (max {ANSWER_SKEW_MAX:.0%})")
            summ["warnings"].append(msg)
            res.flags.append(msg)
        if plan.get("letters") and units and "letters" not in {l.get("kind") for l in units[0].get("lessons") or []}:
            summ["errors"].append("first unit needs a letters/sounds lesson")
        summ["complete"] = bool(
            plan.get("units") and summ["units"] >= plan["units"] and summ["tests"] >= plan["units"]
            and summ["exams"] >= 1 and summ["fail"] == 0 and not summ["errors"] and summ["items"] > 0)
        res.levels[lvl] = summ
    return course, res


def main(argv):
    root = argv[1] if len(argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "data", "courses", "de")
    verbose = "-v" in argv
    course, res = check_course(root)
    for e in res.errors:
        print("COURSE ERROR:", e)
    for lvl, s in res.levels.items():
        if not s["units"]:
            continue
        print(f"{lvl}: units {s['units']}/{s['units_planned']} lessons {s['lessons']} items {s['items']} "
              f"ok {s['ok']} flag {s['flag']} fail {s['fail']} tests {s['tests']} exams {s['exams']} "
              f"complete={s['complete']}")
        for e in s["errors"][:80]:
            print("  ERROR", e)
        for w in s.get("warnings") or []:
            print("  WARNING", w)
    bad = 0
    for iid, r in res.items.items():
        if r["errors"]:
            bad += 1
            print("FAIL", iid, "|", "; ".join(r["errors"]))
        elif verbose and r["flags"]:
            print("flag", iid, "|", "; ".join(r["flags"]))
    return 1 if bad or res.errors or any(s["errors"] for s in res.levels.values()) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

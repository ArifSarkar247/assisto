"""English course rules for the teaching engine (``LANG_RULES["en"]``).

Pure Python (no Django import), loaded by ``lp_course_check`` for the course
``backend/core/data/courses/en/`` (English for Bangla speakers). Same hard /
soft split as German:

* HARD (item fails, level never goes live): characters, a list of learner
  misspellings, lower-case "i" and lower-case day/month/language names,
  sentence shape, a/an before a vowel or consonant sound, pronoun + be
  (I am / he is / they are), he/she/it + a taught verb without -s (and
  I/you/we/they + the -s form), a/an or a number above one with the wrong
  noun form, "there is" + plural / "there are" + a, the English meaning must
  explain the item (not repeat it), the full Bangla glossary.
* SOFT (flag for human review): example words outside the level list, the
  Bangla pronunciation far from a rule-based reading, negation wording.

All word lists are Assisto's own.
"""
from __future__ import annotations

import re

# --------------------------------------------------------------------- lp_course_check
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


# --------------------------------------------------------------------- word lists
EN_CHARS = re.compile(r"^[A-Za-z0-9\s.,!?;:'’\"“”()\-–—/…%+&·↔=৳@_#*]+$")
# Learner misspellings (wrong -> right). Whole words only.
EN_MISSPELL = {
    "recieve": "receive", "beleive": "believe", "goverment": "government", "wich": "which",
    "becouse": "because", "becaus": "because", "bcoz": "because", "freind": "friend",
    "tommorow": "tomorrow", "tomorow": "tomorrow", "tommorrow": "tomorrow", "untill": "until",
    "adress": "address", "beautyful": "beautiful", "wensday": "Wednesday", "wednesay": "Wednesday",
    "febuary": "February", "thanx": "thanks", "thnx": "thanks", "pls": "please", "plz": "please",
    "ur": "your", "im": "I'm", "dont": "don't", "doesnt": "doesn't", "didnt": "didn't",
    "isnt": "isn't", "arent": "aren't", "wont": "won't", "whats": "what's", "thats": "that's",
    "gud": "good", "nite": "night", "hav": "have", "wat": "what", "becuase": "because",
    "studing": "studying", "comming": "coming", "writting": "writing", "begining": "beginning",
    "familly": "family", "hospitel": "hospital", "mony": "money", "brekfast": "breakfast",
    "vegitable": "vegetable", "vegitables": "vegetables", "docter": "doctor", "techer": "teacher",
    "shoping": "shopping", "sumthing": "something", "definately": "definitely", "seperate": "separate",
    "occured": "occurred", "accomodation": "accommodation", "colleage": "colleague",
    "carefull": "careful", "helpfull": "helpful", "wonderfull": "wonderful", "realy": "really",
    "allways": "always", "alot": "a lot", "everyday": None, "cannot": None,
}
# Proper words that must start with a capital letter in English
# ("may" and "march" are also ordinary words, so they are not judged).
EN_CAPITAL = set("""monday tuesday wednesday thursday friday saturday sunday january february april june july
august september october november december english bangla bengali bangladesh bangladeshi dhaka chattogram
chittagong sylhet khulna rajshahi barishal rangpur mymensingh india indian london eid ramadan""".split())
EN_ARTICLES = ("a", "an", "the")
VOWEL_LETTERS = "aeiou"
# Spelling starts with a vowel letter but the sound is a consonant (takes "a").
A_BEFORE_VOWEL_LETTER = ("uni", "use", "usu", "uti", "euro", "one", "once", "uber", "ufo", "ubiquit", "urin")
# Spelling starts with a consonant letter but the sound is a vowel (takes "an").
AN_BEFORE_CONSONANT = ("hour", "honest", "honour", "honor", "heir")
AN_BEFORE_ACRONYM = ("mba", "sms", "nid", "fm", "mri", "x-ray", "mp", "ssc", "hsc", "f", "h", "l", "m", "n", "s", "x")
BE_BAD = {("i", "is"), ("i", "are"), ("he", "are"), ("he", "am"), ("she", "are"), ("she", "am"),
          ("it", "are"), ("it", "am"), ("we", "is"), ("we", "am"), ("they", "is"), ("they", "am"),
          ("you", "is"), ("you", "am"),
          ("am", "he"), ("am", "she"), ("am", "they"), ("am", "we"), ("am", "you"),
          ("are", "i"), ("are", "he"), ("are", "she"), ("are", "it"), ("is", "i"), ("is", "we"), ("is", "they")}
AUX_BEFORE_SUBJECT = set("""do does did don't doesn't didn't can could will would shall should must may might
can't couldn't won't wouldn't shouldn't let to""".split())
FREQ_ADV = set("always usually often sometimes never also really rarely still normally only just".split())
EN_NUMBERS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100,
    "thousand": 1000, "lakh": 100000, "crore": 10000000, "million": 1000000,
}
# Negation in the English target (inserted into a regex as-is).
EN_NEG_RX = ("not", "[a-z]*n't", "no", "never", "nothing", "nobody", "none", "cannot", "neither")
EN_GLOSS = {
    "monday": ("monday", ["সোমবার"]), "tuesday": ("tuesday", ["মঙ্গলবার"]),
    "wednesday": ("wednesday", ["বুধবার"]), "thursday": ("thursday", ["বৃহস্পতিবার"]),
    "friday": ("friday", ["শুক্রবার"]), "saturday": ("saturday", ["শনিবার"]),
    "sunday": ("sunday", ["রবিবার", "রোববার"]),
    "january": ("january", ["জানুয়ারি", "জানুয়ারি"]), "february": ("february", ["ফেব্রুয়ারি", "ফেব্রুয়ারি"]),
    "april": ("april", ["এপ্রিল"]), "june": ("june", ["জুন"]), "july": ("july", ["জুলাই"]),
    "august": ("august", ["আগস্ট"]), "september": ("september", ["সেপ্টেম্বর"]),
    "october": ("october", ["অক্টোবর"]), "november": ("november", ["নভেম্বর"]),
    "december": ("december", ["ডিসেম্বর"]),
    "bangladesh": ("bangladesh", ["বাংলাদেশ"]), "dhaka": ("dhaka", ["ঢাকা"]),
    "india": ("india", ["ভারত"]), "taka": ("taka", ["টাকা", "৳"]),
}
# Function words allowed at every level. Our own list.
EN_FUNCTION = set("""
a an the this that these those some any no every each all both other another
i you he she it we they me him her us them my your his its our their mine yours hers ours theirs myself
and or but so because if when then than also too very not n't only just again here there now today
in on at to from of for with by about into out up down over under after before near next behind between
opposite around through without across along past
am is are was were be been being isn't aren't wasn't weren't i'm you're he's she's it's we're they're
have has had haven't hasn't i've you've we've they've do does did don't doesn't didn't
can can't cannot could will won't would shall should must may might let's
what where when who whom whose which why how
yes no please thank thanks ok okay sorry hello hi bye goodbye
there's here's that's what's where's who's how's let
one first many much more most few little lot lots
""".split())

NAMES = set("""Rafi Mina Karim Nadia Rahim Rina Tania Tanvir Sabbir Nusrat Farzana Akter Hossain Islam Ahmed Rahman
Chowdhury Ayesha Imran Shila Rupa Arif Mehedi Jamal Fatema Sumi Nabil Selim Habib Ruma Liton Kamal Monir Shirin
Jasim Polash Rashed Lipi Mitu Rubel Sohel Mukta Shahin Babul Joya Rakib Anika Tasnim Sakib Faruk Rumana Parvin
Begum Khan Sarkar Das Roy Paul Sarah Tom Anna John David Emma Lisa Ben Maria Peter
Mr Mrs Ms Dr Miss Sir Madam
Dhaka Chattogram Chittagong Sylhet Khulna Rajshahi Barishal Rangpur Mymensingh Cumilla Comilla Gazipur Narayanganj
Bogura Jashore Cox's Bazar Gulshan Dhanmondi Mirpur Uttara Banani Motijheel Farmgate Shahbagh Mohakhali Bashundhara
Karwan Kawran Sadarghat Kamalapur Gabtoli Sayedabad Badda Malibagh Mohammadpur Tejgaon Agargaon Paltan Lalbagh
Shyamoli Kalabagan Elephant Road New Market Jatrabari Savar Tongi Ashulia Keraniganj
Bangladesh Bangladeshi Bangla Bengali English India Indian London Asia Padma Jamuna Meghna Buriganga
Eid Ramadan Pohela Boishakh Durga Puja Christmas Victory Independence Language Martyrs
bKash Nagad Rocket Metro Rail
NID SSC HSC ID CNG ATM SIM PIN TV AC OK BRTC DU BUET GPA SMS USB Wi-Fi PM AM Tk kg km
""".split())
ACRONYM = re.compile(r"^[A-Z]{2,5}s?$")

# Full Bangla glossary (owner_actions/BANGLA_GLOSSARY_BN.md = app/tool/bn_glossary_gate.py).
_B = "ঀ-৿"
_NB = r"(?<![" + _B + r"])"
BN_GLOSSARY_FULL = [(re.compile(p), u) for p, u in (
    (r"কিভাবে", "কীভাবে"), (r"এখনও", "এখনো"), (r"কখনও", "কখনো"), (r"জরুরী", "জরুরি"),
    (r"ইমার্জেন্সি", "জরুরি"), (r"শ্রেণী", "শ্রেণি"), (r"ঘন্টা", "ঘণ্টা"), (r"লিঙ্ক", "লিংক"),
    (r"সিংক", "সিঙ্ক"), (r"ডাটা", "ডেটা"), (r"লগ ইন", "লগইন"), (r"পুনরায়", "আবার"),
    (r"অনুগ্রহ করে", "দয়া করে"), (r"নির্বাচন করুন", "বেছে নিন"), (r"বিজ্ঞপ্তি", "নোটিফিকেশন"),
    (r"ডিলিট", "মুছুন / মুছে ফেলা"), (r"মেম্বার", "সদস্য"), (r"কাস্টমার(?! কেয়ার)", "গ্রাহক"),
    (r"মাই সার্কেল|My Circle", "আমার সার্কেল"), (r"সেফ জার্নি|Safe Journey", "নিরাপদ যাত্রা"),
    (_NB + r"এআই", "AI"), (_NB + r"এসওএস", "SOS"), (_NB + r"কিউআর", "QR"), (_NB + r"ওটিপি", "OTP"),
    (_NB + r"এসএমএস", "SMS"), (_NB + r"জিপিএস", "GPS"), (_NB + r"পিডিএফ", "PDF"),
    (r"Wi-Fi|ওয়াইফাই", "ওয়াই-ফাই"), (r"অ্যাসিস্টো", "Assisto"),
    (r"(?<![A-Za-z])Premium(?![A-Za-z]| Pro)", "প্রিমিয়াম"),
    (r"(?<![A-Za-z])(bKash|Nagad)(?![A-Za-z])", "বিকাশ / নগদ (বাংলা লেখায়)"),
    (r"ক্রেডিটস", "ক্রেডিট"), (r"সাবস্ক্রিপসন", "সাবস্ক্রিপশন"), (r"লেজার", "খাতা"),
    (r"সাপ্লায়ার", "সরবরাহকারী"), (r"ফ্যামিলি(?! কেয়ার)", "পরিবার"), (r"জার্নি", "যাত্রা"),
    (r"[" + _B + r"]\s*\.\.\.", "…"),
)]
_BN_RE = re.compile("[" + _B + "]")


# --------------------------------------------------------------------- tokens
def tokens(text):
    return re.findall(r"[A-Za-z]+(?:['’][A-Za-z]+)*(?:-[A-Za-z]+)*|\d+|[.,!?;:·/↔—–=()]", text or "")


def _norm(t):
    return t.lower().replace("’", "'")


# --------------------------------------------------------------------- spelling + shape
def en_spelling(text: str):
    errs = []
    low = " " + _norm(text) + " "
    for bad, good in EN_MISSPELL.items():
        if good is None:
            continue
        if re.search(r"(?<![a-z'])" + re.escape(bad) + r"(?![a-z'])", low):
            errs.append(f"spelling: '{bad}' -> '{good}'")
    if not EN_CHARS.match(text):
        bad = sorted({c for c in text if not EN_CHARS.match(c)})
        errs.append("spelling: characters not used in English: " + "".join(bad))
    if "  " in text.replace("\n", " "):
        errs.append("spelling: double space")
    if re.search(r"[ \t][,.!?;:](?![.\d])", text):
        errs.append("spelling: space before punctuation")
    for t in tokens(text):
        n = _norm(t)
        if n == "i" and t == "i":
            errs.append("spelling: the word 'I' is always a capital letter")
        elif n.startswith("i'") and t[0] == "i" and n in ("i'm", "i've", "i'll", "i'd"):
            errs.append("spelling: 'I' is always a capital letter (" + t + ")")
        elif n in EN_CAPITAL and t[0].islower():
            errs.append(f"spelling: '{t}' starts with a capital letter in English")
    return sorted(set(errs), key=errs.index)


QWORDS = ("what", "where", "when", "who", "whose", "which", "why", "how")


def en_sentence_shape(text: str, is_sentence: bool):
    errs = []
    t = text.strip()
    if not is_sentence or not t:
        return errs
    first = t.lstrip("\"'“(–- ")[:1]
    if first and first.isalpha() and not first.isupper():
        errs.append("spelling: sentence must start with a capital letter")
    if t[-1] not in ".!?…\"“”)":
        errs.append("grammar: sentence must end with . ! or ?")
    lw = _norm(t)
    for q in QWORDS:
        if re.match(r"^[\"“]?" + q + r"\b", lw):
            # "How nice!" / "What a day!" are exclamations; "When I ..., I ..." is a statement
            if "," not in t and t[-1] not in "?!" and not re.match(r"^(what a|how [a-z]+!)", lw):
                errs.append("grammar: a wh-question must end with '?'")
            break
    return errs


# --------------------------------------------------------------------- grammar
def _num_value(tok):
    n = _norm(tok)
    if n.isdigit():
        return int(n)
    if n in EN_NUMBERS:
        return EN_NUMBERS[n]
    if "-" in n and all(p in EN_NUMBERS for p in n.split("-")):
        return sum(EN_NUMBERS[p] for p in n.split("-"))
    return None


class EnLexicon:
    """Nouns (singular <-> plural) and verbs (base / -s / past) collected from
    the course's own items, so the grammar checks only judge words the course
    teaches and never guess."""

    def __init__(self):
        self.noun_plural = {}     # "book" -> "books"
        self.plural_noun = {}     # "books" -> "book"
        self.verb_s3 = {}         # "work" -> "works"
        self.s3_verb = {}         # "works" -> "work"
        self.verb_past = {}       # "work" -> "worked"

    def add(self, item):
        pos = item.get("pos")
        tgt = (item.get("target") or "").strip()
        if item.get("type") != "word" or not re.match(r"^[A-Za-z]+$", tgt):
            return
        w = tgt.lower()
        if pos == "noun":
            pl = (item.get("plural") or "").strip().lower()
            if pl and pl != "-" and pl != w and re.match(r"^[a-z]+$", pl):
                self.noun_plural[w] = pl
                self.plural_noun[pl] = w
        elif pos == "verb":
            conj = item.get("conj") or {}
            if isinstance(conj, dict):
                s3 = (conj.get("s3") or "").lower()
                past = (conj.get("past") or "").lower()
                if s3 and s3 != w:
                    self.verb_s3[w] = s3
                    self.s3_verb[s3] = w
                if past:
                    self.verb_past[w] = past

    def grammar(self, text: str):
        errs = []
        toks = tokens(text)
        low = [_norm(t) for t in toks]
        n = len(toks)
        for i in range(n - 1):
            a, b = low[i], low[i + 1]
            if not re.match(r"^[a-z0-9]", b):
                continue
            # a / an
            if a in ("a", "an") and re.match(r"^[a-z]", b):
                # "A as in apple", "vitamin A" — a letter name, not the article
                if toks[i] == "A" and (i + 1 < n and low[i + 1] in ("as", "is", "and", "or")):
                    pass
                elif a == "a" and b[0] in VOWEL_LETTERS and not b.startswith(A_BEFORE_VOWEL_LETTER):
                    errs.append(f"grammar: '{toks[i]} {toks[i + 1]}' — use 'an' before a vowel sound")
                elif a == "a" and (b.startswith(AN_BEFORE_CONSONANT) or (b in AN_BEFORE_ACRONYM and toks[i + 1].isupper())):
                    errs.append(f"grammar: '{toks[i]} {toks[i + 1]}' — use 'an' before a vowel sound")
                elif a == "an" and b[0] not in VOWEL_LETTERS and not b.startswith(AN_BEFORE_CONSONANT) \
                        and not (b in AN_BEFORE_ACRONYM and toks[i + 1].isupper()):
                    errs.append(f"grammar: '{toks[i]} {toks[i + 1]}' — use 'a' before a consonant sound")
                elif b.startswith(A_BEFORE_VOWEL_LETTER) and a == "an":
                    errs.append(f"grammar: '{toks[i]} {toks[i + 1]}' — say 'a' (the word starts with a 'y' sound)")
                # a / an + plural noun
                if b in self.plural_noun:
                    errs.append(f"grammar: '{toks[i]} {toks[i + 1]}' — a/an goes with one thing (singular)")
            # pronoun + be
            if (a, b) in BE_BAD and not (i > 0 and low[i - 1] in ("and", "or")):
                errs.append(f"grammar: '{toks[i]} {toks[i + 1]}' — wrong form of be (I am, he/she/it is, we/you/they are)")
            # number + noun form
            v = _num_value(toks[i])
            if v is not None and not (i > 0 and low[i - 1] in ("number", "no", "page", "room", "bus", "gate",
                                                               "platform", "flat", "road", "house", "level", "unit",
                                                               "class", "grade", "sector", "block", "seat")):
                if v == 1 and b in self.plural_noun and not (i + 2 < n and low[i + 2] == "of"):
                    errs.append(f"grammar: '{toks[i]} {toks[i + 1]}' — one goes with the singular")
                if v > 1 and b in self.noun_plural and not (i + 2 < n and low[i + 2].startswith("-")):
                    errs.append(f"grammar: '{toks[i]} {toks[i + 1]}' — more than one needs the plural ({self.noun_plural[b]})")
            # there is / there are
            if a == "there" and i + 2 < n:
                c = low[i + 2]
                if b in ("is", "'s") and (_num_value(toks[i + 2]) or 0) > 1:
                    errs.append(f"grammar: 'there is {toks[i + 2]}' — use 'there are' for more than one")
                if b == "are" and c in ("a", "an", "one"):
                    errs.append(f"grammar: 'there are {toks[i + 2]}' — use 'there is' for one thing")
        # subject + present simple verb form
        for i, p in enumerate(low):
            if p not in ("i", "you", "we", "they", "he", "she", "it"):
                continue
            if i > 0 and (low[i - 1] in AUX_BEFORE_SUBJECT or low[i - 1] in ("and", "or")):
                continue
            j = i + 1
            if j < n and low[j] in FREQ_ADV:
                j += 1
            if j >= n:
                continue
            f = low[j]
            if p in ("he", "she", "it"):
                past = self.verb_past.get(f)
                if f in self.verb_s3 and past != f:
                    errs.append(f"grammar: '{toks[i]} {toks[j]}' — he/she/it needs -s ({self.verb_s3[f]})")
            else:
                if f in self.s3_verb and self.s3_verb[f] != f:
                    # "you" + plural noun ("you guys") is not a verb; nouns with the same spelling are rare here
                    errs.append(f"grammar: '{toks[i]} {toks[j]}' — no -s after {toks[i]} ({self.s3_verb[f]})")
        return list(dict.fromkeys(errs))


# --------------------------------------------------------------------- forms (level list)
def _regular(base):
    b = base.lower()
    out = {b}
    if re.search(r"(s|x|z|ch|sh|o)$", b):
        out.add(b + "es")
    elif re.search(r"[^aeiou]y$", b):
        out.add(b[:-1] + "ies")
    else:
        out.add(b + "s")
    return out


def en_forms_of(item):
    out = set()
    tgt = item.get("target") or ""
    for t in tokens(tgt):
        if re.match(r"^[A-Za-z]", t):
            out.add(_norm(t))
    conj = item.get("conj")
    if isinstance(conj, dict):
        for f in conj.values():
            for t in tokens(f if isinstance(f, str) else ""):
                out.add(_norm(t))
    for f in item.get("forms") or []:
        for t in tokens(f if isinstance(f, str) else ""):
            out.add(_norm(t))
    pl = item.get("plural")
    if isinstance(pl, str) and pl != "-":
        for t in tokens(pl):
            out.add(_norm(t))
    pos = item.get("pos")
    words_ = [_norm(t) for t in tokens(tgt) if re.match(r"^[A-Za-z]", t)]
    head = words_[-1] if words_ else ""
    if not head:
        return out
    if pos == "noun":
        out |= _regular(head)
        out.add(head + "'s")
    elif pos == "verb":
        for w in words_:
            out |= _regular(w)
            stem = w[:-1] if w.endswith("e") else w
            out.update({stem + "ing", stem + "ed", w + "d", w + "ing", w + "ed"})
            if re.search(r"[^aeiou]y$", w):
                out.add(w[:-1] + "ied")
    elif pos == "adj":
        stem = head[:-1] if head.endswith("e") else head
        out.update({head + "er", head + "est", stem + "er", stem + "est", head + "ly"})
        if head.endswith("y"):
            out.update({head[:-1] + "ier", head[:-1] + "iest", head[:-1] + "ily"})
    return out


# --------------------------------------------------------------------- rule-based Bangla reading
_VOICED_TH = set("the this that these those they them their theirs there then than with mother father brother "
                 "other another weather together clothes though bathe".split())
_Z_WORDS = set("is his was has does as hers ours yours theirs please these those".split())
_EN_BN = [
    ("tion", "শন"), ("sion", "শন"), ("tch", "চ"), ("dge", "জ"), ("igh", "আই"), ("ght", "ট"),
    ("ph", "ফ"), ("sh", "শ"), ("ch", "চ"), ("ck", "ক"), ("ng", "ং"), ("nk", "ঙ্ক"), ("qu", "কোয়"),
    ("wh", "ও"), ("kn", "ন"), ("wr", "র"), ("gh", ""), ("ee", "ই"), ("ea", "ই"), ("oo", "উ"),
    ("ou", "আউ"), ("ow", "আউ"), ("ai", "এই"), ("ay", "এ"), ("oa", "ও"), ("oi", "অয়"), ("oy", "অয়"),
    ("a", "আ"), ("e", "এ"), ("i", "ই"), ("o", "ও"), ("u", "আ"), ("y", "ই"),
    ("b", "ব"), ("c", "ক"), ("d", "ড"), ("f", "ফ"), ("g", "গ"), ("h", "হ"), ("j", "জ"), ("k", "ক"),
    ("l", "ল"), ("m", "ম"), ("n", "ন"), ("p", "প"), ("r", "র"), ("s", "স"), ("t", "ট"), ("v", "ভ"),
    ("w", "ও"), ("x", "ক্স"), ("z", "জ"),
]


def en_reading_bn(text: str) -> str:
    """Rough rule-based Bangla reading of English — only used to compare
    consonant skeletons with the written ``pron_bn`` (a soft flag)."""
    out = []
    for w in re.findall(r"[A-Za-z]+", text or ""):
        lw = w.lower()
        s = []
        i = 0
        # silent final e, doubled consonants
        core = re.sub(r"([bcdfgklmnprstvz])\1", r"\1", lw)
        if len(core) > 3 and core.endswith("e") and core[-2] not in "aeiou":
            core = core[:-1]
        if core.endswith("mb"):
            core = core[:-1]
        while i < len(core):
            if core.startswith("th", i):
                s.append("দ" if lw in _VOICED_TH else "থ")
                i += 2
                continue
            if core[i] == "c" and i + 1 < len(core) and core[i + 1] in "eiy":
                s.append("স")
                i += 1
                continue
            if core[i] == "g" and i + 1 < len(core) and core[i + 1] in "eiy" and lw not in ("get", "give", "girl", "gift"):
                s.append("জ")
                i += 1
                continue
            if core[i] == "s" and 0 < i < len(core) - 1 and core[i - 1] in "aeiouy" and core[i + 1] in "aeiouy" \
                    and lw not in ("basic", "base", "case", "increase"):
                s.append("জ")      # easy, busy, music, cousin, season
                i += 1
                continue
            if core[i] == "s" and i == len(core) - 1 and i > 0 and (
                    lw in _Z_WORDS or core[i - 1] in "bdglmnrvwy" or (lw.endswith("es") and len(lw) > 3)):
                s.append("জ")
                i += 1
                continue
            for k, v in _EN_BN:
                if core.startswith(k, i):
                    s.append(v)
                    i += len(k)
                    break
            else:
                i += 1
        out.append("".join(s))
    return " ".join(out)


# --------------------------------------------------------------------- item check
def _fold(s):
    return re.sub(r"[^a-z0-9' ]+", "", _norm(s or "")).strip()


def check_item(lang, item, lex, known_forms, rec):
    CK = _ck()
    e, f = rec["errors"], rec["flags"]
    for k in ("id", "type", "target", "pron_bn", "bn", "en", "example"):
        if not item.get(k):
            e.append(f"missing '{k}'")
    if e:
        return
    typ = item["type"]
    if typ not in CK.ITEM_TYPES:
        e.append(f"bad type '{typ}'")
    pos = item.get("pos") or ("sentence" if typ == "sentence" else "phrase" if typ == "phrase" else "")
    if pos and pos not in CK.POS:
        e.append(f"bad pos '{pos}'")
    tgt = item["target"].strip()
    drill = typ in ("letter", "sound")
    if not CK._PRON_OK.match(item["pron_bn"]):
        e.append("pron_bn must be Bangla letters only")
    # a letter card shows both cases ("I i"), so the lone small letter is not the word "I"
    e.extend(x for x in en_spelling(tgt) if not (typ == "letter" and "'I'" in x))
    e.extend(en_sentence_shape(tgt, typ == "sentence"))
    if not drill:
        e.extend(lex.grammar(tgt))
    if typ == "word" and pos == "noun" and "plural" not in item:
        e.append("noun needs 'plural' (use \"-\" when it has none)")
    if typ == "word" and pos == "verb":
        conj = item.get("conj")
        if not isinstance(conj, dict) or not all(isinstance(conj.get(k), str) and conj.get(k) for k in ("base", "s3", "ing", "past")):
            e.append("verb needs 'conj' {base, s3, ing, past}")
    if not drill and _fold(item["en"]) == _fold(tgt):
        e.append("the English meaning must explain the item in other words, not repeat it")
    em, fm = CK.meaning_checks(lang, tgt, item["bn"], item["en"], "meaning")
    e.extend(em)
    f.extend(fm)
    ex = item["example"]
    if not isinstance(ex, dict) or not all(CK._txt(ex.get(k)).strip() for k in ("target", "bn", "en")):
        e.append("example needs target, bn and en")
    else:
        et = ex["target"].strip()
        e.extend("example " + x for x in en_spelling(et))
        e.extend("example " + x for x in en_sentence_shape(et, True))
        e.extend("example " + x for x in lex.grammar(et))
        em, fm = CK.meaning_checks(lang, et, ex["bn"], ex["en"], "example")
        e.extend(em)
        f.extend(fm)
        if typ in ("word", "phrase"):
            ex_words = {_norm(t) for t in tokens(et)}
            forms = en_forms_of(item) - set(EN_ARTICLES)
            if forms and not (ex_words & forms):
                f.append("example does not use the word itself")
        if not drill:
            unknown = []
            for t in tokens(et):
                if not re.match(r"^[A-Za-z]", t):
                    continue
                lw = _norm(t)
                if lw in known_forms or lw in EN_FUNCTION or lw in EN_NUMBERS or _num_value(t) is not None:
                    continue
                if t in NAMES or ACRONYM.match(t) or t.rstrip("s") in NAMES:
                    continue
                if lw.endswith("'s") and (lw[:-2] in known_forms or t[:-2] in NAMES):
                    continue
                unknown.append(t)
            if unknown:
                f.append("words outside the level list: " + ", ".join(sorted(set(unknown))[:6]))
    if not drill:
        sim = _sim(CK, tgt, item["pron_bn"])
        if sim < RULES_PRON_MIN:
            f.append(f"Bangla pronunciation far from the rule reading ({sim:.2f}): rule says '{en_reading_bn(tgt)}'")
    for s in CK._all_strings(item):
        b = CK.banned(s)
        if b:
            e.append("text rule: " + "; ".join(b))
            break


RULES_PRON_MIN = 0.45


def _sim(CK, target, pron_bn):
    import difflib
    if re.search(r"\d", target) or ACRONYM.match(target.strip()):
        return 1.0      # digits / acronyms (CNG) are read out as words or letter names; the rule has neither
    a, b = CK.bn_skeleton(en_reading_bn(target)), CK.bn_skeleton(pron_bn)
    if not a and not b:
        return 1.0
    return difflib.SequenceMatcher(None, a, b).ratio()


# --------------------------------------------------------------------- whole-file strings
def course_strings_problems(obj, where="course"):
    """Every Bangla string of a unit / exam file against the full glossary;
    every English exercise / test sentence against the English rules."""
    CK = _ck()
    out = []

    def strip_pron(o):   # pron_bn spells the ENGLISH sound in Bangla letters ("ফ্যামিলি"), not Bangla prose
        if isinstance(o, dict):
            return {k: strip_pron(v) for k, v in o.items() if k != "pron_bn"}
        if isinstance(o, list):
            return [strip_pron(v) for v in o]
        return o
    for s in CK._all_strings(strip_pron(obj)):
        if not _BN_RE.search(s):
            continue
        for rx, use in BN_GLOSSARY_FULL:
            m = rx.search(s)
            if m:
                p = f"{where}: Bangla glossary '{m.group(0).strip()}' -> '{use}'"
                if p not in out:
                    out.append(p)
    return out


def rules():
    """LANG_RULES entry for the English course."""
    return {
        "spelling": en_spelling,
        "shape": en_sentence_shape,
        "lexicon": EnLexicon,
        "neg": EN_NEG_RX,
        "gloss": EN_GLOSS,
        "function": EN_FUNCTION,
        "forms": en_forms_of,
        "reading_bn": en_reading_bn,
        "pron_min": RULES_PRON_MIN,
        "check_item": check_item,
        "strings": course_strings_problems,
    }

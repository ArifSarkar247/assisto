"""Spoken numbers for the speech check (teaching engine).

The phone's speech-to-text writes what it hears as digits ("25", "16.",
"01711") while a card's text has number words ("twenty-five",
"fünfundzwanzig", "sixteenth of December"). ``canon(tokens)`` rewrites both
sides to the same canonical tokens before they are compared:

* a run of number words -> its value ("twenty five" -> "25", "one hundred
  and fifty" -> "150", "zweihundertfünfzig" -> "250");
* a run of single digits said one by one -> the digit string ("zero one seven"
  -> "017", "double five" -> "55"), and touching digit groups merge
  ("01711 234567" -> "01711234567"), so phone numbers match however they are
  grouped;
* ordinals -> the number ("sixteenth", "16th", "sechzehnten", "16." -> "16");
  in a date "the" before and "of" after an ordinal are dropped
  ("the 16th of December" == "16 December").

English and German. Pure Python. Returns (canonical tokens, groups) where
groups[i] lists the indexes of the input tokens that canonical token i covers.
"""
from __future__ import annotations

import re

EN_UNITS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
            "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
            "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19}
EN_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
EN_BIG = {"thousand": 1000, "lakh": 100000, "lac": 100000, "million": 1000000, "crore": 10000000}
EN_ORD = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8,
          "ninth": 9, "tenth": 10, "eleventh": 11, "twelfth": 12, "thirteenth": 13, "fourteenth": 14,
          "fifteenth": 15, "sixteenth": 16, "seventeenth": 17, "eighteenth": 18, "nineteenth": 19,
          "twentieth": 20, "thirtieth": 30}
EN_REPEAT = {"double": 2, "triple": 3}

DE_UNITS = {"null": 0, "eins": 1, "ein": 1, "eine": 1, "zwei": 2, "drei": 3, "vier": 4, "fünf": 5, "sechs": 6,
            "sieben": 7, "acht": 8, "neun": 9, "zehn": 10, "elf": 11, "zwölf": 12, "dreizehn": 13, "vierzehn": 14,
            "fünfzehn": 15, "sechzehn": 16, "siebzehn": 17, "achtzehn": 18, "neunzehn": 19}
DE_TENS = {"zwanzig": 20, "dreißig": 30, "vierzig": 40, "fünfzig": 50, "sechzig": 60, "siebzig": 70,
           "achtzig": 80, "neunzig": 90}
DE_ORD_IRREG = {"ers": 1, "drit": 3, "sieb": 7, "ach": 8}
DE_SOLO_ONLY = {"ein", "eine"}       # articles: a number only inside a compound

MONTHS = set("""january february march april may june july august september october november december
januar februar märz mai juni juli oktober dezember""".split())


def _de_below_100(s):
    if s in DE_UNITS and s not in DE_SOLO_ONLY:
        return DE_UNITS[s]
    if s in DE_TENS:
        return DE_TENS[s]
    m = re.fullmatch(r"(ein|zwei|drei|vier|fünf|sechs|sieben|acht|neun)und(zwanzig|dreißig|vierzig|fünfzig|sechzig|siebzig|achtzig|neunzig)", s)
    if m:
        return DE_UNITS[m.group(1)] + DE_TENS[m.group(2)]
    return None


def de_value(w):
    """German number word (one token, compounds included) -> int or None."""
    w = w.replace("ss", "ß") if "dreiss" in w else w
    if not w or not re.fullmatch(r"[a-zäöüß]+", w):
        return None
    if w in DE_SOLO_ONLY:
        return None
    total = 0
    rest = w
    if "tausend" in rest:
        head, _, rest = rest.partition("tausend")
        if head:
            h = de_value(head) if head not in DE_SOLO_ONLY else 1
            if h is None:
                return None
        else:
            h = 1
        total += h * 1000
    if "hundert" in rest:
        head, _, rest = rest.partition("hundert")
        if head:
            h = _de_below_100(head) if head not in DE_SOLO_ONLY else 1
            if h is None:
                return None
        else:
            h = 1
        total += h * 100
    if rest:
        v = _de_below_100(rest) if rest not in DE_SOLO_ONLY else None
        if v is None:
            return None
        total += v
    if w in ("tausend", "hundert") or total or w == "null":
        return total
    return None


def de_ordinal(w):
    """sechzehnten / zwanzigste / ersten / achte -> int or None."""
    for suf in ("sten", "ster", "stes", "stem", "ste", "ten", "ter", "tes", "tem", "te"):
        if not w.endswith(suf) or len(w) <= len(suf):
            continue
        stem = w[:-len(suf)]
        if stem in DE_ORD_IRREG and not suf.startswith("s"):
            return DE_ORD_IRREG[stem]
        v = de_value(stem)
        if v is None:
            continue
        if suf.startswith("s") and v >= 20:
            return v
        if not suf.startswith("s") and v < 20:
            return v
    return None


def _en_ordinal(w):
    if w in EN_ORD:
        return EN_ORD[w]
    m = re.fullmatch(r"(\d+)(st|nd|rd|th)", w)
    if m:
        return int(m.group(1))
    m = re.fullmatch(r"(twenty|thirty)(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth)", w)
    if m:
        return EN_TENS[m.group(1)] + EN_ORD[m.group(2)]
    return None


def _kind(w):
    """-> (kind, value): 'digits' (str), 'unit', 'tens', 'hundred', 'big', 'ord', 'rep', 'and', None."""
    if re.fullmatch(r"\d+", w):
        return "digits", w
    o = _en_ordinal(w)
    if o is None:
        o = de_ordinal(w)
    if o is not None:
        return "ord", o
    if w in EN_UNITS:
        return "unit", EN_UNITS[w]
    if w in EN_TENS:
        return "tens", EN_TENS[w]
    if w == "hundred":
        return "hundred", 100
    if w in EN_BIG:
        return "big", EN_BIG[w]
    if w in EN_REPEAT:
        return "rep", EN_REPEAT[w]
    if w == "and":
        return "and", None
    v = de_value(w)
    if v is not None:
        return "dew", v
    return None, None


def _en_run_value(vals):
    """[(kind, value)] of one English number run -> int (twenty five, one hundred and fifty, two thousand)."""
    total, cur = 0, 0
    for k, v in vals:
        if k in ("unit", "tens"):
            cur += v
        elif k == "hundred":
            cur = (cur or 1) * 100
        elif k == "big":
            total += (cur or 1) * v
            cur = 0
    return total + cur


def canon(tokens):
    toks = list(tokens)
    out, groups = [], []
    i, n = 0, len(toks)
    while i < n:
        k, v = _kind(toks[i])
        if k is None or k == "and":
            out.append(toks[i])
            groups.append([i])
            i += 1
            continue
        if k == "tens" and i + 1 < n and _kind(toks[i + 1])[0] == "ord" and _kind(toks[i + 1])[1] < 10:
            out.append(str(v + _kind(toks[i + 1])[1]))     # twenty-first
            groups.append([i, i + 1])
            i += 2
            continue
        if k == "ord":
            out.append(str(v))
            groups.append([i])
            i += 1
            continue
        # a run of number tokens
        j = i
        run = []
        while j < n:
            kj, vj = _kind(toks[j])
            if kj in (None, "ord"):
                break
            if kj == "and":
                nk, _nv = _kind(toks[j + 1]) if j + 1 < n else (None, None)
                if nk not in ("unit", "tens") or not run:
                    break
            run.append((kj, vj, j))
            j += 1
        kinds = [r[0] for r in run if r[0] != "and"]
        idx = [r[2] for r in run]
        if all(kk in ("digits", "unit", "dew", "rep") for kk in kinds) and (
                len(kinds) > 1 or kinds == ["digits"]) and all(
                r[0] not in ("unit", "dew") or r[1] <= 9 for r in run if r[0] != "and") and "and" not in [r[0] for r in run]:
            # said digit by digit (or digit groups): concatenate
            s, rep = "", 1
            for kk, vv, _jj in run:
                if kk == "rep":
                    rep = vv
                    continue
                s += (vv if kk == "digits" else str(vv)) * rep
                rep = 1
            out.append(s)
            groups.append(idx)
        elif all(kk in ("unit", "tens", "hundred", "big") for kk in kinds):
            out.append(str(_en_run_value([(r[0], r[1]) for r in run if r[0] != "and"])))
            groups.append(idx)
        else:
            # mixed (a German word next to digits, ...): one canonical token per input token
            for kk, vv, jj in run:
                if kk == "and":
                    out.append(toks[jj])
                elif kk == "digits":
                    out.append(vv)
                elif kk == "rep":
                    out.append(toks[jj])
                else:
                    out.append(str(vv))
                groups.append([jj])
        i = j
    return _dates(out, groups)


def _dates(out, groups):
    """'the 16 of december' -> '16 december' (both sides get the same). A dropped
    word stays covered by the number's group, so its display state follows the number."""
    keep_o, keep_g, carry = [], [], []
    for i, t in enumerate(out):
        nxt = out[i + 1] if i + 1 < len(out) else ""
        prv = out[i - 1] if i > 0 else ""
        nxt2 = out[i + 2] if i + 2 < len(out) else ""
        if t == "the" and nxt.isdigit() and (nxt2 in MONTHS or nxt2 == "of"):
            carry.extend(groups[i])
            continue
        if t == "of" and prv.isdigit() and nxt in MONTHS and keep_g:
            keep_g[-1].extend(groups[i])
            continue
        keep_o.append(t)
        keep_g.append(carry + list(groups[i]))
        carry = []
    return keep_o, keep_g

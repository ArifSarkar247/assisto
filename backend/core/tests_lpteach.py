"""lpteach — the teaching engine (owner 24 Dec, inbox 004 C + 006).

* validators: spelling, grammar, bn<->en meaning consistency, level words,
  structure, copyright / glossary markers — and the real German course passes;
* SRS scheduling and the mistakes notebook;
* progress honesty: lessons open in order, a card passes only on the server's
  check, the unit test opens only after every lesson, the practice exam only
  after every unit test, unanswered = wrong, too-fast / late tests are not
  counted, a level that is not complete is never served;
* plan gating (free daily lessons, one exam module a week) and the Profit
  Guard margin; one learner can never read another learner's progress.
Sample learners only (+8801711009NN); no owner account, no network, no AI."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from core import lp_teach as T
from core.logic import lp_course as C
from core.logic import lp_course_check as CK

User = get_user_model()
V = "/api/v1/lp/teach"
REAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "courses", "de")
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ----------------------------------------------------------------- fixture course
def _x(t, bn, en):
    return {"target": t, "bn": bn, "en": en}


def _item(iid, typ, target, pron, bn, en, ex, **kw):
    d = {"id": iid, "type": typ, "pos": kw.pop("pos", "phrase" if typ != "sentence" else "sentence"),
         "target": target, "pron_bn": pron, "bn": bn, "en": en, "example": ex}
    d.update(kw)
    return d


def _ex(i, typ, skill, **kw):
    d = {"id": i, "type": typ, "skill": skill, "prompt": {"bn": "প্রশ্ন", "en": "Question"},
         "explain": {"bn": "ব্যাখ্যা", "en": "Explanation"}}
    d.update(kw)
    return d


def mini_course(root, with_exam=True):
    """A one-unit German course that is complete (live) when with_exam."""
    os.makedirs(os.path.join(root, "de", "A1"), exist_ok=True)
    course = json.load(open(os.path.join(REAL, "course.json"), encoding="utf-8"))
    course["levels"] = ["A1"]
    course["plan"] = {"A1": {"units": 1, "letters": False, "test_questions": 3, "pass_pct": 60,
                             "exam_modules": {"hoeren": {"parts": 1, "questions": 1},
                                              "schreiben": {"parts": 1, "questions": 0}}}}
    json.dump(course, open(os.path.join(root, "de", "course.json"), "w"), ensure_ascii=False)
    json.dump({"reviewed": {}}, open(os.path.join(root, "de", "reviewed.json"), "w"))
    P = "de-a1-u01"
    hallo = _item(f"{P}-v01", "word", "Hallo!", "হালো", "হ্যালো!", "Hello!",
                  _x("Hallo, ich bin Mina.", "হ্যালো, আমি মিনা।", "Hello, I am Mina."), pos="interj")
    danke = _item(f"{P}-v02", "word", "danke", "ডাংকে", "ধন্যবাদ", "thank you",
                  _x("Danke, Mina!", "ধন্যবাদ, মিনা!", "Thank you, Mina!"), pos="interj")
    bitte = _item(f"{P}-v03", "word", "bitte", "বিটে", "দয়া করে", "please",
                  _x("Ein Tee, bitte.", "এক কাপ চা, দয়া করে।", "A tea, please."), pos="interj")
    tisch = _item(f"{P}-v04", "word", "der Tisch", "ডের টিশ", "টেবিল", "table",
                  _x("Der Tisch ist neu.", "টেবিলটা নতুন।", "The table is new."), pos="noun", gender="m",
                  plural="die Tische")
    sein = _item(f"{P}-v05", "word", "sein", "জাইন", "হওয়া", "to be",
                 _x("Ich bin Mina.", "আমি মিনা।", "I am Mina."), pos="verb",
                 conj={"ich": "bin", "du": "bist", "er": "ist", "wir": "sind", "ihr": "seid", "sie_pl": "sind"})
    heissen = _item(f"{P}-v06", "word", "heißen", "হাইসেন", "নাম হওয়া", "to be called",
                    _x("Ich heiße Mina.", "আমার নাম মিনা।", "My name is Mina."), pos="verb",
                    conj={"ich": "heiße", "du": "heißt", "er": "heißt", "wir": "heißen", "ihr": "heißt",
                          "sie_pl": "heißen"})
    ph = _item(f"{P}-p01", "phrase", "Wie heißen Sie?", "ভি হাইসেন জি", "আপনার নাম কী?", "What is your name?",
               _x("Guten Tag! Wie heißen Sie?", "শুভ দিন! আপনার নাম কী?", "Good day! What is your name?"))
    se = _item(f"{P}-t01", "sentence", "Ich heiße Mina.", "ইশ হাইসে মিনা", "আমার নাম মিনা।", "My name is Mina.",
               _x("Hallo, ich heiße Mina.", "হ্যালো, আমার নাম মিনা।", "Hello, my name is Mina."))
    gr = _item(f"{P}-g01", "phrase", "ich bin · du bist", "ইশ বিন · ডু বিস্ট", "আমি · তুমি", "I am · you are",
               _x("Ich bin Mina, du bist Rafi.", "আমি মিনা, তুমি রাফি।", "I am Mina, you are Rafi."))
    rd = _item(f"{P}-r01", "word", "jetzt", "ইয়েৎস্ট", "এখন", "now",
               _x("Ich bin jetzt in Berlin.", "আমি এখন বার্লিনে।", "I am in Berlin now."), pos="adv")
    li = _item(f"{P}-h01", "word", "und", "উন্ট", "এবং", "and",
               _x("Mina und Rafi sind hier.", "মিনা আর রাফি এখানে।", "Mina and Rafi are here."), pos="conj")
    wr = _item(f"{P}-w01", "sentence", "Ich bin Rafi.", "ইশ বিন রাফি", "আমি রাফি।", "I am Rafi.",
               _x("Hallo, ich bin Rafi.", "হ্যালো, আমি রাফি।", "Hello, I am Rafi."))
    sp = _item(f"{P}-k01", "sentence", "Ich bin Mina.", "ইশ বিন মিনা", "আমি মিনা।", "I am Mina.",
               _x("Guten Tag, ich bin Mina.", "শুভ দিন, আমি মিনা।", "Good day, I am Mina."))
    check = [{"any": ["ich heiße", "ich bin"], "bn": "নাম", "en": "Name"}]
    unit = {
        "format": "assisto.lp.unit/1", "lang": "de", "level": "A1", "unit": 1, "id": P, "version": 1,
        "title": {"bn": "হ্যালো", "en": "Hello"}, "can_do": {"bn": "পরিচয়", "en": "Introductions"},
        "lessons": [
            {"id": f"{P}-l01", "kind": "vocab", "title": {"bn": "শব্দ", "en": "Words"},
             "items": [hallo, danke, bitte, tisch, sein, heissen]},
            {"id": f"{P}-l02", "kind": "phrases", "title": {"bn": "বাক্যাংশ", "en": "Phrases"}, "items": [ph]},
            {"id": f"{P}-l03", "kind": "sentences", "title": {"bn": "বাক্য", "en": "Sentences"}, "items": [se]},
            {"id": f"{P}-l04", "kind": "grammar", "title": {"bn": "ব্যাকরণ", "en": "Grammar"},
             "explain": {"bn": "জার্মানে ক্রিয়ার শেষ অংশ কর্তা অনুযায়ী বদলায়। sein অনিয়মিত: ich bin, du bist, er ist — এগুলো মুখস্থ করুন।",
                         "en": "German verb endings change with the subject. sein is irregular: ich bin, du bist."},
             "items": [gr], "exercises": [_ex(f"{P}-g-x1", "gap", "grammar", target="Ich ___ Mina.", answer="bin")]},
            {"id": f"{P}-l05", "kind": "reading", "title": {"bn": "পড়া", "en": "Reading"},
             "text": _x("Ich bin Mina. Ich bin jetzt in Berlin.", "আমি মিনা। আমি এখন বার্লিনে।", "I am Mina. I am in Berlin now."),
             "items": [rd], "exercises": [_ex(f"{P}-r-x1", "tf", "reading", answer=True)]},
            {"id": f"{P}-l06", "kind": "listening", "title": {"bn": "শোনা", "en": "Listening"},
             "script": [{"spk": "A", "text": "Hallo!", "bn": "হ্যালো!", "en": "Hello!"},
                        {"spk": "B", "text": "Hallo, ich bin Rafi.", "bn": "হ্যালো, আমি রাফি।", "en": "Hello, I am Rafi."},
                        {"spk": "A", "text": "Danke!", "bn": "ধন্যবাদ!", "en": "Thanks!"}],
             "items": [li], "exercises": [_ex(f"{P}-h-x1", "listen_mcq", "listening", tts="Ich bin Rafi.",
                                              options=["Rafi", "Mina"], answer=0)]},
            {"id": f"{P}-l07", "kind": "writing", "title": {"bn": "লেখা", "en": "Writing"},
             "task": {"bn": "নাম লিখুন", "en": "Write your name"}, "min_words": 3, "checks": check,
             "model": _x("Ich bin Rafi.", "আমি রাফি।", "I am Rafi."), "items": [wr]},
            {"id": f"{P}-l08", "kind": "speaking", "title": {"bn": "বলা", "en": "Speaking"},
             "task": {"bn": "নাম বলুন", "en": "Say your name"}, "checks": check,
             "model": _x("Ich bin Mina.", "আমি মিনা।", "I am Mina."), "items": [sp]},
        ],
        "test": {"pass_pct": 60, "questions": [
            _ex(f"{P}-q01", "mcq", "vocab", options=["Hello", "Bye"], answer=0),
            _ex(f"{P}-q02", "gap", "grammar", target="Du ___ Rafi.", answer="bist"),
            _ex(f"{P}-q03", "listen_mcq", "listening", tts="Hallo!", options=["Hallo", "Tschüss"], answer=0),
            _ex(f"{P}-q04", "tf", "reading", answer=False),
            _ex(f"{P}-q05", "type", "writing", answer=["Ich bin Rafi.", "Ich bin Rafi"]),
        ]},
    }
    json.dump(unit, open(os.path.join(root, "de", "A1", "unit-01.json"), "w"), ensure_ascii=False)
    if with_exam:
        exam = {"format": "assisto.lp.exam/1", "id": "de-a1-exam-1", "lang": "de", "level": "A1", "version": 1,
                "title": {"bn": "প্র্যাকটিস পরীক্ষা", "en": "Practice exam"},
                "label": {"bn": "প্র্যাকটিস পরীক্ষা", "en": "Practice exam — not official"}, "pass_pct": 60,
                "modules": [
                    {"id": "hoeren", "skill": "listening", "minutes": 10, "title": {"bn": "শোনা", "en": "Listening"},
                     "parts": [{"id": "h1", "instructions": {"bn": "শুনুন", "en": "Listen"},
                                "questions": [_ex("h1-1", "listen_mcq", "listening", tts="Ich bin Rafi.",
                                                  options=["Rafi", "Mina"], answer=0)]}]},
                    {"id": "schreiben", "skill": "writing", "minutes": 10, "title": {"bn": "লেখা", "en": "Writing"},
                     "parts": [{"id": "s1", "instructions": {"bn": "লিখুন", "en": "Write"},
                                "task": {"bn": "নাম লিখুন", "en": "Write your name"}, "min_words": 3,
                                "checks": check, "model": _x("Ich bin Rafi.", "আমি রাফি।", "I am Rafi.")}]},
                ]}
        json.dump(exam, open(os.path.join(root, "de", "A1", "exam-a1-1.json"), "w"), ensure_ascii=False)
    return P


def _learner(n):
    return User.objects.create_user(name="Learner %d" % n, phone="+88017110090%02d" % n, password="pw12345!")


def _api(u):
    c = APIClient()
    c.force_authenticate(u)
    return c


# ----------------------------------------------------------------- validators
class ValidatorTests(SimpleTestCase):
    def _check_item(self, item, extra_items=()):
        lex = CK.DeLexicon()
        known = set()
        for it in list(extra_items) + [item]:
            lex.add(it)
            known |= CK.de_forms_of(it)
        rec = {"errors": [], "flags": []}
        CK.check_item("de", item, lex, known, rec)
        return rec

    def _good(self, **kw):
        d = {"id": "x-1", "type": "sentence", "pos": "sentence", "target": "Ich heiße Mina.",
             "pron_bn": "ইশ হাইসে মিনা", "bn": "আমার নাম মিনা।", "en": "My name is Mina.",
             "example": _x("Hallo, ich heiße Mina.", "হ্যালো, আমার নাম মিনা।", "Hello, my name is Mina.")}
        d.update(kw)
        return d

    def test_good_item_passes(self):
        rec = self._check_item(self._good())
        self.assertEqual(rec["errors"], [])

    def test_spelling_rules(self):
        for bad in ("Ich wohne in der Strasse.", "ich heiße Mina.", "Ich heiße Mina", "Ich  heiße Mina.",
                    "Ich heiße Mina ."):
            rec = self._check_item(self._good(target=bad))
            self.assertTrue(rec["errors"], bad)

    def test_grammar_article_and_verb_agreement(self):
        tisch = {"id": "n1", "type": "word", "pos": "noun", "target": "der Tisch", "gender": "m", "plural": "die Tische",
                 "pron_bn": "ডের টিশ", "bn": "টেবিল", "en": "table",
                 "example": _x("Der Tisch ist neu.", "টেবিলটা নতুন।", "The table is new.")}
        heissen = {"id": "v1", "type": "word", "pos": "verb", "target": "heißen", "pron_bn": "হাইসেন",
                   "bn": "নাম হওয়া", "en": "to be called",
                   "conj": {"ich": "heiße", "du": "heißt", "er": "heißt", "wir": "heißen", "ihr": "heißt", "sie_pl": "heißen"},
                   "example": _x("Ich heiße Mina.", "আমার নাম মিনা।", "My name is Mina.")}
        rec = self._check_item(self._good(target="Das Tisch ist neu.", bn="টেবিলটা নতুন।", en="The table is new.",
                                          pron_bn="ডাস টিশ ইস্ট নয়"), [tisch, heissen])
        self.assertTrue(any("masculine" in e for e in rec["errors"]), rec)
        rec = self._check_item(self._good(target="Ich heißt Mina."), [tisch, heissen])
        self.assertTrue(any("'Ich' with verb form" in e for e in rec["errors"]), rec)
        rec = self._check_item(self._good(target="Mina und ich heißen Khan.", bn="মিনা আর আমার পদবি খান।",
                                          en="Mina and I are called Khan.", pron_bn="মিনা উন্ট ইশ হাইসেন খান"),
                               [tisch, heissen])
        self.assertFalse([e for e in rec["errors"] if "grammar" in e], rec)
        # modal before the pronoun: the verb after "ich" is an infinitive
        rec = self._check_item(self._good(target="Wie muss ich heißen?", bn="আমার নাম কী হতে হবে?",
                                          en="What must my name be?", pron_bn="ভি মুস ইশ হাইসেন"), [tisch, heissen])
        self.assertFalse([e for e in rec["errors"] if "grammar" in e], rec)
        # a noun card must carry the right article for its gender
        rec = self._check_item(dict(tisch, target="das Tisch"))
        self.assertIn("article does not match gender", rec["errors"])

    def test_meaning_consistency(self):
        cases = [
            self._good(target="Ich bin 25 Jahre alt.", bn="আমার বয়স ২৫ বছর।", en="I am 24 years old."),
            self._good(target="Ich bin 25 Jahre alt.", bn="আমার বয়স ২৪ বছর।", en="I am 25 years old."),
            self._good(target="Wie heißen Sie?", bn="আপনার নাম কী", en="What is your name?"),
            self._good(target="Wie heißen Sie?", bn="আপনার নাম কী?", en="Your name."),
            self._good(target="Heute ist Montag.", bn="আজ মঙ্গলবার।", en="Today is Monday."),
            self._good(target="Heute ist Montag.", bn="আজ সোমবার।", en="Today is Tuesday."),
            self._good(bn="My name is Mina.", en="My name is Mina."),
            self._good(en="আমার নাম মিনা।"),
        ]
        for it in cases:
            rec = self._check_item(it)
            self.assertTrue(rec["errors"], it)
        # Bangla digits are numbers too
        rec = self._check_item(self._good(target="Ich bin 25 Jahre alt.", bn="আমার বয়স ২৫ বছর।",
                                          en="I am 25 years old.", pron_bn="ইশ বিন ফুনফ উন্ট ৎসভানৎসিশ ইয়ারে আল্ট"))
        self.assertFalse([e for e in rec["errors"] if "numbers" in e], rec)

    def test_negation_is_flagged_for_review(self):
        rec = self._check_item(self._good(target="Ich heiße nicht Mina.", bn="আমার নাম মিনা।", en="My name is Mina."))
        self.assertTrue(any("negation" in f for f in rec["flags"]), rec)

    def test_level_vocabulary_flag(self):
        rec = self._check_item(self._good(example=_x("Ich heiße Mina und esse Erdbeerkuchen.",
                                                     "আমার নাম মিনা, আমি স্ট্রবেরি কেক খাই।",
                                                     "My name is Mina and I eat strawberry cake.")))
        self.assertTrue(any("outside the level" in f and "Erdbeerkuchen" in f for f in rec["flags"]), rec)

    def test_script_copyright_and_glossary(self):
        self.assertTrue(self._check_item(self._good(pron_bn="ish heisse Mina"))["errors"])
        self.assertTrue(self._check_item(self._good(bn="© আমার নাম মিনা।"))["errors"])
        self.assertTrue(self._check_item(self._good(bn="আমার নাম মিনা, কিভাবে?"))["errors"])
        rec = self._check_item(self._good(example={"target": "Ich heiße Mina.", "bn": "", "en": "x"}))
        self.assertTrue(rec["errors"])

    def test_pronunciation_far_from_rule_reading_is_flagged(self):
        rec = self._check_item(self._good(pron_bn="কলকাতা"))
        self.assertTrue(any("pronunciation" in f for f in rec["flags"]), rec)
        self.assertEqual(CK.de_reading_bn("Sonne")[:1], "জ")
        self.assertTrue(CK.de_reading_bn("Straße").startswith("শট"))

    def test_exercise_rules(self):
        rec = {"errors": [], "flags": []}
        CK.check_exercise("de", _ex("e1", "mcq", "vocab", options=["a", "a"], answer=0), rec, "e1")
        CK.check_exercise("de", _ex("e2", "gap", "grammar", target="no gap", answer="x"), rec, "e2")
        CK.check_exercise("de", _ex("e3", "listen_mcq", "listening", options=["a", "b"], answer=1), rec, "e3")
        CK.check_exercise("de", _ex("e4", "tf", "reading", answer="yes"), rec, "e4")
        self.assertEqual(len(rec["errors"]), 4, rec)

    def test_incomplete_level_is_never_live(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        mini_course(tmp, with_exam=False)
        _course, res = CK.check_course(os.path.join(tmp, "de"))
        self.assertFalse(res.levels["A1"]["complete"])
        mini_course(tmp, with_exam=True)
        _course, res = CK.check_course(os.path.join(tmp, "de"))
        self.assertTrue(res.levels["A1"]["complete"], res.levels["A1"]["errors"])


class RealCourseTests(SimpleTestCase):
    """The shipped German course: every live level is complete and every item
    passes every hard check; the owner progress file matches the content."""

    def test_german_a1_is_live_and_fully_validated(self):
        _course, res = CK.check_course(REAL)
        a1 = res.levels["A1"]
        self.assertTrue(a1["complete"], a1["errors"][:10])
        self.assertEqual(a1["fail"], 0)
        self.assertGreaterEqual(a1["units"], 12)
        self.assertGreaterEqual(a1["items"], 500)
        self.assertGreaterEqual(a1["exams"], 1)

    def test_german_a2_is_live_and_fully_validated(self):
        _course, res = CK.check_course(REAL)
        a2 = res.levels["A2"]
        self.assertTrue(a2["complete"], a2["errors"][:10])
        self.assertEqual(a2["fail"], 0)
        self.assertGreaterEqual(a2["units"], 12)
        self.assertGreaterEqual(a2["items"], 600)
        self.assertGreaterEqual(a2["exams"], 1)

    def test_german_b1_files_equal_the_generator_output(self):
        """The B1 JSON is generated from tools/langcourse/de_b1/src (a hand
        edit of the JSON would be lost on the next run)."""
        gen = os.path.join(REPO, "tools", "langcourse", "de_b1", "gen.py")
        r = subprocess.run([sys.executable, gen, "--check"], capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_language_courses_spread_the_right_answer(self):
        """No live language level puts the right multiple-choice answer in
        one option position more than 45 % of the time (the engine does not
        shuffle options). Every language course is held to it, current and
        future, the Quran Shikhi course included (its generator spreads the
        answers, tools/quranshikhi/gen_course.py balance_answers)."""
        for lang in C.courses():
            _course, res = CK.check_course(os.path.join(C.ROOT, lang))
            for lvl, s in res.levels.items():
                if s["units"]:
                    self.assertEqual(s.get("warnings"), [], (lang, lvl))

    def test_german_b1_is_live_and_fully_validated(self):
        """Owner order 006 (every level, German first): B1 complete — 12
        units, every unit test, a practice exam in the public four-module
        shape (Lesen 5 parts / 30 q, Hören 4 parts / 30 q, Schreiben 3 tasks,
        Sprechen 3 tasks), zero failing items. Still Premium (not the first
        level), and the practice label never claims a certificate."""
        course, res = CK.check_course(REAL)
        b1 = res.levels["B1"]
        self.assertTrue(b1["complete"], b1["errors"][:10])
        self.assertEqual(b1["fail"], 0)
        self.assertGreaterEqual(b1["units"], 12)
        self.assertGreaterEqual(b1["items"], 600)
        self.assertGreaterEqual(b1["exams"], 1)
        self.assertTrue(T.level_needs_premium(course, "B1"))
        files = CK.course_files(REAL)
        exam = files["levels"]["B1"]["exams"][0]
        self.assertIn("practice", exam["label"]["en"].lower())
        mods = {m["id"]: m for m in exam["modules"]}
        self.assertEqual(sorted(mods), ["hoeren", "lesen", "schreiben", "sprechen"])
        nq = {mid: sum(len(p.get("questions") or []) for p in m["parts"]) for mid, m in mods.items()}
        self.assertEqual((len(mods["lesen"]["parts"]), nq["lesen"]), (5, 30))
        self.assertEqual((len(mods["hoeren"]["parts"]), nq["hoeren"]), (4, 30))
        self.assertEqual(len(mods["schreiben"]["parts"]), 3)
        self.assertEqual(len(mods["sprechen"]["parts"]), 3)
        # the B1 grammar of the public CEFR B1 profile is taught (one grammar lesson per unit)
        grammar = " ".join(les["title"]["en"] for u in files["levels"]["B1"]["units"]
                           for les in u["lessons"] if les["kind"] == "grammar").lower()
        for topic in ("obwohl", "relative", "präteritum", "passive", "konjunktiv ii",
                      "um … zu", "genitive", "n-declension", "plusquamperfekt"):
            self.assertIn(topic, grammar)

    def test_german_b2_files_equal_the_generator_output(self):
        """The B2 JSON is generated from tools/langcourse/de_b2/src (owner
        order 029; same pattern as B1)."""
        gen = os.path.join(REPO, "tools", "langcourse", "de_b2", "gen.py")
        r = subprocess.run([sys.executable, gen, "--check"], capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_german_b2_is_live_and_fully_validated(self):
        """Owner order 029: B2 complete — 12 units, every unit test, a
        practice exam in the public four-module B2 shape (Lesen 5 parts /
        30 q, Hören 4 parts / 30 q, Schreiben 2 tasks, Sprechen 2 tasks),
        zero failing items. Premium (not the first level); the practice
        label never claims a certificate."""
        course, res = CK.check_course(REAL)
        b2 = res.levels["B2"]
        self.assertTrue(b2["complete"], b2["errors"][:10])
        self.assertEqual(b2["fail"], 0)
        self.assertGreaterEqual(b2["units"], 12)
        self.assertGreaterEqual(b2["items"], 600)
        self.assertGreaterEqual(b2["exams"], 1)
        self.assertTrue(T.level_needs_premium(course, "B2"))
        files = CK.course_files(REAL)
        exam = files["levels"]["B2"]["exams"][0]
        self.assertIn("practice", exam["label"]["en"].lower())
        mods = {m["id"]: m for m in exam["modules"]}
        self.assertEqual(sorted(mods), ["hoeren", "lesen", "schreiben", "sprechen"])
        nq = {mid: sum(len(p.get("questions") or []) for p in m["parts"]) for mid, m in mods.items()}
        self.assertEqual((len(mods["lesen"]["parts"]), nq["lesen"]), (5, 30))
        self.assertEqual((len(mods["hoeren"]["parts"]), nq["hoeren"]), (4, 30))
        self.assertEqual(len(mods["schreiben"]["parts"]), 2)
        self.assertEqual(len(mods["sprechen"]["parts"]), 2)
        # the B2 grammar of the public CEFR B2 profile is taught (one grammar lesson per unit)
        grammar = " ".join(les["title"]["en"] for u in files["levels"]["B2"]["units"]
                           for les in u["lessons"] if les["kind"] == "grammar").lower()
        for topic in ("je … desto", "sein + zu", "lassen + sich", "konjunktiv i", "nominalisierung",
                      "participle", "genitive", "relative", "modal particles", "n-declension"):
            self.assertIn(topic, grammar)

    def test_every_item_has_every_field(self):
        files = CK.course_files(REAL)
        n = 0
        for lvl, lv in files["levels"].items():
            for u in lv["units"]:
                kinds = {les["kind"] for les in u["lessons"]}
                for k in CK.REQUIRED_KINDS:
                    self.assertIn(k, kinds, (u["id"], k))
                for les in u["lessons"]:
                    for it in les["items"]:
                        n += 1
                        for k in ("target", "pron_bn", "bn", "en"):
                            self.assertTrue(str(it.get(k) or "").strip(), (it.get("id"), k))
                        for k in ("target", "bn", "en"):
                            self.assertTrue(str(it["example"].get(k) or "").strip(), (it["id"], "example", k))
            for e in lv["exams"]:
                self.assertIn("practice", e["label"]["en"].lower())
                self.assertNotIn("goethe", json.dumps(e, ensure_ascii=False).lower())
        self.assertGreater(n, 0)

    def test_live_levels_are_whole_levels(self):
        for row in C.progress_table():
            if row["live"]:
                self.assertEqual(row["validated_pct"], 100.0, row)
                self.assertGreaterEqual(row["units"], row["units_planned"], row)
                self.assertGreaterEqual(row["exams"], 1, row)
                self.assertEqual(row["errors"], 0, row)

    def test_owner_progress_file_is_up_to_date(self):
        path = os.path.join(REPO, "owner_actions", "LANGUAGE_PROGRESS_BN.md")
        with open(path, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), C.progress_markdown(),
                             "run: python manage.py lp_course_report")


# ----------------------------------------------------------------- pure engine logic
class AnswerSkewRuleTests(SimpleTestCase):
    def _q(self, ans, n=3):
        return {"type": "mcq", "options": ["a", "b", "c"][:n], "answer": ans}

    def test_skew_over_45_percent_is_flagged(self):
        qs = [self._q(1)] * 12 + [self._q(0)] * 4 + [self._q(2)] * 4
        self.assertEqual(CK.answer_skew({"questions": qs}), (1, 0.6, 20))

    def test_balanced_or_small_sets_pass(self):
        self.assertIsNone(CK.answer_skew([self._q(i % 3) for i in range(30)]))
        self.assertIsNone(CK.answer_skew([self._q(1)] * 10))   # under 20 questions: not judged


class EngineLogicTests(SimpleTestCase):
    def test_srs_intervals(self):
        from datetime import date
        d = date(2026, 12, 24)
        self.assertEqual(C.srs_next(0, True, d), (1, d + timedelta(days=1)))
        self.assertEqual(C.srs_next(1, True, d), (2, d + timedelta(days=2)))
        self.assertEqual(C.srs_next(3, True, d), (4, d + timedelta(days=7)))
        self.assertEqual(C.srs_next(7, True, d), (7, d + timedelta(days=60)))
        self.assertEqual(C.srs_next(5, False, d), (0, d))

    def test_write_check_tolerates_keyboard_but_says_so(self):
        eq = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}
        self.assertTrue(C.write_check("Tschüss!", "Tschüss", eq)["exact"])
        r = C.write_check("Tschüss!", "tschuess", eq)
        self.assertTrue(r["ok"])
        self.assertFalse(r["exact"])
        self.assertEqual(r["tip"], "umlaut")
        self.assertFalse(C.write_check("Tschüss!", "Hallo", eq)["ok"])
        self.assertTrue(C.write_check("Entschuldigung", "Entschuldigun", eq)["almost"])

    def test_pron_score_and_tip(self):
        tips = json.load(open(os.path.join(REAL, "course.json"), encoding="utf-8"))["pron_tips"]
        self.assertEqual(C.pron_score("Ich heiße Mina.", "ich heiße mina", tips)["pct"], 100)
        r = C.pron_score("Wie heißen Sie?", "vie heißen sie", tips)
        self.assertLess(r["pct"], 100)
        self.assertEqual(r["tip"]["id"], "w")
        self.assertEqual(C.pron_score("Ich heiße Mina.", "", tips)["pct"], 0)

    def test_grading(self):
        self.assertEqual(C.grade({"type": "mcq", "options": ["a", "b"], "answer": 1}, 1)[0], True)
        self.assertEqual(C.grade({"type": "mcq", "options": ["a", "b"], "answer": 1}, None)[0], False)
        self.assertEqual(C.grade({"type": "tf", "answer": False}, "false")[0], True)
        self.assertEqual(C.grade({"type": "gap", "answer": ["heiße", "heisse"]}, "Heisse")[0], True)
        self.assertEqual(C.grade({"type": "order", "answer": ["Ich", "bin", "Rafi."]}, ["Ich", "bin", "Rafi."])[0], True)
        self.assertEqual(C.grade({"type": "order", "answer": ["Ich", "bin", "Rafi."]}, ["Rafi.", "bin", "Ich"])[0], False)

    def test_strip_question_hides_the_key(self):
        q = {"id": "q", "type": "order", "skill": "grammar", "prompt": {}, "answer": ["Ich", "bin", "Rafi."],
             "explain": {"bn": "x", "en": "y"}}
        s = C.strip_question(q, "salt")
        self.assertNotIn("answer", s)
        self.assertNotIn("explain", s)
        self.assertEqual(sorted(s["tokens"]), sorted(q["answer"]))

    def test_first_level_free_higher_levels_premium(self):
        course = {"levels": ["A1", "A2", "B1", "B2"]}
        self.assertFalse(T.level_needs_premium(course, "A1"))
        self.assertTrue(T.level_needs_premium(course, "A2"))
        self.assertTrue(T.level_needs_premium(course, "B1"))
        self.assertTrue(T.level_needs_premium(course, "B2"))

    def test_profit_guard_margin(self):
        e = T.economics()
        self.assertEqual(e["ai_cost_bdt"], 0.0)
        self.assertGreaterEqual(e["profit_pct"], 0.40)


# ----------------------------------------------------------------- service + API
@mock.patch("core.lp_service.flag_on", return_value=True)
class TeachApiTests(TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.P = mini_course(self.tmp)
        p = mock.patch.object(C, "ROOT", self.tmp)
        p.start()
        self.addCleanup(p.stop)
        C._cache.clear()
        self.addCleanup(C._cache.clear)
        prem = mock.patch("core.lp_service.is_premium", return_value=True)
        self.premium = prem.start()
        self.addCleanup(prem.stop)
        self.u = _learner(1)
        self.c = _api(self.u)

    def _right(self, lesson, iid):
        it = next(i for i in lesson["items"] if i["id"] == iid)
        b = C.bundle("de")
        _o, key = C.quick_check(b, b["items"][iid], "u%s" % self.u.pk)
        return it, key

    def _pass_card(self, lesson, iid, lesson_id):
        it, key = self._right(lesson, iid)
        self.c.post(V + "/card", {"lesson_id": lesson_id, "item_id": iid, "mode": "listen"}, format="json")
        r1 = self.c.post(V + "/card", {"lesson_id": lesson_id, "item_id": iid, "mode": "check", "value": key}, format="json")
        r2 = self.c.post(V + "/card", {"lesson_id": lesson_id, "item_id": iid, "mode": "write", "value": it["write"]}, format="json")
        r3 = self.c.post(V + "/card", {"lesson_id": lesson_id, "item_id": iid, "mode": "speak", "value": it["say"]}, format="json")
        self.assertTrue(r1.json()["ok"] and r2.json()["ok"] and r3.json()["ok"], (r1.json(), r2.json(), r3.json()))
        return r3.json()

    def _finish_lesson(self, lid):
        les = self.c.get(V + "/lesson/" + lid).json()
        last = None
        for it in les["items"]:
            last = self._pass_card(les, it["id"], lid)
        for q in les["exercises"]:
            b = C.bundle("de")
            src = next(x for x in b["lessons"][lid]["exercises"] if x["id"] == q["id"])
            r = self.c.post(V + "/exercise", {"lesson_id": lid, "ex_id": q["id"], "answer": src["answer"]}, format="json")
            last = r.json()
        if les["kind"] in ("writing", "speaking"):
            last = self.c.post(V + "/task", {"lesson_id": lid, "text": "Hallo, ich bin Rafi und ich heiße Rafi."},
                               format="json").json()
        self.assertTrue(last["lesson"]["done"], last)

    def test_path_opens_lessons_in_order_and_locks_the_rest(self, _f):
        p = self.c.get(V + "/path/de/A1").json()
        states = [l["state"] for l in p["units"][0]["lessons"]]
        self.assertEqual(states[0], "open")
        self.assertTrue(all(s == "locked" for s in states[1:]))
        self.assertEqual(p["units"][0]["test"]["state"], "locked")
        self.assertEqual(p["exams"][0]["state"], "locked")
        r = self.c.get(V + "/lesson/%s-l03" % self.P)
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["reason"], "locked")

    def test_card_passes_only_on_the_servers_check(self, _f):
        lid = "%s-l01" % self.P
        les = self.c.get(V + "/lesson/" + lid).json()
        self.assertNotIn("answer", json.dumps(les["items"][0]["check"]))
        iid = les["items"][0]["id"]
        it, key = self._right(les, iid)
        # listening alone never passes a card
        r = self.c.post(V + "/card", {"lesson_id": lid, "item_id": iid, "mode": "listen"}, format="json").json()
        self.assertFalse(r["card_passed"])
        wrong = (key + 1) % len(it["check"])
        r = self.c.post(V + "/card", {"lesson_id": lid, "item_id": iid, "mode": "check", "value": wrong}, format="json").json()
        self.assertFalse(r["ok"])
        r = self.c.post(V + "/card", {"lesson_id": lid, "item_id": iid, "mode": "write", "value": "Tschüss"}, format="json").json()
        self.assertFalse(r["ok"])
        r = self.c.post(V + "/card", {"lesson_id": lid, "item_id": iid, "mode": "speak", "value": "guten morgen"}, format="json").json()
        self.assertFalse(r["ok"])
        self.assertLess(r["pct"], C.SPEAK_PASS)
        self.assertTrue(r["tip"]["bn"])
        self.assertFalse(r["card_passed"])
        # the wrong answers went to the mistakes notebook
        m = self.c.get(V + "/mistakes/de").json()
        self.assertEqual(m["count"], 1)
        self.assertEqual(m["items"][0]["id"], iid)
        done = self._pass_card(les, iid, lid)
        self.assertTrue(done["card_passed"])
        self.assertFalse(done["lesson"]["done"])        # the other cards are not done yet

    def test_phone_without_german_speech_is_recorded_not_passed_as_speech(self, _f):
        lid = "%s-l02" % self.P
        self._finish_lesson("%s-l01" % self.P)
        les = self.c.get(V + "/lesson/" + lid).json()
        it, key = self._right(les, les["items"][0]["id"])
        self.c.post(V + "/card", {"lesson_id": lid, "item_id": it["id"], "mode": "check", "value": key}, format="json")
        self.c.post(V + "/card", {"lesson_id": lid, "item_id": it["id"], "mode": "write", "value": it["write"]}, format="json")
        r = self.c.post(V + "/card", {"lesson_id": lid, "item_id": it["id"], "mode": "speak", "value": "unavailable"},
                        format="json").json()
        self.assertTrue(r["unavailable"])
        self.assertTrue(r["lesson"]["done"])
        self.assertEqual(r["lesson"]["speak_unchecked"], 1)

    def test_tests_open_only_after_lessons_and_exam_only_after_tests(self, _f):
        r = self.c.post(V + "/test/%s/start" % self.P)
        self.assertEqual(r.status_code, 403)
        for i in range(1, 9):
            self._finish_lesson("%s-l%02d" % (self.P, i))
        p = self.c.get(V + "/path/de/A1").json()
        self.assertEqual(p["units"][0]["test"]["state"], "open")
        self.assertEqual(self.c.post(V + "/exam/de-a1-exam-1/start", {"module": "hoeren"}, format="json").status_code, 403)
        t = self.c.post(V + "/test/%s/start" % self.P).json()
        self.assertTrue(all("answer" not in q for q in t["questions"]))
        # skipping every question: 0 %, not passed
        res = self.c.post(V + "/test/%d/submit" % t["attempt"], {"answers": {}}, format="json").json()
        self.assertEqual(res["pct"], 0)
        self.assertFalse(res["passed"])
        # a right answer sheet sent in 1 second is stored but not counted
        b = C.bundle("de")
        key = {q["id"]: (q["answer"][0] if isinstance(q["answer"], list) and q["type"] in ("gap", "type")
                         else q["answer"]) for q in b["units"][self.P]["test"]["questions"]}
        t2 = self.c.post(V + "/test/%s/start" % self.P).json()
        res = self.c.post(V + "/test/%d/submit" % t2["attempt"], {"answers": key}, format="json").json()
        self.assertTrue(res["too_fast"])
        self.assertFalse(res["counted"])
        self.assertFalse(res["passed"])
        self.assertEqual(self.c.post(V + "/test/%d/submit" % t2["attempt"], {"answers": key}, format="json").status_code, 409)
        # a real, timed attempt passes
        from core.models import LtAttempt
        t3 = self.c.post(V + "/test/%s/start" % self.P).json()
        LtAttempt.objects.filter(pk=t3["attempt"]).update(started_at=timezone.now() - timedelta(minutes=5))
        res = self.c.post(V + "/test/%d/submit" % t3["attempt"], {"answers": key}, format="json").json()
        self.assertTrue(res["passed"], res)
        self.assertEqual(res["pct"], 100)
        p = self.c.get(V + "/path/de/A1").json()
        self.assertEqual(p["units"][0]["test"]["state"], "passed")
        # the skipped and the too-fast sheets were never counted as attempts
        self.assertEqual(p["units"][0]["test"]["attempts"], 1)
        self.assertEqual(p["exams"][0]["state"], "open")
        # exam: module by module, server-graded, writing is a labelled estimate
        e = self.c.post(V + "/exam/de-a1-exam-1/start", {"module": "hoeren"}, format="json").json()
        self.assertNotIn("answer", json.dumps(e["parts"]))
        LtAttempt.objects.filter(pk=e["attempt"]).update(started_at=timezone.now() - timedelta(minutes=3))
        r = self.c.post(V + "/exam-attempt/%d/submit" % e["attempt"], {"answers": {"h1-1": 0}}, format="json").json()
        self.assertEqual(r["pct"], 100)
        e = self.c.post(V + "/exam/de-a1-exam-1/start", {"module": "schreiben"}, format="json").json()
        LtAttempt.objects.filter(pk=e["attempt"]).update(started_at=timezone.now() - timedelta(minutes=3))
        r = self.c.post(V + "/exam-attempt/%d/submit" % e["attempt"], {"answers": {"s1": ""}}, format="json").json()
        self.assertEqual(r["pct"], 0)
        self.assertTrue(r["items"][0]["estimate"])
        st = self.c.get(V + "/exam/de-a1-exam-1").json()
        self.assertEqual(st["total_pct"], 50)
        self.assertFalse(st["passed"])
        self.assertIn("not", st["practice_label"]["en"])

    def test_free_plan_daily_lessons_and_weekly_exam_module(self, _f):
        self.premium.return_value = False
        self._finish_lesson("%s-l01" % self.P)
        self._finish_lesson("%s-l02" % self.P)
        r = self.c.get(V + "/lesson/%s-l03" % self.P)
        self.assertEqual(r.status_code, 402)
        self.assertEqual(r.json()["reason"], "daily_limit")
        # a lesson already started can always be reopened; review is free
        self.assertEqual(self.c.get(V + "/lesson/%s-l01" % self.P).status_code, 200)
        self.assertEqual(self.c.get(V + "/review/de").status_code, 200)
        p = self.c.get(V + "/path/de/A1").json()
        self.assertEqual(p["gates"]["free_lessons_left_today"], 0)
        self.premium.return_value = True
        self.assertEqual(self.c.get(V + "/lesson/%s-l03" % self.P).status_code, 200)

    def test_review_due_cards_and_mistakes_clear_after_three_right(self, _f):
        from core.models import LtCard
        self._finish_lesson("%s-l01" % self.P)
        self.assertEqual(self.c.get(V + "/review/de").json()["due"], 0)     # learned cards come back tomorrow
        LtCard.objects.filter(user=self.u).update(due=T.today())
        rv = self.c.get(V + "/review/de").json()
        self.assertEqual(rv["due"], 6)
        it = rv["items"][0]
        b = C.bundle("de")
        _o, key = C.quick_check(b, b["items"][it["id"]], "u%s" % self.u.pk)
        r = self.c.post(V + "/card", {"lesson_id": "review", "item_id": it["id"], "mode": "check",
                                      "value": (key + 1) % 4}, format="json").json()
        self.assertFalse(r["ok"])
        self.assertEqual(r["box"], 0)
        self.assertEqual(self.c.get(V + "/mistakes/de").json()["count"], 1)
        for _i in range(C.MISTAKE_FIXES):
            r = self.c.post(V + "/card", {"lesson_id": "review", "item_id": it["id"], "mode": "check", "value": key},
                            format="json").json()
            self.assertTrue(r["ok"])
        self.assertEqual(self.c.get(V + "/mistakes/de").json()["count"], 0)

    def test_daily_goal_and_streak_are_counted_on_the_server(self, _f):
        from core.models import LtDay
        s = self.c.post(V + "/goal/de", {"goal": 10}, format="json").json()
        self.assertEqual(s["goal"], 10)
        self.assertEqual(self.c.post(V + "/goal/de", {"goal": 7}, format="json").status_code, 400)
        d = T.today()
        for i in (1, 2):
            LtDay.objects.create(user=self.u, lang="de", day=d - timedelta(days=i), cards=12, goal=10)
        LtDay.objects.create(user=self.u, lang="de", day=d - timedelta(days=4), cards=50, goal=10)
        s = self.c.get(V + "/summary/de").json()
        self.assertEqual(s["streak"], 2)
        self.assertFalse(s["met_today"])
        LtDay.objects.filter(user=self.u, day=d).update(cards=10)
        s = self.c.get(V + "/summary/de").json()
        self.assertEqual(s["streak"], 3)
        self.assertTrue(s["met_today"])

    def test_other_learners_cannot_read_or_submit_my_progress(self, _f):
        self._finish_lesson("%s-l01" % self.P)
        other = _api(_learner(2))
        self.assertEqual(other.get(V + "/mistakes/de").json()["count"], 0)
        self.assertEqual(other.get(V + "/summary/de").json()["learned"], 0)
        p = other.get(V + "/path/de/A1").json()
        self.assertEqual(p["units"][0]["lessons"][0]["state"], "open")
        self.assertEqual(p["units"][0]["lessons"][1]["state"], "locked")
        for i in range(2, 9):
            self._finish_lesson("%s-l%02d" % (self.P, i))
        t = self.c.post(V + "/test/%s/start" % self.P).json()
        r = other.post(V + "/test/%d/submit" % t["attempt"], {"answers": {}}, format="json")
        self.assertEqual(r.status_code, 404)
        # a card post for a lesson the other learner never opened is refused
        r = other.post(V + "/card", {"lesson_id": "%s-l02" % self.P, "item_id": "%s-p01" % self.P,
                                     "mode": "check", "value": 0}, format="json")
        self.assertEqual(r.status_code, 409)

    def test_free_learner_sees_the_whole_ladder_with_honest_states(self, _f):
        self.premium.return_value = False
        p = self.c.get(V + "/path/de/A1").json()
        self.assertEqual([lv["id"] for lv in p["levels"]], ["A1"])     # the mini course has one level
        self.assertEqual(p["levels"][0], {"id": "A1", "live": True, "premium": False, "locked": False})
        b = C.bundle("de")
        course = dict(b["course"], levels=["A1", "A2", "B1"])
        ladder = T.level_ladder(self.u, dict(b, course=course))
        self.assertEqual([(x["id"], x["live"], x["premium"], x["locked"]) for x in ladder],
                         [("A1", True, False, False), ("A2", False, True, True), ("B1", False, True, True)])
        cat = self.c.get(V + "/catalog").json()
        self.assertEqual(cat["courses"][0]["all_levels"][0]["id"], "A1")

    def test_level_not_complete_is_not_served(self, _f):
        os.remove(os.path.join(self.tmp, "de", "A1", "exam-a1-1.json"))
        C._cache.clear()
        self.assertEqual(self.c.get(V + "/path/de/A1").status_code, 404)
        self.assertEqual(self.c.get(V + "/catalog").json()["courses"], [])

    def test_feature_flag_and_auth(self, flag):
        flag.return_value = False
        self.assertEqual(self.c.get(V + "/catalog").status_code, 403)
        self.assertIn(APIClient().get(V + "/catalog").status_code, (401, 403))

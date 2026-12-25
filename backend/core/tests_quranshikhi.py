"""Quran Shikhi on the teaching engine (owner 24 Dec, inbox 004 C + 006).

* The shipped course (backend/core/data/courses/qur): all four levels (Qaida,
  harakat, tajweed, short surahs + full recitation) complete and validated;
  EVERY Quran string in EVERY course file matches the licensed Tanzil text
  byte for byte (checked here independently of the validator, straight from
  the sha256-pinned file); no Quran meaning is written anywhere (ayah cards
  carry none, word cards only fixed rule labels); every Bangla pronunciation
  equals the rule-based engine and is labelled under review; every tajweed
  example really shows its rule in that engine; the files equal the
  generator's output.
* The content validator refuses: a changed haraka, a wrong reference, a
  hand-written Quran phrase, a written ayah meaning, a free-text word label,
  a pronunciation that is not the engine's, a rule the text does not show.
* Engine: letters-only speak score + one Bangla tip, tracing and build-the-ayah
  write checks, the reading quick check, surah recitation coverage.
* API: the Quran lesson payload (RTL, honest ASR note, "যাচাই চলছে"), a card
  passes only on the server's checks, lessons open in order, the course is
  free (never uses the paid courses' daily lessons), no answer key leaks.
Sample learners only (+8801711019NN); no owner account, no network, no AI."""
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from core import quran_pron
from core.logic import lp_course as C
from core.logic import lp_course_check as CK
from core.logic import lp_course_quran as Q

User = get_user_model()
V = "/api/v1/lp/teach"
HERE = os.path.dirname(os.path.abspath(__file__))
QUR = os.path.join(HERE, "data", "courses", "qur")
REPO = os.path.dirname(os.path.dirname(HERE))
TANZIL = os.path.join(REPO, "app", "assets", "quran", "quran-uthmani.txt.gz")
TANZIL_SHA = "7f30c647331a61100ebf24a80507dc0fcdd9f2df97f1312b5b2dfcb982a7f326"
AR_RUN = re.compile(r"[؀-ۿࢠ-ࣿ]+(?: [؀-ۿࢠ-ࣿ]+)*")
AR_LETTER = re.compile(r"[ء-غف-يٱ]")


def _raw_tanzil():
    """Independent reader: the verbatim file, sha256 pinned (same hash as
    app/assets/quran/SOURCES.txt), no code shared with the validator."""
    with gzip.open(TANZIL, "rb") as fh:
        raw = fh.read()
    assert hashlib.sha256(raw).hexdigest() == TANZIL_SHA, "Tanzil file changed"
    ayat = {}
    for line in raw.decode("utf-8").splitlines():
        if line and not line.startswith("#"):
            s, a, t = line.split("|", 2)
            ayat[(int(s), int(a))] = t
    return ayat


def _course_docs():
    out = []
    for dp, _dn, fns in os.walk(QUR):
        for fn in sorted(fns):
            if fn.endswith(".json"):
                with open(os.path.join(dp, fn), encoding="utf-8") as fh:
                    out.append((os.path.relpath(os.path.join(dp, fn), QUR), json.load(fh)))
    return out


def _strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from _strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from _strings(v)


def _items(doc):
    for les in doc.get("lessons") or []:
        for it in les.get("items") or []:
            yield les, it


class ShippedQuranCourseTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ayat = _raw_tanzil()
        cls.lines = {k: v.split(" ") for k, v in cls.ayat.items()}
        cls.first = {}
        for k, ws in cls.lines.items():
            for i, w in enumerate(ws):
                cls.first.setdefault(w, []).append((k, i))
        cls.docs = _course_docs()

    def _is_tanzil_run(self, run):
        words = run.split(" ")
        for k, i in self.first.get(words[0], ()):
            if self.lines[k][i:i + len(words)] == words:
                return True
        return False

    def test_every_level_is_complete_and_validated(self):
        _course, res = CK.check_course(QUR)
        self.assertEqual(res.errors, [])
        expect_units = {"Q1": 5, "Q2": 6, "Q3": 6, "Q4": 6}
        total = 0
        for lvl, units in expect_units.items():
            s = res.levels[lvl]
            self.assertTrue(s["complete"], (lvl, s["errors"][:10]))
            self.assertEqual(s["fail"], 0, lvl)
            self.assertEqual(s["flag"], 0, lvl)
            self.assertEqual(s["units"], units, lvl)
            self.assertEqual(s["tests"], units, lvl)
            self.assertGreaterEqual(s["exams"], 1, lvl)
            total += s["items"]
        self.assertGreaterEqual(total, 750)
        self.assertEqual(C.live_levels("qur"), ["Q1", "Q2", "Q3", "Q4"])

    def test_every_quran_string_matches_tanzil_byte_for_byte(self):
        """Every Arabic run in every string of every course file is either a
        whole-word Tanzil sequence (byte-exact) or a short Qaida drill: a letter
        list, letter names, or at most 6 letters in at most 3 pieces."""
        names = set("ألف باء تاء ثاء جيم حاء خاء دال ذال راء زاي سين شين صاد ضاد طاء ظاء "
                    "عين غين فاء قاف كاف لام ميم نون واو هاء همزة ياء".split())
        checked_quran = 0
        for rel, doc in self.docs:
            for s in _strings(doc):
                for run in AR_RUN.findall(s):
                    toks = run.split(" ")
                    letters = len(AR_LETTER.findall(run))
                    drill = (letters <= 6 and len(toks) <= 3) or all(t in names for t in toks) or \
                        all(len(AR_LETTER.findall(t)) <= 1 for t in toks)
                    if drill:
                        continue
                    self.assertTrue(self._is_tanzil_run(run), (rel, run))
                    checked_quran += 1
        self.assertGreater(checked_quran, 800)

    def test_every_quran_reference_is_exact(self):
        n = 0
        for rel, doc in self.docs:
            for _les, it in _items(doc):
                refs = [(it.get("quran"), it.get("target"))]
                if it.get("example"):
                    refs.append((it["example"].get("quran"), it["example"].get("target")))
                for ref, tgt in refs:
                    if ref is None:
                        continue
                    ws = self.lines[(ref["s"], ref["a"])]
                    exact = " ".join(ws[ref["w"][0]:ref["w"][1] + 1]) if "w" in ref else self.ayat[(ref["s"], ref["a"])]
                    self.assertEqual(tgt.encode("utf-8"), exact.encode("utf-8"), (rel, it["id"]))
                    n += 1
                # Quran words/ayat never appear without a reference
                if it["type"] in ("word", "ayah"):
                    self.assertIsNotNone(it.get("quran"), it["id"])
        self.assertGreater(n, 420)

    def test_short_surahs_are_complete_and_in_order(self):
        seen = {}
        for rel, doc in self.docs:
            if not rel.startswith("Q4/unit"):
                continue
            for les, it in _items(doc):
                if les["kind"] == "ayat":
                    seen.setdefault(it["quran"]["s"], []).append(it["quran"]["a"])
        self.assertEqual(sorted(seen), [1] + list(range(93, 115)))
        for s, ayat in seen.items():
            n = max(a for (ss, a) in self.ayat if ss == s)
            self.assertEqual(ayat, list(range(1, n + 1)), s)

    def test_no_quran_meaning_is_written(self):
        for rel, doc in self.docs:
            for _les, it in _items(doc):
                if it["type"] == "ayah":
                    for k in ("bn", "en", "meaning"):
                        self.assertNotIn(k, it, (rel, it["id"]))
                if it["type"] == "word":
                    labels = set(Q.RULE_LABELS.values())
                    self.assertIn((it["bn"], it["en"]), labels, (rel, it["id"]))
                if it.get("example"):
                    self.assertNotIn("bn", it["example"])
                    self.assertNotIn("en", it["example"])

    def test_pronunciation_is_the_rule_engine_and_under_review(self):
        n = 0
        for rel, doc in self.docs:
            for _les, it in _items(doc):
                if it["type"] in ("word", "ayah"):
                    r = quran_pron.transliterate(it["target"])
                    self.assertEqual(it["pron_bn"], r["bn"], (rel, it["id"]))
                    if it.get("rule"):
                        self.assertIn(it["rule"], r["rules"], (rel, it["id"]))
                    n += 1
        self.assertGreater(n, 400)
        with open(os.path.join(QUR, "reviewed.json"), encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["reviewed"], {})          # no false review claim
        course = json.load(open(os.path.join(QUR, "course.json"), encoding="utf-8"))
        self.assertEqual(course["pron_review"]["bn"], "যাচাই চলছে")

    def test_tajweed_covers_the_core_rules(self):
        rules = set()
        for rel, doc in self.docs:
            if rel.startswith("Q3/unit"):
                for _les, it in _items(doc):
                    rules.add(it.get("rule"))
        for r in ("izhar", "idgham_ghunnah", "idgham_no_ghunnah", "iqlab", "ikhfa", "izhar_shafawi", "idgham_shafawi",
                  "ikhfa_shafawi", "ghunnah", "qalqalah", "qalqalah_kubra", "lam_qamariyya", "lam_shamsiyya",
                  "lam_jalala_tafkhim", "lam_jalala_tarqiq", "ra_tafkhim", "ra_tarqiq", "madd_tabii", "madd_muttasil",
                  "madd_munfasil", "madd_lazim", "madd_arid", "waqf"):
            self.assertIn(r, rules)

    def test_qaida_has_all_29_letters_with_makhraj_and_shapes(self):
        letters = {}
        for rel, doc in self.docs:
            if rel.startswith("Q1/unit"):
                for les, it in _items(doc):
                    if les["kind"] == "letters" and it.get("forms"):
                        letters[it["target"]] = it
        self.assertEqual(len(letters), 29)
        for ch, it in letters.items():
            self.assertIn("মাখরাজ", it["note"]["bn"])
            self.assertIn("akhraj", it["note"]["en"])
            self.assertEqual(it["write_mode"], "trace")
            self.assertEqual(it["forms"]["isolated"], ch)

    def test_free_no_ads_no_certificate_claim(self):
        course = json.load(open(os.path.join(QUR, "course.json"), encoding="utf-8"))
        self.assertTrue(course["free"])
        self.assertFalse(course["ads"])
        self.assertIn("not a certificate", course["practice_label"]["en"])
        for rel, doc in self.docs:
            if doc.get("format") == "assisto.lp.exam/1":
                self.assertIn("not a certificate", doc["label"]["en"])
                self.assertIn("not a replacement for a teacher", doc["label"]["en"])
        txt = json.dumps([d for _r, d in self.docs], ensure_ascii=False).lower()
        for bad in ("certified", "ijazah granted", "সনদ দেওয়া"):
            self.assertNotIn(bad, txt)

    def test_arabic_inside_bangla_or_english_text_is_bidi_isolated(self):
        """Owner 25 Dec (inbox 020, mockup 71): a letter range inside Bangla text
        must read ا → خ — every Arabic run in a mixed string sits in an FSI…PDI
        isolate (pure Arabic strings are left exactly as they are)."""
        mixed = 0
        for rel, doc in self.docs:
            for s in _strings(doc):
                if not AR_RUN.search(s) or not re.search(r"[A-Za-z\u0980-\u09FF]", s):
                    continue
                mixed += 1
                outside = re.sub("\u2068[^\u2069]*\u2069", "", s)
                self.assertIsNone(AR_RUN.search(outside), (rel, s[:60]))
        self.assertGreater(mixed, 300)
        u = json.load(open(os.path.join(QUR, "Q1", "unit-01.json"), encoding="utf-8"))
        self.assertEqual(u["title"]["bn"], "হরফ \u2068ا\u2069–\u2068خ\u2069")

    def test_letters_have_no_audio_and_never_a_machine_voice(self):
        """Owner 25 Dec (inbox 020): letter audio stays OFF until a licensed human
        qari recording exists; Quran words/ayat only the licensed recitation."""
        for rel, doc in self.docs:
            for _les, it in _items(doc):
                kind = (it.get("audio") or {}).get("kind")
                if it["type"] in ("letter", "sound"):
                    self.assertEqual(kind, "none", (rel, it["id"]))
                else:
                    self.assertEqual(kind, "qf_ayah", (rel, it["id"]))
                self.assertNotIn("tts", it)
        course = json.load(open(os.path.join(QUR, "course.json"), encoding="utf-8"))
        self.assertEqual(course["audio"]["engine"], "licensed_recitation")
        self.assertIn("machine voice is not used", course["audio"]["licence_en"])

    def test_quranenc_source_line_names_quranenc_once(self):
        """Owner 25 Dec (inbox 020, mockup 74): no doubled 'QuranEnc.com' — the app line
        is 'publisher · QuranEnc.com · version', so publishers never carry it."""
        from core import quran_bilingual as QB
        for key, book in QB.QE_BOOKS.items():
            self.assertNotIn("QuranEnc", book["publisher"], key)

    def test_files_equal_the_generator_output(self):
        gen = os.path.join(REPO, "tools", "quranshikhi", "gen_course.py")
        r = subprocess.run([sys.executable, gen, "--check"], capture_output=True, text=True, timeout=900)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


# ----------------------------------------------------------------- validator refusals
class QuranValidatorTests(SimpleTestCase):
    def _rec(self):
        return {"errors": [], "flags": [], "state": "ok"}

    def _item(self, **kw):
        b = C.bundle("qur")
        base = dict(b["items"][kw.pop("_from")])
        base.update(kw)
        return base

    def _check(self, it):
        rec = self._rec()
        Q.check_item("qur", it, None, set(), rec)
        return rec["errors"]

    def test_shipped_items_pass(self):
        for iid in ("qur-q1-u01-ba", "qur-q4-u01-s112a1", "qur-q3-u01-iqlab1", "qur-q2-u01-fa-ba"):
            self.assertEqual(self._check(self._item(_from=iid)), [], iid)

    def test_one_changed_haraka_fails(self):
        it = self._item(_from="qur-q4-u01-s112a1")
        it["target"] = it["target"].replace("قُلْ", "قَلْ")
        self.assertTrue(any("byte-for-byte" in e for e in self._check(it)))

    def test_wrong_reference_fails(self):
        it = self._item(_from="qur-q4-u01-s112a1")
        it["quran"] = {"s": 112, "a": 2}
        self.assertTrue(any("byte-for-byte" in e for e in self._check(it)))
        it["quran"] = {"s": 115, "a": 1}
        self.assertTrue(any("Quran reference" in e for e in self._check(it)))

    def test_written_ayah_meaning_fails(self):
        it = self._item(_from="qur-q4-u01-s112a1", bn="বলুন, তিনি আল্লাহ, এক", en="Say, He is Allah, One")
        self.assertTrue(any("no written meaning" in e for e in self._check(it)))

    def test_free_text_word_label_fails(self):
        it = self._item(_from="qur-q3-u01-iqlab1", bn="গুনাহ", en="sin")
        self.assertTrue(any("fixed rule label" in e for e in self._check(it)))

    def test_hand_written_quran_phrase_fails(self):
        # a drill may not carry Quran text: longer Arabic must be a Tanzil reference
        it = self._item(_from="qur-q1-u01-ba", target="قل هو الله احد")
        self.assertTrue(any("drill too long" in e for e in self._check(it)))
        exact = Q.ref_text({"s": 112, "a": 1, "w": [4, 7]})
        self.assertIsNone(Q.arabic_string_problem("ঠিক: " + exact))
        self.assertIsNotNone(Q.arabic_string_problem("ভুল: " + exact.replace("ٌ", "ُ")))     # one haraka changed
        # typed by hand (shadda/fatha in the other order — looks identical on screen): refused
        self.assertIsNotNone(Q.arabic_string_problem("قُلْ هُوَ ٱللَّهُ أَحَدٌ"))

    def test_pronunciation_not_from_the_engine_fails(self):
        it = self._item(_from="qur-q4-u01-s112a1", pron_bn="কুল হুয়াল্লাহু আহাদ")
        self.assertTrue(any("rule-based engine" in e for e in self._check(it)))

    def test_rule_the_text_does_not_show_fails(self):
        it = self._item(_from="qur-q3-u01-iqlab1", rule="madd_lazim", bn=Q.RULE_LABELS["madd_lazim"][0],
                        en=Q.RULE_LABELS["madd_lazim"][1])
        self.assertTrue(any("not shown by the engine" in e for e in self._check(it)))

    def test_changed_tanzil_file_is_refused(self):
        bad = os.path.join(self._tmpdir(), "q.txt.gz")
        with gzip.open(bad, "wb") as fh:
            fh.write("1|1|بِسْمِ\n".encode("utf-8"))
        Q.tanzil.cache_clear()
        Q._word_index.cache_clear()
        Q.is_tanzil_sequence.cache_clear()
        Q._split_lines.cache_clear()
        Q.arabic_string_problem.cache_clear()
        try:
            with mock.patch.dict(os.environ, {"QURAN_UTHMANI_PATH": bad}):
                with self.assertRaises(Q.TanzilError):
                    Q.tanzil()
        finally:
            Q.tanzil.cache_clear()
            Q._word_index.cache_clear()
            Q.is_tanzil_sequence.cache_clear()
            Q._split_lines.cache_clear()
            Q.arabic_string_problem.cache_clear()

    def _tmpdir(self):
        import shutil
        import tempfile
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        return d


# ----------------------------------------------------------------- engine logic
class QuranEngineLogicTests(SimpleTestCase):
    def test_speak_letters_only_with_one_bangla_tip(self):
        r = Q.pron_score("قُلْ هُوَ ٱللَّهُ أَحَدٌ", "قل هو الله احد")
        self.assertEqual(r["pct"], 100)
        self.assertIsNone(r["tip"])
        r = Q.pron_score("قُلْ هُوَ ٱللَّهُ أَحَدٌ", "كل هو الله احد")
        self.assertLess(r["pct"], 100)
        self.assertIn("ق", r["tip"]["bn"])
        r = Q.pron_score("حاء", "هاء")
        self.assertLess(r["pct"], C.SPEAK_PASS)
        self.assertTrue(r["tip"]["bn"].lstrip("\u2068").startswith("ح"))   # Arabic is bidi-isolated in Bangla text
        r = Q.pron_score("باء", "")
        self.assertEqual(r["pct"], 0)
        self.assertEqual(r["tip"]["id"], "nothing")
        # a letter is read by its NAME
        r = Q.pron_score("باء", "با", also=["ب"])
        self.assertGreaterEqual(r["pct"], C.SPEAK_PASS)

    def test_trace_and_tiles_write_checks(self):
        self.assertTrue(Q.trace_check({"trace": 85, "strokes": 2})["ok"])
        self.assertFalse(Q.trace_check({"trace": 85, "strokes": 0})["ok"])
        self.assertFalse(Q.trace_check({"trace": 40, "strokes": 3})["ok"])
        self.assertFalse(Q.trace_check("85")["ok"])
        it = {"id": "x", "type": "ayah", "target": "قُلْ هُوَ ٱللَّهُ أَحَدٌ"}
        self.assertEqual(Q.tiles(it), ["قُلْ", "هُوَ", "ٱللَّهُ", "أَحَدٌ"])
        self.assertTrue(Q.tiles_check(it, ["قُلْ", "هُوَ", "ٱللَّهُ", "أَحَدٌ"])["ok"])
        self.assertFalse(Q.tiles_check(it, ["هُوَ", "قُلْ", "ٱللَّهُ", "أَحَدٌ"])["ok"])
        sh = Q.shuffled_tiles(it, "u1")
        self.assertNotEqual(sh, Q.tiles(it))
        self.assertEqual(sorted(sh), sorted(Q.tiles(it)))
        # a pause mark stays with its word
        it2 = {"id": "y", "type": "ayah", "target": "وَٱلزَّكَوٰةَ ۚ وَذَٰلِكَ"}
        self.assertEqual(Q.tiles(it2), ["وَٱلزَّكَوٰةَ ۚ", "وَذَٰلِكَ"])
        w = {"id": "z", "type": "word", "target": "قُلْ"}
        self.assertEqual(Q.tiles(w), ["قُ", "لْ"])

    def test_reading_quick_check_is_server_derivable(self):
        b = C.bundle("qur")
        it = b["items"]["qur-q4-u01-s1a2"]
        opts, key = C.quick_check(b, it, "u7")
        self.assertEqual(opts[key]["bn"], it["pron_bn"])
        self.assertEqual(len({o["bn"] for o in opts}), len(opts))
        self.assertEqual(C.quick_check(b, it, "u7"), (opts, key))
        letter = b["items"]["qur-q1-u01-ba"]
        opts, key = C.quick_check(b, letter, "u7")
        self.assertEqual(opts[key]["bn"], letter["bn"])

    def test_surah_recitation_coverage(self):
        b = C.bundle("qur")
        les = b["lessons"]["qur-q4-u01-l05"]
        fatiha = ("بسم الله الرحمن الرحيم الحمد لله رب العالمين الرحمن الرحيم مالك يوم الدين اياك نعبد واياك نستعين "
                  "اهدنا الصراط المستقيم صراط الذين انعمت عليهم غير المغضوب عليهم ولا الضالين")
        r = C.task_check(les, fatiha)
        self.assertEqual(r["hits"][0], True)
        self.assertFalse(any(r["hits"][1:]))
        r = C.task_check(les, "بسم الله الرحمن الرحيم")
        self.assertFalse(r["hits"][0])                   # one ayah is not the whole surah

    def test_german_engine_unchanged(self):
        de = C.bundle("de")
        it = de["items"]["de-a1-u01-a01"]
        self.assertTrue(C.write_card(de, it, "A")["ok"])
        self.assertEqual(C.speak_card(de, it, "Apfel")["pct"], 100)
        self.assertNotIn("check_kind", C.public_item(de, it, "u1"))


# ----------------------------------------------------------------- API
def _learner(n):
    return User.objects.create_user(name="Quran learner %d" % n, phone="+88017110190%02d" % n, password="pw12345!")


def _api(u):
    c = APIClient()
    c.force_authenticate(u)
    return c


@mock.patch("core.lp_service.flag_on", return_value=True)
class QuranTeachApiTests(TestCase):
    def setUp(self):
        C._cache.clear()
        self.addCleanup(C._cache.clear)
        prem = mock.patch("core.lp_service.is_premium", return_value=False)
        self.premium = prem.start()
        self.addCleanup(prem.stop)
        self.u = _learner(1)
        self.c = _api(self.u)
        self.b = C.bundle("qur")

    def _key(self, iid):
        return C.quick_check(self.b, self.b["items"][iid], "u%s" % self.u.pk)[1]

    def _pass_card(self, lid, it):
        iid = it["id"]
        src = self.b["items"][iid]
        r1 = self.c.post(V + "/card", {"lesson_id": lid, "item_id": iid, "mode": "check", "value": self._key(iid)},
                         format="json").json()
        if src.get("write_mode") == "trace":
            w = {"trace": 88, "strokes": 2}
        else:
            w = Q.tiles(src)
        r2 = self.c.post(V + "/card", {"lesson_id": lid, "item_id": iid, "mode": "write", "value": w}, format="json").json()
        r3 = self.c.post(V + "/card", {"lesson_id": lid, "item_id": iid, "mode": "speak", "value": src.get("say") or src["target"]},
                         format="json").json()
        self.assertTrue(r1["ok"] and r2["ok"] and r3["ok"], (iid, r1, r2, r3))
        return r3

    def _finish(self, lid):
        les = self.c.get(V + "/lesson/" + lid)
        self.assertEqual(les.status_code, 200, les.content[:300])
        les = les.json()
        last = None
        for it in les["items"]:
            last = self._pass_card(lid, it)
        for q in les["exercises"]:
            src = next(x for x in self.b["lessons"][lid]["exercises"] if x["id"] == q["id"])
            last = self.c.post(V + "/exercise", {"lesson_id": lid, "ex_id": q["id"], "answer": src["answer"]},
                               format="json").json()
        if les["kind"] == "speaking":
            text = " ".join(a for c in self.b["lessons"][lid]["checks"] for a in c["any"])
            last = self.c.post(V + "/task", {"lesson_id": lid, "text": text}, format="json").json()
        self.assertTrue(last["lesson"]["done"], last)
        return les

    def test_catalog_lists_quran_shikhi_all_levels(self, _f):
        cat = self.c.get(V + "/catalog").json()
        q = next(x for x in cat["courses"] if x["lang"] == "qur")
        self.assertEqual([lv["id"] for lv in q["levels"]], ["Q1", "Q2", "Q3", "Q4"])
        self.assertEqual(q["script"], "arabic")

    def test_lesson_payload_is_honest_and_leaks_no_key(self, _f):
        les = self.c.get(V + "/lesson/qur-q1-u01-l01").json()
        self.assertTrue(les["rtl"])
        self.assertIn("শিক্ষকের বিকল্প নয়", les["speak_note"]["bn"])
        self.assertEqual(les["pron_review"]["bn"], "যাচাই চলছে")
        self.assertEqual(les["stt_locale"], "ar-SA")
        it = les["items"][1]
        self.assertEqual(it["target"], "ب")
        self.assertEqual(it["pron_review"], "under_review")
        self.assertEqual(it["check_kind"], "letter")
        self.assertEqual(it["write_mode"], "trace")
        self.assertEqual(it["audio"]["kind"], "none")       # no unlicensed letter audio, no machine voice
        self.assertNotIn('"answer"', json.dumps(les["items"]) + json.dumps(les["exercises"]))

    def test_card_passes_only_on_the_servers_checks(self, _f):
        lid = "qur-q1-u01-l01"
        les = self.c.get(V + "/lesson/" + lid).json()
        it = les["items"][1]
        key = self._key(it["id"])
        r = self.c.post(V + "/card", {"lesson_id": lid, "item_id": it["id"], "mode": "check",
                                      "value": (key + 1) % len(it["check"])}, format="json").json()
        self.assertFalse(r["ok"])
        r = self.c.post(V + "/card", {"lesson_id": lid, "item_id": it["id"], "mode": "write",
                                      "value": {"trace": 30, "strokes": 1}}, format="json").json()
        self.assertFalse(r["ok"])
        r = self.c.post(V + "/card", {"lesson_id": lid, "item_id": it["id"], "mode": "speak", "value": "تاء"},
                        format="json").json()
        self.assertFalse(r["ok"])
        self.assertTrue(r["tip"]["bn"])
        self.assertFalse(r["card_passed"])
        self.assertEqual(self.c.get(V + "/mistakes/qur").json()["count"], 1)
        done = self._pass_card(lid, it)
        self.assertTrue(done["card_passed"])

    def test_lessons_in_order_free_course_and_unit_test_gate(self, _f):
        p = self.c.get(V + "/path/qur/Q1").json()
        self.assertIsNone(p["gates"]["free_lessons_left_today"])     # free course: no daily limit
        self.assertTrue(p["gates"]["free_course"])
        self.assertEqual(self.c.get(V + "/lesson/qur-q1-u01-l02").status_code, 403)
        self._finish("qur-q1-u01-l01")
        self._finish("qur-q1-u01-l02")
        # a free-plan learner would be stopped after 2 lessons of a paid course — not here
        les3 = self._finish("qur-q1-u01-l03")
        word = next(i for i in les3["items"] if i["write_mode"] == "tiles")
        self.assertEqual(word["check_kind"], "pron")
        self.assertIn("quran", word)
        self.assertNotIn("meaning", word)
        self.assertEqual(self.c.post(V + "/test/qur-q1-u01/start").status_code, 403)   # speaking lesson not done
        self._finish("qur-q1-u01-l04")
        r = self.c.post(V + "/test/qur-q1-u01/start")
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("answer", json.dumps(r.json()["questions"]))
        # the paid course's free lessons were not used by Quran lessons
        de = self.c.get(V + "/path/de/A1").json()
        self.assertEqual(de["gates"]["free_lessons_left_today"], 2)

    def test_ayah_cards_carry_no_written_meaning(self, _f):
        from core.models import LtLesson
        LtLesson.objects.create(user=self.u, lang="qur", level="Q4", lesson_id="qur-q4-u01-l02",
                                data={"cards": {}, "ex": {}, "task": None})
        les = self.c.get(V + "/lesson/qur-q4-u01-l02").json()
        for it in les["items"]:
            self.assertEqual(it["type"], "ayah")
            self.assertNotIn("bn", it)
            self.assertNotIn("en", it)
            self.assertEqual(it["audio"]["kind"], "qf_ayah")
            self.assertEqual(sorted(it["tiles"]), sorted(Q.tiles(self.b["items"][it["id"]])))

    def test_quran_free_in_full_while_languages_keep_free_first_level(self, _f):
        """Both plan rules at once: Quran Shikhi is free in full (every level, no
        daily limit, owner 3 Nov); a language course keeps main's 'free = the
        first level' (a higher level needs Premium, vision doc I)."""
        from core import lp_teach as T
        qur = C.bundle("qur")["course"]
        de = C.bundle("de")["course"]
        for lvl in ("Q1", "Q2", "Q3", "Q4"):
            self.assertFalse(T.level_needs_premium(qur, lvl), lvl)
        self.assertFalse(T.level_needs_premium(de, de["levels"][0]))
        self.assertTrue(T.level_needs_premium(de, de["levels"][1]))
        # a free-plan learner opens a Q4 (last level) lesson: no Premium wall
        p = self.c.get(V + "/path/qur/Q4").json()
        self.assertFalse(p["gates"]["level_premium"])
        self.assertTrue(all(not lv["locked"] for lv in p["levels"]))
        self.assertEqual(self.c.get(V + "/lesson/qur-q4-u01-l01").status_code, 200)
        # the German second level stays Premium for the same learner
        if de["levels"][1] in C.live_levels("de"):
            p = self.c.get(V + "/path/de/%s" % de["levels"][1]).json()
            self.assertTrue(p["gates"]["level_premium"])

    def test_another_learner_sees_nothing(self, _f):
        self._finish("qur-q1-u01-l01")
        other = _api(_learner(2))
        self.assertEqual(other.get(V + "/mistakes/qur").json()["count"], 0)
        p = other.get(V + "/path/qur/Q1").json()
        self.assertEqual(p["units"][0]["lessons"][0]["state"], "open")

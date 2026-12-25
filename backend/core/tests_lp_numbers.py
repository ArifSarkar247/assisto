"""lpteach — spoken numbers in the speech check (lp_numbers + lp_course.pron_score).

The phone's speech-to-text writes digits ("25", "16", "01711 234567") while a
card says "twenty-five", "fünfundzwanzig", "the sixteenth of December",
"null eins sieben null": both sides are normalised the same way before they
are compared, so a learner who said it right is not marked wrong. A wrong
number is still wrong. Pure logic, no network."""
from django.test import SimpleTestCase

from core.logic import lp_course as C
from core.logic import lp_numbers as N


class CanonTests(SimpleTestCase):
    def c(self, s):
        return N.canon(s.split())[0]

    def test_english_number_words_and_digits_meet(self):
        self.assertEqual(self.c("twenty five"), ["25"])
        self.assertEqual(self.c("one hundred and fifty taka"), ["150", "taka"])
        self.assertEqual(self.c("two thousand five hundred"), ["2500"])
        self.assertEqual(self.c("double five"), ["55"])
        self.assertEqual(self.c("zero one seven one one two three"), self.c("01711 23"))

    def test_german_compounds_and_digit_by_digit(self):
        self.assertEqual(self.c("fünfundzwanzig"), ["25"])
        self.assertEqual(self.c("zweihundertfünfzig"), ["250"])
        self.assertEqual(self.c("dreitausend"), ["3000"])
        self.assertEqual(self.c("null eins sieben null"), ["0170"])
        self.assertEqual(self.c("ein apfel"), ["ein", "apfel"])     # the article stays a word

    def test_ordinals_and_simple_dates(self):
        self.assertEqual(self.c("the 16th of december"), ["16", "december"])
        self.assertEqual(self.c("sixteenth of december"), ["16", "december"])
        self.assertEqual(self.c("twenty first"), ["21"])
        self.assertEqual(self.c("am sechzehnten dezember"), ["am", "16", "dezember"])
        self.assertEqual(self.c("die achte klasse"), ["die", "8", "klasse"])
        self.assertEqual(self.c("am zwanzigsten mai"), ["am", "20", "mai"])

    def test_groups_cover_every_input_word(self):
        toks = "victory day is on the sixteenth of december".split()
        _out, groups = N.canon(toks)
        self.assertEqual(sorted(i for g in groups for i in g), list(range(len(toks))))


class PronScoreNumberTests(SimpleTestCase):
    def test_english_digits_count_as_said(self):
        self.assertEqual(C.pron_score("It is twenty-five taka.", "it is 25 taka")["pct"], 100)
        self.assertEqual(C.pron_score("Victory Day is on the sixteenth of December.",
                                      "victory day is on 16 december")["pct"], 100)
        self.assertEqual(C.pron_score("My number is zero one seven one one, two three four.",
                                      "my number is 01711 234")["pct"], 100)

    def test_german_digits_count_as_said(self):
        self.assertEqual(C.pron_score("Es kostet fünfundzwanzig Euro.", "es kostet 25 euro")["pct"], 100)
        self.assertEqual(C.pron_score("Ich bin zweiundzwanzig Jahre alt.", "ich bin 22 jahre alt")["pct"], 100)
        self.assertEqual(C.pron_score("Meine Nummer ist null eins sieben null.", "meine nummer ist 0170")["pct"], 100)

    def test_a_wrong_number_is_still_wrong_and_words_keep_their_shape(self):
        r = C.pron_score("It is twenty-five taka.", "it is 24 taka")
        self.assertLess(r["pct"], 100)
        self.assertEqual([w["w"] for w in r["words"]], ["it", "is", "twenty", "five", "taka"])
        self.assertEqual([w["ok"] for w in r["words"]], [True, True, False, False, True])
        self.assertLess(C.pron_score("Es kostet fünfundzwanzig Euro.", "es kostet 52 euro")["pct"], 100)

    def test_every_card_still_scores_100_when_said_exactly(self):
        for lang in ("de", "en"):
            b = C.bundle(lang)
            for iid, it in b["items"].items():
                self.assertEqual(C.pron_score(C.say_text(it), C.say_text(it))["pct"], 100, iid)

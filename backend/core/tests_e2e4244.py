"""e2e-42-44: bugs the wedding RSVP / farmer mode E2E work found (backend part).

1. a crop-photo answer could carry a spray dose ("Mancozeb 2 g per litre"):
   the crop prompt forbids it but nothing enforced it -> postprocess drops
   every farm-chemical amount for purpose "crop" and says so.
"""
from django.test import SimpleTestCase

from core.logic import chat_vision as CV


class CropDoseTests(SimpleTestCase):
    def _pp(self, answer, lang="bn", purpose="crop"):
        return CV.postprocess({"kind": "plant", "answer": answer}, lang=lang, purpose=purpose)

    def test_bangla_spray_dose_removed(self):
        a = ("পাতায় বাদামি দাগ — সম্ভবত ব্লাস্ট রোগ। আক্রান্ত পাতা তুলে ফেলুন। "
             "ট্রাইসাইক্লাজোল ০.৬ গ্রাম প্রতি লিটার পানিতে মিশিয়ে স্প্রে করুন। জমিতে পানি ধরে রাখুন।")
        out = self._pp(a)
        self.assertNotIn("০.৬", out["answer"])
        self.assertNotIn("প্রতি লিটার", out["answer"])
        self.assertIn("ব্লাস্ট", out["answer"])
        self.assertIn("জমিতে পানি ধরে রাখুন", out["answer"])
        self.assertIn(CV.FARM_DOSE_REMOVED["bn"], out["answer"])
        self.assertEqual(out["doses_removed"], 1)

    def test_english_mix_ratio_removed(self):
        out = self._pp("Likely leaf blight. Spray mancozeb at 2 g/L every 7 days. "
                       "Remove infected leaves.", lang="en")
        self.assertNotIn("2 g", out["answer"])
        self.assertIn("Remove infected leaves.", out["answer"])
        self.assertIn(CV.FARM_DOSE_REMOVED["en"], out["answer"])

    def test_no_dose_untouched(self):
        a = "পাতায় হলুদ দাগ — নাইট্রোজেনের ঘাটতি হতে পারে। ৭ দিন পর আবার দেখুন।"
        out = self._pp(a)
        self.assertEqual(out["answer"], a)
        self.assertEqual(out["doses_removed"], 0)

    def test_other_purposes_unchanged(self):
        a = "Rice and dal, about 2 g of salt."
        self.assertEqual(self._pp(a, lang="en", purpose="food")["answer"], a)
        self.assertEqual(self._pp(a, lang="en", purpose="")["answer"], a)

"""router-5-6 (owner orders 033/034): MEASURE real output tokens (thinking
included), the cut-off rate and sample answers for the price audit — OWNER-RUN
ONLY, and only after the owner's own yes (it spends real money, at most $1).

  cd /home/ubuntu/assisto/backend
  ../.venv/bin/python manage.py ai_price_sample                 # dry run (default): plan + cost, no call
  ../.venv/bin/python manage.py ai_price_sample --confirm-spend # the real run, hard cap $1.00

* Fixed made-up Bangla sample prompts (no user data), about 10 per feature:
  the medium-slot features on claude-sonnet-5-6, the three 1-credit replies
  on claude-haiku-5-5, at LOW effort, with the feature's own max_tokens and
  the exact request body the router builds (core.ai.anthropic_request).
* HARD SPEND CAP: before anything is sent, every planned call is priced at
  its WORST case (input counted high + the whole max_tokens ceiling at the
  output price); prompts are taken per feature only while the total stays
  <= $1.00 (an equal share per feature first). The cap cannot be raised. The
  real cost is added up after each call and the run stops before a call that
  could pass the cap.
* Records per call: input / output tokens (output includes thinking), stop
  reason (max_tokens = a cut answer), cost; writes a JSON report with the
  answers for a quality check (--out). Nothing is stored in the database and
  nobody is charged credits.
* REFUSES to run in tests, in CI, without a terminal (so never from cron),
  without --confirm-spend, or without the Anthropic key.
"""
import json
import os
import sys
import time

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

HARD_CAP_USD = 1.00
EFFORT = "low"

# feature id (core.ai_price_audit) -> (model, short instruction like the
# product's, 10 fixed Bangla sample inputs)
_CHAT = ("নিচের প্রশ্নের বিস্তারিত উত্তর দিন: আগে ছোট সারাংশ, তারপর নম্বর দেওয়া ধাপ, শেষে পরের ধাপ।",
         ["বিকাশে ভুল নম্বরে টাকা চলে গেছে, এখন কী করব?",
          "ঢাকায় মাসে ২৫ হাজার টাকা আয়ে কীভাবে সঞ্চয় শুরু করব?",
          "বাড়িওয়ালা হঠাৎ ভাড়া ৩ হাজার টাকা বাড়াতে চাইছেন, কী বলব?",
          "ছোট দোকানের হিসাব রাখার সহজ উপায় কী?",
          "বাচ্চার জ্বর ১০২ ডিগ্রি, ডাক্তারের কাছে যাওয়ার আগে কী করব?",
          "পাসপোর্ট নবায়নের ধাপগুলো কী কী?",
          "অনলাইনে চাকরির প্রতারণা কীভাবে চিনব?",
          "বিদ্যুৎ বিল হঠাৎ দ্বিগুণ এসেছে, কোথায় অভিযোগ করব?",
          "মোবাইল ফোন চুরি হলে প্রথম এক ঘণ্টায় কী করা উচিত?",
          "নতুন ব্যবসার জন্য ট্রেড লাইসেন্স কীভাবে করব?"])
_JOBS = ("এই তথ্য থেকে বাংলাদেশের চাকরির জন্য এক পাতার CV লিখুন।",
         ["নাম রাকিব, BBA (হিসাববিজ্ঞান), ২ বছর জুনিয়র অ্যাকাউন্ট্যান্ট, Tally ও Excel জানে।",
          "নাম সুমি, CSE স্নাতক, ১ বছর Flutter ডেভেলপার, ২টি অ্যাপ Play Store-এ।",
          "নাম করিম, ডিপ্লোমা ইলেকট্রিক্যাল, ৪ বছর কারখানায় মেইনটেন্যান্স।",
          "নাম নাসরিন, MBA মার্কেটিং, ৩ বছর সেলস এক্সিকিউটিভ, লক্ষ্য পূরণে পুরস্কার।",
          "নাম তানভীর, HSC, ৫ বছর ডেলিভারি সুপারভাইজার, ১২ জনের দল চালায়।",
          "নাম মিতু, ইংরেজিতে অনার্স, ২ বছর স্কুলে শিক্ষকতা, IELTS ৭।",
          "নাম জাহিদ, ফার্মেসি স্নাতক, ১ বছর ওষুধ কোম্পানিতে মেডিকেল রিপ্রেজেন্টেটিভ।",
          "নাম রুমা, গার্মেন্টসে ৬ বছর কোয়ালিটি ইন্সপেক্টর, ইংরেজি সাধারণ।",
          "নাম সাকিব, সিভিল ইঞ্জিনিয়ার, ৩ বছর সাইট ইঞ্জিনিয়ার, AutoCAD জানে।",
          "নাম ফারহানা, ব্যাংকিংয়ে ৪ বছর, ক্রেডিট অফিসার, CFA লেভেল ১।"])
_IELTS = ("Check this IELTS Task 2 essay: band estimate and the four criteria, each in English and Bangla.",
          ["Some people think cities should ban cars from the centre. I agree because pollution is "
           "very bad and people can use bus. In Dhaka traffic jam waste many hours every day."] * 10)
_STUDIO = ("এই বিষয়ে একটি আনুষ্ঠানিক চিঠি লিখুন।",
           ["অফিসে দুই দিনের ছুটির আবেদন (পারিবারিক অনুষ্ঠান)।",
            "বাড়িওয়ালাকে পানির লাইন মেরামতের অনুরোধ।",
            "স্কুলে সন্তানের বেতন কমানোর আবেদন।",
            "ব্যাংকে কার্ড হারানোর জানান।",
            "পৌরসভায় রাস্তার বাতি নষ্ট হওয়ার অভিযোগ।",
            "চাকরি থেকে পদত্যাগপত্র (এক মাসের নোটিশ)।",
            "গ্রাহককে দেরিতে ডেলিভারির জন্য দুঃখপ্রকাশ।",
            "কলেজে প্রত্যয়নপত্রের আবেদন।",
            "বিদ্যুৎ অফিসে ভুল বিলের অভিযোগ।",
            "প্রতিবেশীকে উচ্চ শব্দ কমানোর ভদ্র অনুরোধ।"])
_PROPOSAL = ("এই গ্রাহকের জন্য একটি ছোট ব্যবসায়িক প্রস্তাব লিখুন: শিরোনাম, সমস্যা, সমাধান, দাম, সময়।",
             ["রেস্তোরাঁ — অনলাইন অর্ডার ও ডেলিভারি সিস্টেম, বাজেট ৫০ হাজার টাকা।",
              "স্কুল — অভিভাবকদের SMS নোটিশ, ১২০০ ছাত্র।",
              "গার্মেন্টস — কর্মীদের হাজিরা মেশিন, ৩০০ জন।",
              "ফার্মেসি — স্টক ও মেয়াদ হিসাবের সফটওয়্যার।",
              "কোচিং সেন্টার — ফেসবুক বিজ্ঞাপন ৩ মাস।",
              "হাসপাতাল — রোগীর সিরিয়াল অ্যাপ।",
              "কাপড়ের দোকান — পণ্যের ছবি তোলা ও ক্যাটালগ।",
              "ট্রাভেল এজেন্সি — ওয়েবসাইট ও বুকিং ফর্ম।",
              "ডেইরি ফার্ম — গরুর খাবার ও দুধের হিসাব।",
              "বিউটি পার্লার — অ্যাপয়েন্টমেন্ট রিমাইন্ডার।"])
_SHOP = ("আপনি একটি অনলাইন দোকানের পক্ষে গ্রাহককে ২-৪ বাক্যে ভদ্র উত্তর দিন।",
         ["আপু, এই থ্রি-পিসটা কি এখনো আছে? দাম কত?",
          "ঢাকার বাইরে ডেলিভারি চার্জ কত?",
          "অর্ডার দিয়েছি তিন দিন হলো, এখনো পাইনি।",
          "বিকাশে পেমেন্ট করলে কি ছাড় আছে?",
          "সাইজ বদলানো যাবে?",
          "ক্যাশ অন ডেলিভারি হবে?",
          "আজ অর্ডার দিলে কবে পাব?",
          "রং ছবির মতো তো?",
          "দুইটা নিলে দাম কমবে?",
          "দোকানটা কোথায়? সরাসরি আসা যাবে?"])
_CIRCLE = ("এই প্রশ্নের সংক্ষিপ্ত, উপকারী উত্তর দিন (সর্বোচ্চ ৬টি ছোট বাক্য)।",
           ["ঈদের আগে ঢাকা থেকে রাজশাহী যাওয়ার সবচেয়ে ভালো উপায় কী?",
            "বাচ্চাকে প্রথম কবে টিকা দিতে হয়?",
            "বৃষ্টিতে ফোন ভিজে গেলে কী করব?",
            "চালের দাম কমার সম্ভাবনা আছে?",
            "জন্ম নিবন্ধন সংশোধন কোথায় করব?",
            "গ্যাস চুলা থেকে গন্ধ এলে কী করব?",
            "ভালো ঘুমের জন্য কী করা যায়?",
            "বিকাশ পিন ভুলে গেলে কী করব?",
            "শীতে বয়স্কদের কী সতর্কতা নিতে হবে?",
            "ট্রেনের টিকিট অনলাইনে কীভাবে কাটব?"])
SAMPLES = {
    "chat_medium": ("claude-sonnet-5-6",) + _CHAT,
    "jobs_cv": ("claude-sonnet-5-6",) + _JOBS,
    "ielts_writing": ("claude-sonnet-5-6",) + _IELTS,
    "studio": ("claude-sonnet-5-6",) + _STUDIO,
    "crm_proposal": ("claude-sonnet-5-6",) + _PROPOSAL,
    "business_reply": ("claude-haiku-5-5",) + _SHOP,
    "business_ai_reply": ("claude-haiku-5-5",) + _SHOP,
    "circle_ask": ("claude-haiku-5-5",) + _CIRCLE,
}


def refuse_reason(confirm):
    """Why this run must not spend, or '' when it may."""
    env = os.environ
    if (env.get("CI") or env.get("GITHUB_ACTIONS") or "test" in sys.argv[1:2]
            or "settings_test" in (env.get("DJANGO_SETTINGS_MODULE") or "")
            or "settings_ci" in (env.get("DJANGO_SETTINGS_MODULE") or "")
            or getattr(settings, "TESTING", False)):
        return "never in tests / CI"
    if not confirm:
        return "dry run (add --confirm-spend after the owner's yes)"
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        return "needs a terminal (never from cron or a pipe)"
    return ""


def worst_usd(model, in_tokens, max_out, prices):
    from core import ai_price_audit as A
    eff = EFFORT
    return A.call_cost_usd(model, eff, in_tokens, max_out, prices)


def build_plan(prices, per_feature=10, cap=HARD_CAP_USD):
    """[(feature, model, task, sample, max_out, in_tokens, worst_usd)] within
    the cap: an equal share per feature first, then the rest round-robin."""
    from core import ai_price_audit as A
    from core import ai_prompt as P
    sites = {s[0]: s for s in A.SITES}
    sys_tok = A.system_tokens()
    per = {}
    for fid, (model, task, samples) in SAMPLES.items():
        max_out = sites[fid][5]
        rows = []
        for smp in samples[:max(0, int(per_feature))]:
            tin = sys_tok + A._tok(task + "\n\n<data>\n" + smp + "\n</data>") + A.SLACK_TOKENS
            rows.append((fid, model, task, smp, max_out, tin,
                         worst_usd(model, tin, max_out, prices)))
        per[fid] = rows
    share = cap / float(max(1, len(per)))
    plan, spent = [], 0.0
    for fid, rows in per.items():          # equal share per feature
        s = 0.0
        while rows and s + rows[0][6] <= share:
            s += rows[0][6]
            plan.append(rows.pop(0))
        spent += s
    progress = True
    while progress:                         # leftover budget, round-robin
        progress = False
        for fid, rows in per.items():
            if rows and spent + rows[0][6] <= cap:
                spent += rows[0][6]
                plan.append(rows.pop(0))
                progress = True
    assert spent <= cap + 1e-9
    return plan, spent


class Command(BaseCommand):
    help = "Owner-run, <= $1: real output tokens / cut-off rate on Sonnet 5.6 + Haiku 5.5 (dry run by default)."

    def add_arguments(self, parser):
        parser.add_argument("--confirm-spend", action="store_true",
                            help="really call the API (only after the owner's yes); hard cap $1.00")
        parser.add_argument("--per-feature", type=int, default=10)
        parser.add_argument("--out", default="ai_price_sample_report.json")

    def handle(self, *args, **opts):
        from core import ai as AI
        from core import ai_prompt as P
        from core import ai_router as R
        prices = R.cfg().get("prices") or {}
        plan, worst = build_plan(prices, opts["per_feature"])
        counts = {}
        for row in plan:
            counts[row[0]] = counts.get(row[0], 0) + 1
        self.stdout.write("Plan (worst case, before sending): %d calls, at most $%.4f "
                          "(hard cap $%.2f)" % (len(plan), worst, HARD_CAP_USD))
        for fid, n in counts.items():
            self.stdout.write("  %-18s %-18s %2d prompts" % (fid, SAMPLES[fid][0], n))
        why = refuse_reason(opts["confirm_spend"])
        if why:
            self.stdout.write("Nothing sent: %s." % why)
            return
        key = AI.active_api_key()
        if not key:
            raise CommandError("no Anthropic key configured")
        client = AI._anthropic_client(key, 60)
        system = P.system_prompt()
        spent, results = 0.0, []
        for fid, model, task, smp, max_out, tin, w in plan:
            if spent + w > HARD_CAP_USD:
                self.stdout.write("Stopped: the next call could pass the $1 cap.")
                break
            body = AI.anthropic_request(model, system, [{"role": "user", "content": (
                task + "\n\n<data>\n" + smp + "\n</data>")}], max_out, EFFORT)
            t0 = time.monotonic()
            try:
                resp = client.messages.create(**body)
            except Exception as e:  # noqa: BLE001 — record and go on (a failed call is not billed)
                results.append({"feature": fid, "model": model, "error": type(e).__name__})
                continue
            u = resp.usage
            itok, otok = int(u.input_tokens or 0), int(u.output_tokens or 0)
            from core.logic import ai_levels as AL
            p = AL.price_of(model, prices)
            cost = (itok * float(p["in"]) + otok * float(p["out"])) / 1e6
            spent += cost
            text = "".join(getattr(b, "text", "") for b in resp.content
                           if getattr(b, "type", "") == "text")
            results.append({"feature": fid, "model": model, "max_tokens": body["max_tokens"],
                            "answer_cap": max_out, "input_tokens": itok,
                            "output_tokens_incl_thinking": otok,
                            "answer_chars": len(text), "cut": resp.stop_reason == "max_tokens",
                            "cost_usd": round(cost, 6), "latency_ms": int((time.monotonic() - t0) * 1000),
                            "prompt": smp, "answer": text})
        summary = {}
        for r in results:
            s = summary.setdefault(r["feature"], {"calls": 0, "cut": 0, "max_out": 0, "sum_out": 0})
            if "error" in r:
                continue
            s["calls"] += 1
            s["cut"] += int(r["cut"])
            s["max_out"] = max(s["max_out"], r["output_tokens_incl_thinking"])
            s["sum_out"] += r["output_tokens_incl_thinking"]
        with open(opts["out"], "w", encoding="utf-8") as fh:
            json.dump({"spent_usd": round(spent, 4), "summary": summary, "calls": results},
                      fh, ensure_ascii=False, indent=1)
        self.stdout.write("Spent $%.4f. Report: %s" % (spent, opts["out"]))
        for fid, s in summary.items():
            if s["calls"]:
                self.stdout.write("  %-18s calls %2d  cut %d  avg out %d  max out %d" % (
                    fid, s["calls"], s["cut"], s["sum_out"] // s["calls"], s["max_out"]))

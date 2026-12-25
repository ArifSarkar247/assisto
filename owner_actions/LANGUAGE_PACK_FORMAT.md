# Language pack format (Language Partner framework, p2lang, 3 Nov 2026)

> বাংলায় এক লাইনে: প্রতিটি ভাষা একটা JSON ফাইল — ফাইল যোগ করলেই অ্যাপে সেই ভাষার কার্ড চালু হয়; কোড বদলাতে হয় না। ফাইল না থাকলে কার্ডে লেখা থাকে "এই ভাষার পাঠ এখনো যোগ হয়নি" (কোনো প্রতিশ্রুতি নয়)।

**Where:** `backend/core/data/langpacks/<code>.json` — codes in owner order:
`en` English · `ko` Korean · `ja` Japanese · `ar` Arabic · `de` German · `fr` French · `es` Spanish · `zh` Chinese
(card names + exam names live in `backend/core/logic/langpacks.py` `LANGUAGES`; do not change them in a pack).

**How it is used:** `langpacks.load(code)` validates the file (`langpacks.validate`). Invalid → the card shows as not available and `core.tests_p2lang.PackFilesTests` fails with the reason. The app renders everything generically (`app/lib/screens/language_pack_screen.dart`); a pack never needs Dart code. Bangla lives only in the JSON (Dart has zero Bangla literals).

**Rules (owner):** ORIGINAL questions only — never copy official papers (Cambridge/IDP/BC, EPS-TOPIK/TOPIK, JLPT/JFT, Goethe, DELF, DELE, HSK); the validator refuses text with "copyright", "©", "official paper". Every score is an "Assisto practice estimate". Exam names are only for orientation. Every learner-facing string needs `_bn` + `_en` (strict bn/en). Listening sections need licensed `audio_url` (https) on every question — no licensed audio ⇒ no listening section.

## Top level
```json
{
  "format": 1, "lang": "ko", "version": 1,
  "stt_locale": "ko-KR",            // speech-to-text locale for voice + pronunciation
  "level_system": "TOPIK",          // shown next to the level (e.g. CEFR, TOPIK, JLPT, HSK, EPS)
  "levels": [{"id": "1", "en": "TOPIK 1 (estimate)", "bn": "TOPIK ১ (অনুমান)"}, ...],   // low → high
  "placement": {...}, "lessons": [...], "scenarios": [...], "pron": [...], "mock": [...],
  "extras": []                      // optional; "ielts" opens the IELTS module (English only)
}
```

## Question (placement + mock, auto-graded)
```json
{"id": "pl1", "type": "mcq", "skill": "grammar|vocab|reading|listening|writing|speaking",
 "level": "A1",                      // placement only; must be a levels[].id
 "text": "…", "options": ["…", "…"], "answer": 1,
 "explain_bn": "…", "explain_en": "…",
 "audio_url": "https://…"}           // listening only (licensed audio)
```
Answer keys and explanations never reach the app before grading (`public_pack` strips them).

## placement
`{"pass_pct": 60, "questions": [≥ 8 questions]}` — placed level = highest level where every level up to it reached `pass_pct`; weak areas = skills < 60 %.

## lessons (basic → advanced)
```json
{"id": "l_a1_greet", "level": "A1", "title_en": "…", "title_bn": "…",
 "items": [{"kind": "phrase|vocab|grammar|note", "target": "<target language>", "roman": "<optional romanisation>",
            "bn": "<Bangla meaning/explanation>", "en": "<English meaning/explanation>"}],
 "practice": ["<sentence to say — pronunciation check>"]}
```

## scenarios (AI voice role-play; ids fixed: airport, workplace, doctor, renting, shopping)
```json
{"id": "airport", "title_en": "…", "title_bn": "…",
 "ai_role": "<English instructions for the AI — server only>",
 "opening": "<first line in the target language>",
 "goals_en": ["…"], "goals_bn": ["…"],
 "useful": [{"target": "…", "bn": "…", "en": "…"}]}
```

## pron
`{"id": "pr_1", "text": "<target-language sentence>", "tip_bn": "…", "tip_en": "…"}` — scored on the phone by word alignment against speech-to-text (estimate).

## mock (timed test in the exam FORMAT)
```json
{"id": "eps_style_1", "title_en": "…", "title_bn": "…", "format_en": "…", "format_bn": "…",
 "minutes": 40,
 "sections": [
   {"id": "reading", "skill": "reading", "title_en": "…", "title_bn": "…", "passage": ["¶", "¶"], "questions": [...]},
   {"id": "writing", "skill": "writing", "title_en": "…", "title_bn": "…", "prompts": [{"id": "w1", "text": "…", "min_words": 150, "max_words": 300}]},
   {"id": "read_aloud", "skill": "speaking", "title_en": "…", "title_bn": "…", "read_aloud": ["sentence", "…"]}
 ],
 "bands": [{"min_pct": 0, "level": "1"}, {"min_pct": 50, "level": "2"}]}   // first band must start at 0
```
Question and prompt ids must be unique inside one mock (answers are keyed by id). Objective % → level from `bands`; weak areas = sections < 60 % + open prompts outside the word range.

## Server API (flag `language_packs`)
`GET /learn/catalog` · `GET /learn/pack/<lang>` · `POST /learn/<lang>/placement` · `POST /learn/<lang>/mock` · `POST /learn/<lang>/roleplay` · `GET /learn/results`.
Free: lessons, placement, mock, pronunciation (no limit). AI role-play: 3 free turns/day (30 on a paid plan), then credits (`ai_msg_cheap`, priced ≥ cost ÷ 0.60).

## Certificate seam (agent/learncert)
`core.logic.langpacks.course_result(lang, level, score, date)` → canonical record (validates lang/level/score/date).
`core.learn_views.results_for(user)` → the user's SERVER-GRADED results (placement + mock), newest first, each `{id, lang, level, level_system, score, date, kind, weak, estimate, label}`. Issue certificates only from these rows.

## Adding a pack — checklist
1. Write `<code>.json` (original content, bn + en everywhere).
2. Push to CI: `core.tests_p2lang.PackFilesTests` validates every file in the folder.
3. The card in the app turns on by itself (flag `language_packs` must be on).

## Teaching engine (lpteach, 24 Dec) — `backend/core/data/courses/<lang>/`
One folder per course: `course.json` (format `assisto.lp.course/1`: lang, name {bn,en}, `scale` one of
CEFR / JLPT / HSK / TOPIK / EPS-TOPIK / IELTS / QURAN, `script` latin / arabic / kana / kanji / hanzi / hangul
(Write = typing for latin, tracing for new scripts), `stt_locale`, `tts_locale`, `audio` (phone TTS rates + licence line),
`write.equivalents` (ae -> ä …), `pron_tips` (pattern -> one Bangla tip), `plan` per level: units, letters, test_questions,
exam_modules), `reviewed.json` (human sign-offs; empty until reviewers start), and per level `<LEVEL>/unit-NN.json`
(`assisto.lp.unit/1`) + `<LEVEL>/exam-<lvl>-N.json` (`assisto.lp.exam/1`).
- Unit = title, can_do, lessons (kinds letters · vocab · phrases · sentences · grammar · reading · listening · writing ·
  speaking — all but letters required), `test` (≥ plan.test_questions, ≥ 3 skills).
- Item (every card): `id, type (letter|sound|word|phrase|sentence), pos, target, pron_bn (Bangla letters), bn, en,
  example {target, bn, en}`; nouns `gender` + `plural` (+ `plural_only` / `no_article`), verbs `conj`
  {ich, du, er, wir, ihr, sie_pl}; optional `say` (what to speak) / `write` (what to type).
- Exercise / question: `id, type (mcq|tf|gap|order|listen_mcq|type), skill, prompt{bn,en}, explain{bn,en}` + options/answer/target/tts.
- Exam: `modules[{id, skill, minutes, parts[{id, instructions, text?, questions? | task + checks + model}]}]`, label says "practice exam".
- Validator: `backend/core/logic/lp_course_check.py` (also a CLI). HARD (level cannot go live): structure, Bangla script,
  German spelling rules + learner-misspelling list, article-gender and pronoun-verb agreement for words the course teaches,
  bn<->en<->target consistency (numbers, question marks, days/months/countries), Bangla glossary, copyright markers.
  SOFT (flag for human review): words outside the level list (all words taught up to that level + function words),
  Bangla pronunciation far from the rule-based reading, negation wording, a target taught twice.
  A level is LIVE only when every planned unit + unit test + an exam exist and no item fails. Tests: `core.tests_lpteach`.

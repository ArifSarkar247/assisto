# German B2 course source (teaching engine)

The B2 course files in `backend/core/data/courses/de/B2/` are **generated** from the
text files in `src/` by `gen.py` (Python standard library only). Edit `src/`, never the JSON.

```
python3 tools/langcourse/de_b2/gen.py            # rewrite the 13 B2 files
python3 tools/langcourse/de_b2/gen.py --check    # exit 1 if the JSON differs from src/
python3 tools/langcourse/de_b2/gen.py --src=DIR OUTDIR   # build drafts from another folder
python3 backend/core/logic/lp_course_check.py backend/core/data/courses/de   # validator: must say complete=True, fail 0
```

`core.tests_lpteach.RealCourseTests.test_german_b2_files_equal_the_generator_output` runs
`--check` in CI. If you change `src/`, regenerate and commit the JSON in the same commit.
After the content changes, also regenerate `owner_actions/LANGUAGE_PROGRESS_BN.md`
(`python manage.py lp_course_report`, or `core.logic.lp_course.progress_markdown()`).

## Files

- `src/unit-01.txt` … `src/unit-12.txt`: one unit each.
- `src/exam.txt`: the practice exam in the public four-module B2 shape (Lesen 5 parts / 30
  questions, Hören 4 parts / 30, Schreiben 2 tasks: forum post + formal letter, Sprechen 2 tasks:
  presentation + discussion).

Lesson and item ids are generated from the order in the file: lesson `de-b2-uNN-lMM`. Item
ids are lesson-kind prefix + number: v/n/e for the 1st/2nd/3rd vocab lesson, then p phrases,
t sentences, g grammar, r reading, h listening, w writing, k speaking. Exercises are
`<prefix>-xN`, unit test questions `qNN`, exam questions `<part>-N`. Moving lines changes ids,
and learners' spaced-repetition rows point at those ids, so add new items at the end of a lesson.

## Line format

Fields are separated by ` | ` (space, bar, space). Lines starting with `//` are comments.

| tag | meaning |
|---|---|
| `#U n` | unit number |
| `T bn \| en` | title (unit, lesson, exam or exam module) |
| `C bn \| en` | unit can-do line |
| `#L kind` | new lesson (vocab, phrases, sentences, grammar, reading, listening, writing, speaking) |
| `I bn \| en` | lesson intro |
| `EB …` / `EE …` | grammar explanation, one line per paragraph (Bangla / English) |
| `TB a ; b ; c` | grammar table row |
| `RT` / `RB` / `RE` | reading text lines (German / Bangla / English) |
| `SL spk \| text \| bn \| en` | listening script line |
| `K bn \| en`, `M n`, `CK any;any \| bn \| en`, `MO target \| bn \| en` | writing/speaking task, minimum words, a scoring check, model answer |
| `n der X \| pron \| bn \| en \| m/f/n \| die Xe` | noun (`plural_only` as 7th field if needed) |
| `v verb \| pron \| bn \| en \| ich, du, er, wir, ihr, sie \| extra forms` | verb (conjugation comma-separated) |
| `a` / `d` / `c` / `r` / `x` / `i` | adjective / adverb / conjunction / preposition / pronoun / interjection |
| `p` / `s` | phrase / sentence |
| `= target \| bn \| en` | example of the item above |
| `o bn \| en` | note on the item above |
| `X type skill \| prompt bn \| prompt en \| explain bn \| explain en \| …` | exercise (lesson, unit test, or exam part) |
| `#TEST` | the following `X` lines are the unit test |
| `#EXAM id`, `LB bn \| en`, `#M id skill minutes`, `#P id [plays=N]`, `IN bn \| en` | exam, label, module, part, part instructions |

Exercise tails by type: `gap` → `target with ___ | answer ;; alternative`; `mcq` → `target-or-empty | opt ;; opt ;; opt | right index`;
`listen_mcq` → `tts | options | right index`; `tf` → `true/false`; `order` → `the sentence in order`;
`type` → `answer ;; alternative`.

The generator rotates each multiple-choice question's options so the right answer is spread
over all positions (the engine does not shuffle). Write `mcq` options in any order and give the
index of the right one; never mention an option's position ("the second one") in an explanation.
The validator warns when one position holds more than 45 % of a level's right answers
(`tools/langcourse/rebalance_answers.py` fixes hand-written levels such as A1/A2).

## Content rules

- All texts are original. No exam paper, sample paper or textbook text. Only the public CEFR B2
  can-do descriptors and the public exam format (parts, skills, minutes) are used.
- Bangla comes first and must pass the glossary (`app/tool/bn_glossary_gate.py` word list, also in
  `lp_course_check.BN_GLOSSARY`).
- Made-up news and reports name no real institution, company, party or politician; politics only
  in general terms. Health texts are general information, not medical advice.
- Practice only: no certificate or official-result claims. Audio is the phone's own TTS.
- Example sentences only use words the course teaches at A1–B2 (the validator flags others).

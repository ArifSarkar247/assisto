# English A1 course builders

Source of `backend/core/data/courses/en/A1/` (English for Bangla speakers, teaching engine
format `assisto.lp.unit/1` / `assisto.lp.exam/1`). The JSON is generated — edit the builder, never the JSON.

- `enlib.py` — tiny builder (units, lessons, items, exercises, unit tests; ids are generated).
- `u01.py` … `u12.py` — one script per unit; `exam.py` — the practice exam.
- `build_all.py` — rebuild everything (`EN_A1_OUT=dir` writes elsewhere).
- `check.py [en-a1-u03|exam] [-v]` — the same validator that decides what goes live (`lp_course_check` + `lp_course_en`).
- `test_builders.py` — fails when the committed JSON differs from the builders' output (run in CI by `core.tests_lpteach_en`).

Workflow: edit a `uNN.py`, `python3 build_all.py`, `python3 check.py -v` (0 FAIL, 0 flags), then regenerate
`owner_actions/LANGUAGE_PROGRESS_BN.md` (`python manage.py lp_course_report`) and commit all of it.
All text is original; unit goals follow only the public CEFR A1 can-do descriptors.

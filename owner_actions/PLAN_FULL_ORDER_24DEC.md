# Plan for the 24 Dec full order: every open item in REMAINING_WORK_BN.md

Audit date: 24 Dec 2026, base `origin/main` 0f2e9be53. Sources: `owner_actions/REMAINING_WORK_BN.md` (header still says 14 Dec, with 21 and 24 Dec notes added), `QUALITY_BOARD_BN.md`, `E2E_PROOF_BN.md`, `mockups/README_BN.md`, `git log origin/main`, remote and local `ci/*` branches. Read-only audit. Nothing was run locally.

**Classes:** DONE = our deliverable is finished and nothing buildable is left · OWNER = code done, only an owner step is left (key, device test, decision, money, legal) · BUILDABLE = we can do more without the owner · HELD = built on a branch, waiting for a mockup yes · IN PROGRESS = another helper is building it now (mockups 01, 02, 07, 08, 19, 20, 21; design rows 6/55 on `ci/design-1-6-55`; flaky circle calls on `ci/flaky-circle-calls`). These are not planned again here.

## Counts (primary class per item, 57 items)
| Class | P0 (9) | P1 (18) | P2 (14) | Owner list (16) | Total |
|---|---|---|---|---|---|
| DONE | 3 | 2 | 0 | 1 | **6** |
| OWNER | 6 | 12 | 6 | 15 | **39** |
| IN PROGRESS | 0 | 2 | 4 | 0 | **6** |
| HELD | 0 | 0 | 2 | 0 | **2** (6 held branches) |
| BUILDABLE | 0 | 2 | 2 | 0 | **4** (+ buildable side tasks on OWNER/HELD items, see the final list) |

**Where the doc is out of date:** P0 #7 and #8 still say "waiting for build", but both went out in 10386 and later builds (10434/10436/10439 internal and closed). P2 #3, #4, #9, #11, #12 and #13 still say "stopped" or "not started", but each had work merged on 21–22 Dec (commits below). The doc header date is still 14 Dec.

**Board finding (lead to decide):** `E2E_PROOF_BN.md` and the board's own ladder say a green scripted emulator E2E allows the phone column up to **7**. Nine rows (2, 4, 5, 8, 10, 12, 13, 53, 61) got to 7 this way. But the 23 Dec qboard kept every phone column unchanged, and STATUS (e887d1477) says no phone score can rise without Test Lab. If reality-grade emulator runs are allowed to lift phone 5→6/7 again, about 30 rows at total 5 can move without the owner. If not, the only score lifts we can make ourselves are the design-limited rows (B3–B6 below).

---

## P0
| id | Title | Class | Evidence | Next task(s) | Mockup? | Owner step |
|---|---|---|---|---|---|---|
| P0-1 | 10386 build + release gate → internal/closed | DONE | gate 49263058005; later builds 10434/10436/10439 internal+closed | — | no | Production upload is the owner's decision (owner #1) |
| P0-2 | Real AdMob ads, 72 h watch | OWNER | "never" screens CI guard 643abe4ed; 8 real impressions, 0 on SOS/calls/kids/Quran/payments (23 Dec) | none (daily crash alert runs by itself) | no | Check the UMP consent flow on a real phone; look at AdMob policy once users grow |
| P0-3 | SMS gateway / OTP off, password-only sign-up | OWNER | code ready behind `auth_password_only_signup` | ½ day after the gateway is CONNECTED: turn the flag off, test OTP end to end | no | Admin → Integrations → SMS Gateway → Save → Test (`SMS_GATEWAY_NEEDS.md`) |
| P0-4 | Off-server backup (R2) | DONE | R2 upload + restore checked 14 Dec; runs nightly | — | no | — |
| P0-5 | Anti-theft (row 11) | OWNER | emulator 10/10 (A14), 9/10 (A8); flaky root cause fixed da67a6e03 | optional side task B9 (row 11 speed/Bangla/privacy are all 6) | no | Two-phone SIM-swap / lock / intruder photo test (`FEATURE_CARD_ANTITHEFT_BN.md` §11) |
| P0-6 | SOS numbers + offline SOS | OWNER | fed2a784 in 10386; e2e 47820579363 | — | no | 5-min test: SOS with the network off on a real phone (`gaps/sos_BN.md`) |
| P0-7 | Call ring on Xiaomi/vivo lock screen | OWNER (doc out of date) | calls-ring lane shipped in 10386+; ring fix 98e5d4874 / 99b381fe7 | — | no | Xiaomi/vivo lock-screen ring test (`gaps/calls_quality_BN.md`) |
| P0-8 | My Circle privacy, app part | DONE (doc out of date) | shipped in 10386 (server side live since 7 Dec) | — | no | — (two-phone proof is tracked under P1-7) |
| P0-9 | Test Lab secret `GCP_TESTLAB_SA` | OWNER | `testlab.yml` exists and has never run | first Test Lab run within 1 day of the secret | no | Add the secret in GitHub Settings → Secrets (`TESTLAB_SETUP.md` 1, 3, 4) |

## P1
| id | Title | Class | Evidence | Next task(s) | Mockup? | Owner step |
|---|---|---|---|---|---|---|
| P1-1 | CCTV false alerts (row 9) | OWNER | 0 false alerts on 18 real clips; design 8 (49414341935) | — | no | Night clips + fps on a 4/9-camera grid on a real phone (`CCTV_REAL_TEST_BN.md`) |
| P1-2 | Guard Box (old phone = camera) | OWNER | emulator 10/10; FGS declaration draft ready | — | no | Overnight two-phone test + Play camera-FGS declaration with video (owner #7, #8) |
| P1-3 | Imou | OWNER | recording limit + Bangla errors built | — | no | Real camera test; Imou ticket 483; decide whether customers add cameras themselves |
| P1-4 | Vehicle tracking (row 12, 7) | OWNER | reality 44327026183 | — | no | 3 tests on a real ST-906 (`gaps/vehicle_BN.md` §4, §6) |
| P1-5 | iTag (row 35) | OWNER | emulator flow with a fake tag | — | no | 13 steps with a real iTag (`ITAG_FIRST_TEST_BN.md`) |
| P1-6 | AI chat (row 1) | OWNER | 339bcb4d3; e2e 50983181563; checks 50988812112 | side task B1 (privacy column 6 is the lowest after phone) | no | Approve the cost of the nightly live-model exam (`HANDOVER_BN.md` owner §2) |
| P1-7 | My Circle chat (row 2, 7) | OWNER | reality 9/9 A 50890848978 | flaky circle calls: IN PROGRESS (`ci/flaky-circle-calls`) | no | Two-phone test; Test Lab key |
| P1-8 | Voice/video + group calls (row 3) | OWNER | gcall-net fixes 86c6b85e5…5ae23852c; 2-emulator 9/9 A 50966348139 | side task B8 (row 3 speed/design/privacy all 6) | for design only | 3-phone test (10 min); decide SFU cost for 5+ people |
| P1-9 | Notifications (row 6) + reminders (row 13) | IN PROGRESS | 0645dfa53; snooze with app closed 50941034710 | row 6 design: IN PROGRESS (`ci/design-1-6-55`) | yes (in that branch) | ColorOS/MIUI real phone or Test Lab |
| P1-10 | Home (row 5, 7) | OWNER | home-slownet 3e44ac031; rel-05 74d5654d5 | homefeed row 38: no code gap (prices are entered by hand by design) | no | Short real-phone check; type BB dollar/gold/fuel prices in `/owner/world`; sports API key (`gaps/homefeed_BN.md`) |
| P1-11 | Plans & credits (row 7) | OWNER | fake gateway green; payfast dfb206e9b | — | no | 10-min Play license-tester purchase (`gaps/plans_credits_BN.md`); prices + yearly discount (owner #15) |
| P1-12 | Business ledger & invoice (rows 8, 45) | OWNER | 44248641476; Bangla row 8 ab59dce7c | — | no | Real thermal printer test |
| P1-13 | Family SOS & Family Care (row 10, 7) | IN PROGRESS | shared ledger d824162ec (0183), 50923816370 | mockup 19 screens: IN PROGRESS (`ci/mock-19-famledger`) | 19 | Mockup 19 yes; two-phone test |
| P1-14 | Safe Journey (row 4, 7) | OWNER | emulator 10/10 | — | no | Two-phone journey (`gaps/safejourney_BN.md`) |
| P1-15 | Care Call (row 21) | BUILDABLE | Bangla 5→6 c91b6feee; design 5 is the lowest column (total 5) | B3: design pass, row 21 | **yes, new before/after** | 5-min lock-screen test on ColorOS/MIUI; update the Play full-screen declaration |
| P1-16 | Kids watch (row 59) | BUILDABLE | fake watch over real TCP; speed 6 (cc99a68c3); design 5 is the lowest column | B4: design pass, row 59 | **yes, new before/after** | Buy a watch + 10 min (`gaps/kidswatch_BN.md`) |
| P1-17 | Nightly E2E / reality green | DONE | 51209865731 13/13; Gradle retries 3→5 | — | no | — |
| P1-18 | Quality board update | DONE | 14 Dec + 23/24 Dec qboard entries | (keep the daily 21:00 update going) | no | — |

## P2
| id | Title | Class | Evidence | Next task(s) | Mockup? | Owner step |
|---|---|---|---|---|---|---|
| P2-1 | Train tracker & travel (row 41) | IN PROGRESS | f0c6887f1, b6f396032; tp1–tp6 50993167198 | mockups 01 + 21: IN PROGRESS (`ci/mock-01-21-train`) | 01, 21 | tp7 (screen-off get-off alarm) needs a real phone; decide the points → credits rate |
| P2-2 | "Hey Assisto" + voice actions (rows 19, 20) | IN PROGRESS | 3fc139e02; agentvoice 12/12 50990714006; `wakeword-proof.yml` | mockup 02: IN PROGRESS (`ci/mock-02-wake`) | 02 | Realme 10/10 wake test + 1 h battery (`gaps/voice_BN.md`); 7-day history OK? |
| P2-3 | Owner Admin, all pages (row 51) | OWNER (doc out of date) | 812fa75ab, 81f921a95; 50873077869 | — | no | Look over the pages on the owner's phone |
| P2-4 | Ads guard lane | OWNER (doc out of date) | 643abe4ed; server rule tests | — | no | eCPM needs real AdMob data |
| P2-5 | PureAdz SDK | OWNER | `ci/pureadz-test` b96fb1334 is **local only**, 676 behind main | rebase + push if the owner says yes | no | Install `assisto-test-build4.apk`; say merge yes/no (owner #14) |
| P2-6 | Agent Core gaps (row 16) | OWNER | AF-1…AF-6 closed; cf6f891cc, 16d381eea; agent-eval 50880172673; e2e 50885478261 | — | no | Yes to live-model `agent_eval --live` (~$5) + AI key; lock-screen Approve on a real phone |
| P2-7 | Career: jobs, CV, mock interview (rows 27–29) | IN PROGRESS | a642d1c29, e0118f319; jh4 50919335303 | mockups 07 + 20 (job card): IN PROGRESS (`ci/mock-07-20-career`) | 07, 20 | ReliefWeb appname; privacy line |
| P2-8 | Business assistant: AI sales, CRM, COD, booking (rows 14/15/25/26) | HELD | 204cb618b; bizasst 4/4 51024551908; CRM d40dc90f4 | design 14/26 held on `ci/design-14-37` (63 behind main, rebase before merge) | 23, 25 | Meta App Review; two-phone on a real page; OK to change one COD card text; 23/25 yes |
| P2-9 | Prochar + Assisto Market (rows 23, 24) | IN PROGRESS (doc says "not started") | Market advance-money/phone guard a642d1c29; mm1–mm5/mk1–mk5 50937644308 | mockups 08 + 20 (safety line): IN PROGRESS (`ci/mock-08-20-market`) | 08, 20 | Legal M1–M7; which seller documents are required, who checks them |
| P2-10 | Photo studio + food → calories (rows 22, 37) | OWNER | speed 6 (aeb1f5a28); design held 24/26 on `ci/design-14-37` | — | 24, 26 | Vision AI provider + cost; 24/26 yes |
| P2-11 | Quran + blood donors (rows 31, 46) | OWNER (doc says "not started") | 32aa387a7, d783012ce, c90217627; perf2gb 51076920969 | — | no | Decide the s15 measuring method; qari review; `quran` flag in production; `blood_donors` switch |
| P2-12 | Small low-score features (rows 34/42/43/44/49/32) | BUILDABLE (doc says "not started") | 2cfa5b393; 5 e2e groups green | B6: design pass, rows 43/44/49 (design 5 shares the lowest score with phone) | **yes, new before/after** | Certificate answer key decision |
| P2-13 | Linked devices, channels, bubble (rows 50/48/47) | BUILDABLE (doc says "not started") | 60bab4327 (unlink wipes copies); 50919746306; bubble 50927264706 | B6b: design pass, row 50 (design 5) | **yes** | Two-phone test; decide whether unlink also deletes keys |
| P2-14 | Row 60: remote support, meeting, digital legacy, Hik/Dahua direct | HELD | 4 engines, no screens: hik d58565adc (checks 51049018853), legacy b73d0b793 (51068420285), meeting dc27ff9c3 (51188003683), remote ba19383ca (51199461243) | B2 hygiene, then B10–B13 screens on the held branches | 03, 04, 05, 06 | Mockup yes; legacy defaults (60 d? who pays SMS/call?); meeting credits + >8 people (SFU cost); remote: view-only or control, free or Premium, codes outside Circle |

## Owner list (exact next step, unchanged from the doc)
| # | Item | Class | Exact owner step |
|---|---|---|---|
| 1 | Production upload (current internal 10439; production is 10378) | OWNER | Update a phone from closed; if OK, push it to production in Console or write "production yes" (Play frozen while FSI is in review) |
| 2 | Test Lab secret | OWNER | GitHub → Settings → Secrets → `GCP_TESTLAB_SA` |
| 3 | SMS gateway | OWNER | Pick a provider → Admin → Integrations → SMS Gateway → Save → Test |
| 4 | Backup key | DONE | — |
| 5 | Anti-theft two-phone | OWNER | SIM swap, lock, wrong-PIN photo |
| 6 | iTag | OWNER | 13 steps |
| 7 | Guard Box overnight | OWNER | Old phone on the charger overnight |
| 8 | Play camera-FGS declaration | OWNER | Submit the text + 30 s video after the current review |
| 9 | ST-906 | OWNER | Trip, relay, push with the app closed |
| 10 | Imou | OWNER | Real camera; ticket 483; self-add decision |
| 11 | CCTV night clips + fps | OWNER | Send clips; run the 4/9 grid on a phone |
| 12 | SOS + call ring | OWNER | Offline SOS 5 min; Xiaomi/vivo lock-screen ring |
| 13 | HalalAdz starter posts | OWNER | Write "post yes" |
| 14 | PureAdz APK | OWNER | Install and test; say merge yes/no |
| 15 | Prices + yearly discount | OWNER | Approve (max 9%); legal review |
| 16 | Website go-live | OWNER | Check the preview, write "live OK" |

## Held branches (built, waiting for a mockup yes)
| Branch | Pushed? | Ahead/behind main | Migration | Mockup | Before merge |
|---|---|---|---|---|---|
| `ci/hik-direct-engine` | **no (local only)** | 2 / 154 | none (app-only engine, `app/lib/cctvdirect/*`) | 03 | rebase; add screens (B10) |
| `ci/legacy-inactivity` | **no (local only)** | 1 / 153 | `0185_legacy_inactivity` — **name clash** with main's `0185_share_envelope` → renumber to **0196** (depends on 0195) | 06 | renumber + rebase; screens (B13) |
| `ci/meeting-engine` | yes | 3 / 134 | `0186_meetings` → renumber to **0197** | 05 | renumber + rebase; screens (B12) |
| `ci/remote-support-engine` | **no (local only)** | 1 / 132 | `0187_remote_support` → renumber to **0198** | 04 | renumber + rebase; screens (B11) |
| `ci/share-card` | **no (local only)** | 7 / 147 | none | 22 | rebase (touches `circle_group_chat_screen.dart` + ARB) |
| `ci/design-14-37` | yes | 4 / 63 | none | 23–26 | rebase (ARB + 7 screens) |
| `ci/pureadz-test` | **no (local only)** | 4 / 676 | — | — (owner APK test) | large rebase if yes |

Main's latest core migration is `0195_rel1718_create_idem_key` (0186–0193 are unused on main; 0194 depends on 0185). Assign the numbers in merge order. If another branch takes 0196 first, shift by one.

## Mockup coverage
| Mockup | Covers | State |
|---|---|---|
| 01 train points + shared travel | P2-1 | IN PROGRESS |
| 02 wake test + history | P2-2 | IN PROGRESS |
| 03 Hik/Dahua direct | P2-14 | HELD `ci/hik-direct-engine` (engine only) |
| 04 remote support | P2-14 | HELD `ci/remote-support-engine` (engine only) |
| 05 meeting | P2-14 | HELD `ci/meeting-engine` (engine only) |
| 06 digital legacy | P2-14 | HELD `ci/legacy-inactivity` (engine only) |
| 07 job alerts + CV PDF | P2-7 | IN PROGRESS |
| 08 Prochar offer code + seller verify | P2-9 | IN PROGRESS |
| 19 family ledger history + "added by" | P1-13 | IN PROGRESS |
| 20 Market safety line + ReliefWeb card | P2-9, P2-7 | IN PROGRESS |
| 21 train as-of line + station time | P2-1 | IN PROGRESS |
| 22 Share signal card | Share↔Telegram order (not in REMAINING_WORK) | HELD `ci/share-card` |
| 23 AI sales / 25 booking | P2-8 (rows 14, 26) | HELD `ci/design-14-37` |
| 24 photo studio / 26 food calories | P2-10 (rows 22, 37) | HELD `ci/design-14-37` |
| **none yet** | design-limited rows 17, 18, 21, 30, 59, 43, 44, 49, 50 | new before/after mockups needed (B3–B6) |

Design branch note: `design-shots.yml` exists only on design branches (taken from `ci/design-14-37`) and runs on `ci/design-1*`. A new design branch must copy that workflow and use a name that starts with `ci/design-1…`.

---

## BUILDABLE NOW — prioritized helper briefs (most user value first, core features first)

**B1. AI chat privacy column (row 1, privacy 6 → 7).** Branch `ci/priv-01-aichat`. Audit and fix AI chat privacy end to end: deleting history also deletes server copies and image uploads (with a retention timer), no message text or PII in logs or crash reports, images never kept after an answer unless saved, the export/delete-all path works. Files: `backend/core/views_ai*.py`, `ai_*`, `app/lib/screens/*chat*`. Proof: failing tests first, then checks + e2e group `aichat`. No visible UI change; if one is needed, stop and make a mockup.

**B2. Held-branch hygiene (row 60, Share card, design 23–26).** Branch: each held branch itself, no merge to main. Push the local-only `ci/hik-direct-engine`, `ci/legacy-inactivity`, `ci/remote-support-engine`, `ci/share-card` to origin as a backup (gitleaks first). Rebase all six held branches onto main. Renumber migrations to 0196 legacy / 0197 meeting / 0198 remote, each depending on the previous one (0195 first). Rerun checks on each. Proof: checks green per branch, `makemigrations --check` clean in CI. No UI change.

**B3. Design pass, Care Call (row 21, design 5 → 6, total 5 → 6).** Branch `ci/design-1x-21-carecall` (copy `design-shots.yml` from `ci/design-14-37`). Fix contrast, hierarchy, clipped text and button order on the consent and full-screen call screens. Generate before/after PNGs into `owner_actions/mockups/27_*` + README row. Proof: design-shots artifact, goldens, flutter tests. **Mockup + owner yes before merge.**

**B4. Design pass, kids watch + child emergency audio (row 59, design 5 → 6).** Branch `ci/design-1x-59-kidswatch`. Same pattern as B3. Files: kids-watch screens and the child audio screen. Mockup `28_*`. **Mockup + owner yes.**

**B5. Design pass, Personal Secretary + call note / money from notifications (rows 17, 18, design 5 → 6).** Branch `ci/design-17-18`. Brief card, after-call note sheet, money-review card (keep the refusal line from da49c0eb8). Mockup `29_*`. **Mockup + owner yes.**

**B6. Design pass, language companion (row 30) + small features (rows 43, 44, 49) + linked devices (row 50).** Two branches, `ci/design-1x-30` and `ci/design-1x-43-44-49-50`. Fix the clearest design faults per screen (titles, empty states, tap sizes, 200% text). Mockups `30_*`/`31_*`. Rows 43/44/49/50 also need phone proof to move their total; row 30 moves to 6 on its own. **Mockup + owner yes.**

**B7. Lead decision support: phone-column ladder (no code).** Write a one-page proposal listing, per phone-5 row, the green reality/e2e runs that already exist and what one reality-grade flow would add, so the lead can decide whether emulator proof may lift phone 5→6/7 again (as `E2E_PROOF_BN.md` allows). Output: a note for the lead, not a board edit.

**B8. Calls row 3 speed/privacy (6 → 7).** Branch `ci/rel-03-calls`. Measure call setup on 2 GB (perf flow exists: sx03) toward ≤ 800 ms first screen; privacy: call logs and missed-call notifications show no content on the lock screen, TURN credentials short-lived. Proof: perf2gb run, checks, calls2emu. No UI change (design 6 → needs a mockup, separate task).

**B9. Anti-theft row 11 speed/Bangla/privacy (6 → 7).** Branch `ci/rows-11`. SQL ceilings + 2 GB timing on the anti-theft home and alert list; Bangla wording sweep; make sure intruder photos are signed and expire. Proof: checks, perf2gb, e2e antitheft group. No UI layout change.

**B10. Hik/Dahua direct screens on `ci/hik-direct-engine` (mockup 03).** Build the scan → channels → result screens exactly as mockup 03, on top of `app/lib/cctvdirect/*`; password stays on the phone (`direct_vault.dart`). Proof: widget tests + ipcam-e2e/camflows with a fake ISAPI/Dahua device. Stays held until "03 yes".

**B11. Remote support screens on `ci/remote-support-engine` (mockup 04).** Asker page + helper page (view + arrow only; control off), black out bank/bKash/OTP screens (FLAG_SECURE-aware), one-tap stop, built on the existing call screen share. Proof: widget tests + 2-emulator flow (calls2emu rig). Stays held until "04 yes"; the control mode waits for the owner's decision.

**B12. Meeting screens on `ci/meeting-engine` (mockup 05).** Lobby/waiting room, 6-tile grid on the existing group call (max 8), "AI notes on" banner, Bangla minutes with one-tap reminders; on-phone speech-to-text. Proof: widget tests + group-call 2-emulator flow; summary charged once, refunded if cut. Stays held until "05 yes".

**B13. Digital legacy screens on `ci/legacy-inactivity` (mockup 06).** Nominee view-only page (every view logged) + "if I don't respond" settings (30/60/90 d, default 60 pending the owner's answer), flag OFF. Proof: widget tests + e2e flow with a fake clock. Stays held until "06 yes".

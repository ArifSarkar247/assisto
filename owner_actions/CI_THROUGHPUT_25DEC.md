# CI queue — real cause and fix (25 Dec, owner order 018 item 2)

**মালিকের জন্য এক লাইন:** GitHub আমাদের কম দিচ্ছে না — আমরা গতকাল ১৫:১৫ থেকে প্রায় সারাক্ষণ ফ্রি প্ল্যানের পুরো ২০টা job একসাথে চালাচ্ছি; "৬–৭টা চলছে" দেখায় কারণ একেকটা run নিজেই ৪–৮টা job নেয় (checks-এর flutter-test ভাগগুলো একাই প্রায় অর্ধেক ক্ষমতা খায়), তাই বাকিরা গড়ে ~৩৩ মিনিট লাইনে দাঁড়ায় — খরচ ছাড়া আমরা শুধু কোনটা আগে যাবে আর অপচয় কমাতে পারি, সীমা বাড়ানো টাকার সিদ্ধান্ত।

## Evidence (read-only, gh API, 24 Dec 12:00 → 25 Dec 01:20 UTC)

- Repo `ArifSarkar247/assisto` is **public**, owned by a personal **User** account (no org). Hosted-runner
  limit for that is 20 concurrent jobs (5 macOS), shared across the account; the account's other repos
  (asalify, MegaERP, assisto-plugin-probe) ran **0** workflow runs in the window, so all 20 are ours.
- 495 runs / 1 036 jobs that got a runner. Concurrent **running jobs**, sampled every 5 min:
  plateau of **20** from 15:15 UTC to the end of the window (brief 21–23 readings are start/finish
  overlap), average 16.6 over the whole window. Every job was `ubuntu-latest` — no macOS, Windows or
  larger runner was running, and no job was stuck on a missing runner label (they all eventually started).
- Queue wait (created → started) per job: **median 33 min, p90 112 min**. Example: the 19:59 main
  Release gate waited 67 min for its 1-minute `resolve` job and its final `gate` job was still queued
  40 min later; `changes` (0.3 min of work) waited ~57 min.
- Why it looks like "6–7": the Actions page shows **runs**. One `checks` run is 1 + up to 4–8 jobs
  (4 flutter-test shards on agent branches, 8 on ci/bNNN), an E2E proof run is a matrix of emulators,
  so 6–7 runs = 20 jobs.
- Who uses the 13 426 runner-minutes: `checks` **58 %** (flutter-test shards alone: 288 jobs ×
  median 23 min ≈ 49 %), E2E proof 17 %, agent-eval 5.5 %, Perf 2 GB 3 %, Reality 2.8 %, Start
  speed 2.1 %, Launch E2E 1.9 %, everything else ≤ 1.2 % each. Cancelled runs ≈ 7 % (cancel on
  superseded pushes already existed for most branch workflows).
- No `max-parallel` anywhere. No concurrency group serialised unrelated branches except the intended
  single groups (testlab-quota, bd-places, lp-audio, nearby-data, call-proof, turn-probe).
- Docs-only pushes were rare (1 of 143 `checks` runs), so paths filters save little today; they stop
  the case from growing.

## What changed (branch ci/ci-throughput; no spending)

1. **Never cancelled:** the Release gate now has a group per run with `cancel-in-progress: false`
   (before: a newer main build cancelled a running gate). Runs on `main`, on `ci/merge-*` branches and
   **scheduled** nightlies get a group of their own in every workflow that can run there (checks,
   agent-eval, ai-eval, android APK, e2e, reality, perf/ios/website/map-tiles/transit nightlies,
   guardbox-linux, itag, mockups, ds2-goldens, play-pack, cctv-detect-accuracy) — a unique group also
   means GitHub cannot drop them as a superseded "pending" run.
2. **Superseded pushes cancel** on every other branch (already true for most; added to Launch E2E,
   Family SOS e2e (fcsos), CCTV accuracy and Shop Box, which had no concurrency at all).
3. **Benches last:** perf2gb, startspeed and design-shots share ONE group `bench-measure` with
   `cancel-in-progress: false` → at most one bench holds runners at a time. GitHub has no priority
   queue and keeps only one *pending* run per group: a newer pending bench replaces an older pending
   one, so a helper whose bench shows "cancelled" just re-dispatches it. meshload, mock-shots,
   lt/qs-design-shots live only on their branches today; they should join `bench-measure` when merged.
4. **Docs-only pushes start nothing:** `checks` ignores pushes that change only `owner_actions/**`,
   `docs/**`, root `*.md`, `.phaseB/**.md|log` (mockup PNGs live in owner_actions/mockups). agent-eval
   ignores backend `*.md` and static assets. `[skip ci]` commits are skipped by GitHub already.
   Launch E2E / fcsos / CCTV workflows already had narrow `paths`. main has **no required status
   checks**, so nothing in branch protection depends on a skipped run.
5. **Guard:** `tools/ci/check_concurrency.py` runs in the `checks` → `changes` job and fails if the
   gate, main/merge/nightly runs or benches lose these rules.

Helpers: poll CI every 3–5 min at most, one waiter each.

## The only big lever left (owner's choice, later)

The 20-job cap is the real wall. Without money the remaining lever is fewer runner-minutes per push
(e.g. flutter-test shards: each shard repeats the Flutter setup and pub get; fewer, longer shards or running only
touched test files on agent branches would free several slots). A paid plan or larger runners raise
the cap — a money decision, not taken.

## Proof

Before (25 Dec 01:31 UTC, live snapshot): 48 runs open, **21 jobs running, 87 jobs queued**.

After (25 Dec 01:36 → 03:20 UTC, 22 snapshots every ~5 min): **17–21 jobs running** (almost always
20), 84–120 queued. As expected the cap stays 20 — these changes decide *which* jobs hold the 20
slots (gates/merges never thrown away, one bench at a time, no docs-only runs, superseded branch
runs cancelled). They act on other branches only after this branch reaches main and those branches
pick up the new workflow files.

Proof on ci/ci-throughput:
- (a) docs-only push `f6046ac53` (and this one): **no run started**; the first push `e170e04a3`
  (`[skip ci]`) also started nothing.
- (b) code push `e0a58f8cb`: `checks` run 51702654005 started; `changes` printed
  "concurrency rules ok (53 workflows…)"; backend and flutter-static green (it waited ~76 min in the
  queue for backend). The remaining flutter-test shards were cancelled by hand to give the slots back
  (this branch changes no app code).
- (c) superseding push: `checks` run 51702583431 (`3381bc4f5`, queued) was **cancelled** by the
  newer run 51702654005 on the same branch.

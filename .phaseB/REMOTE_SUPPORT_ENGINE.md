# Remote support engine (row 60, P2 #14; mockup 04) — server only, held

Branch `ci/remote-support-engine`. No app screen, no Dart. Waits for the owner's
yes to mockup 04 (`owner_actions/mockups/README_BN.md` §৪).

## What the server does
- `backend/core/views_remote_support.py` (API + rules), `backend/core/logic/remote_support.py`
  (pure rules + bn/en texts), models `RemoteSupportSession` / `RemoteSupportLog`
  (migration 0187, additive).
- The helped person's "Yes, show" on her own phone is always the step that starts
  sharing (every session; circle ask by either side, or her one-time 6-digit code).
- View + pointer only; control is a per-session switch only she sets, OFF by
  default, never for a code helper, `control_supported=false` (no app yet).
- Hard time limit (30 default / 60 max; 15 via code); ends with its linked call;
  either side ends at once; a block closes it.
- Nothing recorded: who / when / how long / what was allowed. Only the two people
  read a session; only she reads the audit (`history`, `log`).

## App requirements after mockup 04 yes (the server cannot see the screen)
1. Consent sheet = `consent` from the snapshot (04_remote_ask); "Yes, show" →
   `POST remote-support/<id>/accept`, then the SYSTEM mediaProjection consent
   (reuse `app/lib/calls/screen_share.dart`) on a 1:1 Circle call →
   `POST remote-support/<id>/call {call_id}`.
2. Always-visible red bar (`bar`) on her phone while `sharing`; one tap → `end`.
3. Black out (`sensitive_rule`, cannot be switched off): mobile money (bKash,
   Nagad, Rocket, Upay), bank and card apps, FLAG_SECURE windows, password / PIN
   fields and PIN pads, Assisto vault / app-lock, notification contents (OTP).
   Report only `rt/send support.screen {covered}` — never which app.
4. Draw `support.guide` events (arrow / circle / tap / clear; x, y = 0..1 of her
   screen) as an overlay on her phone; helper screen (04_remote_helper) sends them.
5. Push kind `remote_support` (+ channel) — the server pushes only once that kind
   exists in `core/push.py` KINDS; until then RtEvent `support.state` only.
6. Minute cron: `views_remote_support.sweep_all()` (lazy sweeps cover reads).

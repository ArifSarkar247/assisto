# Assisto Share — app ↔ server contract (v1)

Owner (backend): branch `ci/share-backend`. The app (branch `ci/share-app`)
renders whatever the server sends. **Every later Share change must need only a
server change**, so the app is a dumb, forward-compatible card renderer.

All endpoints are under `https://api.lifeassisto.com/api/v1/` and use the
normal app token (`Authorization: Token …`) unless marked otherwise. Server
texts are already localized to the viewer (from `Accept-Language`, else the
user's language): the app shows `*_bn` / `*_en` pairs only where a pair is
given (actions, errors), picking by the app language.

---------------------------------------------------------------------------
## 1. The three groups

Ordinary My Circle (community) groups, made by `manage.py share_setup`:

| key      | name                            | who is in it                                  | who posts |
|----------|---------------------------------|-----------------------------------------------|-----------|
| `public` | Assisto Share Market Analysis   | anyone (open join)                            | bot + admins (announcements_only) |
| `vip`    | Assisto Share VIP               | only users with an active VIP (server adds/removes) | bot + admins |
| `admin`  | Assisto Share Admin             | owner (hidden full admin) + admins he adds in Owner Admin | bot + admins |

The bot is a normal visible member "Assisto Share Bot" (`is_bot: true` is NOT
sent; the app needs nothing special for it). Its messages are normal E2E group
messages sealed per recipient (same scheme as the HalalAdz Help bot,
`x25519-xchacha-fallback-v1`), so the app decrypts them with the code it
already has.

`GET share/home` →
```json
{
  "enabled": true,
  "groups": [
    {"key": "public", "name": "Assisto Share Market Analysis",
     "community_id": 9, "community_group_id": 31, "circle_group_id": 77,
     "joined": false, "can_join": true},
    {"key": "vip", "name": "Assisto Share VIP", "community_id": 9,
     "community_group_id": 32, "circle_group_id": 78,
     "joined": false, "can_join": false},
    {"key": "admin", ...only listed for members of the admin group...}
  ],
  "vip": { ...same object as GET share/vip... }
}
```
`enabled` is the Owner Admin switch (see §7). `POST share/join
{"group": "public"}` → `{"ok": true, "circle_group_id": 77}` joins the public
group in one tap (VIP is joined only by buying; admin only by Owner Admin).

---------------------------------------------------------------------------
## 2. How a card rides in a group message

The bot posts a group message with **`content_type: "card"`** (routing
metadata, visible to the server) whose E2E plaintext (after the app's normal
per-recipient decrypt) is this JSON string:

```json
{"type": "card", "v": 1, "card_id": 123,
 "card": { ...card object (§3), a snapshot at posting time... }}
```

Rules for the app:
1. If `content_type == "card"` **or** the decrypted text parses as JSON with
   `"type": "card"`, render a card bubble. Otherwise it is a normal message.
2. Render the snapshot at once; if `card.state_url` is set, fetch
   `GET share/cards/<card_id>` (cache per session, refresh on pull-to-refresh
   and after any action) and render the **fresh** card instead — so a decided
   admin card shows "decided" even though the E2E message is old.
3. If the fresh fetch returns 404/410 keep the snapshot without actions.
4. If the fresh card has `"hidden": true`, do not render the bubble at all
   (used for the pinned VIP card while the feature switch is OFF).
5. Long-press "copy" copies `card.fallback_text`.
6. The push notification for a card message is the normal group push
   ("<group> — open to read"); nothing card-specific is needed.

---------------------------------------------------------------------------
## 3. The card object (generic — every field optional except `kind`)

```json
{
  "id": 123,
  "v": 1,
  "kind": "signal",                       // see list below; unknown -> plain text card
  "channel": "vip",                        // vip | public | admin | null
  "title": "GP · Buy setup",
  "subtitle": "16 Dec 2026 · VIP",
  "badge": {"text": "VIP", "tone": "vip"},  // tone: vip|public|admin|good|bad|info|warn
  "lines": [                                // short rows, in order
    {"text": "Confidence 78% · R:R 2.2 · 5 days", "style": "normal"},
    {"text": "Net +10.0%", "style": "good"}   // style: normal|muted|good|bad|bold
  ],
  "text": null,                             // long multi-line body (daily brief), or null
  "levels": {"side": "buy", "entry": 312.5, "stop_loss": 300.0, "target": 340.0,
             "currency": "৳"},              // or null
  "chart": null,                            // or {"image_url": "..."} or
                                            // {"points": [{"t": "2026-12-10", "v": 301.2}, ...],
                                            //  "marks": {"entry": 312.5, "stop_loss": 300, "target": 340}}
  "image": {"url": "https://api.lifeassisto.com/api/v1/share/cards/123/image",
            "w": 1080, "h": 1350},          // or null; fetch WITH the auth header
  "disclaimer": "বিনিয়োগ পরামর্শ নয়। …",      // always present on Share cards; show small, muted, last
  "actions": [ /* §4 */ ],
  "form": null,                              // §5, only for edit_sheet actions
  "decided": null,                           // or {"decision": "approve"|"reject"|"edit_approve",
                                             //     "by_name": "Assisto Share Team",
                                             //     "at": "2026-12-16T10:02:11+00:00",
                                             //     "text": "Approved by Assisto Share Team · 16 Dec 16:02"}
  "status_text": null,                       // e.g. "Sending to Assisto Share…" (muted line under decided)
  "hidden": false,
  "fallback_text": "GP Buy setup · entry 312.5 · stop 300 · target 340\nNot investment advice.",
  "state_url": "/api/v1/share/cards/123",   // null = static card, never refetch
  "act_url": "/api/v1/share/cards/123/act", // on EVERY card; POST actions here
                                            // (older builds derive <state_url>/act, same URL)
  "created_at": "2026-12-16T09:30:00+00:00"
}
```

Kinds sent by v1 (the app may style them, but must work with the generic
layout): `signal`, `outcome`, `brief`, `admin_review`, `vip_offer`, `notice`.
**Any unknown `kind`** → render generically (title, subtitle, badge, lines,
text, image, disclaimer, actions it understands). If even that fails → a plain
text bubble with `fallback_text`.

Image `url` and `chart.image_url` are served by our server (PNG/JPEG), only to
members of the card's group; send the normal `Authorization` header. Chart
`points`: draw a small line chart (t on x as given order, v on y) with
horizontal lines for any `marks` present (entry blue, stop_loss red, target
green). `chart: null` → no chart.

---------------------------------------------------------------------------
## 4. Actions

```json
{"id": "approve", "label_bn": "অনুমোদন", "label_en": "Approve",
 "style": "primary",            // primary | secondary | danger
 "type": "post",                // post | edit_sheet | buy | link
 "disabled": false,             // true -> show greyed, not tappable
 "confirm_bn": null, "confirm_en": null,   // non-null -> ask "Are you sure?" with this text first
 "url": null,                   // type link only (https://… or an in-app route "assisto://…")
 "buy": null}                   // type buy only, §6
```

- `post` → `POST share/cards/<id>/act {"action": "<id>", "values": {}}`.
- `edit_sheet` → open a bottom sheet from `card.form` (§5); its submit buttons
  post `{"action": "save_approve" | "save", "values": {...}}`.
- `buy` → §6.
- `link` → open `url`.
- **Unknown `type`** → do not render that button (never crash).
- Actions are already filtered per viewer: a non-admin gets `actions: []` on
  admin cards. The server still enforces everything.
- While a request is in flight, disable all buttons of that card (double taps
  are safe anyway — the server is idempotent).

`POST share/cards/<id>/act` responses:

| status | body | app does |
|---|---|---|
| 200 | `{"ok": true, "card": {...}}` | render the returned card |
| 400 | `{"ok": false, "reason": "invalid", "detail_bn", "detail_en", "errors": {"stop_loss": {"bn": "...", "en": "..."}}, "card": {...}}` | keep the sheet open, show each error under its field |
| 403 | `{"ok": false, "reason": "not_admin", "detail_bn", "detail_en"}` | snackbar |
| 404 | `{"ok": false, "reason": "not_found", ...}` | snackbar, drop actions |
| 409 | `{"ok": false, "reason": "already_decided", "detail_bn", "detail_en", "card": {...decided card...}}` | render the returned card, snackbar |
| 503 | `{"ok": false, "reason": "off", ...}` | snackbar (feature switched off) |

`GET share/cards/<id>` → `{"ok": true, "card": {...}}` (404 when the viewer is
not a member of the card's group).

---------------------------------------------------------------------------
## 5. Edit sheet (`card.form`)

```json
{
  "title_bn": "লেভেল ঠিক করুন", "title_en": "Edit levels",
  "fields": [
    {"key": "entry",     "label_bn": "এন্ট্রি",   "label_en": "Entry",     "type": "number", "value": 312.5, "required": true},
    {"key": "stop_loss", "label_bn": "স্টপ লস",  "label_en": "Stop loss", "type": "number", "value": 300.0, "required": true},
    {"key": "target",    "label_bn": "টার্গেট",   "label_en": "Target",    "type": "number", "value": 340.0, "required": true},
    {"key": "note",      "label_bn": "নোট",      "label_en": "Note",      "type": "text",   "value": "",   "required": false, "max_length": 500}
  ],
  "rule": "buy_levels",           // buy_levels | sell_levels | null
  "submit": [
    {"id": "save_approve", "label_bn": "সেভ করে অনুমোদন", "label_en": "Save and approve", "style": "primary"},
    {"id": "save",         "label_bn": "শুধু সেভ",        "label_en": "Save only",        "style": "secondary"}
  ]
}
```
Field `type`: `number` (decimal keyboard; send a JSON number), `text`
(send a string); unknown type → text field. The app may pre-check `rule`
(`buy_levels`: stop_loss < entry < target; `sell_levels`: target < entry <
stop_loss; all > 0) and show the same messages, but the **server is the
judge** (400 with `errors`). "Save only" keeps the card open (buttons stay);
"Save and approve" decides it.

---------------------------------------------------------------------------
## 6. VIP

`GET share/vip` →
```json
{
  "enabled": true,
  "active": true,
  "expires_at": "2027-01-15T09:30:00+00:00",   // null when never bought
  "days_left": 30,
  "status_text": "VIP চালু · ১৫ জানু ২০২৭ পর্যন্ত",
  "price": {"credits": 500, "days": 30,          // credits null = price not set yet
            "text_bn": "৫০০ ক্রেডিট / ৩০ দিন", "text_en": "500 credits / 30 days"},
  "can_buy": true,                                 // false while price not set or switch off
  "buy": {"endpoint": "/api/v1/share/vip/buy", "method": "POST",
          "product": "share_vip", "price_credits": 500, "days": 30},   // null when can_buy is false
  "vip_group_id": 78                               // circle_group_id to open after buying
}
```

Payment uses the EXISTING credits wallet (bought credits only — plan pool and
packs; free / ad credits never pay for VIP; the Profit Guard applies). The
price is set by the owner in Owner Admin; **unset/0 → `can_buy: false`, the
buy button is shown disabled with "দাম এখনো ঠিক হয়নি" / "Price not set yet"**
(never free).

The pinned card in the Public group is `kind: "vip_offer"` with one action:
```json
{"id": "buy_vip", "type": "buy", "style": "primary",
 "label_bn": "VIP কিনুন · ৫০০ ক্রেডিট", "label_en": "Buy VIP · 500 credits",
 "disabled": false,
 "buy": {"endpoint": "/api/v1/share/vip/buy", "method": "POST",
         "product": "share_vip", "price_credits": 500, "days": 30,
         "confirm_bn": "৫০০ ক্রেডিট দিয়ে ৩০ দিনের VIP কিনবেন?",
         "confirm_en": "Buy 30 days of VIP for 500 credits?"}}
```
**Keeping it visible (server-side, no app change):** the vip_offer card is a
pinned message, and the app only shows what is in the loaded message page.
So the server keeps it on the first page: when more than 15 newer messages
have pushed it down (and its copy is at least 6 hours old), the bot posts
the SAME card again (same `card_id`, same `state_url` / `act_url`), pins
the new copy and deletes the old copy (`manage.py share_tick`, each minute).
A member who joins later gets the current copy re-sealed to their key at
once. The group's `pinned_ids` always holds the current copy.

Its fresh state (GET card) is per viewer: an active VIP sees "VIP until …" and
the button becomes "Extend" (`label_*` changes; same action). Switch OFF →
`hidden: true`.

`buy` flow: show `buy.confirm_*`, then `POST share/vip/buy
{"product": "share_vip", "idem": "<uuid made once per tap>"}` →

| status | body | app does |
|---|---|---|
| 200 | `{"ok": true, "vip": {...GET share/vip object...}, "charged": 500, "balance": 120}` | success sheet, "Open VIP group" → `vip.vip_group_id` |
| 402 | `{"ok": false, "reason": "insufficient", "need": 500, "balance": 120, "topup_route": "credits", ...detail}` | open the existing Buy credits screen |
| 409 | `{"ok": false, "reason": "price_not_set", ...}` | snackbar |
| 429 | `{"ok": false, "reason": "guard_over", ...}` | snackbar (Profit Guard) |
| 503 | `{"ok": false, "reason": "off", ...}` | snackbar |

The same `idem` sent twice charges once (returns the first result).

Pushes: `share_vip_reminder` (3 days and 1 day before expiry) and
`share_vip_ended` (removed from the VIP group) with `data: {"route":
"share_vip", "chat_kind": "group", "chat_id": <circle_group_id>,
"group_id": <circle_group_id>}` — the VIP group for reminders, the Market
Analysis group (where the VIP card is) once VIP ended. The app opens My
Circle (and that group chat when it can).

---------------------------------------------------------------------------
## 7. Owner switch

One global switch in **Owner Admin → Assisto Share** (`ShareConfig.enabled`,
server-side; NOT a per-user feature flag, so the owner's own phone sees the
same as everyone). OFF by default. While OFF: the webhook still verifies,
logs and dedupes; nothing is posted to groups; `share/home.enabled` and
`share/vip.enabled` are false; the vip_offer card is `hidden: true`;
`share/vip/buy` → 503 `off`; `share/join` → 503 `off`;
`share/cards/<id>/act` still works for admin cards (decisions are stored and
held "pending delivery"). The bot posts NOTHING while OFF. The Share
groups are also left out of `GET circle/groups`, `GET communities` and
`GET community/<id>/groups` while OFF — except for each group's own admins
(the owner, the team profile, admins he added), so the owner can still open
them to prepare and test.

A snapshot inside an E2E message may itself say `hidden: true` (posted while
OFF): when `state_url` is set the app renders nothing until the fresh state
says `hidden: false`.

---------------------------------------------------------------------------
## 8. Error texts (all `detail_bn` / `detail_en`)

| reason | bn | en |
|---|---|---|
| not_admin | শুধু গ্রুপ অ্যাডমিন এটি করতে পারেন। | Only group admins can do this. |
| already_decided | এটি আগেই সিদ্ধান্ত হয়ে গেছে। | This was already decided. |
| invalid | কিছু ঘর ঠিক নেই — নিচে দেখুন। | Some fields are not right — see below. |
| not_found | কার্ডটি পাওয়া যায়নি। | Card not found. |
| off | Assisto Share এখন বন্ধ আছে। | Assisto Share is switched off right now. |
| price_not_set | VIP-এর দাম এখনো ঠিক হয়নি। | The VIP price is not set yet. |
| insufficient | পর্যাপ্ত ক্রেডিট নেই — আগে ক্রেডিট কিনুন। | Not enough credits — buy credits first. |
| guard_over | এই মুহূর্তে কেনা যাচ্ছে না, পরে আবার চেষ্টা করুন। | Can't buy right now, please try again later. |
| bad_action | এই বোতামটি আর চলে না। | This button no longer works. |

Field errors (edit sheet): `required` "এটি দিতে হবে" / "This is required";
`positive` "০-এর বেশি হতে হবে" / "Must be more than 0"; `buy_order` "কেনার জন্য:
স্টপ লস < এন্ট্রি < টার্গেট" / "For a buy: stop loss < entry < target";
`sell_order` "বিক্রির জন্য: টার্গেট < এন্ট্রি < স্টপ লস" / "For a sell: target <
entry < stop loss".

---------------------------------------------------------------------------
## 9. Webhooks (Assisto Share → us; not used by the app)

**One URL (sharehook, 22 Dec, QUESTIONS A1):** `POST
https://api.lifeassisto.com/api/v1/share/webhook` for all three channels. The
channel is `X-Assisto-Channel` and must equal the signed body's `channel`
(`public | vip | admin`). Signed with `SHARE_WEBHOOK_SECRET` (server env,
`~/.assisto_share.env`); unset → 503 `not_configured`, nothing accepted.

The old per-channel URLs `POST .../api/integrations/share/vip|public|admin`
still work; each takes its own `SHARE_SECRET_<CH>` and, when that is unset,
`SHARE_WEBHOOK_SECRET`.

Checks: `X-Assisto-Signature: sha256=hex(HMAC_SHA256(secret, "{ts}.{raw body}"))`
(constant time), `|now − X-Assisto-Timestamp| ≤ 300 s`, the same signature
again within 10 min of its delivery being stored is a replay (`200 {"ok": true, "duplicate": true,
"replay": true}`, nothing done; a delivery that failed before it was stored is accepted again on retry). Answers: 200 `{ok, duplicate, id}`; 401
bad_signature / stale; 400 bad_json / channel_mismatch / unknown_channel /
bad_event_id / bad_version / bad_action / parent_required; 413 too_large;
503 not_configured.

**Envelope (A2):** `event_id` (≤ 80 chars, stable per logical post),
`version` (create = 1, +1 per change), `action` (`create | edit | delete`),
`kind` (`signal | signal_update | brief | news | post | scorecard | test`),
`parent_event_id` (signal_update), `sent_at`, `text {bn, en}`, `image_url`
(https on shareassisto.halaladz.com, ≤ 2 MB PNG/JPEG) or base64 `image`
(≤ 2 MB). DB unique `(channel, event_id, version)`; one card per
`(channel, event_id)`.
- the first version seen (create, or an edit that arrived first) posts the
  card once (one normal group push);
- a higher version edits the SAME card: the bot's same group message is
  re-sealed in place (`edited_at` set) to the members who got it — no push;
- `delete` → the card's fresh state is `hidden: true` and the group message
  is deleted for everyone (normal "message deleted" bubble); a delete that
  comes first leaves a tombstone, so the late create never posts;
- an equal or lower version than the one applied is ignored (logged);
- `signal_update` → the parent signal's `status` + `updates[]` change (parent
  re-sealed, no push) and the bot posts a short reply card — WITHOUT
  `reply_to` (app 10422 would quote the card's raw JSON, §11); the reply card
  carries `parent_card_id` instead. An update that comes before its parent waits and is
  applied when the parent arrives.
- `test` → posted to the **admin** group only (even while the switch is
  OFF); on public / vip it is only logged.

Old-contract payloads (no `event_id`: `event = new_signal | daily_brief |
stop_hit | target_hit | signal_closed | admin_review | test`) keep working:
their event_id is `"{event}:{ref}:{channel}"`, version 1.

**Switch:** while OFF nothing is posted to the public or VIP group; the
ADMIN group (owner + his admins only) is fed so tests can be seen first.

### Envelope cards (kind `signal`, `signal_update`, `brief`, `news`, `post`, `scorecard`, `notice`)
Every envelope card has `state_url` (the app fetches the fresh card, so an
edit shows even where the old snapshot is cached). A `signal` card also has
the structured block (unknown keys are ignored by builds that do not draw it):
```json
"signal": {"type": "signal", "code": "GP", "name": "Grameenphone",
           "buy_zone_low": 310, "buy_zone_high": 315, "entry": null,
           "stop_loss": 300, "targets": [330, 340], "score": 87,
           "reason": {"bn": "…", "en": "…"}, "status": "tp1_hit",
           "chart_url": "https://shareassisto.halaladz.com/…",
           "sent_at": "2026-12-22T09:30:00+00:00",
           "updates": [{"event_id": "…", "type": "tp", "level": 1, "price": 330,
                        "net_return": 0.06, "at": "…", "line_bn": "…", "line_en": "…"}]}
```
plus the generic fields every build already draws: `title` (code · name),
`subtitle` (time · status), `lines` (buy zone, targets, score, reason, last
updates), `levels`, and a `link` action "Open chart" (`url` = chart_url).

fix-25dec (owner 25 Dec 2026), envelope `signal` cards:
- No stop-loss line and `status_text` is `null`: the stop loss is the
  `levels.stop_loss` tile and the status is the `badge`.
- No "Target 1" line until a target is hit (target 1 is the `levels.target`
  tile); from the first hit every target line is sent, reached ones with "✓".
- Prices in `levels.*` and in the `signal` block are numbers with at most 2
  decimals (400.696166 → 400.7); every price in a text line too (`fmt`).
- Status `pending` → badge "অপেক্ষায়" / "Pending" (no tone).
- `disclaimer` (every Share card): Share may send `{"bn": "…", "en": "…"}`;
  the card's `disclaimer` is then only the viewer's language. Cards stored
  before this fix kept that dict as text and are read back the same way; one
  that was cut off shows our own disclaimer in the viewer's language. A
  plain one-language text keeps the old rule (bn: our Bangla line + theirs). `signal_update` cards: title "🎯 GP · Target 1
hit", lines price / net, `text` = Share's wording.

---------------------------------------------------------------------------
## 10. Forward compatibility (must)

- Unknown `kind` → generic card; unknown action `type` → button not shown;
  unknown field `type` → text field; unknown top-level keys → ignored;
  `v` > 1 → still try the generic layout, else `fallback_text`.
- Never hard-code Share texts, prices, group ids or button sets in the app —
  everything comes from the card / `share/home` / `share/vip`.

---------------------------------------------------------------------------
## 11. v1.1 additions (branch `ci/share-card`, waiting for the owner's yes on mockup 22)

All additive: every field is optional, `v` stays 1, older builds ignore them.

- `levels.buy_zone_low`, `levels.buy_zone_high` — both > 0 (the app orders
  them). Drawn as one "Buy zone ৳312–316" tile instead of the entry tile.
  Keep sending `levels.entry` for older builds.
- `levels.targets` — `[330, 345]` or `[{"value": 330, "hit": true}, ...]`
  (max 6); `levels.targets_hit` — how many from the start are reached.
  Drawn as "Target 1", "Target 2" ... tiles, a reached one ticked, instead of
  the single target tile. Keep sending `levels.target` (= targets[0]).
- `score` — number 0–100 (out of range → ignored). Drawn as a small meter.
- `lines[].role` — `zone` | `targets` | `score`: a build that draws that part
  natively hides the line; older builds show it. So send e.g.
  `{"text": "Score 78/100", "role": "score"}` and every build shows the score
  exactly once.
- Status = `badge {text, tone}` (open → `info`, entry hit → `public`, a target
  hit → `good`, stopped → `bad`, closed / expired → no tone). Time = `subtitle`.
  Chart button = an action `{"type": "link", "url": "https://shareassisto.halaladz.com/analyze/GP"}`.
- Updates (TP / SL / exit): change the card behind `state_url` (status badge,
  `targets_hit`, lines) AND post a short normal text message from the bot.
  v1.1 builds re-ask every card on screen when a new message, edit or delete
  arrives in the open chat; older builds show the new state when the chat is
  opened again. Do NOT set `reply_to` on the short reply for older builds:
  their quote box shows the card's raw JSON (v1.1 quotes `fallback_text`).
- Delete: delete the message for everyone, or return `"hidden": true` from
  `state_url` (a 404 keeps the old snapshot on screen).

Server (ci/share-webhook) sends for envelope `signal` cards: `levels.buy_zone_low/high`
(when both > 0), `levels.targets` (numbers, max 6) + `levels.targets_hit` (a count),
`score`, lines with `role` zone / targets (one line per target, "Target 2: ৳345",
"✓" when reached; target 1's line only after a target is hit) / score / reason
in the member's language, the status as `badge` (no `status_text`, no stop-loss
line), the time as `subtitle`, and the https chart `link`. Update replies carry
`parent_card_id` and never `reply_to`.

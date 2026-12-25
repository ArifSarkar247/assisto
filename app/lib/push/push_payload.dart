import 'dart:convert';

/// Pure (no Flutter, no plugins) model of an Assisto FCM data payload.
///
/// Backend contract (backend/core/push.py `push_to_user`): every value is a
/// STRING. Always present: `kind, title, body, lang, channel, sent_at`. Extras
/// per kind, e.g. call: `call_id, caller_id, caller_name, video, chat_id,
/// route`; message: `message_id, chat_kind, chat_id, sender_id, sender_name,
/// route`; reminder: `reminder_id, due_at, route`; sos: `from_user_id,
/// from_name, lat, lng, silent, route`.
///
/// Calls / call_cancel / SOS arrive DATA-ONLY (the app draws the UI itself).
class PushChannels {
  PushChannels._();

  static const messages = 'messages';
  static const calls = 'calls';
  static const reminders = 'reminders';
  static const alerts = 'alerts';
  static const sos = 'sos';
  static const missedCalls = 'missed_calls'; // c2-calls
  static const offers = 'offers'; // p2-money: brand offers (opt-in, max 2/day)

  static const all = [messages, calls, reminders, alerts, sos, missedCalls, offers];

  /// kind -> channel (mirror of push.CHANNELS; used when `channel` is absent).
  static const byKind = {
    'message': messages,
    'call': calls,
    'call_cancel': calls,
    'reminder': reminders,
    'family_alert': alerts,
    'owner_alert': alerts,
    'shop_alert': alerts,
    'sos': sos,
    'missed_call': missedCalls,
    'message_request': messages, // mr1
    'offer': offers, // p2-money
    'meter_low': alerts, // remmeter: prepaid meter running low
    'agent_approval': alerts, // agent-core WP-APP: Approve / Reject actions
    'agent_nudge': alerts, // agent-proactive (Agent Core nudge / brief)
    'doc_expiry': reminders, // vault100: a vault document expires soon
    'dues': reminders, // tagada2: a shop's reminder / message (My Dues)
    'budget_alert': alerts, // remhbud: an expense crossed 80% / 100% of a budget
    'channel_post': messages, // channels: a new post in a followed channel
    'community_join': messages, // channels: join request / approved
    'market': alerts, // amarket: new need / new offer / accepted deal
    'halaladz': alerts, // halaladz: a HalalAdz notice / support-chat reply
    'job_alert': alerts, // mock07: a saved job search has new jobs
    // carecall: the Care Call ring (full-screen, call channel), the consent
    // request and the setter's confirmed / did-not-answer update
    'carecall': calls,
    'carecall_invite': alerts,
    'carecall_status': alerts,
    // fcelder: Silent Watch — "Are you OK?" to the elder, the family ladder
    // (safety: loud), outcomes (normal alerts)
    'silentwatch_ask': sos,
    'silentwatch_alert': sos,
    'silentwatch_ok': alerts,
    'silentwatch_checking': alerts,
    'silentwatch_off': alerts,
    'elder_setup_done': alerts,
  };
}

class PushPayload {
  PushPayload(Map<String, String> data) : data = Map.unmodifiable(data);

  final Map<String, String> data;

  /// Accepts the raw FCM `RemoteMessage.data` map (values may be non-strings
  /// in tests); every value is stringified, nulls dropped.
  factory PushPayload.fromData(Map<dynamic, dynamic>? raw) {
    final out = <String, String>{};
    (raw ?? const {}).forEach((k, v) {
      if (k == null || v == null) return;
      out['$k'] = '$v';
    });
    return PushPayload(out);
  }

  /// Payload stored on a local notification (tap / action round-trip).
  static PushPayload? decode(String? s) {
    if (s == null || s.isEmpty) return null;
    try {
      final m = jsonDecode(s);
      if (m is Map) return PushPayload.fromData(m);
    } catch (_) {}
    return null;
  }

  String encode() => jsonEncode(data);

  String _s(String k) => (data[k] ?? '').trim();

  String get kind => _s('kind');
  String get title => _s('title');
  String get body => _s('body');
  String get lang => _s('lang') == 'en' ? 'en' : 'bn';
  String get route => _s('route');
  String get channel {
    final c = _s('channel');
    if (PushChannels.all.contains(c)) return c;
    return PushChannels.byKind[kind] ?? PushChannels.alerts;
  }

  String get callId => _s('call_id');
  String get chatId => _s('chat_id');
  String get callerName => _s('caller_name');
  String get callerPhoto => _s('caller_photo'); // x1-calls (signed URL)
  String get callerId => _s('caller_id');

  /// x1-calls: FCM "call_signal" nudge — poll the call queue now (no UI).
  bool get isCallNudge => kind == 'call_signal';
  bool get isVideo => _s('video') == 'true';
  bool get silent => _s('silent') == 'true';

  bool get isKnownKind => PushChannels.byKind.containsKey(kind);
  bool get isCall => kind == 'call';

  /// cctvescalate C3: a CCTV ALARM ring (same call push, never a voice
  /// line) — the alert's event id, or null for a normal call.
  int? get cctvEventId =>
      isCall ? int.tryParse(_s('cctv_event_id')) : null;
  bool get isCctvAlarmCall => cctvEventId != null;
  bool get isCallCancel => kind == 'call_cancel';
  bool get isMissedCall => kind == 'missed_call'; // c2-calls
  bool get isSos => kind == 'sos';
  bool get isAgentApproval => kind == 'agent_approval'; // agent-core WP-APP

  /// Calls and SOS take over the screen (full-screen intent).
  bool get wantsFullScreen => isCall || isSos;

  /// The backend marks these data-only, so the app must draw them itself even
  /// when it is in the background.
  bool get isDataOnly => isCall || isCallCancel || isSos;

  /// Stable Android notification id. A call and its cancel share the id so a
  /// cancel can dismiss the ringing; messages from one chat collapse into one.
  int get notificationId {
    String key;
    if ((isCall || isCallCancel) && callId.isNotEmpty) {
      key = 'call-$callId';
    } else if (isMissedCall && _s('group_key').isNotEmpty) {
      // x1-calls A1-g: ONE "T Shanto BD (6)" notification per caller
      key = 'missed-${_s('group_key')}';
    } else if (isMissedCall && callId.isNotEmpty) {
      key = 'missed-$callId';
    } else if (kind == 'message_request' && _s('sender_id').isNotEmpty) {
      // mr1: ONE notification per sender (a new message replaces it)
      key = 'msgreq-${_s('sender_id')}';
    } else if (kind == 'message' && chatId.isNotEmpty) {
      key = 'chat-${_s('chat_kind')}-$chatId';
    } else if (kind == 'channel_post' && _s('channel_id').isNotEmpty) {
      // channels: ONE notification per channel (the newest post replaces it)
      key = 'chpost-${_s('channel_id')}';
    } else if (kind == 'agent_approval' && _s('approval_id').isNotEmpty) {
      // agent-core: one notification per approval (Reject removes it)
      key = 'agentap-${_s('approval_id')}';
    } else if (kind == 'reminder' && _s('reminder_id').isNotEmpty) {
      key = 'rem-${_s('reminder_id')}';
    } else if (kind == 'sos' && _s('delivery_id').isNotEmpty) {
      // fcsos: one alarm per received SOS (its page cancels exactly this one)
      key = 'sos-${_s('delivery_id')}';
    } else if (kind == 'shop_alert' && _s('event_id').isNotEmpty) {
      // flag-cctv-e2e: ONE notification per CCTV alert — a resend / repeat
      // of the same alert replaces it, never a second buzz
      key = 'shopev-${_s('event_id')}';
    } else if (kind == 'carecall' && _s('slot_key').isNotEmpty) {
      // carecall: the SAME id as the phone's own alarm for this ring
      // (carecall_plan.dart ccNotifId), so the two never show twice
      key = 'cc-${_s('slot_key')}-${_s('attempt')}';
    } else {
      key = '$kind-${_s('sent_at')}-${_s('message_id')}${_s('event_id')}';
    }
    return stableHash(key);
  }

  /// FNV-1a 31-bit — identical across isolates/launches (String.hashCode is
  /// not guaranteed stable between runs, and the background isolate must
  /// compute the same id as the UI isolate to cancel a ring).
  static int stableHash(String s) {
    var h = 0x811c9dc5;
    for (final c in utf8.encode(s)) {
      h ^= c;
      h = (h * 0x01000193) & 0xffffffff;
    }
    return h & 0x7fffffff;
  }
}

/// Where a tapped push should land. [chatNavRoute] is a key of
/// `ChatNav.routes`; [openIncomingCall] means "open the My Circle call screen
/// for this call (incoming)".
class PushTarget {
  const PushTarget({this.chatNavRoute, this.openIncomingCall = false});
  final String? chatNavRoute;
  final bool openIncomingCall;

  @override
  String toString() =>
      'PushTarget(route: $chatNavRoute, call: $openIncomingCall)';
}

class PushRouting {
  PushRouting._();

  /// backend `route` value -> ChatNav route key.
  static const routeMap = {
    'circle/chat': 'messages',
    'circle/group': 'messages',
    'circle/requests': 'messages', // mr1
    // assisto-share: VIP reminder / ended pushes open My Circle (the Share
    // groups + the pinned VIP card live there)
    'share_vip': 'messages',
    'circle/call': 'circle_calls',
    'circle/calls': 'circle_calls',
    'reminders': 'reminders',
    'tasks': 'task_manager', // p2plan: shared task list assign / done
    'planner': 'day_planner', // p2plan
    'alerts': 'notifications',
    // family100: SOS + family alerts open the family alerts screen
    'safety/sos': 'family_alerts',
    'family/alerts': 'family_alerts',
    'security/lost-phone': 'my_lost_phone',
    // at100: a trusted contact's anti-theft alert -> the phones they help protect
    'security/watch-phone': 'watched_phones',
    // journey100: Safe Journey pushes
    'journey': 'journey', // the traveller: Are you OK? / routine
    'journey/watch': 'journey_watch', // a watcher: started/late/arrived...
    'journey/wellness': 'journey_settings', // a parent: Is everything OK?
    // owner idea 1: guardian-requested journey (ask / accept / start / stop)
    'journey/requests': 'journey_requests',
    'business/shop-box': 'shop_box',
    'watchman': 'watchman', // cctv1
    'watchman/inbox': 'watchman_inbox', // cctvx: an alert passed to me / a shared clip
    'watchman/sos_live': 'watchman_sos_live', // cctvarm: SOS at home -> home camera live
    'retention_inbox': 'retention_inbox', // retention1 (customer)
    'retention_auto': 'retention_auto', // retention1 (owner: a reply)
    'business/khata': 'khata', // ledger100: scheduled tagada nudge
    'kids_watch': 'kids_watch', // kidswatch: a parent (arrived / late / voice / alarm)
    'guardians': 'guardians', // guardian2: approve / approved / removed
    'school_mode': 'school_mode', // kidswatch: the child (invite / are you OK?)
    'missing_alert': 'missing_alert', // missing: new / tip / found / I am safe / co-sign
    'blood_panel': 'blood_panel', // blood: urgent request / responder / message / eligible again
    'blood_donor': 'blood_panel', // ownerfix: an old blood-donor link -> the one panel
    'blood': 'blood_panel', // ownerfix: same
    'kid_audio': 'kid_audio', // kidaudio: consent asked / listen / ended / refused
    'business': 'business',
    'owner': 'analytics',
    'account/delete': 'account_delete', // dl1
    'prepaid_meter': 'prepaid_meter', // remmeter
    'agent/approval': 'agent_approvals', // agent-core WP-APP
    'agent': 'agent_core', // agent-proactive nudge / brief -> the agent screen
    'vault': 'documents', // vault100: expiry push / PIN-reset notice
    'my_dues': 'my_dues', // tagada2: customer — a shop's reminder / message
    'watch_feed': 'watch_feed', // lifebar: a watcher saw a change
    'exam': 'exam', // lifebar: the exam-result page changed
    'channels': 'channels', // channels: a new channel post
    'communities': 'communities', // channels: community join request
    'market': 'market', // amarket: Assisto Market (flag-gated route)
    'carecall': 'carecall', // carecall: Care Call home (flag-gated route)
    'silentwatch_family': 'elder_watch', // fcelder: "Check on Ammu" -> Silent Watch
    'business/daily': 'biz_daily', // bizai2: the owner's 9 pm shop summary
    'career/alerts': 'job_alerts', // mock07: new jobs for a saved search

    // vision-5: "Ramadan starts tomorrow" (the owner's official date)
    'ramadan': 'ramadan',
  };

  /// kind -> fallback route when `route` is missing/unknown.
  static const kindMap = {
    'message': 'messages',
    'message_request': 'messages', // mr1
    'call_cancel': 'circle_calls',
    'missed_call': 'circle_calls',
    'reminder': 'reminders',
    'family_alert': 'notifications',
    'owner_alert': 'notifications',
    'shop_alert': 'shop_box',
    'sos': 'family_alerts',
    'meter_low': 'prepaid_meter', // remmeter
    'agent_approval': 'agent_approvals', // agent-core WP-APP
    'agent_nudge': 'agent_core', // agent-proactive (flag-gated route)
    'doc_expiry': 'documents', // vault100
    'dues': 'my_dues', // tagada2
    'budget_alert': 'budget', // remhbud: opens the Budget page
    'channel_post': 'channels', // channels: My Circle -> Channels
    'community_join': 'communities', // channels: My Circle -> Communities
    'market': 'market', // amarket: Assisto Market (flag-gated route)
    'job_alert': 'job_alerts', // mock07: Job alerts
    'carecall_invite': 'carecall', // carecall
    'carecall_status': 'carecall', // carecall
    'silentwatch_alert': 'elder_watch', // fcelder
    'silentwatch_ok': 'elder_watch', // fcelder
    'silentwatch_checking': 'elder_watch', // fcelder
    'silentwatch_off': 'elder_watch', // fcelder
    'elder_setup_done': 'elder_watch', // fcelder
  };

  /// tagada2: a shop push {route:'business/khata', open:'chat', business_id,
  /// party_id, party_name?} opens that customer's khata chat. Null when any
  /// id is missing (then the plain khata route applies).
  static ({int businessId, int partyId, String name})? khataChatOf(
      PushPayload p) {
    if (p.route != 'business/khata' || p.data['open'] != 'chat') return null;
    final b = int.tryParse(p.data['business_id'] ?? '');
    final party = int.tryParse(p.data['party_id'] ?? '');
    if (b == null || party == null || b <= 0 || party <= 0) return null;
    return (businessId: b, partyId: party, name: (p.data['party_name'] ?? '').trim());
  }

  /// [action] is the local-notification action id ('accept' / 'decline' /
  /// null for a plain tap). Decline never opens anything.
  static PushTarget? targetFor(PushPayload p, {String? action}) {
    if (action == 'decline') return null;
    if (p.isCall) {
      if (p.chatId.isEmpty) {
        return const PushTarget(chatNavRoute: 'circle_calls');
      }
      return const PushTarget(openIncomingCall: true);
    }
    final r = routeMap[p.route] ?? kindMap[p.kind];
    if (r == null) return null;
    return PushTarget(chatNavRoute: r);
  }
}


/// circle-extras (row 48): the channel a "new channel post" push opens, or
/// null (any other push). The server sends {route: channels, channel_id}.
int? channelPostTarget(Map<String, String> data) {
  final kind = data['kind'] ?? data['type'] ?? '';
  final route = data['route'] ?? '';
  if (kind != 'channel_post' && route != 'channels') return null;
  final id = int.tryParse(data['channel_id'] ?? '');
  return (id != null && id > 0) ? id : null;
}

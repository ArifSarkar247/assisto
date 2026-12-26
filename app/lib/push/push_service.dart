import '../screens/group_call_screen.dart' show GroupCallScreen, groupRoomOf; // group-calls
import '../services/journey_habits.dart'; // sjstart2
import '../screens/journey_start_screen.dart' show JourneyStartScreen; // sjstart2
import '../audio/msg_open_tick.dart'; // circlebub
import '../messaging/in_call_bubbles.dart' show InCallBubbles; // bubbles2
import '../messaging/msg_push_done.dart'; // notifs
import '../carecall/carecall_alarms.dart' show CareCallActions, CareCallAlarms; // carecall
import '../carecall/carecall_api.dart' show HttpCareCallApi; // carecall
import '../carecall/carecall_ring_screen.dart'; // carecall
import '../screens/train/dest_alarm_screen.dart' show DestAlarmScreen; // sjtrain
import '../train/dest_alarm_fullscreen.dart' show DestAlarmFullScreen; // sjtrain
import '../train/dest_alarm_service.dart' show DestAlarmController; // sjtrain
import '../reminders/reminder_actions.dart' show ReminderActions; // remnotes
import '../reminders/reminder_freshness.dart' show ReminderFreshness; // proof-notif
import '../screens/business/khata_chat_screen.dart' show ChatSide, KhataChatScreen; // tagada2
import '../screens/messenger/channel_detail_screen.dart' show ChannelDetailScreen; // circle-extras
import '../crypto/key_wiring.dart';
import 'dart:async';

import 'package:url_launcher/url_launcher.dart';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:package_info_plus/package_info_plus.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../alerts_fg.dart';
import '../api.dart';
import '../calls/call_native.dart';
import '../calls/call_launch.dart'; // calls-a
import '../calls/ring_checklist.dart';
import '../calls/call_reply.dart';
import '../calls/call_runtime.dart';
import '../calls/kid_audio_child.dart'; // kidaudio
import '../config.dart';
import '../notifications.dart';
import '../state.dart';
import '../screens/delete_account_screen.dart';
import '../widgets/chatnav.dart';
import '../screens/circle_call_screen.dart';
import '../screens/watchman/cctv_alarm_call_screen.dart'; // cctvescalate
import 'incoming_call_screen.dart';
import 'push_api.dart';
import 'push_binding.dart';
import 'push_bridge.dart';
import 'push_notifier.dart';
import '../ads/app_open_gate.dart' show AppEntry;
import 'push_payload.dart';
import '../halaladz/halaladz_api.dart' show hzSafeUri; // halaladz
import '../halaladz/halaladz_support_screen.dart'; // halaladz
import '../messaging/badges_bus.dart';
import '../messaging/c3_api.dart';
import '../messaging/chat_opener.dart';
import '../messaging/media/media_outbox.dart'; // circle2
import '../messaging/msg_native.dart';
import '../messaging/outbox.dart'; // circle2
import '../messaging/msg_notify.dart';
import '../messaging/receipt_ack.dart';
import '../messaging/receipt_bus.dart';
import '../realtime/realtime_channel.dart';
import '../family_alerts_api.dart'; // family100
import '../family_sos/sos_alarm_screen.dart'; // fcsos
import 'family_alert_receipt.dart'; // family100
import '../screens/agent_core/agent_core_push.dart'; // agent-core WP-APP
import '../messaging/ai_reply/ai_reply.dart' show AiReplyHttp; // ai-reply-core
import '../screens/watchman/watchman_alerts.dart'; // flag-cctv-e2e
import '../screens/watchman/watchman_source.dart'; // flag-cctv-e2e
import '../ps/ps_suggest_service.dart'; // ps-suggest (mockup 82)
import '../widgets/app_sheet.dart' show showAppSheet; // ps-suggest
import '../ps/ps_suggest_screens.dart' show PsSuggestConfirmSheet, psgConfirmTitleFor; // ps-suggest

/// App-wide navigator, so a tapped push can open a screen from anywhere.
final GlobalKey<NavigatorState> appNavigatorKey = GlobalKey<NavigatorState>();

/// Orchestrates FCM on the UI isolate: lazy init, token registration with the
/// backend, foreground display, tap routing and logout cleanup.
///
/// LAZY + CRASH-GUARDED: [start] is called after the first frame (and is a
/// no-op in startup safe-mode); every step has its own try/catch, so a push
/// failure can never take the app down. Without Firebase in the build
/// ([NoopPushBridge]) only the local-notification parts run.
class PushService {
  PushService._();
  static final PushService instance = PushService._();

  PushBridge bridge = createPushBridge();

  AppState? _app;
  GlobalKey<NavigatorState>? _nav;
  bool _started = false;
  String? _registeredToken;
  bool _wasLoggedIn = false;

  /// A tap that arrived before the user/session was ready.
  ({PushPayload payload, String? action})? _pending;

  final _subs = <StreamSubscription<dynamic>>[];

  /// Fires the call_id of every call_cancel we receive (the ringing screen
  /// listens and closes itself).
  final StreamController<String> _cancelled =
      StreamController<String>.broadcast();
  Stream<String> get callCancelled => _cancelled.stream;

  /// Did Firebase initialise in this build? (Settings shows it honestly.)
  final ValueNotifier<bool> available = ValueNotifier<bool>(false);

  static const _permAskedKey = 'push_perm_asked_v1';

  /// [realtimeOnly] (ty1): STARTUP SAFE MODE (the previous launch never
  /// reached home) and the reality harness. Firebase, the notification
  /// permission ask and the native bubble/shortcut bridge are skipped, but
  /// the pure-Dart real-time loop still starts — in-app incoming calls,
  /// typing / online and live ticks. Before ty1 safe mode skipped ALL of
  /// this, so a phone whose last launch was killed on the splash could not
  /// ring for a My Circle call for a whole session (owner rule: calls are
  /// never blocked).
  Future<void> start(AppState app,
      {GlobalKey<NavigatorState>? navigatorKey,
      bool realtimeOnly = false}) async {
    if (_started) {
      _rebind(app);
      return;
    }
    _started = true;
    _app = app;
    _nav = navigatorKey ?? appNavigatorKey;
    _wasLoggedIn = app.loggedIn;
    if (realtimeOnly) {
      Notifications.onResponse = _onLocalResponse;
      available.value = false;
      _realtimeOnly = true;
      unawaited(_setPushOk(false));
      app.addListener(_onAppChanged);
      _onAppChanged();
      try {
        await CallRuntime.instance
            .start(app, _nav ?? appNavigatorKey, pushAvailable: false);
      } catch (_) {}
      return;
    }

    // 1) Local-notification taps / actions (UI isolate).
    Notifications.onResponse = _onLocalResponse;
    // ps-suggest (mockup 82): native hand-overs -> one local proposal; the
    // message text stays in memory only. Does nothing unless really allowed.
    PsSuggestService.show = (p, sender) => Notifications.showPayload(
        7301, psgConfirmTitleFor(_lang()), sender.isEmpty ? p.title : '${p.title} — $sender', p.toPayload());
    PsSuggestService.wire();
    unawaited(PsSuggestService.sync());
    // ring-everywhere: the native ring's ack needs the API base (no token).
    unawaited(_nativeConfig());
    try {
      await PushNotifier.createChannels(_lang());
    } catch (_) {}
    try {
      final launch = await Notifications.launchResponse();
      if (launch != null) _onLocalResponse(launch);
    } catch (_) {}

    // 2) Firebase (key-gated by google-services.json in the build).
    bool ok = false;
    try {
      ok = await bridge.init();
    } catch (_) {
      ok = false;
    }
    available.value = ok;
    if (!ok) unawaited(_setPushOk(false));
    if (ok) {
      try {
        _subs.add(bridge.onMessage.listen(_onForeground, onError: (_) {}));
        _subs.add(bridge.onMessageOpenedApp
            .listen((d) => _open(PushPayload.fromData(d), null),
                onError: (_) {}));
        _subs.add(bridge.onTokenRefresh
            .listen((t) => unawaited(_register(t)), onError: (_) {}));
        final initial = await bridge.getInitialMessage();
        if (initial != null) _open(PushPayload.fromData(initial), null);
      } catch (_) {}
    }

    app.addListener(_onAppChanged);
    _onAppChanged();
    // c2-calls: real-time transport + instant in-app incoming calls.
    try {
      await CallRuntime.instance.start(app, _nav ?? appNavigatorKey,
          pushAvailable: ok);
    } catch (_) {}

    // c3-msg: a bubble / conversation shortcut asked for one chat.
    MsgNative.onOpenChat((key) {
      final c = ChatOpener.parse(key);
      if (c != null) _openChat(c.kind, c.id);
    });
    try {
      final key = await MsgNative.takeLaunchChat();
      final c = ChatOpener.parse(key);
      if (c != null) {
        _openChat(c.kind, c.id);
      }
    } catch (_) {}
  }

  bool _realtimeOnly = false;
  bool _rtBackWired = false; // circle2

  /// ty1: [start] again with a DIFFERENT AppState (the reality harness boots
  /// a fresh one per flow, like closing and reopening the app): follow it.
  /// The shared transport resolves the current session per request, so the
  /// chat screens / receipts / badges keep their subscriptions.
  void _rebind(AppState app) {
    final old = _app;
    if (identical(old, app)) return;
    old?.removeListener(_onAppChanged);
    _app = app;
    _wasLoggedIn = app.loggedIn;
    app.addListener(_onAppChanged);
    _onAppChanged();
    try {
      unawaited(CallRuntime.instance.start(app, _nav ?? appNavigatorKey,
          pushAvailable: available.value));
    } catch (_) {}
  }

  /// c3-msg: app foregrounded (start / resume) — tell the server this device
  /// has fetched (delivered ✓✓ for senders) and resume the realtime channel.
  /// One cheap request; silent on failure.
  void onForegroundChanged(bool fg) {
    try {
      RealtimeChannel.instance.setForeground(fg);
    } catch (_) {}
    if (fg) unawaited(_syncReceipts());
    if (!fg) ReceiptBus.instance.relax(); // x2-ticks: no fast poll in bg
    if (fg && !_realtimeOnly) {
      // ring-everywhere: back online -> calls this phone never got, and a
      // fresh token registration now and then (FCM may rotate it while the
      // app was killed and the plugin could not tell us).
      unawaited(fetchMissedCalls());
      final last = _registeredAt;
      if (last == null ||
          DateTime.now().difference(last) > reRegisterEvery) {
        _registeredToken = null;
        unawaited(_register(null));
      }
    }
  }

  /// ring-everywhere: re-register the FCM token at most this often on resume.
  /// calls95: 6 h (was 12 h) — a token FCM rotated while the app was killed
  /// is picked up the same day; every cold start registers anyway.
  static const reRegisterEvery = Duration(hours: 6);

  /// calls95: the token this install registered last (survives restarts), so
  /// a rotated token REPLACES its old server row instead of leaving a dead
  /// one behind for the ring push to wait on.
  static const lastTokenKey = 'push_last_token_v1';
  DateTime? _registeredAt;
  DateTime? _missedFetchedAt;

  Future<void> _nativeConfig() async {
    try {
      String ver = '';
      try {
        final info = await PackageInfo.fromPlatform();
        ver = '${info.version}+${info.buildNumber}';
      } catch (_) {}
      await CallNative.setNativeConfig(AppConfig.api('/').toString(), ver);
    } catch (_) {}
  }

  /// ring-everywhere: GET circle/calls/missed_pending and draw each
  /// never-delivered missed call ONCE (the server clears what it returns;
  /// the notification id is per caller, so an FCM copy replaces it).
  Future<int> fetchMissedCalls({bool force = false}) async {
    final app = _app;
    if (app == null || !app.loggedIn || app.loading) return 0;
    final last = _missedFetchedAt;
    if (!force &&
        last != null &&
        DateTime.now().difference(last) < const Duration(seconds: 60)) {
      return 0;
    }
    _missedFetchedAt = DateTime.now();
    try {
      final r = await app.api
          .missedPending()
          .timeout(const Duration(seconds: 10));
      final items = r['items'];
      if (items is! List) return 0;
      var n = 0;
      for (final it in items) {
        if (it is! Map) continue;
        final p = PushPayload.fromData(it);
        if (!p.isMissedCall) continue;
        await PushNotifier.show(p);
        n++;
      }
      // calls95: rings this phone never got -> the per-brand setup
      // checklist comes back (banner + badge), never a blocking screen.
      if (n > 0) unawaited(RingChecklist.onMissedRing());
      return n;
    } catch (_) {
      return 0;
    }
  }

  Future<void> _syncReceipts() async {
    final app = _app;
    if (app == null || !app.loggedIn) return;
    // x2-ticks: acks queued while offline (any isolate) go out first.
    try {
      final tok = app.api.token;
      await ReceiptAck(token: () async => tok).flush();
    } catch (_) {}
    try {
      await app.api.c3ReceiptsSync().timeout(const Duration(seconds: 10));
    } catch (_) {}
  }

  ({String kind, int id, bool quickReply})? _pendingChat;

  void _openChat(String kind, int id, {bool quickReply = false}) {
    final app = _app;
    final nav = _nav?.currentState;
    if (app == null || app.loading || !app.loggedIn || nav == null) {
      _pendingChat = (kind: kind, id: id, quickReply: quickReply);
      return;
    }
    unawaited(ChatOpener.open(nav, app.api, kind, id, quickReply: quickReply));
  }

  /// call-reply: an incoming call's Reply (native ring, Dart-drawn ring or
  /// the in-app incoming screen). The call is DECLINED exactly like Decline
  /// (server event; the native ring already sent its signed decline ack — a
  /// second decline is a server no-op), the ring is cleared, then that
  /// person's chat opens with the quick-reply sheet. Returns false when this
  /// payload cannot be replied to (group / no chat): it is then a plain
  /// decline.
  bool onCallReply(PushPayload p, {bool decline = true}) {
    AppEntry.mark('call'); // p2-money: never an app-open ad for a call entry
    if (!p.isCall) return false;
    if (decline) {
      unawaited(PushNotifier.declineCall(p.callId, token: _app?.api.token));
    }
    unawaited(PushNotifier.cancelCall(p.callId));
    try {
      unawaited(CallRuntime.instance.stopRinging());
    } catch (_) {}
    final id = CallReply.memberId(p);
    if (id == null) return false;
    _openChat('member', id, quickReply: true);
    return true;
  }

  String _lang() {
    final l = _app?.locale?.languageCode;
    return l == 'en' ? 'en' : 'bn';
  }

  void _onAppChanged() {
    final app = _app;
    if (app == null) return;
    final now = app.loggedIn;
    if (now && !_wasLoggedIn) _registeredToken = null; // new session
    _wasLoggedIn = now;
    if (!now || app.loading) return;
    if (!_realtimeOnly) {
      unawaited(_register(null));
      unawaited(_maybeAskPermission());
      unawaited(fetchMissedCalls()); // ring-everywhere (throttled)
    }
    // c3-msg presence/typing ride the app's ONE real-time loop (c2-calls'
    // PollRealtimeTransport, owned by CallRuntime) + the delivered sync.
    try {
      if (!RealtimeChannel.instance.hasTransport) {
        RealtimeChannel.instance.useTransport(SharedPollTransport(
            CallRuntime.instance.transportFor(app),
            get: (p) => (_app ?? app).api.getJson(p)));
      }
      // b2-badges: `badges.update` on the same loop refreshes the home icons.
      BadgesBus.instance.attach(CallRuntime.instance.transportFor(app).events);
      // x2-ticks: live ticks (receipt.update) + instant delivered acks
      // (msg.new) on the same loop.
      final rt = CallRuntime.instance.transportFor(app);
      // circle2: a tick wait polls at 1 s (boost), not the 0.3 s call cadence
      ReceiptBus.instance.attach(rt.events,
          ack: () => ReceiptAck(token: () async => (_app ?? app).api.token),
          setFast: rt.setBoost);
      // circle2: the loop reached the server again after a failure (network
      // back / Wi-Fi <-> data): send what waited offline at once, not at the
      // outbox's next 10-80 s retry.
      if (!_rtBackWired) {
        _rtBackWired = true;
        var wasUp = rt.connected.value;
        rt.connected.addListener(() {
          final up = rt.connected.value;
          if (up && !wasUp) {
            unawaited(Outbox.instance.kick());
            if (MediaOutbox.instance.identity != null) {
              unawaited(MediaOutbox.instance.kick());
            }
          }
          wasUp = up;
        });
      }
    } catch (_) {}
    unawaited(_syncReceipts());
    final pc = _pendingChat;
    if (pc != null) {
      _pendingChat = null;
      _openChat(pc.kind, pc.id, quickReply: pc.quickReply);
    }
    final p = _pending;
    if (p != null) {
      _pending = null;
      _open(p.payload, p.action);
    }
  }

  Future<void> _register(String? token) async {
    final app = _app;
    if (app == null || !app.loggedIn || !available.value) return;
    try {
      token ??= await bridge.getToken();
      if (token == null || token.isEmpty || token == _registeredToken) return;
      String ver = '';
      try {
        final info = await PackageInfo.fromPlatform();
        ver = '${info.version}+${info.buildNumber}';
      } catch (_) {}
      Map<String, Object?>? dev;
      try {
        dev = await CallNative.deviceFacts();
      } catch (_) {}
      String? prev;
      SharedPreferences? prefs;
      try {
        prefs = await SharedPreferences.getInstance();
        prev = prefs.getString(lastTokenKey);
      } catch (_) {}
      final r = await app.api.pushRegister(token,
          appVersion: ver,
          device: dev,
          replaceToken: (prev != null && prev != token) ? prev : null);
      _registeredToken = token;
      _registeredAt = DateTime.now();
      try {
        await prefs?.setString(lastTokenKey, token);
      } catch (_) {}
      await _setPushOk(true);
      // ring-everywhere: the server holds calls this phone never got.
      final pending = r['missed_pending'];
      if (pending is int && pending > 0) {
        unawaited(fetchMissedCalls(force: true));
      }
    } catch (e) {
      // remreliab: a rotated token that failed to register (offline) is
      // retried on the next foreground, not 6 h later — until then every
      // push went to the dead old token.
      _registeredAt = null;
      await _setPushOk(false);
      if (kDebugMode) debugPrint('push register failed: $e');
    }
  }

  /// at-falsealarm: tells AlertPoller that FCM delivers this account's alerts
  /// on this phone, so it must not show a second (local) copy.
  Future<void> _setPushOk(bool v) async {
    try {
      await Settings.setBool(AlertPoller.pushOkKey, v);
    } catch (_) {}
  }

  /// framebar (permissions in context only): this used to fire Android's
  /// bare POST_NOTIFICATIONS dialog 6 s after sign-in — usually in the
  /// MIDDLE of onboarding, with no reason shown, and right next to the call
  /// checklist asking for the same thing. The ask now happens only where the
  /// reason is on screen: the call/SOS ring checklist after onboarding
  /// (RingCheckGate), Notification settings, and the feature screens that
  /// need it (e.g. Reminders' "turn on notifications" banner).
  @visibleForTesting
  static bool autoAskOnSignIn = false;

  Future<void> _maybeAskPermission() async {
    if (!autoAskOnSignIn) return;
    try {
      final prefs = await SharedPreferences.getInstance();
      if (prefs.getBool(_permAskedKey) == true) return;
      await Future<void>.delayed(const Duration(seconds: 6));
      await prefs.setBool(_permAskedKey, true);
      if (await Notifications.isEnabled()) return;
      await Notifications.requestPermission();
    } catch (_) {}
  }

  /// Call BEFORE the auth token is cleared so the server stops sending this
  /// account's pushes to this phone.
  /// [api] carries the signed-out session's token (AppState.logout clears
  /// the shared client first so the login screen shows at once).
  Future<void> onLogout({ApiClient? api}) async {
    final client = api ?? _app?.api;
    final tok = _registeredToken;
    _registeredToken = null;
    await _setPushOk(false);
    if (client != null && tok != null) {
      try {
        await client.pushUnregister(tok).timeout(const Duration(seconds: 6));
      } catch (_) {}
    }
    try {
      await bridge.deleteToken();
    } catch (_) {}
  }

  /// flag-cctv-e2e: the emulator flow hands a server push (the CI outbox
  /// row = what FCM would deliver) to the SAME foreground path, and taps it.
  @visibleForTesting
  void debugDeliverForeground(Map<String, dynamic> data) => _onForeground(data);
  @visibleForTesting
  void debugTap(Map<String, dynamic> data) => _open(PushPayload.fromData(data), null);

  void _onForeground(Map<String, dynamic> data) {
    // x2-ticks: delivered ✓✓ at once (by message id) — even for the chat
    // that is open on screen; a silent msg_sync ping draws nothing.
    if (kX2AckKinds.contains('${data['kind'] ?? ''}')) {
      final tok = _app?.api.token;
      unawaited(ackPushDelivery(data,
          ack: (tok == null || tok.isEmpty)
              ? null
              : ReceiptAck(token: () async => tok)));
      if ('${data['kind']}' == 'msg_sync') return;
    }
    // family100: receipt for an SOS / family alert (delivery-time bar)
    unawaited(ackFamilyAlertReceipt(data));
    // proof-notif: a reminder / family task arrived while Assisto is open ->
    // fetch the list now so its phone alarm is set (it used to wait for the
    // next cold start). The notification below is still drawn as before.
    if (ReminderFreshness.isReminderChange(data)) {
      _app?.refreshReminders(force: true);
    }
    final p = PushPayload.fromData(data);
    // x1-calls: call-signal nudge -> poll the call queue now (no UI)
    if (p.isCallNudge) {
      CallRuntime.instance.nudge();
      return;
    }
    // e2-keys: silent key plumbing (key_request / key_ready) — nothing drawn.
    if (KeyWiring.instance.onForegroundPush(p.kind, data)) return;
    if (p.isCallCancel) {
      _cancelled.add(p.callId);
      CallRuntime.instance.onPushCancel(p);
    }
    // c2-calls: app open -> the full in-app incoming screen at once (rings
    // natively), not a heads-up notification.
    // cctvescalate C3: a CCTV alarm ring while the app is open -> the alarm
    // page at once (no voice line, no in-app call ring).
    if (p.isCctvAlarmCall) {
      CallLaunchRouter.instance.openWarm(
          CallLaunch(action: CallLaunch.actionOpen, payload: p),
          nav: _nav?.currentState);
      return;
    }
    if (p.isCall) {
      CallRuntime.instance.onPushRing(p);
      return;
    }
    // kidaudio: a parent's emergency "listen" while Assisto is open -> the
    // visible notice + the ordinary call start now (server re-checks all).
    if ('${data['route'] ?? ''}' == 'kid_audio' && '${data['event'] ?? ''}' == 'listen') {
      final api = _app?.api;
      if (api != null) unawaited(KidAudioChild.maybeStart(api));
    }
    // c3-msg: messages → on-device MessagingStyle (skipped for the chat that
    // is open on screen — it polls and marks seen itself).
    final chat = MsgPushHandler.chatOf(p);
    final app = _app;
    final tok = app?.api.token;
    // circle2: the in-app loop is on its 10 s quiet cadence outside My
    // Circle — a message push means badges / msg.new are waiting: poll now.
    if (chat != null) CallRuntime.instance.nudge();
    // bubbles2 (point 4): during a call the call screen shows it as an
    // in-app bubble (recorded only while that overlay is up)
    if (chat != null &&
        p.kind == 'message' &&
        !MsgActiveChat.isOpen(chat.kind, chat.id)) {
      InCallBubbles.instance.onMessage('${chat.kind}:${chat.id}',
          name: '${data['sender_name'] ?? ''}',
          msgId: '${data['message_id'] ?? ''}');
    }
    if (chat != null && tok != null && tok.isNotEmpty) {
      if (MsgActiveChat.isOpen(chat.kind, chat.id)) {
        // notifs: no ring for the open chat — and no native fallback either
        unawaited(MsgPushDone.mark(data));
        if (p.kind == 'message') unawaited(MsgOpenTick.play()); // circlebub
        return;
      }
      final h = MsgPushHandler(
          backend: HttpMsgBackend(tok, lang: p.lang),
          identity: loadStoredIdentity,
          sink: FlnMsgSink(),
          ai: AiReplyHttp(tok, lang: p.lang)); // ai-reply-core
      unawaited(h.onPush(p).then((ok) {
        if (ok) {
          unawaited(MsgPushDone.mark(data));
        } else {
          unawaited(PushNotifier.show(p));
        }
      }));
      return;
    }
    AgentCorePush.onForegroundPush(p); // agent-core: refresh an open inbox
    // fcsos: an SOS / fall alarm while Assisto is open -> the alarm page at
    // once (it sounds the alarm itself); no second, insistent notification.
    if (p.isSos &&
        SosAlarmScreen.openOnce(_nav?.currentState, Map<String, String>.from(p.data))) {
      return;
    }
    // Foreground: draw it ourselves (FCM shows nothing while we're open).
    unawaited(PushNotifier.show(p));
  }

  void _onLocalResponse(NotificationResponse r) {
    AppEntry.mark('notification'); // p2-money: no app-open ad for this entry
    // ps-suggest: "Add a reminder?" — saved only after "Yes, add"
    final psp = PsProposal.fromPayload(r.payload);
    if (psp != null) {
      final nav = (_nav ?? appNavigatorKey).currentState;
      final app = _app;
      if (nav != null && app != null && app.loggedIn && PsSuggestService.allowed()) {
        unawaited(showAppSheet<bool>(
            context: nav.context,
            builder: (_) => PsSuggestConfirmSheet(
                proposal: psp,
                onSave: (p) async {
                  await app.reminders.add({
                    'title': p.title,
                    'notes': '',
                    'due_at': p.when.toUtc().toIso8601String(),
                    'recurrence': 'none',
                    'date_only': p.dateOnly,
                    'done': false,
                    'source': 'ps_suggest',
                  });
                })));
      }
      return;
    }
    // sjstart2: "Going to Office? Tell family?" -> Safe Journey filled in;
    // the "Start" button starts it at once (watchers remembered).
    if (JourneyHabits.isOurs(r)) {
      final s = JourneyHabits.parse(r.payload);
      final nav = (_nav ?? appNavigatorKey).currentState;
      if (s != null && nav != null) {
        unawaited(nav.push(MaterialPageRoute(
            builder: (_) => JourneyStartScreen(
                suggest: s, autoStart: r.actionId == JourneyHabits.actionGo))));
      }
      return;
    }
    // remnotes: our own reminder alarm (payload 'remalarm:<key>'): Done /
    // Snooze apply at once; a plain tap opens the Reminders screen (it used
    // to open nothing — the payload is not a push JSON).
    if (ReminderActions.isOurs(r)) {
      unawaited(_onReminderAlarm(r));
      return;
    }
    // carecall: Done / Snooze tapped on a Care Call ring (app running)
    if (CareCallActions.isOurs(r)) {
      final d = CareCallActions.dataOf(r.payload);
      final app = _app;
      if (d != null) {
        unawaited(CareCallActions.answer(
            d, r.actionId == CareCallAlarms.actionDone ? 'done' : 'snooze',
            api: app != null && app.loggedIn ? HttpCareCallApi(app.api) : null));
      }
      return;
    }
    // sjtrain: the destination alarm's full-screen ring (tap / lock screen /
    // its "I am awake" button) -> the alarm screen, never a chat
    if (DestAlarmFullScreen.isOurs(r)) {
      if (r.actionId == DestAlarmFullScreen.actionAwake) {
        unawaited(DestAlarmController.I.confirmAwake());
      } else if (DestAlarmController.I.on) {
        unawaited(_nav?.currentState?.push(MaterialPageRoute<void>(
            fullscreenDialog: true, builder: (_) => const DestAlarmScreen())));
      }
      return;
    }
    if (r.actionId == kActionReply || r.actionId == kActionRead) {
      unawaited(handleMsgNotificationAction(r));
      return;
    }
    final p = PushPayload.decode(r.payload);
    if (p == null) return;
    if (r.actionId == CallReply.action) {
      onCallReply(p);
      return;
    }
    // agent-core WP-APP: Reject from the notification (no UI); Approve falls
    // through to _open -> the approval card (confirm there).
    if (r.actionId == AgentCorePush.actionReject && p.isAgentApproval) {
      unawaited(AgentCorePush.rejectFromNotification(p,
          token: _app?.api.token, onFailed: PushNotifier.show));
      return;
    }
    if (r.actionId == PushNotifier.actionDecline) {
      if (p.isCall) {
        unawaited(PushNotifier.declineCall(p.callId, token: _app?.api.token));
        unawaited(PushNotifier.cancelCall(p.callId));
      }
      return;
    }
    _open(p, r.actionId);
  }

  Future<void> _onReminderAlarm(NotificationResponse r) async {
    try {
      final a = await ReminderActions.record(r);
      final app = _app;
      if (app != null) {
        await ReminderActions.applyTo(app.reminders.items, app.reminders.update);
      }
      if (a == null) {
        _open(PushPayload(const {'kind': 'reminder', 'route': 'reminders'}), null);
      }
    } catch (_) {}
  }

  void _open(PushPayload p, String? action) {
    AppEntry.mark(p.isCall ? 'call' : (p.isSos ? 'sos' : 'notification'));
    // journey100b: Safe Journey "Open map" / "Live view" buttons
    final jUri = PushNotifier.journeyActionUri(p.data, action);
    if (jUri != null) {
      unawaited(launchUrl(jUri, mode: LaunchMode.externalApplication)
          .then((_) {}, onError: (_) {}));
      return;
    }
    // halaladz: a HalalAdz notice opens its (safe, https) page outside the app
    if (p.kind == 'halaladz') {
      final hu = hzSafeUri(p.data['url']);
      if (hu != null) {
        unawaited(launchUrl(hu, mode: LaunchMode.externalApplication)
            .then((_) {}, onError: (_) {}));
        return;
      }
    }
    // carecall: a Care Call ring tapped / full-screen -> SCREEN 2 at once
    // (once per slot; the cold-start route may already show it)
    if (p.kind == 'carecall' && action == null &&
        CareCallRingScreen.openOnce(_nav?.currentState, Map<String, String>.from(p.data))) {
      return;
    }
    // calls-a: a call's Accept / tap goes straight to its screen (instant, no
    // wait for the profile sync) and only ONCE per call — the native launch
    // (MainActivity) usually got there first, then this copy is a no-op.
    if (p.isCall &&
        (action == null || action == PushNotifier.actionAccept)) {
      // calls-a: only Accept stops the ring; a tap / full-screen launch
      // shows the ringing screen while the phone KEEPS ringing.
      if (action == PushNotifier.actionAccept) {
        unawaited(PushNotifier.cancelCall(p.callId));
      }
      final l = CallLaunch(
          action: action == PushNotifier.actionAccept
              ? CallLaunch.actionAccept
              : CallLaunch.actionOpen,
          payload: p);
      if (CallLaunchRouter.instance.openWarm(l, nav: _nav?.currentState)) {
        return;
      }
    }
    // fcsos: an SOS / fall alarm tap / full-screen launch -> the receiver
    // alarm page (once per delivery; the cold-start route may already show it)
    if (p.isSos && action == null &&
        SosAlarmScreen.openOnce(_nav?.currentState, Map<String, String>.from(p.data))) {
      return; // the page marks it seen
    }
    final app = _app;
    if (app == null || app.loading || !app.loggedIn) {
      _pending = (payload: p, action: action);
      return;
    }
    // halaladz: a reply in the HalalAdz support chat opens that chat.
    if (p.kind == 'halaladz' && p.route == 'halaladz_support') {
      _nav?.currentState?.push(MaterialPageRoute(
          builder: (_) => const HalalAdzSupportScreen()));
      return;
    }
    // callsbar: the missed-call notification's "Call back" / "Message".
    if (p.isMissedCall &&
        (action == PushNotifier.actionCallBack ||
            action == PushNotifier.actionMessage)) {
      final edge = int.tryParse(p.chatId);
      final nav = _nav?.currentState;
      if (edge != null && action == PushNotifier.actionMessage) {
        _openChat('member', edge);
        return;
      }
      if (edge != null && nav != null) {
        AppEntry.mark('call');
        nav.push(MaterialPageRoute(
            builder: (_) => CircleCallScreen(member: {
                  'id': edge,
                  'name': p.callerName,
                  'photo_url': p.callerPhoto,
                }, kind: p.isVideo ? 'video' : 'voice')));
        return;
      }
    }
    // c3-msg: a message tap opens THAT chat (not just the hub).
    final chat = MsgPushHandler.chatOf(p);
    if (chat != null && action == null) {
      _openChat(chat.kind, chat.id);
      return;
    }
    // flag-cctv-e2e: a CCTV alert tap opens THAT place's alerts (photo,
    // Live, 999 on the card) — not the general CCTV / Shop Box page.
    if (p.kind == 'shop_alert' && action == null) {
      final site = int.tryParse(p.data['site_id'] ?? '');
      final n = _nav?.currentState;
      if (site != null && site > 0 && n != null) {
        n.push(MaterialPageRoute(
            builder: (_) => WatchmanAlertsScreen(
                source: ApiWatchmanSource(app.api),
                siteId: site,
                owner: (p.data['viewer'] ?? '').toLowerCase() != 'true')));
        return;
      }
    }
    // agent-core WP-APP: an approval push opens THAT card (flag-gated).
    if (p.isAgentApproval) {
      final n = _nav?.currentState;
      if (n != null) {
        n.push(MaterialPageRoute(
            builder: AgentCorePush.builderFor(p, action: action)));
      }
      return;
    }
    // family100: tapping a family alert / SOS marks it SEEN on both sides
    // (the sender's screen shows who saw it).
    final fid = familyDeliveryId(p.data);
    if (fid != null && action == null) {
      unawaited(app.api.familyAlertSeen(fid).then((_) {}, onError: (_) {}));
    }
    // tagada2: a customer's reply to the shop -> that khata chat directly
    // (needs business_id + party_id; otherwise the khata screen below).
    final kc = PushRouting.khataChatOf(p);
    if (kc != null && action == null) {
      final n = _nav?.currentState;
      if (n != null) {
        n.push(MaterialPageRoute(
            builder: (_) => KhataChatScreen(
                side: ChatSide.shop,
                businessId: kc.businessId,
                partyId: kc.partyId,
                title: kc.name)));
        return;
      }
    }
    // circle-extras (row 48): a new channel post -> THAT channel (was the
    // Channels list only; the push always carried channel_id).
    final chId = channelPostTarget(p.data);
    if (chId != null && action == null) {
      final n = _nav?.currentState;
      if (n != null) {
        n.push(MaterialPageRoute(builder: (_) => ChannelDetailScreen(channelId: chId)));
        return;
      }
    }
    final target = PushRouting.targetFor(p, action: action);
    final nav = _nav?.currentState;
    if (target == null || nav == null) return;
    try {
      if (target.openIncomingCall && p.isCctvAlarmCall) {
        nav.push(MaterialPageRoute(
            builder: (_) => CctvAlarmCallScreen(payload: p)));
        return;
      }
      if (target.openIncomingCall) {
        unawaited(PushNotifier.cancelCall(p.callId));
        final member = <String, dynamic>{
          'id': int.tryParse(p.chatId),
          'name': p.callerName,
          'photo_url': p.callerPhoto,
        };
        final kind = p.isVideo ? 'video' : 'voice';
        if (action == PushNotifier.actionAccept) {
          final room = groupRoomOf(p.data); // group-calls
          nav.push(MaterialPageRoute(
              builder: (_) => room != null
                  ? GroupCallScreen(
                      roomId: room,
                      answerCallId: int.tryParse(p.callId),
                      video: p.isVideo,
                      title: p.callerName)
                  : CircleCallScreen(
                      member: member,
                      kind: kind,
                      outgoing: false,
                      callId: int.tryParse(p.callId))));
        } else {
          // plain tap / full-screen launch: ring first, user decides.
          nav.push(MaterialPageRoute(
              builder: (_) => IncomingCallScreen(payload: p)));
        }
        return;
      }
      // dl1: the deletion notice opens the "Cancel deletion" screen (a
      // notice-only route, deliberately not in ChatNav.routes).
      final b = target.chatNavRoute == ChatNav.accountDeleteRoute
          ? (BuildContext _) => const DeleteAccountScreen()
          : ChatNav.builderFor(target.chatNavRoute); // feature-flags
      if (b != null) nav.push(MaterialPageRoute(builder: b));
    } catch (e) {
      if (kDebugMode) debugPrint('push open failed: $e');
    }
  }

  /// call-reply tests: the chat waiting for sign-in / the navigator.
  @visibleForTesting
  ({String kind, int id, bool quickReply})? get pendingChatForTest =>
      _pendingChat;

  /// call-reply tests: a notification tap / action as the plugin delivers it.
  @visibleForTesting
  void localResponseForTest(NotificationResponse r) => _onLocalResponse(r);

  @visibleForTesting
  void resetForTest() {
    for (final s in _subs) {
      s.cancel();
    }
    _subs.clear();
    _app?.removeListener(_onAppChanged);
    _app = null;
    _started = false;
    _realtimeOnly = false;
    _pending = null;
    _pendingChat = null;
    _registeredToken = null;
    _registeredAt = null;
    _missedFetchedAt = null;
    available.value = false;
    bridge = createPushBridge();
  }
}

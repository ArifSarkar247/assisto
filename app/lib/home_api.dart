import 'package:clock/clock.dart';

import 'api.dart';
import 'config.dart';
import 'package:flutter/foundation.dart';
import 'diag/device_facts.dart';
import 'offline/offline_store.dart'; // home-slownet
import 'feature_gates.dart' show kMedicalFeaturesAllowed, kMedicalRoutes;


/// HOME (Assisto chat) screen API surface — the top-bar badges and the
/// dynamic suggestion cards driven by the backend rule-engine.
///
/// Implemented as an EXTENSION on [ApiClient] built ONLY on its public helpers
/// ([ApiClient.getJson] / [ApiClient.postJson]) so this ships WITHOUT editing
/// the shared api.dart core. The integrator SHOULD later fold these into
/// ApiClient proper — the signatures and paths below are authoritative.
///
/// Localisation: ApiClient already sends `Accept-Language: bn|en`; on top of
/// that `homeSuggestions` passes an explicit `?lang=` so the engine returns
/// prompts in the ACTIVE language ONLY (strict — never mixed).
/// speedproof: the one in-flight GET /home/badges per client.
/// rel-05: with the time it was sent — a request older than
/// [HomeApi.badgesJoinWindow] (hung on a black-holed network) is not shared.
final Expando<({Future<HomeBadges> f, DateTime at})> _badgesInFlight =
    Expando('homeBadges');

extension HomeApi on ApiClient {
  /// GET /home/badges -> { my_circle_unread: int, notif_unseen: int }.
  ///
  /// Both counts drive the top-right badge bubbles. Missing / non-int values
  /// are coerced to 0 so a partial response never crashes the bar.
  ///
  /// speedproof: callers that ask while a fetch is already on the way share
  /// it (CI run 44002942576: opening My Circle fired the same request 3-4
  /// times at once, each ~1 s on the server).
  ///
  /// rel-05 (row 5): a request still open after [badgesJoinWindow] (a
  /// black-holed 2G cell keeps it for up to 30 s) is not shared — the next
  /// caller gets a fresh request instead of waiting on a dead one.
  Future<HomeBadges> homeBadges() {
    final pending = _badgesInFlight[this];
    if (pending != null &&
        clock.now().difference(pending.at) < badgesJoinWindow) {
      return pending.f;
    }
    final f = _fetchBadges();
    final entry = (f: f, at: clock.now());
    _badgesInFlight[this] = entry;
    void done() {
      if (identical(_badgesInFlight[this], entry)) _badgesInFlight[this] = null;
    }

    f.then((_) => done(), onError: (Object _) => done());
    return f;
  }

  static const badgesJoinWindow = Duration(seconds: 8);

  /// rel-05 (row 5): an answer without either count (an empty `{}` from a
  /// proxy / captive portal, a half-built reply) is not "0 and 0": it fails,
  /// so the home keeps the last counts (and the phone's copy) instead of
  /// wiping the badges. A count below 0 is shown as 0.
  Future<HomeBadges> _fetchBadges() async {
    final j = await getJson('/home/badges');
    if (!j.containsKey('my_circle_unread') && !j.containsKey('notif_unseen')) {
      throw const FormatException('home/badges: no counts in the answer');
    }
    return HomeBadges(
      myCircleUnread: _count(j['my_circle_unread']),
      notifUnseen: _count(j['notif_unseen']),
    );
  }

  static int _count(Object? v) {
    final n = _asInt(v);
    return n < 0 ? 0 : n;
  }

  /// GET /home/suggestions?lang=<locale> -> { suggestions: [ {key,text,route?,
  /// prompt?,icon?}, ... ] } — the rule-engine returns up to 4 RANKED prompts
  /// in the active language only. New users get onboarding prompts (the engine
  /// decides). The prompt TEXT is authoritative from the server; never
  /// hard-coded client-side.
  ///
  /// [lang] is the current locale code ('bn' | 'en').
  Future<List<HomeSuggestion>> homeSuggestions(String lang) async {
    final j = await getJson('/home/suggestions?lang=${Uri.encodeQueryComponent(lang)}');
    final raw = (j['suggestions'] ?? j['items'] ?? j['prompts'] ?? const []) as List;
    return raw
        .whereType<Map>()
        .map((m) => HomeSuggestion.fromJson(m.cast<String, dynamic>()))
        .where((s) => s.text.isNotEmpty)
        // play-nomed: no medicine prompts / medical routes in the Play flavour.
        .where((s) =>
            kMedicalFeaturesAllowed ||
            (!s.key.contains('medicine') &&
                !kMedicalRoutes.contains(s.route)))
        .take(4)
        .toList();
  }

  /// POST /home/suggestions/dismiss { key } — long-press "Don't show this".
  /// The engine stops surfacing this prompt key for the user.
  Future<void> homeSuggestionDismiss(String key) =>
      postJson('/home/suggestions/dismiss', {'key': key});

  /// Upload a stored startup crash/ANR log (collected by StartupGuard on the
  /// previous bad launch) so the owner can see real device errors. Best-effort —
  /// failures are swallowed by the caller. Includes the app version + platform.
  /// The previous launch's crash/ANR breadcrumb (StartupGuard). sc1: the
  /// server scrubs and groups it (Owner Admin → Reports → App errors); the
  /// phone facts (brand/model/Android/ROM, no identifiers) ride along.
  Future<void> reportStartupCrash(String log) async {
    var dev = const <String, dynamic>{};
    try {
      dev = (await DeviceFacts.read()).toJson();
    } catch (_) {}
    await postJson('/client/crash-report', {
      'log': log.length > 8000 ? log.substring(0, 8000) : log,
      'version': AppConfig.appVersionLabel,
      'platform': defaultTargetPlatform.name,
      'device': dev,
    });
  }

  static int _asInt(Object? v) {
    if (v is int) return v;
    if (v is num) return v.toInt();
    return int.tryParse('${v ?? ''}') ?? 0;
  }
}

/// The two unread/unseen counts shown as top-bar badges.
class HomeBadges {
  final int myCircleUnread;
  final int notifUnseen;
  const HomeBadges({this.myCircleUnread = 0, this.notifUnseen = 0});
  static const empty = HomeBadges();

  /// home-slownet: the last counts this account saw, kept on the phone
  /// (OfflineStore: encrypted, per account, wiped on sign-out) so a start
  /// with no / slow network shows them at once instead of 0.
  static const cacheSlot = 'home_badges';

  static Future<HomeBadges?> readCached(Object? uid) async {
    try {
      final v = await OfflineStore.instance.read(uid, cacheSlot);
      if (v is! Map) return null;
      return HomeBadges(
          myCircleUnread: HomeApi._count(v['c']),
          notifUnseen: HomeApi._count(v['n']));
    } catch (_) {
      return null;
    }
  }

  static Future<void> writeCached(Object? uid, HomeBadges b) async {
    try {
      await OfflineStore.instance
          .write(uid, cacheSlot, {'c': b.myCircleUnread, 'n': b.notifUnseen});
    } catch (_) {}
  }
}

/// One ranked home prompt card from the engine. [text] is the already-localised
/// label to render. [route] (if set) navigates; otherwise [prompt] (falling
/// back to [text]) is sent to the agent. [key] identifies it for dismissal.
class HomeSuggestion {
  final String key;
  final String text;
  final String? route;
  final String? prompt;
  final String? icon;
  const HomeSuggestion({
    required this.key,
    required this.text,
    this.route,
    this.prompt,
    this.icon,
  });

  /// The text actually sent to the agent when there is no route.
  String get sendText => (prompt != null && prompt!.trim().isNotEmpty)
      ? prompt!.trim()
      : text;

  factory HomeSuggestion.fromJson(Map<String, dynamic> m) => HomeSuggestion(
        key: (m['key'] ?? m['id'] ?? m['text'] ?? '').toString(),
        text: (m['text'] ?? m['title'] ?? m['label'] ?? '').toString().trim(),
        route: (m['route'] as String?)?.trim().isEmpty == true
            ? null
            : m['route'] as String?,
        prompt: m['prompt'] as String?,
        icon: m['icon'] as String?,
      );

  Map<String, dynamic> toCache() => {
        'key': key,
        'text': text,
        if (route != null) 'route': route,
        if (prompt != null) 'prompt': prompt,
        if (icon != null) 'icon': icon,
      };
}

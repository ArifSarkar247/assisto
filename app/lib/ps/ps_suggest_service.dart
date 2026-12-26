// ps-suggest (REMAINING_WORK new-4; owner yes with conditions, inbox 031,
// mockup 82): PS reminder suggestions from chat notifications.
//
// Owner conditions, all enforced here and in PsSuggestBridge.kt:
//   * the switch `ps_notif_suggest` stays OFF everywhere — internal and closed
//     testing included — until the owner has submitted the Play
//     notification-access declaration: a PREVIEW (owner / tester) never
//     enables it, only a real server ON does ([allowed]);
//   * default off; a clear consent page BEFORE the system permission
//     (ps_suggest_screens.dart); per-app choice;
//   * processing on the phone only; nothing is logged (no print / analytics
//     of message content); the other person's message text is never kept —
//     only a short proposal (kind, time, a title of at most 40 characters)
//     travels in the local notification, and nothing is saved until the user
//     taps "Yes, add".
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../feature_flags.dart';
import 'ps_extract.dart';
import 'ps_notif_suggest.dart';

class PsSuggestPrefs {
  static const consent = 'ps_suggest_consent_v1'; // ISO time the user agreed
  static const apps = 'ps_suggest_apps';
}

/// The proposal a local notification carries — never the message text.
class PsProposal {
  final String kind; // meeting | followup | reminder
  final DateTime when;
  final bool dateOnly;
  final String title; // <= 40 characters
  const PsProposal({required this.kind, required this.when, required this.dateOnly, required this.title});

  static const titleMax = 40;

  static PsProposal of(PsSuggestion s) {
    var t = s.pickup.title.trim();
    if (t.length > titleMax) t = '${t.substring(0, titleMax - 1)}…';
    return PsProposal(kind: s.pickup.kind.name, when: s.pickup.when!, dateOnly: s.pickup.dateOnly, title: t);
  }

  static const prefix = 'pssuggest:';
  String toPayload() =>
      prefix + jsonEncode({'k': kind, 'w': when.toIso8601String(), 'd': dateOnly, 't': title});

  static PsProposal? fromPayload(String? p) {
    if (p == null || !p.startsWith(prefix)) return null;
    try {
      final j = jsonDecode(p.substring(prefix.length)) as Map<String, dynamic>;
      return PsProposal(
          kind: '${j['k']}', when: DateTime.parse('${j['w']}'), dateOnly: j['d'] == true, title: '${j['t']}');
    } catch (_) {
      return null;
    }
  }
}

/// Native side, behind one seam so tests use a fake.
abstract class PsSuggestBridgeApi {
  Future<void> configure({required bool on, required String consent, required List<String> apps});
  Future<void> openAccessSettings();
  void onNotification(Future<void> Function(Map<String, dynamic> n) handler);
}

class PsSuggestChannel implements PsSuggestBridgeApi {
  static const _ch = MethodChannel('com.assisto/ps_suggest');
  static const _listen = MethodChannel('com.assisto/notif_listen');
  static PsSuggestBridgeApi instance = PsSuggestChannel();

  @override
  Future<void> configure({required bool on, required String consent, required List<String> apps}) async {
    try {
      await _listen.invokeMethod('setPsSuggest', {'on': on, 'consent': consent, 'apps': apps});
    } catch (_) {} // best-effort: optional platform channel (absent on tests / non-Android); never blocks the page
  }

  @override
  Future<void> openAccessSettings() async {
    try {
      await _listen.invokeMethod('openAccessSettings');
    } catch (_) {} // best-effort: optional platform channel (absent on tests / non-Android); never blocks the page
  }

  @override
  void onNotification(Future<void> Function(Map<String, dynamic> n) handler) {
    _ch.setMethodCallHandler((call) async {
      if (call.method != 'psNotification') return null;
      final a = call.arguments;
      if (a is Map) await handler(a.cast<String, dynamic>());
      return null;
    });
  }
}

class PsSuggestService {
  PsSuggestService._();
  static const flag = 'ps_notif_suggest';

  /// ON only when the server really enabled it for this user — a preview
  /// (owner / tester) is NOT enough (owner condition: off everywhere until the
  /// Play declaration is submitted).
  static bool allowed() => FeatureFlags.instance.isOn(flag) && !FeatureFlags.instance.isPreview(flag);

  static PsSuggestBridgeApi get bridge => PsSuggestChannel.instance;

  static Future<({String consent, List<String> apps})> load() async {
    final p = await SharedPreferences.getInstance();
    return (consent: p.getString(PsSuggestPrefs.consent) ?? '', apps: p.getStringList(PsSuggestPrefs.apps) ?? const <String>[]);
  }

  static Future<void> saveConsent(DateTime at) async {
    final p = await SharedPreferences.getInstance();
    await p.setString(PsSuggestPrefs.consent, at.toUtc().toIso8601String());
  }

  static Future<void> saveApps(List<String> apps) async {
    final p = await SharedPreferences.getInstance();
    await p.setStringList(PsSuggestPrefs.apps, apps);
    await sync();
  }

  /// Turn everything off and forget the consent.
  static Future<void> turnOff() async {
    final p = await SharedPreferences.getInstance();
    await p.remove(PsSuggestPrefs.consent);
    await p.remove(PsSuggestPrefs.apps);
    await bridge.configure(on: false, consent: '', apps: const []);
  }

  /// Push the current state to the phone's listener (off unless allowed +
  /// consent + at least one app).
  static Future<void> sync() async {
    final s = await load();
    final on = allowed() && s.consent.isNotEmpty && s.apps.isNotEmpty;
    await bridge.configure(on: on, consent: on ? s.consent : '', apps: on ? s.apps : const []);
  }

  static PsNotifSuggester? _engine;
  static String ownPackage = 'com.assisto.assisto';

  /// Shows the proposal (id, title, body, payload). Set by the app wiring;
  /// tests capture it.
  static Future<void> Function(PsProposal p, String sender)? show;

  /// Handle ONE notification handed over by the native listener. The text is
  /// used here, in memory, and dropped; nothing is logged or stored.
  @visibleForTesting
  static Future<PsProposal?> handle(Map<String, dynamic> n, {DateTime? now}) async {
    if (!allowed()) return null;
    final s = await load();
    if (s.consent.isEmpty || s.apps.isEmpty) return null;
    final eng = _engine == null || !setEquals(_engine!.enabledSlugs, s.apps.toSet())
        ? (_engine = PsNotifSuggester(ownPackage: ownPackage, enabledSlugs: s.apps.toSet()))
        : _engine!;
    final r = eng.consider(
      package: '${n['package'] ?? ''}',
      channelId: n['channel'] as String?,
      sender: n['sender'] as String?,
      text: n['text'] as String?,
      now: now ?? DateTime.now(),
    );
    final sug = r.suggestion;
    if (sug == null) return null;
    final p = PsProposal.of(sug);
    final f = show;
    if (f != null) await f(p, sug.sender);
    return p;
  }

  static bool _wired = false;

  /// App start: listen for native hand-overs (only does work when allowed).
  static void wire() {
    if (_wired) return;
    _wired = true;
    bridge.onNotification((n) async {
      try {
        await handle(n);
      } catch (_) {} // best-effort: optional platform channel (absent on tests / non-Android); never blocks the page
    });
  }

  @visibleForTesting
  static void resetForTest() {
    _engine = null;
    _wired = false;
    show = null;
  }
}

/// Kind label key for a proposal (used by the confirm sheet).
PsKind psKindFrom(String k) => PsKind.values.firstWhere((e) => e.name == k, orElse: () => PsKind.reminder);

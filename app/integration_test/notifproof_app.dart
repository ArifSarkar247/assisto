// notifproof — the REAL app (lib/main.dart) for the closed-app notification
// proof (.github/workflows/notif-closed.yml, tools/notifproof/np_driver.py).
//
// This is NOT a widget test: the host kills the app process between cases,
// so nothing may run inside an instrumentation. The only addition to the
// shipped app: on the very first start (no saved session) it signs in the
// seeded CI test account A through the app's own AppState.login (token in
// SecretStore, E2E identity key published) — exactly what the login screen
// does — and then starts lib/main.dart unchanged. Every later cold start
// (after a push tap / full-screen alarm) is a plain app start.
//
// Never the owner account: the CI seed accounts only exist on the throw-away
// backend inside the runner (REALITY_API_BASE).
import 'package:flutter/widgets.dart';

import 'package:assisto/main.dart' as app;
import 'package:assisto/state.dart';

const _phoneA = String.fromEnvironment('REALITY_PHONE_A', defaultValue: '01700000001');
const _password = String.fromEnvironment('REALITY_PASSWORD', defaultValue: 'Reality#2026');

/// h1-nightly (row 47 "with Bangla UI"): cx-bubble.yml builds with
/// --dart-define=NOTIFPROOF_LANG=bn so the app (and the bubble's chat) runs in
/// Bangla, chosen through the app's own AppState.setLocale — exactly what the
/// language screen does. Empty (notif-closed.yml) = unchanged.
const _lang = String.fromEnvironment('NOTIFPROOF_LANG');

/// cxbubble: the expanded bubble (messaging/BubbleActivity.kt) asks the
/// engine for `bubbleMain` in the ROOT library — this file in the proof
/// build, lib/main.dart in the shipped app. Forward to the app's own one
/// (run 49691686884: "Could not resolve main entrypoint function").
@pragma('vm:entry-point')
void bubbleMain() => app.bubbleMain();

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  try {
    final s = AppState();
    await s.init().timeout(const Duration(seconds: 30));
    // h1-nightly: choose the language BEFORE signing in, like a person at the
    // language gate. Run 51623781986 (API 26) set it AFTER the sign-in: the
    // sign-in had already copied the account's "en" onto the phone and the
    // app started in English while the server still said "en" (b0 failed).
    // Chosen first, the sign-in's reconcileLanguage pushes it to the server
    // (awaited), so phone and server agree before lib/main.dart starts.
    if (_lang.isNotEmpty && s.locale?.languageCode != _lang) {
      await s.setLocale(Locale(_lang), syncServer: false).timeout(const Duration(seconds: 30));
    }
    if (!s.loggedIn) {
      await s
          .login(identifier: _phoneA, password: _password)
          .timeout(const Duration(seconds: 60));
      // ignore: avoid_print
      print('NOTIFPROOF_LOGIN ok');
    } else {
      // ignore: avoid_print
      print('NOTIFPROOF_LOGIN reused');
    }
    if (_lang.isNotEmpty) {
      if (s.locale?.languageCode != _lang) {
        await s.setLocale(Locale(_lang)).timeout(const Duration(seconds: 30));
      }
      await s.reconcileLanguage().timeout(const Duration(seconds: 30));
      // ignore: avoid_print
      print('NOTIFPROOF_LANG $_lang phone=${s.locale?.languageCode} server=${s.user?.language}');
    }
  } catch (e) {
    // ignore: avoid_print
    print('NOTIFPROOF_LOGIN fail ${'$e'.split('\n').first}');
  }
  app.main();
}

// rel-40-46-55 (board rows 40 / 46 / 55, reliability) — regression tests for
// the bugs found in the reliability audit (no visible UI change anywhere):
//
// row 55 (app start)
//  * a HUNG SharedPreferences cost the full 3 s timeout on every read (the
//    splash waited 12 s+): later reads no longer wait for the same hung call,
//    and the store is used again once it answers;
//  * a secret that is not there (signed out / first run) asked a hung
//    Keystore again on every start (3 s on the splash each time): asked once;
//  * the previous launch's crash log was deleted unsent (decided before the
//    saved sign-in was read); now sent after start-up, kept when signed out
//    or when the send fails, and the log file is capped.
// row 40 (Service guide + Student corner)
//  * an empty server answer overwrote the offline copy; the copy is per
//    language (no English guides offline after switching to Bangla);
//  * a bad official link / no browser threw (nothing said): false + the
//    existing "could not open" message;
//  * deleting a Student corner item offline threw silently: "Couldn't
//    delete", the item stays.
// row 46 (Blood donor)
//  * a second tap in the same frame sent the urgent request twice.
import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/api.dart';
import 'package:assisto/feature_flags.dart' show FeatureFlags;
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/blood/blood_request_form_screen.dart';
import 'package:assisto/screens/student_corner_screen.dart';
import 'package:assisto/security/secret_store.dart';
import 'package:assisto/services/review_prompt.dart';
import 'package:assisto/services/startup_guard.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/widgets/guide_cache.dart';
import 'package:assisto/widgets/safe_open.dart';

import 'fake_blood.dart';

// ------------------------------------------------------------------ fakes
class _ProbeLegacy implements LegacySecrets, LegacyProbe {
  final Map<String, String> values = {};
  bool hang = false;
  int probes = 0;

  @override
  Future<({String? value, bool answered})> probe(String name) async {
    probes++;
    if (hang) return (value: null, answered: false); // timed out
    return (value: values[name], answered: true);
  }

  @override
  Future<String?> read(String name) async => (await probe(name)).value;

  @override
  Future<void> delete(String name) async {
    values.remove(name);
  }
}

class _BloodFake extends ApiClient {
  _BloodFake() {
    token = 't';
  }
  final List<String> posts = [];
  final Completer<Map<String, dynamic>> answer = Completer();

  @override
  Future<Map<String, dynamic>> getJson(String path) async =>
      fakeBloodGet(path, bn: false, empty: false) ?? <String, dynamic>{};

  @override
  Future<Map<String, dynamic>> postJsonRaw(String path,
      [Map<String, dynamic> body = const {}]) {
    posts.add(path);
    return answer.future;
  }
}

class _StudentFake extends ApiClient {
  _StudentFake() {
    token = 't';
  }
  bool offline = true;
  final List<int> deleted = [];

  @override
  Future<List<Map<String, dynamic>>> listItems(String path) async => path == 'student/goals'
      ? [
          {'id': 7, 'title': 'Read chapter 3', 'done': false},
        ]
      : <Map<String, dynamic>>[];

  @override
  Future<void> deleteItem(String path, int id) async {
    if (offline) throw http.ClientException('Failed host lookup');
    deleted.add(id);
  }
}

Widget _app(Widget child, ApiClient api) {
  final s = AppState();
  s.api = api;
  s.locale = const Locale('en');
  s.loading = false;
  return ChangeNotifierProvider<AppState>.value(
    value: s,
    child: MaterialApp(
      locale: const Locale('en'),
      theme: AssistoTheme.light,
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      home: child,
    ),
  );
}

Map<String, dynamic> _guides(String name) => {
      'version': '2.1',
      'categories': [
        {'key': 'id', 'name': 'ID'}
      ],
      'services': [
        {'key': 'nid', 'name': name, 'category': 'id', 'steps': ['a'], 'docs': ['b']}
      ],
      'disclaimer': 'verify',
    };

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() {
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({});
    Settings.resetForTest();
    FeatureFlags.instance.resetForTest();
    ReviewPrompt.debugRequest = null;
  });
  tearDown(Settings.resetForTest);

  // ================================================================ row 55
  group('row 55: Settings on a hung store', () {
    test('5 reads wait for the timeout once, not five times', () async {
      final hung = Completer<SharedPreferences>();
      Settings.prefsProvider = () => hung.future;
      final sw = Stopwatch()..start();
      for (var i = 0; i < 5; i++) {
        expect(await Settings.getString('k$i'), isNull);
      }
      // before: 5 x 3 s = 15 s on the splash
      expect(sw.elapsed, lessThan(const Duration(seconds: 6)));
      expect(Settings.degraded, isTrue);
    });

    test('values typed meanwhile live in memory; the store is used again once it answers',
        () async {
      final hung = Completer<SharedPreferences>();
      Settings.prefsProvider = () => hung.future;
      await Settings.setString('locale', 'bn'); // waits once (times out)
      expect(await Settings.getString('locale'), 'bn'); // memory, no wait
      SharedPreferences.setMockInitialValues({'theme_mode': 'dark'});
      hung.complete(await SharedPreferences.getInstance());
      await Future<void>.delayed(Duration.zero);
      expect(await Settings.getString('theme_mode'), 'dark');
    });

    test('a healthy store never takes the shortcut', () async {
      SharedPreferences.setMockInitialValues({'a': 'x'});
      expect(await Settings.getString('a'), 'x');
      await Settings.setString('b', 'y');
      expect((await SharedPreferences.getInstance()).getString('b'), 'y');
      expect(Settings.degraded, isFalse);
    });
  });

  group('row 55: SecretStore with a hung / empty Keystore', () {
    late Directory tmp;
    late _ProbeLegacy legacy;
    SecretStore store() =>
        SecretStore(dir: () async => Directory('${tmp.path}/no_backup/s'), legacy: legacy);

    setUp(() async {
      tmp = await Directory.systemTemp.createTemp('rel55');
      legacy = _ProbeLegacy();
    });
    tearDown(() async => tmp.delete(recursive: true));

    test('signed out: the Keystore is asked ONCE, not on every start', () async {
      for (var start = 0; start < 4; start++) {
        expect(await store().read('token'), isNull);
      }
      expect(legacy.probes, 1);
    });

    test('a stuck Keystore is given two chances, then never waits again', () async {
      legacy.hang = true;
      for (var start = 0; start < 5; start++) {
        expect(await store().read('token'), isNull);
      }
      expect(legacy.probes, 2);
    });

    test('an old token in the Keystore is still migrated (first read)', () async {
      legacy.values['token'] = 'old-token';
      expect(await store().read('token'), 'old-token');
      legacy.values.clear();
      expect(await store().read('token'), 'old-token');
      expect(legacy.probes, 1);
    });

    test('per name: another secret still gets its own one check', () async {
      expect(await store().read('token'), isNull);
      legacy.values['circle_identity_v1'] = 'id';
      expect(await store().read('circle_identity_v1'), 'id');
      expect(legacy.probes, 2);
    });

    test('sign-in after the check: the new token is read from the file', () async {
      expect(await store().read('token'), isNull);
      expect(await store().write('token', 'fresh'), isTrue);
      expect(await store().read('token'), 'fresh');
    });
  });

  group('row 55: previous launch crash log', () {
    late Directory tmp;
    setUp(() async {
      tmp = await Directory.systemTemp.createTemp('rel55g');
      StartupGuard.dirProvider = () async => tmp;
    });
    tearDown(() async => tmp.delete(recursive: true));

    test('sent once the saved sign-in is known (not decided at the first frame)', () async {
      await StartupGuard.recordError('StateError: boom');
      var loading = true;
      final sent = <String>[];
      Timer(const Duration(milliseconds: 300), () => loading = false);
      final ok = await StartupGuard.uploadPrevious(
        ready: () => !loading,
        signedIn: () => !loading, // like AppState: known only after init
        send: (l) async => sent.add(l),
        poll: const Duration(milliseconds: 20),
      );
      expect(ok, isTrue);
      expect(sent.single, contains('StateError: boom'));
      expect(await StartupGuard.takeError(), isNull);
    });

    test('signed out: the log stays on the phone for a later start', () async {
      await StartupGuard.recordError('E1');
      final ok = await StartupGuard.uploadPrevious(
          ready: () => true, signedIn: () => false, send: (_) async => fail('no send'));
      expect(ok, isFalse);
      expect(await StartupGuard.takeError(), contains('E1'));
    });

    test('a failed send puts the log back', () async {
      await StartupGuard.recordError('E2');
      final ok = await StartupGuard.uploadPrevious(
          ready: () => true,
          signedIn: () => true,
          send: (_) async => throw http.ClientException('offline'));
      expect(ok, isFalse);
      expect(await StartupGuard.takeError(), contains('E2'));
    });

    test('the log file is capped (a repeating error cannot grow it without limit)', () async {
      final big = 'X' * 3000;
      for (var i = 0; i < 200; i++) {
        await StartupGuard.recordError('$i $big');
      }
      final f = File('${tmp.path}/startup_error.log');
      expect(await f.length(), lessThan(StartupGuard.maxLogBytes + 4 * 1024));
      final first = await StartupGuard.takeError();
      expect(first, startsWith('['));
      expect(first, contains('0 XXX'));
    });
  });

  // ================================================================ row 40
  group('row 40: Service guide offline copy', () {
    test('a fresh answer is kept per language', () async {
      final r = await loadGuide(() async => _guides('NID bn'), 'bn');
      expect(r.fromCache, isFalse);
      expect(r.data!.services.single.name, 'NID bn');
      final p = await SharedPreferences.getInstance();
      expect(p.getString(guideCacheKey('bn')), contains('NID bn'));
      expect(p.getString(guideCacheKey('en')), isNull);
    });

    test('an EMPTY answer never replaces the good copy', () async {
      await loadGuide(() async => _guides('NID'), 'bn');
      final r = await loadGuide(
          () async => {'version': '2.1', 'categories': [], 'services': [], 'disclaimer': ''}, 'bn');
      expect(r.fromCache, isTrue);
      expect(r.data!.services.single.name, 'NID');
      final p = await SharedPreferences.getInstance();
      expect(p.getString(guideCacheKey('bn')), contains('NID'));
    });

    test('offline after switching language: that language\'s copy, never the other', () async {
      await loadGuide(() async => _guides('NID english'), 'en');
      await loadGuide(() async => _guides('এনআইডি'), 'bn');
      final bn = await loadGuide(() async => throw http.ClientException('offline'), 'bn');
      expect(bn.data!.services.single.name, 'এনআইডি');
      final en = await loadGuide(() async => throw http.ClientException('offline'), 'en');
      expect(en.data!.services.single.name, 'NID english');
    });

    test('the old single copy is still read; a broken copy is skipped', () async {
      SharedPreferences.setMockInitialValues({
        guideCacheKey('bn'): '{broken',
        kGuideCacheLegacyKey: jsonEncode(_guides('old copy')),
      });
      final r = await loadGuide(() async => throw http.ClientException('offline'), 'bn');
      expect(r.fromCache, isTrue);
      expect(r.data!.services.single.name, 'old copy');
    });

    test('nothing anywhere: null (the screen shows its honest needs-internet state)', () async {
      final r = await loadGuide(() async => throw http.ClientException('offline'), 'bn');
      expect(r.data, isNull);
    });
  });

  group('row 40: official links never throw', () {
    tearDown(() => debugExternalLauncher = (u) async => false);

    test('malformed / scheme-less links are refused without a throw', () async {
      debugExternalLauncher = (u) async => fail('must not launch $u');
      expect(await openExternalSafely('http://[::1'), isFalse);
      expect(await openExternalSafely('www.nctb.gov.bd'), isFalse);
      expect(await openExternalSafely('https://'), isFalse);
    });

    test('a launcher that throws (no browser / blocked) -> false', () async {
      debugExternalLauncher = (u) async => throw StateError('PlatformException');
      expect(await openExternalSafely('https://nctb.gov.bd'), isFalse);
    });

    test('a good link opens', () async {
      Uri? got;
      debugExternalLauncher = (u) async {
        got = u;
        return true;
      };
      expect(await openExternalSafely(' https://www.educationboard.gov.bd/ '), isTrue);
      expect(got!.host, 'www.educationboard.gov.bd');
    });
  });

  testWidgets('row 40: Student corner delete offline -> "Couldn\'t delete", the goal stays',
      (t) async {
    final api = _StudentFake();
    await t.pumpWidget(_app(const StudentCornerScreen(), api));
    await t.pumpAndSettle();
    await t.tap(find.text('Goals'));
    await t.pumpAndSettle();
    expect(find.text('Read chapter 3'), findsOneWidget);
    await t.tap(find.byTooltip('Delete').first);
    await t.pumpAndSettle();
    await t.tap(find.descendant(of: find.byType(AlertDialog), matching: find.byType(FilledButton)));
    await t.pumpAndSettle();
    expect(t.takeException(), isNull);
    expect(find.text("Couldn't delete"), findsOneWidget);
    expect(find.text('Read chapter 3'), findsOneWidget);
    expect(api.deleted, isEmpty);
    // back online: the same delete works
    api.offline = false;
    await t.tap(find.byTooltip('Delete').first);
    await t.pumpAndSettle();
    await t.tap(find.descendant(of: find.byType(AlertDialog), matching: find.byType(FilledButton)));
    await t.pumpAndSettle();
    expect(api.deleted, [7]);
    // the reload after the delete keeps the student on the Goals tab (it
    // used to jump back to Routine)
    expect(find.text('Read chapter 3'), findsOneWidget);
    expect(find.text('Add goal'), findsWidgets);
  });

  // ================================================================ row 46
  testWidgets('row 46: two taps in the same frame send the urgent request ONCE', (t) async {
    t.view.physicalSize = const Size(1080, 7000);
    t.view.devicePixelRatio = 2.5;
    addTearDown(t.view.reset);
    final api = _BloodFake();
    final cfg = fakeBloodGet('/blood-panel/config', bn: false, empty: false)!;
    await t.pumpWidget(_app(BloodRequestFormScreen(config: cfg), api));
    await t.pumpAndSettle();
    Future<void> tap(String k) async {
      final f = find.byKey(ValueKey(k));
      await t.ensureVisible(f);
      await t.pump();
      await t.tap(f);
    }

    await tap('bp-req-g-B+');
    await t.enterText(find.byKey(const ValueKey('bp-req-hospital')), 'Dhaka Medical College Hospital');
    await tap('bp-req-real');
    await t.pump();
    final submit = find.byKey(const ValueKey('bp-req-submit'));
    await t.ensureVisible(submit);
    await t.pump();
    await t.tap(submit);
    await t.tap(submit); // same frame: the busy button is not drawn yet
    await t.pump();
    expect(api.posts, ['/blood-panel/requests']);
    api.answer.complete({'ok': false, 'reason': 'rate_limited'});
    await t.pumpAndSettle();
    expect(api.posts.length, 1);
  });
}

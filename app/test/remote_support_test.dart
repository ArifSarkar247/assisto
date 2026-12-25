// remote support (mockup 04, owner yes 24 Dec): see screen + draw arrows +
// talk ONLY.
//  * sensitive_apps: every listed BD money / bank / wallet / password app is
//    covered, Settings / launcher / WhatsApp are not, keyword rules catch
//    unlisted money apps, no Usage access = covered outside Assisto;
//  * ScreenGuard: starts covered (safe first), shows Settings, covers bKash
//    within ONE tick (track disabled = black frames), reports only
//    covered yes/no (never a package name), uncovers back in Settings,
//    a failing source covers;
//  * 04_remote_ask: the server's can / cannot list (Cannot tap anything for
//    you), the green covered line, the code, the Usage access card, "Yes,
//    show" accepts and only then opens the call; "No" declines;
//  * 04_remote_helper: tap = an arrow at the right fraction of HER screen,
//    long-press = a circle, Clear, the covered veil hides her screen.
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

import 'package:assisto/calls/webrtc_media.dart' show WebRtcCallMedia;
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/models.dart';
import 'package:assisto/remote_support/remote_ask_screen.dart';
import 'package:assisto/remote_support/remote_call_bridge.dart' show GuideMark;
import 'package:assisto/remote_support/remote_helper_screen.dart';
import 'package:assisto/remote_support/remote_support_api.dart';
import 'package:assisto/remote_support/screen_guard.dart';
import 'package:assisto/remote_support/sensitive_apps.dart';
import 'package:assisto/state.dart';

import 'fake_api.dart';

Widget app(Widget home, {String lang = 'en'}) {
  final s = AppState()
    ..api = FakeApi(lang: lang)
    ..user = AppUser(
      id: 1,
      name: 'Rahima',
      phone: '0',
      email: '',
      autonomyLevel: 2,
      language: lang,
    )
    ..locale = Locale(lang)
    ..loading = false;
  return ChangeNotifierProvider<AppState>.value(
    value: s,
    child: MaterialApp(
      locale: Locale(lang),
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      supportedLocales: AppLocalizations.supportedLocales,
      home: home,
    ),
  );
}

class FakeSource implements ForegroundSource {
  FakeSource({this.access = true, this.front = 'com.android.settings'});
  bool access;
  String? front;
  bool fail = false;
  int opened = 0;
  @override
  Future<bool> hasAccess() async => access;
  @override
  Future<bool> openAccessSettings() async {
    opened++;
    return true;
  }

  @override
  Future<String?> foreground() async {
    if (fail) throw StateError('usage stats broke');
    return access ? front : null;
  }
}

class FakeRsApi extends RemoteSupportApi {
  FakeRsApi(this.snap) : super(FakeApi());
  Map<String, dynamic> snap;
  final List<String> calls = [];
  final List<Map<String, dynamic>> guides = [];
  final List<bool> covers = [];

  @override
  Future<Map<String, dynamic>> get(int id) async {
    calls.add('get');
    return snap;
  }

  @override
  Future<Map<String, dynamic>> accept(int id) async {
    calls.add('accept');
    return snap = {...snap, 'state': 'live', 'my_step': '', 'sharing': true};
  }

  @override
  Future<Map<String, dynamic>> decline(int id) async {
    calls.add('decline');
    return snap = {...snap, 'state': 'closed'};
  }

  @override
  Future<Map<String, dynamic>> end(int id) async {
    calls.add('end');
    return snap = {...snap, 'state': 'closed'};
  }

  @override
  Future<void> guide(int id, String kind, {double? x, double? y}) async {
    guides.add({'kind': kind, 'x': x, 'y': y});
  }

  @override
  Future<void> screenCovered(int id, bool covered) async => covers.add(covered);
}

Map<String, dynamic> offerSnap() => {
  'session_id': 7,
  'state': 'consent',
  'my_side': 'helped',
  'asked_by': 'helper',
  'via': 'circle',
  'my_step': 'accept',
  'view_only': true,
  'can_control': false,
  'other': {
    'user_id': 2,
    'name': 'Sakib',
    'relation': 'son',
    'in_circle': true,
    'member_id': 71,
  },
  'consent': {
    'title': 'Show Sakib your phone screen?',
    'from': 'From your Circle',
    'can': [
      'Can see your screen',
      'Can draw arrows to show where to tap',
      'Can talk to you',
    ],
    'cannot': ['Cannot tap anything for you'],
    'covered':
        'bKash, Nagad, bank or password screens are covered '
        'automatically. Tap the red bar on top to stop at once.',
    'warn': false,
    'code': '482 917',
    'code_hint': 'Or read this code to Sakib on the phone:',
  },
};

void main() {
  test('owner 016: the screen call is peer-to-peer first (TURN only as the ICE fallback)', () {
    // no forced relay policy: ICE tries host / server-reflexive first and
    // uses our TURN relay only when a direct path fails
    expect(WebRtcCallMedia.debugIcePolicy, isNull);
  });

  group('sensitive apps', () {
    test('every listed money / bank / wallet / password app is covered', () {
      for (final p in kSensitivePackages) {
        expect(isSensitivePackage(p), isTrue, reason: p);
        expect(isSensitivePackage(p.toUpperCase()), isTrue, reason: p);
      }
      for (final p in [
        'com.bKash.customerapp', // the real id has a capital K
        'com.konasl.nagad',
        'com.dbbl.mbs.apps.main',
      ]) {
        expect(isSensitivePackage(p), isTrue, reason: p);
      }
    });

    test('keyword rules catch money apps that are not listed', () {
      for (final p in [
        'bd.com.somebank.mobile',
        'com.newbank.app',
        'com.example.wallet',
        'com.xyz.pay',
        'com.foo.bkash.agent',
        'com.acme.passwords',
        'com.acme.authenticator',
      ]) {
        expect(isSensitivePackage(p), isTrue, reason: p);
      }
    });

    test('where help is needed stays visible', () {
      for (final p in kNeverSensitive) {
        expect(isSensitivePackage(p), isFalse, reason: p);
      }
      for (final p in [
        'com.google.android.gm',
        'com.google.android.apps.photos',
        'com.imo.android.imoim',
        'com.android.vending',
        '',
      ]) {
        expect(isSensitivePackage(p), isFalse, reason: p);
      }
    });

    test('the one rule: no Usage access = covered outside Assisto', () {
      CoverReason d(String? fg, {bool inFront = false, bool private = false}) =>
          coverDecision(
            foreground: fg,
            ownPackage: 'com.assisto.assisto',
            assistoInFront: inFront,
            assistoPrivate: private,
          );
      expect(d(null), CoverReason.unknownApp);
      expect(d(''), CoverReason.unknownApp);
      expect(d('com.konasl.nagad'), CoverReason.sensitiveApp);
      expect(d('com.android.settings'), CoverReason.none);
      expect(d(null, inFront: true), CoverReason.none);
      expect(d(null, inFront: true, private: true), CoverReason.assistoPrivate);
      expect(d('com.assisto.assisto'), CoverReason.none);
    });
  });

  group('ScreenGuard', () {
    late FakeSource src;
    late List<bool> track;
    late List<bool> reports;
    late ScreenGuard g;

    setUp(() {
      src = FakeSource();
      track = [];
      reports = [];
      g = ScreenGuard(
        source: src,
        setCovered: (c) async => track.add(c),
        report: (c) async => reports.add(c),
        tick: const Duration(hours: 1), // the test ticks by hand
      );
    });

    tearDown(() => g.dispose());

    test('safe first, then Settings shows, bKash covers in one tick', () async {
      g.assistoInFront = false;
      await g.start();
      expect(track.first, isTrue); // covered before the first answer
      expect(g.covered, isFalse); // Settings in front
      src.front = 'com.bKash.customerapp';
      await g.check(); // ONE tick
      expect(g.covered, isTrue);
      expect(track.last, isTrue);
      expect(reports.last, isTrue);
      expect(g.reason, CoverReason.sensitiveApp);
      src.front = 'com.android.settings';
      await g.check();
      expect(g.covered, isFalse);
      expect(track.last, isFalse);
      expect(reports.last, isFalse);
      // only yes / no ever leaves the phone, never which app
      for (final l in g.log) {
        expect(l.contains('bkash') || l.contains('com.'), isFalse, reason: l);
      }
    });

    test('a change is sent once, not every tick', () async {
      g.assistoInFront = false;
      await g.start();
      final n = reports.length;
      await g.check();
      await g.check();
      expect(reports.length, n);
    });

    test('no Usage access: covered whenever she leaves Assisto', () async {
      src.access = false;
      g.assistoInFront = true;
      await g.start();
      expect(g.covered, isFalse); // Assisto itself is in front
      g.assistoInFront = false;
      await g.check();
      expect(g.covered, isTrue);
      expect(g.reason, CoverReason.unknownApp);
    });

    test('a broken source covers (cannot tell = hide)', () async {
      g.assistoInFront = false;
      await g.start();
      expect(g.covered, isFalse);
      src.fail = true;
      await g.check();
      expect(g.covered, isTrue);
    });

    test("Assisto's own private page covers", () async {
      await g.start();
      expect(g.covered, isFalse);
      g.assistoPrivate = true;
      await g.check();
      expect(g.covered, isTrue);
      expect(g.reason, CoverReason.assistoPrivate);
    });
  });

  group('04_remote_ask', () {
    testWidgets('can / cannot, covered line, code; Yes accepts, then call', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(360, 1400) * 3;
      tester.view.devicePixelRatio = 3;
      addTearDown(tester.view.reset);
      final api = FakeRsApi(offerSnap());
      Map<String, dynamic>? opened;
      await tester.pumpWidget(
        app(
          RemoteAskScreen(
            sessionId: 7,
            api: api,
            source: FakeSource(),
            initial: offerSnap(),
            onShare: (_, live) => opened = live,
          ),
        ),
      );
      await tester.pump();
      expect(find.text('Sakib (son) wants to help'), findsOneWidget);
      expect(find.text('Show Sakib your phone screen?'), findsOneWidget);
      expect(find.text('Cannot tap anything for you'), findsOneWidget);
      expect(find.byKey(const Key('rs-covered')), findsOneWidget);
      expect(find.byKey(const Key('rs-code')), findsOneWidget);
      expect(find.byKey(const Key('rs-usage')), findsNothing); // has access
      expect(opened, isNull);
      await tester.tap(find.byKey(const Key('rs-yes')));
      await tester.pump();
      await tester.pump();
      expect(api.calls, contains('accept'));
      expect(opened?['state'], 'live');
    });

    testWidgets('no Usage access: the honest card + Turn on', (tester) async {
      tester.view.physicalSize = const Size(360, 1400) * 3;
      tester.view.devicePixelRatio = 3;
      addTearDown(tester.view.reset);
      final src = FakeSource(access: false);
      await tester.pumpWidget(
        app(
          RemoteAskScreen(
            sessionId: 7,
            api: FakeRsApi(offerSnap()),
            source: src,
            initial: offerSnap(),
          ),
        ),
      );
      await tester.pump();
      await tester.pump();
      await tester.scrollUntilVisible(
        find.byKey(const Key('rs-usage-allow')),
        200,
      );
      await tester.tap(find.byKey(const Key('rs-usage-allow')));
      await tester.pump();
      expect(src.opened, 1);
    });

    testWidgets('No declines and never opens the call', (tester) async {
      final api = FakeRsApi(offerSnap());
      var opened = false;
      await tester.pumpWidget(
        app(
          RemoteAskScreen(
            sessionId: 7,
            api: api,
            source: FakeSource(),
            initial: offerSnap(),
            onShare: (_, __) => opened = true,
          ),
        ),
      );
      await tester.pump();
      await tester.tap(find.byKey(const Key('rs-no')));
      await tester.pump();
      expect(api.calls, ['decline']);
      expect(opened, isFalse);
    });

    testWidgets('waiting for the helper: Yes is not offered', (tester) async {
      final snap = {
        ...offerSnap(),
        'state': 'asking',
        'asked_by': 'helped',
        'my_step': '',
      };
      await tester.pumpWidget(
        app(
          RemoteAskScreen(
            sessionId: 7,
            api: FakeRsApi(snap),
            source: FakeSource(),
            initial: snap,
          ),
        ),
      );
      await tester.pump();
      final yes = tester.widget<ButtonStyleButton>(
        find.byKey(const Key('rs-yes')),
      );
      expect(yes.onPressed, isNull);
      expect(find.text('Waiting for Sakib (son) to agree'), findsOneWidget);
    });
  });

  group('04_remote_helper', () {
    Widget view(
      List<GuideMark> marks,
      List<List<Object>> sent, {
      bool covered = false,
    }) => RemoteHelperView(
      name: 'Mum',
      elapsed: const Duration(minutes: 4, seconds: 12),
      screen: const ColoredBox(color: Colors.white),
      marks: marks,
      drawing: true,
      talking: true,
      covered: covered,
      onDraw: () {},
      onTalk: () {},
      onClear: () => sent.add(['clear']),
      onEnd: () => sent.add(['end']),
      onMark: (k, x, y) => sent.add([k, x, y]),
    );

    testWidgets(
      'tap = arrow at the fraction of HER screen; long-press = circle',
      (tester) async {
        tester.view.physicalSize = const Size(360, 1400) * 3;
        tester.view.devicePixelRatio = 3;
        addTearDown(tester.view.reset);
        final sent = <List<Object>>[];
        await tester.pumpWidget(app(view(const [], sent)));
        await tester.pump();
        expect(find.text('Viewing Mum\'s screen · 04:12'), findsOneWidget);
        expect(
          find.text('View and draw only. Mum can stop it any time.'),
          findsOneWidget,
        );
        final box = tester.getRect(find.byKey(const Key('rs-helper-screen')));
        await tester.tapAt(
          box.topLeft + Offset(box.width * 0.25, box.height * 0.5),
        );
        await tester.pump();
        expect(sent.single[0], 'arrow');
        expect((sent.single[1] as double), closeTo(0.25, 0.02));
        expect((sent.single[2] as double), closeTo(0.5, 0.02));
        await tester.longPressAt(box.center);
        await tester.pump();
        expect(sent.last[0], 'circle');
        await tester.tap(find.byKey(const Key('rs-clear')));
        await tester.tap(find.byKey(const Key('rs-end')));
        expect(sent.map((e) => e[0]), containsAllInOrder(['clear', 'end']));
        // there is NO control button of any kind
        for (final w in ['Control', 'Tap for', 'Remote control']) {
          expect(find.textContaining(w), findsNothing);
        }
      },
    );

    testWidgets('covered: her screen is hidden and no mark can be drawn', (
      tester,
    ) async {
      final sent = <List<Object>>[];
      await tester.pumpWidget(app(view(const [], sent, covered: true)));
      await tester.pump();
      expect(find.byKey(const Key('rs-helper-covered')), findsOneWidget);
      await tester.tap(
        find.byKey(const Key('rs-helper-screen')),
        warnIfMissed: false,
      );
      await tester.pump();
      expect(sent, isEmpty);
    });
  });
}

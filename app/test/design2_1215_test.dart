// design2-1215: CCTV alert cards (thumbnail per card, new vs checked, ONE
// pinned 999) and the lost-phone mini map (tap -> full map) + the intruder
// photo empty state.
import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/models.dart';
import 'package:assisto/screens/my_lost_phone_screen.dart';
import 'package:assisto/screens/watchman/alert_snapshot.dart';
import 'package:assisto/screens/watchman/watchman_alerts.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/vehicle/veh_map.dart';
import 'package:assisto/widgets/last_seen_map.dart';

import 'cashguard_fakes.dart';
import 'design2_shots.dart';

AppState _state(String lang) {
  final s = AppState();
  s.api = D2LostApi(lang: lang);
  s.user = AppUser(id: 1, name: 'A', phone: '01712345678', email: '', autonomyLevel: 2, language: lang);
  s.locale = Locale(lang);
  s.loading = false;
  return s;
}

Widget _app(Widget home, {String lang = 'en', double scale = 1}) =>
    ChangeNotifierProvider<AppState>.value(
      value: _state(lang),
      child: MaterialApp(
        locale: Locale(lang),
        theme: AssistoTheme.light,
        supportedLocales: AppLocalizations.supportedLocales,
        localizationsDelegates: const [
          AppLocalizations.delegate,
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        builder: (c, child) => MediaQuery(
            data: MediaQuery.of(c).copyWith(textScaler: TextScaler.linear(scale)), child: child!),
        home: home,
      ),
    );

Future<void> _settle(WidgetTester tester) async {
  for (var i = 0; i < 8; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

class _Never extends ImageProvider<_Never> {
  const _Never();
  @override
  Future<_Never> obtainKey(ImageConfiguration configuration) => SynchronousFuture(this);
  @override
  ImageStreamCompleter loadImage(_Never key, ImageDecoderCallback decode) =>
      OneFrameImageStreamCompleter(Completer<ImageInfo>().future);
}

void main() {
  setUp(() => design2Prime('d2p_test'));
  tearDown(() => design2Prime('other'));

  for (final lang in ['en', 'bn']) {
    testWidgets('alerts ($lang): a thumbnail per card, new vs checked, ONE 999', (tester) async {
      final t = lookupAppLocalizations(Locale(lang));
      tester.view.physicalSize = const Size(1080, 12000);
      tester.view.devicePixelRatio = 3;
      addTearDown(tester.view.reset);
      await tester.pumpWidget(_app(
          WatchmanAlertsScreen(source: D2Watchman(), siteId: 1, owner: true, cash: FakeCashGuard()),
          lang: lang));
      await _settle(tester);
      for (final id in [201, 202, 203]) {
        expect(find.byKey(ValueKey('wm-thumb-$id')), findsOneWidget, reason: 'photo thumb $id');
        expect(tester.getSize(find.byKey(ValueKey('wm-thumb-$id'))).width, lessThan(140));
      }
      expect(find.byKey(const ValueKey('wm-thumb-none-204')), findsOneWidget);
      // new = open + not answered
      expect(find.byKey(const ValueKey('wm-alert-new-201')), findsOneWidget);
      expect(find.byKey(const ValueKey('wm-alert-new-202')), findsOneWidget);
      expect(find.byKey(const ValueKey('wm-alert-new-203')), findsNothing);
      expect(find.byKey(const ValueKey('wm-alert-new-204')), findsNothing);
      final two = lang == 'bn' ? '২' : '2';
      expect(find.text(t.wmAlertsSummary(two, two)), findsOneWidget);
      // 999: once, pinned — never repeated per card
      expect(find.byKey(const ValueKey('wm-alerts-999')), findsOneWidget);
      expect(find.text(t.cx999), findsOneWidget);
      expect(tester.takeException(), isNull);
    });
  }

  testWidgets('answering an alert turns it from new to checked', (tester) async {
    tester.view.physicalSize = const Size(1080, 4800);
    tester.view.devicePixelRatio = 3;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(_app(WatchmanAlertsScreen(source: D2Watchman(), siteId: 1, owner: true)));
    await _settle(tester);
    final t = lookupAppLocalizations(const Locale('en'));
    await tester.tap(find.text(t.wmCorrect).first);
    await _settle(tester);
    expect(find.byKey(const ValueKey('wm-alert-new-201')), findsNothing);
    expect(find.text(t.wmAlertsSummary('1', '3')), findsOneWidget);
  });

  testWidgets('tap a thumbnail -> the full photo', (tester) async {
    await tester.pumpWidget(_app(WatchmanAlertsScreen(source: D2Watchman(), siteId: 1, owner: true)));
    await _settle(tester);
    await tester.tap(find.byKey(const ValueKey('wm-thumb-201')));
    await _settle(tester);
    expect(find.byKey(const ValueKey('wm-photo-full')), findsOneWidget);
    expect(find.byType(InteractiveViewer), findsOneWidget);
  });

  testWidgets('999 stays reachable when the list did not load', (tester) async {
    await tester.pumpWidget(_app(WatchmanAlertsScreen(source: D2Watchman('fail'), siteId: 1, owner: true)));
    await _settle(tester);
    expect(find.byKey(const ValueKey('wm-alerts-999')), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
    await tester.pump(const Duration(minutes: 2));
  });

  testWidgets('200% Bangla: photo goes on top, nothing overflows', (tester) async {
    tester.view.physicalSize = const Size(1080, 9000);
    tester.view.devicePixelRatio = 3;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(_app(
        WatchmanAlertsScreen(source: D2Watchman(), siteId: 1, owner: true, cash: FakeCashGuard()),
        lang: 'bn',
        scale: 2));
    await _settle(tester);
    expect(tester.takeException(), isNull);
    expect(tester.getSize(find.byKey(const ValueKey('wm-thumb-201'))).width, greaterThan(300));
  });

  testWidgets('compact snapshot: a 404 is an icon, not a squeezed sentence', (tester) async {
    AlertSnapshot.debugImageFor = null;
    await tester.pumpWidget(_app(const Scaffold(
        body: SizedBox(
            width: 112, height: 84,
            child: AlertSnapshot(url: 'x', compact: true, debugImage: _Never())))));
    await tester.pump();
    expect(find.byKey(const ValueKey('wm-snap-loading')), findsOneWidget);
    expect(find.byType(LinearProgressIndicator), findsNothing);
    await tester.pumpWidget(const SizedBox());
    await tester.pump(const Duration(minutes: 1));
  });

  for (final tiles in [false, true]) {
    testWidgets('lost phone: mini map (${tiles ? 'tiles' : 'canvas'}) -> full map', (tester) async {
      design2Prime(tiles ? 'd2p_tiles' : 'd2p_mlp');
      tester.view.physicalSize = const Size(1080, 6000);
      tester.view.devicePixelRatio = 3;
      addTearDown(tester.view.reset);
      await tester.pumpWidget(_app(const MyLostPhoneScreen()));
      await _settle(tester);
      expect(find.byKey(const ValueKey('mlp-map')), findsOneWidget);
      expect(find.byKey(ValueKey(tiles ? 'lsm-tiles' : 'lsm-canvas')), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('lsm-preview')));
      await _settle(tester);
      expect(find.byKey(const ValueKey('lsm-full')), findsOneWidget);
      expect(find.byKey(const ValueKey('lsm-open-maps')), findsOneWidget);
    });
  }

  testWidgets('lost phone: no thief photos -> a real empty state with one step', (tester) async {
    final t = lookupAppLocalizations(const Locale('bn'));
    tester.view.physicalSize = const Size(1080, 9000);
    tester.view.devicePixelRatio = 3;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(_app(const MyLostPhoneScreen(), lang: 'bn', scale: 2));
    await _settle(tester);
    expect(find.byKey(const ValueKey('mlp-photos-empty')), findsOneWidget);
    expect(find.text(t.mlpNoPhotosBody), findsOneWidget);
    expect(find.byKey(const ValueKey('mlp-photos-setting')), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  test('no tiles configured -> canvas (never a map key in the app)', () {
    expect(const VehMapConfig().hasTiles, isFalse);
    expect(LastSeenMap.debugConfig, isNotNull);
  });
}

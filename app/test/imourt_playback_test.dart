// imou-rt (folded into gap-cctv3's playback screen, one job = one tile): the
// day's SD recording list marks which hours hold a recording BEFORE any video
// link is made, and says plainly when the camera is offline or must be linked
// again, or when the day has nothing. Synthetic times only.
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/watchman/cctv_playback_screen.dart';
import 'package:assisto/theme.dart';

import 'gap_cctv_shots.dart' show GapFakePlayback, gapNow;

class _ListFake extends GapFakePlayback implements CctvRecordingsListSource {
  String state;
  final List<String> days = [];
  _ListFake({this.state = 'ok'});

  double _at(int h, int m) => DateTime(2026, 11, 17, h, m).millisecondsSinceEpoch / 1000;

  @override
  Future<Map<String, dynamic>> recordings(int cameraId, String day) async {
    days.add(day);
    return {
      'state': state,
      'segments': state == 'ok'
          ? [
              {'start': _at(9, 0), 'end': _at(9, 30), 'minutes': 30},
              {'start': _at(10, 50), 'end': _at(11, 10), 'minutes': 20},
            ]
          : [],
    };
  }
}

Widget _app(Widget home, {String lang = 'en', double scale = 1.0, bool dark = false}) => MaterialApp(
      locale: Locale(lang),
      theme: dark ? AssistoTheme.dark : AssistoTheme.light,
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      builder: (ctx, child) => MediaQuery(
          data: MediaQuery.of(ctx).copyWith(textScaler: TextScaler.linear(scale)), child: child!),
      home: home,
    );

void _phone(WidgetTester tester) {
  tester.view.physicalSize = const Size(1080, 2400);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
}

Finder _label(String l) =>
    find.byWidgetPredicate((w) => w is Semantics && w.properties.label == l);

void main() {
  testWidgets('the day list marks recorded hours before any link is made', (tester) async {
    _phone(tester);
    final src = _ListFake();
    await tester.pumpWidget(_app(CctvPlaybackScreen(cameraId: 7, source: src, clock: gapNow)));
    await tester.pumpAndSettle();
    expect(src.days, ['2026-11-17']);
    expect(_label('09:00, has a recording'), findsOneWidget);
    expect(_label('10:00, has a recording'), findsOneWidget);
    expect(_label('11:00, has a recording'), findsOneWidget);
    expect(_label('08:00, no recording'), findsOneWidget);
    expect(_label('16:00'), findsOneWidget); // the future stays unmarked
    expect(src.asked, isEmpty); // no video link was asked for
  });

  testWidgets('another day asks for that day', (tester) async {
    _phone(tester);
    final src = _ListFake();
    await tester.pumpWidget(_app(CctvPlaybackScreen(cameraId: 7, source: src, clock: gapNow)));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('gcv-pb-day-1')));
    await tester.pumpAndSettle();
    expect(src.days.last, '2026-11-16');
  });

  testWidgets('offline / relink / nothing that day are said plainly', (tester) async {
    _phone(tester);
    for (final (state, key) in [
      ('offline', 'gcv-pb-day-offline'),
      ('relink', 'gcv-pb-day-revoked'),
      ('none', 'gcv-pb-day-none'),
    ]) {
      await tester.pumpWidget(_app(
          CctvPlaybackScreen(key: UniqueKey(), cameraId: 7, source: _ListFake(state: state), clock: gapNow),
          lang: 'bn'));
      await tester.pumpAndSettle();
      expect(find.byKey(ValueKey(key)), findsOneWidget, reason: state);
    }
  });

  testWidgets('offline retry asks again', (tester) async {
    _phone(tester);
    final src = _ListFake(state: 'offline');
    await tester.pumpWidget(_app(CctvPlaybackScreen(cameraId: 7, source: src, clock: gapNow)));
    await tester.pumpAndSettle();
    src.state = 'ok';
    await tester.tap(find.descendant(
        of: find.byKey(const ValueKey('gcv-pb-day-offline')), matching: find.byType(FilledButton)));
    await tester.pumpAndSettle();
    expect(src.days, hasLength(2));
    expect(find.byKey(const ValueKey('gcv-pb-day-offline')), findsNothing);
  });

  testWidgets('200 % text, dark, Bangla: no overflow', (tester) async {
    _phone(tester);
    await tester.pumpWidget(_app(CctvPlaybackScreen(cameraId: 7, source: _ListFake(state: 'offline'), clock: gapNow),
        lang: 'bn', scale: 2.0, dark: true));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
  });
}

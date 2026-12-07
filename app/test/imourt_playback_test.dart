// imou-rt (folded into gap-cctv3's playback screen, one job = one tile): the
// day's SD recording list marks which hours hold a recording BEFORE any video
// link is made, and says plainly when the camera is offline or must be linked
// again, or when the day has nothing. Synthetic times only.
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/api.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/messaging/media/video_ctl.dart';
import 'package:assisto/screens/watchman/cctv_playback_screen.dart';
import 'package:assisto/theme.dart';

import 'cctvguard_fakes.dart' show FakeNetCtl;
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

/// imou-rt (7 Dec): a metered playback source — the server's session id
/// comes back with the link; the screen ends it with the watched seconds.
class _MeterFake extends GapFakePlayback implements CctvPlaybackMeterSource {
  final List<String> meter = [];

  @override
  Future<Map<String, dynamic>> playback(int cameraId, int startEpoch, int endEpoch) async =>
      {...await super.playback(cameraId, startEpoch, endEpoch), 'id': 'vs1'};

  @override
  Future<void> meterTouch(int cameraId, String id) async => meter.add('touch:$id');

  @override
  Future<void> meterEnd(int cameraId, String id, int seconds) async =>
      meter.add('end:$id:$seconds');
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

  testWidgets('a played recording is metered: the seconds are sent when it stops',
      (tester) async {
    _phone(tester);
    final old = VideoCtls.networkFactory;
    VideoCtls.networkFactory = (_) async => FakeNetCtl();
    addTearDown(() => VideoCtls.networkFactory = old);
    var now = gapNow();
    final src = _MeterFake();
    await tester.pumpWidget(_app(CctvPlaybackScreen(cameraId: 7, source: src, clock: () => now)));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('gcv-pb-hour-10')));
    await tester.pumpAndSettle();
    expect(src.meter, isEmpty);
    now = now.add(const Duration(seconds: 90));
    await tester.tap(find.byKey(const ValueKey('gcv-pb-day-1'))); // closes the player
    await tester.pumpAndSettle();
    expect(src.meter, ['end:vs1:90']);
  });

  testWidgets("the monthly data limit is said in the server's words, with the plan button",
      (tester) async {
    _phone(tester);
    final src = GapFakePlayback(
        // the real server's shape: the reason is in "error" (no "reason" key)
        fail: ApiException("This month's camera data is used up.", 402, null, null,
            {'error': 'relay_cap', 'detail': "This month's camera data is used up."}));
    await tester.pumpWidget(_app(CctvPlaybackScreen(cameraId: 7, source: src, clock: gapNow)));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('gcv-pb-hour-10')));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('gcv-pb-problem-cap')), findsOneWidget);
    expect(find.text("This month's camera data is used up."), findsOneWidget);
    expect(
        find.descendant(
            of: find.byKey(const ValueKey('gcv-pb-problem-cap')), matching: find.byType(FilledButton)),
        findsOneWidget);
  });
}

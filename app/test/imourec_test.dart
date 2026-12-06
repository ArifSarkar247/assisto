// imou-rt (owner 6 Dec): "Past clips" plays the camera's own SD recordings
// (Imou cloud HLS) — list by time, play, honest states (none / offline /
// relink / error / no playable link), a fresh link when the old one expired,
// sizes shown before play (2G), bn digits, 200 % text, dark, TalkBack labels.
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/cctvconnect/recordings_screen.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/messaging/media/video_ctl.dart';
import 'package:assisto/screens/watchman/cctv_clips_screen.dart';
import 'package:assisto/theme.dart';

import 'cctvguard_fakes.dart';
import 'imourec_fakes.dart';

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

void _tall(WidgetTester tester) {
  tester.view.physicalSize = const Size(1080, 2400);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
}

void main() {
  late VideoNetFactory saved;
  setUp(() => saved = VideoCtls.networkFactory);
  tearDown(() => VideoCtls.networkFactory = saved);

  testWidgets('list by time (newest first), sizes before play, then it plays', (tester) async {
    _tall(tester);
    final src = FakeRecordings();
    VideoCtls.networkFactory = (_) async => FakeNetCtl();
    await tester.pumpWidget(_app(CctvRecordingsScreen(cameraId: 7, cameraName: 'Gate', source: src)));
    await tester.pumpAndSettle();
    expect(find.text('10:00 – 10:45'), findsOneWidget);
    expect(find.text('09:00 – 09:30'), findsOneWidget);
    expect(find.text('45 min · about 169 MB if you watch it all'), findsOneWidget);
    final first = tester.getTopLeft(find.text('10:00 – 10:45')).dy;
    expect(first, lessThan(tester.getTopLeft(find.text('09:00 – 09:30')).dy));
    await tester.tap(find.text('10:00 – 10:45'));
    await tester.pumpAndSettle();
    expect(src.calls.where((c) => c.startsWith('play:7:')), hasLength(1));
    expect(find.byKey(const ValueKey('irc-play-pause')), findsOneWidget);
    expect(find.byTooltip('Pause'), findsOneWidget);
  });

  testWidgets('another day asks the server for that day', (tester) async {
    _tall(tester);
    final src = FakeRecordings();
    await tester.pumpWidget(_app(CctvRecordingsScreen(cameraId: 7, source: src)));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('irc-day-1')));
    await tester.pumpAndSettle();
    expect(src.calls.last, 'list:7:${ircDhakaDay(1)}');
  });

  for (final s in ['none', 'offline', 'relink', 'unsupported']) {
    testWidgets('honest state: $s', (tester) async {
      _tall(tester);
      await tester.pumpWidget(
          _app(CctvRecordingsScreen(cameraId: 7, source: FakeRecordings(state: s)), lang: 'bn'));
      await tester.pumpAndSettle();
      expect(find.byKey(ValueKey('irc-$s')), findsOneWidget);
    });
  }

  testWidgets('a failed list offers retry', (tester) async {
    _tall(tester);
    final src = FakeRecordings(failList: true);
    await tester.pumpWidget(_app(CctvRecordingsScreen(cameraId: 7, source: src)));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('irc-error')), findsOneWidget);
    src.failList = false;
    await tester.tap(find.descendant(
        of: find.byKey(const ValueKey('irc-error')),
        matching: find.byKey(const ValueKey('cv-empty-primary'))));
    await tester.pumpAndSettle();
    expect(find.text('10:00 – 10:45'), findsOneWidget);
  });

  testWidgets('no playable link -> says so honestly', (tester) async {
    _tall(tester);
    final src = FakeRecordings(proto: 'sdk_only');
    await tester.pumpWidget(_app(CctvRecordingPlayerScreen(
        source: src, cameraId: 7, start: FakeRecordings.t0, end: FakeRecordings.t0 + 600)));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('irc-sdk-only')), findsOneWidget);
  });

  testWidgets('an expired link is fetched again once, then plays', (tester) async {
    _tall(tester);
    final src = FakeRecordings(expiresS: 0); // already expired when it fails
    var n = 0;
    VideoCtls.networkFactory = (_) async => FakeNetCtl(fail: n++ == 0 ? 'expired' : '');
    await tester.pumpWidget(_app(CctvRecordingPlayerScreen(
        source: src, cameraId: 7, start: FakeRecordings.t0, end: FakeRecordings.t0 + 600)));
    await tester.pumpAndSettle();
    expect(src.calls.where((c) => c.startsWith('play:')), hasLength(2));
    expect(find.byKey(const ValueKey('irc-play-pause')), findsOneWidget);
  });

  testWidgets('a broken player with a fresh link -> try again', (tester) async {
    _tall(tester);
    final src = FakeRecordings();
    VideoCtls.networkFactory = (_) async => FakeNetCtl(fail: 'codec');
    await tester.pumpWidget(_app(CctvRecordingPlayerScreen(
        source: src, cameraId: 7, start: FakeRecordings.t0, end: FakeRecordings.t0 + 600)));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('irc-play-error')), findsOneWidget);
    expect(src.calls.where((c) => c.startsWith('play:')), hasLength(1));
  });

  testWidgets('Bangla digits, 200 % text, dark: no overflow', (tester) async {
    _tall(tester);
    await tester.pumpWidget(_app(CctvRecordingsScreen(cameraId: 7, source: FakeRecordings()),
        lang: 'bn', scale: 2.0, dark: true));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    expect(find.text('১০:০০ – ১০:৪৫'), findsOneWidget);
    expect(find.textContaining('10:00'), findsNothing);
  });

  testWidgets('Past clips shows the SD-recordings entry for Imou cameras', (tester) async {
    _tall(tester);
    final rec = FakeRecordings();
    await tester.pumpWidget(_app(CctvClipsScreen(
        siteId: 1, owner: true, source: FakeClipsWithSd(), recordings: rec)));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('irc-entry-7')), findsOneWidget);
    await tester.tap(find.byKey(const ValueKey('irc-entry-7')));
    await tester.pumpAndSettle();
    expect(find.byType(CctvRecordingsScreen), findsOneWidget);
    expect(rec.calls.first, startsWith('list:7:'));
  });

  test('size estimate and Dhaka day', () {
    expect(ircMb(30, 512), 113);
    expect(ircMb(0, 512), 1);
    expect(ircDhakaDay(0, now: DateTime.utc(2026, 12, 1, 20, 0)), '2026-12-02'); // 02:00 Dhaka
  });
}

// merge-03-06 (owner yes 24 Dec, owner_inbox/003): the approved pages and the
// owner's conditions, proven on the app side.
//
// 03 CCTV direct (Hikvision / Dahua, no cloud account):
//   * the found list, the "no cloud account" line and the HONEST gateway-phone
//     line on the scan page;
//   * the CURRENT prices come from the server's watchman limits (plan cameras
//     + extra camera credits per period) — never typed in the app;
//   * the DVR password never reaches the server (bodies carry host / channel /
//     user name only) and is kept in the phone's vault; the server's 402
//     camera limit is shown in its own words and nothing is added twice;
//   * the result page says what really works (alerts, playback not ready yet,
//     outside needs a gateway phone).
// 06 digital legacy:
//   * default 60 days, 30 / 60 / 90 picker, the ladder days from the server;
//   * SMS / call steps: the honest "skipped" line when the SMS gateway is not
//     set, or when the cost is not covered; the normal line only when on;
//   * Save sends exactly 2 trusted people + the nominees; "I'm here" stops;
//   * the nominee page: only the chosen parts open, view only, the rest locked.
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/cctvdirect/direct_engine.dart';
import 'package:assisto/cctvdirect/direct_screens.dart';
import 'package:assisto/cctvdirect/direct_vault.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/legacy/legacy_screens.dart';
import 'package:assisto/theme.dart';

import 'm0306_fakes.dart';

Widget _app(Widget home, {String lang = 'en', bool dark = false, double scale = 1.0}) => MaterialApp(
      key: UniqueKey(),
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
        data: MediaQuery.of(ctx).copyWith(textScaler: TextScaler.linear(scale)),
        child: child!,
      ),
      home: home,
    );

/// Scroll the page's list until [f] is built and on screen (the list is
/// lazy: rows far below the first screen are not built yet).
Future<void> _see(WidgetTester tester, Finder f, {double by = 150}) async {
  await tester.scrollUntilVisible(f, by, scrollable: find.byType(Scrollable).first);
  await tester.pumpAndSettle();
}

Future<AppLocalizations> _t(String lang) => AppLocalizations.delegate.load(Locale(lang));

void _phone(WidgetTester tester) {
  tester.view.physicalSize = const Size(1080, 2400);
  tester.view.devicePixelRatio = 3.0;
  addTearDown(tester.view.reset);
}

DirectDeps _deps({DirectConnectFn? connect, MemBox? box, List<int>? opened}) => DirectDeps(
      scan: fakeScan,
      vault: DirectVault(box: box ?? MemBox()),
      localIps: () async => ['192.168.0.12'],
      connect: connect ?? (h, u, p, b) async => FakeDirectSession(pictures: true),
      openGrid: (ctx, cams) => opened?.add(cams.length),
    );

void main() {
  group('03 CCTV direct', () {
    testWidgets('scan: found recorders, no-cloud line and the honest gateway-phone line', (tester) async {
      _phone(tester);
      final t = await _t('en');
      await tester.pumpWidget(_app(DirectScanScreen(
          source: RecordingWatchman(), site: fakeSite(), limits: watchLimits, deps: _deps())));
      await tester.pumpAndSettle();
      expect(find.text(t.cdrFound('3')), findsOneWidget);
      expect(find.text('Hikvision DVR'), findsOneWidget);
      expect(find.text('Dahua NVR'), findsOneWidget);
      expect(find.text(t.cdrUnknownCamera), findsOneWidget);
      expect(find.text(t.cdrNoCloud), findsOneWidget);
      await _see(tester, find.text(t.cdrGatewayLine));
      expect(find.text(t.cdrGatewayLine), findsOneWidget);
      await _see(tester, find.text('Hikvision DVR'), by: -150);
      await tester.tap(find.text('Hikvision DVR'));
      await tester.pumpAndSettle();
      expect(find.text(t.cdrPassLocal), findsOneWidget);
      expect(find.byKey(const ValueKey('cdr-connect')), findsOneWidget);
    });

    testWidgets('type the IP refuses a public / malformed address', (tester) async {
      _phone(tester);
      final t = await _t('en');
      await tester.pumpWidget(_app(DirectScanScreen(
          source: RecordingWatchman(), site: fakeSite(), limits: watchLimits, deps: _deps())));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('cdr-type-ip')));
      await tester.pumpAndSettle();
      await tester.enterText(find.byKey(const ValueKey('cdr-ip')), '8.8.8.8');
      await tester.tap(find.byKey(const ValueKey('cdr-ip-next')));
      await tester.pumpAndSettle();
      expect(find.text(t.cdrIpBad), findsOneWidget);
      await tester.enterText(find.byKey(const ValueKey('cdr-ip')), '192.168.0.64');
      await tester.tap(find.byKey(const ValueKey('cdr-ip-next')));
      await tester.pumpAndSettle();
      expect(find.byKey(const ValueKey('cdr-connect')), findsOneWidget);
    });

    for (final lim in [
      watchLimits,
      {'included_cameras': 2, 'credits_per_extra_camera': 45, 'period_days': 30},
    ]) {
      testWidgets('current prices come from the server limits (plan cameras + extra credits per period) $lim',
          (tester) async {
        _phone(tester);
        final t = await _t('en');
        await tester.pumpWidget(_app(DirectChannelsScreen(
            source: RecordingWatchman(),
            site: fakeSite(),
            limits: lim,
            host: '192.168.0.64',
            brand: 'hikvision',
            deps: _deps(),
            initialSession: FakeDirectSession(),
            initialChannels: sixChannels('en'))));
        await tester.pumpAndSettle();
        final inc = '${lim['included_cameras']}';
        final cost = find.text(t.cdrCostLine(inc, '${lim['credits_per_extra_camera']}', '${lim['period_days']}'));
        await _see(tester, cost);
        expect(cost, findsOneWidget);
        // the plan's included cameras are picked first (online ones only)
        expect(find.text(t.cdrWhich(inc)), findsOneWidget);
        expect(find.text(t.cdrAddN(inc)), findsOneWidget);
        // the approved numbers: 4 cameras in the plan, 30 credits per 30 days
        expect(t.cdrCostLine('4', '30', '30'),
            'Your plan includes 4 cameras. Each extra one costs 30 credits per 30 days.');
      });
    }

    testWidgets('add: password stays on the phone, server gets host/channel/user only, result is honest',
        (tester) async {
      _phone(tester);
      final t = await _t('en');
      final w = RecordingWatchman();
      final box = MemBox();
      final s = FakeDirectSession(pictures: true);
      final opened = <int>[];
      await tester.pumpWidget(_app(DirectChannelsScreen(
          source: w,
          site: fakeSite(),
          limits: watchLimits,
          host: '192.168.0.64',
          brand: 'hikvision',
          deps: _deps(connect: (h, u, p, b) async {
            expect(p, 'S3cret-DVR!');
            return s;
          }, box: box, opened: opened))));
      await tester.pumpAndSettle();
      await tester.enterText(find.byKey(const ValueKey('cdr-pass')), 'S3cret-DVR!');
      await tester.tap(find.byKey(const ValueKey('cdr-connect')));
      await tester.pumpAndSettle();
      expect(find.text(t.cdrCh('6', t.cdrNoSignal)), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('cdr-add')));
      await tester.pumpAndSettle();
      expect(w.bodies, hasLength(4));
      for (final b in w.bodies) {
        expect(b.toString(), isNot(contains('S3cret-DVR!')));
        expect((b['source'] as Map).keys.toSet(), {'host', 'port', 'channel', 'stream', 'username'});
        expect(b['vendor'], 'hikvision');
      }
      expect([for (final b in w.bodies) (b['source'] as Map)['channel']], [1, 2, 3, 4]);
      // the password is in the phone's vault (secure storage), with the 4 channels
      expect(box.m[DirectVault.key], contains('S3cret-DVR!'));
      final saved = await DirectVault(box: box).all();
      expect(saved.single.chosen.map((c) => c.no), [1, 2, 3, 4]);
      // DVR alerts pointed at the first camera's hook; result page
      expect(s.alarmHooks.single.path, endsWith('/shop/hook/hikvision/tok1'));
      expect(find.text(t.cdrLiveN('4')), findsOneWidget);
      expect(find.text(t.cdrChkAlertsOn), findsOneWidget);
      expect(find.text(t.cdrChkPlaybackSub), findsOneWidget);
      expect(find.text(t.cdrChkOutsideNo), findsOneWidget);
      await _see(tester, find.byKey(const ValueKey('cdr-chk-outside')));
      await tester.tap(find.byKey(const ValueKey('cdr-chk-outside')));
      await tester.pumpAndSettle();
      expect(find.text(t.cdrOutsideHowBody), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('cdr-outside-close')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('cdr-open')));
      expect(opened, [4]);
    });

    testWidgets('the server camera limit (402) is shown in its words; added ones kept, none twice',
        (tester) async {
      _phone(tester);
      final w = RecordingWatchman(capAfter: 2);
      final box = MemBox();
      await tester.pumpWidget(_app(DirectChannelsScreen(
          source: w,
          site: fakeSite(),
          limits: watchLimits,
          host: '192.168.0.64',
          brand: 'hikvision',
          deps: _deps(box: box),
          initialSession: FakeDirectSession(),
          initialChannels: sixChannels('en'))));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('cdr-add')));
      await tester.pumpAndSettle();
      expect(find.textContaining('an extra camera needs 30 credits'), findsOneWidget);
      expect(w.bodies, hasLength(2));
      expect((await DirectVault(box: box).all()).single.chosen.map((c) => c.no), [1, 2]);
      // the two added channels left the grid; adding again never repeats them
      expect(find.byKey(const ValueKey('cdr-ch-1')), findsNothing);
      await _see(tester, find.byKey(const ValueKey('cdr-ch-3')));
      expect(find.byKey(const ValueKey('cdr-ch-3')), findsOneWidget);
    });

    testWidgets('wrong DVR password: honest text with the tries left', (tester) async {
      _phone(tester);
      final t = await _t('en');
      await tester.pumpWidget(_app(DirectChannelsScreen(
          source: RecordingWatchman(),
          site: fakeSite(),
          limits: watchLimits,
          host: '192.168.0.64',
          brand: 'hikvision',
          deps: _deps(connect: (h, u, p, b) async =>
              throw const DirectFailure(DirectError.wrongPassword, attemptsLeft: 3)))));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('cdr-connect')));
      await tester.pumpAndSettle();
      expect(find.text(t.cdrErrWrongPassLeft('3')), findsOneWidget);
    });

    for (final lang in ['bn', 'en']) {
      for (final (name, page) in <(String, Widget Function())>[
        ('scan', () => DirectScanScreen(source: RecordingWatchman(), site: fakeSite(), limits: watchLimits, deps: _deps())),
        ('channels', () => DirectChannelsScreen(
            source: RecordingWatchman(),
            site: fakeSite(),
            limits: watchLimits,
            host: '192.168.0.64',
            brand: 'hikvision',
            deps: _deps(),
            initialSession: FakeDirectSession(),
            initialChannels: sixChannels(lang))),
      ]) {
        testWidgets('bn + dark + 200 % text: the three pages never overflow: $name $lang', (tester) async {
          _phone(tester);
          await tester.pumpWidget(_app(page(), lang: lang, dark: true, scale: 2.0));
          await tester.pumpAndSettle();
          expect(tester.takeException(), isNull);
        });
      }
    }
  });

  group('06 digital legacy', () {
    testWidgets('default 60 days, 30/60/90, ladder days from the server waits', (tester) async {
      _phone(tester);
      final t = await _t('en');
      await tester.pumpWidget(_app(LegacyRuleScreen(source: FakeLegacy())));
      await tester.pumpAndSettle();
      for (final w in [30, 60, 90]) {
        expect(find.byKey(ValueKey('lgc-window-$w')), findsOneWidget);
      }
      final chip = tester.widget<ChoiceChip>(
          find.descendant(of: find.byKey(const ValueKey('lgc-window-60')), matching: find.byType(ChoiceChip)));
      expect(chip.selected, isTrue);
      for (final d in ['60', '63', '66']) {
        expect(find.text(t.lgcDay(d)), findsWidgets);
      }
      await tester.tap(find.byKey(const ValueKey('lgc-window-90')));
      await tester.pumpAndSettle();
      for (final d in ['90', '93', '96']) {
        expect(find.text(t.lgcDay(d)), findsWidgets);
      }
      await _see(tester, find.text(t.lgcTwoNames('Rina', 'Uncle')));
      expect(find.text(t.lgcTwoNames('Rina', 'Uncle')), findsOneWidget);
      await _see(tester, find.text(t.lgcNeverSilent));
      expect(find.text(t.lgcNeverSilent), findsOneWidget);
    });

    for (final why in ['sms_gateway_not_set', 'cost_not_covered', '']) {
      testWidgets('SMS/call step: honest skipped line unless the gateway is set AND the cost covered ($why)',
          (tester) async {
        _phone(tester);
        final t = await _t('en');
        final text = switch (why) {
          'sms_gateway_not_set' => t.lgcStepSmsOffGateway,
          'cost_not_covered' => t.lgcStepSmsOffCost,
          _ => t.lgcStepSmsOnly, // SMS on; no voice-call gateway exists yet
        };
        await tester.pumpWidget(_app(LegacyRuleScreen(source: FakeLegacy(smsWhy: why))));
        await tester.pumpAndSettle();
        expect(tester.widget<Text>(find.byKey(const ValueKey('lgc-step-1'))).data, text);
        // the free steps are always listed as they are
        expect(find.text(t.lgcStepPush), findsOneWidget);
      });
    }

    testWidgets('save: window + nominees + exactly 2 trusted people; fewer is refused before sending',
        (tester) async {
      _phone(tester);
      final t = await _t('en');
      final f = FakeLegacy(trusted: const []);
      await tester.pumpWidget(_app(LegacyRuleScreen(source: f)));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('lgc-save')));
      await tester.pumpAndSettle();
      expect(find.text(t.lgcErrTwo), findsOneWidget);
      expect(f.saves, isEmpty);
      await _see(tester, find.byKey(const ValueKey('lgc-choose')));
      await tester.tap(find.byKey(const ValueKey('lgc-choose')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('lgc-person-21')));
      await tester.tap(find.byKey(const ValueKey('lgc-person-22')));
      await tester.tap(find.byKey(const ValueKey('lgc-person-23'))); // a third is not taken
      await tester.pump();
      await tester.tap(find.byKey(const ValueKey('lgc-pick-done')));
      await tester.pumpAndSettle();
      await _see(tester, find.byKey(const ValueKey('lgc-window-30')), by: -150);
      await tester.tap(find.byKey(const ValueKey('lgc-window-30')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('lgc-save')));
      await tester.pumpAndSettle();
      expect(f.saves.single, {
        'enabled': true,
        'window_days': 30,
        'nominee_ids': [5],
        'trusted_user_ids': [21, 22],
      });
      expect(find.text(t.lgcSaved), findsOneWidget);
    });

    testWidgets("running ladder: one tap on I'm here stops it", (tester) async {
      _phone(tester);
      final t = await _t('en');
      final f = FakeLegacy(state: 'sms_call');
      await tester.pumpWidget(_app(LegacyRuleScreen(source: f)));
      await tester.pumpAndSettle();
      expect(find.text(t.lgcRunningTitle), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('lgc-im-here')));
      await tester.pumpAndSettle();
      expect(f.imHeres, 1);
      expect(find.text(t.lgcRunningTitle), findsNothing);
      expect(find.text(t.lgcStopped), findsOneWidget);
    });

    testWidgets('nominee page: only the chosen parts open, view only; the rest locked', (tester) async {
      _phone(tester);
      final t = await _t('en');
      final f = FakeLegacy();
      await tester.pumpWidget(_app(LegacySharedScreen(source: f)));
      await tester.pumpAndSettle();
      expect(find.text(t.lgcSharedTitle('Abdul Karim')), findsOneWidget);
      expect(find.text(t.lgcOpenedOn('18 December', '7', '2')), findsOneWidget);
      for (final k in ['emergency', 'accounts', 'wishes']) {
        expect(find.byKey(ValueKey('lgc-open-$k')), findsOneWidget);
      }
      for (final k in ['documents', 'insurance']) {
        expect(find.byKey(ValueKey('lgc-open-$k')), findsNothing);
      }
      for (final x in [t.lgcPasswords, t.lgcChats, t.lgcViewOnly]) {
        await _see(tester, find.text(x));
        expect(find.text(x), findsOneWidget);
      }
      await _see(tester, find.byKey(const ValueKey('lgc-open-emergency')), by: -150);
      await tester.tap(find.byKey(const ValueKey('lgc-open-emergency')));
      await tester.pumpAndSettle();
      expect(f.views, ['emergency']);
      expect(find.byWidgetPredicate((w) => w is SelectableText && w.data == 'B+'), findsOneWidget);
      expect(find.byType(TextField), findsNothing); // nothing can be changed
    });

    for (final lang in ['bn', 'en']) {
      for (final (name, page) in <(String, Widget Function())>[
        ('rule', () => LegacyRuleScreen(source: FakeLegacy(lang: lang, state: 'trusted'))),
        ('grant', () => LegacyGrantScreen(source: FakeLegacy(lang: lang), grant: fakeGrant(lang))),
      ]) {
        testWidgets('bn + dark + 200 % text: both pages never overflow: $name $lang', (tester) async {
          _phone(tester);
          await tester.pumpWidget(_app(page(), lang: lang, dark: true, scale: 2.0));
          await tester.pumpAndSettle();
          expect(tester.takeException(), isNull);
        });
      }
    }
  });
}

// ps-suggest (mockup 82; owner yes with conditions inbox 031): one test per
// owner condition — off everywhere (a preview never enables it), default
// off, consent page before the system permission, per-app choice, phone-only
// processing with the message text never kept, saved only after "Yes, add".
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/feature_flags.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/ps/ps_suggest_screens.dart';
import 'package:assisto/ps/ps_suggest_service.dart';
import 'package:assisto/theme.dart';

class _Bridge implements PsSuggestBridgeApi {
  final configs = <Map<String, dynamic>>[];
  int accessOpened = 0;
  @override
  Future<void> configure({required bool on, required String consent, required List<String> apps}) async =>
      configs.add({'on': on, 'consent': consent, 'apps': apps});
  @override
  Future<void> openAccessSettings() async => accessOpened++;
  @override
  void onNotification(Future<void> Function(Map<String, dynamic> n) handler) {}
}

Widget _app(Widget home, {String lang = 'en'}) => MaterialApp(
      locale: Locale(lang),
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      theme: AssistoTheme.light,
      home: home,
    );

const _msg = {
  'package': 'com.whatsapp',
  'sender': 'Rashed',
  'text': 'meeting tomorrow 3pm, also please bring the signed contract papers and the cheque book',
};

void main() {
  late _Bridge bridge;
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    bridge = _Bridge();
    PsSuggestChannel.instance = bridge;
    PsSuggestService.resetForTest();
    FeatureFlags.instance.debugOverride = {'ps_notif_suggest': true};
  });
  tearDown(() => FeatureFlags.instance.resetForTest());

  test('a PREVIEW (owner / tester) never enables it — only a real server ON', () {
    FeatureFlags.instance.debugOverride = null;
    FeatureFlags.instance.applyForTest({
      'features': {'ps_notif_suggest': true, 'daily_info': true},
      'preview': ['ps_notif_suggest'],
    });
    expect(FeatureFlags.instance.isOn('ps_notif_suggest'), isTrue);
    expect(PsSuggestService.allowed(), isFalse);
    FeatureFlags.instance.applyForTest({
      'features': {'ps_notif_suggest': true, 'daily_info': true},
      'preview': <String>[],
    });
    expect(PsSuggestService.allowed(), isTrue);
  });

  test('switch is off by default in the shipped registry', () {
    FeatureFlags.instance.resetForTest();
    expect(PsSuggestService.allowed(), isFalse);
  });

  test('no consent / no app picked: nothing is read, listener stays off', () async {
    expect(await PsSuggestService.handle(_msg, now: DateTime(2026, 12, 26, 10)), isNull);
    await PsSuggestService.sync();
    expect(bridge.configs.last['on'], isFalse);
  });

  test('switch off: a consented phone is turned off and nothing is read', () async {
    SharedPreferences.setMockInitialValues({
      PsSuggestPrefs.consent: '2026-12-26T04:00:00Z',
      PsSuggestPrefs.apps: ['whatsapp'],
    });
    FeatureFlags.instance.debugOverride = {'ps_notif_suggest': false};
    await PsSuggestService.sync();
    expect(bridge.configs.last, {'on': false, 'consent': '', 'apps': <String>[]});
    expect(await PsSuggestService.handle(_msg, now: DateTime(2026, 12, 26, 10)), isNull);
  });

  test('consented + app picked: one proposal, text never carried beyond a 40-char title', () async {
    SharedPreferences.setMockInitialValues({
      PsSuggestPrefs.consent: '2026-12-26T04:00:00Z',
      PsSuggestPrefs.apps: ['whatsapp'],
    });
    final shown = <String>[];
    PsSuggestService.show = (p, sender) async => shown.add(p.toPayload());
    final p = await PsSuggestService.handle(_msg, now: DateTime(2026, 12, 26, 10));
    expect(p, isNotNull);
    expect(p!.when, DateTime(2026, 12, 27, 15));
    expect(p.title.length, lessThanOrEqualTo(PsProposal.titleMax));
    expect(shown.single.contains('cheque book'), isFalse); // the rest of the message is not kept
    expect(PsProposal.fromPayload(shown.single)!.when, p.when);
    await PsSuggestService.sync();
    expect(bridge.configs.last['on'], isTrue);
    expect(bridge.configs.last['apps'], ['whatsapp']);
  });

  test('an app the user did not pick is never read', () async {
    SharedPreferences.setMockInitialValues({
      PsSuggestPrefs.consent: '2026-12-26T04:00:00Z',
      PsSuggestPrefs.apps: ['messenger'],
    });
    expect(await PsSuggestService.handle(_msg, now: DateTime(2026, 12, 26, 10)), isNull);
  });

  test('OTP / money / SOS text gives no proposal', () async {
    SharedPreferences.setMockInitialValues({
      PsSuggestPrefs.consent: '2026-12-26T04:00:00Z',
      PsSuggestPrefs.apps: ['whatsapp'],
    });
    for (final t in ['Your OTP is 4821 before 5pm tomorrow', 'send 500 taka tomorrow', 'SOS tomorrow']) {
      expect(await PsSuggestService.handle({..._msg, 'text': t}, now: DateTime(2026, 12, 26, 10)), isNull,
          reason: t);
    }
  });

  testWidgets('consent page comes BEFORE the system permission button', (tester) async {
    await tester.pumpWidget(_app(const PsSuggestSettingsScreen()));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('psg-consent')), findsOneWidget);
    expect(find.byKey(const ValueKey('psg-access')), findsNothing);
    expect(bridge.accessOpened, 0);
    await tester.tap(find.byKey(const ValueKey('psg-agree')));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('psg-apps')), findsOneWidget);
    // still no permission button until an app is picked
    expect(find.byKey(const ValueKey('psg-access')), findsNothing);
    await tester.tap(find.byKey(const ValueKey('psg-app-whatsapp')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('psg-access')));
    expect(bridge.accessOpened, 1);
    expect(bridge.configs.last['apps'], ['whatsapp']);
  });

  testWidgets('turn off removes consent and apps and tells the listener', (tester) async {
    SharedPreferences.setMockInitialValues({
      PsSuggestPrefs.consent: '2026-12-26T04:00:00Z',
      PsSuggestPrefs.apps: ['whatsapp'],
    });
    await tester.binding.setSurfaceSize(const Size(400, 1600)); // the whole list is built
    addTearDown(() => tester.binding.setSurfaceSize(null));
    await tester.pumpWidget(_app(const PsSuggestSettingsScreen()));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.byKey(const ValueKey('psg-off')));
    await tester.tap(find.byKey(const ValueKey('psg-off')));
    await tester.pumpAndSettle();
    final s = await PsSuggestService.load();
    expect(s.consent, '');
    expect(s.apps, isEmpty);
    expect(bridge.configs.last['on'], isFalse);
  });

  testWidgets('confirm: saved only after "Yes, add"', (tester) async {
    final saved = <PsProposal>[];
    final p = PsProposal(kind: 'meeting', when: DateTime(2026, 12, 27, 15), dateOnly: false, title: 'office meeting');
    Future<void> open(WidgetTester t) async {
      await t.pumpWidget(_app(Builder(
          builder: (ctx) => Scaffold(
                body: Center(
                  child: TextButton(
                    onPressed: () => showModalBottomSheet(
                        context: ctx, builder: (_) => PsSuggestConfirmSheet(proposal: p, onSave: (x) async => saved.add(x))),
                    child: const Text('open'),
                  ),
                ),
              ))));
      await t.tap(find.text('open'));
      await t.pumpAndSettle();
    }

    await open(tester);
    await tester.tap(find.byKey(const ValueKey('psg-no')));
    await tester.pumpAndSettle();
    expect(saved, isEmpty);
    await open(tester);
    await tester.tap(find.byKey(const ValueKey('psg-yes')));
    await tester.pumpAndSettle();
    expect(saved.single.title, 'office meeting');
  });
}

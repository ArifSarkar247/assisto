// tracker-wizard (owner-approved mockup 29, inbox 013): the 7 steps of the
// self-serve "Add a tracker" wizard, driven tap by tap against a fake API
// and a FAKE SMS launcher (nothing is ever sent; the fake only records the
// `sms:` links the buttons would open):
//   1 supported trackers   2 what you need   3 tracker ID checked as you type
//   4 SIM operator -> APN shown, number -> operator hint   5 one SMS button
//   per command, APN + server address shown   6 real wait (pending ->
//   paired + first fix)   7 connected, setup minutes from the server.
// Plus: pair-window expiry + retry, a refused bind, the help screen (chat
// question already written), Bangla digits + dark step 5, the DNS name for
// a domain model, and "Another model" handing back to the pair-by-ID sheet.
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/api.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/models.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/vehicle/tracker_wizard.dart';
import 'package:assisto/vehicle/tracker_wizard_logic.dart';

import 'tracker_wizard_fakes.dart';

AppState _state(ApiClient api, String lang) {
  final s = AppState();
  s.api = api;
  s.user = AppUser(id: 1, name: 'A', phone: '01712345678', email: '', autonomyLevel: 2, language: lang);
  s.locale = Locale(lang);
  s.loading = false;
  return s;
}

Widget _app(Widget home, ApiClient api, {String lang = 'en', bool dark = false}) =>
    ChangeNotifierProvider<AppState>.value(
      value: _state(api, lang),
      child: MaterialApp(
        locale: Locale(lang),
        theme: dark ? AssistoTheme.dark : AssistoTheme.light,
        supportedLocales: AppLocalizations.supportedLocales,
        localizationsDelegates: const [
          AppLocalizations.delegate,
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        home: home,
      ),
    );

Future<void> _settle(WidgetTester tester, [int n = 12]) async {
  for (var i = 0; i < n; i++) {
    await tester.pump(const Duration(milliseconds: 60));
  }
}

Future<void> _tap(WidgetTester tester, Finder f) async {
  await tester.ensureVisible(f);
  await tester.pump();
  await tester.tap(f);
  await _settle(tester);
}

void _phone(WidgetTester tester, {double height = 2200}) {
  tester.view.physicalSize = Size(360 * 3, height * 3);
  tester.view.devicePixelRatio = 3.0;
  addTearDown(tester.view.reset);
}

late AppLocalizations en;
late AppLocalizations bn;

/// Drives steps 1-4 for [model] with [id] on a GP SIM.
Future<void> _toSms(
  WidgetTester tester,
  AppLocalizations tr, {
  String model = 'st906',
  String id = '9170012345',
  String sim = '01711222333',
}) async {
  await _tap(tester, find.byKey(ValueKey('tw-model-$model')));
  await _tap(tester, find.byKey(const ValueKey('tw-continue')));
  await tester.enterText(find.byKey(const ValueKey('tw-id-field')), id);
  await _settle(tester);
  await _tap(tester, find.byKey(const ValueKey('tw-continue')));
  await tester.enterText(find.byKey(const ValueKey('tw-sim-field')), sim);
  await _settle(tester);
  await _tap(tester, find.byKey(const ValueKey('tw-continue')));
  await _settle(tester, 20);
}

void main() {
  setUpAll(() async {
    en = await AppLocalizations.delegate.load(const Locale('en'));
    bn = await AppLocalizations.delegate.load(const Locale('bn'));
  });
  setUp(() => SharedPreferences.setMockInitialValues({}));

  testWidgets('all 7 steps: ST-906 on GP, from the list to "Tracker connected"', (tester) async {
    _phone(tester);
    final api = WizFakeApi();
    final opened = <Uri>[];
    await tester.pumpWidget(
      _app(
        TrackerWizardScreen(
          smsLauncher: (u) async {
            opened.add(u);
            return true;
          },
          pollEvery: const Duration(seconds: 2),
        ),
        api,
      ),
    );
    await _settle(tester);

    // 1 supported trackers
    expect(find.text(en.twStepOf('1', '7')), findsOneWidget);
    expect(find.text(en.twS1Hero), findsOneWidget);
    for (final m in kTwModels) {
      expect(find.byKey(ValueKey('tw-model-${m.id}')), findsOneWidget, reason: m.id);
    }
    expect(find.text('SinoTrack ST-906 4G'), findsOneWidget);
    expect(find.text(en.twStatusTesting), findsNWidgets(3));
    expect(find.text(en.twStatusComing), findsOneWidget); // iTag flag off by default
    await _tap(tester, find.byKey(const ValueKey('tw-model-st906')));

    // 2 what you need
    expect(find.text(en.twStepOf('2', '7')), findsOneWidget);
    expect(find.text(en.twNeedId10), findsOneWidget);
    await _tap(tester, find.byKey(const ValueKey('tw-continue')));

    // 3 tracker id — the 15-digit IMEI is caught, Continue stays off
    expect(find.text(en.twStepOf('3', '7')), findsOneWidget);
    await tester.enterText(find.byKey(const ValueKey('tw-id-field')), twLuhn('86123404000001'));
    await _settle(tester);
    expect(find.text(en.twIdIsImei), findsOneWidget);
    await _tap(tester, find.byKey(const ValueKey('tw-continue')));
    expect(find.text(en.twStepOf('3', '7')), findsOneWidget);
    await tester.enterText(find.byKey(const ValueKey('tw-id-field')), '91700');
    await _settle(tester);
    expect(find.text(en.twIdCount10('5')), findsOneWidget);
    await tester.enterText(find.byKey(const ValueKey('tw-id-field')), '9170012345');
    await _settle(tester);
    expect(find.byIcon(Icons.check_circle_rounded), findsOneWidget);
    await _tap(tester, find.byKey(const ValueKey('tw-continue')));

    // 4 SIM: the number picks GP; the APN that will be used is shown
    expect(find.text(en.twStepOf('4', '7')), findsOneWidget);
    for (final op in ['gp', 'robi', 'airtel', 'banglalink', 'teletalk']) {
      expect(find.byKey(ValueKey('tw-op-$op')), findsOneWidget, reason: op);
    }
    await tester.enterText(find.byKey(const ValueKey('tw-sim-field')), '01711222333');
    await _settle(tester);
    expect(find.text(en.twApnWillUse('gpinternet', 'Grameenphone')), findsOneWidget);
    await _tap(tester, find.byKey(const ValueKey('tw-op-banglalink')));
    expect(find.text(en.twApnWillUse('blweb', 'Banglalink')), findsOneWidget);
    expect(find.text(en.twSimMismatch('Grameenphone')), findsOneWidget);
    await _tap(tester, find.byKey(const ValueKey('tw-op-gp')));
    expect(find.text(en.twSimMismatch('Grameenphone')), findsNothing);
    expect(api.posted, isEmpty);
    await _tap(tester, find.byKey(const ValueKey('tw-continue')));
    await _settle(tester, 20);

    // bound to this account with the model's protocol; plan for GP
    expect(api.posted.single, containsPair('imei', '9170012345'));
    expect(api.posted.single, containsPair('protocol', 'h02'));
    expect(api.plans.single, contains('model=st906'));
    expect(api.plans.single, contains('operator=gp'));

    // 5 setup SMS: three buttons, APN + server address shown
    expect(find.text(en.twStepOf('5', '7')), findsOneWidget);
    expect(find.text('8030000 gpinternet'), findsOneWidget);
    expect(find.text('8040000 $twIp 5023'), findsOneWidget);
    expect(find.text('7100000'), findsOneWidget);
    expect(find.text(en.twApnUsed('gpinternet', 'Grameenphone')), findsOneWidget);
    expect(find.text(en.twServerIp(twIp)), findsOneWidget);
    expect(find.text(en.twSmsNever), findsOneWidget);
    for (var i = 0; i < 3; i++) {
      await _tap(tester, find.byKey(ValueKey('tw-sms-open-$i')));
    }
    expect(find.text(en.twSmsSent), findsNWidgets(3));
    expect(opened.map((u) => u.scheme).toSet(), {'sms'});
    expect(opened.map((u) => u.path).toSet(), {'01711222333'});
    expect(opened.map((u) => u.queryParameters['body']).toList(), [
      '8030000 gpinternet',
      '8040000 $twIp 5023',
      '7100000',
    ]);
    await _tap(tester, find.byKey(const ValueKey('tw-sms-done')));

    // 6 wait — a real timer and the checklist; still pending
    expect(find.text(en.twStepOf('6', '7')), findsOneWidget);
    expect(find.text(en.twWaitLine), findsOneWidget);
    expect(find.byKey(const ValueKey('tw-wait-timer')), findsOneWidget);
    expect(find.text(en.twChkOkSub('7100000')), findsOneWidget);
    await tester.pump(const Duration(seconds: 3));
    await _settle(tester);
    expect(find.text(en.twStepOf('6', '7')), findsOneWidget);
    // the tracker dials in: connected, no GPS yet
    api.state = 'paired';
    await tester.pump(const Duration(seconds: 2));
    await _settle(tester);
    expect(find.text(en.twWaitConnectedNoFix), findsOneWidget);
    // first fix -> step 7
    api.hasFix = true;
    await tester.pump(const Duration(seconds: 2));
    await _settle(tester, 20);

    // 7 connected
    expect(find.text(en.twStepOf('7', '7')), findsOneWidget);
    expect(find.text(en.twDoneTitle), findsOneWidget);
    expect(find.text(en.twDoneBody('6', 'ST-906 4G', 'GP')), findsOneWidget);
    expect(find.byKey(const ValueKey('tw-see-live')), findsOneWidget);
    expect(find.byKey(const ValueKey('tw-share')), findsOneWidget);
    expect(find.text(en.twNextGeofence), findsOneWidget);
    expect(opened.length, 3, reason: 'nothing else was opened, nothing sent');
    expect(tester.takeException(), isNull);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('domain model with the DNS switch on: the server SMS names gps.lifeassisto.com', (tester) async {
    _phone(tester);
    final api = WizFakeApi(dnsReady: true);
    await tester.pumpWidget(_app(TrackerWizardScreen(smsLauncher: (_) async => true), api));
    await _settle(tester);
    await _toSms(tester, en, model: 'gt06n', id: twLuhn('35933907700391'), sim: '01811222333');
    expect(api.posted.single['protocol'], 'gt06');
    expect(api.plans.single, contains('operator=robi')); // picked from the 018 number
    expect(find.text('SERVER,1,gps.lifeassisto.com,5023,0#'), findsOneWidget);
    expect(find.text(en.twServerDns('gps.lifeassisto.com')), findsOneWidget);
    expect(find.text(en.twApnUsed('internet', 'Robi')), findsOneWidget);
    expect(find.byKey(const ValueKey('tw-sms-open-3')), findsOneWidget); // 4 commands
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('a Concox IMEI with a wrong check digit is caught', (tester) async {
    _phone(tester);
    final api = WizFakeApi();
    await tester.pumpWidget(_app(const TrackerWizardScreen(), api));
    await _settle(tester);
    await _tap(tester, find.byKey(const ValueKey('tw-model-gt06n')));
    await _tap(tester, find.byKey(const ValueKey('tw-continue')));
    final good = twLuhn('35933907700391');
    final bad = '${good.substring(0, 14)}${(int.parse(good[14]) + 1) % 10}';
    await tester.enterText(find.byKey(const ValueKey('tw-id-field')), bad);
    await _settle(tester);
    expect(find.text(en.twIdBadCheck), findsOneWidget);
    await _tap(tester, find.byKey(const ValueKey('tw-continue')));
    expect(find.text(en.twStepOf('3', '7')), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('a refused bind (someone else\'s tracker) stays on step 4 with the reason', (tester) async {
    _phone(tester);
    final api = WizFakeApi()..refuse = 'imei_taken';
    await tester.pumpWidget(_app(const TrackerWizardScreen(), api));
    await _settle(tester);
    await _toSms(tester, en);
    expect(find.text(en.twStepOf('4', '7')), findsOneWidget);
    expect(find.text(en.vehErrImeiTaken), findsOneWidget);
    expect(api.plans, isEmpty);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('the pairing window runs out: honest message + Try again re-opens it', (tester) async {
    _phone(tester);
    final api = WizFakeApi();
    await tester.pumpWidget(
      _app(TrackerWizardScreen(smsLauncher: (_) async => true, pollEvery: const Duration(seconds: 2)), api),
    );
    await _settle(tester);
    await _toSms(tester, en);
    await _tap(tester, find.byKey(const ValueKey('tw-sms-done')));
    api.state = 'expired';
    await tester.pump(const Duration(seconds: 2));
    await _settle(tester);
    expect(find.text(en.twWaitExpired), findsOneWidget);
    await _tap(tester, find.byKey(const ValueKey('tw-retry')));
    await _settle(tester, 20);
    expect(api.posted.length, 2);
    expect(find.text(en.twWaitExpired), findsNothing);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('changed device password -> the plan is rebuilt with it', (tester) async {
    _phone(tester);
    final api = WizFakeApi();
    await tester.pumpWidget(_app(TrackerWizardScreen(smsLauncher: (_) async => true), api));
    await _settle(tester);
    await _toSms(tester, en);
    await _tap(tester, find.byKey(const ValueKey('tw-password')));
    expect(find.text(en.twPwDefault('0000')), findsOneWidget);
    await tester.enterText(find.byKey(const ValueKey('tw-pw-field')), '1234');
    await _tap(tester, find.text(en.twPwSave));
    await _settle(tester, 20);
    expect(api.plans.last, contains('password=1234'));
    expect(find.text('8031234 gpinternet'), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('no SMS app: the command is copied and nothing is marked sent', (tester) async {
    _phone(tester);
    final api = WizFakeApi();
    await tester.pumpWidget(_app(TrackerWizardScreen(smsLauncher: (_) async => false), api));
    await _settle(tester);
    await _toSms(tester, en);
    await _tap(tester, find.byKey(const ValueKey('tw-sms-open-0')));
    expect(find.text(en.twSmsNoApp), findsOneWidget);
    expect(find.text(en.twSmsSent), findsNothing);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('"Another model, or not sure" hands back to the pair-by-ID sheet', (tester) async {
    _phone(tester);
    final api = WizFakeApi();
    TwResult? got;
    await tester.pumpWidget(
      _app(
        Builder(
          builder: (ctx) => Scaffold(
            body: Center(
              child: TextButton(
                onPressed: () async => got = await Navigator.push<TwResult>(
                  ctx,
                  MaterialPageRoute(builder: (_) => const TrackerWizardScreen()),
                ),
                child: const Text('open'),
              ),
            ),
          ),
        ),
        api,
      ),
    );
    await _tap(tester, find.text('open'));
    await _settle(tester, 20);
    await _tap(tester, find.byKey(const ValueKey('tw-other-model')));
    await _settle(tester, 20);
    expect(got, TwResult.otherModel);
  });

  testWidgets('help: chat first with the question already written, then problems, then a person', (tester) async {
    _phone(tester);
    const help = TrackerHelpScreen(
      model: TwModel(
        id: 'st906',
        name: 'SinoTrack ST-906 4G',
        brand: 'sinotrack',
        protocol: 'h02',
        network: '4G',
        form: 'bike_car',
        status: 'testing',
        acceptsDomain: false,
        idKind: 'id_10',
      ),
      operator: 'gp',
      apn: 'gpinternet',
      server: twIp,
      state: 'pending',
    );
    await tester.pumpWidget(_app(help, WizFakeApi()));
    await _settle(tester);
    expect(find.text(en.twHelpAsk), findsOneWidget);
    expect(find.byKey(const ValueKey('tw-ask-chat')), findsOneWidget);
    expect(find.byKey(const ValueKey('tw-person')), findsOneWidget);
    final draft = help.chatDraft(en, en.twProbNoOk);
    for (final want in ['SinoTrack ST-906 4G', 'Grameenphone', 'gpinternet', twIp, 'pending', en.twProbNoOk]) {
      expect(draft, contains(want));
    }
    await _tap(tester, find.byKey(const ValueKey('tw-prob-password')));
    expect(find.text(en.twPwDefault('0000')), findsOneWidget);
    expect(find.byKey(const ValueKey('tw-prob-ask-password')), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  for (final dark in [false, true]) {
    testWidgets('Bangla ${dark ? 'dark' : 'light'}: steps 1-5 with Bangla digits, no overflow', (tester) async {
      _phone(tester);
      final api = WizFakeApi();
      await tester.pumpWidget(
        _app(
          TrackerWizardScreen(smsLauncher: (_) async => true),
          api,
          lang: 'bn',
          dark: dark,
        ),
      );
      await _settle(tester);
      expect(find.text(bn.twStepOf('১', '৭')), findsOneWidget);
      expect(find.text(bn.twS1Hero), findsOneWidget);
      await _toSms(tester, bn);
      expect(find.text(bn.twStepOf('৫', '৭')), findsOneWidget);
      expect(find.text(bn.twApnUsed('gpinternet', bn.twOpGp)), findsOneWidget);
      // the commands themselves stay in Latin digits (the tracker reads them)
      expect(find.text('8040000 $twIp 5023'), findsOneWidget);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
    });
  }

  // ------------------------------------------------------------ pure logic
  group('logic', () {
    final st = kTwModels.first, gt = kTwModels.firstWhere((m) => m.id == 'gt06n');
    test('id checks', () {
      expect(twCheckId(st, ''), TwIdCheck.empty);
      expect(twCheckId(st, '9170012345'), TwIdCheck.ok);
      expect(twCheckId(st, '917001234'), TwIdCheck.tooShort);
      expect(twCheckId(st, twLuhn('35933907700391')), TwIdCheck.imeiNotId);
      expect(twCheckId(gt, twLuhn('35933907700391')), TwIdCheck.ok);
      expect(twCheckId(gt, '9170012345'), TwIdCheck.tooShort);
    });
    test('id from a scanned code', () {
      expect(twIdFromScan(st, 'ID:9170012345 IMEI:${twLuhn('35933907700391')}'), '9170012345');
      expect(twIdFromScan(gt, 'ID:9170012345 IMEI:${twLuhn('35933907700391')}'), twLuhn('35933907700391'));
      expect(twIdFromScan(gt, 'hello'), isNull);
    });
    test('BD numbers and operator hints', () {
      expect(twNormalizeBdMobile('+880 1711-222333'), '01711222333');
      expect(twNormalizeBdMobile('01211222333'), isNull);
      expect(twOperatorFromNumber('01311222333'), 'gp');
      expect(twOperatorFromNumber('01811222333'), 'robi');
      expect(twOperatorFromNumber('01611222333'), 'airtel');
      expect(twOperatorFromNumber('01411222333'), 'banglalink');
      expect(twOperatorFromNumber('01511222333'), 'teletalk');
    });
    test('APN per operator (mirror of the server table)', () {
      expect(
        {for (final o in kTwOperators) o.$1: o.$2},
        {'gp': 'gpinternet', 'robi': 'internet', 'airtel': 'internet', 'banglalink': 'blweb', 'teletalk': 'wap'},
      );
    });
  });
}

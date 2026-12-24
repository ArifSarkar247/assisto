// tracker-wizard: review PNGs of the REAL wizard screens (not the mock), one
// per step in bn + en, step 5 also dark — the same set as the approved
// mockup 29 (owner_actions/mockups/29_tracker_*), so the lead can lay them
// side by side. Runs only with TW_SHOTS=1 (tracker-wizard-shots.yml);
// PNGs go to $ASSISTO_SHOT_DIR/tracker_wizard_real.
import 'dart:io';
import 'dart:ui' as ui;

import 'package:assisto/ds/ds.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/models.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/vehicle/tracker_wizard.dart';
import 'package:assisto/vehicle/tracker_wizard_logic.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

import 'screenshots_test.dart' show gallerySetUpAll;
import 'tracker_wizard_fakes.dart';

final _on = Platform.environment['TW_SHOTS'] == '1';
final _dir = '${Platform.environment['ASSISTO_SHOT_DIR'] ?? 'build/shots'}/tracker_wizard_real';

Future<void> _png(WidgetTester tester, GlobalKey key, String name) async {
  final boundary = key.currentContext!.findRenderObject() as RenderRepaintBoundary;
  final image = await tester.runAsync(() => boundary.toImage(pixelRatio: 2.0)) as ui.Image;
  final bytes = await tester.runAsync(() => image.toByteData(format: ui.ImageByteFormat.png));
  Directory(_dir).createSync(recursive: true);
  File('$_dir/$name.png').writeAsBytesSync(bytes!.buffer.asUint8List());
  image.dispose();
}

Future<void> _settle(WidgetTester tester, [int n = 14]) async {
  for (var i = 0; i < n; i++) {
    await tester.pump(const Duration(milliseconds: 60));
  }
}

Future<void> _tap(WidgetTester tester, String key) async {
  final f = find.byKey(ValueKey(key));
  await tester.ensureVisible(f);
  await tester.pump();
  await tester.tap(f);
  await _settle(tester);
}

void main() {
  if (!_on) {
    test('tracker wizard review shots (TW_SHOTS=1 only)', () {}, skip: true);
    return;
  }
  setUpAll(() async => gallerySetUpAll());
  for (final lang in ['bn', 'en']) {
    for (final b in [Brightness.light, Brightness.dark]) {
      testWidgets('real wizard shots $lang ${b.name}', (tester) async {
        DsPerf.debugLite = false;
        addTearDown(() => DsPerf.debugLite = null);
        debugDisableShadows = false;
        addTearDown(() => debugDisableShadows = true);
        await tester.binding.setSurfaceSize(const Size(360, 800));
        addTearDown(() => tester.binding.setSurfaceSize(null));
        final api = WizFakeApi();
        final app = AppState()
          ..api = api
          ..user = AppUser(id: 1, name: 'A', phone: '01712345678', email: '', autonomyLevel: 2, language: lang)
          ..locale = Locale(lang)
          ..loading = false;
        final key = GlobalKey();
        await tester.pumpWidget(
          ChangeNotifierProvider<AppState>.value(
            value: app,
            child: RepaintBoundary(
              key: key,
              child: MaterialApp(
                debugShowCheckedModeBanner: false,
                locale: Locale(lang),
                theme: AssistoTheme.light,
                darkTheme: AssistoTheme.dark,
                themeMode: b == Brightness.light ? ThemeMode.light : ThemeMode.dark,
                supportedLocales: AppLocalizations.supportedLocales,
                localizationsDelegates: const [
                  AppLocalizations.delegate,
                  GlobalMaterialLocalizations.delegate,
                  GlobalWidgetsLocalizations.delegate,
                  GlobalCupertinoLocalizations.delegate,
                ],
                home: TrackerWizardScreen(smsLauncher: (_) async => true, pollEvery: const Duration(seconds: 2)),
              ),
            ),
          ),
        );
        await _settle(tester);
        final sfx = '${lang}_${b.name}';
        Future<void> shot(String name) async {
          await _settle(tester, 4);
          expect(tester.takeException(), isNull, reason: name);
          await _png(tester, key, '${name}_$sfx');
        }

        await shot('tw1_devices');
        await _tap(tester, 'tw-model-st906');
        await shot('tw2_pick');
        await _tap(tester, 'tw-continue');
        await tester.enterText(find.byKey(const ValueKey('tw-id-field')), '9170012345');
        await shot('tw3_imei');
        await _tap(tester, 'tw-continue');
        await tester.enterText(find.byKey(const ValueKey('tw-sim-field')), '01700000000');
        await shot('tw4_sim');
        await _tap(tester, 'tw-continue');
        await _settle(tester, 20);
        await _tap(tester, 'tw-sms-open-0'); // the mockup shows message 1 sent
        await tester.drag(find.byType(SingleChildScrollView).first, const Offset(0, 400));
        await shot('tw5_sms');
        await _tap(tester, 'tw-sms-open-1');
        await _tap(tester, 'tw-sms-open-2');
        await _tap(tester, 'tw-sms-done');
        await tester.pump(const Duration(seconds: 4)); // two status polls (still pending)
        await shot('tw6_wait');
        api
          ..state = 'paired'
          ..hasFix = true;
        await tester.pump(const Duration(seconds: 2));
        await shot('tw6b_connected');
        await tester.pumpWidget(
          ChangeNotifierProvider<AppState>.value(
            value: app,
            child: RepaintBoundary(
              key: key,
              child: MaterialApp(
                debugShowCheckedModeBanner: false,
                locale: Locale(lang),
                theme: AssistoTheme.light,
                darkTheme: AssistoTheme.dark,
                themeMode: b == Brightness.light ? ThemeMode.light : ThemeMode.dark,
                supportedLocales: AppLocalizations.supportedLocales,
                localizationsDelegates: const [
                  AppLocalizations.delegate,
                  GlobalMaterialLocalizations.delegate,
                  GlobalWidgetsLocalizations.delegate,
                  GlobalCupertinoLocalizations.delegate,
                ],
                home: TrackerHelpScreen(
                  model: kTwModels.first,
                  operator: 'gp',
                  apn: 'gpinternet',
                  server: twIp,
                  state: 'pending',
                ),
              ),
            ),
          ),
        );
        await _settle(tester);
        await shot('tw7_help');
        await tester.pumpWidget(const SizedBox());
      });
    }
  }
}

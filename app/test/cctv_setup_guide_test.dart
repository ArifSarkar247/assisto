// cctv-d (owner order 029, mockup 87): step-by-step "how to add your camera"
// guides (Imou / EZVIZ / Dahua / Hikvision) — hidden until the owner's yes,
// every guide renders in bn / en / dark / 200 % text without clipping, and
// "Start adding" opens that brand's link sheet straight away (the guide
// already covered "remove it from the brand app first").
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/cctvconnect/cctv_connect_screen.dart';
import 'package:assisto/cctvconnect/setup_guide.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/theme.dart';

import 'cctvconnect_fakes.dart';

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

void _phone(WidgetTester tester, {double h = 800}) {
  tester.view.physicalSize = Size(360, h);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
}

void main() {
  test('the guides are ON in a normal build (owner yes on 87, inbox 037)', () {
    expect(kCctvSetupGuides, isTrue);
  });

  test('every brand-cloud provider maps to its guide; brand names are plain text', () {
    expect(setupGuideFor('imou'), 'imou');
    expect(setupGuideFor('ezviz'), 'ezviz');
    expect(setupGuideFor('dolynk'), 'dahua');
    expect(setupGuideFor('dolynk_arc'), 'dahua');
    expect(setupGuideFor('hikconnect'), 'hikvision');
    expect(setupGuideFor('tapo'), isNull);
    expect(kSetupGuideBrands.map(setupGuideBrandName), ['Imou', 'EZVIZ', 'Dahua', 'Hikvision']);
  });

  testWidgets('hidden by default: no guide entry, no guide links on the brand cards', (tester) async {
    _phone(tester, h: 1600);
    await tester.pumpWidget(_app(CctvConnectScreen(
        siteId: 1, source: FakeCctvConnect(noLinks: true, guides: true), onFindOnWifi: () {})));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('ccnBrand-imou')), findsOneWidget);
    expect(find.byKey(const Key('csgEntry')), findsNothing);
    expect(find.byKey(const ValueKey('csgCard-imou')), findsNothing);
  });

  testWidgets('switched on: entry + per-brand link; Start adding opens the link sheet directly',
      (tester) async {
    _phone(tester, h: 2000);
    final src = FakeCctvConnect(noLinks: true, guides: true);
    await tester.pumpWidget(_app(
        CctvConnectScreen(siteId: 1, source: src, onFindOnWifi: () {}, showGuides: true)));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('csgEntry')), findsOneWidget);
    for (final id in ['imou', 'ezviz', 'dolynk', 'hikconnect']) {
      expect(find.byKey(ValueKey('csgCard-$id')), findsOneWidget, reason: id);
    }
    await tester.tap(find.byKey(const ValueKey('csgCard-imou')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('csgGuide-imou')), findsOneWidget);
    expect(find.text('Add your Imou camera'), findsOneWidget);
    await tester.scrollUntilVisible(find.byKey(const Key('csgStart')), 200);
    await tester.tap(find.byKey(const Key('csgStart')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('ccnBeforeSheet')), findsNothing); // no second "remove first"
    expect(find.byKey(const Key('ccnSerial')), findsOneWidget);
  });

  testWidgets('the guide list opens each brand', (tester) async {
    _phone(tester);
    await tester.pumpWidget(_app(const CctvSetupGuideListScreen()));
    await tester.pumpAndSettle();
    for (final b in kSetupGuideBrands) {
      expect(find.byKey(ValueKey('csgBrand-$b')), findsOneWidget);
    }
    await tester.tap(find.byKey(const ValueKey('csgBrand-hikvision')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('csgGuide-hikvision')), findsOneWidget);
  });

  for (final lang in ['bn', 'en']) {
    for (final brand in kSetupGuideBrands) {
      for (final (scale, dark) in [(1.0, false), (2.0, false), (1.0, true)]) {
        testWidgets('guide $brand $lang x$scale${dark ? ' dark' : ''}: every step, no overflow',
            (tester) async {
          _phone(tester, h: 6000);
          await tester.pumpWidget(_app(CctvSetupGuideScreen(brand: brand),
              lang: lang, scale: scale, dark: dark));
          await tester.pumpAndSettle();
          expect(tester.takeException(), isNull);
          final t = lookupAppLocalizations(Locale(lang));
          final steps = setupGuideSteps(t, brand);
          expect(steps.length, greaterThanOrEqualTo(5));
          for (var i = 0; i < steps.length; i++) {
            expect(find.byKey(Key('csgStep$i')), findsOneWidget);
          }
          await tester.scrollUntilVisible(find.byKey(const Key('csgStart')), 300);
          expect(find.byKey(const Key('csgTrouble')), findsOneWidget);
          expect(find.byKey(const Key('csgStart')), findsOneWidget);
          expect(tester.takeException(), isNull);
        });
      }
    }
  }
}

// rows-31-49-43: the row 31 / 43 / 49 screens in Bangla at 200% text (360 dp
// phone) build and scroll with no layout error. Found: the Quran reader's
// "meaning could not load — Try again" row overflowed by 160 px.

import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/quran_learn/quran_learn_screen.dart';
import 'package:assisto/screens/ramadan_screen.dart';
import 'package:assisto/screens/family_alerts_screen.dart';
import 'package:assisto/quran/ayah_view_screen.dart';
import 'package:assisto/safe_plans/safe_plans_screen.dart';
import 'package:assisto/screens/circle_guardians_screen.dart';
import 'package:assisto/screens/life/life_ride.dart';
import 'package:assisto/screens/quran_screen.dart';
import 'package:assisto/screens/ride_food_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'fake_api.dart' show FakeMode;
import 'quran_fixture.dart';
import 'screenshots_test.dart' as gallery;

Future<void> _pump(WidgetTester tester, Widget screen) async {
  final app = gallery.galleryStub(lang: 'bn', mode: FakeMode.data);
  await tester.binding.setSurfaceSize(const Size(360, 760));
  addTearDown(() => tester.binding.setSurfaceSize(null));
  await tester.pumpWidget(ChangeNotifierProvider<AppState>.value(
    value: app,
    child: MaterialApp(
      locale: const Locale('bn'),
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      theme: AssistoTheme.light,
      builder: (ctx, w) => MediaQuery(
          data: MediaQuery.of(ctx).copyWith(textScaler: const TextScaler.linear(2.0)), child: w!),
      home: screen,
    ),
  ));
  for (var i = 0; i < 10; i++) {
    await tester.pump(const Duration(milliseconds: 200));
  }
}

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({'quran_last_read_v1': '2:45'});
    preloadRealQuran();
  });
  final screens = <String, Widget Function()>{
    'quran': () => const QuranScreen(),
    'reader': () => QuranReaderScreen(data: realQuranData(), sura: 2, aya: 40),
    'ride': () => const RideFoodScreen(),
    'foodlog': () => const FoodLogScreen(),
    'safeplans': () => const SafePlansScreen(),
    'guardians': () => const CircleGuardiansScreen(),
    'learn': () => const QuranLearnScreen(),
    'ramadan': () => const RamadanScreen(),
    'alerts': () => const FamilyAlertsScreen(),
    'ayah': () => AyahViewScreen(data: realQuranData(), sura: 2, aya: 255),
  };
  for (final e in screens.entries) {
    testWidgets('200% bn ${e.key}', (tester) async {
      await _pump(tester, e.value());
      for (var i = 0; i < 4; i++) {
        final sc = find.byType(Scrollable);
        if (sc.evaluate().isEmpty) break;
        await tester.drag(sc.first, const Offset(0, -500), warnIfMissed: false);
        await tester.pump(const Duration(milliseconds: 300));
      }
    });
  }
}

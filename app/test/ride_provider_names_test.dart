// Owner decision inbox 020 (25 Dec), row 43 ride & food: a provider's name
// (Pathao, Uber, foodpanda, Pathao Food) appears ONLY on its own "open in
// app" deep-link button, and Assisto never shows or guesses a fare (no ৳
// amount anywhere on the screen).
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/ride_food_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/widgets/ride_deeplink.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'fake_api.dart' show FakeMode;
import 'screenshots_test.dart' as gallery;

Future<void> _pump(WidgetTester tester, String lang) async {
  final app = gallery.galleryStub(lang: lang, mode: FakeMode.data);
  await tester.binding.setSurfaceSize(const Size(360, 4000));
  addTearDown(() => tester.binding.setSurfaceSize(null));
  await tester.pumpWidget(ChangeNotifierProvider<AppState>.value(
    value: app,
    child: MaterialApp(
      locale: Locale(lang),
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      theme: AssistoTheme.light,
      home: const RideFoodScreen(),
    ),
  ));
  for (var i = 0; i < 16; i++) {
    await tester.pump(const Duration(milliseconds: 200));
  }
}

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  for (final lang in ['bn', 'en']) {
    testWidgets('provider names only on their own buttons, no fare ($lang)', (tester) async {
      await _pump(tester, lang);
      final t = lookupAppLocalizations(Locale(lang));
      final providers = [...RideDeepLink.rideProviders, ...RideDeepLink.foodProviders];
      for (final p in providers) {
        // FilledButton.tonalIcon is a private subclass: match by `is`
        final button = find.ancestor(
            of: find.descendant(
                of: find.byKey(ValueKey('ride-provider-${p.id}')),
                matching: find.text(t.rideFoodOpenIn(p.name))),
            matching: find.byWidgetPredicate((w) => w is ButtonStyleButton));
        expect(button, findsOneWidget, reason: '${p.id}: its own deep-link button');
      }
      // every Text that carries a provider name sits inside a button
      final loose = <String>[];
      for (final e in find.byType(Text).evaluate()) {
        final w = e.widget as Text;
        final s = w.data ?? w.textSpan?.toPlainText() ?? '';
        final named = providers.any((p) => s.contains(p.name));
        if (!named) continue;
        var inButton = false;
        e.visitAncestorElements((a) {
          if (a.widget is ButtonStyleButton) {
            inButton = true;
            return false;
          }
          return true;
        });
        if (!inButton) loose.add(s);
      }
      expect(loose, isEmpty, reason: 'provider name outside its button: $loose');
      // Assisto never shows or guesses a fare
      expect(find.textContaining('৳'), findsNothing);
    });
  }
}

// Owner decision inbox 020 (25 Dec), row 43: provider names appear ONLY on
// their own "open in app" buttons. The food diary's "from" picker therefore
// offers generic choices (app order / shop or restaurant / home-cooked) plus
// an optional free-text "where from"; records saved before (e.g. with
// "foodpanda") still show exactly what they stored — never rewritten.
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/life/life_ride.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'fake_api.dart' show FakeMode;
import 'screenshots_test.dart' as gallery;

final _brands = RegExp(
    r'pathao|uber|foodpanda|food\s*panda|hungry\s*naki|shohoz|obhai|pickaboo|daraz|'
    r'পাঠাও|উবার|ফুডপান্ডা|হাংরিনাকি|সহজ ফুড',
    caseSensitive: false);

Future<void> _pump(WidgetTester tester, String lang) async {
  final app = gallery.galleryStub(lang: lang, mode: FakeMode.data);
  await tester.binding.setSurfaceSize(const Size(360, 2400));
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
      home: const FoodLogScreen(),
    ),
  ));
  for (var i = 0; i < 12; i++) {
    await tester.pump(const Duration(milliseconds: 200));
  }
}

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  for (final lang in ['bn', 'en']) {
    final t = lookupAppLocalizations(Locale(lang));

    test('no provider name in any picker label ($lang)', () {
      expect(kFoodProviders, ['app', 'restaurant', 'home']);
      for (final k in kFoodProviders) {
        final label = foodProviderLabel(t, k);
        expect(_brands.hasMatch(label), isFalse, reason: '$k -> $label');
      }
      expect(_brands.hasMatch(t.p3lFoodWhere), isFalse);
      expect(_brands.hasMatch(t.p3lFoodEmptyBody), isFalse);
    });

    test('the user\'s own "where from" text and old records show as stored ($lang)', () {
      expect(foodSourceOf(t, {'provider': 'app', 'where': 'Mama Hotel'}), 'Mama Hotel');
      expect(foodSourceOf(t, {'provider': 'foodpanda'}), 'foodpanda');
      expect(foodSourceOf(t, {'provider': 'home'}), t.p3lFoodHome);
    });

    testWidgets('an old "foodpanda" record still renders; the form has no brand chip ($lang)',
        (tester) async {
      await _pump(tester, lang);
      // the gallery diary holds records saved before inbox 020
      expect(find.textContaining('· foodpanda'), findsOneWidget);
      expect(find.textContaining('foodpanda: '), findsOneWidget); // month chip, as stored
      // open the add form: generic chips + the free-text field, no brand
      final empty = find.byKey(const ValueKey('life-empty-add'));
      await tester.tap(empty.evaluate().isNotEmpty ? empty : find.byKey(const ValueKey('life-add')));
      await tester.pumpAndSettle();
      for (final k in kFoodProviders) {
        expect(find.byKey(ValueKey('life-choice-provider-$k')), findsOneWidget, reason: k);
      }
      for (final e in find.byType(ChoiceChip).evaluate()) {
        final label = (e.widget as ChoiceChip).label;
        final s = label is Text ? (label.data ?? '') : '';
        expect(_brands.hasMatch(s), isFalse, reason: s);
      }
      expect(find.byKey(const ValueKey('life-field-where')), findsOneWidget);
    });
  }
}

// inbox 015 (mockup 35): a phone number is SHOWN in the user's digits
// (Bangla digits in the Bangla app) but what is dialled or copied is always
// ASCII 0-9.
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/voice/va_confirm_sheet.dart';
import 'package:assisto/widgets/money_digits.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

Widget _app(Widget child, String lang) => MaterialApp(
      locale: Locale(lang),
      theme: AssistoTheme.light,
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      home: child,
    );

void main() {
  test('asciiDigits turns Bangla digits back into 0-9 and leaves the rest', () {
    final bn = toBanglaDigits('01711-000000');
    expect(bn, isNot('01711-000000'));
    expect(asciiDigits(bn), '01711-000000');
    expect(asciiDigits('+880 1711-000777'), '+880 1711-000777');
  });

  for (final lang in ['bn', 'en']) {
    testWidgets('confirm sheet ($lang): shown in the app digits, returned as ASCII', (tester) async {
      Map<String, String>? picked;
      await tester.pumpWidget(_app(
          Scaffold(
            body: Builder(
              builder: (ctx) => Center(
                child: TextButton(
                  onPressed: () async {
                    picked = await VaConfirmSheet.show(ctx,
                        icon: Icons.call_rounded,
                        title: 'Ammu',
                        choices: const [
                          {'name': 'Ammu', 'phone': '01711-000000'},
                        ],
                        confirmLabel: 'Call');
                  },
                  child: const Text('open'),
                ),
              ),
            ),
          ),
          lang));
      await tester.tap(find.text('open'));
      await tester.pumpAndSettle();
      final shown = lang == 'bn' ? toBanglaDigits('01711-000000') : '01711-000000';
      expect(find.text(shown), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('va_confirm_yes')));
      await tester.pumpAndSettle();
      expect(picked?['phone'], '01711-000000');
      expect(asciiDigits(picked!['phone']!), '01711-000000');
    });
  }
}

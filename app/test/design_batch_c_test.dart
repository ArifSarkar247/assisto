// design-1-batch-c — owner conditions on mockups 41 / 43 (inbox 016):
//  41: every Unseen World cost range reads low-high (never "7,000-4,000"),
//      in both languages, and every card keeps its source line.
//  43: the "Needs renewing" counts come from the papers already on the phone
//      (no server call), so the card also shows from the offline copy.
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/vault_screen.dart' show vaultRenewCounts;
import 'package:assisto/theme.dart';
import 'package:assisto/widgets/unseen_card.dart';
import 'package:assisto/widgets/unseen_data.dart';
import 'package:assisto/widgets/unseen_l10n.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

final _bn = lookupAppLocalizations(const Locale('bn'));
final _en = lookupAppLocalizations(const Locale('en'));

Widget _app(String lang, Widget child) => MaterialApp(
      locale: Locale(lang),
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      theme: AssistoTheme.light,
      home: Scaffold(body: SingleChildScrollView(child: child)),
    );

void main() {
  group('41 cost range is low-high', () {
    test('the curated data has low <= high for every place', () {
      for (final d in kDestinations) {
        expect(d.approxCostLow <= d.approxCostHigh, isTrue, reason: d.id);
      }
    });

    test('Nijhum Dwip reads 4,000-7,000 (Bangla digits in Bangla)', () {
      final d = kDestinations.firstWhere((x) => x.id == 'nijhum-dwip');
      expect(uwCostRange(_en, d.approxCostLow, d.approxCostHigh, false), 'BDT 4,000–7,000 (approx)');
      expect(uwCostRange(_bn, d.approxCostLow, d.approxCostHigh, true),
          _bn.unseenCostRange('৪,০০০', '৭,০০০'));
    });

    test('numbers given the wrong way round still print low-high', () {
      expect(uwCostRange(_en, 7000, 4000, false), uwCostRange(_en, 4000, 7000, false));
      expect(uwCostRange(_bn, 15000, 8000, true), uwCostRange(_bn, 8000, 15000, true));
    });

    for (final lang in ['bn', 'en']) {
      testWidgets('every card shows its cost low-high and its source ($lang)', (tester) async {
        final t = lang == 'bn' ? _bn : _en;
        final bn = lang == 'bn';
        for (final d in kDestinations) {
          await tester.pumpWidget(_app(
              lang,
              UnseenCard(
                dest: d,
                divisionLabel: 'x',
                catLabel: 'y',
                seasonLabel: 'z',
                distanceMeters: null,
                saved: false,
                onToggleSave: () {},
                onDirections: () {},
                onShare: () {},
              )));
          await tester.pump();
          expect(find.text(uwCostRange(t, d.approxCostLow, d.approxCostHigh, bn)), findsOneWidget,
              reason: d.id);
          expect(find.text('${t.unseenSource}: ${d.source.label}'), findsOneWidget, reason: d.id);
          expect(tester.takeException(), isNull);
        }
      });
    }
  });

  group('43 renewal counts work from the phone copy', () {
    final now = DateTime(2026, 12, 24, 15);
    test('expired / within 90 days / later / no date', () {
      final docs = <Map<String, dynamic>>[
        {'id': 1, 'expiry_date': '2026-12-23'}, // expired yesterday
        {'id': 2, 'expiry_date': '2026-12-24'}, // today = 0 days left (soon)
        {'id': 3, 'expiry_date': '2027-03-24'}, // 90 days (soon)
        {'id': 4, 'expiry_date': '2027-03-25'}, // 91 days (later)
        {'id': 5, 'expiry_date': null},
        {'id': 6},
      ];
      expect(vaultRenewCounts(docs, now), (1, 2));
    });

    test('nothing to renew -> zero, zero', () {
      expect(vaultRenewCounts(const [], now), (0, 0));
    });
  });
}

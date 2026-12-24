// rel-33 (board row 33: Probashi corner + Budget & Remittance) — reliability.
//  * editing a foreign-currency entry: a changed amount / rate recomputes
//    the taka (it stayed stale and the server trusts the taka it is sent);
//    a taka the user typed in this edit is kept;
//  * a double tap on "Mark paid" sends ONE request (it recorded the bill's
//    expense twice);
//  * spending added while a past month is open is dated in THAT month;
//  * the first bill reminder: Dhaka clock, the 31st in a short month is its
//    last day (was March 3);
//  * the 50-30-20 sheet: clearing the income stops the progress bar (it spun
//    forever);
//  * Probashi: Bangla-keyboard digits in an amount / rate ('১,২৩৪.৫০') are
//    understood (they parsed as 0 -> "amount required").
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/models.dart';
import 'package:assisto/screens/probashi/probashi_math.dart';
import 'package:assisto/screens/remittance/remit_entry_screen.dart';
import 'package:assisto/screens/remittance/remit_source.dart';
import 'package:assisto/screens/remittance/remittance_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/widgets/budget_sheets.dart';
import 'budrem_fakes.dart';
import 'fake_api.dart';

AppState _state(String lang) {
  final s = AppState();
  s.api = FakeApi(lang: lang);
  s.user = AppUser(id: 1, name: 'Rahim', phone: '01712345678', email: '', autonomyLevel: 2, language: lang);
  s.locale = Locale(lang);
  s.loading = false;
  return s;
}

Widget _app(Widget home, {String lang = 'en'}) => ChangeNotifierProvider<AppState>.value(
      value: _state(lang),
      child: MaterialApp(
        key: UniqueKey(),
        locale: Locale(lang),
        theme: AssistoTheme.light,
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

void _phone(WidgetTester tester, {double height = 800}) {
  tester.view.physicalSize = Size(360 * 3, height * 3);
  tester.view.devicePixelRatio = 3.0;
  addTearDown(tester.view.reset);
}

/// A page with one button that runs [open] (to test a sheet on its own).
Widget _launcher(Future<void> Function(BuildContext) open) => Scaffold(
      body: Builder(
        builder: (c) => Center(
          child: ElevatedButton(key: const ValueKey('open'), onPressed: () => open(c), child: const Text('open')),
        ),
      ),
    );

/// Records every PATCH body of an entry edit.
class _RecRemit extends FakeRemit {
  _RecRemit() : super('data');
  final List<Map<String, dynamic>> updates = [];

  @override
  Future<Map<String, dynamic>> updateEntry(int id, Map<String, dynamic> body) {
    updates.add(Map<String, dynamic>.from(body));
    return super.updateEntry(id, body);
  }
}

/// "Mark paid" whose answer has not come back yet (slow network).
class _SlowPay extends FakeRemit {
  _SlowPay() : super('data');
  final pay = Completer<Map<String, dynamic>>();

  @override
  Future<Map<String, dynamic>> billPaid(int id, String m, String clientId) {
    calls.add('billpaid:$id:$m');
    return pay.future;
  }
}

const _sarEntry = {
  'id': 1, 'client_id': 'seed-0001', 'received_on': '2026-10-05', 'month': '2026-10',
  'amount': '500', 'currency': 'SAR', 'rate': '32.50', 'taka': '16250.00',
  'channel': 'bank', 'sender_member_id': null, 'sender_name': 'Karim', 'note': '', 'source': 'manual',
};

late AppLocalizations en;
final _now = DateTime(2026, 10, 20);

String _takaText(WidgetTester tester) =>
    tester.widget<TextFormField>(find.byKey(const ValueKey('rmt_taka'))).controller!.text;

Future<void> _save(WidgetTester tester) async {
  await tester.ensureVisible(find.byKey(const ValueKey('rmt_save')));
  await tester.tap(find.byKey(const ValueKey('rmt_save')));
  await _settle(tester);
}

void main() {
  setUpAll(() async {
    en = await AppLocalizations.delegate.load(const Locale('en'));
  });
  setUp(() => SharedPreferences.setMockInitialValues({}));

  group('edit a foreign-currency entry', () {
    testWidgets('a new amount recomputes the taka; the server is asked to compute it', (tester) async {
      _phone(tester, height: 2400);
      final f = _RecRemit();
      await tester.pumpWidget(_app(RemitEntryScreen(
          source: f, queue: RemitQueue(f), entry: Map<String, dynamic>.from(_sarEntry), members: const [], now: _now)));
      await _settle(tester);
      expect(_takaText(tester), '16250.00');
      await tester.enterText(find.byKey(const ValueKey('rmt_amount')), '600');
      await _settle(tester, 4);
      expect(_takaText(tester), '19500'); // 600 x 32.50, shown before Save
      await _save(tester);
      expect(f.updates, hasLength(1));
      final b = f.updates.single;
      expect((b['amount'], b['rate'], b['currency']), ('600', '32.50', 'SAR'));
      expect(b['taka'], ''); // the server computes amount x rate (never the stale 16250)
      expect(b.containsKey('client_id'), isFalse);
    });

    testWidgets('Bangla digits: a new rate recomputes too', (tester) async {
      _phone(tester, height: 2400);
      final f = _RecRemit();
      await tester.pumpWidget(_app(
          RemitEntryScreen(
              source: f, queue: RemitQueue(f), entry: Map<String, dynamic>.from(_sarEntry), members: const [], now: _now),
          lang: 'bn'));
      await _settle(tester);
      await tester.enterText(find.byKey(const ValueKey('rmt_rate')), '৩৩');
      await _settle(tester, 4);
      expect(_takaText(tester), '16500');
      await _save(tester);
      expect((f.updates.single['rate'], f.updates.single['taka']), ('33', ''));
    });

    testWidgets('a taka typed in this edit is kept', (tester) async {
      _phone(tester, height: 2400);
      final f = _RecRemit();
      await tester.pumpWidget(_app(RemitEntryScreen(
          source: f, queue: RemitQueue(f), entry: Map<String, dynamic>.from(_sarEntry), members: const [], now: _now)));
      await _settle(tester);
      await tester.enterText(find.byKey(const ValueKey('rmt_amount')), '600');
      await tester.enterText(find.byKey(const ValueKey('rmt_taka')), '19000');
      await _settle(tester, 4);
      await _save(tester);
      expect(f.updates.single['taka'], '19000');
    });

    testWidgets('amount and rate unchanged: the saved taka is kept', (tester) async {
      _phone(tester, height: 2400);
      final f = _RecRemit();
      await tester.pumpWidget(_app(RemitEntryScreen(
          source: f, queue: RemitQueue(f), entry: Map<String, dynamic>.from(_sarEntry), members: const [], now: _now)));
      await _settle(tester);
      await tester.enterText(find.byKey(const ValueKey('rmt_note')), 'Eid');
      await _settle(tester, 4);
      await _save(tester);
      expect((f.updates.single['taka'], f.updates.single['note']), ('16250.00', 'Eid'));
    });
  });

  group('bills + spending', () {
    testWidgets('a double tap on "Mark paid" sends ONE request', (tester) async {
      _phone(tester, height: 3000);
      final f = _SlowPay();
      await tester.pumpWidget(_app(RemittanceScreen(source: f, guide: false, now: _now, initialTab: 1)));
      await _settle(tester);
      final btn = find.byKey(const ValueKey('rmt_bill_paid_2'));
      await tester.ensureVisible(btn);
      await tester.pump();
      // two taps in the same frame (no rebuild in between)
      await tester.tap(btn);
      await tester.tap(btn);
      await tester.pump();
      if (btn.evaluate().isNotEmpty) await tester.tap(btn, warnIfMissed: false);
      await _settle(tester, 4);
      expect(f.calls.where((c) => c.startsWith('billpaid:')).toList(), ['billpaid:2:2026-10']);
      f.pay.complete({'paid': true});
      await _settle(tester);
      expect(f.calls.where((c) => c.startsWith('billpaid:')), hasLength(1));
    });

    testWidgets('spending added in a past month is dated in that month', (tester) async {
      _phone(tester, height: 3000);
      final f = FakeRemit('data');
      await tester.pumpWidget(_app(RemittanceScreen(source: f, guide: false, now: _now, initialTab: 1)));
      await _settle(tester);
      await tester.tap(find.byKey(const ValueKey('rmt_prev_month')));
      await _settle(tester);
      expect(f.calls, contains('overview:2026-09'));
      await tester.ensureVisible(find.byKey(const ValueKey('rmt_spend_add')));
      await tester.tap(find.byKey(const ValueKey('rmt_spend_add')));
      await _settle(tester);
      await tester.tap(find.byKey(const ValueKey('rmt_spend_food')));
      await tester.enterText(find.byKey(const ValueKey('rmt_spend_amount')), '500');
      await tester.tap(find.byKey(const ValueKey('rmt_sheet_save')));
      await _settle(tester);
      expect(f.spent, hasLength(1));
      expect(f.spent.single['date'], '2026-09-30');
    });

    test('the spending day: today this month, the last day of an earlier month', () {
      expect(rmSpendDay('2026-10', _now), '2026-10-20');
      expect(rmSpendDay('2026-09', _now), '2026-09-30');
      expect(rmSpendDay('2026-02', _now), '2026-02-28');
      expect(rmSpendDay('2024-02', _now), '2024-02-29');
      expect(rmSpendDay('2025-12', DateTime(2026, 1, 3)), '2025-12-31');
      expect(rmSpendDay('2027-01', _now), '2026-10-20'); // never a future month
    });

    test('the first bill reminder: short months clamp, never the month after next', () {
      expect(rmBillFirstReminder(DateTime(2026, 1, 31, 11), 31), DateTime(2026, 2, 28, 10)); // was March 3
      expect(rmBillFirstReminder(DateTime(2026, 2, 10, 9), 31), DateTime(2026, 2, 28, 10));
      expect(rmBillFirstReminder(DateTime(2028, 2, 10, 9), 30), DateTime(2028, 2, 29, 10));
      expect(rmBillFirstReminder(DateTime(2026, 10, 20, 9), 20), DateTime(2026, 10, 20, 10));
      expect(rmBillFirstReminder(DateTime(2026, 10, 20, 11), 20), DateTime(2026, 11, 20, 10));
      expect(rmBillFirstReminder(DateTime(2026, 12, 31, 11), 31), DateTime(2027, 1, 31, 10));
      expect(rmBillFirstReminder(DateTime(2026, 10, 20, 11), 0), DateTime(2026, 11, 1, 10));
      expect(rmBillFirstReminder(DateTime(2026, 10, 20, 11), 99), DateTime(2026, 10, 31, 10));
    });
  });

  group('50-30-20 sheet', () {
    testWidgets('clearing the income stops the progress bar', (tester) async {
      _phone(tester, height: 1400);
      final never = Completer<Map<String, dynamic>>();
      await tester.pumpWidget(_app(_launcher((c) => showTemplateSheet(c, fetchTemplate: (_) => never.future))));
      await tester.tap(find.byKey(const ValueKey('open')));
      await _settle(tester);
      await tester.enterText(find.byKey(const ValueKey('rhb_tpl_income')), '50000');
      await tester.pump();
      expect(find.byType(LinearProgressIndicator), findsOneWidget);
      await tester.enterText(find.byKey(const ValueKey('rhb_tpl_income')), '');
      await tester.pump();
      expect(find.byType(LinearProgressIndicator), findsNothing);
      await tester.tap(find.byKey(const ValueKey('rhb_tpl_close')));
      await _settle(tester);
    });
  });

  group('Probashi money parsing', () {
    test('Bangla digits and grouping commas', () {
      expect(probashiToMinor('১,২৩৪.৫০'), 123450);
      expect(probashiToMinor('১০০০'), 100000);
      expect(probashiToMinor('1,234.50'), 123450);
      expect(probashiToMinor('12.345'), 1235); // half-up on the 3rd decimal
      expect(probashiToMinor('500'), 50000);
      expect(probashiToMinor(7), 7);
      expect(probashiToMinor(1.5), 150);
      expect(probashiToMinor('abc'), 0);
      expect(probashiToMinor(''), 0);
      expect(probashiToMinor(null), 0);
      expect(probashiParseRate('৩২.৫'), 32.5);
      expect(probashiParseRate('1,000.25'), 1000.25);
      expect(probashiParseRate('-3'), 0.0);
      expect(probashiParseRate('NaN'), 0.0);
      expect(probashiParseRate('Infinity'), 0.0);
      expect(probashiParseRate(null), 0.0);
    });
  });
}

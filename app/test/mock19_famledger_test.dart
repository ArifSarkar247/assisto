// mock19 (owner mockup 19, board row 10): the shared family ledger's
// "Ledger history" page and the "Added by <name>" line on an expense card.
//  * history: who added / changed / deleted / paid back / gave to a goal,
//    grouped Today / Yesterday, newest first; a deleted spend is struck
//    through with its amount + who first wrote it; 'self' reads "You"
//  * Bangla: every word and digit Bangla (৳ amounts, times, "রাত ৯:১২")
//  * errors are honest with Retry; an empty history explains itself
//  * card: "Added by" only when who wrote it is not who paid
//  * the history button sits next to refresh on the SHARED ledger only
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

import 'package:assisto/api.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/models.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/widgets/famacct_history.dart';
import 'package:assisto/widgets/famacct_section.dart';
import 'package:assisto/widgets/money_digits.dart';

import 'fake_fcscreen.dart';

class _Api extends ApiClient {
  _Api({this.empty = false, this.extra = const []});
  bool empty;
  bool fail = false;
  final List<Map<String, dynamic>> extra;
  final List<String> gets = [];
  bool bn = false;

  @override
  Future<Map<String, dynamic>> getJson(String path) async {
    final p = path.startsWith('/') ? path.substring(1) : path;
    gets.add(p);
    if (fail) throw ApiException('offline');
    if (p.startsWith('family/accounting/history')) {
      final h = fcFakeLedgerHistory(bn: bn, empty: empty);
      return {
        ...h,
        'events': [...extra, ...(h['events'] as List)],
      };
    }
    return fakeFcGet(p, bn: bn) ?? {};
  }

  @override
  Future<Map<String, dynamic>> postJson(
    String path, [
    Map<String, dynamic> body = const {},
  ]) async => {'ok': true};

  @override
  Future<List<Map<String, dynamic>>> listItems(String path) async => [];
}

Widget _app(Widget child, ApiClient api, {String lang = 'en', ThemeMode mode = ThemeMode.light}) {
  final s = AppState();
  s.api = api;
  s.user = AppUser(
    id: 2,
    name: 'Rina',
    phone: '01711000002',
    email: '',
    autonomyLevel: 2,
    language: lang,
  );
  s.locale = Locale(lang);
  s.loading = false;
  return ChangeNotifierProvider<AppState>.value(
    value: s,
    child: MaterialApp(
      locale: Locale(lang),
      theme: AssistoTheme.light,
      darkTheme: AssistoTheme.dark,
      themeMode: mode,
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      home: child,
    ),
  );
}

Future<void> _pump(
  WidgetTester t,
  Widget w,
  _Api api, {
  String lang = 'en',
  ThemeMode mode = ThemeMode.light,
}) async {
  api.bn = lang == 'bn';
  t.view.physicalSize = const Size(1080, 4800);
  t.view.devicePixelRatio = 3;
  addTearDown(t.view.reset);
  addTearDown(() => setMoneyDigitsBn(false));
  await t.pumpWidget(_app(w, api, lang: lang, mode: mode));
  await t.pumpAndSettle();
}

Iterable<String> _texts(WidgetTester t) =>
    t.widgetList<Text>(find.byType(Text)).map((x) => x.data ?? x.textSpan?.toPlainText() ?? '');

void main() {
  group('history page', () {
    testWidgets('English: who did what, Today / Yesterday, deleted struck through', (t) async {
      final api = _Api();
      await _pump(t, const FamLedgerHistoryPage(familyId: 10), api);
      expect(api.gets.single, 'family/accounting/history?family=10&limit=100');
      expect(find.text('Ledger history'), findsOneWidget);
      expect(
        find.text(
          'Rahman family — everyone sees the same list. Even if someone deletes '
          'something, it stays written here.',
        ),
        findsOneWidget,
      );
      expect(find.text('Today'), findsOneWidget);
      expect(find.text('Yesterday'), findsOneWidget);
      expect(find.text('Ammu deleted'), findsOneWidget);
      final gone = t.widget<Text>(find.text('Bazar ৳900.00 (written by Rafi)'));
      expect(gone.style?.decoration, TextDecoration.lineThrough);
      expect(find.text('Paid Ammu back ৳450.00'), findsOneWidget);
      expect(find.text('Gave ৳2,500.00 to "Eid fund"'), findsOneWidget);
      expect(find.text('You added'), findsOneWidget);
      expect(find.text('Gas bill ৳1,250.00 — paid by Sakib'), findsOneWidget);
      expect(find.text('Rafi added'), findsOneWidget);
      // newest first: the delete is above Rafi's add of the same spend
      expect(
        t.getTopLeft(find.text('Ammu deleted')).dy,
        lessThan(t.getTopLeft(find.text('Rafi added')).dy),
      );
      expect(find.byKey(const ValueKey('fah-privacy')), findsOneWidget);
      expect(find.textContaining('Only members of this family see this'), findsOneWidget);
    });

    testWidgets('Bangla: Bangla words, money and times', (t) async {
      final api = _Api();
      await _pump(t, const FamLedgerHistoryPage(familyId: 10), api, lang: 'bn');
      expect(find.text('হিসাবের ইতিহাস'), findsOneWidget);
      expect(find.text('আজ'), findsOneWidget);
      expect(find.text('গতকাল'), findsOneWidget);
      expect(find.text('আম্মু মুছেছেন'), findsOneWidget);
      expect(find.text('বাজার ৳৯০০.০০ (লিখেছিলেন রাফি)'), findsOneWidget);
      expect(find.text('আম্মুকে ফেরত দিলেন ৳৪৫০.০০'), findsOneWidget);
      expect(find.text('"ঈদের তহবিল"-এ দিলেন ৳২,৫০০.০০'), findsOneWidget);
      expect(find.text('আপনি যোগ করলেন'), findsOneWidget);
      expect(find.text('রাত ৯:১২'), findsOneWidget);
      expect(find.text('সকাল ৮:০২'), findsOneWidget);
      for (final s in _texts(t)) {
        expect(RegExp(r'[0-9]').hasMatch(s), isFalse, reason: 'Latin digit in "$s"');
      }
    });

    testWidgets('an edit shows the old value', (t) async {
      final api = _Api(
        extra: [
          {
            'kind': 'edited',
            'event_id': 950,
            'id': 72,
            'at': DateTime.now().toUtc().toIso8601String(),
            'by': 'u7',
            'by_name': 'Ammu',
            'amount_poisha': 130000,
            'note': 'Gas bill',
            'payer': 'self',
            'payer_name': 'Rina',
            'before': {'amount_poisha': 125000, 'note': 'Gas bill'},
            'changed': ['amount_poisha'],
          },
        ],
      );
      await _pump(t, const FamLedgerHistoryPage(familyId: 10), api);
      expect(find.text('Ammu changed'), findsOneWidget);
      expect(find.text('Gas bill ৳1,300.00 — paid by Myself'), findsOneWidget);
      expect(find.text('Before: Gas bill ৳1,250.00'), findsOneWidget);
    });

    testWidgets('dark mode renders without errors', (t) async {
      await _pump(
        t,
        const FamLedgerHistoryPage(familyId: 10),
        _Api(),
        lang: 'bn',
        mode: ThemeMode.dark,
      );
      expect(t.takeException(), isNull);
      expect(find.text('আম্মু মুছেছেন'), findsOneWidget);
    });

    testWidgets('empty history explains itself', (t) async {
      await _pump(t, const FamLedgerHistoryPage(familyId: 10), _Api(empty: true));
      expect(find.byKey(const ValueKey('fah-empty')), findsOneWidget);
      expect(find.text('Nothing here yet'), findsOneWidget);
      expect(find.byKey(const ValueKey('fah-privacy')), findsOneWidget);
    });

    testWidgets('offline: honest error, Retry loads it', (t) async {
      final api = _Api()..fail = true;
      await _pump(t, const FamLedgerHistoryPage(familyId: 10), api);
      expect(find.byKey(const ValueKey('fah-retry')), findsOneWidget);
      expect(find.text('Ammu deleted'), findsNothing);
      api.fail = false;
      await t.tap(find.byKey(const ValueKey('fah-retry')));
      await t.pumpAndSettle();
      expect(find.text('Ammu deleted'), findsOneWidget);
    });

    testWidgets('200% text: nothing overflows', (t) async {
      final api = _Api()..bn = true;
      t.view.physicalSize = const Size(1080, 2400);
      t.view.devicePixelRatio = 3;
      addTearDown(t.view.reset);
      addTearDown(() => setMoneyDigitsBn(false));
      await t.pumpWidget(
        MediaQuery(
          data: const MediaQueryData(size: Size(360, 800), textScaler: TextScaler.linear(2)),
          child: _app(const FamLedgerHistoryPage(familyId: 10), api, lang: 'bn'),
        ),
      );
      await t.pumpAndSettle();
      expect(t.takeException(), isNull);
    });
  });

  group('expense card + header', () {
    Future<void> open(WidgetTester t, _Api api, {String lang = 'en', int? family = 10}) => _pump(
      t,
      Scaffold(
        body: FamAcctSection(
          familyId: family,
          members: const [
            {'id': 'u5', 'name': 'Sakib'},
          ],
        ),
      ),
      api,
      lang: lang,
    );

    testWidgets('"Added by" only when the writer did not pay', (t) async {
      final api = _Api();
      await open(t, api);
      expect(find.byKey(const ValueKey('fa-added-by-82')), findsOneWidget);
      expect(find.text('Added by Ammu'), findsOneWidget);
      expect(
        find.byKey(const ValueKey('fa-added-by-81')),
        findsNothing,
        reason: 'Sakib wrote what he paid: no line',
      );
    });

    testWidgets('Bangla card line', (t) async {
      await open(t, _Api(), lang: 'bn');
      expect(find.text('যোগ করেছেন আম্মু'), findsOneWidget);
      expect(find.text('দিয়েছেন সাকিব'), findsNWidgets(2));
    });

    testWidgets('my own (personal) ledger has no family history button', (t) async {
      await open(t, _Api(), family: null);
      expect(find.byKey(const ValueKey('fa-history')), findsNothing);
    });

    testWidgets('history button opens the history of THIS family', (t) async {
      final api = _Api();
      await open(t, api);
      await t.tap(find.byKey(const ValueKey('fa-history')));
      await t.pumpAndSettle();
      expect(find.byType(FamLedgerHistoryPage), findsOneWidget);
      expect(api.gets.last, 'family/accounting/history?family=10&limit=100');
      expect(find.text('Ammu deleted'), findsOneWidget);
    });
  });
}

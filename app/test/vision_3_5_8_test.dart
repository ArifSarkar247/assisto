// vision-3-5-8 (owner_actions/VISION_GAP_24DEC_BN.md N-3 / N-5 / N-8):
// * N-5: the Ramadan card says "approximate" until the owner sets the official
//   date, then "official" (+ committee note) — old servers stay approximate;
//   the Ramadan calendar uses the official start only when the user has not
//   picked one; the "Ramadan starts tomorrow" push opens the Ramadan screen.
// * N-8: an owner-entered official price names its own source + date on the
//   price radar line; TCB's daily file items keep the old line.
// * N-3: the deeper AI card (still behind the key-seam gate until the owner's
//   mockup yes) quotes first, asks, shows the server's "not legal advice"
//   reply, a cut reply offers Continue (never shown as a full answer) and a
//   failure shows the server's honest message.
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:assisto/api.dart' show ApiException;
import 'package:assisto/feature_gates.dart' show debugShowKeySeams;
import 'package:assisto/payments/credits_out_sheet.dart' show CreditsOut;
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/models.dart';
import 'package:assisto/push/push_payload.dart';
import 'package:assisto/screens/contract_analyzer_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/widgets/official_prices.dart';
import 'package:assisto/widgets/ramadan_calendar.dart';
import 'package:assisto/widgets/ramadan_district.dart';
import 'fake_api.dart';

Widget _wrap(Widget child, {String lang = 'en', FakeApi? api}) {
  final s = AppState();
  s.api = api ?? FakeApi(lang: lang);
  s.user = AppUser(id: 1, name: 'Rina', phone: '01712345678', email: '',
      autonomyLevel: 2, language: lang);
  s.locale = Locale(lang);
  s.loading = false;
  return ChangeNotifierProvider<AppState>.value(
    value: s,
    child: MaterialApp(
      locale: Locale(lang),
      theme: AssistoTheme.light,
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      home: Scaffold(body: SingleChildScrollView(child: child)),
    ),
  );
}

Future<void> _settle(WidgetTester tester, [int n = 10]) async {
  for (var i = 0; i < n; i++) {
    await tester.pump(const Duration(milliseconds: 60));
  }
}

const _notice = 'This is not legal advice — it is an AI-made review aid.';

class _CaApi extends FakeApi {
  _CaApi(this.replies) : super(lang: 'en');
  final List<Map<String, dynamic>> replies;
  final bodies = <Map<String, dynamic>>[];
  @override
  Future<Map<String, dynamic>> postJson(String path,
      [Map<String, dynamic> body = const {}]) async {
    if (path == '/contract/ai') {
      bodies.add(body);
      final r = replies.removeAt(0);
      final st = r['_status'];
      if (st is int && st >= 400) {
        // nai-3: the server's 402 / 409 arrive as ApiException with the body
        final b = Map<String, dynamic>.from(r)..remove('_status');
        throw ApiException('${r['message'] ?? ''}', st, null, r['reason'] as String?, b);
      }
      return r;
    }
    return super.postJson(path, body);
  }
}

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  group('N-5 Ramadan official date', () {
    const approx = {
      'start': '2027-02-08', 'end': '2027-03-09', 'in_ramadan': false,
      'approximate': true, 'official': false,
    };
    const official = {
      'start': '2027-02-09', 'end': '2027-03-10', 'in_ramadan': false,
      'approximate': false, 'official': true, 'eid': '2027-03-11',
    };

    testWidgets('approximate until set, then official + committee note', (tester) async {
      final t = lookupAppLocalizations(const Locale('en'));
      await tester.pumpWidget(_wrap(const RamadanApproxCard(approx: approx)));
      await _settle(tester);
      expect(find.textContaining('(approximate)'), findsOneWidget);
      expect(find.text(t.rmd2MoonNote), findsOneWidget);
      expect(find.text(t.rmd2OfficialNote), findsNothing);

      await tester.pumpWidget(_wrap(const RamadanApproxCard(approx: official)));
      await _settle(tester);
      expect(find.textContaining('(official)'), findsOneWidget);
      expect(find.textContaining('approximate'), findsNothing);
      expect(find.text(t.rmd2OfficialNote), findsOneWidget);
    });

    testWidgets('an old server (no official key) stays approximate', (tester) async {
      await tester.pumpWidget(_wrap(const RamadanApproxCard(approx: {
        'start': '2027-02-08', 'end': '2027-03-09', 'approximate': true,
      })));
      await _settle(tester);
      expect(find.textContaining('(approximate)'), findsOneWidget);
    });

    testWidgets('Bangla: আনুমানিক vs অফিসিয়াল', (tester) async {
      await tester.pumpWidget(_wrap(const RamadanApproxCard(approx: approx), lang: 'bn'));
      await _settle(tester);
      expect(find.textContaining('আনুমানিক'), findsOneWidget);
      await tester.pumpWidget(_wrap(const RamadanApproxCard(approx: official), lang: 'bn'));
      await _settle(tester);
      expect(find.textContaining('অফিসিয়াল'), findsWidgets);
      expect(find.textContaining('আনুমানিক'), findsNothing);
    });

    testWidgets('calendar: official start when the user picked none; own pick wins',
        (tester) async {
      final t = lookupAppLocalizations(const Locale('en'));
      final today = DateUtils.dateOnly(DateTime.now());
      final start = today.subtract(const Duration(days: 2));
      await tester.pumpWidget(_wrap(RamadanCalendar(officialStart: start)));
      await _settle(tester);
      expect(find.text(t.ramadanDayOf('3', '30')), findsOneWidget);
      expect(find.text(t.ramadanSetStartHint), findsNothing);

      await tester.pumpWidget(_wrap(const RamadanCalendar()));
      await _settle(tester);
      expect(find.text(t.ramadanSetStartHint), findsOneWidget);

      final own = today.subtract(const Duration(days: 9));
      SharedPreferences.setMockInitialValues({
        'ramadan_start_date':
            '${own.year.toString().padLeft(4, '0')}-${own.month.toString().padLeft(2, '0')}-${own.day.toString().padLeft(2, '0')}',
      });
      await tester.pumpWidget(_wrap(RamadanCalendar(key: UniqueKey(), officialStart: start)));
      await _settle(tester);
      expect(find.text(t.ramadanDayOf('10', '30')), findsOneWidget);
    });

    test('the eve push opens the Ramadan screen', () {
      final p = PushPayload({'kind': 'reminder', 'route': 'ramadan'});
      expect(PushRouting.targetFor(p)?.chatNavRoute, 'ramadan');
      expect(PushRouting.routeMap['ramadan'], 'ramadan');
    });
  });

  group('N-8 official prices: source + date', () {
    testWidgets('owner-entered DAM price names its source and date', (tester) async {
      final dam = OfficialItem.fromJson({
        'name': 'Potato', 'unit': 'per kg', 'group': '', 'min': 25, 'max': 28,
        'source': 'DAM', 'date': '2026-12-20', 'stale': true,
      })!;
      final file = OfficialItem.fromJson(
          {'name': 'Rice coarse', 'unit': 'per kg', 'group': '', 'min': 50, 'max': 55})!;
      expect(dam.source, 'DAM');
      expect(dam.stale, isTrue);
      expect(file.source, isNull);
      late String damLine, fileLine;
      await tester.pumpWidget(_wrap(Builder(builder: (c) {
        damLine = mbOfficialLine(c, dam);
        fileLine = mbOfficialLine(c, file);
        return const SizedBox();
      })));
      expect(damLine, contains('DAM'));
      expect(damLine, contains('2026'));
      expect(damLine, contains('Potato'));
      expect(fileLine, contains('TCB'));
      expect(fileLine, contains('Rice coarse'));
    });

    testWidgets('019: every official price carries "Source: <body>, <date>"', (tester) async {
      final dam = OfficialItem.fromJson({
        'name': 'Potato', 'unit': 'per kg', 'group': '', 'min': 25, 'max': 28,
        'source': 'DAM', 'date': '2026-12-20',
      })!;
      final file = OfficialItem.fromJson(
          {'name': 'Rice coarse', 'unit': 'per kg', 'group': '', 'min': 50, 'max': 55})!;
      late String damSrc, fileSrc, noDate;
      await tester.pumpWidget(_wrap(Builder(builder: (c) {
        damSrc = officialSourceLine(c, dam, listDate: '2026-12-24');
        fileSrc = officialSourceLine(c, file, listDate: '2026-12-24');
        noDate = officialSourceLine(c, file);
        return const SizedBox();
      })));
      expect(damSrc, startsWith('Source: DAM, '));
      expect(damSrc, contains('Dec 20'));   // the row's own date, not the list's
      expect(fileSrc, startsWith('Source: TCB, '));
      expect(fileSrc, contains('Dec 24'));
      expect(noDate, isEmpty);              // never a made-up date
    });
  });

  group('N-3 contract AI card (key-seam gated)', () {
    tearDown(() => debugShowKeySeams = null);

    Future<void> openAndAnalyze(WidgetTester tester, _CaApi api) async {
      tester.view.physicalSize = const Size(1080, 2400);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      final s = AppState();
      s.api = api;
      s.user = AppUser(id: 1, name: 'Rina', phone: '01712345678', email: '',
          autonomyLevel: 2, language: 'en');
      s.locale = const Locale('en');
      s.loading = false;
      await tester.pumpWidget(ChangeNotifierProvider<AppState>.value(
        value: s,
        child: MaterialApp(
          locale: const Locale('en'),
          theme: AssistoTheme.light,
          supportedLocales: AppLocalizations.supportedLocales,
          localizationsDelegates: const [
            AppLocalizations.delegate,
            GlobalMaterialLocalizations.delegate,
            GlobalWidgetsLocalizations.delegate,
            GlobalCupertinoLocalizations.delegate,
          ],
          home: const ContractAnalyzerScreen(),
        ),
      ));
      await _settle(tester);
      await tester.enterText(find.byType(TextField).at(1),
          'This agreement shall renew automatically every year. A late fee of Tk 500 a day applies.');
      // the Analyze button (the tab has the same word, without the icon)
      await tester.tap(find.byIcon(Icons.search_rounded).first);
      await _settle(tester);
    }

    testWidgets('hidden without the gate', (tester) async {
      await openAndAnalyze(tester, _CaApi([]));
      expect(find.byKey(const Key('ca-deeper-ai')), findsNothing);
    });

    testWidgets('quote -> confirm -> answer with the notice on top', (tester) async {
      debugShowKeySeams = true;
      final api = _CaApi([
        {'ai_state': 'quote', 'credits_needed': 10, 'pages': 1},
        {'ai_state': 'used', 'charged': 10, 'text': '$_notice\n\nSummary: medium risk.'},
      ]);
      await openAndAnalyze(tester, api);
      final t = lookupAppLocalizations(const Locale('en'));
      final card = find.byKey(const Key('ca-deeper-ai'));
      await tester.ensureVisible(card);
      expect(find.text(t.caDeeperBody), findsOneWidget);   // honest: OCR later
      expect(t.caDeeperBody, contains('OCR'));
      await tester.tap(card);
      await _settle(tester);
      expect(api.bodies.first['dry_run'], isTrue);
      expect(find.text(t.caAiRun('10')), findsOneWidget);
      await tester.tap(find.text(t.continueLabel));
      await _settle(tester);
      expect(api.bodies.length, 2);
      expect(api.bodies[1].containsKey('dry_run'), isFalse);
      expect(api.bodies[1]['expected_credits'], 10);   // nai-3: never above the shown price
      final answer = tester.widget<SelectableText>(find.byKey(const Key('ca-deeper-answer')));
      expect(answer.data, startsWith(_notice));
    });

    testWidgets('cut reply: complete part + Continue from the cut point', (tester) async {
      debugShowKeySeams = true;
      final api = _CaApi([
        {'ai_state': 'quote', 'credits_needed': 10},
        {'ai_state': 'cut', 'charged': 0, 'text': '$_notice\n\nSummary: medium risk.',
         'continue_after': 'Summary: medium risk.', 'continue_credits': 14,
         'message': 'The answer stopped at its length limit — no credits were used.'},
        {'ai_state': 'used', 'charged': 10, 'text': '## Late fee\nAsk for a cap.'},
      ]);
      await openAndAnalyze(tester, api);
      final t = lookupAppLocalizations(const Locale('en'));
      await tester.ensureVisible(find.byKey(const Key('ca-deeper-ai')));
      await tester.tap(find.byKey(const Key('ca-deeper-ai')));
      await _settle(tester);
      await tester.tap(find.text(t.continueLabel));
      await _settle(tester);
      expect(find.byKey(const Key('ca-deeper-note')), findsOneWidget);
      final more = find.byKey(const Key('ca-deeper-continue'));
      await tester.ensureVisible(more);
      await tester.tap(more);
      await _settle(tester);
      expect(api.bodies.last['continue_after'], 'Summary: medium risk.');
      expect(api.bodies.last['expected_credits'], 14);  // the price the cut message named
      final answer = tester.widget<SelectableText>(find.byKey(const Key('ca-deeper-answer')));
      expect(answer.data, contains('Summary: medium risk.'));
      expect(answer.data, contains('Ask for a cap.'));
      expect(find.byKey(const Key('ca-deeper-continue')), findsNothing);
    });

    testWidgets('no key: the server message, nothing else', (tester) async {
      debugShowKeySeams = true;
      final api = _CaApi([
        {'ai_state': 'no_key', 'message': 'AI is not connected yet — no credits were used.'},
      ]);
      await openAndAnalyze(tester, api);
      await tester.ensureVisible(find.byKey(const Key('ca-deeper-ai')));
      await tester.tap(find.byKey(const Key('ca-deeper-ai')));
      await _settle(tester);
      expect(find.text('AI is not connected yet — no credits were used.'), findsOneWidget);
      expect(find.byKey(const Key('ca-deeper-answer')), findsNothing);
      expect(api.bodies.length, 1);
    });

    // nai-3: price before use — 409 price_changed, 402 / short balance
    testWidgets('409 price_changed: the server message, no answer, the next tap shows the new price',
        (tester) async {
      debugShowKeySeams = true;
      const changed = 'The price has changed — it now needs 18 credits. No credits were used.';
      final api = _CaApi([
        {'ai_state': 'quote', 'credits_needed': 10, 'enough': true},
        {'_status': 409, 'ai_state': 'price_changed', 'reason': 'price_changed',
         'credits_needed': 18, 'charged': 0, 'message': changed},
        {'ai_state': 'quote', 'credits_needed': 18, 'enough': true},
      ]);
      await openAndAnalyze(tester, api);
      final t = lookupAppLocalizations(const Locale('en'));
      final card = find.byKey(const Key('ca-deeper-ai'));
      await tester.ensureVisible(card);
      await tester.tap(card);
      await _settle(tester);
      await tester.tap(find.text(t.continueLabel));
      await _settle(tester);
      expect(api.bodies[1]['expected_credits'], 10);
      expect(find.text(changed), findsOneWidget);
      expect(find.byKey(const Key('ca-deeper-answer')), findsNothing);
      await tester.ensureVisible(card);
      await tester.tap(card);                          // tap again -> a fresh quote
      await _settle(tester);
      expect(api.bodies[2]['dry_run'], isTrue);
      expect(find.text(t.caAiRun('18')), findsOneWidget);
    });

    testWidgets('402 credits: the buy-credits sheet, then the quote runs again once',
        (tester) async {
      debugShowKeySeams = true;
      final offers = <String>[];
      CreditsOut.debugOffer = (context, {required screen, required draftKept}) async {
        offers.add(screen);
        return true;                                   // credits landed
      };
      addTearDown(() => CreditsOut.debugOffer = null);
      const short = 'This analysis needs 16 credits — your balance is too low.';
      final api = _CaApi([
        {'ai_state': 'quote', 'credits_needed': 16, 'enough': true},
        {'_status': 402, 'ai_state': 'credits', 'reason': 'credits', 'credits_needed': 16,
         'charged': 0, 'message': short},
        {'ai_state': 'quote', 'credits_needed': 16, 'enough': true},
      ]);
      await openAndAnalyze(tester, api);
      final t = lookupAppLocalizations(const Locale('en'));
      final card = find.byKey(const Key('ca-deeper-ai'));
      await tester.ensureVisible(card);
      await tester.tap(card);
      await _settle(tester);
      await tester.tap(find.text(t.continueLabel));
      await _settle(tester);
      expect(offers, ['contract']);
      expect(api.bodies.length, 3);                    // quoted again after the top-up
      expect(api.bodies[2]['dry_run'], isTrue);
      expect(find.text(t.caAiRun('16')), findsOneWidget);
      expect(find.byKey(const Key('ca-deeper-answer')), findsNothing);
    });

    testWidgets('quote says the balance is short: no run, the sheet; cancelled = nothing else',
        (tester) async {
      debugShowKeySeams = true;
      var offered = 0;
      CreditsOut.debugOffer = (context, {required screen, required draftKept}) async {
        offered++;
        return false;                                  // the user closed the sheet
      };
      addTearDown(() => CreditsOut.debugOffer = null);
      const short = 'This analysis needs 16 credits — your balance is too low.';
      final api = _CaApi([
        {'ai_state': 'quote', 'credits_needed': 16, 'enough': false, 'balance': 3,
         'message': short},
      ]);
      await openAndAnalyze(tester, api);
      final t = lookupAppLocalizations(const Locale('en'));
      final card = find.byKey(const Key('ca-deeper-ai'));
      await tester.ensureVisible(card);
      await tester.tap(card);
      await _settle(tester);
      expect(offered, 1);
      expect(api.bodies.length, 1);                    // never the paid call
      expect(find.text(t.caAiRun('16')), findsNothing);
      expect(find.text(short), findsOneWidget);
    });
  });
}

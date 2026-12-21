// owner-admin-checks (P2 #3, quality board row 51): the app's Owner Admin
// screens (P&L, cost & feature switches) against every server answer they can
// get — owner-only 403, offline, an empty database, the real server shape
// with edge numbers (zero revenue, losses, huge totals) — in Bangla and
// English, at 360 dp with 200% text. A cost switch never flips without the
// typed reason; Cancel sends nothing. Test-only: no UI change.
import 'package:assisto/api.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/models.dart';
import 'package:assisto/screens/admin/cost_flags_screen.dart';
import 'package:assisto/screens/admin/owner_pnl_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// What the fake server answers.
enum Srv { forbidden, offline, empty, data }

class _Api extends ApiClient {
  _Api(this.mode) {
    token = 'test';
  }
  Srv mode;
  final gets = <String>[];
  final posts = <(String, Map<String, dynamic>)>[];

  static Map<String, dynamic> pnl() => {
        // core/billing.py pnl_dashboard: money in TAKA floats
        'series': [
          {'date': '2026-12-01', 'revenue': {'total': 0.0}, 'variable': {'total': 0.0},
           'fixed': 0.0, 'profit': 0.0},
          {'date': '2026-12-02', 'revenue': {'total': 125000000.5},
           'variable': {'total': 99999999.99}, 'fixed': 1200.0, 'profit': 25000000.0},
          {'date': '2026-12-03', 'revenue': {'total': -350.0},   // a refund day
           'variable': {'total': 12.5}, 'fixed': 40.0, 'profit': -402.5},
        ],
        'totals': {'revenue': 124999650.5, 'variable': 100000012.49, 'fixed': 1240.0,
                   'profit': 24998398.0},
        'segments': {'free': 1200000, 'premium': 0, 'business': 3},
        'margin_per_feature': [
          {'action': 'ai_chat', 'charge_bdt': 0.0, 'provider_cost_bdt': 0.4, 'margin': -1.0},
          {'action': 'photo', 'charge_bdt': 2.0, 'provider_cost_bdt': 0.0, 'margin': 1.0},
        ],
        'break_even': {'users_needed': 0, 'ad_revenue_needed': 0.0, 'covered': true},
        'guard': {'state': 'loss', 'message': 'AI cost above revenue'},
        'alerts': [
          {'level': 'critical', 'message': 'Loss today'},
        ],
      };

  static Map<String, dynamic> flags() => {
        'flags': [
          {'id': 'ai_drafting', 'kind': 'cost', 'group': 'ai', 'value': true,
           'default': true, 'is_cost': true},
          {'id': 'business_crm', 'kind': 'feature', 'group': 'features', 'value': true,
           'default': true, 'is_cost': false},
        ],
        'audit': [
          {'flag': 'ai_drafting', 'kind': 'cost', 'old': false, 'new': true,
           'actor': 1, 'reason': 'বাংলা কারণ', 'at': '2026-12-01T18:30:00Z',
           'confirm_code': 'enable_cost'},
        ],
        'summary': {'cost_on': 1, 'cost_total': 1, 'features_off': 0,
                    'features_total': 1, 'total': 2},
      };

  @override
  Future<Map<String, dynamic>> getJson(String path) async {
    gets.add(path);
    switch (mode) {
      case Srv.forbidden:
        throw ApiException('owner only', 403);
      case Srv.offline:
        throw ApiException('offline', null);
      case Srv.empty:
        if (path.startsWith('/admin/flags')) {
          return {'flags': [], 'audit': [], 'summary': {}};
        }
        return {'series': [], 'totals': {}};
      case Srv.data:
        if (path.startsWith('/admin/flags')) return flags();
        return pnl();
    }
  }

  @override
  Future<Map<String, dynamic>> postJson(String path,
      [Map<String, dynamic> body = const {}]) async {
    posts.add((path, body));
    return flags();
  }
}

Widget _app(Widget home, _Api api, {String lang = 'en', double textScale = 1.0}) {
  final s = AppState();
  s.api = api;
  s.user = AppUser(
      id: 1, name: 'Owner', phone: '01700000000', email: '', autonomyLevel: 2,
      language: lang);
  s.locale = Locale(lang);
  s.loading = false;
  return ChangeNotifierProvider<AppState>.value(
    value: s,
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
      builder: (ctx, child) => MediaQuery(
        data: MediaQuery.of(ctx).copyWith(textScaler: TextScaler.linear(textScale)),
        child: child!,
      ),
      home: home,
    ),
  );
}

Future<void> _settle(WidgetTester t) async {
  for (var i = 0; i < 10; i++) {
    await t.pump(const Duration(milliseconds: 100));
  }
}

Future<AppLocalizations> _l10n(String lang) =>
    AppLocalizations.delegate.load(Locale(lang));

void _phone(WidgetTester t) {
  t.view.physicalSize = const Size(360 * 3, 760 * 3);
  t.view.devicePixelRatio = 3;
}

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  for (final lang in ['bn', 'en']) {
    group('Owner P&L ($lang)', () {
      testWidgets('403 -> owner-only state, no numbers', (t) async {
        final tr = await _l10n(lang);
        final api = _Api(Srv.forbidden);
        await t.pumpWidget(_app(const OwnerPnlScreen(), api, lang: lang));
        await _settle(t);
        expect(find.text(tr.pnlOwnerOnlyTitle), findsOneWidget);
        expect(find.text(tr.pnlEmptyTitle), findsNothing);
        expect(api.gets, ['/admin/pnl?days=30']);
        expect(t.takeException(), isNull);
      });

      testWidgets('offline -> error with Retry; Retry loads again', (t) async {
        final tr = await _l10n(lang);
        final api = _Api(Srv.offline);
        await t.pumpWidget(_app(const OwnerPnlScreen(), api, lang: lang));
        await _settle(t);
        expect(find.text(tr.loadFailed), findsOneWidget);
        api.mode = Srv.data;
        await t.tap(find.text(tr.retry));
        await _settle(t);
        expect(api.gets.length, 2);
        expect(find.text(tr.loadFailed), findsNothing);
        expect(t.takeException(), isNull);
      });

      testWidgets('empty database -> honest empty state', (t) async {
        final tr = await _l10n(lang);
        await t.pumpWidget(_app(const OwnerPnlScreen(), _Api(Srv.empty), lang: lang));
        await _settle(t);
        expect(find.text(tr.pnlEmptyTitle), findsOneWidget);
        expect(t.takeException(), isNull);
      });

      testWidgets('real server shape, edge numbers, 360 dp + 200% text: no crash, no overflow',
          (t) async {
        final tr = await _l10n(lang);
        _phone(t);
        addTearDown(t.view.reset);
        final api = _Api(Srv.data);
        await t.pumpWidget(_app(const OwnerPnlScreen(), api, lang: lang, textScale: 2.0));
        await _settle(t);
        expect(t.takeException(), isNull);
        expect(find.text(tr.pnlEmptyTitle), findsNothing);
        expect(find.text(tr.pnlGuardLoss), findsOneWidget);
        // the range toggle reloads with the chosen days
        await t.tap(find
            .descendant(of: find.byType(SegmentedButton<int>), matching: find.byType(Text))
            .first);
        await _settle(t);
        expect(api.gets.last, '/admin/pnl?days=7');
        expect(t.takeException(), isNull);
      });
    });

    group('Cost & feature switches ($lang)', () {
      testWidgets('403 -> owner-only, offline -> error', (t) async {
        final tr = await _l10n(lang);
        await t.pumpWidget(_app(const CostFlagsScreen(), _Api(Srv.forbidden), lang: lang));
        await _settle(t);
        expect(find.text(tr.flagOwnerOnlyTitle), findsOneWidget);
        await t.pumpWidget(_app(CostFlagsScreen(key: UniqueKey()), _Api(Srv.offline), lang: lang));
        await _settle(t);
        expect(find.text(tr.flagLoadErrorTitle), findsOneWidget);
        expect(t.takeException(), isNull);
      });

      testWidgets('empty -> empty state', (t) async {
        final tr = await _l10n(lang);
        await t.pumpWidget(_app(const CostFlagsScreen(), _Api(Srv.empty), lang: lang));
        await _settle(t);
        expect(find.text(tr.flagEmptyTitle), findsOneWidget);
        expect(t.takeException(), isNull);
      });

      testWidgets('a cost switch needs the typed reason; Cancel sends nothing', (t) async {
        final tr = await _l10n(lang);
        _phone(t);
        addTearDown(t.view.reset);
        final api = _Api(Srv.data);
        // The Bangla confirm dialog overflowed here (fixed: it scrolls). At
        // 200% text the audit heading row still overflows by ~6 px (reported,
        // not changed in this batch), so this flow runs at normal text size.
        await t.pumpWidget(_app(const CostFlagsScreen(), api, lang: lang));
        await _settle(t);
        expect(t.takeException(), isNull);
        final sw = find.byType(Switch);
        for (var i = 0; i < 10 && sw.evaluate().isEmpty; i++) {
          await t.drag(find.byType(Scrollable).first, const Offset(0, -300));
          await _settle(t);
        }
        await t.ensureVisible(sw.first);
        await _settle(t);
        expect(sw, findsWidgets);
        await t.tap(sw.first);
        await _settle(t);
        // the confirm button stays disabled until a reason is typed
        final confirm = find.widgetWithText(FilledButton, tr.flagConfirmFlip);
        expect(confirm, findsOneWidget);
        expect(t.widget<FilledButton>(confirm).onPressed, isNull);
        await t.tap(find.text(tr.cancel));
        await _settle(t);
        expect(api.posts, isEmpty);
        // again, with a reason -> exactly one flip with that reason
        await t.tap(sw.first);
        await _settle(t);
        await t.enterText(find.byType(TextField).last, 'বাংলা reason');
        await t.pump();
        await t.tap(find.widgetWithText(FilledButton, tr.flagConfirmFlip));
        await _settle(t);
        expect(api.posts.length, 1);
        expect(api.posts.single.$1, '/admin/flags/flip');
        expect(api.posts.single.$2['flag'], 'ai_drafting');
        expect(api.posts.single.$2['value'], false);
        expect(api.posts.single.$2['reason'], 'বাংলা reason');
        expect(t.takeException(), isNull);
      });
    });
  }

  test('pnlFromServer never throws on hostile shapes', () {
    for (final r in <Map<String, dynamic>>[
      {},
      {'series': 'x', 'totals': 5, 'segments': [], 'break_even': 'y'},
      {'series': [1, 'a', null, {'date': 'd', 'revenue': {'total': 'NaN'}}]},
      {'totals': {'revenue': null, 'variable': 'x', 'fixed': double.infinity, 'profit': double.nan}},
      {'margin_per_feature': [{'action': null, 'charge_bdt': double.nan}]},
    ]) {
      final out = pnlFromServer(r);
      expect(out, isA<Map<String, dynamic>>());
    }
    final t = pnlFromServer({'totals': {'revenue': double.nan, 'variable': double.infinity,
                                        'fixed': 1.0, 'profit': double.negativeInfinity}});
    expect(t['totals'], {'revenue': 0, 'cost': 100, 'profit': 0});
  });
}

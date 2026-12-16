// e2e-51-38: the owner P&L screen against GET /admin/pnl as the server REALLY
// sends it (core/billing.py pnl_dashboard). Before, the users-per-plan map
// crashed the screen on every owner open (found by af5 on the emulator,
// run 49732175338) and taka amounts were drawn as poisha.
import 'package:assisto/screens/admin/owner_pnl_screen.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  final server = <String, dynamic>{
    'days': 30,
    'series': [
      {
        'date': '2026-12-15',
        'revenue': {'sub': 100.0, 'total': 100.0},
        'variable': {'ai': 12.5, 'total': 12.5},
        'fixed': 50.0,
        'profit': 37.5,
      }
    ],
    'totals': {'revenue': 100.0, 'variable': 12.5, 'fixed': 50.0, 'profit': 37.5},
    'segments': {'free': 7, 'premium': 2, 'business': 1, 'trial': 0, 'test': 0, 'grants': 0},
    'margin_per_feature': [
      {'action': 'chat_normal', 'credits': 1, 'charge_bdt': 0.5, 'provider_cost_bdt': 0.12, 'margin': 0.76}
    ],
    'break_even': {'daily_cost': 62.5, 'daily_rev': 100.0, 'gap': 0.0, 'users_needed': 0,
      'ad_revenue_needed': 0.0, 'covered': true},
    'guard': {'state': 'ok', 'ratio': null},
  };

  test('server taka floats -> poisha; plan counts kept apart; no type errors', () {
    final d = pnlFromServer(server);
    final s = (d['series'] as List).single as Map;
    expect(s['revenue'], 10000);
    expect(s['cost'], 6250); // variable + fixed
    expect(s['day'], '2026-12-15');
    expect(d['totals'], {'revenue': 10000, 'cost': 6250, 'profit': 3750});
    expect(d['segments'], isEmpty);
    expect((d['plan_users'] as Map)['premium'], 2);
    final m = (d['margin_per_feature'] as List).single as Map;
    expect(m, {'feature': 'chat_normal', 'revenue': 50, 'cost': 12});
    expect((d['break_even'] as Map)['at_break_even'], isTrue);
    // what the screen casts must hold
    expect(d['segments'] is List, isTrue);
  });

  test('a legacy / already-converted payload passes through', () {
    final legacy = {
      'series': [
        {'day': 'x', 'revenue': 5, 'cost': 3}
      ],
      'totals': {'revenue': 5, 'cost': 3, 'profit': 2},
      'segments': [
        {'plan': 'premium', 'revenue': 5, 'cost': 3}
      ],
    };
    final d = pnlFromServer(legacy);
    expect(d['totals'], legacy['totals']);
    expect((d['segments'] as List).single['plan'], 'premium');
    expect((d['series'] as List).single['cost'], 3);
  });
}

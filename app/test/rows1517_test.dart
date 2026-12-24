// rows-15-17 (23 Dec): regressions for the CRM bugs the emulator E2E flow
// cr1 found on the real server.
//  * Team management -> Targets always showed "could not reach Assisto": the
//    server answers {"ok": true, "rows": [...]}, the app read a bare list.
//  * "More" wrapped tools that bring their own title bar in a second one:
//    two titles, two back arrows (Lead capture, After-sale, Team management,
//    Automation rules).
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/crm/crm_advanced_api.dart';
import 'package:assisto/screens/crm/crm_home_screen.dart';
import 'package:assisto/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

import 'fake_api.dart';

class _TargetsApi extends FakeApi {
  final paths = <String>[];
  @override
  Future<Map<String, dynamic>> getJson(String path) async {
    paths.add(path);
    if (path.startsWith('/crm/targets/')) {
      return {
        'ok': true,
        'rows': [
          {'id': 3, 'member': 9, 'member_name': 'Rahim', 'period': '2026-12',
            'target_amount': 50000, 'won_amount': 20000, 'pct': 40, 'target_set': true},
        ],
      };
    }
    return super.getJson(path);
  }
}

void main() {
  test('targets: the server rows are read (not a bare list)', () async {
    final api = _TargetsApi();
    final rows = await CrmAdvApi(api).targets(1, period: '2026-12');
    expect(api.paths.single, '/crm/targets/?org=1&period=2026-12');
    expect(rows.single['member_name'], 'Rahim');
    expect(rows.single['pct'], 40);
  });

  testWidgets('More: a tool with its own title bar gets exactly one', (tester) async {
    await tester.pumpWidget(MaterialApp(
      locale: const Locale('en'),
      theme: AssistoTheme.light,
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      home: Scaffold(
        body: CrmMoreTab(items: [
          (
            icon: Icons.bolt_rounded,
            label: 'Own bar',
            child: Scaffold(appBar: AppBar(title: const Text('Own bar')), body: const Text('own')),
            ownBar: true,
          ),
          (icon: Icons.bar_chart_rounded, label: 'Plain', child: const Text('plain'), ownBar: false),
        ]),
      ),
    ));
    await tester.pump();
    await tester.tap(find.text('Own bar'));
    await tester.pumpAndSettle();
    expect(find.byType(AppBar), findsOneWidget);
    expect(find.byType(BackButton), findsOneWidget);
    await tester.pageBack();
    await tester.pumpAndSettle();
    await tester.tap(find.text('Plain'));
    await tester.pumpAndSettle();
    expect(find.widgetWithText(AppBar, 'Plain'), findsOneWidget);
    expect(find.text('plain'), findsOneWidget);
  });
}

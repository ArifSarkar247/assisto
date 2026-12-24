// h3-rel row 15 (CRM, reliability): a message to several customers is
// sent ONCE per card.
//
// Found 24 Dec (failed before the fix):
// 1. Assisto SMS on a bulk card carried no send id: an answer lost on a weak
//    network, then Try again, was a NEW send for the server (it refused with
//    "no more SMS today" while the customer had the SMS) — now every try of
//    one card carries the same id.
// 2. Two quick taps on "Assisto SMS" opened two confirm dialogs (two sends
//    once both were confirmed).
// 3. "Opened in WhatsApp" was logged without an id (a double log on retry).
import 'dart:io';

import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/models.dart';
import 'package:assisto/screens/crm/crm_bulk_send_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'fake_api.dart';

class _Api extends FakeApi {
  _Api() : super(lang: 'en');
  final posts = <String, List<Map<String, dynamic>>>{};
  int failSms = 0; // the next N /send/sms answers are lost (network)

  @override
  Future<Map<String, dynamic>> postJson(String path, [Map<String, dynamic> body = const {}]) async {
    final p = path.split('?').first;
    posts.putIfAbsent(p, () => []).add(Map<String, dynamic>.from(body));
    if (p == '/crm/send/sms' && failSms > 0) {
      failSms--;
      throw const SocketException('connection reset after the server sent it');
    }
    return super.postJson(path, body);
  }
}

Future<AppLocalizations> _pump(WidgetTester tester, Widget screen, _Api api) async {
  SharedPreferences.setMockInitialValues({});
  tester.view.physicalSize = const Size(1080, 2400);
  tester.view.devicePixelRatio = 2.5;
  addTearDown(tester.view.reset);
  final s = AppState()
    ..api = api
    ..user = AppUser(
      id: 1,
      name: 'Me',
      phone: '01712345678',
      email: '',
      autonomyLevel: 2,
      language: 'en',
    )
    ..locale = const Locale('en')
    ..loading = false;
  await tester.pumpWidget(
    ChangeNotifierProvider<AppState>.value(
      value: s,
      child: MaterialApp(
        locale: const Locale('en'),
        supportedLocales: AppLocalizations.supportedLocales,
        localizationsDelegates: const [
          AppLocalizations.delegate,
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        theme: AssistoTheme.light,
        home: screen,
      ),
    ),
  );
  await tester.pumpAndSettle();
  return AppLocalizations.of(tester.element(find.byWidget(screen)));
}

const _screen = CrmBulkSendScreen(
  customers: [
    {'phone_key': '01712345678', 'name': 'Karim Mia'},
  ],
);

void main() {
  testWidgets('Try again after a lost answer = the same SMS (same send id)', (tester) async {
    final api = _Api()..failSms = 1;
    final t = await _pump(tester, _screen, api);
    await tester.tap(find.text(t.c100BulkMakeCards));
    await tester.pumpAndSettle();
    final sms = find.text(t.c100WayAssistoShort('1'));
    expect(sms, findsOneWidget);

    await tester.tap(sms);
    await tester.pumpAndSettle();
    await tester.tap(find.text(t.c100SmsSend));
    await tester.pumpAndSettle();
    // the answer was lost: honest failure, the button is back for Try again
    await tester.tap(sms);
    await tester.pumpAndSettle();
    await tester.tap(find.text(t.c100SmsSend));
    await tester.pumpAndSettle();

    final sent = api.posts['/crm/send/sms']!;
    expect(sent.length, 2);
    final id = sent.first['client_id'];
    expect(id, isA<String>());
    expect(RegExp(r'^[A-Za-z0-9._:\-]{8,64}$').hasMatch(id as String), isTrue, reason: id);
    expect(sent.last['client_id'], id); // the server sees ONE send
  });

  testWidgets('two quick taps on Assisto SMS open ONE confirm', (tester) async {
    final api = _Api();
    final t = await _pump(tester, _screen, api);
    await tester.tap(find.text(t.c100BulkMakeCards));
    await tester.pumpAndSettle();
    final sms = find.text(t.c100WayAssistoShort('1'));
    await tester.tap(sms);
    await tester.tap(sms, warnIfMissed: false);
    await tester.pumpAndSettle();
    expect(find.byType(AlertDialog), findsOneWidget);
    await tester.tap(find.text(t.c100SmsSend));
    await tester.pumpAndSettle();
    expect(find.byType(AlertDialog), findsNothing);
    expect(api.posts['/crm/send/sms']!.length, 1);
  });
}

// h3-rel row 45 (invoice design, reliability): Create pressed again after a
// lost answer is the SAME invoice on the server.
//
// Found 24 Dec (failed before the fix): the manual invoice create carried no
// id — Try again after a weak-network timeout (the server HAD saved it) made
// a second invoice with the next number (SV-0002 for one job).
import 'dart:io';

import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/models.dart';
import 'package:assisto/screens/business/invoice/new_invoice_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'app_fonts.dart';
import 'fake_api.dart';
import 'fake_invoices.dart';

class _Api extends FakeApi {
  _Api() : super(lang: 'en');
  final creates = <Map<String, dynamic>>[];
  int lose = 1; // the first create's answer is lost

  @override
  Future<Map<String, dynamic>> postJson(String path, [Map<String, dynamic> body = const {}]) async {
    final p = path.split('?').first;
    if (p == '/business/invoices') {
      creates.add(Map<String, dynamic>.from(body));
      if (lose > 0) {
        lose--;
        throw const SocketException('timed out after the server saved it');
      }
      return {
        ...fakeSaleInvoice(template: '${body['template']}'),
        'kind': 'manual',
        'id': 9,
        'number': 'SV-0001',
        'buyer': body['buyer'],
      };
    }
    if (p == '/business/invoice/settings') return fakeInvoiceSettings();
    return super.postJson(path, body);
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  setUpAll(loadAppFonts);

  testWidgets('Try again after a lost answer sends the same invoice id', (tester) async {
    SharedPreferences.setMockInitialValues({});
    tester.view.physicalSize = const Size(1080, 2400);
    tester.view.devicePixelRatio = 2.5;
    addTearDown(tester.view.reset);
    final api = _Api();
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
          home: const NewInvoiceScreen(businessId: 1),
        ),
      ),
    );
    await tester.pumpAndSettle();
    final list = find.byType(Scrollable).first;
    await tester.enterText(find.byKey(const ValueKey('inv-client-name')), 'Nadia Rahman');
    await tester.scrollUntilVisible(
      find.byKey(const ValueKey('inv-line-desc-0')),
      200,
      scrollable: list,
    );
    await tester.enterText(find.byKey(const ValueKey('inv-line-desc-0')), 'Tax filing');
    await tester.enterText(find.byKey(const ValueKey('inv-line-unit-0')), '5000');
    await tester.scrollUntilVisible(
      find.byKey(const ValueKey('inv-create')),
      300,
      scrollable: list,
    );
    await tester.tap(find.byKey(const ValueKey('inv-create')));
    await tester.pumpAndSettle();
    // honest error shown; the form stays -> Create again (the error snack bar
    // sits over the bottom button: the user waits for it to go)
    expect(find.byType(SnackBar), findsOneWidget);
    ScaffoldMessenger.of(tester.element(find.byType(NewInvoiceScreen))).hideCurrentSnackBar();
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(
      find.byKey(const ValueKey('inv-create')),
      300,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.byKey(const ValueKey('inv-create')));
    await tester.pumpAndSettle();

    expect(api.creates.length, 2);
    final id = api.creates.first['client_id'];
    expect(id, isA<String>()); // before: no id at all
    expect(RegExp(r'^[A-Za-z0-9._:\-]{8,64}$').hasMatch(id as String), isTrue, reason: id);
    expect(api.creates.last['client_id'], id); // the server sees ONE invoice
    expect(find.byKey(const ValueKey('inv-share-pdf')), findsOneWidget); // the paper opens
  });
}

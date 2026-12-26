// vehicle-sale (mockup 84; owner yes with conditions inbox 031): seller and
// buyer pages over a fake source. Both sides confirm; the seller is warned
// before and told after that live location / alerts / engine cut-off are
// gone; both see a dated record; the buyer checks the label for cut-off.
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/api.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/vehicle/vehicle_sale_screens.dart';

class _Fake implements VehicleSaleSource {
  String state = 'open';
  final calls = <String>[];
  Object? acceptError;
  String labelOk = '643809';

  Map<String, dynamic> _sale(String role) => {
        'id': 7,
        'state': state,
        'role': role,
        'tracker_id': role == 'buyer' || state != 'accepted' ? 11 : null,
        'buyer_name': role == 'seller' ? 'Karim' : '',
        'seller_name': role == 'buyer' ? 'Rahim' : '',
        if (role == 'seller' && state == 'open') 'code': 'K7P4QXW2',
        if (role == 'seller' && state == 'open') 'token': 'tok-123',
        'buyer_gets': 'Vehicle, tracker, live location — from the handover',
        'buyer_does_not_get': "The seller's past trips, drivers, reports",
        'seller_loses': 'At the handover you lose live location, alerts and engine cut-off.',
        'cutoff_note': 'Engine cut-off turns on only after the buyer checks the label',
        if (state == 'accepted') 'record': 'Handed over on 26 Dec 2026, 10:15',
        if (state == 'accepted' && role == 'buyer') 'cut_verified': false,
      };

  String role = 'seller';

  @override
  Future<Map<String, dynamic>> start(int trackerId) async {
    calls.add('start:$trackerId');
    return _sale('seller');
  }

  @override
  Future<Map<String, dynamic>> get(int saleId) async => _sale(role);

  @override
  Future<Map<String, dynamic>> accept(String code) async {
    calls.add('accept:$code');
    if (acceptError != null) throw acceptError!;
    state = 'buyer_ok';
    return _sale('buyer');
  }

  @override
  Future<Map<String, dynamic>> confirm(int saleId) async {
    calls.add('confirm:$saleId');
    state = 'accepted';
    return _sale('seller');
  }

  @override
  Future<Map<String, dynamic>> cancel(int saleId) async {
    calls.add('cancel:$saleId');
    state = 'cancelled';
    return {};
  }

  @override
  Future<List<Map<String, dynamic>>> mine() async => [_sale(role)];

  @override
  Future<Map<String, dynamic>> cutVerify(int trackerId, String labelTail) async {
    calls.add('verify:$trackerId:$labelTail');
    if (labelTail != labelOk) throw ApiException('bad_label', 400, null, 'bad_label');
    return {'ok': true};
  }
}

Widget _app(Widget home, {String lang = 'en', bool dark = false, double scale = 1}) => MaterialApp(
      locale: Locale(lang),
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      theme: AssistoTheme.light,
      darkTheme: AssistoTheme.dark,
      themeMode: dark ? ThemeMode.dark : ThemeMode.light,
      builder: (ctx, w) =>
          MediaQuery(data: MediaQuery.of(ctx).copyWith(textScaler: TextScaler.linear(scale)), child: w!),
      home: home,
    );

void main() {
  testWidgets('seller: code + QR, buyer appears, warned, confirms, told what is lost', (tester) async {
    final f = _Fake();
    await tester.pumpWidget(_app(VehicleSellScreen(source: f, trackerId: 11, pollEvery: null)));
    await tester.pumpAndSettle();
    expect(f.calls, ['start:11']);
    expect(find.text('K7P4 QXW2'), findsOneWidget);
    expect(find.byKey(const ValueKey('vs-confirm')), findsNothing); // nothing to confirm before the buyer
    // the buyer confirms on their phone
    f.state = 'buyer_ok';
    final st = tester.state(find.byType(VehicleSellScreen)) as dynamic;
    await st.refresh();
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('vs-buyer-ready')), findsOneWidget);
    expect(find.textContaining('Karim'), findsOneWidget);
    await tester.tap(find.byKey(const ValueKey('vs-confirm')));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('vs-confirm-warning')), findsOneWidget);
    expect(find.textContaining('lose live location, alerts and engine cut-off'), findsWidgets);
    await tester.tap(find.byKey(const ValueKey('vs-confirm-yes')));
    await tester.pumpAndSettle();
    expect(f.calls.last, 'confirm:7');
    expect(find.byKey(const ValueKey('vs-record')), findsOneWidget);
    expect(find.textContaining('Handed over on 26 Dec 2026'), findsOneWidget);
    expect(find.byKey(const ValueKey('vs-seller-lost')), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('seller: "Not now" in the warning keeps the vehicle', (tester) async {
    final f = _Fake()..state = 'buyer_ok';
    await tester.pumpWidget(_app(VehicleSellScreen(source: f, trackerId: 11, pollEvery: null)));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('vs-confirm')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Not now'));
    await tester.pumpAndSettle();
    expect(f.calls.where((c) => c.startsWith('confirm')), isEmpty);
  });

  testWidgets('buyer: code -> waits for the seller -> record -> label check for cut-off', (tester) async {
    final f = _Fake()..role = 'buyer';
    await tester.pumpWidget(_app(VehicleReceiveScreen(source: f, pollEvery: null)));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const ValueKey('vs-code-input')), 'k7p4qxw2');
    await tester.tap(find.byKey(const ValueKey('vs-accept')));
    await tester.pumpAndSettle();
    expect(f.calls, ['accept:k7p4qxw2']);
    expect(find.byKey(const ValueKey('vs-wait-seller')), findsOneWidget);
    // the seller confirms
    f.state = 'accepted';
    final st = tester.state(find.byType(VehicleReceiveScreen)) as dynamic;
    await st.refresh();
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('vs-record')), findsOneWidget);
    await tester.enterText(find.byKey(const ValueKey('vs-label-input')), '111111');
    await tester.tap(find.byKey(const ValueKey('vs-label-check')));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('vs-label-error')), findsOneWidget);
    await tester.enterText(find.byKey(const ValueKey('vs-label-input')), '643809');
    await tester.tap(find.byKey(const ValueKey('vs-label-check')));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('vs-label-ok')), findsOneWidget);
    expect(find.textContaining('never on a moving vehicle'), findsOneWidget);
  });

  testWidgets('buyer: a blocked transfer shows the honest reason', (tester) async {
    final f = _Fake()
      ..role = 'buyer'
      ..acceptError = ApiException('recent_theft_signal', 423, null, 'recent_theft_signal');
    await tester.pumpWidget(_app(VehicleReceiveScreen(source: f, pollEvery: null)));
    await tester.enterText(find.byKey(const ValueKey('vs-code-input')), 'K7P4QXW2');
    await tester.tap(find.byKey(const ValueKey('vs-accept')));
    await tester.pumpAndSettle();
    expect(find.textContaining('theft-like signal'), findsOneWidget);
  });

  testWidgets('Bangla, dark, 200% text: no overflow on both pages', (tester) async {
    await tester.binding.setSurfaceSize(const Size(360, 800));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    final f = _Fake()..state = 'buyer_ok';
    await tester.pumpWidget(_app(VehicleSellScreen(source: f, trackerId: 11, pollEvery: null),
        lang: 'bn', dark: true, scale: 2));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    final g = _Fake()..role = 'buyer';
    await tester.pumpWidget(_app(VehicleReceiveScreen(source: g, pollEvery: null), lang: 'bn', dark: true, scale: 2));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
  });
}

// shop-offers (mockup 80; owner yes with conditions inbox 031): public shop
// offers + the shop owner's page, over a fake source. No Boost row; Report;
// Copy; nearby-first ONLY when the location permission was already granted
// (the lookup is injected; the page never asks); only verified shops post.
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/api.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/mktengine/shop_offers_screens.dart';
import 'package:assisto/theme.dart';

class _Fake implements ShopOffersSource {
  bool verified = true;
  final reports = <int>[];
  final published = <Map<String, dynamic>>[];
  String? lastDivision;
  Object? publishError;

  static Map<String, dynamic> offer(int id, String code) => {
        'id': id,
        'kind': 'shop',
        'shop': 'Rahim Store',
        'area': 'Mirpur 10',
        'title': '10% off all vegetables',
        'code': code,
        'terms': '10% off · until 31 Jan',
        'ends_text': 'Ends 31 Jan',
        'source': "Shop's own offer · checked 26 Dec",
        'state': 'live',
      };

  @override
  Future<Map<String, dynamic>> feed({String division = '', String category = ''}) async {
    lastDivision = division;
    return {'offers': [offer(1, 'RAHIM10')], 'reason': 'ok'};
  }

  @override
  Future<Map<String, dynamic>> report(int id) async {
    reports.add(id);
    return {'ok': true, 'counted': true};
  }

  @override
  Future<Map<String, dynamic>> mine() async =>
      {'offers': verified ? [offer(5, 'SHEET50')] : [], 'verified': verified, 'max_live': 5};

  @override
  Future<List<Map<String, dynamic>>> myCodes() async => [
        {'id': 9, 'code': 'SHEET50', 'status': 'live', 'expires_at': '2027-01-31T17:59:59Z', 'terms': '৳50 off'},
        {'id': 10, 'code': 'OLD5', 'status': 'expired', 'expires_at': '2026-12-01T17:59:59Z', 'terms': ''},
        {'id': 11, 'code': 'NOEND', 'status': 'live', 'expires_at': null, 'terms': ''},
      ];

  @override
  Future<Map<String, dynamic>> publish(int codeId, Map<String, dynamic> body) async {
    if (publishError != null) throw publishError!;
    published.add({'code': codeId, ...body});
    return {'offer': offer(6, 'SHEET50')};
  }

  @override
  Future<Map<String, dynamic>> stop(int offerId) async => {'ok': true, 'state': 'stopped'};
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

Future<String?> _noLocation() async => null;
Future<String?> _sylhet() async => 'sylhet';

void main() {
  test('nearest division is rough and phone-side', () {
    expect(nearestDivision(23.78, 90.36), 'dhaka');
    expect(nearestDivision(24.90, 91.86), 'sylhet');
    expect(nearestDivision(22.34, 91.80), 'chattogram');
  });

  testWidgets('no permission already granted: no division sent, no nearby line', (tester) async {
    final f = _Fake();
    await tester.pumpWidget(_app(ShopOffersScreen(source: f, division: _noLocation)));
    await tester.pumpAndSettle();
    expect(f.lastDivision, '');
    expect(find.byKey(const ValueKey('so-near-first')), findsNothing);
    expect(find.text('RAHIM10'), findsOneWidget);
    expect(find.textContaining('Boost'), findsNothing); // owner: no Boost row at all
  });

  testWidgets('permission already granted: only the division is sent, nearby line shown', (tester) async {
    final f = _Fake();
    await tester.pumpWidget(_app(ShopOffersScreen(source: f, division: _sylhet)));
    await tester.pumpAndSettle();
    expect(f.lastDivision, 'sylhet');
    expect(find.byKey(const ValueKey('so-near-first')), findsOneWidget);
  });

  testWidgets('copy the code and report the offer (with a confirm)', (tester) async {
    final copied = <String>[];
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform, (call) async {
      if (call.method == 'Clipboard.setData') copied.add((call.arguments as Map)['text'] as String);
      return null;
    });
    addTearDown(() => tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform, null));
    final f = _Fake();
    await tester.pumpWidget(_app(ShopOffersScreen(source: f, division: _noLocation)));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('so-copy-1')));
    await tester.pumpAndSettle();
    expect(copied, ['RAHIM10']);
    await tester.tap(find.byKey(const ValueKey('so-report-1')));
    await tester.pumpAndSettle();
    expect(f.reports, isEmpty); // nothing before the confirm
    await tester.tap(find.byKey(const ValueKey('so-report-yes')));
    await tester.pumpAndSettle();
    expect(f.reports, [1]);
    expect(find.text('Thanks — report received.'), findsOneWidget);
  });

  testWidgets('unverified shop: honest note and no Post button', (tester) async {
    final f = _Fake()..verified = false;
    await tester.pumpWidget(_app(MyShopOffersScreen(source: f)));
    await tester.pumpAndSettle();
    expect(find.textContaining('Only verified shops can post offers'), findsOneWidget);
    expect(find.byKey(const ValueKey('so-post')), findsNothing);
  });

  testWidgets('verified shop posts one of its live codes with an end date', (tester) async {
    final f = _Fake();
    await tester.pumpWidget(_app(MyShopOffersScreen(source: f)));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('so-post')));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const ValueKey('so-title')), '৳50 off shawls');
    await tester.tap(find.byKey(const ValueKey('so-publish')));
    await tester.pumpAndSettle();
    expect(f.published.single['code'], 9); // only live codes WITH an end date are offered
    expect(f.published.single['title'], '৳50 off shawls');
    expect(f.published.single['division'], 'dhaka');
  });

  testWidgets('server refusal shows the server sentence', (tester) async {
    final f = _Fake()
      ..publishError = ApiException('has_phone', 400, null, 'has_phone',
          {'reason': 'has_phone', 'detail': 'No phone numbers in an offer — buyers contact you inside Assisto.'});
    await tester.pumpWidget(_app(PostShopOfferScreen(source: f)));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const ValueKey('so-title')), 'call 01711223344');
    await tester.tap(find.byKey(const ValueKey('so-publish')));
    await tester.pumpAndSettle();
    expect(find.textContaining('No phone numbers'), findsOneWidget);
  });

  testWidgets('Bangla, dark, 200% text: no overflow', (tester) async {
    await tester.binding.setSurfaceSize(const Size(360, 800));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    await tester.pumpWidget(_app(ShopOffersScreen(source: _Fake(), division: _sylhet), lang: 'bn', dark: true, scale: 2));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    await tester.pumpWidget(_app(PostShopOfferScreen(source: _Fake()), lang: 'bn', dark: true, scale: 2));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
  });
}

// farm-listing + feed (mockup 83; owner yes with conditions inbox 031):
// the feed calculator is hidden until a complete, dated DLS table is in (and
// never shows a placeholder); listings show an area only; a phone number
// appears only on an accepted request.
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/farmer/farmer_market_screen.dart';
import 'package:assisto/theme.dart';

class _Fake implements FarmSource {
  bool feedOn = false;
  bool accepted = false;
  final contacts = <String>[];
  final created = <Map<String, dynamic>>[];

  @override
  Future<Map<String, dynamic>> meta() async => {
        'divisions': ['dhaka', 'rajshahi'],
        'districts': [
          {'code': 'bogura', 'name': 'Bogura'},
          {'code': 'dhaka', 'name': 'Dhaka'},
        ],
        'feed_guide': feedOn
            ? {
                'available': true,
                'source': 'TEST FIXTURE',
                'date': '2026-01-01',
                'animals': [
                  {'key': 'cow', 'label': 'Cow'}
                ]
              }
            : {'available': false},
      };

  @override
  Future<List<Map<String, dynamic>>> damPrices() async => [];

  @override
  Future<List<Map<String, dynamic>>> listings({String division = '', String kind = ''}) async => [
        {
          'id': 1,
          'kind': 'animal',
          'title': 'Local cow, 2 years',
          'qty_text': '1',
          'price_text': 'Price: ৳85,000',
          'division': 'rajshahi',
          'district': 'bogura',
          'district_name': 'Bogura',
          'mine': false,
        }
      ];

  @override
  Future<List<Map<String, dynamic>>> mine() async => [];

  @override
  Future<Map<String, dynamic>> create(Map<String, dynamic> body) async {
    created.add(body);
    return {'listing': body};
  }

  @override
  Future<Map<String, dynamic>> close(int id, String how) async => {'ok': true};

  @override
  Future<Map<String, dynamic>> contact(int id, String note) async {
    contacts.add('$id|$note');
    return {'request': {'id': 5}};
  }

  @override
  Future<Map<String, dynamic>> report(int id) async => {'ok': true};

  @override
  Future<Map<String, dynamic>> requests() async => {
        'incoming': [],
        'outgoing': contacts.isEmpty
            ? []
            : [
                {
                  'id': 5,
                  'state': accepted ? 'accepted' : 'pending',
                  'incoming': false,
                  'listing': {'id': 1, 'title': 'Local cow, 2 years', 'kind': 'animal'},
                  'name': 'Karim',
                  if (accepted) 'phone': '01711000000',
                }
              ],
      };

  @override
  Future<Map<String, dynamic>> act(int requestId, String action) async => {'request': {}};

  @override
  Future<Map<String, dynamic>> feed(String animal, String weight, String milk) async => {
        'ok': true,
        'source': 'TEST FIXTURE',
        'date': '2026-01-01',
        'items': [
          {'key': 'straw', 'label': 'Straw', 'kg': 3.0}
        ],
      };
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
  testWidgets('no DLS table: the feed calculator is hidden, no placeholder anywhere', (tester) async {
    await tester.pumpWidget(_app(FarmerMarketScreen(source: _Fake())));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('fm-feed-card')), findsNothing);
    expect(find.textContaining('['), findsNothing); // never "[from the guide]"-style placeholders
    expect(find.byKey(const ValueKey('fm-no-dam')), findsOneWidget); // honest: no DAM prices yet
  });

  testWidgets('with a complete dated table: calculator shows amounts + source and date', (tester) async {
    await tester.pumpWidget(_app(FarmerMarketScreen(source: _Fake()..feedOn = true)));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('fm-feed-card')), findsOneWidget);
    await tester.enterText(find.byKey(const ValueKey('fm-weight')), '300');
    await tester.tap(find.byKey(const ValueKey('fm-calc')));
    await tester.pumpAndSettle();
    expect(find.textContaining('Straw: 3.0 kg'), findsOneWidget);
    expect(find.text('Source: TEST FIXTURE, 2026-01-01'), findsOneWidget);
  });

  testWidgets('listing shows area only; phone only after the farmer accepts', (tester) async {
    final f = _Fake();
    await tester.pumpWidget(_app(FarmerMarketScreen(source: f)));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('fm-tab-list')));
    await tester.pumpAndSettle();
    expect(find.text('Bogura, Rajshahi'), findsOneWidget);
    expect(find.textContaining('017'), findsNothing);
    await tester.tap(find.byKey(const ValueKey('fm-ask-1')));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const ValueKey('fm-note')), 'Vaccinated?');
    await tester.tap(find.byKey(const ValueKey('fm-send')));
    await tester.pumpAndSettle();
    expect(f.contacts, ['1|Vaccinated?']);
    await tester.tap(find.byKey(const ValueKey('fm-tab-mine')));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('fm-phone-5')), findsNothing); // still waiting
  });

  testWidgets('after the farmer accepts, the buyer sees the number', (tester) async {
    final f = _Fake()
      ..contacts.add('1|')
      ..accepted = true;
    await tester.pumpWidget(_app(FarmerMarketScreen(source: f)));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('fm-tab-mine')));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('fm-phone-5')), findsOneWidget);
  });

  testWidgets('post a listing: district from the list only', (tester) async {
    final f = _Fake();
    await tester.pumpWidget(_app(PostFarmListingScreen(source: f, meta: await f.meta())));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const ValueKey('fm-title')), 'Potato 5 maund');
    await tester.tap(find.byKey(const ValueKey('fm-district')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Bogura').last);
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('fm-publish')));
    await tester.pumpAndSettle();
    expect(f.created.single['district'], 'bogura');
    expect(f.created.single['price_taka'], '0');
  });

  testWidgets('Bangla, dark, 200% text: no overflow', (tester) async {
    await tester.binding.setSurfaceSize(const Size(360, 800));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    await tester.pumpWidget(_app(FarmerMarketScreen(source: _Fake()..feedOn = true), lang: 'bn', dark: true, scale: 2));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
  });
}

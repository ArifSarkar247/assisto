// mock08-20 (owner mockups 08_prochar_offer_code, 08_market_seller_verify,
// 20_market_safety_line; board rows 23 / 24), app side with fake servers:
//  * seller verification: four steps with their states (done / in review /
//    open), the "Verified seller" badge preview, the privacy box with the
//    90-day line, the next-step button; the shop photo opens the CAMERA only
//    (no gallery button) and is sent as source=camera; the NID needs both
//    sides; the wallet step without the SMS gateway says so and never shows
//    "done"; delete-my-documents asks first; offline -> honest error + retry;
//  * offer codes: the code card (Live, terms), results from the ledger
//    (orders / sales / discount), which post brought them (9 + 3), the honest
//    line; new code form sends the right body; add a post; empty state;
//    Bangla digits;
//  * the Market guide sheet carries the safety line (bn + en);
//  * every screen in bn + en, light + dark, 200 % text without overflow.
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/market/market_need_screen.dart';
import 'package:assisto/screens/market/market_screen.dart';
import 'package:assisto/screens/market/seller_verify_screen.dart';
import 'package:assisto/screens/mktengine/offer_codes_screen.dart';
import 'package:assisto/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';

import 'market_fake.dart';
import 'mock0820_fakes.dart';

Widget _app(Widget home, {String lang = 'en', double scale = 1.0, bool dark = false}) => MaterialApp(
      key: UniqueKey(),
      locale: Locale(lang),
      theme: dark ? AssistoTheme.dark : AssistoTheme.light,
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      builder: (ctx, child) =>
          MediaQuery(data: MediaQuery.of(ctx).copyWith(textScaler: TextScaler.linear(scale)), child: child!),
      home: home,
    );

Future<void> _settle(WidgetTester tester, [int n = 12]) async {
  for (var i = 0; i < n; i++) {
    await tester.pump(const Duration(milliseconds: 60));
  }
}

void _phone(WidgetTester tester, {double h = 1600}) {
  tester.view.physicalSize = Size(360, h);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
}

final _en = lookupAppLocalizations(const Locale('en'));
final _bn = lookupAppLocalizations(const Locale('bn'));

void main() {
  // ================================================================ verify
  group('seller verification', () {
    testWidgets('four steps, states, badge preview, privacy, next button (en)', (tester) async {
      _phone(tester);
      final src = FakeSellerVerifySource();
      await tester.pumpWidget(_app(SellerVerifyScreen(source: src, picker: FakePicker().call)));
      await _settle(tester);
      expect(find.text('Seller verification'), findsOneWidget);
      expect(find.text('Rahman Store'), findsOneWidget);
      expect(find.text('Mirpur 10, Dhaka · Grocery'), findsOneWidget);
      expect(find.text('4 steps'), findsOneWidget);
      for (final s in [_en.svfNid, _en.svfTrade, _en.svfShop, _en.svfWallet]) {
        expect(find.text(s), findsOneWidget);
      }
      expect(find.text('Done'), findsOneWidget);
      expect(find.text('In review'), findsOneWidget);
      expect(find.text('Verified seller'), findsOneWidget);
      expect(find.text('Licence verified'), findsOneWidget); // the optional extra badge
      expect(find.byKey(const Key('svf-privacy')), findsOneWidget);
      expect(find.textContaining('Answer within 48 hours'), findsOneWidget);
      expect(find.textContaining('Deleted 90 days after review'), findsOneWidget);
      expect(find.text('Next: shop photo'), findsOneWidget);
    });

    testWidgets('Bangla: digits and labels', (tester) async {
      _phone(tester);
      await tester.pumpWidget(_app(SellerVerifyScreen(source: FakeSellerVerifySource(), picker: FakePicker().call),
          lang: 'bn'));
      await _settle(tester);
      expect(find.text(_bn.svfTitle), findsOneWidget);
      expect(find.text(_bn.svfSteps), findsOneWidget);
      expect(find.text(_bn.svfDone), findsOneWidget);
      expect(find.text(_bn.svfInReview), findsOneWidget);
      expect(find.text(_bn.svfNextShop), findsOneWidget);
      expect(find.textContaining('৯০'), findsOneWidget); // 90 in Bangla digits
    });

    testWidgets('shop photo: camera only, sent as source=camera', (tester) async {
      _phone(tester);
      final src = FakeSellerVerifySource();
      final pick = FakePicker();
      await tester.pumpWidget(_app(SellerVerifyScreen(source: src, picker: pick.call)));
      await _settle(tester);
      await tester.tap(find.byKey(const Key('svf-next')));
      await _settle(tester, 20);
      expect(find.byKey(const ValueKey('svf-sheet-shop_photo')), findsOneWidget);
      expect(find.byKey(const ValueKey('svf-cam-0')), findsOneWidget);
      expect(find.byKey(const ValueKey('svf-gal-0')), findsNothing); // never the gallery
      await tester.tap(find.byKey(const ValueKey('svf-cam-0')));
      await _settle(tester);
      expect(pick.asked, [true]);
      await tester.tap(find.byKey(const Key('svf-send')));
      await _settle(tester, 20);
      expect(src.uploads.single, ('shop_photo', 1, 'camera'));
      expect(find.text('Next: bKash / Nagad number'), findsOneWidget);
    });

    testWidgets('trade licence is optional: chip + note, required steps first', (tester) async {
      _phone(tester);
      final src = FakeSellerVerifySource(states: {});
      await tester.pumpWidget(_app(SellerVerifyScreen(source: src, picker: FakePicker().call)));
      await _settle(tester);
      expect(find.text('Optional'), findsOneWidget);
      expect(find.text('Next: national ID'), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('svf-step-trade')));
      await _settle(tester, 20);
      expect(find.byKey(const Key('svf-trade-optional')), findsOneWidget);
      expect(find.byKey(const ValueKey('svf-gal-0')), findsOneWidget); // gallery allowed for the licence
    });

    testWidgets('NID needs both sides; gallery allowed there', (tester) async {
      _phone(tester);
      final src = FakeSellerVerifySource(states: {});
      final pick = FakePicker();
      await tester.pumpWidget(_app(SellerVerifyScreen(source: src, picker: pick.call)));
      await _settle(tester);
      await tester.tap(find.byKey(const Key('svf-next')));
      await _settle(tester, 20);
      expect(find.text('Front side'), findsOneWidget);
      expect(find.text('Back side'), findsOneWidget);
      await tester.tap(find.byKey(const ValueKey('svf-cam-0')));
      await _settle(tester);
      // one side only: Send stays off
      await tester.tap(find.byKey(const Key('svf-send')), warnIfMissed: false);
      await _settle(tester);
      expect(src.uploads, isEmpty);
      await tester.tap(find.byKey(const ValueKey('svf-gal-1')));
      await _settle(tester);
      expect(pick.asked, [true, false]);
      await tester.tap(find.byKey(const Key('svf-send')));
      await _settle(tester, 20);
      expect(src.uploads.single, ('nid', 2, ''));
    });

    testWidgets('wallet without SMS gateway: honest waiting, never done', (tester) async {
      _phone(tester);
      final src = FakeSellerVerifySource(
          states: {'nid': 'approved', 'trade': 'approved', 'shop_photo': 'approved', 'wallet': 'none'});
      await tester.pumpWidget(_app(SellerVerifyScreen(source: src, picker: FakePicker().call)));
      await _settle(tester);
      await tester.tap(find.byKey(const Key('svf-next')));
      await _settle(tester, 20);
      expect(find.byKey(const Key('svf-no-sms')), findsOneWidget);
      await tester.enterText(find.byKey(const Key('svf-number')), '01711222333');
      await tester.tap(find.byKey(const Key('svf-send-code')));
      await _settle(tester, 20);
      expect(src.calls, contains('wallet:bkash:01711222333'));
      expect(find.text('Waiting for SMS'), findsOneWidget);
      expect(find.text('Done'), findsNWidgets(3)); // the wallet is NOT done
      expect(find.text(_en.svfVerifiedNow), findsNothing);
    });

    testWidgets('wallet with SMS: code sent -> confirm', (tester) async {
      _phone(tester);
      final src = FakeSellerVerifySource(
          smsReady: true, states: {'nid': 'approved', 'trade': 'approved', 'shop_photo': 'approved'});
      await tester.pumpWidget(_app(SellerVerifyScreen(source: src, picker: FakePicker().call)));
      await _settle(tester);
      await tester.tap(find.byKey(const Key('svf-next')));
      await _settle(tester, 20);
      expect(find.byKey(const Key('svf-no-sms')), findsNothing);
      await tester.tap(find.byKey(const ValueKey('svf-prov-nagad')));
      await tester.enterText(find.byKey(const Key('svf-number')), '01711222333');
      await tester.tap(find.byKey(const Key('svf-send-code')));
      await _settle(tester, 20);
      expect(find.byKey(const Key('svf-code')), findsOneWidget);
      await tester.enterText(find.byKey(const Key('svf-code')), '123456');
      await tester.tap(find.byKey(const Key('svf-confirm')));
      await _settle(tester, 20);
      expect(src.calls, containsAll(['wallet:nagad:01711222333', 'confirm:123456']));
      expect(find.text('In review'), findsOneWidget);
    });

    testWidgets('delete my documents asks first', (tester) async {
      _phone(tester);
      final src = FakeSellerVerifySource();
      await tester.pumpWidget(_app(SellerVerifyScreen(source: src, picker: FakePicker().call)));
      await _settle(tester);
      await tester.ensureVisible(find.byKey(const Key('svf-delete')));
      await tester.tap(find.byKey(const Key('svf-delete')));
      await _settle(tester, 20);
      expect(find.byKey(const Key('svf-delete-sheet')), findsOneWidget);
      expect(src.calls, isNot(contains('delete')));
      await tester.tap(find.byKey(const Key('svf-delete-yes')));
      await _settle(tester, 20);
      expect(src.calls, contains('delete'));
      expect(find.text('Done'), findsNothing);
    });

    testWidgets('offline: honest message + retry', (tester) async {
      _phone(tester);
      final src = FakeSellerVerifySource(offline: true);
      await tester.pumpWidget(_app(SellerVerifyScreen(source: src, picker: FakePicker().call)));
      await _settle(tester);
      expect(find.text('No internet. Check the connection and try again.'), findsOneWidget);
      src.offline = false;
      await tester.tap(find.text('Try again'));
      await _settle(tester);
      expect(find.text('Rahman Store'), findsOneWidget);
    });
  });

  // ================================================================ offers
  group('offer codes', () {
    testWidgets('code card, ledger results, posts, honest line (en)', (tester) async {
      _phone(tester);
      await tester.pumpWidget(_app(OfferCodesScreen(source: FakeOfferCodeSource())));
      await _settle(tester);
      expect(find.text('Offer codes'), findsOneWidget);
      expect(find.text('SHEET50'), findsOneWidget);
      expect(find.text('Live'), findsOneWidget);
      expect(find.textContaining('once per customer'), findsOneWidget);
      expect(find.text('Results (from your ledger)'), findsOneWidget);
      expect(find.text('12'), findsOneWidget);
      expect(find.text('৳8,400'), findsOneWidget);
      expect(find.text('৳600'), findsOneWidget);
      expect(find.text('Which post brought them'), findsOneWidget);
      expect(find.text('Facebook post · 14 Dec'), findsOneWidget);
      expect(find.text('"Winter shawls — new stock"'), findsOneWidget);
      expect(find.text('WhatsApp status · 16 Dec'), findsOneWidget);
      expect(find.text('Code SHEET50-WA'), findsOneWidget);
      expect(find.text('9'), findsOneWidget);
      expect(find.text('3'), findsOneWidget);
      expect(find.text(_en.ofcHonest), findsOneWidget);
      expect(find.text('New offer code'), findsOneWidget);
    });

    testWidgets('Bangla digits', (tester) async {
      _phone(tester);
      await tester.pumpWidget(_app(OfferCodesScreen(source: FakeOfferCodeSource(lang: 'bn')), lang: 'bn'));
      await _settle(tester);
      expect(find.text(_bn.ofcResults), findsOneWidget);
      expect(find.text('১২টি'), findsOneWidget); // 12টি
      expect(find.text('৳৮,৪০০'), findsOneWidget); // ৳৮,৪০০
      expect(find.text('৯টি'), findsOneWidget); // ৯টি
    });

    testWidgets('new code form sends the right body', (tester) async {
      _phone(tester);
      final src = FakeOfferCodeSource(empty: true);
      await tester.pumpWidget(_app(OfferCodesScreen(source: src)));
      await _settle(tester);
      expect(find.byKey(const Key('ofc-empty')), findsOneWidget);
      await tester.tap(find.byKey(const Key('ofc-new')));
      await _settle(tester, 20);
      await tester.enterText(find.byKey(const Key('ofc-f-code')), 'SHEET50');
      await tester.enterText(find.byKey(const Key('ofc-f-amount')), '50');
      await tester.enterText(find.byKey(const Key('ofc-f-min')), '500');
      await tester.ensureVisible(find.byKey(const ValueKey('ofc-f-ch-whatsapp')));
      await tester.tap(find.byKey(const ValueKey('ofc-f-ch-whatsapp')));
      await _settle(tester);
      await tester.ensureVisible(find.byKey(const Key('ofc-f-save')));
      await tester.tap(find.byKey(const Key('ofc-f-save')));
      await _settle(tester, 20);
      expect(src.lastCreate, containsPair('code', 'SHEET50'));
      expect(src.lastCreate, containsPair('amount', '50'));
      expect(src.lastCreate, containsPair('min_order', '500'));
      expect(src.lastCreate, containsPair('kind', 'flat'));
      expect(src.lastCreate, containsPair('channel', 'whatsapp'));
      expect(src.lastCreate, containsPair('once_per_customer', true));
      expect(find.text('SHEET50'), findsOneWidget);
    });

    testWidgets('add another post', (tester) async {
      _phone(tester);
      final src = FakeOfferCodeSource();
      await tester.pumpWidget(_app(OfferCodesScreen(source: src)));
      await _settle(tester);
      await tester.ensureVisible(find.byKey(const Key('ofc-add-post')));
      await tester.tap(find.byKey(const Key('ofc-add-post')));
      await _settle(tester, 20);
      expect(find.textContaining('SHEET50-WA'), findsWidgets);
      await tester.tap(find.byKey(const ValueKey('ofc-p-ch-sms')));
      await tester.ensureVisible(find.byKey(const Key('ofc-p-save')));
      await tester.tap(find.byKey(const Key('ofc-p-save')));
      await _settle(tester, 20);
      expect(src.calls, contains('post:5'));
      expect(src.lastPost, containsPair('channel', 'sms'));
    });
  });

  testWidgets('buyers see only the "Verified seller" badge on an offer', (tester) async {
    _phone(tester, h: 2600);
    await tester.pumpWidget(_app(MarketNeedScreen(source: FakeMarketSource(), needId: 7)));
    await _settle(tester, 20);
    expect(find.byKey(const ValueKey('amk-verified-11')), findsOneWidget);
    expect(find.byKey(const ValueKey('amk-verified-12')), findsNothing);
    expect(find.byKey(const ValueKey('amk-licence-11')), findsOneWidget);
    expect(find.text('Verified seller'), findsOneWidget);
  });

  // ================================================================ guide
  group('market safety line', () {
    for (final lang in ['en', 'bn']) {
      testWidgets('guide sheet carries the safety line ($lang)', (tester) async {
        _phone(tester);
        await tester.pumpWidget(_app(const Scaffold(body: MarketGuideSheet()), lang: lang));
        await _settle(tester);
        final t = lang == 'bn' ? _bn : _en;
        expect(find.byKey(const Key('amk-guide-safety')), findsOneWidget);
        expect(find.text(t.amkGuideSafety), findsOneWidget);
        expect(find.byIcon(Icons.shield_outlined), findsOneWidget);
        expect(t.amkGuideSafety, contains(lang == 'bn' ? '১৬১২১' : '16121'));
      });
    }
  });

  // ================================================================ 200 %, dark
  group('bn / en, light / dark, 200 % text', () {
    for (final lang in ['bn', 'en']) {
      for (final dark in [false, true]) {
        testWidgets('verify + offers + guide $lang dark=$dark at 200%', (tester) async {
          _phone(tester, h: 2400);
          for (final w in <Widget>[
            SellerVerifyScreen(source: FakeSellerVerifySource(), picker: FakePicker().call),
            OfferCodesScreen(source: FakeOfferCodeSource(lang: lang)),
            const Scaffold(body: MarketGuideSheet()),
          ]) {
            await tester.pumpWidget(_app(w, lang: lang, dark: dark, scale: 2.0));
            await _settle(tester);
            expect(tester.takeException(), isNull);
          }
        });
      }
    }
  });
}

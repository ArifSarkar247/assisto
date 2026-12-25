// e2e-17-43 (board row 43: ride & food) — emulator E2E proof. Run by e2e.yml
// with group=start+ridefood. The REAL Ride & food screen and food-order
// diary against the REAL throw-away server. Only the phone's own edges are
// fakes behind their platform channels (like the voice-actions proof):
// "is this app installed?" and "open this link" (url_launcher) — so nothing
// leaves the emulator for Pathao / Uber / foodpanda, and every hand-off is
// recorded exactly. Assisto never books, pays or quotes a fare here.
//
//   rf1  Bangla: open Ride & food -> installed chips (Pathao yes, Uber no) ->
//        type "গুলশান ২" -> Pathao opens pathao.com, the place is copied to
//        the clipboard + kept in recent trips; Uber gets the drop-off name;
//        Save as Home survives leaving the screen; food "কাচ্চি" -> foodpanda
//        search link, craving saved; Share my ride -> Safe Journey start
//   rf2  Nothing can open the link (no app, no browser) -> honest Bangla line,
//        the trip is NOT recorded; Retry really opens it again (it only hid
//        the line before); empty Save -> a "type something" hint, not a dead tap
//   rf3  Food-order diary money (Bangla digits): budget ১৫০০ before the first
//        order; ১,২৫০.৫০ app order + ৪৫০ home-cooked -> server poisha 125050 +
//        45000, month ৳১,৭০০.৫০, ৳২০০.৫০ over budget, per-provider lines;
//        a bad amount is refused; offline -> honest line, the entry is KEPT and
//        Retry saves it exactly once when back online; offline reopen -> the
//        saved copy with the offline banner; delete -> gone on the server
//   rf4  rows-31-49-43, Bangla money: last month's order never counts in
//        this month; ১,২৩,৪৫৬.৭৮ (lakh commas) -> server 12345678 poisha,
//        month ৳১,২৩,৪৫৬.৭৮ + "১টি অর্ডার"; Edit shows the amount in Bangla
//        digits and saving it unchanged keeps the exact poisha (one row);
//        Ride & food + the diary + the add form at 200% text without
//        layout errors
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/journey_start_screen.dart';
import 'package:assisto/screens/life/life_ride.dart';
import 'package:assisto/screens/ride_food_screen.dart';
import 'package:assisto/state.dart' show Settings;
import 'package:assisto/widgets/ride_deeplink.dart' show RideDeepLink;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

final _tag = 'R${DateTime.now().millisecondsSinceEpoch % 100000}';
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

const _canCh = 'dev.flutter.pigeon.url_launcher_android.UrlLauncherApi.canLaunchUrl';
const _openCh = 'dev.flutter.pigeon.url_launcher_android.UrlLauncherApi.launchUrl';
const _codec = StandardMessageCodec();

/// The phone's own edges: which provider apps are "installed", and whether a
/// link can be opened at all. Every open is recorded.
class _Phone {
  final WidgetTester tester;
  _Phone(this.tester);
  final opened = <String>[];
  bool canOpen = true;
  final installed = <String>{'pathao://', 'foodpanda://'};

  void install() {
    final m = tester.binding.defaultBinaryMessenger;
    m.setMockMessageHandler(_canCh, (ByteData? msg) async {
      final url = '${(_codec.decodeMessage(msg) as List).first}';
      return _codec.encodeMessage(<Object?>[installed.contains(url)]);
    });
    m.setMockMessageHandler(_openCh, (ByteData? msg) async {
      final url = '${(_codec.decodeMessage(msg) as List).first}';
      if (canOpen) opened.add(url);
      return _codec.encodeMessage(<Object?>[canOpen]);
    });
  }

  void remove() {
    final m = tester.binding.defaultBinaryMessenger;
    m.setMockMessageHandler(_canCh, null);
    m.setMockMessageHandler(_openCh, null);
  }
}

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)));

String _bd(Object v) {
  const d = '০১২৩৪৫৬৭৮৯';
  return '$v'.replaceAllMapped(RegExp(r'[0-9]'), (m) => d[int.parse(m[0]!)]);
}

ApiClient _apiA(RFlow f) {
  final c = ApiClient.detached(f.app.api.token ?? '');
  c.lang = 'bn';
  return c;
}

Future<void> _bangla(RFlow f) async {
  if (f.app.locale?.languageCode != 'bn') {
    await f.net(() => f.app.setLocale(const Locale('bn'), syncServer: false));
    await f.pumpFor(const Duration(seconds: 2));
  }
}

Future<void> _english(RFlow f) async {
  await f.backToHome();
  await f.net(() => f.app.setLocale(const Locale('en'), syncServer: false));
  await f.pumpFor(const Duration(seconds: 2));
}

/// A fresh phone for this screen: no saved places / trips / cravings / budget.
Future<void> _clearLocal(RFlow f) => f.net(() async {
      for (final k in ['ride_places_v1', 'ride_recent_trips_v1', 'ride_cravings_v1', 'food_budget_poisha_v1']) {
        await Settings.setString(k, '');
      }
    });

/// Open "রাইড ও খাবার" the way a user does (drawer search, Bangla).
Future<void> _openRide(RFlow f) async {
  try {
    await f.openFromDrawer(_bn.rideFoodTitle);
  } catch (e) {
    f.note('drawer path failed ($e); pushed the screen');
    await f.backToHome();
    await f.pushScreen(const RideFoodScreen());
  }
  await f.waitFor(find.byType(RideFoodScreen), seconds: 20, what: 'Ride & food screen');
  await f.waitFor(find.byKey(const ValueKey('ride-dest')), what: 'destination field');
}

Future<void> _openTile(RFlow f, String id) async {
  final tile = find.byKey(ValueKey('ride-provider-$id'));
  await f.scrollToBuilt(tile, what: '$id tile');
  // inbox 020: the provider name is only on its own button ("Pathao খুলুন")
  final name = [...RideDeepLink.rideProviders, ...RideDeepLink.foodProviders]
      .firstWhere((p) => p.id == id)
      .name;
  await f.tap(find.descendant(of: tile, matching: find.text(_bn.rideFoodOpenIn(name))),
      settleSeconds: 2);
}

Future<void> _type(RFlow f, String key, String text) async {
  final fld = find.byKey(ValueKey(key));
  await f.scrollToBuilt(fld, what: key);
  await f.tester.ensureVisible(fld);
  await f.tester.enterText(fld, text);
  await f.pumpFor(const Duration(milliseconds: 500));
}

Future<void> _top(RFlow f) async {
  final sc = find.byWidgetPredicate((w) =>
      w is Scrollable && axisDirectionToAxis(w.axisDirection) == Axis.vertical).hitTestable();
  for (var i = 0; i < 12 && sc.evaluate().isNotEmpty; i++) {
    if (find.byKey(const ValueKey('ride-dest')).hitTestable().evaluate().isNotEmpty) break;
    await f.tester.drag(sc.first, const Offset(0, 400), warnIfMissed: false);
    await f.tester.pump(const Duration(milliseconds: 350));
  }
}

// ------------------------------------------------------------------ network
/// CI host (tools/reality/run_flows.sh) blocks / unblocks the test backend.
Future<void> _net(RFlow f, String arg) async {
  final file = 'rf_netspeed_${arg}_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
  final d = await f.tester.runAsync(() => f.h.outDir());
  final ack = File('${d!.path}/acks/$file');
  // ignore: avoid_print
  print('REALITY_NETSPEED $arg $file');
  final end = DateTime.now().add(const Duration(seconds: 40));
  while (DateTime.now().isBefore(end)) {
    await f.tester.pump(const Duration(milliseconds: 250));
    if (await f.tester.runAsync(() => ack.exists()) == true) break;
  }
  final off = arg == 'block';
  await f.eventually(off ? 'the backend is UNREACHABLE' : 'the backend answers again',
      () async => (await _reachable()) != off,
      seconds: off ? 30 : 60);
}

Future<bool> _reachable() async {
  final hc = HttpClient()..connectionTimeout = const Duration(seconds: 3);
  try {
    final req = await hc.getUrl(Uri.parse('${AppConfig.apiBase}/api/v1/features?fv=2'))
        .timeout(const Duration(seconds: 4));
    final res = await req.close().timeout(const Duration(seconds: 4));
    await res.drain<void>().timeout(const Duration(seconds: 4));
    return true;
  } catch (_) {
    return false;
  } finally {
    hc.close(force: true);
  }
}

void _noLayoutError(RFlow f, String where) {
  final e = f.tester.takeException();
  if (e != null) throw TestFailure('layout error at 200% ($where): ${'$e'.split('\n').first}');
}

Future<void> _online(RFlow f) async {
  if (!await f.net(_reachable)) await _net(f, 'unblock');
}

const _orders = 'food/orders';

// f.eventually probes already run outside fake time: never f.net inside them
Future<List<Map<String, dynamic>>> _ordersRaw(ApiClient api) async =>
    [for (final r in await api.listItems(_orders)) r.cast<String, dynamic>()];

void registerRideFoodProofFlows() {
  // ------------------------------------------------------------ rf1
  realityFlow('rf1_ride_food_handoff_bn', 'Ride & food',
      'Bangla: installed chips -> Pathao / Uber open with the place copied + recent trip; Home saved; foodpanda search link; craving saved; Share my ride -> Safe Journey',
      (f) async {
    await f.home();
    await _online(f);
    final phone = _Phone(f.tester)..install();
    try {
      await _bangla(f);
      await _clearLocal(f);
      await f.step('open Ride & food (Bangla) -> Pathao "detected", Uber "not detected"', () async {
        await _openRide(f);
        // the provider tiles sit below the fold (lazy list): scroll like a finger
        await f.scrollToBuilt(find.byKey(const ValueKey('ride-provider-pathao')), what: 'Pathao tile');
        await f.waitFor(find.descendant(
                of: find.byKey(const ValueKey('ride-provider-pathao')),
                matching: find.text(_bn.rideFoodInstalled)),
            what: 'Pathao: app detected');
        f.expectVisible(
            find.descendant(
                of: find.byKey(const ValueKey('ride-provider-uber')),
                matching: find.text(_bn.rideFoodNotInstalled)),
            'Uber: not detected -> website');
        // design-1-batch-d: the empty recent-trips hint now sits under the
        // providers (it no longer pushes them off the first screen)
        await f.scrollToBuilt(find.text(_bn.rideFoodNoTrips), what: 'no recent trips hint');
        f.expectVisible(find.text(_bn.rideFoodNoTrips), 'no recent trips yet');
        await f.shot('ride-open-bn');
        await _top(f);
      });
      const dest = 'গুলশান ২';
      await f.step('type "$dest" -> Pathao: pathao.com opens, the place is copied + kept in recent trips', () async {
        await _type(f, 'ride-dest', dest);
        await _openTile(f, 'pathao');
        if (phone.opened.isEmpty || phone.opened.last != 'https://pathao.com/') {
          throw TestFailure('Pathao opened ${phone.opened}');
        }
        await f.waitFor(find.text(_bn.lifebarRideCopied), seconds: 5, what: '"copied" line');
        final clip = await f.net(() => Clipboard.getData(Clipboard.kTextPlain));
        if (clip?.text != dest) throw TestFailure('clipboard holds "${clip?.text}", expected "$dest"');
        await _top(f);
        await f.scrollToBuilt(find.widgetWithText(InputChip, dest), what: 'recent trip chip');
        await f.shot('ride-pathao-opened');
      });
      await f.step('Uber: the link carries the drop-off name; the same trip is not listed twice', () async {
        await _openTile(f, 'uber');
        // the launcher hands the link on as a Uri, which may percent-encode
        // the brackets of dropoff[nickname] -> compare the decoded link
        final u = Uri.decodeFull(phone.opened.last);
        if (!u.startsWith('https://m.uber.com/ul/?action=setPickup&pickup=my_location') ||
            !u.contains('dropoff[nickname]=$dest')) {
          throw TestFailure('Uber opened: ${Uri.encodeComponent(phone.opened.last)}');
        }
        await _top(f);
        await f.pumpFor(const Duration(milliseconds: 500));
        final n = find.widgetWithText(InputChip, dest).evaluate().length;
        if (n != 1) throw TestFailure('recent trip "$dest" shown $n times');
      });
      await f.step('Save as Home -> leave the screen -> reopen: Home chip fills the place', () async {
        await _top(f);
        await f.tap(find.byKey(const ValueKey('ride-save-home')), settleSeconds: 1);
        await f.waitFor(find.widgetWithText(InputChip, _bn.rideFoodPlaceHome), what: 'Home chip');
        await f.backToHome();
        await _openRide(f);
        final home = find.widgetWithText(InputChip, _bn.rideFoodPlaceHome);
        await f.waitFor(home, what: 'Home chip after reopening');
        await f.tap(home, settleSeconds: 1);
        final tf = f.tester.widget<TextField>(find.byKey(const ValueKey('ride-dest')));
        if (tf.controller?.text != dest) throw TestFailure('Home filled "${tf.controller?.text}"');
        await f.shot('ride-home-saved');
      });
      const food = 'কাচ্চি';
      await f.step('food "$food" -> foodpanda opens its search for it; craving saved', () async {
        await _type(f, 'ride-food-q', food);
        await _openTile(f, 'foodpanda');
        final u = phone.opened.last;
        if (u != 'https://www.foodpanda.com.bd/restaurants?q=${Uri.encodeComponent(food)}') {
          throw TestFailure('foodpanda opened "$u"');
        }
        await _openTile(f, 'pathao_food');
        if (phone.opened.last != 'https://pathao.com/bangladesh/food/?q=${Uri.encodeComponent(food)}') {
          throw TestFailure('Pathao Food opened "${phone.opened.last}"');
        }
        await f.scrollToBuilt(find.byKey(const ValueKey('ride-save-craving')), what: 'Save craving');
        await f.tap(find.byKey(const ValueKey('ride-save-craving')), settleSeconds: 1);
        await f.scrollToBuilt(find.widgetWithText(InputChip, food), what: 'craving chip');
        await f.shot('food-craving-saved');
        f.note('opened: ${phone.opened.join(' | ')}');
      });
      await f.step('Share my ride -> the Safe Journey start screen (safety is never paywalled)', () async {
        await _top(f);
        final share = find.byKey(const ValueKey('ride-share-my-ride'));
        await f.scrollToBuilt(share, what: 'Share my ride');
        await f.tap(share, settleSeconds: 3);
        await f.waitFor(find.byType(JourneyStartScreen), what: 'Safe Journey start');
        await f.shot('ride-share-journey');
      });
    } finally {
      phone.remove();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 5));

  // ------------------------------------------------------------ rf2
  realityFlow('rf2_ride_open_fails_retry', 'Ride & food',
      'Nothing can open the link -> honest Bangla line, trip not recorded; Retry really opens it; empty Save -> a hint, not a dead tap',
      (f) async {
    await f.home();
    final phone = _Phone(f.tester)..install();
    try {
      await _bangla(f);
      await _clearLocal(f);
      await f.step('open Ride & food', () => _openRide(f));
      await f.step('empty destination -> Save as Home says to type first (nothing saved)', () async {
        await f.tap(find.byKey(const ValueKey('ride-save-home')), settleSeconds: 1);
        await f.waitFor(find.text(_bn.actionNeedInput), seconds: 5, what: 'a "type something" hint');
        if (find.widgetWithText(InputChip, _bn.rideFoodPlaceHome).evaluate().isNotEmpty) {
          throw TestFailure('an empty Home place was saved');
        }
        await f.shot('ride-empty-save');
      });
      const dest = 'মিরপুর ১০';
      await f.step('no app and no browser: Pathao -> honest line, no recent trip', () async {
        phone.canOpen = false;
        await _type(f, 'ride-dest', dest);
        await _openTile(f, 'pathao');
        await _top(f);
        await f.waitFor(find.byKey(const ValueKey('ride-error')), what: 'error line');
        f.expectVisible(_sees(_bn.rideFoodOpenFailed), 'Bangla "could not open" line');
        await f.pumpFor(const Duration(milliseconds: 500));
        if (find.widgetWithText(InputChip, dest).evaluate().isNotEmpty) {
          throw TestFailure('the trip was recorded although nothing opened');
        }
        await f.shot('ride-open-failed');
      });
      await f.step('a browser is back -> Retry opens Pathao for real, the line goes, the trip is kept', () async {
        phone.canOpen = true;
        final before = phone.opened.length;
        await f.tap(find.descendant(
            of: find.byKey(const ValueKey('ride-error')), matching: find.text(_bn.rideFoodRetry)),
            settleSeconds: 2);
        if (phone.opened.length != before + 1 || phone.opened.last != 'https://pathao.com/') {
          throw TestFailure('Retry did not open Pathao again (opened ${phone.opened})');
        }
        await _top(f);
        if (find.byKey(const ValueKey('ride-error')).evaluate().isNotEmpty) {
          throw TestFailure('the error line stayed after a good open');
        }
        await f.scrollToBuilt(find.widgetWithText(InputChip, dest), what: 'recent trip after Retry');
        await f.shot('ride-retry-opened');
      });
    } finally {
      phone.remove();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 4));

  // ------------------------------------------------------------ rf3
  realityFlow('rf3_food_diary_money_offline_bn', 'Ride & food',
      'Bangla food-order diary: budget first, ১,২৫০.৫০ + ৪৫০ -> exact poisha on the server, month total + over budget; bad amount refused; offline entry kept + Retry saves once; offline copy; delete',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    await _clearLocal(f);
    // a clean diary for A (a re-run after an emulator restart keeps the DB)
    await f.net(() async {
      for (final r in await _ordersRaw(api)) {
        await api.deleteItem(_orders, (r['id'] as num).toInt());
      }
    });
    final today = DateTime.now();
    final iso = '${today.year.toString().padLeft(4, '0')}-${today.month.toString().padLeft(2, '0')}-'
        '${today.day.toString().padLeft(2, '0')}';
    try {
      await f.step('Ride & food -> food-order diary: empty, but the month budget can be set first', () async {
        await _openRide(f);
        final card = find.byKey(const ValueKey('ride-food-log'));
        await f.scrollToBuilt(card, what: 'food-order diary card');
        await f.tap(card, settleSeconds: 3);
        await f.waitFor(find.byType(FoodLogScreen), what: 'diary');
        await f.waitFor(find.byKey(const ValueKey('food-month-nobudget')), what: '"no budget" line (empty diary)');
        await f.shot('diary-empty');
      });
      await f.step('budget ১৫০০ (Bangla digits) -> "৳১,৫০০-এর মধ্যে ৳১,৫০০ বাকি"', () async {
        await f.tap(find.byKey(const ValueKey('food-budget')), settleSeconds: 2);
        await f.tester.enterText(find.byKey(const ValueKey('life-field-budget')), '১৫০০');
        await f.tap(find.byKey(const ValueKey('life-form-save')), settleSeconds: 2);
        await f.waitFor(find.text(_bn.p3lFoodLeft('৳১,৫০০', '৳১,৫০০')), what: 'budget left line');
      });
      Future<void> add(String provider, String what, String amount) async {
        final empty = find.byKey(const ValueKey('life-empty-add'));
        await f.tap(empty.evaluate().isNotEmpty ? empty : find.byKey(const ValueKey('life-add')),
            settleSeconds: 2);
        // a diary entry starts on today: no date picker for the usual case
        f.expectVisible(_sees('${_bn.p3lLegDate}: '), 'date already filled (today)');
        await f.tap(find.byKey(ValueKey('life-choice-provider-$provider')), settleSeconds: 1);
        await f.tester.enterText(find.byKey(const ValueKey('life-field-what')), what);
        await f.tester.enterText(find.byKey(const ValueKey('life-field-amount')), amount);
        await f.pumpFor(const Duration(milliseconds: 400));
        await f.tap(find.byKey(const ValueKey('life-form-save')), settleSeconds: 3);
      }
      // inbox 020: the "from" picker has generic choices (app order / shop or
      // restaurant / home-cooked) — provider names only on their own buttons
      await f.step('order ১,২৫০.৫০ app order "কাচ্চি $_tag" -> server 125050 poisha, today', () async {
        await add('app', 'কাচ্চি $_tag', '১,২৫০.৫০');
        await f.eventually('server row 125050 poisha', () async {
          final rows = await _ordersRaw(api);
          return rows.any((r) =>
              r['provider'] == 'app' && r['amount'] == 125050 && r['date'] == iso &&
              '${r['what']}' == 'কাচ্চি $_tag');
        });
      });
      await f.step('order ৪৫০ home-cooked -> month ৳১,৭০০.৫০, ২টি অর্ডার, ৳২০০.৫০ over budget', () async {
        await add('home', 'বার্গার', '৪৫০');
        await f.eventually('two rows, 45000 poisha home-cooked', () async {
          final rows = await _ordersRaw(api);
          return rows.length == 2 && rows.any((r) => r['provider'] == 'home' && r['amount'] == 45000);
        });
        await f.waitFor(find.text('৳১,৭০০.৫০'), what: 'month total ৳১,৭০০.৫০');
        f.expectVisible(find.text(_bd(_bn.p3lFoodOrders(2))), '২টি অর্ডার');
        f.expectVisible(find.text(_bn.p3lFoodOver('৳২০০.৫০')), 'over budget by ৳২০০.৫০');
        f.expectVisible(find.text('${_bn.p3lFoodApp}: ৳১,২৫০.৫০'), 'app order line');
        f.expectVisible(find.text('${_bn.p3lFoodHome}: ৳৪৫০'), 'home-cooked line');
        await f.shot('diary-two-orders-over');
      });
      await f.step('a bad amount ("১২ক") is refused with a Bangla line; nothing saved', () async {
        await f.tap(find.byKey(const ValueKey('life-add')), settleSeconds: 2);
        await f.tester.enterText(find.byKey(const ValueKey('life-field-amount')), '১২ক');
        await f.tap(find.byKey(const ValueKey('life-form-save')), settleSeconds: 1);
        await f.waitFor(find.text(_bn.p3lBadAmount(_bn.p3lFoodAmount)), what: 'bad amount line');
        await f.shot('diary-bad-amount');
        Navigator.of(f.tester.element(find.byKey(const ValueKey('life-form-save')))).pop();
        await f.pumpFor(const Duration(seconds: 1));
        if ((await f.net(() => _ordersRaw(api))).length != 2) throw TestFailure('a bad amount was saved');
      });
      await f.step('offline: order ৯৯ -> honest "no internet" line, the entry is KEPT on screen', () async {
        await _net(f, 'block');
        await add('restaurant', 'চা $_tag', '৯৯');
        await f.waitFor(find.byKey(const ValueKey('life-unsent')), seconds: 60, what: 'kept-entry card');
        f.expectVisible(find.descendant(
            of: find.byKey(const ValueKey('life-unsent')), matching: find.text(_bn.p3lOfflineNoSave)),
            'Bangla "no internet, not saved" line');
        await f.shot('diary-offline-kept');
      });
      await f.step('back online -> Retry saves it exactly once (9900 poisha), the card goes', () async {
        await _net(f, 'unblock');
        await f.tap(find.byKey(const ValueKey('life-save-retry')), settleSeconds: 0.2);
        // an impatient second tap (if the card is still up) must not double-save
        final again = find.byKey(const ValueKey('life-save-retry')).hitTestable();
        if (again.evaluate().isNotEmpty) await f.tester.tap(again.first, warnIfMissed: false);
        await f.pumpFor(const Duration(seconds: 3));
        await f.eventually('the kept entry saved', () async {
          final rows = await _ordersRaw(api);
          return rows.any((r) => '${r['what']}' == 'চা $_tag' && r['amount'] == 9900);
        }, seconds: 30);
        await f.waitFor(find.byWidgetPredicate((_) =>
                find.byKey(const ValueKey('life-unsent')).evaluate().isEmpty),
            what: 'kept-entry card gone');
        final rows = await f.net(() => _ordersRaw(api));
        final n = rows.where((r) => '${r['what']}' == 'চা $_tag').length;
        if (n != 1) throw TestFailure('the kept entry was saved $n times');
        await f.waitFor(find.text('৳১,৭৯৯.৫০'), what: 'month total ৳১,৭৯৯.৫০');
        await f.shot('diary-retry-saved');
      });
      await f.step('offline reopen: the saved copy + "no internet" banner (nothing invented)', () async {
        await _net(f, 'block');
        await f.back();
        final card = find.byKey(const ValueKey('ride-food-log'));
        await f.scrollToBuilt(card, what: 'diary card');
        await f.tap(card, settleSeconds: 3);
        await f.waitFor(find.byKey(const ValueKey('life-offline')), seconds: 60, what: 'offline banner');
        await f.waitFor(find.text('৳১,৭৯৯.৫০'), what: 'the saved month total offline');
        await f.shot('diary-offline-copy');
        await _net(f, 'unblock');
      });
      await f.step('delete the home-cooked order (confirm) -> gone on the server, total ৳১,৩৪৯.৫০', () async {
        await f.back();
        final card = find.byKey(const ValueKey('ride-food-log'));
        await f.scrollToBuilt(card, what: 'diary card');
        await f.tap(card, settleSeconds: 3);
        final row = find.ancestor(of: _sees('৳৪৫০ · ${_bn.p3lFoodHome}'), matching: find.byType(ListTile));
        await f.waitFor(row, what: 'home-cooked row');
        await f.tap(find.descendant(of: row.first, matching: find.byTooltip(_bn.p3lMore)), settleSeconds: 1);
        await f.tap(find.text(_bn.delete).hitTestable().last, settleSeconds: 1);
        await f.tap(find.widgetWithText(FilledButton, _bn.delete), settleSeconds: 3);
        await f.eventually('home-cooked row gone', () async {
          final rows = await _ordersRaw(api);
          return rows.length == 2 && rows.every((r) => r['provider'] != 'home');
        });
        await f.waitFor(find.text('৳১,৩৪৯.৫০'), what: 'month total after delete');
        await f.shot('diary-after-delete');
      });
    } finally {
      if (!await f.net(_reachable)) await _net(f, 'unblock');
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 8));

  // ------------------------------------------------------------ rf4
  realityFlow('rf4_bangla_200_month_money', 'Ride & food',
      'Bangla money: last month never counts; ১,২৩,৪৫৬.৭৮ -> 12345678 poisha + month total; Edit in Bangla digits keeps the poisha; "Tk. 500" = 50000 poisha; ride + diary + form at 200%',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    await _clearLocal(f);
    await f.net(() async {
      for (final r in await _ordersRaw(api)) {
        await api.deleteItem(_orders, (r['id'] as num).toInt());
      }
    });
    final now = DateTime.now();
    final prev = DateTime(now.year, now.month - 1, 1);
    String iso(DateTime d) => '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-'
        '${d.day.toString().padLeft(2, '0')}';
    try {
      await f.step('last month\'s ৳৫০০ order (server) + open the diary', () async {
        await f.net(() => api.createItem(_orders,
            {'date': iso(prev), 'provider': 'foodpanda', 'what': 'পুরোনো $_tag', 'amount': 50000}));
        await _openRide(f);
        final card = find.byKey(const ValueKey('ride-food-log'));
        await f.scrollToBuilt(card, what: 'food-order diary card');
        await f.tap(card, settleSeconds: 3);
        await f.waitFor(find.byType(FoodLogScreen), what: 'diary');
        await f.waitFor(find.byKey(const ValueKey('food-month-spent')), seconds: 20, what: 'month total');
        f.expectVisible(find.text('৳০'), 'this month ৳০ (last month not counted)');
        await f.shot('diary-last-month-only');
      });
      await f.step('order ১,২৩,৪৫৬.৭৮ -> server 12345678 poisha, month ৳১,২৩,৪৫৬.৭৮, ১টি অর্ডার', () async {
        final empty = find.byKey(const ValueKey('life-empty-add'));
        await f.tap(empty.evaluate().isNotEmpty ? empty : find.byKey(const ValueKey('life-add')),
            settleSeconds: 2);
        await f.tap(find.byKey(const ValueKey('life-choice-provider-app')), settleSeconds: 1);
        await f.tester.enterText(find.byKey(const ValueKey('life-field-what')), 'দাওয়াত $_tag');
        await f.tester.enterText(find.byKey(const ValueKey('life-field-amount')), '১,২৩,৪৫৬.৭৮');
        await f.pumpFor(const Duration(milliseconds: 400));
        await f.tap(find.byKey(const ValueKey('life-form-save')), settleSeconds: 3);
        await f.eventually('server row 12345678 poisha today', () async {
          final rows = await _ordersRaw(api);
          return rows.any((r) => r['amount'] == 12345678 && r['date'] == iso(now));
        });
        await f.waitFor(find.text('৳১,২৩,৪৫৬.৭৮'), what: 'month total with lakh commas');
        f.expectVisible(find.text(_bd(_bn.p3lFoodOrders(1))), '১টি অর্ডার (last month not counted)');
        await f.shot('diary-lakh-total');
      });
      await f.step('Edit: the amount shows in Bangla digits; saving unchanged keeps 12345678 (one row)', () async {
        final row = find.ancestor(of: _sees('দাওয়াত $_tag'), matching: find.byType(ListTile));
        await f.scrollToBuilt(row, what: 'the order row');
        await f.tap(row.first, settleSeconds: 2);
        final fld = find.byKey(const ValueKey('life-field-amount'));
        await f.waitFor(fld, what: 'edit form');
        final shown = f.tester.widget<TextField>(fld).controller?.text ?? '';
        if (shown != '১২৩৪৫৬.৭৮') throw TestFailure('edit shows "$shown", expected ১২৩৪৫৬.৭৮');
        await f.shot('diary-edit-bn-digits');
        await f.tap(find.byKey(const ValueKey('life-form-save')), settleSeconds: 3);
        await f.eventually('still one row of 12345678 this month', () async {
          final rows = (await _ordersRaw(api)).where((r) => r['date'] == iso(now)).toList();
          return rows.length == 1 && rows.single['amount'] == 12345678;
        });
        await f.waitFor(find.text('৳১,২৩,৪৫৬.৭৮'), what: 'same month total after edit');
      });
      await f.step('small-features: "Tk. 500" is ৳৫০০ (was saved as ৳০.৫০) -> month ৳১,২৩,৯৫৬.৭৮', () async {
        await f.tap(find.byKey(const ValueKey('life-add')), settleSeconds: 2);
        await f.tap(find.byKey(const ValueKey('life-choice-provider-restaurant')), settleSeconds: 1);
        await f.tester.enterText(find.byKey(const ValueKey('life-field-what')), 'চা $_tag');
        await f.tester.enterText(find.byKey(const ValueKey('life-field-amount')), 'Tk. 500');
        await f.pumpFor(const Duration(milliseconds: 400));
        await f.tap(find.byKey(const ValueKey('life-form-save')), settleSeconds: 3);
        await f.eventually('server row 50000 poisha for "Tk. 500"', () async {
          final rows = await _ordersRaw(api);
          return rows.any((r) => '${r['what']}' == 'চা $_tag' && r['amount'] == 50000 && r['date'] == iso(now));
        });
        await f.waitFor(find.text('৳১,২৩,৯৫৬.৭৮'), what: 'month total with ৳৫০০ added');
        f.expectVisible(find.text(_bd(_bn.p3lFoodOrders(2))), '২টি অর্ডার');
        await f.shot('diary-tk-amount');
      });
      await f.step('200% text: diary, add form, Ride & food without layout errors', () async {
        await f.backToHome();
        f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
        try {
          await f.pumpFor(const Duration(seconds: 1));
          await _openRide(f);
          await f.shot('ride-200');
          await f.scrollToBuilt(find.byKey(const ValueKey('ride-provider-pathao')), what: 'Pathao tile at 200%');
          await f.shot('ride-200-providers');
          final card = find.byKey(const ValueKey('ride-food-log'));
          await f.scrollToBuilt(card, what: 'diary card at 200%');
          await f.tap(card, settleSeconds: 3);
          await f.waitFor(find.byKey(const ValueKey('food-month-spent')), seconds: 20, what: 'diary at 200%');
          await f.shot('diary-200');
          _noLayoutError(f, 'diary');
          await f.tap(find.byKey(const ValueKey('life-add')), settleSeconds: 2);
          await f.waitFor(find.byKey(const ValueKey('life-field-amount')), what: 'add form at 200%');
          await f.shot('diary-form-200');
          _noLayoutError(f, 'add form');
          await f.tester.binding.handlePopRoute();
          await f.pumpFor(const Duration(seconds: 1));
        } finally {
          f.tester.platformDispatcher.clearTextScaleFactorTestValue();
        }
      });
    } finally {
      f.tester.platformDispatcher.clearTextScaleFactorTestValue();
      await f.net(() async {
        for (final r in await _ordersRaw(api)) {
          await api.deleteItem(_orders, (r['id'] as num).toInt());
        }
      });
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));
}

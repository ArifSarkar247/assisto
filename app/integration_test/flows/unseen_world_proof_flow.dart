// e2e-27-34 (board row 34: Unseen World — travel discovery, the screen
// "অদেখা বাংলাদেশ") — emulator E2E proof. Run by e2e.yml with
// group=start+jobtravel. The REAL app against the REAL server (/unseen
// attribution); the phone's own hand-offs (share sheet, map app) are faked
// behind their platform channels so nothing leaves the emulator.
//
//   uw1  Bangla discovery: opens without a location prompt, the server's
//        source line, Bangla search ("সাজেক"), category + division filters,
//        save to the wishlist -> the wishlist shows only it -> still saved
//        after the screen is reopened; Share = Bangla name, best time, cost
//        with Bangla digits + separators, the source and a map link;
//        Directions opens the map app at the place
//   uw2  Offline + Bangla 200%: opened with no network the bundled list
//        still shows at once (the honest bundled source line), the
//        wishlist works, Directions still hands the map link over; 200% text:
//        cards, trip ideas, filters, wishlist without layout errors
import 'dart:io';

import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/unseen_world_screen.dart';
import 'package:assisto/widgets/unseen_card.dart';
import 'package:assisto/widgets/unseen_data.dart' show Division;
import 'package:assisto/widgets/unseen_filters.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

final _tag = 'U${DateTime.now().millisecondsSinceEpoch % 100000}';
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

const _urlCh = 'dev.flutter.pigeon.url_launcher_android.UrlLauncherApi.launchUrl';
const _shareCh = MethodChannel('dev.fluttercommunity.plus/share');

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)));

class _Phone {
  final WidgetTester tester;
  _Phone(this.tester);
  final links = <String>[];
  final shared = <String>[];

  void install() {
    final m = tester.binding.defaultBinaryMessenger;
    m.setMockMessageHandler(_urlCh, (ByteData? msg) async {
      final args = const StandardMessageCodec().decodeMessage(msg) as List;
      links.add('${args.first}');
      return const StandardMessageCodec().encodeMessage(<Object?>[true]);
    });
    m.setMockMethodCallHandler(_shareCh, (call) async {
      final a = call.arguments is Map ? call.arguments as Map : const {};
      shared.add('${a['text'] ?? a['uri'] ?? ''}');
      return 'dev.fluttercommunity.plus/share/success';
    });
  }

  void remove() {
    final m = tester.binding.defaultBinaryMessenger;
    m.setMockMessageHandler(_urlCh, null);
    m.setMockMethodCallHandler(_shareCh, null);
  }
}

/// CI host (tools/reality/run_flows.sh) blocks / unblocks the test backend.
Future<void> _net(RFlow f, String arg) async {
  final file = 'uw_netspeed_${arg}_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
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

Future<void> _online(RFlow f) async {
  if (!await f.net(_reachable)) await _net(f, 'unblock');
}

Future<void> _bangla(RFlow f) async {
  if (f.app.locale?.languageCode != 'bn') {
    await f.net(() => f.app.setLocale(const Locale('bn'), syncServer: false));
    await f.pumpFor(const Duration(seconds: 2));
  }
}

Future<void> _english(RFlow f) async {
  f.tester.platformDispatcher.clearTextScaleFactorTestValue();
  await f.backToHome();
  await f.net(() => f.app.setLocale(const Locale('en'), syncServer: false));
  await f.pumpFor(const Duration(seconds: 2));
}

/// Open "অদেখা বাংলাদেশ" the way a user does (drawer search, Bangla).
Future<void> _openUnseen(RFlow f) async {
  try {
    await f.openFromDrawer(_bn.unseenTitle);
  } catch (e) {
    f.note('drawer path failed ($e); pushed the screen');
    await f.backToHome();
    await f.pushScreen(const UnseenWorldScreen());
  }
  await f.waitFor(find.byType(UnseenWorldScreen), seconds: 20, what: 'Unseen World');
}

/// The destination card whose title is [name].
Finder _card(String name) =>
    find.ancestor(of: find.text(name), matching: find.byType(UnseenCard));

Finder _inCard(String name, Finder of) => find.descendant(of: _card(name), matching: of);

/// A chip of the horizontal category bar (scrolled into view like a finger).
Future<void> _chip(RFlow f, String label) => f.tap(
    find.descendant(of: find.byType(UnseenCategoryBar), matching: find.text(label)).first,
    settleSeconds: 1.5);

Future<void> _search(RFlow f, String q) async {
  await f.enter(q, label: _bn.unseenSearchHint);
  await f.pumpFor(const Duration(milliseconds: 800));
}

void _noPermissionPrompt(RFlow f) {
  // the location reason sheet / dialog must not pop up just for opening
  if (find.byType(Dialog).evaluate().isNotEmpty || find.byType(BottomSheet).evaluate().isNotEmpty) {
    throw TestFailure('a dialog / sheet popped up on open (location prompt?)');
  }
}

void registerUnseenWorldProofFlows() {
  final sajek = _bn.lbUwNameSajek;
  final jaflong = _bn.lbUwNameJaflong;

  // ------------------------------------------------------------ uw1
  realityFlow('uw1_find_save_share_bn', 'Unseen World',
      'Bangla: no location prompt on open, server source line, search "সাজেক", search by division / typed য় / Sreemangal, category + division filters, wishlist kept after reopening, Share (Bangla, digits, source, map link), Directions opens the map',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final phone = _Phone(f.tester)..install();
    try {
      await f.step('open অদেখা বাংলাদেশ (drawer): list at once, no prompt, the server source line', () async {
        await _openUnseen(f);
        await f.waitFor(find.byType(UnseenCard), seconds: 10, what: 'destination cards');
        _noPermissionPrompt(f);
        await f.waitFor(_sees('Wikivoyage / open data'), seconds: 20, what: "the server's source line (/unseen)");
        await f.shot('uw-open');
      });
      await f.step('Bangla search "সাজেক" -> only Sajek Valley', () async {
        await _search(f, 'সাজেক');
        await f.waitFor(find.text(sajek), what: 'Sajek card');
        if (find.byType(UnseenCard).evaluate().length != 1) {
          throw TestFailure('"সাজেক" matched ${find.byType(UnseenCard).evaluate().length} cards');
        }
        f.expectVisible(_inCard(sajek, _sees('৳৪,০০০–৭,০০০')), 'cost with Bangla digits + separators');
        await f.shot('uw-search');
      });
      await f.step('save Sajek to the wishlist', () async {
        await f.tap(_inCard(sajek, find.byTooltip(_bn.unseenAddWishlist)), settleSeconds: 1.5);
        await f.waitFor(_inCard(sajek, find.byTooltip(_bn.unseenRemoveWishlist)), what: 'saved state');
        await f.tap(find.byTooltip(_bn.f2ClearSearch).hitTestable().first, settleSeconds: 1);
      });
      await f.step('small-features: search by division "রাজশাহী", typed য় (U+09DF), other spelling', () async {
        Set<String> shown() => {
              for (final e in find.byType(UnseenCard).evaluate()) (e.widget as UnseenCard).dest.id,
            };
        // a division name used to find nothing ("no place matches")
        await _search(f, 'রাজশাহী');
        await f.waitFor(find.text(_bn.lbUwNamePaharpur), what: 'Paharpur under "রাজশাহী"');
        if (shown().difference({'paharpur', 'mahasthangarh'}).isNotEmpty || shown().length != 2) {
          throw TestFailure('"রাজশাহী" -> ${shown()}');
        }
        await f.shot('uw-search-division');
        // কুয়াকাটা typed with the precomposed য় (some keyboards)
        await f.tap(find.byTooltip(_bn.f2ClearSearch).hitTestable().first, settleSeconds: 1);
        await _search(f, '\u0995\u09C1\u09DF\u09BE\u0995\u09BE\u099F\u09BE');
        await f.waitFor(find.text(_bn.lbUwNameKuakata), what: 'Kuakata (precomposed য়)');
        if (shown().length != 1) throw TestFailure('precomposed কুয়াকাটা -> ${shown()}');
        // the common spelling "Sreemangal"
        await f.tap(find.byTooltip(_bn.f2ClearSearch).hitTestable().first, settleSeconds: 1);
        await _search(f, 'Sreemangal');
        await f.waitFor(find.text(_bn.lbUwNameSrimangal), what: 'Srimangal for "Sreemangal"');
        await f.tap(find.byTooltip(_bn.f2ClearSearch).hitTestable().first, settleSeconds: 1);
      });
      await f.step('category "পাহাড়" -> Sajek; division Sylhet -> Jaflong, not Sajek', () async {
        await _chip(f, _bn.unseenCatHill);
        await f.scrollToBuilt(find.text(sajek), what: 'Sajek under hills');
        if (find.text(jaflong).evaluate().isNotEmpty) throw TestFailure('Jaflong (nature) under hills');
        await _chip(f, _bn.unseenAll);
        await f.tap(find.byTooltip(_bn.unseenDivision), settleSeconds: 1.5);
        await f.tap(find.widgetWithText(CheckedPopupMenuItem<String>, _bn.unseenDivSylhet), settleSeconds: 2);
        await f.scrollToBuilt(_card(jaflong), what: 'Jaflong under Sylhet');
        final other = [
          for (final e in find.byType(UnseenCard).evaluate())
            if ((e.widget as UnseenCard).dest.division != Division.sylhet) (e.widget as UnseenCard).dest.id,
        ];
        if (other.isNotEmpty) throw TestFailure('Sylhet filter shows places from other divisions: $other');
        await f.shot('uw-sylhet');
        await f.tap(find.byTooltip(_bn.unseenDivision), settleSeconds: 1.5);
        await f.tap(find.widgetWithText(CheckedPopupMenuItem<String>, _bn.unseenAllDivisions), settleSeconds: 2);
        // "All divisions" really clears the filter (it used to do nothing)
        await f.scrollToBuilt(_card(sajek), what: 'Sajek back after "all divisions"');
      });
      await f.step('wishlist shows only Sajek, and still after reopening the screen', () async {
        await _chip(f, _bn.unseenWishlist);
        await f.waitFor(_card(sajek), what: 'Sajek in the wishlist');
        if (find.byType(UnseenCard).evaluate().length != 1) throw TestFailure('wishlist is not just Sajek');
        await f.back();
        await _openUnseen(f);
        await _chip(f, _bn.unseenWishlist);
        await f.waitFor(_card(sajek), seconds: 10, what: 'Sajek still saved after reopening');
        await f.shot('uw-wishlist');
      });
      await f.step('Share: Bangla name, best time, cost in Bangla digits, the source, a map link', () async {
        await f.tap(_inCard(sajek, find.text(_bn.unseenShare)), settleSeconds: 2);
        if (phone.shared.length != 1) throw TestFailure('share calls: ${phone.shared}');
        final s = phone.shared.single;
        for (final want in [sajek, _bn.unseenBestSeason, '৪,০০০', '৭,০০০', 'unseenbangladesh.com',
            'https://www.google.com/maps/search/?api=1&query=23.382,92.292']) {
          if (!s.contains(want)) throw TestFailure('shared text has no "$want":\n$s');
        }
      });
      await f.step('Directions opens the map app at Sajek', () async {
        await f.tap(_inCard(sajek, find.text(_bn.unseenDirections)), settleSeconds: 2);
        if (!phone.links.any((l) => l.startsWith('https://www.google.com/maps/dir/?api=1&destination=23.382,92.292'))) {
          throw TestFailure('map links: ${phone.links}');
        }
      });
    } finally {
      phone.remove();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ uw2
  realityFlow('uw2_offline_directions_bn200', 'Unseen World',
      'No network: the list shows at once with the bundled source line, wishlist + Directions work; Bangla 200%: cards, trip ideas, filters, wishlist without layout errors',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final phone = _Phone(f.tester)..install();
    try {
      await f.step('opened with NO network -> the list within 5 s, bundled source line', () async {
        await f.backToHome();
        await _net(f, 'block');
        await _openUnseen(f);
        final t0 = DateTime.now();
        await f.waitFor(find.byType(UnseenCard), seconds: 5, what: 'cards offline within 5 s');
        f.note('offline list after ${DateTime.now().difference(t0).inMilliseconds} ms');
        await f.waitFor(_sees(_bn.unseenAttribution), seconds: 30, what: 'the bundled source line');
        _noPermissionPrompt(f);
        await f.shot('uw-offline');
      });
      await f.step('offline: save Jaflong, wishlist, Directions hand-off', () async {
        await _search(f, 'জাফলং');
        await f.waitFor(_card(jaflong), what: 'Jaflong offline');
        await f.tap(_inCard(jaflong, find.byTooltip(_bn.unseenAddWishlist)), settleSeconds: 1.5);
        await f.tap(_inCard(jaflong, find.text(_bn.unseenDirections)), settleSeconds: 2);
        if (!phone.links.any((l) => l.contains('/maps/dir/'))) throw TestFailure('no map hand-off offline: ${phone.links}');
        await f.tap(find.byTooltip(_bn.f2ClearSearch).hitTestable().first, settleSeconds: 1);
        await _chip(f, _bn.unseenWishlist);
        await f.waitFor(_card(jaflong), what: 'Jaflong in the wishlist offline');
        await _net(f, 'unblock');
      });
      await f.step('Bangla at 200% text: wishlist, all cards, trip ideas, division menu', () async {
        await f.backToHome();
        f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
        await f.pumpFor(const Duration(seconds: 1));
        await _openUnseen(f);
        await f.waitFor(find.byType(UnseenCard), seconds: 10, what: 'cards at 200%');
        await f.shot('uw-200-list');
        final trips = find.text(_bn.unseenTripIdeas);
        await f.scrollToBuilt(trips, what: 'trip ideas at 200%');
        final tile = find.byType(ExpansionTile);
        await f.scrollToBuilt(tile, what: 'a trip idea');
        await f.tap(tile.first, settleSeconds: 1.5);
        await f.shot('uw-200-trip');
        await _chip(f, _bn.unseenWishlist);
        await f.shot('uw-200-wishlist');
        await f.tap(find.byTooltip(_bn.unseenDivision), settleSeconds: 1.5);
        await f.shot('uw-200-division');
        await f.tester.binding.handlePopRoute();
        await f.pumpFor(const Duration(seconds: 1));
        final e = f.tester.takeException();
        if (e != null) throw TestFailure('layout error at 200% Bangla: ${'$e'.split('\n').first}');
      });
    } finally {
      phone.remove();
      f.tester.platformDispatcher.clearTextScaleFactorTestValue();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));
}

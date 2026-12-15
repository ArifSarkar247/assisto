// e2e-22-37 (board row 37: food photo -> calories) — emulator E2E proof.
// Run by e2e.yml with group=start+photofood (settings_e2eproof + the
// seed_photo_food seed: `food_calories` allow-listed for demo user A, A a
// FREE user with test credits). The REAL app against the REAL server; only
// the vision model's words are the CI fake (backend/ci_e2e/fakes.py
// fake_food_vision, marked "(CI)"). The test photos are GENERATED colour
// plates (never a real person): orange = rice + dal, blue = "the vision
// provider is down".
//
//   fc1  Bangla: photo of the plate -> "Use N credits" -> the answer + the
//        dishes it found (only ids from the cited table; the made-up one is
//        dropped) -> tap rice -> 1 plate = 351 kcal (FCT Bangladesh 2013,
//        111 kcal/100 g x 316 g) -> logged -> today's card; the server row and
//        exactly N credits charged
//   fc2  The vision provider fails -> honest Bangla line "no credits were
//        used", balance unchanged; offline -> the photo answer says so and
//        the list entry is NOT silently lost (honest "couldn't save"); back
//        online -> Try again works
//   fc3  Bangla list: search "মসুর" -> red lentil 1 bowl = 279 kcal -> logged;
//        goal 1800 saved; delete the entry (confirm) -> gone on the server
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/food_calories_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:image/image.dart' as img;
import 'package:image_picker_platform_interface/image_picker_platform_interface.dart';
import 'package:path_provider/path_provider.dart';

import '../support/harness.dart';

final _tag = 'F${DateTime.now().millisecondsSinceEpoch % 100000}';
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

ApiClient _apiA(RFlow f) {
  final c = ApiClient.detached(f.app.api.token ?? '');
  c.lang = 'bn';
  return c;
}

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)) ||
    (w is SelectableText && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)));

String _bd(Object v) {
  const d = '০১২৩৪৫৬৭৮৯';
  return '$v'.replaceAllMapped(RegExp(r'[0-9]'), (m) => d[int.parse(m[0]!)]);
}

/// A generated "plate" photo: [warm] = orange rice + yellow dal on a cream
/// plate; otherwise a plain BLUE plate (the CI vision fake fails on blue).
Future<String> _plate(String name, {required bool warm}) async {
  final im = img.Image(width: 360, height: 360);
  if (warm) {
    img.fill(im, color: img.ColorRgb8(236, 200, 120));
    img.fillCircle(im, x: 180, y: 180, radius: 160, color: img.ColorRgb8(250, 236, 200));
    img.fillCircle(im, x: 130, y: 170, radius: 70, color: img.ColorRgb8(245, 240, 225));
    img.fillCircle(im, x: 240, y: 200, radius: 55, color: img.ColorRgb8(230, 170, 40));
  } else {
    img.fill(im, color: img.ColorRgb8(30, 60, 200));
    img.fillCircle(im, x: 180, y: 180, radius: 140, color: img.ColorRgb8(40, 80, 220));
  }
  final dir = await getTemporaryDirectory();
  final f = File('${dir.path}/$name.png');
  await f.writeAsBytes(img.encodePng(im));
  return f.path;
}

class _FakePicker extends ImagePickerPlatform {
  _FakePicker(this.path);
  final String path;
  @override
  Future<XFile?> getImageFromSource(
          {required ImageSource source, ImagePickerOptions options = const ImagePickerOptions()}) async =>
      XFile(path);
  @override
  Future<List<XFile>> getMedia({required MediaOptions options}) async => [XFile(path)];
  @override
  Future<List<XFile>> getMultiImageWithOptions(
          {MultiImagePickerOptions options = const MultiImagePickerOptions()}) async =>
      [XFile(path)];
}

/// CI host (tools/reality/run_flows.sh) blocks / unblocks the test backend.
Future<void> _net(RFlow f, String arg) async {
  final file = 'fc_netspeed_${arg}_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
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

Future<int> _balance(RFlow f, ApiClient api) async =>
    ((await f.net(() => api.getJson('/chat-vision/config')))['balance'] as num).toInt();

/// Credits the photo answer costs a FREE user right now (server quote).
Future<int> _photoPrice(RFlow f, ApiClient api) async {
  final q = (await f.net(() => api.getJson('/chat-vision/config')))['quote'] as Map;
  for (final o in (q['options'] as List? ?? const [])) {
    if (o is Map && o['via'] == 'credits') return (o['credits'] as num).toInt();
  }
  throw TestFailure('no credits option for a photo answer: $q');
}

Future<List<Map<String, dynamic>>> _log(RFlow f, ApiClient api) async =>
    [for (final r in await f.net(() => api.listItems(foodLogPath))) r.cast<String, dynamic>()];

// f.eventually probes already run outside fake time: never f.net inside them
// (a nested runAsync throws and the probe never confirms)
Future<List<Map<String, dynamic>>> _logRaw(ApiClient api) async => await api.listItems(foodLogPath);

Future<int> _balanceRaw(ApiClient api) async =>
    ((await api.getJson('/chat-vision/config'))['balance'] as num).toInt();

Future<List<Map<String, dynamic>>> _outbox(RFlow f, ApiClient api, String kind, double since) async {
  final r = await f.net(() => api.getJson('/ci-e2e/outbox?since=$since&kind=$kind'));
  return [for (final x in (r['rows'] as List? ?? const [])) (x as Map).cast<String, dynamic>()];
}

Future<double> _now(RFlow f, ApiClient api) async =>
    ((await f.net(() => api.getJson('/ci-e2e/outbox?kind=none')))['now'] as num).toDouble();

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

/// Open "খাবারের ক্যালরি" the way a user does (drawer search, Bangla).
Future<void> _openFood(RFlow f) async {
  try {
    await f.openFromDrawer(_bn.foodTitle);
  } catch (e) {
    f.note('drawer path failed ($e); pushed the screen');
    await f.backToHome();
    await f.pushScreen(const FoodCaloriesScreen());
  }
  await f.waitFor(find.byKey(const Key('food-pick')), seconds: 25, what: 'food calories screen');
}

/// Back to the top of the food screen (the list is lazy: the today card and
/// the photo button are not built while scrolled down).
Future<void> _top(RFlow f) async {
  final sc = find.byWidgetPredicate((w) =>
      w is Scrollable && axisDirectionToAxis(w.axisDirection) == Axis.vertical).hitTestable();
  for (var i = 0; i < 12 && sc.evaluate().isNotEmpty; i++) {
    if (find.byKey(const Key('food-photo')).hitTestable().evaluate().isNotEmpty &&
        (find.byKey(const Key('food-today')).evaluate().isNotEmpty ||
            find.byKey(const Key('food-empty')).evaluate().isNotEmpty)) {
      break;
    }
    await f.tester.drag(sc.first, const Offset(0, 400), warnIfMissed: false);
    await f.tester.pump(const Duration(milliseconds: 350));
  }
}

/// A flow that failed while offline must not break the next one.
Future<void> _online(RFlow f) async {
  if (!await f.net(_reachable)) await _net(f, 'unblock');
}

/// Tap the photo button -> the sheet -> Gallery (the picker is the fake).
Future<void> _photo(RFlow f) async {
  await _top(f);
  await f.tap(find.byKey(const Key('food-photo')), settleSeconds: 2);
  await f.tap(find.text(_bn.h1PhotoGallery).hitTestable(), settleSeconds: 3);
}

Finder _useCredits(int n) => find.widgetWithText(OutlinedButton, _bn.h1UseCredits(_bd(n)));

void registerFoodCaloriesProofFlows() {
  // ------------------------------------------------------------ fc1
  realityFlow('fc1_food_photo_to_log', 'Food calories',
      'Bangla: plate photo -> credits -> dishes from the cited table -> rice 1 plate = 351 kcal -> logged; exactly the quoted credits charged',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    final since = await _now(f, api);
    final price = await _photoPrice(f, api);
    final before = await _balance(f, api);
    final logBefore = (await _log(f, api)).length;
    await f.step('open Food calories (Bangla) -> photo button ready', () async {
      await _openFood(f);
      await f.waitFor(find.byKey(const Key('food-photo')), what: 'photo button (vision ready)');
      await f.shot('food-open-bn');
    });
    await f.step('photo of the plate -> "Use $price credits" -> answer + found dishes', () async {
      ImagePickerPlatform.instance = _FakePicker(await f.net(() => _plate('fc1_$_tag', warm: true)));
      await _photo(f);
      await f.waitFor(_useCredits(price), seconds: 30, what: 'Use $price credits button');
      await f.shot('food-offer');
      await f.tap(_useCredits(price), settleSeconds: 3);
      await f.waitFor(_sees('ভাত আর ডাল'), seconds: 60, what: 'the photo answer (Bangla)');
      await f.waitFor(_sees(_bn.foodRecognised), seconds: 10, what: '"found in the photo" line');
      await f.waitFor(find.widgetWithText(ActionChip, 'ভাত (সাদা)'), what: 'rice chip');
      await f.waitFor(find.widgetWithText(ActionChip, 'ডাল (তেল-ফোড়নসহ)'), what: 'dal chip');
      if (find.byType(ActionChip).evaluate().length != 2) {
        throw TestFailure('expected exactly 2 dish chips (the made-up id must be dropped), '
            'saw ${find.byType(ActionChip).evaluate().length}');
      }
      await f.shot('food-found');
    });
    await f.step('server: exactly $price credits charged; the photo reached vision as purpose food', () async {
      final after = await _balance(f, api);
      if (before - after != price) {
        throw TestFailure('charged ${before - after} credits, the quote said $price ($before -> $after)');
      }
      final vis = await _outbox(f, api, 'vision', since);
      final food = vis.where((r) => r['purpose'] == 'food').toList();
      if (food.isEmpty || food.last['colour'] != 'warm' || ((food.last['bytes'] as num?) ?? 0) < 500) {
        throw TestFailure('the plate photo never reached vision as a food photo: $vis');
      }
      f.note('photo answer: $price credits ($before -> $after)');
    });
    await f.step('tap rice -> 1 plate (316 g) = ৩৫১ ক্যালরি with the FCT source -> Add', () async {
      await f.tap(find.widgetWithText(ActionChip, 'ভাত (সাদা)'), settleSeconds: 2);
      await f.waitFor(find.byKey(const Key('food-source-line')), what: 'cited source line');
      if (_sees('FCT').evaluate().isEmpty) throw TestFailure('rice is not cited to FCT Bangladesh 2013');
      final k = await f.waitFor(find.byKey(const Key('food-kcal')), what: 'kcal');
      final kt = (f.tester.widget<Text>(k).data ?? '');
      if (!kt.contains('৩৫১')) throw TestFailure('1 plate of rice shows "$kt", expected ৩৫১ ক্যালরি');
      await f.shot('food-portion');
      await f.tap(find.byKey(const Key('food-add')), settleSeconds: 3);
    });
    await f.step('logged: today card + the server row (dish bhat, 351 kcal, via photo, FCT)', () async {
      await f.pumpFor(const Duration(seconds: 1));
      await _top(f);
      await f.waitFor(find.byKey(const Key('food-today')), what: 'today card');
      final rows = await _log(f, api);
      if (rows.length != logBefore + 1) throw TestFailure('log rows $logBefore -> ${rows.length}');
      final r = rows.firstWhere((x) => x['dish'] == 'bhat' && x['via'] == 'photo',
          orElse: () => throw TestFailure('no rice row from the photo: $rows'));
      if ((r['kcal'] as num).round() != 351 || r['src'] != 'fct' || (r['grams'] as num).round() != 316) {
        throw TestFailure('wrong row: $r');
      }
      final today = rows.where((x) => x['date'] == r['date']).fold<num>(0, (a, x) => a + ((x['kcal'] as num?) ?? 0));
      await f.waitFor(_sees(_bn.foodEatenOfGoal(_bd(today.round()), _bd(2000))), what: 'eaten of goal');
      await f.shot('food-logged');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ fc2
  realityFlow('fc2_food_photo_fail_refund_offline', 'Food calories',
      'Vision provider fails -> honest Bangla line, no credits used; offline -> honest lines, nothing lost silently; online -> Try again',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    final since = await _now(f, api);
    final price = await _photoPrice(f, api);
    final before = await _balance(f, api);
    await f.step('open Food calories', () => _openFood(f));
    await f.step('provider down: photo -> credits -> "no credits were used" (Bangla)', () async {
      ImagePickerPlatform.instance = _FakePicker(await f.net(() => _plate('fc2_$_tag', warm: false)));
      await _photo(f);
      await f.tap(await f.waitFor(_useCredits(price), seconds: 30, what: 'credits button'), settleSeconds: 3);
      await f.waitFor(_sees('কোনো ক্রেডিট কাটা হয়নি'), seconds: 60, what: 'honest failure line');
      await f.waitFor(find.text(_bn.h1TryAgain), what: 'Try again');
      await f.shot('food-provider-failed');
    });
    await f.step('server: refunded (balance unchanged), the failure reached the provider once', () async {
      await f.eventually('balance back to $before', () async => (await _balanceRaw(api)) == before);
      final vis = (await _outbox(f, api, 'vision', since)).where((r) => r['failed'] == true).toList();
      if (vis.isEmpty) throw TestFailure('the failing call never reached the (fake) provider');
      f.note('failed photo: charged $price then refunded -> balance $before');
    });
    await f.step('offline: a new photo -> honest "couldn\'t reach Assisto" (nothing charged)', () async {
      await _net(f, 'block');
      ImagePickerPlatform.instance = _FakePicker(await f.net(() => _plate('fc2b_$_tag', warm: true)));
      await _photo(f);
      await f.waitFor(_sees(_bn.h1DetailedOffline), seconds: 45, what: 'offline line on the photo');
      await f.shot('food-photo-offline');
    });
    await f.step('offline: list entry -> honest "couldn\'t save" (no fake success)', () async {
      await _top(f);
      await f.tap(find.byKey(const Key('food-pick')), settleSeconds: 2);
      await f.tap(find.text('খিচুড়ি').hitTestable(), settleSeconds: 2);
      await f.tap(find.byKey(const Key('food-add')), settleSeconds: 2);
      await f.waitFor(_sees(_bn.foodSaveFail), seconds: 40, what: 'honest save failure');
      await f.shot('food-save-offline');
    });
    await f.step('back online -> Try again on the photo -> the offer returns', () async {
      await _net(f, 'unblock');
      final retry = find.text(_bn.h1TryAgain).hitTestable();
      await _top(f);
      await f.scrollTo(retry);
      await f.tap(retry.first, settleSeconds: 3);
      await f.waitFor(_useCredits(price), seconds: 40, what: 'credits offer after Try again');
      final rows = await _log(f, api);
      if (rows.any((x) => x['dish'] == 'khichuri')) {
        throw TestFailure('the offline entry was saved after all (the screen said it was not): $rows');
      }
      if (await _balance(f, api) != before) throw TestFailure('balance changed while offline');
      await f.shot('food-back-online');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 7));

  // ------------------------------------------------------------ fc3
  realityFlow('fc3_food_list_goal_delete', 'Food calories',
      'Bangla list: search মসুর -> 1 bowl = 279 kcal -> logged; goal 1800 saved; delete -> gone on the server',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    await f.step('open Food calories', () => _openFood(f));
    await f.step('list: search "মসুর" -> red lentil 1 bowl (180 g) = ২৭৯ ক্যালরি -> Add', () async {
      await _top(f);
      await f.tap(find.byKey(const Key('food-pick')), settleSeconds: 2);
      await f.tester.enterText(find.byKey(const Key('food-search')), 'মসুর');
      await f.pumpFor(const Duration(seconds: 1));
      await f.tap(find.text('মসুর ডাল (সেদ্ধ, তেল ছাড়া)').hitTestable(), settleSeconds: 2);
      final kt = f.tester.widget<Text>(await f.waitFor(find.byKey(const Key('food-kcal')))).data ?? '';
      if (!kt.contains('২৭৯')) throw TestFailure('1 bowl red lentil shows "$kt", expected ২৭৯');
      await f.shot('food-list-portion');
      await f.tap(find.byKey(const Key('food-add')), settleSeconds: 3);
      await f.eventually('the lentil row is on the server',
          () async => (await _logRaw(api)).any((x) => x['dish'] == 'dal_mosur' && x['via'] == 'list'
              && (x['kcal'] as num).round() == 279));
    });
    await f.step('goal 1800 -> saved on the server -> card shows ১৮০০', () async {
      await _top(f);
      await f.tap(find.byKey(const Key('food-goal')), settleSeconds: 2);
      await f.tester.enterText(find.byKey(const Key('food-goal-field')), '১৮০০');
      await f.pumpFor(const Duration(milliseconds: 600));
      await f.tap(find.byKey(const Key('food-goal-save')), settleSeconds: 3);
      await f.eventually('goal 1800 saved', () async {
        final g = await api.listItems(foodGoalPath);
        return g.isNotEmpty && (g.first['kcal'] as num).round() == 1800;
      });
      await _top(f);
      await f.waitFor(_sees(_bd(1800)), what: 'goal ১৮০০ on the card');
      await f.shot('food-goal');
    });
    await f.step('delete the lentil entry (confirm) -> gone on the server', () async {
      final tile = find.ancestor(
          of: find.text('মসুর ডাল (সেদ্ধ, তেল ছাড়া)'), matching: find.byType(ListTile));
      await f.scrollTo(tile);
      await f.tap(find.descendant(of: tile.first, matching: find.byTooltip(_bn.delete)), settleSeconds: 2);
      await f.tap(find.widgetWithText(FilledButton, _bn.delete).hitTestable(), settleSeconds: 3);
      await f.eventually('the lentil row is deleted',
          () async => !(await _logRaw(api)).any((x) => x['dish'] == 'dal_mosur'));
      await f.shot('food-deleted');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));
}

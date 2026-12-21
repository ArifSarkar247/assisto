// e2e-42-44 (board row 44: farmer mode) — emulator E2E proof. Run by e2e.yml
// with group=start+wedfarm (settings_e2eproof + the seed_wed_farm seed: A's
// farmer rows cleared, A a FREE user with test credits). The REAL app
// against the REAL server; only the vision model's words are the CI fake
// (backend/ci_e2e/fakes.py fake_crop_vision, marked "(CI)") and the phone's
// own "call 16123" hand-off (url_launcher, so nothing dials). The test photos
// are GENERATED colour plates: green = a rice leaf, blue = "the vision
// provider is down".
//
//   fm1  Bangla ledger + livestock: Help -> "my farm khata" -> Boro rice,
//        cost ১২,০০০ / sale ১৮,৫০০ (Bangla digits) -> net profit ৳৬৫০০ and
//        the server row; edit the sale to ২০,০০০ -> ৳৮০০০; 2 cows vaccinated
//        7 months ago -> "vaccine due"; delete the crop (confirm) -> gone
//   fm2  Crop photo: disease check -> photo check -> leaf photo -> "Use N
//        credits" -> likely disease + the 16123 note; the model's spray DOSE
//        is never shown (removed + said so); exactly N credits; provider
//        down -> "no credits were used" + refund
//   fm3  Offline + Bangla 200%: a crop saved offline -> honest "couldn't
//        save" + Try again keeps the typed row -> online -> saved once;
//        opened with no network -> Help still works (symptom picker, care
//        steps, 16123 dials), the khata says it could not load + Try again;
//        200% text: help, khata, forms, disease screen without layout errors
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/farmer_mode_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:image/image.dart' as img;
import 'package:image_picker_platform_interface/image_picker_platform_interface.dart';
import 'package:path_provider/path_provider.dart';

import '../support/harness.dart';

final _tag = 'K${DateTime.now().millisecondsSinceEpoch % 100000}';
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

const _urlCh = 'dev.flutter.pigeon.url_launcher_android.UrlLauncherApi.launchUrl';
const _field = 'উত্তরের বোরো ক্ষেত';
const _stockPath = 'farmer/livestock'; // the livestock collection

String _bd(Object v) {
  const d = '০১২৩৪৫৬৭৮৯';
  return '$v'.replaceAllMapped(RegExp(r'[0-9]'), (m) => d[int.parse(m[0]!)]);
}

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)) ||
    (w is SelectableText && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)));

ApiClient _apiA(RFlow f) {
  final c = ApiClient.detached(f.app.api.token ?? '');
  c.lang = 'bn';
  return c;
}

class _Links {
  final WidgetTester tester;
  _Links(this.tester);
  final links = <String>[];
  void install() => tester.binding.defaultBinaryMessenger.setMockMessageHandler(_urlCh,
          (ByteData? msg) async {
        final args = const StandardMessageCodec().decodeMessage(msg) as List;
        links.add('${args.first}');
        return const StandardMessageCodec().encodeMessage(<Object?>[true]);
      });
  void remove() => tester.binding.defaultBinaryMessenger.setMockMessageHandler(_urlCh, null);
}

/// A generated "leaf" photo: [green] = a rice leaf with brown spots;
/// otherwise a plain BLUE plate (the CI vision fake fails on blue).
Future<String> _leaf(String name, {required bool green}) async {
  final im = img.Image(width: 360, height: 360);
  if (green) {
    img.fill(im, color: img.ColorRgb8(70, 150, 60));
    img.fillCircle(im, x: 120, y: 150, radius: 22, color: img.ColorRgb8(130, 90, 40));
    img.fillCircle(im, x: 230, y: 220, radius: 18, color: img.ColorRgb8(130, 90, 40));
  } else {
    img.fill(im, color: img.ColorRgb8(30, 60, 200));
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
  final file = 'fm_netspeed_${arg}_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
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

/// Open "কৃষক মোড" the way a user does (drawer search, Bangla).
Future<void> _openFarmer(RFlow f) async {
  try {
    await f.openFromDrawer(_bn.farmerTitle);
  } catch (e) {
    f.note('drawer path failed ($e); pushed the screen');
    await f.backToHome();
    await f.pushScreen(const FarmerModeScreen());
  }
  await f.waitFor(find.byType(FarmerModeScreen), seconds: 20, what: 'farmer mode');
}

Future<List<Map<String, dynamic>>> _rows(ApiClient api, String path) async =>
    [for (final r in await api.listItems(path)) r.cast<String, dynamic>()];

Future<void> _tab(RFlow f, String label) =>
    f.tap(find.widgetWithText(Tab, label), settleSeconds: 2);

/// The "add" button of a farmer tab: the big FAB, or the welcome button.
Future<void> _add(RFlow f, String label) async {
  final b = find.text(label).hitTestable();
  await f.waitFor(b, seconds: 15, what: '"$label"');
  await f.tap(b, settleSeconds: 2);
}

Future<void> _pickDropdown(RFlow f, String item) async {
  await f.tap(find.byType(DropdownButtonFormField<String>).first, settleSeconds: 1.5);
  await f.tap(find.text(item).last, settleSeconds: 1.5);
}

/// Fill the crop sheet (name, Boro rice, cost, sale) and Save.
Future<void> _fillCrop(RFlow f, {required String cost, required String income}) async {
  await f.enter(_field, label: _bn.farmerFieldName);
  await _pickDropdown(f, _bn.farmerCropBoroRice);
  await f.enter(cost, label: _bn.farmerFieldCost);
  await f.enter(income, label: _bn.farmerFieldIncome);
  await f.shot('farm-crop-form');
  await f.tap(find.widgetWithText(FilledButton, _bn.save).hitTestable().last, settleSeconds: 3);
}

Future<int> _balance(RFlow f, ApiClient api) async =>
    ((await f.net(() => api.getJson('/chat-vision/config')))['balance'] as num).toInt();

Future<int> _balanceRaw(ApiClient api) async =>
    ((await api.getJson('/chat-vision/config'))['balance'] as num).toInt();

Future<int> _photoPrice(RFlow f, ApiClient api) async {
  final q = (await f.net(() => api.getJson('/chat-vision/config')))['quote'] as Map;
  for (final o in (q['options'] as List? ?? const [])) {
    if (o is Map && o['via'] == 'credits') return (o['credits'] as num).toInt();
  }
  throw TestFailure('no credits option for a photo answer: $q');
}

Future<List<Map<String, dynamic>>> _outbox(RFlow f, ApiClient api, String kind, double since) async {
  final r = await f.net(() => api.getJson('/ci-e2e/outbox?since=$since&kind=$kind'));
  return [for (final x in (r['rows'] as List? ?? const [])) (x as Map).cast<String, dynamic>()];
}

Future<double> _now(RFlow f, ApiClient api) async =>
    ((await f.net(() => api.getJson('/ci-e2e/outbox?kind=none')))['now'] as num).toDouble();

Finder _useCredits(int n) => find.widgetWithText(OutlinedButton, _bn.h1UseCredits(_bd(n)));

/// Help -> disease check -> (photo card) "open photo check" -> attach.
Future<void> _photoCheck(RFlow f, String photoPath) async {
  ImagePickerPlatform.instance = _FakePicker(photoPath);
  final attach = find.byTooltip(_bn.h1AttachPhoto);
  await f.scrollToBuilt(attach, seconds: 20, what: 'the crop photo button');
  await f.tap(attach.first, settleSeconds: 2);
  await f.tap(find.text(_bn.h1PhotoGallery).hitTestable(), settleSeconds: 3);
}

void registerFarmerProofFlows() {
  // ------------------------------------------------------------ fm1
  realityFlow('fm1_ledger_livestock_bn', 'Farmer mode',
      'Bangla khata: Boro rice ১২,০০০ / ১৮,৫০০ -> ৳৬,৫০০ profit (server row); unreadable amount refused; edit -> ৳৮,০০০; 2 cows vaccinated 7 months ago -> due; delete',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    await f.step('open কৃষক মোড (drawer) -> Help tiles -> "my farm khata"', () async {
      await _openFarmer(f);
      await f.waitFor(find.byKey(const ValueKey('farm_tile_disease')), what: 'help tiles');
      await f.shot('farm-help');
      // the tile list is lazy: the khata tile (6th) is built once scrolled to
      await f.scrollToBuilt(find.byKey(const ValueKey('farm_tile_khata')), what: 'khata tile');
      await f.tap(find.byKey(const ValueKey('farm_tile_khata')), settleSeconds: 2);
    });
    await f.step('add Boro rice: cost ১২,০০০, sale ১৮,৫০০ (Bangla digits) -> saved', () async {
      await _add(f, _bn.farmerAddRecord);
      await _fillCrop(f, cost: '১২,০০০', income: '১৮,৫০০');
      await f.waitFor(_sees(_field), seconds: 15, what: 'the crop card');
      final rows = await f.net(() => _rows(api, 'farmer/records'));
      final r = rows.firstWhere((x) => x['name'] == _field,
          orElse: () => throw TestFailure('no crop row on the server: $rows'));
      if (r['crop'] != 'boro_rice' || (r['cost'] as num) != 12000 || (r['income'] as num) != 18500) {
        throw TestFailure('crop row: $r');
      }
    });
    await f.step('summary: net profit ৳৬,৫০০ (lakh-style comma)', () async {
      await f.waitFor(find.text('৳${_bd('6,500')}'), seconds: 10, what: 'net profit ৳৬,৫০০');
      await f.shot('farm-ledger');
    });
    await f.step('small-features: an unreadable sale ("২০ হাজার প্রায়") is refused, not saved as ৳0', () async {
      await f.tap(find.text(_field).hitTestable(), settleSeconds: 2);
      await f.enter('২০ হাজার প্রায়', label: _bn.farmerFieldIncome);
      await f.tap(find.widgetWithText(FilledButton, _bn.save).hitTestable().last, settleSeconds: 2);
      await f.waitFor(_sees(_bn.farmerErrInvalid), seconds: 8, what: 'honest "check the amount" line');
      final rows = await f.net(() => _rows(api, 'farmer/records'));
      if (rows.length != 1 || (rows.first['income'] as num) != 18500) {
        throw TestFailure('an unreadable amount changed the row: $rows');
      }
      await f.shot('farm-bad-amount');
    });
    await f.step('edit the sale to ২০,০০০ -> ৳৮,০০০ (server too)', () async {
      await f.enter('২০,০০০', label: _bn.farmerFieldIncome);
      await f.tap(find.widgetWithText(FilledButton, _bn.save).hitTestable().last, settleSeconds: 3);
      await f.waitFor(find.text('৳${_bd('8,000')}'), seconds: 15, what: 'net profit ৳৮,০০০');
      final rows = await f.net(() => _rows(api, 'farmer/records'));
      if (rows.length != 1 || (rows.first['income'] as num) != 20000) {
        throw TestFailure('after the edit: $rows');
      }
    });
    await f.step('livestock: 2 cows, last vaccinated 7 months ago -> "vaccine due"', () async {
      await _tab(f, _bn.farmerTabLivestock);
      await _add(f, _bn.farmerAddAnimal);
      await _pickDropdown(f, _bn.farmerAnimalCow);
      await f.enter('২', label: _bn.farmerFieldCount);
      await f.tap(find.text(_bn.farmerPickDate).hitTestable(), settleSeconds: 2);
      final dlg = await f.waitFor(find.byType(DatePickerDialog), what: 'date picker');
      final ml = MaterialLocalizations.of(f.tester.element(dlg));
      for (var i = 0; i < 7; i++) {
        await f.tap(find.byTooltip(ml.previousMonthTooltip), settleSeconds: 0.6);
      }
      await f.tap(find.text(ml.formatDecimal(1)).hitTestable(), settleSeconds: 1);
      await f.tap(find.text(ml.okButtonLabel).hitTestable(), settleSeconds: 1.5);
      await f.tap(find.widgetWithText(FilledButton, _bn.save).hitTestable().last, settleSeconds: 3);
      await f.waitFor(_sees(_bn.farmerVaccDue), seconds: 15, what: '"vaccine due" badge');
      final now = DateTime.now();
      final want = DateTime(now.year, now.month - 7, 1);
      final iso = '${want.year}-${want.month.toString().padLeft(2, '0')}-01';
      final rows = await f.net(() => _rows(api, _stockPath));
      if (rows.length != 1 || rows.first['animal'] != 'cow' || rows.first['count'] != 2 ||
          rows.first['last_vaccinated'] != iso) {
        throw TestFailure('livestock row (want cow x2, $iso): $rows');
      }
      await f.shot('farm-livestock-due');
    });
    await f.step('delete the crop (confirm) -> gone on the server', () async {
      await _tab(f, _bn.farmerTabLedger);
      await f.tap(find.text(_field).hitTestable(), settleSeconds: 2);
      final del = find.widgetWithText(TextButton, _bn.delete).hitTestable();
      await f.scrollTo(del);
      await f.tap(del, settleSeconds: 2);
      await f.tap(find.widgetWithText(FilledButton, _bn.delete).hitTestable(), settleSeconds: 3);
      await f.eventually('the crop row is deleted',
          () async => (await _rows(api, 'farmer/records')).isEmpty);
      await f.shot('farm-deleted');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ fm2
  realityFlow('fm2_crop_photo_credits_no_dose', 'Farmer mode',
      'Crop photo: N credits -> likely disease + 16123 note, the spray dose never shown; provider down -> no credits used + refund',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    final since = await _now(f, api);
    final price = await _photoPrice(f, api);
    final before = await _balance(f, api);
    await f.step('Help -> "crop disease" -> photo check is offered -> open it', () async {
      await _openFarmer(f);
      await f.tap(find.byKey(const ValueKey('farm_tile_disease')), settleSeconds: 3);
      await f.waitFor(find.byKey(const ValueKey('farm_dz_photo')), seconds: 20, what: 'photo check card');
      await f.shot('farm-disease');
      await f.tap(find.text(_bn.farmDzPhotoOpen).hitTestable(), settleSeconds: 3);
    });
    await f.step('leaf photo -> "Use $price credits" -> the answer', () async {
      await _photoCheck(f, await f.net(() => _leaf('fm2_$_tag', green: true)));
      await f.tap(await f.waitFor(_useCredits(price), seconds: 30, what: 'Use $price credits'), settleSeconds: 3);
      await f.waitFor(_sees('ব্লাস্ট'), seconds: 60, what: 'the crop answer (Bangla)');
      await f.shot('farm-photo-answer');
    });
    await f.step('the answer: care steps + the 16123 note; the spray dose is NOT shown', () async {
      f.expectVisible(_sees('জমিতে পানি ধরে রাখুন'), 'a care step');
      f.expectVisible(_sees('১৬১২৩'), 'the Krishi Call Centre note');
      if (_sees('০.৬').evaluate().isNotEmpty || _sees('প্রতি লিটার').evaluate().isNotEmpty) {
        await f.shot('farm-photo-dose-shown');
        throw TestFailure('the crop answer shows a spray dose ("০.৬ গ্রাম প্রতি লিটার")');
      }
      f.expectVisible(_sees('স্প্রের মাত্রা সরিয়ে দেওয়া হয়েছে'), 'the honest "dose removed" line');
      // small-features: the dose filter joined every line of EVERY crop
      // answer into one paragraph — the diagnosis and each step stay on
      // their own lines, and no orphan "২." is left where the dose was
      final shown = <String>[
        for (final e in find.byWidgetPredicate((w) => w is Text || w is RichText || w is SelectableText).evaluate())
          switch (e.widget) {
            Text(:final data, :final textSpan) => data ?? textSpan?.toPlainText() ?? '',
            RichText(:final text) => text.toPlainText(),
            SelectableText(:final data, :final textSpan) => data ?? textSpan?.toPlainText() ?? '',
            _ => '',
          },
      ];
      for (final txt in shown) {
        for (final line in txt.split('\n')) {
          if (line.contains('ব্লাস্ট') && line.contains('জমিতে পানি')) {
            await f.shot('farm-photo-one-paragraph');
            throw TestFailure('the crop answer lost its lines: "$line"');
          }
          if (RegExp(r'(^|\s)২\.\s*$').hasMatch(line) || line.contains('২. ৩.')) {
            throw TestFailure('an orphan step number is left where the dose was: "$line"');
          }
        }
      }
    });
    await f.step('server: exactly $price credits; the photo reached vision as a crop photo', () async {
      final after = await _balance(f, api);
      if (before - after != price) {
        throw TestFailure('charged ${before - after} credits, the quote said $price ($before -> $after)');
      }
      final vis = (await _outbox(f, api, 'vision', since)).where((r) => r['purpose'] == 'crop').toList();
      if (vis.isEmpty || ((vis.last['bytes'] as num?) ?? 0) < 500) {
        throw TestFailure('the leaf photo never reached vision as a crop photo');
      }
      f.note('crop photo: $price credits ($before -> $after)');
    });
    await f.step('provider down: blue photo -> "no credits were used" + refund', () async {
      await _photoCheck(f, await f.net(() => _leaf('fm2b_$_tag', green: false)));
      await f.tap(await f.waitFor(_useCredits(price), seconds: 30, what: 'credits button'), settleSeconds: 3);
      await f.waitFor(_sees('কোনো ক্রেডিট কাটা হয়নি'), seconds: 60, what: 'honest failure line');
      final want = before - price;
      await f.eventually('balance back to $want', () async => (await _balanceRaw(api)) == want);
      await f.shot('farm-photo-failed');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));

  // ------------------------------------------------------------ fm3
  realityFlow('fm3_offline_help_retry_bn200', 'Farmer mode',
      'Offline: a crop saved offline is kept + Try again -> saved once; opened offline -> Help, symptom picker, 16123 still work; Bangla 200%',
      (f) async {
    await f.home();
    await _online(f);
    final api = _apiA(f);
    await _bangla(f);
    final links = _Links(f.tester)..install();
    try {
      await f.step('khata loaded, then the network drops -> add a crop -> honest failure + Try again', () async {
        await _openFarmer(f);
        await _tab(f, _bn.farmerTabLedger);
        await _net(f, 'block');
        await _add(f, _bn.farmerAddRecord);
        await _fillCrop(f, cost: '৫,০০০', income: '');
        await f.waitFor(find.byKey(const ValueKey('farm-save-failed')), seconds: 40, what: 'save failed message');
        await f.shot('farm-save-offline');
      });
      await f.step('online -> Try again -> saved exactly once', () async {
        await _net(f, 'unblock');
        await f.tap(find.byKey(const ValueKey('farm-save-retry')), settleSeconds: 4);
        await f.eventually('the crop row is on the server',
            () async => (await _rows(api, 'farmer/records')).where((x) => x['name'] == _field).length == 1);
        await f.waitFor(_sees(_field), seconds: 15, what: 'the crop card');
      });
      await f.step('opened with NO network -> Help works, khata says it could not load', () async {
        await f.backToHome();
        await _net(f, 'block');
        await _openFarmer(f);
        await f.waitFor(find.byKey(const ValueKey('farm_tile_disease')), seconds: 30,
            what: 'Help tiles while offline');
        await f.shot('farm-offline-help');
        await f.tap(find.byKey(const ValueKey('farm_tile_disease')), settleSeconds: 3);
        await f.waitFor(find.byKey(const ValueKey('farm_dz_photo_offline')), seconds: 30,
            what: 'honest "photo check needs internet" line');
        await f.tap(find.byKey(const ValueKey('farm_dz_group_rice')), settleSeconds: 1.5);
        await f.tap(find.byKey(const ValueKey('farm_dz_sign_rice_blast')), settleSeconds: 1.5);
        await f.scrollToBuilt(find.byKey(const ValueKey('farm_dz_result_rice_blast')), what: 'care steps');
        await f.shot('farm-offline-picker');
        final call = find.byKey(const ValueKey('farm_call_16123'));
        await f.scrollToBuilt(call, what: '16123 button');
        await f.tap(call, settleSeconds: 2);
        if (!links.links.any((l) => l == 'tel:16123')) throw TestFailure('16123 was not dialled: ${links.links}');
        await f.back();
        await _tab(f, _bn.farmerTabLedger);
        await f.waitFor(find.text(_bn.retry).hitTestable(), seconds: 15, what: 'khata: Try again');
        await f.shot('farm-offline-khata');
        await _net(f, 'unblock');
        await f.tap(find.text(_bn.retry).hitTestable(), settleSeconds: 4);
        await f.waitFor(_sees(_field), seconds: 20, what: 'the khata after Try again');
      });
      await f.step('Bangla at 200% text: help, khata, crop form, disease screen', () async {
        await f.backToHome();
        f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
        await f.pumpFor(const Duration(seconds: 1));
        await _openFarmer(f);
        await f.waitFor(find.byKey(const ValueKey('farm_tile_disease')), what: 'help at 200%');
        await f.shot('farm-200-help');
        await _tab(f, _bn.farmerTabLedger);
        await f.scrollToBuilt(_sees(_field), what: 'khata at 200% (lazy list)');
        await f.shot('farm-200-khata');
        await f.tap(find.text(_field), settleSeconds: 2);
        await f.shot('farm-200-form');
        await f.tester.binding.handlePopRoute();
        await f.pumpFor(const Duration(seconds: 1));
        await _tab(f, _bn.farmerTabLivestock);
        await f.shot('farm-200-livestock');
        await _tab(f, _bn.farmTabHelp);
        await f.tap(find.byKey(const ValueKey('farm_tile_disease')), settleSeconds: 3);
        await f.tap(find.byKey(const ValueKey('farm_dz_group_rice')), settleSeconds: 1.5);
        await f.shot('farm-200-disease');
        final e = f.tester.takeException();
        if (e != null) throw TestFailure('layout error at 200% Bangla: ${'$e'.split('\n').first}');
      });
    } finally {
      links.remove();
      f.tester.platformDispatcher.clearTextScaleFactorTestValue();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 8));
}

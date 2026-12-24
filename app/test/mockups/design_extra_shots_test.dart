// design-1-batch-e (owner rule: a visible UI change needs a mockup + the
// owner's "yes" BEFORE it reaches main). Extra STATES of screens that
// test/screenshots_test.dart cannot reach by building a widget alone — the
// "watch one short ad?" sheet (opened by a tap, as a user would) and a
// screen with the bottom ad banner (the gallery runs without an ad bridge).
//
// This file must compile on main too: .github/workflows/design-shots.yml
// copies it into the main checkout and runs it there ("before") and on the
// design branch ("after"), so both halves of a mockup are real screenshots of
// real app code. It only uses APIs that exist on both.
//
// Without ASSISTO_DESIGN_SIDE (normal checks) every test is skipped.
import 'dart:io';
import 'dart:ui' as ui;

import 'package:assisto/ads/ad_banner_slot.dart';
import 'package:assisto/ads/ad_placements.dart';
import 'package:assisto/ads/ad_reward_gate.dart';
import 'package:assisto/ads/ad_rules.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

import '../fake_api.dart' show FakeMode;
import '../screenshots_test.dart' show galleryPump, gallerySetUpAll, gallerySpecs;

final _out = Platform.environment['ASSISTO_SHOT_DIR'];
final _only = Platform.environment['ASSISTO_SHOT_ONLY'];
final _side = Platform.environment['ASSISTO_DESIGN_SIDE']; // before | after

typedef _Act = Future<void> Function(WidgetTester tester, AppLocalizations t);

class _Extra {
  const _Extra(this.build, {this.mode = FakeMode.data, this.act, this.setUp, this.tearDown});
  final Widget Function(String lang) build;
  final FakeMode mode;
  final _Act? act;
  final void Function()? setUp;
  final void Function()? tearDown;
}

Future<void> _settle(WidgetTester tester) async {
  await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 400)));
  for (var i = 0; i < 6; i++) {
    await tester.pump(const Duration(milliseconds: 80));
  }
}

/// A stand-in for Google's 320x50 test banner (made-up, no network).
class _ShotHandle implements BannerAdHandle {
  @override
  double get height => 50;
  @override
  Widget view() => Container(
        color: const Color(0xFFECEFF1),
        alignment: Alignment.center,
        child: const Text('Test Ad · 320x50',
            style: TextStyle(color: Color(0xFF37474F), fontSize: 13)),
      );
  @override
  void dispose() {}
}

class _ShotBridge implements BannerBridge {
  @override
  bool get linked => true;
  @override
  Future<BannerAdHandle?> load(String unitId,
          {required double width, required String placement}) async =>
      _ShotHandle();
}

class _GateHost extends StatelessWidget {
  const _GateHost();
  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(t.adGateTitle)),
      body: Center(
        child: FilledButton(
          key: const ValueKey('design-open-gate'),
          onPressed: () => AdRewardGate.run(context,
              placement: 'train_live',
              grant: AdGateGrant.window,
              what: t.adGateWhatTrain,
              unlockId: 'design_shot',
              action: () {}),
          child: const Text('open'),
        ),
      ),
    );
  }
}

final _extras = <String, _Extra>{
  // "Watch one short ad?" before the train's live location (window grant).
  'ad_gate_train': _Extra(
    (_) => const _GateHost(),
    setUp: () {
      AdRewardGate.debugAvailable = (_) async => true;
      AdRewardGate.debugTrainMinutes = () => 15;
    },
    tearDown: () {
      AdRewardGate.debugAvailable = null;
      AdRewardGate.debugTrainMinutes = null;
    },
    act: (tester, t) async {
      await tester.tap(find.byKey(const ValueKey('design-open-gate')));
      await _settle(tester);
      await tester.pump(const Duration(milliseconds: 600));
    },
  ),
  // The dictionary with the bottom banner and its "Remove ads" link.
  'ad_banner_dictionary': _Extra(
    (lang) => gallerySpecs()['dictionary']!.build(lang),
    setUp: () {
      BannerPacer.resetForTest();
      AdBannerSlot.debugBridge = _ShotBridge();
      AdBannerSlot.debugLoadConfig = () async => AdConfig.fromJson({
            'plan': 'free',
            'placements': {'banner': true},
            'banner_screens': AdPlacements.bannerScreens.toList(),
          });
    },
    tearDown: () {
      AdBannerSlot.debugBridge = null;
      AdBannerSlot.debugLoadConfig = null;
    },
    act: (tester, t) async {
      await _settle(tester);
    },
  ),
};

void main() {
  final skip = _out == null || _side == null;
  final o = _only;
  final only = (o == null || o.isEmpty) ? null : o.split(',').toSet();

  setUpAll(() async {
    if (skip) return;
    await gallerySetUpAll();
    Directory(_out!).createSync(recursive: true);
  });

  _extras.forEach((name, x) {
    if (only != null && !only.contains(name)) return;
    for (final lang in ['bn', 'en']) {
      for (final br in [Brightness.light, Brightness.dark]) {
        testWidgets('extra shot $name $lang ${br.name}', skip: skip, (tester) async {
          debugDisableShadows = false;
          x.setUp?.call();
          addTearDown(() => x.tearDown?.call());
          final key = GlobalKey();
          await galleryPump(tester, name, lang, br, x.build(lang), x.mode, key: key);
          if (x.act != null) {
            FocusManager.instance.highlightStrategy = FocusHighlightStrategy.alwaysTouch;
            addTearDown(() =>
                FocusManager.instance.highlightStrategy = FocusHighlightStrategy.automatic);
            await x.act!(tester, lookupAppLocalizations(Locale(lang)));
            FocusManager.instance.primaryFocus?.unfocus();
            await tester.pump(const Duration(milliseconds: 400));
          }
          final boundary = key.currentContext!.findRenderObject() as RenderRepaintBoundary;
          final image = await tester.runAsync(() => boundary.toImage(pixelRatio: 2.0)) as ui.Image;
          final bytes = await tester.runAsync(() => image.toByteData(format: ui.ImageByteFormat.png));
          File('$_out/${name}_${lang}_${br == Brightness.light ? 'light' : 'dark'}.png')
              .writeAsBytesSync(bytes!.buffer.asUint8List());
          image.dispose();
          debugDisableShadows = true;
        });
      }
    }
  });
}

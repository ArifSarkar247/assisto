// cctv-a (owner order 004 A): BEFORE | AFTER mockups for the owner's yes,
// drawn with the REAL screens (sample data only):
//   46 — "Past clips": EZVIZ / Dahua cameras get "<camera>: its own
//        recordings" (today only Imou has it) + the playback page in EZVIZ
//        words (never "Imou").
//   47 — one CCTV tile: "Edit shortcuts" offered BOTH "CCTV camera" and
//        "Shop Box" (two tiles, one job); after, only "CCTV camera".
// Runs only with MOCK_SHOTS=1; PNGs go to $ASSISTO_SHOT_DIR/cctv_a (CI
// artifact) and are committed to owner_actions/mockups/.
import 'dart:io';
import 'dart:ui' as ui;

import 'package:assisto/screens/home_v2/home_v2_shortcuts.dart';
import 'package:assisto/screens/watchman/cctv_clips_screen.dart';
import 'package:assisto/screens/watchman/cctv_playback_screen.dart';
import 'package:assisto/widgets/home_quick_buttons.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

import '../fake_api.dart';
import '../gap_cctv_shots.dart' show GapFakeClips, GapFakePlayback, gapNow;
import '../screenshots_test.dart' show gallerySetUpAll, galleryPump;

final _on = Platform.environment['MOCK_SHOTS'] == '1';
final _dir = '${Platform.environment['ASSISTO_SHOT_DIR'] ?? 'build/shots'}/cctv_a';

/// The clips page with an Imou and an EZVIZ camera. `after` = this branch's
/// server ("recordings_brand"); before = today's server (Imou-only field).
class _Clips extends GapFakeClips {
  final bool after;
  _Clips(this.after);

  @override
  Future<Map<String, dynamic>> clips(int siteId, {int? cameraId}) async {
    final d = await super.clips(siteId, cameraId: cameraId);
    d['cameras'] = [
      {'id': 11, 'name': 'Front door', 'keep_days': 1, 'cloud_playback': true,
       if (after) 'recordings_brand': 'imou'},
      {'id': 12, 'name': 'Cash counter', 'keep_days': 1, 'cloud_playback': false,
       if (after) 'recordings_brand': 'ezviz'},
    ];
    return d;
  }
}

/// The EZVIZ day list: two recordings this morning.
class _Day extends GapFakePlayback implements CctvRecordingsListSource {
  double _at(int h, int m) => DateTime(2026, 11, 17, h, m).millisecondsSinceEpoch / 1000;

  @override
  Future<Map<String, dynamic>> recordings(int cameraId, String day) async => {
        'state': 'ok',
        'segments': [
          {'start': _at(9, 0), 'end': _at(9, 30), 'minutes': 30},
          {'start': _at(11, 5), 'end': _at(11, 20), 'minutes': 15},
        ],
      };
}

/// Today's "Edit shortcuts" catalog: this build's + the old Shop Box tile.
List<QuickShortcut> _beforeCatalog() {
  final now = HomeV2Shortcuts.catalog;
  final i = now.indexWhere((s) => s.route == 'watchman');
  return [
    ...now.take(i + 1),
    QuickShortcut('shop_box', Icons.videocam_outlined, (t) => t.shopBoxTitle),
    ...now.skip(i + 1),
  ];
}

Widget _picker(List<QuickShortcut> cat) => Scaffold(
      body: SafeArea(
        child: QuickButtonsPicker(
            current: HomeV2Shortcuts.defaults(),
            max: HomeV2Shortcuts.max,
            catalog: cat,
            lookup: (r) => HomeV2Shortcuts.byRoute(r, cat),
            title: (t) => t.hv2PickTitle,
            hint: (t, n) => t.hv2PickHint('$n'),
            requireFull: false),
      ),
    );

Future<void> _png(WidgetTester tester, GlobalKey key, String name) async {
  final boundary = key.currentContext!.findRenderObject() as RenderRepaintBoundary;
  final image = await tester.runAsync(() => boundary.toImage(pixelRatio: 2.0)) as ui.Image;
  final bytes = await tester.runAsync(() => image.toByteData(format: ui.ImageByteFormat.png));
  Directory(_dir).createSync(recursive: true);
  File('$_dir/$name.png').writeAsBytesSync(bytes!.buffer.asUint8List());
  image.dispose();
}

void main() {
  if (!_on) {
    test('cctv-a mockups (MOCK_SHOTS=1 only)', () {}, skip: true);
    return;
  }
  setUpAll(() async => gallerySetUpAll());
  // name -> (screen, needs a tall surface)
  final shots = <String, (Widget Function(), bool)>{
    '46_cctv_past_clips_before': (
      () => CctvClipsScreen(source: _Clips(false), siteId: 1, siteName: 'Mirpur shop', owner: true),
      false
    ),
    '46_cctv_past_clips_after': (
      () => CctvClipsScreen(source: _Clips(true), siteId: 1, siteName: 'Mirpur shop', owner: true),
      false
    ),
    '46_cctv_recordings_ezviz_after': (
      () => CctvPlaybackScreen(
          cameraId: 12, cameraName: 'Cash counter', brand: 'ezviz', source: _Day(), clock: gapNow),
      false
    ),
    '47_cctv_one_tile_before': (() => _picker(_beforeCatalog()), true),
    '47_cctv_one_tile_after': (() => _picker(HomeV2Shortcuts.catalog), true),
  };
  for (final e in shots.entries) {
    for (final (lang, b) in [
      ('bn', Brightness.light),
      ('en', Brightness.light),
      ('bn', Brightness.dark),
    ]) {
      final suffix = b == Brightness.dark ? '${lang}_dark' : lang;
      testWidgets('mock ${e.key} $suffix', (tester) async {
        final key = GlobalKey();
        // galleryPump makes the surface 1800 px tall for names ending "_bottom"
        final name = e.value.$2 ? '${e.key}_bottom' : e.key;
        await galleryPump(tester, name, lang, b, e.value.$1(), FakeMode.data, key: key);
        for (var i = 0; i < 10; i++) {
          await tester.pump(const Duration(milliseconds: 100));
        }
        expect(tester.takeException(), isNull);
        await _png(tester, key, '${e.key}_$suffix');
      });
    }
  }
}

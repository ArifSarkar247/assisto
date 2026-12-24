// mock-02 (owner rule: a new screen needs a mockup + the owner's "yes"; the
// owner then checks that the BUILT screen matches it). Joins each owner
// mockup PNG (owner_actions/mockups/<id>_<bn|en>[_dark].png, drawn in
// test/mockups/mockups_test.dart) with the real gallery shot of the built
// screen (test/screenshots_test.dart, fictional data) into one
// MOCKUP | BUILT image, written as <id>_built_<bn|en>[_dark].png.
//
// Runs only in .github/workflows/mock-shots.yml, which sets:
//   ASSISTO_CMP_AFTER   dir of the branch's gallery PNGs (<shot>_<lang>_<light|dark>.png)
//   ASSISTO_MOCKUP_DIR  where the joined PNGs are written
// Without those variables (normal checks) the test is skipped.
import 'dart:io';
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:assisto/ds/ds.dart';
import 'package:assisto/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

import '../app_fonts.dart';

final _after = Platform.environment['ASSISTO_CMP_AFTER'];
final _out = Platform.environment['ASSISTO_MOCKUP_DIR'];
const _mockDir = '../owner_actions/mockups';

/// One owner mockup [id] and the gallery shot of the built screen.
class Pair {
  const Pair(this.id, this.shot, this.bn, this.en);
  final String id;
  final String shot;
  final String bn;
  final String en;
}

const pairs = <Pair>[
  // 02 — rows 19/20, "Hey Assisto"
  Pair('02_wake_test', 'wake_test', 'ওয়েক ওয়ার্ড পরীক্ষা', 'Test the wake word'),
  Pair('02_wake_history', 'wake_history', 'কখন জেগেছিল', 'Wake history'),
];

Future<ui.Image?> _load(WidgetTester tester, String path) async {
  final f = File(path);
  if (!f.existsSync()) return null;
  return tester.runAsync(() async {
    final codec = await ui.instantiateImageCodec(Uint8List.fromList(f.readAsBytesSync()));
    final frame = await codec.getNextFrame();
    return frame.image;
  });
}

Widget _half(BuildContext c, String label, ui.Image img, {required bool built}) {
  final t = DsTokens.of(c);
  final tx = Theme.of(c).textTheme;
  return SizedBox(
    width: 360,
    child: Column(children: [
      Container(
        height: 36,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: built ? t.primarySoft : t.cardAlt,
          borderRadius: BorderRadius.circular(DsRadius.chip),
        ),
        child: Text(label,
            style: tx.titleSmall?.copyWith(color: built ? t.primaryInk : t.muted, fontWeight: FontWeight.w700)),
      ),
      const SizedBox(height: 8),
      Container(
        width: 360,
        height: 800,
        decoration: BoxDecoration(border: Border.all(color: t.border, width: 1)),
        child: RawImage(image: img, width: 360, height: 800, fit: BoxFit.fill),
      ),
    ]),
  );
}

void main() {
  final skip = _after == null || _out == null;

  setUpAll(() async {
    if (skip) return;
    await loadAppFonts();
    Directory(_out!).createSync(recursive: true);
  });

  const variants = [('bn', Brightness.light), ('en', Brightness.light), ('bn', Brightness.dark)];
  for (final p in pairs) {
    for (final (lang, br) in variants) {
      final dark = br == Brightness.dark;
      final suffix = '$lang${dark ? '_dark' : ''}';
      testWidgets('mockup vs built ${p.id}_$suffix', skip: skip, (tester) async {
        final mock = await _load(tester, '$_mockDir/${p.id}_$suffix.png');
        final built = await _load(tester, '$_after/${p.shot}_${lang}_${dark ? 'dark' : 'light'}.png');
        if (mock == null) fail('no mockup ${p.id}_$suffix.png');
        if (built == null) fail('no gallery shot ${p.shot}');
        final bn = lang == 'bn';
        const size = Size(760, 912);
        await tester.binding.setSurfaceSize(size);
        addTearDown(() => tester.binding.setSurfaceSize(null));
        final key = GlobalKey();
        await tester.pumpWidget(RepaintBoundary(
          key: key,
          child: MediaQuery(
            data: const MediaQueryData(size: size),
            child: MaterialApp(
              debugShowCheckedModeBanner: false,
              theme: AssistoTheme.light,
              darkTheme: AssistoTheme.dark,
              themeMode: dark ? ThemeMode.dark : ThemeMode.light,
              home: Builder(builder: (c) {
                final t = DsTokens.of(c);
                return Material(
                  color: t.bg,
                  child: Padding(
                    padding: const EdgeInsets.all(12),
                    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Text(
                        bn
                            ? '${p.id.substring(0, 2)} · ${p.bn} — বানানো পাতা, মালিকের "হ্যাঁ"-র অপেক্ষায়'
                            : '${p.id.substring(0, 2)} · ${p.en} — built, waiting for the owner\'s yes',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: Theme.of(c).textTheme.titleSmall?.copyWith(color: t.text, fontWeight: FontWeight.w700),
                      ),
                      const SizedBox(height: 10),
                      Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                        _half(c, bn ? 'নকশা (যা দেখিয়েছিলাম)' : 'Mockup (as shown)', mock, built: false),
                        const SizedBox(width: 16),
                        _half(c, bn ? 'বানানো (আসল কোড)' : 'Built (real code)', built, built: true),
                      ]),
                    ]),
                  ),
                );
              }),
            ),
          ),
        ));
        await tester.pump(const Duration(milliseconds: 60));
        expect(tester.takeException(), isNull);
        final boundary = key.currentContext!.findRenderObject() as RenderRepaintBoundary;
        final image = await tester.runAsync(() => boundary.toImage(pixelRatio: 2.0)) as ui.Image;
        final bytes = await tester.runAsync(() => image.toByteData(format: ui.ImageByteFormat.png));
        File('$_out/${p.id}_built_$suffix.png').writeAsBytesSync(bytes!.buffer.asUint8List());
        image.dispose();
        mock.dispose();
        built.dispose();
      });
    }
  }
}

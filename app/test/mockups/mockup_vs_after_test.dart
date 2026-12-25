// mock07/mock20 (owner rule: a built screen is compared with the owner's
// approved mockup before it reaches main). Joins each owner MOCKUP PNG
// (owner_actions/mockups/<id>_<bn|en>[_dark].png, drawn before the code
// existed) with the REAL screen built from it (a gallery shot of
// test/screenshots_test.dart: <shot>_<lang>_<light|dark>.png) into one
// MOCKUP | BUILT image for the owner. Nothing here is drawn by hand.
//
// Runs only in .github/workflows/mockup-shots.yml, which sets:
//   ASSISTO_CMP_AFTER   dir of the branch's gallery PNGs
//   ASSISTO_MOCKUP_DIR  where <id>_vs_built_<bn|en>[_dark].png are written
//   ASSISTO_CMP_PAIRS   optional "id=shot,id=shot" (default: the list below)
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
final _pairsEnv = Platform.environment['ASSISTO_CMP_PAIRS'];

/// mockup id (owner_actions/mockups) -> gallery shot of the built screen.
const defaultPairs = <String, String>{
  '07_job_alerts': 'crr_job_alerts',
  '07_job_apply_cv': 'crr_job_apply_cv',
  '20_job_reliefweb_card': 'crr_jobs_reliefweb',
};

Map<String, String> _pairs() {
  final env = _pairsEnv;
  if (env == null || env.trim().isEmpty) return defaultPairs;
  return {
    for (final p in env.split(','))
      if (p.contains('=')) p.split('=').first.trim(): p.split('=').last.trim(),
  };
}

Future<ui.Image?> _load(WidgetTester tester, String path) async {
  final f = File(path);
  if (!f.existsSync()) return null;
  return tester.runAsync(() async {
    final codec = await ui.instantiateImageCodec(Uint8List.fromList(f.readAsBytesSync()));
    final frame = await codec.getNextFrame();
    return frame.image;
  });
}

const _w = 360.0;
const _maxH = 1400.0;

double _h(ui.Image? img) => img == null ? 800 : (_w * img.height / img.width).clamp(200, _maxH).toDouble();

Widget _half(BuildContext c, bool bn, String label, ui.Image? img, double h, {required bool built}) {
  final t = DsTokens.of(c);
  final tx = Theme.of(c).textTheme;
  return SizedBox(
    width: _w,
    child: Column(
      children: [
        Container(
          height: 36,
          alignment: Alignment.center,
          decoration: BoxDecoration(
            color: built ? t.primarySoft : t.cardAlt,
            borderRadius: BorderRadius.circular(DsRadius.chip),
          ),
          child: Text(
            label,
            style: tx.titleSmall?.copyWith(color: built ? t.primaryInk : t.muted, fontWeight: FontWeight.w700),
          ),
        ),
        const SizedBox(height: 8),
        Container(
          width: _w,
          height: h,
          alignment: Alignment.topCenter,
          clipBehavior: Clip.hardEdge,
          decoration: BoxDecoration(border: Border.all(color: t.border, width: 1)),
          child: img == null
              ? Center(
                  child: Text(
                    bn ? 'ছবি পাওয়া যায়নি' : 'Image not found',
                    style: tx.bodyMedium?.copyWith(color: t.muted),
                  ),
                )
              : RawImage(image: img, width: _w, fit: BoxFit.fitWidth, alignment: Alignment.topCenter),
        ),
      ],
    ),
  );
}

void main() {
  final skip = _after == null || _out == null;
  final mockDir = '${Directory.current.path}/../owner_actions/mockups';

  setUpAll(() async {
    if (skip) return;
    await loadAppFonts();
    Directory(_out!).createSync(recursive: true);
  });

  const variants = [('bn', Brightness.light), ('en', Brightness.light), ('bn', Brightness.dark)];
  for (final e in _pairs().entries) {
    for (final (lang, br) in variants) {
      final dark = br == Brightness.dark;
      final name = '${e.key}_vs_built_$lang${dark ? '_dark' : ''}';
      testWidgets('mockup vs built $name', skip: skip, (tester) async {
        final built = await _load(tester, '$_after/${e.value}_${lang}_${dark ? 'dark' : 'light'}.png');
        if (built == null) fail('no gallery shot ${e.value}_${lang}_${dark ? 'dark' : 'light'}.png');
        final mock = await _load(tester, '$mockDir/${e.key}_$lang${dark ? '_dark' : ''}.png');
        final bn = lang == 'bn';
        final h = _h(mock) > _h(built) ? _h(mock) : _h(built);
        final size = Size(_w * 2 + 16 + 24, h + 36 + 8 + 24 + 32);
        await tester.binding.setSurfaceSize(size);
        addTearDown(() => tester.binding.setSurfaceSize(null));
        final key = GlobalKey();
        await tester.pumpWidget(
          RepaintBoundary(
            key: key,
            child: MediaQuery(
              data: MediaQueryData(size: size),
              child: MaterialApp(
                debugShowCheckedModeBanner: false,
                theme: AssistoTheme.light,
                darkTheme: AssistoTheme.dark,
                themeMode: dark ? ThemeMode.dark : ThemeMode.light,
                home: Builder(
                  builder: (c) {
                    final t = DsTokens.of(c);
                    return Material(
                      color: t.bg,
                      child: Padding(
                        padding: const EdgeInsets.all(12),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              bn
                                  ? '${e.key} — মালিকের নকশা বনাম তৈরি পাতা'
                                  : '${e.key} — owner mockup vs the built screen',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: Theme.of(c).textTheme.titleSmall
                                  ?.copyWith(color: t.text, fontWeight: FontWeight.w700),
                            ),
                            const SizedBox(height: 8),
                            Row(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                _half(c, bn, bn ? 'নকশা (অনুমোদিত)' : 'Mockup (approved)', mock, h, built: false),
                                const SizedBox(width: 16),
                                _half(c, bn, bn ? 'তৈরি (এই শাখা)' : 'Built (this branch)', built, h, built: true),
                              ],
                            ),
                          ],
                        ),
                      ),
                    );
                  },
                ),
              ),
            ),
          ),
        );
        await tester.pump(const Duration(milliseconds: 60));
        expect(tester.takeException(), isNull);
        final boundary = key.currentContext!.findRenderObject() as RenderRepaintBoundary;
        final image = await tester.runAsync(() => boundary.toImage(pixelRatio: 2.0)) as ui.Image;
        final bytes = await tester.runAsync(() => image.toByteData(format: ui.ImageByteFormat.png));
        File('$_out/$name.png').writeAsBytesSync(bytes!.buffer.asUint8List());
        image.dispose();
        mock?.dispose();
        built!.dispose();
      });
    }
  }
}

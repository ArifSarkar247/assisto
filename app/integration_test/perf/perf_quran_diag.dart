// quranjank (row 31): where the Quran screens spend their frames on the 2 GB
// emulator. Diagnostic flow `q15_quran_diag` (not in the nightly "p02,s"
// set; run with perf2gb.yml `only=q15` or `only=s15,q15`):
//
//   * text cost in isolation: layout (UI isolate) and raster (toImage on the
//     raster thread) of the longest verse (2:282) in Amiri Quran, its English
//     meaning, and the 114 Arabic sura names — first time and again
//   * the sura list and the Al-Baqarah reader: every frame of the open
//     (`per_frame` = [ms, build ms, raster ms]) and of real flings through
//     the list / the reader (the reader's SCROLL jank, which s15 never
//     measures — s15 only times the two opens)
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/push/push_service.dart' show appNavigatorKey;
import 'package:assisto/quran/ayah_view_screen.dart' show kQvArabicFont;
import 'package:assisto/quran/quran_store.dart';
import 'package:assisto/screens/quran_screen.dart' show QuranReaderScreen, QuranScreen;

import '../support/harness.dart';
import 'perf_probe.dart';

/// Layout ms (UI isolate) + raster ms (picture -> image) of one paragraph.
Future<Map<String, double>> _textCost(WidgetTester tester, InlineSpan span, double width,
    {TextDirection dir = TextDirection.rtl}) async {
  final sw = Stopwatch()..start();
  final tp = TextPainter(text: span, textDirection: dir)..layout(maxWidth: width);
  final layout = sw.elapsedMicroseconds / 1000;
  final rec = ui.PictureRecorder();
  tp.paint(Canvas(rec), Offset.zero);
  final pic = rec.endRecording();
  final w = width.ceil(), h = tp.height.ceil().clamp(1, 4000);
  final sw2 = Stopwatch()..start();
  final img = await tester.runAsync(() => pic.toImage(w, h));
  final raster = sw2.elapsedMicroseconds / 1000;
  final height = tp.height.roundToDouble();
  img?.dispose();
  pic.dispose();
  tp.dispose();
  double r1(double v) => (v * 10).round() / 10;
  return {'layout_ms': r1(layout), 'raster_ms': r1(raster), 'h': height};
}

void registerQuranDiagFlow() {
  if (perfOnly == null) return; // diagnostics: only when named (only=q15)
  perfFlow('q15_quran_diag', '১৩. কুরআন', 'Quran diagnostics: text cost, every frame, reader scroll',
      (p) async {
    final f = p.f;
    final d = await f.tester.runAsync(QuranStore.load);
    if (d == null) throw TestFailure('Quran data did not load');
    const longest = AyaRef(2, 282);
    final ar = TextSpan(
        text: d.ar(longest),
        style: const TextStyle(fontFamily: kQvArabicFont, fontSize: 28, height: 1.9));
    final en = TextSpan(text: d.en(longest), style: const TextStyle(fontSize: 16));
    final names = TextSpan(text: [for (final s in d.suras) s.nameAr].join('\n'),
        style: const TextStyle(fontSize: 20));
    final text = <String, dynamic>{};
    for (final k in const ['first', 'again']) {
      text['ar_2_282_$k'] = await _textCost(f.tester, ar, 688);
      text['en_2_282_$k'] = await _textCost(f.tester, en, 688, dir: TextDirection.ltr);
      text['sura_names_$k'] = await _textCost(f.tester, names, 200);
    }
    p.out['text_cost'] = text;

    await f.backToHome();
    await p.pushTimed('dq_list', const QuranScreen(),
        ready: find.byKey(const Key('quran-sura-1')), capSeconds: 40, detail: true);
    await f.pumpFor(const Duration(milliseconds: 600));
    await p.scroll('dq_list_scroll', downs: 4, ups: 2, detail: true);

    final nav = appNavigatorKey.currentState;
    if (nav == null) throw TestFailure('no navigator');
    await p.openTimed('dq_reader', () {
      nav.push(MaterialPageRoute<void>(builder: (_) => QuranReaderScreen(data: d, sura: 2)));
    }, ready: find.byType(QuranReaderScreen), capSeconds: 15, detail: true);
    await f.pumpFor(const Duration(seconds: 3)); // the meaning lines arrive
    await p.scroll('dq_reader_scroll', downs: 6, ups: 2, detail: true);
    nav.maybePop();
    await f.pumpFor(const Duration(milliseconds: 900));
    await p.openTimed('dq_reader_again', () {
      nav.push(MaterialPageRoute<void>(builder: (_) => QuranReaderScreen(data: d, sura: 2)));
    }, ready: find.byType(QuranReaderScreen), detail: true);
    await f.pumpFor(const Duration(seconds: 2));
    await p.scroll('dq_reader_scroll_again', downs: 6, ups: 2, detail: true);
  }, timeout: const Duration(minutes: 8));
}

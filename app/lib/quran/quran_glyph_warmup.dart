// quranjank (row 31): warm the Amiri Quran glyphs OFF screen, while the
// reader sits on the sura list, so the first frames of a sura do not pay for
// them.
//
// Measured on the 2 GB CI emulator (perf2gb q15_quran_diag, run 50901422511):
// the first time the longest verse (2:282) is rasterized costs 103 ms on the
// raster thread; the same text again costs 5.4 ms. That first-time cost —
// every Arabic letter form and mark rasterized at the reading size for the
// first time — landed in the first frames of the reader (raster p99 95-177
// ms while the page slid in).
//
// What it draws: every letter of the Tanzil Uthmani text in its isolated /
// initial / medial / final form, every mark on a tatweel, and Al-Fatiha
// (common ligatures), at the reader's size and the sura header's size, in
// small pieces (one short raster job each, idle time between) into images
// that are never shown and freed at once. Nothing on screen changes. Once per
// app run; never under `flutter test` (no real raster thread there).
import 'dart:io' show Platform;
import 'dart:ui' as ui;

import 'package:flutter/foundation.dart' show debugPrint, kIsWeb, visibleForTesting;
import 'package:flutter/painting.dart';
import 'package:flutter/scheduler.dart';

import '../theme.dart' show AType;
import 'ayah_view_screen.dart' show kQvArabicFont;
import 'quran_store.dart';

class QuranGlyphWarmup {
  QuranGlyphWarmup._();

  static bool _started = false;

  /// Letters of the Uthmani text (U+0621..U+064A, alef wasla U+0671).
  static final List<String> _letters = [
    for (var c = 0x0621; c <= 0x064A; c++)
      if (c < 0x063B || c > 0x0640) String.fromCharCode(c),
    'ٱ',
  ];

  /// Marks used by the Uthmani text (harakat, Quranic annotation signs).
  static final List<String> _marks = [
    for (var c = 0x064B; c <= 0x0654; c++) String.fromCharCode(c),
    'ٰ',
    for (final c in const [
      0x06D6, 0x06D7, 0x06D8, 0x06D9, 0x06DA, 0x06DB, 0x06DC, 0x06DE, 0x06DF, 0x06E0, //
      0x06E2, 0x06E3, 0x06E5, 0x06E6, 0x06E7, 0x06E8, 0x06E9, 0x06EA, 0x06EB, 0x06EC, 0x06ED,
    ])
      String.fromCharCode(c),
  ];

  /// The warm-up text pieces (each one short raster job).
  @visibleForTesting
  static List<String> pieces(QuranData d) {
    const t = 'ـ'; // tatweel: joins, so a letter shows its other forms
    final out = <String>[];
    for (var i = 0; i < _letters.length; i += 6) {
      out.add([
        for (final l in _letters.skip(i).take(6)) '$l $t$l$t $l$t $t$l',
      ].join(' '));
    }
    out.add(_marks.map((m) => '$t$m').join(' '));
    for (var a = 1; a <= d.suras.first.ayas; a++) {
      out.add(d.ar(AyaRef(1, a)));
    }
    return out;
  }

  static bool get _underTest {
    try {
      return Platform.environment['FLUTTER_TEST'] == 'true';
    } catch (_) {
      return false;
    }
  }

  /// Start once per app run (the sura list calls it after its first frames).
  static void start(QuranData d, double readerSize) {
    if (_started || kIsWeb || _underTest) return;
    _started = true;
    _run(d, readerSize).catchError((Object e) {
      debugPrint('quran warm-up skipped: $e'); // best effort, never visible
    });
  }

  static Future<void> _run(QuranData d, double readerSize) async {
    // after the list's own first frames / page transition
    await Future<void>.delayed(const Duration(milliseconds: 600));
    // reader verses, then the sura header (_SuraHeader: 30)
    for (final size in {readerSize, 30.0}) {
      await warm(d, size);
    }
  }

  /// Warm one size (perf2gb q15 measures it on screen: unwarmed vs warmed).
  @visibleForTesting
  static Future<void> warm(QuranData d, double size) async {
    final texts = pieces(d);
    // the reader's font, size and line height (glyph images depend on
    // font + size; spacing only moves them)
    final style = AType.bodyLarge.copyWith(fontFamily: kQvArabicFont, fontSize: size, height: 1.9);
    for (final s in texts) {
      // between frames only: a piece never delays a frame the user sees
      await SchedulerBinding.instance.scheduleTask(() {}, Priority.idle);
      final tp = TextPainter(
          text: TextSpan(text: s, style: style), textDirection: TextDirection.rtl)
        ..layout(maxWidth: 360);
      final rec = ui.PictureRecorder();
      tp.paint(Canvas(rec), Offset.zero);
      final pic = rec.endRecording();
      final img = await pic.toImage(360, tp.height.ceil().clamp(1, 2000));
      img.dispose();
      pic.dispose();
      tp.dispose();
    }
  }
}

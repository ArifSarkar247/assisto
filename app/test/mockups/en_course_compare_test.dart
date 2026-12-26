// English course mockup 78 (owner rule: a visible UI change needs a mockup + the
// owner's "yes" before it reaches users). BEFORE | AFTER from two real gallery
// runs of test/screenshots_test.dart — "before" on main, "after" on the English
// course branch — so both halves are real app code with sample data.
//   78_en_course_entry  — Language Partner start: the English course's own card
//                         ("English course", level badge A1) first under today's goal
//   78_en_course_texts  — the lesson card names the course language ("Type in
//                         English", "My phone cannot hear English"); while writing
//                         from memory the pronunciation and the example (text and
//                         audio) stay hidden until Check; "card 1 of 1" = full bar.
//                         Before = the German card as it is in the app today
// Owner: YES with changes (inbox 028).
// Runs only in .github/workflows/lt-design-shots.yml (dispatch with
// compare=test/mockups/en_course_compare_test.dart), which sets
// ASSISTO_CMP_BEFORE / ASSISTO_CMP_AFTER / ASSISTO_MOCKUP_DIR; skipped otherwise.
import 'dart:io';
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:assisto/ds/ds.dart';
import 'package:assisto/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

import '../app_fonts.dart';

final _before = Platform.environment['ASSISTO_CMP_BEFORE'];
final _after = Platform.environment['ASSISTO_CMP_AFTER'];
final _out = Platform.environment['ASSISTO_MOCKUP_DIR'];

/// One owner mockup: [id] (file stem); [before] / [after] = gallery shot names.
class Cmp {
  const Cmp(this.id, this.before, this.after, this.bn, this.en);
  final String id;
  final String before;
  final String after;
  final String bn;
  final String en;
}

const cmps = <Cmp>[
  Cmp(
    '78_en_course_entry',
    'lp2_start',
    'lp2_start_encourse',
    'ভাষা সঙ্গী — ইংরেজির নিজের কোর্স-কার্ড',
    'Language Partner — the English course card',
  ),
  Cmp(
    '78_en_course_texts',
    'lt_card',
    'lt_card_en',
    'ভাষা কোর্স — মুখস্থ লেখায় উত্তর লুকানো',
    'Language course — write from memory hides the answer',
  ),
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

Widget _half(BuildContext c, bool bn, String label, ui.Image? img, {required bool after}) {
  final t = DsTokens.of(c);
  final tx = Theme.of(c).textTheme;
  return SizedBox(
    width: 360,
    child: Column(
      children: [
        Container(
          height: 36,
          alignment: Alignment.center,
          decoration: BoxDecoration(
            color: after ? t.primarySoft : t.cardAlt,
            borderRadius: BorderRadius.circular(DsRadius.chip),
          ),
          child: Text(
            label,
            style: tx.titleSmall?.copyWith(color: after ? t.primaryInk : t.muted, fontWeight: FontWeight.w700),
          ),
        ),
        const SizedBox(height: 8),
        Container(
          width: 360,
          height: 800,
          decoration: BoxDecoration(border: Border.all(color: t.border, width: 1)),
          child: img == null
              ? Center(
                  child: Text(
                    bn ? 'আগে এই পাতা ছিল না' : 'This screen did not exist',
                    style: tx.bodyMedium?.copyWith(color: t.muted),
                  ),
                )
              : RawImage(image: img, width: 360, height: 800, fit: BoxFit.fill),
        ),
      ],
    ),
  );
}

void main() {
  final skip = _before == null || _after == null || _out == null;

  setUpAll(() async {
    if (skip) return;
    await loadAppFonts();
    Directory(_out!).createSync(recursive: true);
  });

  const variants = [('bn', Brightness.light), ('en', Brightness.light), ('bn', Brightness.dark)];
  for (final m in cmps) {
    for (final (lang, br) in variants) {
      final dark = br == Brightness.dark;
      final name = '${m.id}_$lang${dark ? '_dark' : ''}';
      testWidgets('en course compare $name', skip: skip, (tester) async {
        final suffix = '${lang}_${dark ? 'dark' : 'light'}.png';
        final after = await _load(tester, '$_after/${m.after}_$suffix');
        if (after == null) {
          fail('no AFTER shot ${m.after}_$suffix');
        }
        final before = await _load(tester, '$_before/${m.before}_$suffix');
        final bn = lang == 'bn';
        const size = Size(760, 912);
        await tester.binding.setSurfaceSize(size);
        addTearDown(() => tester.binding.setSurfaceSize(null));
        final key = GlobalKey();
        await tester.pumpWidget(
          RepaintBoundary(
            key: key,
            child: MediaQuery(
              data: const MediaQueryData(size: size),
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
                        padding: const EdgeInsets.fromLTRB(12, 12, 12, 12),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              bn
                                  ? '${m.id.substring(0, 2)} · ${m.bn} — হ্যাঁ (inbox ০২৮), পরিবর্তনসহ'
                                  : '${m.id.substring(0, 2)} · ${m.en} — YES (inbox 028), with the changes',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: Theme.of(c).textTheme.titleSmall
                                  ?.copyWith(color: t.text, fontWeight: FontWeight.w700),
                            ),
                            const SizedBox(height: 10),
                            Row(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                _half(
                                  c,
                                  bn,
                                  bn ? 'আগে (এখন অ্যাপে)' : 'Before (in the app today)',
                                  before,
                                  after: false,
                                ),
                                const SizedBox(width: 16),
                                _half(c, bn, bn ? 'পরে (প্রস্তাব)' : 'After (proposed)', after, after: true),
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
        before?.dispose();
        after.dispose();
      });
    }
  }
}

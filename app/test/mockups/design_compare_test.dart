// design-14-37 (owner rule: a visible UI change needs a mockup + the owner's
// "yes" before it reaches main). Builds the BEFORE | AFTER owner mockups from
// two real gallery runs of test/screenshots_test.dart: one on main ("before")
// and one on the design branch ("after"). Both halves are real screenshots of
// real app code with fictional data — nothing here is drawn by hand.
//
// Runs only in .github/workflows/design-shots.yml, which sets:
//   ASSISTO_CMP_BEFORE  dir of main's gallery PNGs (<shot>_<lang>_<light|dark>.png)
//   ASSISTO_CMP_AFTER   dir of the branch's gallery PNGs
//   ASSISTO_MOCKUP_DIR  where <nn>_<feature>_<bn|en>[_dark].png are written
// Without those variables (normal checks) the test is skipped: it has
// nothing to compare.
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

/// One owner mockup: [id] (file stem) from gallery shot [shot].
class Cmp {
  const Cmp(this.id, this.shot, this.bn, this.en);
  final String id;
  final String shot;
  final String bn;
  final String en;
}

const cmps = <Cmp>[
  // 23 — row 14, AI sales assistant
  Cmp('23_bizsales_home', 'p1_agent_home', 'সেলস সহকারী — মূল পাতা', 'Sales assistant — home'),
  Cmp('23_bizsales_first_run', 'p1_agent_first_run', 'সেলস সহকারী — প্রথমবার', 'Sales assistant — first run'),
  Cmp('23_bizsales_inbox', 'p1_agent_inbox', 'সেলস সহকারী — ইনবক্স', 'Sales assistant — inbox'),
  Cmp('23_bizsales_chat', 'p1_agent_chat', 'সেলস সহকারী — গ্রাহকের চ্যাট', 'Sales assistant — customer chat'),
  // 24 — row 22, Photo Studio
  Cmp('24_photo_studio_empty', 'photo_studio_free_empty', 'ফটো স্টুডিও — শুরু', 'Photo Studio — start'),
  Cmp(
    '24_photo_studio_enhanced',
    'photo_studio_free_enhanced',
    'ফটো স্টুডিও — ঠিক করার পর',
    'Photo Studio — after enhance',
  ),
  Cmp('24_photo_studio_cards', 'photo_studio_pb_cards', 'ফটো স্টুডিও — ছবি বাছার পর', 'Photo Studio — photo picked'),
  // 25 — row 26, appointment booking bot
  Cmp('25_booking_first_run', 'bkg_first_run', 'বুকিং — প্রথমবার', 'Bookings — first run'),
  Cmp('25_booking_today', 'bkg_today', 'বুকিং — আজ', 'Bookings — today'),
  Cmp('25_booking_load_error', 'bkg_load_error', 'বুকিং — লোড হয়নি', 'Bookings — load error'),
  Cmp('25_booking_customer_pick', 'bkg_book_pick', 'বুকিং — গ্রাহক সময় বাছেন', 'Bookings — customer picks a time'),
  // 26 — row 37, food photo -> calories
  Cmp('26_food_cal_today', 'food_cal', 'খাবারের ক্যালরি — আজ', 'Food calories — today'),
  Cmp('26_food_cal_empty', 'food_cal_empty', 'খাবারের ক্যালরি — প্রথমবার', 'Food calories — first run'),
  Cmp('26_food_cal_fail', 'food_cal_fail', 'খাবারের ক্যালরি — নেট নেই', 'Food calories — offline'),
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
      testWidgets('design compare $name', skip: skip, (tester) async {
        final file = '${m.shot}_${lang}_${dark ? 'dark' : 'light'}.png';
        final after = await _load(tester, '$_after/$file');
        if (after == null) {
          fail('no AFTER shot $file');
        }
        final before = await _load(tester, '$_before/$file');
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
                                  ? '${m.id.substring(0, 2)} · ${m.bn} — নকশা, মালিকের "হ্যাঁ"-র অপেক্ষায়'
                                  : '${m.id.substring(0, 2)} · ${m.en} — design, waiting for the owner\'s yes',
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

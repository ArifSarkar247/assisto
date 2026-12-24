// design-14-37 / design-1-batch-d (owner rule: a visible UI change needs a mockup + the owner's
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
  // 46 — row 43, ride & food
  Cmp('46_ride_food_top', 'ride_food', 'রাইড ও খাবার — শুরু', 'Ride & food — start'),
  Cmp('46_ride_food_log', 'p3l_food', 'রাইড ও খাবার — খাবারের খাতা', 'Ride & food — food diary'),
  // 47 — row 44, farmer mode
  Cmp('47_farmer_home', 'farmer', 'কৃষক মোড — মূল পাতা', 'Farmer mode — home'),
  Cmp('47_farmer_help', 'farm_help', 'কৃষক মোড — সাহায্য', 'Farmer mode — help'),
  Cmp('47_farmer_calendar', 'farm_calendar', 'কৃষক মোড — ফসলের পঞ্জিকা', 'Farmer mode — crop calendar'),
  Cmp('47_farmer_disease', 'farm_dz_picker', 'কৃষক মোড — রোগ চেনা', 'Farmer mode — disease check'),
  // 48 — row 46, blood donor
  Cmp('48_blood_hub', 'blood_hub', 'রক্তদাতা — মূল পাতা', 'Blood donors — home'),
  Cmp('48_blood_me', 'blood_me', 'রক্তদাতা — আমার পাতা', 'Blood donors — me'),
  Cmp('48_blood_request', 'blood_request_near', 'রক্তদাতা — কাছের অনুরোধ', 'Blood donors — a nearby request'),
  Cmp('48_blood_error', 'blood_hub_error', 'রক্তদাতা — লোড হয়নি', 'Blood donors — load error'),
  // 49 — row 47, floating chat bubble
  Cmp('49_bubble_turn_on', 'bbl2_install_day', 'ভাসমান বাবল — চালু করুন', 'Chat bubbles — turn on'),
  Cmp('49_bubble_settings', 'bbl2_settings_turn_on', 'ভাসমান বাবল — সেটিংস', 'Chat bubbles — settings'),
  Cmp('49_bubble_cant_open', 'bbl_window_cant_open', 'ভাসমান বাবল — চ্যাট খোলেনি', 'Chat bubbles — chat did not open'),
  Cmp('49_bubble_circle_row', 'bbl2_circle_row', 'ভাসমান বাবল — My Circle-এর সারি', 'Chat bubbles — My Circle row'),
  // 50 — row 49, safety plans + two guardians
  Cmp('50_safety_plan_free', 'spl_free_guardian', 'সেফটি প্ল্যান — ফ্রি', 'Safety plans — free'),
  Cmp('50_safety_plan_family', 'spl_family_active', 'সেফটি প্ল্যান — Safe Family চালু', 'Safety plans — Safe Family on'),
  Cmp('50_safety_ad_unlock', 'spl_ad_unlock', 'সেফটি প্ল্যান — বিজ্ঞাপনে আনলক', 'Safety plans — unlock with an ad'),
  Cmp('50_guardians', 'g2_guardians', 'দুই অভিভাবক — কে আমাকে দেখে', 'Two guardians — who sees me'),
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

// design-14-37 / design-1-batch-a (owner rule: a visible UI change needs a mockup + the owner's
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
  // 31 - row 3, voice and video calls
  Cmp('31_calls_incoming', 'c2_call_incoming_video', 'কল — ভিডিও কল আসছে', 'Calls — incoming video call'),
  Cmp('31_calls_connected', 'c2_call_connected_voice', 'কল — কথা চলছে', 'Calls — voice call on'),
  Cmp('31_calls_failed', 'c2_call_failed', 'কল — কল হয়নি', 'Calls — call failed'),
  Cmp('31_calls_history', 'circle_call_history', 'কল — কলের তালিকা', 'Calls — call history'),
  Cmp('31_calls_pip', 'callpip_pip_window', 'কল — ছোট জানালা (PiP)', 'Calls — picture-in-picture'),
  // 32 - row 16, Agent Core
  Cmp('32_agent_compose', 'ac_compose', 'এজেন্ট — কাজ লিখুন', 'Agent — new task'),
  Cmp('32_agent_approval', 'ac_run_approval', 'এজেন্ট — অনুমোদন চাই', 'Agent — needs approval'),
  Cmp('32_agent_done', 'ac_run_done', 'এজেন্ট — কাজ শেষ', 'Agent — task done'),
  Cmp('32_agent_history', 'ac_history', 'এজেন্ট — আগের কাজ', 'Agent — history'),
  Cmp('32_agent_offline', 'ac_offline', 'এজেন্ট — নেট নেই', 'Agent — offline'),
  // 33 - row 17, personal secretary
  Cmp('33_secretary_brief', 'daily_brief', 'সেক্রেটারি — সকালের ব্রিফ', 'Secretary — daily brief'),
  Cmp('33_secretary_today', 'psec_today', 'সেক্রেটারি — আজ', 'Secretary — today'),
  Cmp('33_secretary_empty', 'psec_today_empty', 'সেক্রেটারি — প্রথমবার', 'Secretary — first run'),
  Cmp('33_secretary_pickup', 'psec_pickup', 'সেক্রেটারি — মেসেজ থেকে কাজ', 'Secretary — task from a message'),
  // 34 - row 18, after-call notes and money from notifications
  Cmp('34_callnote_sheet', 'cmn_callnote', 'কলের পরে নোট', 'After-call note'),
  Cmp('34_money_review', 'cmn_review', 'টাকার হিসাব — যাচাই', 'Money — review'),
  Cmp('34_money_review_empty', 'cmn_review_empty', 'টাকার হিসাব — খালি', 'Money — nothing yet'),
  Cmp('34_callnote_settings', 'cmn_settings', 'কলের নোট ও টাকা — সেটিংস', 'Call notes and money — settings'),
  Cmp('34_money_consent', 'cmn_consent_money', 'টাকার হিসাব — অনুমতি', 'Money — permission'),
  // 35 - row 20, voice and text actions
  Cmp('35_voice_home', 'voice_assistant', 'ভয়েস — শুরু', 'Voice — start'),
  Cmp('35_voice_listening', 'voice_listening', 'ভয়েস — শুনছে', 'Voice — listening'),
  Cmp('35_voice_results', 'voice_results', 'ভয়েস — ফল', 'Voice — results'),
  Cmp('35_voice_confirm', 'voice_confirm', 'ভয়েস — নিশ্চিত করুন', 'Voice — confirm'),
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

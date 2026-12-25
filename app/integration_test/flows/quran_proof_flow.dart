// e2e-49-31 (board row 31: Quran reading, Noorani, Ramadan tracker) —
// emulator E2E proof. Run by e2e.yml with group=start+quranproof
// (settings_e2eproof + seed_safe_faith: `quran` + `quran_learn` allow-listed
// for demo user A). The REAL app; Quran text is the bundled Tanzil text and
// is only READ here (never changed). No ads on these screens (fenced).
//
//   qr1  Quran: the sura list opens (time measured) -> read Al-Fatiha ->
//        bookmark 1:2 -> back: "Continue reading" + the Bookmarks tab show it
//        -> tap it reopens the reader -> para 30 -> backend unreachable:
//        Al-Ikhlas still opens with the Arabic + an honest meaning line and
//        Try again (no dead end) -> online again -> Try again
//   qr2  Noorani (learn to read): start -> first lesson -> select a letter ->
//        "I learned this" -> back: today's goal counts it -> leave + reopen:
//        progress kept (on the phone)
//   qr3  Ramadan: times for the saved district -> change district (search)
//        -> tracker: tick Fajr + 2 Quran pages + fast day 1 -> leave and
//        reopen: all kept -> backend unreachable: the saved times are shown
//        with their date (not an error) -> online again
//   qr4  rows-31-49-43, in Bangla: the Quran text ON THE PHONE is the
//        licensed Tanzil Uthmani file byte for byte (sha256 = SOURCES.txt,
//        works for the packed .gz and the build-unpacked .txt) and every
//        verse of Al-Ikhlas on screen equals its line exactly; Bangla sura
//        names + Bangla-digit jump; reading position: scroll Al-Baqara ->
//        the saved verse is the first one really on screen -> leave the
//        Quran -> Continue reading names it (Bangla digits) and opens there;
//        200% text: list + reader without layout errors; backend down ->
//        the Arabic still there + the honest Bangla line
//   qr5  quranshikhi (24 Dec): the step-by-step Quran Shikhi course (teaching
//        engine): entry -> path from the server -> alif card: quick check,
//        tracing on the real pad, recitation / honest no-Arabic-speech ->
//        Next only after the server passed the card -> counted for today
import 'dart:convert';
import 'dart:io';

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/ds/ds.dart' show DsButton;
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/l10n/quran_sura_names_bn.dart' show suraNameBn;
import 'package:assisto/quran/quran_asset.dart';
import 'package:assisto/quran/quran_store.dart';
import 'package:crypto/crypto.dart' show sha256;
import 'package:assisto/l10n/quran_learn_content.dart' show kQlStages;
import 'package:assisto/widgets/ramadan_district.dart' show RamadanCache;
import 'package:assisto/widgets/ramadan_fasting_tracker.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

final _tag = (DateTime.now().millisecondsSinceEpoch % 100000).toString().padLeft(5, '0');

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)));

/// Block / unblock the test backend for the phone (tools/reality/run_flows.sh
/// REALITY_NETSPEED: real TCP resets on the runner) and wait until it is so.
Future<void> _net(RFlow f, String arg) async {
  final file = 'qr_netspeed_${arg}_$_tag';
  final d = await f.tester.runAsync(() => f.h.outDir());
  final ack = File('${d!.path}/acks/$file');
  // ignore: avoid_print
  print('REALITY_NETSPEED $arg $file');
  final end = DateTime.now().add(const Duration(seconds: 40));
  while (DateTime.now().isBefore(end)) {
    await f.tester.pump(const Duration(milliseconds: 250));
    if (await f.tester.runAsync(() => ack.exists()) == true) break;
  }
  final off = arg == 'block';
  await f.eventually(off ? 'the backend is UNREACHABLE' : 'the backend answers again',
      () async => (await _reachable()) != off,
      seconds: off ? 30 : 60);
}

Future<bool> _reachable() async {
  final hc = HttpClient()..connectionTimeout = const Duration(seconds: 3);
  try {
    final req = await hc.getUrl(Uri.parse('${AppConfig.apiBase}/api/v1/features?fv=2'))
        .timeout(const Duration(seconds: 4));
    final res = await req.close().timeout(const Duration(seconds: 4));
    await res.drain<void>().timeout(const Duration(seconds: 4));
    return true;
  } catch (_) {
    return false;
  } finally {
    hc.close(force: true);
  }
}

Future<void> _openSura(RFlow f, int n) async {
  final tile = find.byKey(Key('quran-sura-$n'));
  await f.scrollToBuilt(tile, what: 'sura $n in the list');
  await f.tap(tile, settleSeconds: 3);
  await f.waitFor(find.byKey(const Key('quran-reader')), seconds: 20, what: 'reader of sura $n');
}

final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));
// assets/quran/SOURCES.txt: sha256 of the uncompressed Tanzil Uthmani 1.1
const _uthmaniSha = '7f30c647331a61100ebf24a80507dc0fcdd9f2df97f1312b5b2dfcb982a7f326';

String _bd(Object v) {
  const d = '০১২৩৪৫৬৭৮৯';
  return '$v'.replaceAllMapped(RegExp(r'[0-9]'), (m) => d[int.parse(m[0]!)]);
}

/// One verse's row in the reader (the Container carrying its GlobalKey).
Finder _tile(int aya) => find.ancestor(
    of: find.byKey(Key('quran-bm-$aya')),
    matching: find.byWidgetPredicate((w) => w is Container && w.key is GlobalKey));

void _noLayoutError(RFlow f, String where) {
  final e = f.tester.takeException();
  if (e != null) throw TestFailure('layout error at 200% ($where): ${'$e'.split('\n').first}');
}

Future<void> _jump(RFlow f, String ref) async {
  await f.tester.enterText(find.byKey(const Key('quran-search')), ref);
  await f.pumpFor(const Duration(milliseconds: 600));
  await f.tap(find.byKey(const Key('quran-jump')), settleSeconds: 3);
  await f.waitFor(find.byKey(const Key('quran-reader')), seconds: 20, what: 'reader for $ref');
}

/// quranshikhi: bring [target] on screen on the Quran card — dragging the list
/// at its left edge (never over the tracing pad, which takes finger drags),
/// up first (the card's top) and then down.
Future<void> _qsTo(RFlow f, Finder target, {bool upFirst = true}) async {
  for (var i = 0; i < 40 && target.evaluate().isEmpty; i++) {
    final down = upFirst ? i >= 14 : (i < 14 || i >= 28);
    await f.tester.dragFrom(Offset(8, down ? 520 : 220), Offset(0, down ? -260 : 260));
    await f.pumpFor(const Duration(milliseconds: 350));
  }
  await f.waitFor(target, seconds: 2);
  await f.tester.ensureVisible(target.first);
  await f.pumpFor(const Duration(milliseconds: 400));
}

void registerQuranProofFlows() {
  realityFlow('qr1_quran_read_bookmark_offline', 'Quran proof',
      'Quran: sura list (timed) -> read -> bookmark -> Continue reading + Bookmarks -> para 30 -> backend down: Arabic still there + honest meaning line + Try again',
      (f) async {
    await f.home();
    await f.step('open Quran: the sura list appears (time measured)', () async {
      final sw = Stopwatch()..start();
      await f.openRoute('quran', settleSeconds: 0.5);
      await f.waitFor(find.byKey(const Key('quran-sura-1')), seconds: 30, what: 'sura list');
      f.note('sura list on screen after ${sw.elapsedMilliseconds} ms (route push -> first sura tile)');
      await f.shot('suras');
    });
    await f.step('read Al-Fatiha and bookmark verse 2', () async {
      await _openSura(f, 1);
      final bm = find.byKey(const Key('quran-bm-2'));
      await f.scrollToBuilt(bm, what: 'bookmark button of 1:2');
      await f.tap(bm, settleSeconds: 1.5);
      if (f.tester.widget<IconButton>(bm).color == null) {
        throw TestFailure('1:2 did not turn bookmarked');
      }
      await f.shot('fatiha-bookmarked');
      await f.back();
    });
    await f.step('back on the list: "Continue reading" + Bookmarks tab show it', () async {
      await f.waitFor(find.byKey(const Key('quran-continue')), what: 'Continue reading card');
      await f.tap(find.text(f.t.qrnTabBookmarks), settleSeconds: 2);
      await f.waitFor(find.byKey(const Key('quran-bookmarks')), what: 'bookmarks list');
      await f.shot('bookmarks');
      await f.tap(find.descendant(
          of: find.byKey(const Key('quran-bookmarks')), matching: find.byType(InkWell)).first,
          settleSeconds: 3);
      await f.waitFor(find.byKey(const Key('quran-reader')), what: 'reader from the bookmark');
      await f.waitFor(find.byKey(const Key('quran-bm-2')), what: 'verse 1:2 in the reader');
      await f.back();
    });
    await f.step('paras tab: para 30 opens', () async {
      await f.tap(find.byKey(const Key('quran-tab-juz')), settleSeconds: 2);
      final p30 = find.byKey(const Key('quran-juz-30'));
      await f.scrollToBuilt(p30, what: 'para 30');
      await f.tap(p30, settleSeconds: 3);
      await f.waitFor(find.byKey(const Key('quran-reader')), what: 'para 30 reader');
      await f.shot('para30');
      await f.back();
      await f.tap(find.text(f.t.qrnTabSuras), settleSeconds: 2);
    });
    await f.step('backend unreachable: Al-Ikhlas still reads; honest meaning line + Try again', () async {
      await _net(f, 'block');
      try {
        // jump by reference (scrolling 112 suras took >15 s, run 49452962541)
        await f.tester.enterText(find.byKey(const Key('quran-search')), '112:1');
        await f.pumpFor(const Duration(milliseconds: 600));
        await f.tap(find.byKey(const Key('quran-jump')), settleSeconds: 3);
        await f.waitFor(find.byKey(const Key('quran-reader')), seconds: 20, what: 'reader of sura 112');
        await f.waitFor(find.byKey(const Key('quran-bm-1')), what: 'verse 112:1 with the bundled Arabic');
        await f.waitFor(find.byKey(const Key('quran-meaning-retry')), seconds: 40,
            what: 'honest "meaning could not load" line with Try again');
        await f.shot('ikhlas-offline');
      } finally {
        await _net(f, 'unblock');
      }
      final retry = find.descendant(
          of: find.byKey(const Key('quran-meaning-retry')), matching: find.byType(TextButton));
      await f.tap(retry, settleSeconds: 6);
      final back = await f.appears(find.byKey(const Key('quran-src-bn')), seconds: 15);
      f.note(back
          ? 'online again: Try again brought the Bangla meaning (QuranEnc via the server)'
          : 'online again: the CI server could not reach QuranEnc; the honest line stays (no crash, no dead end)');
      await f.shot('ikhlas-online');
      await f.back();
    });
  }, timeout: const Duration(minutes: 5));

  realityFlow('qr2_noorani_lesson_progress', 'Quran proof',
      'Noorani: start -> first lesson -> letter -> "I learned this" -> today counts it -> reopen: progress kept',
      (f) async {
    await f.home();
    final first = kQlStages.first.lessons.first;
    final item = first.items.first;
    await f.step('open Learn to read Quran', () async {
      await f.openRoute('quran_learn', settleSeconds: 3);
      await f.waitFor(find.byKey(const Key('ql-home')), seconds: 20, what: 'Noorani home');
      await f.waitFor(find.byKey(const Key('ql-today')), what: 'today card');
      await f.shot('ql-home');
    });
    await f.step('first lesson: mark the first letter learned', () async {
      // a new learner: the big "Start" button opens the first lesson
      await f.tap(find.byKey(const Key('ql-continue')), settleSeconds: 3);
      await f.waitFor(find.byKey(Key('ql-lesson-body-${first.id}')), seconds: 20, what: 'lesson body');
      final tile = find.byKey(Key('ql-tile-${item.id}'));
      if (tile.evaluate().isNotEmpty) await f.tap(tile, settleSeconds: 1);
      final learned = find.byKey(Key('ql-learned-${item.id}'));
      await f.scrollToBuilt(learned, what: '"I learned this" button');
      await f.tap(learned, settleSeconds: 2);
      await f.waitFor(_sees(f.t.qlLearned), what: 'button now says learned');
      await f.shot('letter-learned');
      await f.back();
    });
    await f.step('home: today counts it; leave + reopen: still there', () async {
      await f.waitFor(find.byKey(const Key('ql-today')), what: 'today card');
      await f.waitFor(_sees(f.t.qlToday('1', '#').split('#').first.trim()), what: 'today: 1 learned');
      await f.back();
      await f.openRoute('quran_learn', settleSeconds: 3);
      await f.waitFor(find.byKey(const Key('ql-home')), seconds: 20, what: 'Noorani home again');
      // "Continue" now names the lesson in progress
      await f.waitFor(_sees(f.t.qlContinue('#').split('#').first.trim()), what: 'Continue <lesson>');
      await f.tap(find.byKey(const Key('ql-continue')), settleSeconds: 3);
      await f.waitFor(find.byKey(Key('ql-lesson-body-${first.id}')), seconds: 20, what: 'lesson body');
      final tile = find.byKey(Key('ql-tile-${item.id}'));
      if (tile.evaluate().isNotEmpty) await f.tap(tile, settleSeconds: 1);
      final learned = find.byKey(Key('ql-learned-${item.id}'));
      await f.scrollToBuilt(learned, what: '"I learned this" button');
      final label = find.descendant(of: learned, matching: find.text(f.t.qlLearned));
      if (label.evaluate().isEmpty) throw TestFailure('progress was lost after reopening');
      await f.shot('progress-kept');
      await f.back();
    });
  }, timeout: const Duration(minutes: 4));

  realityFlow('qr3_ramadan_tracker_offline', 'Quran proof',
      'Ramadan: district times -> change district -> tick prayer + pages + fast day -> reopen: kept -> backend down: saved times with date',
      (f) async {
    await f.home();
    // a returning user with a saved district (the first-time GPS / district
    // prompt is covered by widget tests; the emulator would show the OS
    // location dialog here)
    await f.tester.runAsync(() => RamadanCache.setDistrict('dhaka'));
    await f.step('open Ramadan: times for Dhaka', () async {
      await f.openRoute('ramadan', settleSeconds: 4);
      await f.waitFor(find.byKey(const Key('ramadan-district-chip')), seconds: 25, what: 'district chip');
      f.expectVisible(_sees('Dhaka'), 'Dhaka times');
      // new-5 (Ramadan 2027): no official table switched on in the seed ->
      // the times say they are calculated (never shown as official)
      await f.waitFor(find.byKey(const Key('ramadan-ifb-note')), seconds: 10,
          what: 'calculated-times label');
      expect(find.byKey(const Key('ramadan-official-note')), findsNothing);
      await f.shot('ramadan-dhaka');
    });
    await f.step('change district: search "Gazi" -> Gazipur', () async {
      await f.tap(find.byKey(const Key('ramadan-change-district')), settleSeconds: 3);
      await f.tester.enterText(find.byKey(const Key('ramadan-district-search')), 'Gazi');
      await f.pumpFor(const Duration(milliseconds: 800));
      await f.tap(find.byKey(const Key('ramadan-district-gazipur')), settleSeconds: 4);
      await f.waitFor(_sees('Gazipur'), seconds: 20, what: 'Gazipur times');
      await f.shot('ramadan-gazipur');
    });
    await f.step('tracker: Fajr + 2 Quran pages + fast day 1', () async {
      final fajr = find.byKey(const Key('faith-prayer-0'));
      await f.scrollToBuilt(fajr, what: 'Fajr chip');
      if (f.tester.widget<FilterChip>(fajr).selected) await f.tap(fajr);
      await f.tap(fajr, settleSeconds: 1);
      final plus = find.byKey(const Key('faith-pages-plus'));
      await f.tap(plus, settleSeconds: 0.6);
      await f.tap(plus, settleSeconds: 1);
      await f.waitFor(_sees(f.t.rmd2QuranPages('2')), what: '2 pages today');
      // the tracker is further down a lazy list: build it first, then its day 1
      await f.scrollToBuilt(find.byType(RamadanFastingTracker), what: 'fasting tracker');
      await f.scrollToBuilt(find.text(f.t.ramadanFastingTitle), what: 'fasting tracker title');
      final fast = find.descendant(
          of: find.byType(RamadanFastingTracker), matching: find.byType(InkWell)).first;
      await f.scrollToBuilt(fast, what: 'fast day 1');
      await f.tap(fast, settleSeconds: 1.5);
      await f.waitFor(find.descendant(
          // the tracker's own count "1/30" (signature is (total, kept))
          of: find.byType(RamadanFastingTracker), matching: find.text(f.t.ramadanFastingCount('30', '1'))),
          what: 'day 1 ticked');
      await f.shot('tracker-ticked');
      await f.back();
    });
    await f.step('reopen: prayer, pages and the fast are kept', () async {
      await f.openRoute('ramadan', settleSeconds: 4);
      final fajr = find.byKey(const Key('faith-prayer-0'));
      await f.scrollToBuilt(fajr, seconds: 25, what: 'Fajr chip');
      if (!f.tester.widget<FilterChip>(fajr).selected) throw TestFailure('Fajr tick lost');
      f.expectVisible(_sees(f.t.rmd2QuranPages('2')), '2 pages kept');
      await f.scrollToBuilt(find.byType(RamadanFastingTracker), what: 'fasting tracker');
      await f.scrollToBuilt(find.descendant(
          // the tracker's own count "1/30" (signature is (total, kept))
          of: find.byType(RamadanFastingTracker), matching: find.text(f.t.ramadanFastingCount('30', '1'))),
          what: 'fast day 1 kept');
      await f.shot('tracker-kept');
      await f.back();
    });
    // vision-5: no official date is set on the CI server -> the next-Ramadan
    // card must say "approximate" + the moon-sighting note (never "official")
    await f.step('next Ramadan dates labelled approximate until the owner sets them', () async {
      await f.openRoute('ramadan', settleSeconds: 4);
      await f.scrollToBuilt(find.byKey(const Key('ramadan-approx')), seconds: 25,
          what: 'next-Ramadan card');
      await f.scrollToBuilt(find.text(f.t.rmd2MoonNote), what: 'moon-sighting note');
      if (find.text(f.t.rmd2OfficialNote).evaluate().isNotEmpty) {
        throw TestFailure('"official" shown with no official date set');
      }
      await f.shot('ramadan-approximate');
      await f.back();
    });
    await f.step('backend unreachable: saved times shown with their date', () async {
      await _net(f, 'block');
      try {
        await f.openRoute('ramadan', settleSeconds: 4);
        await f.waitFor(_sees(f.t.rmd2Offline('#').split('#').first.trim()), seconds: 40,
            what: 'the "no internet — saved times" line');
        f.expectVisible(_sees('Gazipur'), 'saved Gazipur times');
        if (_sees(f.t.ramadanFetchFailed).evaluate().isNotEmpty) {
          throw TestFailure('an error box instead of the saved times');
        }
        await f.shot('ramadan-offline');
        await f.back();
      } finally {
        await _net(f, 'unblock');
      }
      // tidy: the next run starts from Dhaka again
      await f.tester.runAsync(() => RamadanCache.setDistrict('dhaka'));
    });
  }, timeout: const Duration(minutes: 5));

  realityFlow('qr4_bangla_verbatim_position_200', 'Quran proof',
      'Bangla: phone text = licensed Tanzil (sha256) + Al-Ikhlas verbatim on screen; reading position = first verse on screen, kept after leaving; 200% list + reader; offline honest Bangla line',
      (f) async {
    await f.home();
    if (f.app.locale?.languageCode != 'bn') {
      await f.net(() => f.app.setLocale(const Locale('bn'), syncServer: false));
      await f.pumpFor(const Duration(seconds: 2));
    }
    try {
      late List<String> lines; // the licensed file's verse lines, global order
      await f.step('the Quran text on this phone is the licensed Tanzil file, byte for byte', () async {
        final raw = await f.net(() async => gzAssetText(await loadGzAsset(QuranStore.uthmaniAsset)));
        final sum = sha256.convert(utf8.encode(raw)).toString();
        if (sum != _uthmaniSha) throw TestFailure('Uthmani text on the phone changed: sha256 $sum');
        lines = parseTanzil(raw, QuranStore.totalAyas).lines;
        f.note('phone Uthmani sha256 = SOURCES.txt pin; ${lines.length} verses');
      });
      await f.step('Bangla: the sura list in Bangla; jump "১১২:১" (Bangla digits)', () async {
        await f.openRoute('quran', settleSeconds: 1);
        await f.waitFor(find.byKey(const Key('quran-sura-1')), seconds: 30, what: 'sura list');
        f.expectVisible(find.descendant(
            of: find.byKey(const Key('quran-sura-1')), matching: _sees(suraNameBn(1))),
            'Al-Fatiha by its Bangla name');
        await f.shot('quran-list-bn');
        await _jump(f, '১১২:১');
      });
      await f.step('Al-Ikhlas: every verse on screen = the licensed line, exactly', () async {
        final d = await f.net(() => QuranStore.load());
        final s112 = d.suras[111];
        for (var a = 1; a <= s112.ayas; a++) {
          final want = lines[s112.start + a - 1];
          await f.scrollToBuilt(find.byKey(Key('quran-bm-$a')), what: 'verse 112:$a');
          final shown = find.descendant(of: _tile(a), matching: find.text(want));
          if (shown.evaluate().isEmpty) {
            throw TestFailure('112:$a on screen is not the licensed text');
          }
          // the verse badge in Bangla digits
          f.expectVisible(find.descendant(of: _tile(a), matching: find.text(_bd('112:$a'))),
              'badge ${_bd('112:$a')}');
        }
        await f.shot('ikhlas-verbatim-bn');
        await f.back();
      });
      int saved = 0;
      await f.step('reading position: scroll Al-Baqara -> the saved verse is the first one on screen', () async {
        await _jump(f, '২:১');
        final list = find.byKey(const Key('quran-reader'));
        for (var i = 0; i < 4; i++) {
          await f.tester.drag(list, const Offset(0, -420));
          await f.pumpFor(const Duration(milliseconds: 900));
        }
        await f.pumpFor(const Duration(seconds: 1));
        final last = await f.net(() => QuranPrefs.lastRead());
        if (last == null || last.sura != 2 || last.aya < 2) {
          throw TestFailure('last read after scrolling = ${last?.key}');
        }
        saved = last.aya;
        final top = f.tester.getTopLeft(list).dy;
        final t = _tile(saved);
        if (t.evaluate().isEmpty || f.tester.getRect(t).bottom <= top) {
          throw TestFailure('saved 2:$saved is not on screen (list top $top)');
        }
        final prev = _tile(saved - 1);
        if (prev.evaluate().isNotEmpty && f.tester.getRect(prev).bottom > top + 1) {
          throw TestFailure('2:${saved - 1} is still on screen but 2:$saved was saved');
        }
        f.note('saved 2:$saved = the first verse below the app bar');
        await f.shot('baqara-position');
        await f.backToHome();
      });
      await f.step('leave + reopen the Quran: Continue reading names 2:$saved and opens there', () async {
        await f.openRoute('quran', settleSeconds: 2);
        final c = await f.waitFor(find.byKey(const Key('quran-continue')), seconds: 30,
            what: 'Continue reading');
        f.expectVisible(find.descendant(of: c, matching: _sees(_bn.qrnVerseN(_bd(saved)))),
            'Continue names verse ${_bd(saved)}');
        await f.shot('continue-bn');
        await f.tap(c, settleSeconds: 3);
        await f.waitFor(find.byKey(Key('quran-bm-$saved')), seconds: 20, what: 'reader at 2:$saved');
        f.expectVisible(find.byKey(const Key('quran-show-earlier')), '"show earlier" (opened mid-sura)');
        if (find.byKey(Key('quran-bm-${saved - 1}')).evaluate().isNotEmpty) {
          throw TestFailure('the reader did not open at 2:$saved');
        }
        await f.back();
      });
      await f.step('200% text: list + reader without layout errors', () async {
        await f.backToHome();
        f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
        try {
          await f.pumpFor(const Duration(seconds: 1));
          await f.openRoute('quran', settleSeconds: 2);
          await f.waitFor(find.byKey(const Key('quran-sura-1')), seconds: 30, what: 'list at 200%');
          await f.shot('quran-list-200');
          _noLayoutError(f, 'list');
          await f.tap(find.byKey(const Key('quran-sura-1')), settleSeconds: 3);
          await f.waitFor(find.byKey(const Key('quran-reader')), seconds: 20, what: 'reader at 200%');
          await f.scrollToBuilt(find.byKey(const Key('quran-bm-7')), what: '1:7 at 200%');
          await f.shot('fatiha-200');
          _noLayoutError(f, 'reader');
          await f.back();
        } finally {
          f.tester.platformDispatcher.clearTextScaleFactorTestValue();
        }
        await f.backToHome();
      });
      await f.step('backend down in Bangla: Arabic there + the honest Bangla line', () async {
        await _net(f, 'block');
        try {
          await f.openRoute('quran', settleSeconds: 1);
          await f.waitFor(find.byKey(const Key('quran-sura-1')), seconds: 30, what: 'sura list offline');
          await _jump(f, '১০৩:১');
          await f.waitFor(find.byKey(const Key('quran-meaning-retry')), seconds: 40,
              what: 'honest line + Try again');
          f.expectVisible(_sees(_bn.qrnMeaningOffline), 'the Bangla offline line');
          final d = await f.net(() => QuranStore.load());
          f.expectVisible(find.text(d.ar(const AyaRef(103, 1))), 'the Arabic of 103:1');
          await f.shot('asr-offline-bn');
        } finally {
          await _net(f, 'unblock');
        }
        await f.backToHome();
      });
    } finally {
      f.tester.platformDispatcher.clearTextScaleFactorTestValue();
      await f.backToHome();
      await f.net(() => f.app.setLocale(const Locale('en'), syncServer: false));
      await f.pumpFor(const Duration(seconds: 2));
    }
  }, timeout: const Duration(minutes: 6));

  // quranshikhi (24 Dec): qr5 — the step-by-step Quran Shikhi course on the
  // teaching engine, through the UI, against the in-runner Django (seed_safe_faith
  // allow-lists language_packs for A; the course files ship with the backend).
  // Quran Shikhi home -> "Step-by-step Quran course" -> course path from the
  // server (levels by name) -> first lesson -> intro -> the alif card: Arabic,
  // "under review" pronunciation, the honest "no letter audio" line (no machine
  // voice), quick check (server decides), TRACING on the real pad (the phone
  // measures, the server records), recitation (or the honest "phone cannot hear
  // Arabic" on an emulator without Arabic speech) -> Next only after the SERVER
  // passed the card -> counted for today's goal.
  realityFlow('qr5_quranshikhi_course_card', 'Quran proof',
      'Quran Shikhi course: entry -> path (server) -> alif card: check, trace, recite -> server passes the card -> Next',
      (f) async {
    await f.home();
    await f.step('Quran Shikhi home -> step-by-step course -> path from the server', () async {
      await f.openRoute('quran_learn', settleSeconds: 3);
      await f.waitFor(find.byKey(const Key('ql-home')), seconds: 20, what: 'Quran Shikhi home');
      final open = find.byKey(const Key('qs-entry-open'));
      await f.scrollToBuilt(open, what: 'the course entry');
      final mark = f.httpMark;
      await f.tap(open, settleSeconds: 4);
      await f.waitFor(find.byKey(const Key('lt-path')), seconds: 25, what: 'the Quran course path');
      f.expectHttp('GET', '/lp/teach/catalog', since: mark);
      f.expectHttp('GET', '/lp/teach/path/qur/Q1', since: mark);
      expect(find.byKey(const ValueKey('lt-level-Q4')), findsOneWidget);
      await f.shot('qs-path');
    });
    await f.step('first lesson -> intro -> the alif card (Arabic, under review, honest audio line)', () async {
      await f.tap(find.byKey(const ValueKey('lt-lesson-qur-q1-u01-l01')), settleSeconds: 4);
      await f.waitFor(find.byKey(const Key('lt-intro-start')), seconds: 20, what: 'the lesson intro');
      await f.tap(find.byKey(const Key('lt-intro-start')));
      await f.waitFor(find.byKey(const ValueKey('qs-target-qur-q1-u01-alif')), what: 'the alif card');
      expect(find.byKey(const Key('qs-under-review')), findsOneWidget);
      await _qsTo(f, find.byKey(const Key('qs-no-audio')));
      await f.shot('qs-card');
    });
    await f.step('quick check: the server says wrong / right', () async {
      for (var i = 0; i < 4; i++) {
        final opt = find.byKey(ValueKey('lt-check-qur-q1-u01-alif-$i'));
        await _qsTo(f, opt);
        final mark = f.httpMark;
        await f.tap(opt, settleSeconds: 2);
        f.expectHttp('POST', '/lp/teach/card', since: mark);
        if (find.byKey(const Key('qs-try-again')).evaluate().isEmpty) break;
      }
      expect(find.byKey(const Key('qs-try-again')), findsNothing);
      await _qsTo(f, find.byKey(const ValueKey('qs-pron-qur-q1-u01-alif')));
      expect(find.byKey(const ValueKey('qs-pron-qur-q1-u01-alif')), findsOneWidget);
    });
    await f.step('trace the letter on the real pad (phone measures, server records)', () async {
      await _qsTo(f, find.byKey(const ValueKey('lt-write-qur-q1-u01-alif')));
      await f.tap(find.byKey(const ValueKey('lt-write-qur-q1-u01-alif')), settleSeconds: 1);
      final pad = find.byKey(const Key('qs-trace-pad'));
      await _qsTo(f, pad);
      await f.pumpFor(const Duration(milliseconds: 500));
      final c = f.tester.getCenter(pad);
      final side = f.tester.getSize(pad).width;
      for (final dx in const [-5.0, 0.0, 5.0]) {
        await f.tester.timedDragFrom(Offset(c.dx + dx, c.dy - side * 0.36), Offset(0, side * 0.72),
            const Duration(milliseconds: 600));
        await f.pumpFor(const Duration(milliseconds: 200));
      }
      await _qsTo(f, find.byKey(const Key('qs-trace-check')));
      final mark = f.httpMark;
      await f.tap(find.byKey(const Key('qs-trace-check')), settleSeconds: 2);
      f.expectHttp('POST', '/lp/teach/card', since: mark);
      await f.waitFor(find.byKey(const Key('qs-trace-result')), what: 'the tracing result');
      await f.shot('qs-trace');
    });
    await f.step('recite (or the honest "phone cannot hear Arabic")', () async {
      final hold = find.byKey(const Key('lp2-hold'));
      await _qsTo(f, hold);
      final bind = f.h.binding;
      final was = bind.shouldPropagateDevicePointerEvents;
      bind.shouldPropagateDevicePointerEvents = true; // a real press, as on a phone
      try {
        await f.tester.longPress(hold.hitTestable().first, warnIfMissed: false);
        await f.pumpFor(const Duration(seconds: 3));
      } finally {
        bind.shouldPropagateDevicePointerEvents = was;
      }
      final no = find.byKey(const Key('perm-reason-no'));
      if (no.evaluate().isNotEmpty) await f.tap(no, settleSeconds: 2);
      final none = find.byKey(const ValueKey('qs-nospeech-qur-q1-u01-alif'));
      if (none.evaluate().isNotEmpty) {
        // the speech engine's "did not catch that" notice can sit over the button
        final sm = find.byType(ScaffoldMessenger);
        if (sm.evaluate().isNotEmpty) f.tester.state<ScaffoldMessengerState>(sm.first).clearSnackBars();
        await f.pumpFor(const Duration(milliseconds: 600));
        await _qsTo(f, none);
        final mark = f.httpMark;
        await f.tap(none, settleSeconds: 2);
        f.expectHttp('POST', '/lp/teach/card', since: mark);
        // the server records it as "not checked" (never a pass) ...
        final api = ApiClient.detached(f.app.api.token ?? '');
        await f.eventually('the server recorded the recitation as not checked', () async {
          final l = await api.getJson('/lp/teach/lesson/qur-q1-u01-l01');
          return (((l['progress'] as Map?)?['speak_unchecked'] as num?) ?? 0) >= 1;
        });
        // ... and the card says so, just below the microphone
        await _qsTo(f, find.byKey(const Key('qs-speak-skipped')), upFirst: false);
      }
      await f.shot('qs-card-checked');
    });
    await f.step('Next only after the server passed the card; counted for today', () async {
      final next = find.byKey(const ValueKey('lt-next-qur-q1-u01-alif'));
      await _qsTo(f, next);
      // keys, not words: the app may run in Bangla
      await f.eventually('Next enabled (the server passed the card)', () async => f.tester.widget<DsButton>(next).onPressed != null);
      await f.tap(next, settleSeconds: 2);
      await f.waitFor(find.byKey(const ValueKey('qs-target-qur-q1-u01-ba')), what: 'the ba card');
      final api = ApiClient.detached(f.app.api.token ?? '');
      await f.eventually('the card is counted on the server', () async {
        final s = await api.getJson('/lp/teach/summary/qur');
        return ((s['today'] as num?) ?? 0) >= 1;
      });
      await f.eventually('the lesson progress has one passed card', () async {
        final l = await api.getJson('/lp/teach/lesson/qur-q1-u01-l01');
        return (((l['progress'] as Map?)?['cards_passed'] as num?) ?? 0) >= 1;
      });
    });
    await f.backToHome();
  }, timeout: const Duration(minutes: 6));
}

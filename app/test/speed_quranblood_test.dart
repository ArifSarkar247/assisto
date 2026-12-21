// speed (REMAINING_WORK P2 #11; board rows 31 Quran + 46 Blood donor): the
// work a 2 GB phone does on the UI isolate, measured on the REAL bundled
// Quran text, plus the Blood hub's network round trips before the donor list
// shows. Prints `SPEED ...` lines (before/after numbers in the branch report).
//
//  * sura filter: one keystroke in the Quran search box (114 suras)
//  * verse search: the FIRST Arabic search must not normalise 6,236 verses
//    on the UI isolate (that work runs in a background isolate)
//  * reader: the per-verse meaning / pronunciation lookup is O(1) (an index
//    by verse), not a scan of the whole sura for every row on every frame
//  * blood hub: config + requests load together (one round trip, not two)
//    before the donor search
import 'dart:collection' show ListBase;

import 'package:assisto/api.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/quran/quran_bilingual_api.dart';
import 'package:assisto/quran/quran_store.dart';
import 'package:assisto/screens/blood/blood_hub_screen.dart';
import 'package:assisto/screens/quran_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'fake_blood.dart';
import 'quran_fixture.dart';

Widget _app(Widget child, ApiClient api) {
  final s = AppState();
  s.api = api;
  s.locale = const Locale('en');
  s.loading = false;
  return ChangeNotifierProvider<AppState>.value(
    value: s,
    child: MaterialApp(
      locale: const Locale('en'),
      theme: AssistoTheme.light,
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      home: child,
    ),
  );
}

double _ms(Stopwatch w) => w.elapsedMicroseconds / 1000.0;

/// A surah-level block shaped like the server's (/quran/meaning, /quran/pron)
/// with one item per verse. Perf filler only: these strings are never shown
/// to a user and are not Quran meaning.
Map<String, dynamic> _block(int ayas, String field) => {
      'publisher': 'perf-fixture',
      'version': '0',
      'items': [
        for (var a = 1; a <= ayas; a++) {'ayah': a, field: 'perf filler $a', 'review': 'x'}
      ],
    };

/// Counts how often the reader looks a verse up in a surah block.
class _CountingList<E> extends ListBase<E> {
  _CountingList(this._inner);
  final List<E> _inner;
  int reads = 0;
  @override
  int get length => _inner.length;
  @override
  set length(int n) => _inner.length = n;
  @override
  E operator [](int i) {
    reads++;
    return _inner[i];
  }

  @override
  void operator []=(int i, E v) => _inner[i] = v;
  @override
  Iterator<E> get iterator {
    reads += _inner.length; // a full scan
    return _inner.iterator;
  }
}

class _NoApi extends ApiClient {
  @override
  Future<Map<String, dynamic>> getJson(String path) async => {};
}

/// The fake blood server, every GET taking [delay] (a slow mobile network).
class _SlowBlood extends ApiClient {
  _SlowBlood(this.delay, this.now) {
    token = 't';
  }
  final Duration delay;
  final Duration Function() now; // fake (test) time since the screen opened
  final List<(String, Duration)> started = [];
  int inFlight = 0, maxInFlight = 0;

  @override
  Future<Map<String, dynamic>> getJson(String path) async {
    started.add((path, now()));
    inFlight++;
    if (inFlight > maxInFlight) maxInFlight = inFlight;
    await Future<void>.delayed(delay);
    inFlight--;
    return fakeBloodGet(path, bn: false, empty: false) ?? <String, dynamic>{};
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('Quran (row 31)', () {
    late QuranData d;
    setUpAll(() {
      final w = Stopwatch()..start();
      d = realQuranData();
      // ignore: avoid_print
      print('SPEED quran parse (3 texts, test VM): ${_ms(w).toStringAsFixed(1)} ms');
    });

    test('sura filter: one keystroke over 114 suras', () {
      const typed = ['k', 'ka', 'kah', 'kahf', 'cave', 'বা', 'বাকা', 'বাকারা', '১৮', 'الك'];
      for (final q in typed) {
        d.findSuras(q); // warm the JIT
      }
      final w = Stopwatch()..start();
      const rounds = 50;
      for (var i = 0; i < rounds; i++) {
        for (final q in typed) {
          d.findSuras(q);
        }
      }
      final per = _ms(w) / (rounds * typed.length);
      // ignore: avoid_print
      print('SPEED quran sura-filter keystroke: ${per.toStringAsFixed(3)} ms');
      expect(d.findSuras('kahf').map((s) => s.index), [18]);
      expect(d.findSuras('cave').map((s) => s.index), [18]);
      expect(d.findSuras('১৮').map((s) => s.index), [18]);
      expect(d.findSuras('বাকারা').map((s) => s.index), contains(2));
    });

    test('verse search: the Arabic index is built OFF the UI isolate', () async {
      final q = QuranData(d.suras, d.juzStarts, d.arabic, d.english, d.arabicNotice,
          uthmani: d.uthmani);
      final w = Stopwatch()..start();
      final first = await q.searchAsync('الرحمن الرحيم');
      final firstMs = _ms(w);
      w
        ..reset()
        ..start();
      final again = await q.searchAsync('الرحمن الرحيم');
      final againMs = _ms(w);
      w
        ..reset()
        ..start();
      final en = await q.searchAsync('mercy');
      final enMs = _ms(w);
      // ignore: avoid_print
      print('SPEED quran verse-search: arabic first ${firstMs.toStringAsFixed(1)} ms '
          '(UI-isolate part ${q.debugLastSearchUiMs.toStringAsFixed(1)} ms), '
          'again ${againMs.toStringAsFixed(1)} ms, english ${enMs.toStringAsFixed(1)} ms');
      expect(q.debugIndexBuiltInBackground, isTrue);
      // exactly the hits of the plain synchronous search (same order)
      expect(first.map((h) => h.ref.key).toList(),
          d.search('الرحمن الرحيم').map((h) => h.ref.key).toList());
      expect(first.first.ref.key, '1:1');
      expect(again.length, first.length);
      expect(en.map((h) => h.ref.key).toList(), d.search('mercy').map((h) => h.ref.key).toList());
      expect(en, isNotEmpty);
    });
  });

  group('Quran reader (Al-Baqarah, 286 verses)', () {
    setUp(() => SharedPreferences.setMockInitialValues({}));

    testWidgets('verse lookups do not scan the whole sura per row', (t) async {
      t.view.physicalSize = const Size(720, 1600);
      t.view.devicePixelRatio = 2.0;
      addTearDown(t.view.reset);
      final d = realQuranData();
      final bn = _block(286, 'text'), en = _block(286, 'text'), pron = _block(286, 'bn');
      final lists = [
        for (final b in [bn, en, pron]) _CountingList<dynamic>(b['items'] as List<dynamic>)
      ];
      bn['items'] = lists[0];
      en['items'] = lists[1];
      pron['items'] = lists[2];
      QuranBilingualApi.clearForTest();
      final api = QuranBilingualApi((p) async => p.startsWith('/quran/meaning')
          ? {'ok': true, 'surah': 2, 'bn': bn, 'en': en}
          : {'ok': true, 'surah': 2, ...pron});
      await t.pumpWidget(_app(QuranReaderScreen(data: d, sura: 2, api: api), _NoApi()));
      for (var i = 0; i < 5; i++) {
        await t.pump(const Duration(milliseconds: 50));
      }
      expect(find.text('perf filler 1'), findsWidgets);
      for (final l in lists) {
        l.reads = 0;
      }
      // scroll the whole sura, frame by frame
      final w = Stopwatch()..start();
      var frames = 0;
      while (find.byKey(const Key('quran-next-sura')).evaluate().isEmpty && frames < 2000) {
        await t.drag(find.byKey(const Key('quran-reader')), const Offset(0, -600));
        await t.pump();
        frames++;
      }
      final total = _ms(w);
      final reads = lists.fold<int>(0, (a, l) => a + l.reads);
      // ignore: avoid_print
      print('SPEED quran reader scroll 2:1-286: $frames drags, ${total.toStringAsFixed(0)} ms '
          '(${(total / frames).toStringAsFixed(2)} ms/frame), item reads $reads');
      expect(find.byKey(const Key('quran-next-sura')), findsOneWidget);
      // an index by verse: a lookup touches O(1) items, never the sura
      expect(reads, lessThan(286 * 3));
      QuranBilingualApi.clearForTest();
    });
  });

  group('Blood donor hub (row 46)', () {
    setUp(() => SharedPreferences.setMockInitialValues({}));

    testWidgets('donor list after a slow network: round trips before the list', (t) async {
      t.view.physicalSize = const Size(1080, 7000);
      t.view.devicePixelRatio = 2.5;
      addTearDown(t.view.reset);
      const rtt = Duration(milliseconds: 400);
      var waited = Duration.zero;
      final api = _SlowBlood(rtt, () => waited);
      await t.pumpWidget(_app(const BloodHubScreen(), api));
      const step = Duration(milliseconds: 50);
      while (find.byKey(const ValueKey('bp-counts')).evaluate().isEmpty &&
          waited < const Duration(seconds: 10)) {
        await t.pump(step);
        waited += step;
      }
      final donorsAt = api.started
          .firstWhere((s) => s.$1.startsWith('/blood-panel/donors'));
      // ignore: avoid_print
      print('SPEED blood hub: donor list after ${waited.inMilliseconds} ms of '
          '${rtt.inMilliseconds} ms round trips; GET order '
          '${api.started.map((s) => '${s.$1.split('?').first}@${s.$2.inMilliseconds}').join(', ')}');
      expect(find.byKey(const ValueKey('bp-counts')), findsOneWidget);
      // config + requests go out together: the donor search starts after ONE
      // round trip, the list is on screen after two
      expect(api.started.take(2).map((s) => s.$1).toSet(),
          {'/blood-panel/config', '/blood-panel/requests'});
      expect(donorsAt.$1, contains('district=dhaka'));
      expect(waited, lessThan(rtt * 3));
      await t.pumpWidget(const SizedBox());
      await t.pump(const Duration(seconds: 1));
    });
  });
}

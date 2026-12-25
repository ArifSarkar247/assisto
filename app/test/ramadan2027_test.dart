// new-5 (Ramadan 2027): sehri/iftar times say where they come from — the
// official Islamic Foundation table (source + publication date) or the
// calculation (labelled) — in the times line, the month sheet (a day the
// official table lacks is marked) and the offline copy; the alarms use each
// coming day's own time from the saved month table for a week.
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/theme.dart';
import 'package:assisto/widgets/ramadan_alarms.dart';
import 'package:assisto/widgets/ramadan_district.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

const _official = {
  'kind': 'official',
  'official': true,
  'source': 'Islamic Foundation Bangladesh test',
  'published': '2026-12-15',
};

Map<String, dynamic> _month() => {
      'district': 'dhaka',
      'name_bn': 'x',
      'name_en': 'Dhaka',
      'table': {..._official, 'official_days': 2},
      'calculated_label': {'kind': 'calculated', 'official': false},
      'days': [
        {'date': '2027-02-09', 'sehri_end': '05:18', 'iftar': '17:52', 'kind': 'official'},
        {'date': '2027-02-10', 'sehri_end': '05:17', 'iftar': '17:53', 'kind': 'official'},
        {'date': '2027-02-11', 'sehri_end': '05:15', 'iftar': '17:54', 'kind': 'calculated'},
      ],
    };

Future<BuildContext> _pump(WidgetTester tester, {String lang = 'en'}) async {
  late BuildContext ctx;
  await tester.binding.setSurfaceSize(const Size(400, 900));
  addTearDown(() => tester.binding.setSurfaceSize(null));
  await tester.pumpWidget(MaterialApp(
    locale: Locale(lang),
    supportedLocales: AppLocalizations.supportedLocales,
    localizationsDelegates: const [
      AppLocalizations.delegate,
      GlobalMaterialLocalizations.delegate,
      GlobalWidgetsLocalizations.delegate,
      GlobalCupertinoLocalizations.delegate,
    ],
    theme: AssistoTheme.light,
    home: Scaffold(body: Builder(builder: (c) {
      ctx = c;
      return const SizedBox();
    })),
  ));
  return ctx;
}

Finder _marked() => find.byWidgetPredicate(
    (w) => w is Text && (w.data ?? '').startsWith('\u2248 '));

void main() {
  group('source line', () {
    testWidgets('official: source + date; calculated or old server: method',
        (tester) async {
      final c = await _pump(tester);
      expect(ramadanTableOfficial({'table': _official}), isTrue);
      expect(ramadanTableOfficial({'table': {'kind': 'calculated', 'official': false}}), isFalse);
      expect(ramadanTableOfficial({}), isFalse); // old server: calculated
      expect(ramadanTableOfficial(null), isFalse);
      final off = ramadanSourceLine(c, {'table': _official});
      expect(off, contains('Islamic Foundation Bangladesh test'));
      expect(off, contains('2026'));
      expect(off, contains('official'));
      final calc = ramadanSourceLine(c, {});
      expect(calc, contains('Calculated'));
      expect(calc, contains('not the official'));
    });

    testWidgets('Bangla says calculated / official too', (tester) async {
      final c = await _pump(tester, lang: 'bn');
      final t = AppLocalizations.of(c);
      expect(ramadanSourceLine(c, {}), t.rmd2MethodIfb);
      expect(t.rmd2MethodIfb, contains('হিসাব')); // "hisab" = calculated
      expect(ramadanSourceLine(c, {'table': _official}),
          contains('Islamic Foundation Bangladesh test'));
    });

    testWidgets('month sheet: official note + the calculated day is marked',
        (tester) async {
      final c = await _pump(tester);
      showRamadanMonth(c, _month());
      for (var i = 0; i < 6; i++) {
        await tester.pump(const Duration(milliseconds: 100));
      }
      expect(find.byKey(const Key('ramadan-month-official-note')), findsOneWidget);
      expect(find.byKey(const Key('ramadan-month-some-calc')), findsOneWidget);
      expect(_marked(), findsOneWidget); // only the calculated day
    });

    testWidgets('month sheet without a table: calculated note, no marks',
        (tester) async {
      final c = await _pump(tester);
      final m = _month()
        ..remove('table')
        ..['days'] = [
          {'date': '2027-02-09', 'sehri_end': '05:16', 'iftar': '17:53'}
        ];
      showRamadanMonth(c, m);
      for (var i = 0; i < 6; i++) {
        await tester.pump(const Duration(milliseconds: 100));
      }
      expect(find.byKey(const Key('ramadan-month-calc-note')), findsOneWidget);
      expect(find.byKey(const Key('ramadan-month-some-calc')), findsNothing);
      expect(_marked(), findsNothing);
    });
  });

  test('offline copy keeps the official label only for official rows', () async {
    SharedPreferences.setMockInitialValues({});
    await RamadanCache.saveMonth(_month());
    final a = await RamadanCache.offlineTimes(DateTime(2027, 2, 9));
    expect(ramadanTableOfficial(a), isTrue);
    expect(a!['sehri_end'], '05:18');
    final b = await RamadanCache.offlineTimes(DateTime(2027, 2, 11));
    expect(ramadanTableOfficial(b), isFalse);
    expect((b!['table'] as Map)['kind'], 'calculated');
  });

  group('alarms from the month table', () {
    final days = <Map>[
      for (var i = 0; i < 10; i++)
        {
          'date': '2027-02-${(9 + i).toString().padLeft(2, '0')}',
          'sehri_end': '05:${(18 - i).toString().padLeft(2, '0')}',
          'iftar': '17:${(52 + i).toString().padLeft(2, '0')}',
        }
    ];

    test('a week of alarms, each day at its own time', () {
      final plan = RamadanAlarms.plan(
          sehriEnd: '05:18',
          iftar: '17:52',
          prefs: const RamadanAlarmPrefs(
              sehriOn: true, sehriMin: 60, iftarOn: true, iftarMin: 10),
          now: DateTime(2027, 2, 9, 2, 0),
          days: days);
      final sehri = plan.where((a) => a.sehri).toList();
      final iftar = plan.where((a) => !a.sehri).toList();
      expect(sehri.length, RamadanAlarms.planDays);
      expect(iftar.length, RamadanAlarms.planDays);
      expect(sehri.first.when, DateTime(2027, 2, 9, 4, 18));
      expect(sehri[3].when, DateTime(2027, 2, 12, 4, 15)); // day 4: 05:15 - 60
      expect(iftar[6].when, DateTime(2027, 2, 15, 17, 48)); // day 7: 17:58 - 10
      expect(plan.map((a) => a.localId).toSet().difference(RamadanAlarms.ids.toSet()), isEmpty);
    });

    test('past the table: no guessed alarms after tomorrow', () {
      final plan = RamadanAlarms.plan(
          sehriEnd: '05:00',
          iftar: '18:00',
          prefs: const RamadanAlarmPrefs(sehriOn: true, sehriMin: 30),
          now: DateTime(2027, 2, 17, 2, 0),
          days: days); // rows end on 18 Feb
      expect(plan.map((a) => a.localId), ['ramadan-sehri-0', 'ramadan-sehri-1']);
      expect(plan[1].when, DateTime(2027, 2, 18, 4, 39)); // 18 Feb row 05:09 - 30
    });

    test('sync cancels all 14 slots then schedules the week', () async {
      final cancelled = <String>[];
      final scheduled = <String>[];
      final n = await RamadanAlarms.sync(
          sehriEnd: '05:18',
          iftar: '17:52',
          days: days,
          prefs: const RamadanAlarmPrefs(sehriOn: true, iftarOn: true),
          sehriTitle: 's',
          iftarTitle: 'i',
          now: DateTime(2027, 2, 9, 2, 0),
          schedule: (id, t, b, w) async => scheduled.add(id),
          cancel: (id) async => cancelled.add(id));
      expect(cancelled.length, 14);
      expect(n, 14);
      expect(scheduled.length, 14);
    });
  });
}

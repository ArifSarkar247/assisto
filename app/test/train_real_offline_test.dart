// train-real (row 41) — real failures, each a test written before the fix:
//  1. Offline (no internet) the train's place came from the PHONE's clock
//     zone: a phone set to UTC — or a relative abroad watching the train —
//     saw the train hours behind, and the offline timeline showed 21:36 for
//     a 15:36 stop (a zone-less time read as UTC, then +6 h).
//  2. "Today" on the train list was the phone's date, not Dhaka's: after
//     midnight in Dhaka a phone in Saudi Arabia (UTC+3) still asked for
//     yesterday's trains.
//  3. Offline station search had no "time at this station" (the server
//     had it) and the old names ("Bogra", "Chittagong") found nothing.
//  4. The list never said a train has its weekly off day on the chosen
//     date; the row looked like any running train.
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/train/train_tracker_screen.dart' show trainHm;
import 'package:assisto/screens/train/train_v2_widgets.dart' show trainRowTimes;
import 'package:assisto/train/train_offline.dart';

/// Dhaka wall-clock [h]:[m] on [d] Dec 2026 as an INSTANT (UTC+6, no DST).
DateTime _dk(int d, int h, int m) => DateTime.utc(2026, 12, d, h, m).subtract(const Duration(hours: 6));

TrainOfflinePack _pack() => TrainOfflinePack.fromJson({
      'ver': 'x',
      'st': [
        ['dhaka-kamalapur', 'ঢাকা', 'Dhaka (Kamalapur)', 2373200, 9042600],
        ['bogura', 'বগুড়া', 'Bogura', 2484800, 8937300],
        ['rangpur', 'রংপুর', 'Rangpur', 2574200, 8925100],
      ],
      // 771: off Monday (bit 0), 09:10 -> Bogura 15:36/15:41 -> Rangpur 19:00
      'tr': [
        ['771', 'রংপুর এক্সপ্রেস', 'Rangpur Express', 1, 1, 1,
          [[0, -1, 550, 0], [1, 936, 941, 3203], [2, 1140, -1, 4400]]],
      ],
      'tw': [],
      'al': [
        [0, ['dhaka', 'kamalapur', 'কমলাপুর']],
        [1, ['bogra']],
      ],
    });

void main() {
  final en = lookupAppLocalizations(const Locale('en'));

  group('offline position uses Dhaka time whatever the phone zone', () {
    test('15:38 in Dhaka = standing at Bogura', () {
      final tr = _pack().trains['771']!;
      // the same instant, written in UTC and in the phone's local zone
      for (final now in [_dk(22, 15, 38), _dk(22, 15, 38).toLocal()]) {
        final p = timetablePosition(tr, now);
        expect(p.state, 'running', reason: '$now');
        expect(p.km, closeTo(320.3, 0.01), reason: '$now');
      }
    });

    test('Monday in Dhaka = off day, even when it is still Sunday in UTC', () {
      final tr = _pack().trains['771']!;
      // Monday 21 Dec 05:00 Dhaka = Sunday 20 Dec 23:00 UTC
      expect(timetablePosition(tr, _dk(21, 5, 0)).state, 'off_day');
      expect(timetablePosition(tr, _dk(22, 5, 0)).state, 'not_started');
    });

    test('the offline timeline shows the official times', () {
      final tr = _pack().trains['771']!;
      final line = trainOfflineLine(tr, timetablePosition(tr, _dk(22, 12, 0)));
      final st = (line['stations'] as List).cast<Map>();
      expect(trainHm('${st[1]['sched']}'), '15:36');
      expect(trainHm('${st[2]['sched']}'), '19:00');
      expect(DateTime.parse('${st[1]['sched']}').isUtc, isTrue);
    });
  });

  test('"Today" is the Dhaka date', () {
    // 01:30 on 22 Dec in Dhaka = 19:30 on 21 Dec UTC (22:30 in Riyadh)
    expect(trainDhakaToday(now: DateTime.utc(2026, 12, 21, 19, 30)), '2026-12-22');
    expect(trainDhakaToday(now: DateTime.utc(2026, 12, 21, 19, 30), addDays: -1), '2026-12-21');
    expect(trainDhakaToday(now: DateTime.utc(2026, 12, 21, 17, 59)), '2026-12-21');
  });

  group('offline station search', () {
    test('a station gives the time THERE, like the server', () {
      final r = trainOfflineSearch(_pack(), 'Bogura').single;
      expect((r['at'] as Map)['id'], 'bogura');
      expect((r['at'] as Map)['time'], '15:41');
      expect((r['at'] as Map)['dep'], '15:41');
      expect((r['at'] as Map)['arr'], '15:36');
      final last = trainOfflineSearch(_pack(), 'Rangpur').single;
      expect((last['at'] as Map)['time'], '19:00');
      expect((last['at'] as Map)['dep'], isNull);
    });

    test('old and other names from the pack', () {
      expect(trainOfflineSearch(_pack(), 'Bogra').map((r) => (r['at'] as Map?)?['id']), ['bogura']);
      expect(trainOfflineSearch(_pack(), 'কমলাপুর').map((r) => (r['at'] as Map?)?['id']),
          ['dhaka-kamalapur']);
      expect(trainOfflineSearch(_pack(), 'Dhaka').map((r) => (r['at'] as Map?)?['id']), ['dhaka-kamalapur']);
    });

    test('a train name or number is not a station', () {
      expect(trainOfflineSearch(_pack(), '771').single['at'], isNull);
      expect(trainOfflineSearch(_pack(), 'Rangpur Express').single['at'], isNull);
    });
  });

  test('weekly off day on the chosen date (server numbers: 0 = Monday)', () {
    final tr = {'no': '771', 'off_days': [0]};
    expect(trainOffOn(tr, '2026-12-21'), isTrue); // Monday
    expect(trainOffOn(tr, '2026-12-22'), isFalse);
    expect(trainOffOn({'no': '1'}, '2026-12-21'), isFalse);
    expect(trainOffOn(tr, 'bad'), isFalse);
  });

  test('the list row says when the train is at the searched station (existing texts)', () {
    final tr = {
      'no': '771', 'dep': '09:10', 'arr': '19:00',
      'at': {'id': 'bogura', 'bn': 'বগুড়া', 'en': 'Bogura', 'arr': '15:36', 'dep': '15:41', 'time': '15:41'},
    };
    expect(trainRowTimes(en, tr, false), 'at Bogura · Leaves 15:41 · arrives 19:00');
    // the destination or the origin: the plain line already says it
    final last = {
      'no': '771', 'dep': '09:10', 'arr': '19:00',
      'at': {'id': 'rangpur', 'en': 'Rangpur', 'arr': '19:00', 'dep': null, 'time': '19:00'},
    };
    expect(trainRowTimes(en, last, false), 'Leaves 09:10 · arrives 19:00');
    // no station searched: unchanged
    expect(trainRowTimes(en, {'dep': '09:10', 'arr': '19:00'}, false), 'Leaves 09:10 · arrives 19:00');
  });
}

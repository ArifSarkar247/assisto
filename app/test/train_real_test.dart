// train-real — the honest "as of" line on the train page: WHEN the position
// was last confirmed and FROM WHAT; an estimate never says "as of" (owner
// order 6 Dec: live position/delay with honest 'as of' + source).
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/train/train_v2_widgets.dart';
import 'package:assisto/train/train_offline.dart';

void main() {
  final en = lookupAppLocalizations(const Locale('en'));
  final bn = lookupAppLocalizations(const Locale('bn'));

  Map<String, dynamic> v(String mode, String src, {String? at, int n = 0}) => {
        'mode': mode,
        'freshness': {'state': mode == 'live' ? 'live' : mode, 'updated_at': at},
        'engine': {'mode': mode, 'src': src, 'contributors': n},
      };

  test('live from riders: Dhaka time + how many riders', () {
    expect(trainAsOfLine(en, v('live', 'gps', at: '2026-12-06T08:10:27Z', n: 3)),
        'As of 14:10 · GPS from 3 riders');
    expect(trainAsOfLine(bn, v('live', 'gps', at: '2026-12-06T08:10:27Z', n: 3)),
        bn.tr2AsOf('14:10', bn.tr2SrcRiders('3')));
  });

  test('reported: a check-in or a shared 16318 reply, with its time', () {
    expect(trainAsOfLine(en, v('reported', 'text', at: '2026-12-06T13:55:00+06:00')),
        'As of 13:55 · a shared 16318 reply or post');
    expect(trainAsOfLine(en, v('reported', 'checkin', at: '2026-12-06T07:55:00Z')),
        'As of 13:55 · station reports');
  });

  test('estimates never say "as of"', () {
    expect(trainAsOfLine(en, v('predicted', 'learned')), 'Estimate · the usual delay on this day, not live');
    expect(trainAsOfLine(en, v('timetable', 'timetable')), 'Estimate · the official timetable, not live');
    // an old app answer without the engine block: still honest
    expect(trainAsOfLine(en, {'mode': 'estimate'}), 'Estimate · the official timetable, not live');
  });

  test('Dhaka time whatever the phone zone', () {
    expect(trainDhakaHm('2026-12-06T18:30:00Z'), '00:30');
    expect(trainDhakaHm(null), '');
  });

  test('offline list: Bangla typed with a keyboard (U+09A1 U+09BC) finds the station spelled U+09DC', () {
    final p = TrainOfflinePack.fromJson({
      'ver': 'x',
      'st': [
        ['bogura', '\u09ac\u0997\u09c1\u09dc\u09be', 'Bogura', 2484800, 8937300],
        ['rangpur', '\u09b0\u0982\u09aa\u09c1\u09b0', 'Rangpur', 2574200, 8925100],
      ],
      'tr': [
        ['771', '\u09b0\u0982\u09aa\u09c1\u09b0 \u098f\u0995\u09cd\u09b8\u09aa\u09cd\u09b0\u09c7\u09b8', 'Rangpur Express', 1, 1, 0,
          [[0, -1, 941, 0], [1, 1140, -1, 1327]]],
      ],
      'tw': [],
    });
    expect(trainOfflineSearch(p, '\u09ac\u0997\u09c1\u09a1\u09bc\u09be').map((r) => r['no']), ['771']);
    expect(trainOfflineSearch(p, '\u09ac\u0997\u09c1\u09dc\u09be').map((r) => r['no']), ['771']);
  });
}

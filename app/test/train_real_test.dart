// train-real — Bangla typed with a keyboard finds the station offline.
// (The "as of + source" line is a mockup waiting for the owner:
// owner_actions/mockups 21_train_asof_line.)
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/train/train_offline.dart';

void main() {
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

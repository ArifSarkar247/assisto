// e2e-42-44: bugs the wedding / farmer E2E work found (app part).
import 'package:assisto/screens/life/life_logic.dart' show earliestPickDate;
import 'package:assisto/widgets/farmer_engine.dart';
import 'package:assisto/widgets/num_input.dart';
import 'package:assisto/widgets/wedding_engine.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('wedding budget: Bangla-keyboard amounts are read, not saved as ৳0', () {
    // the old budget sheet parsed with WeddingEngine.toPoisha, which only
    // knows Latin digits: "৫০,০০০" became 0 poisha without a word
    expect(WeddingEngine.toPoisha('৫০,০০০'), 0);
    // the sheet now reads money like every other money field
    expect(takaToPoishaInput('৫০,০০০'), 5000000);
    expect(takaToPoishaInput('৬২,৫০০'), 6250000);
    expect(takaToPoishaInput('৳ 1,250.50'), 125050);
    expect(takaToPoishaInput('abc'), isNull);
  });

  // small-features ------------------------------------------------------
  test('farm profit is rounded to the poisha (no ৳৮৯৯.৮৯৯৯৯৯৯৯৯৯৯৯৯)', () {
    final p = FarmerEngine.recordProfit({'cost': 300.2, 'income': 1200.1});
    expect(p.profit, 899.9);
    expect(FarmerEngine.recordProfit({'cost': 12000, 'income': 18500}).profit, 6500);
    expect(FarmerEngine.recordProfit({'cost': 500, 'income': 0}).profit, -500);
  });

  test('date picker: an old stored date never breaks the picker', () {
    final now = DateTime(2026, 12, 21);
    expect(earliestPickDate(null, now), DateTime(2025));
    expect(earliestPickDate(DateTime(2026, 3, 1), now), DateTime(2025));
    expect(earliestPickDate(DateTime(2023, 5, 9, 14), now), DateTime(2023, 5, 9));
  });
}

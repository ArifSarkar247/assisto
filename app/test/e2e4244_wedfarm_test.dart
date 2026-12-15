// e2e-42-44: bugs the wedding / farmer E2E work found (app part).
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
}

// design-1-batch-b (owner 39): the Quran meaning's source line never says
// "QuranEnc.com · QuranEnc.com"; the publisher's own words are kept.
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/quran/qv_source_line.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  final en = lookupAppLocalizations(const Locale('en'));
  final bn = lookupAppLocalizations(const Locale('bn'));

  int count(String s) => 'quranenc.com'.allMatches(s.toLowerCase()).length;

  test('publisher already naming QuranEnc.com -> named once', () {
    for (final t in [en, bn]) {
      for (final pub in const [
        'Noor International Center · QuranEnc.com',
        'QuranEnc.com (Encyclopedia of the Noble Quran) · QuranEnc.com',
        'Tafsir Center for Quranic Studies · QuranEnc.com · QuranEnc.com',
      ]) {
        final line = qvSourceLine(t, pub, '1.1.2');
        expect(count(line), 1, reason: line);
        expect(line, contains('1.1.2'));
      }
    }
    expect(qvSourceLine(en, 'Noor International Center · QuranEnc.com', '1.1.2'),
        'Source: Noor International Center · QuranEnc.com · version 1.1.2 — unchanged');
  });

  test('publisher without QuranEnc.com -> the template adds it once', () {
    final line = qvSourceLine(en, 'King Fahd Complex', '2.0');
    expect(line, 'Source: King Fahd Complex · QuranEnc.com · version 2.0 — unchanged');
  });
}

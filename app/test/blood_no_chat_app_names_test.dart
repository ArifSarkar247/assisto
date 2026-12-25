// city-blood-gaps (owner rule for Blood donor, order 029): blood donor texts
// never name another chat app — sharing always goes through the phone's own
// share sheet. Guards every blood ARB string (bn + en) and the blood screens'
// source, so a future edit cannot slip a brand name in.
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

final _names = RegExp(
    r'whats\s*app|facebook|messenger|viber|telegram|\bimo\b|\bsignal app\b|'
    r'হোয়াটসঅ্যাপ|ফেসবুক|মেসেঞ্জার|ভাইবার|টেলিগ্রাম',
    caseSensitive: false);

bool _isBloodKey(String k) => k.startsWith('bp') || k.toLowerCase().startsWith('blood');

void main() {
  for (final lang in ['bn', 'en']) {
    test('blood ARB strings ($lang) name no other chat app', () {
      final arb = jsonDecode(File('lib/l10n/app_$lang.arb').readAsStringSync()) as Map<String, dynamic>;
      final blood = arb.entries.where((e) => _isBloodKey(e.key) && e.value is String).toList();
      expect(blood.length, greaterThan(100)); // the guard really looks at the blood texts
      final bad = [for (final e in blood) if (_names.hasMatch(e.value as String)) e.key];
      expect(bad, isEmpty);
    });
  }

  test('blood screens + share helper name no other chat app', () {
    final files = [
      ...Directory('lib/screens/blood').listSync().whereType<File>().where((f) => f.path.endsWith('.dart')),
      File('lib/blood_panel_api.dart'),
    ];
    expect(files.length, greaterThan(5));
    // only the string literals (code names like ScaffoldMessenger are Flutter's)
    final lit = RegExp(r'''('(?:[^'\\\n]|\\.)*')|("(?:[^"\\\n]|\\.)*")''');
    final bad = <String>[];
    for (final f in files) {
      for (final m in lit.allMatches(f.readAsStringSync())) {
        if (_names.hasMatch(m.group(0)!)) bad.add('${f.path}: ${m.group(0)}');
      }
    }
    expect(bad, isEmpty);
  });

  test('a request is shared through the system share sheet only', () {
    final src = File('lib/screens/blood/bp_common.dart').readAsStringSync();
    expect(src, contains('Share.share('));
    expect(RegExp(r'wa\.me|fb-messenger|whatsapp:|fb://|tg://|viber:').hasMatch(src), isFalse);
  });
}

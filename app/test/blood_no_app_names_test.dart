// Owner decision inbox 020 (25 Dec): the blood donor screens share through
// the phone's own share sheet with a neutral line ("Share to another app")
// and NEVER name another chat app (WhatsApp, Facebook, Messenger, imo,
// Viber, Telegram …) anywhere in their UI text — in either language.
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

final _names = RegExp(
    r'whats\s*app|facebook|messenger|\bimo\b|viber|telegram|signal app|'
    r'হোয়াটসঅ্যাপ|ফেসবুক|মেসেঞ্জার|ইমো|ভাইবার|টেলিগ্রাম',
    caseSensitive: false);

/// ARB prefixes of the blood donor feature (hub, requests, saved donors,
/// threads, the V2 blood cards).
/// A Dart string literal on one line ('…' or "…").
final _literal = RegExp(r''''(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"''');

final _bloodKey = RegExp(r'^(bp|bsv|dsBlood|bloodDonor|hv2TileBlood)');

void main() {
  test('no blood donor string names another chat app', () {
    final bad = <String>[];
    for (final p in ['lib/l10n/app_en.arb', 'lib/l10n/app_bn.arb']) {
      final j = jsonDecode(File(p).readAsStringSync()) as Map<String, dynamic>;
      var n = 0;
      j.forEach((k, v) {
        if (k.startsWith('@') || v is! String || !_bloodKey.hasMatch(k)) return;
        n++;
        if (_names.hasMatch(v)) bad.add('$p $k: $v');
      });
      expect(n, greaterThan(50), reason: '$p: the scan is real');
    }
    expect(bad, isEmpty, reason: bad.join('\n'));
  });

  test('the share line is the neutral "another app" text', () {
    final en = jsonDecode(File('lib/l10n/app_en.arb').readAsStringSync()) as Map;
    final bn = jsonDecode(File('lib/l10n/app_bn.arb').readAsStringSync()) as Map;
    expect(en['bpShareReqSub'], startsWith('Share to another app.'));
    expect(bn['bpShareReqSub'], startsWith('অন্য অ্যাপে শেয়ার করুন।'));
  });

  test('blood screen code never hard-codes a chat app name in UI text', () {
    final bad = <String>[];
    for (final f in Directory('lib/screens/blood').listSync().whereType<File>()) {
      for (final l in f.readAsLinesSync()) {
        if (l.trimLeft().startsWith('//')) continue;
        // only string literals are UI text (a `messenger` variable is not)
        for (final m in _literal.allMatches(l)) {
          if (_names.hasMatch(m.group(0)!)) bad.add('${f.path}: ${l.trim()}');
        }
      }
    }
    expect(bad, isEmpty, reason: bad.join('\n'));
  });
}

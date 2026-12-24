// bangla-61: Bangla wording of quality-board row 61 (City Service: routes,
// fares, metro guide, live reports, city map, map-a-stop, trip learning).
//
// 1. Every key whose Bangla was fixed: present, Bangla, no English leak
//    (proper names allowed), the same placeholders as English.
// 2. Every City Service Bangla string keeps exactly the English placeholders
//    (a raw or renamed placeholder shows as text on screen).
// 3. One word per idea inside City Service: ম্যাপ (not মানচিত্র), হার for
//    an official rate (not রেট); the "reported by users" label quoted in the
//    map-a-stop help is the label the screens really show.
// 4. Meaning fixes stay fixed (the bus tip never says "pay if you like").
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

Map<String, dynamic> _arb(String lang) =>
    jsonDecode(File('lib/l10n/app_$lang.arb').readAsStringSync()) as Map<String, dynamic>;

List<String> _placeholders(String s) {
  final out = <String>{for (final m in RegExp(r'\{([A-Za-z_]\w*)').allMatches(s)) m.group(1)!}.toList()
    ..sort();
  return out;
}

const _allowedLatin = {'Assisto', 'MRT', 'Google', 'Maps', 'OpenStreetMap', 'ODbL', 'SOS', 'MB'};

/// Latin words left after removing placeholders.
List<String> _latin(String s) {
  final t = s.replaceAll(RegExp(r'\{[^}]*\}'), '');
  return [
    for (final m in RegExp(r'[A-Za-z]{2,}').allMatches(t))
      if (!_allowedLatin.contains(m.group(0))) m.group(0)!,
  ];
}

const _fixed = <String>[
  'cityTipBus',
  'cityTipMetro',
  'cityTipLeguna',
  'cityFareOfficialHelp',
  'cityFareEstimateHelp',
  'cityCngMeterNote',
  'cityOverchargeHeadline',
  'cityLiveHow',
  'cityMapHow',
  'cityMapOnMap',
  'cityMapKnown',
  'cityMapWaterLabel',
  'cityMap3d',
  'cityMapRetry',
  'cityMapListEmpty',
  'cityMapOfflineNotYet',
  'cityMapLayerWomen',
  'cityLearnSub',
  'cityLearnWhy',
  'cityLearnDelete',
  'cityAroundFuel',
  'cityVoiceExample',
  'cityGLeaveAt',
  'cityMetroPairTo',
  'cityRateNight',
];

void main() {
  final bn = _arb('bn');
  final en = _arb('en');
  final cityKeys = [
    for (final k in bn.keys)
      if (k.startsWith('city') && bn[k] is String) k
  ];

  test('row 61: fixed Bangla keys read as Bangla with the English placeholders', () {
    final bad = <String>[];
    for (final k in _fixed) {
      final b = bn[k], e = en[k];
      if (b is! String || e is! String) {
        bad.add('$k: missing');
        continue;
      }
      if (!RegExp(r'[ঀ-৿]').hasMatch(b)) bad.add('$k: not Bangla');
      final leak = _latin(b);
      if (leak.isNotEmpty) bad.add('$k: English $leak');
      if (RegExp(r'[0-9]').hasMatch(b)) bad.add('$k: English digits');
      if (_placeholders(b).join(',') != _placeholders(e).join(',')) {
        bad.add('$k: placeholders ${_placeholders(b)} != ${_placeholders(e)}');
      }
    }
    expect(_fixed.length, 25);
    expect(bad, isEmpty, reason: bad.join('\n'));
  });

  test('row 61: every City Service Bangla string keeps the English placeholders', () {
    final bad = <String>[];
    for (final k in cityKeys) {
      final e = en[k];
      if (e is! String) {
        bad.add('$k: no English');
        continue;
      }
      if (_placeholders(bn[k] as String).join(',') != _placeholders(e).join(',')) {
        bad.add('$k: ${_placeholders(bn[k] as String)} != ${_placeholders(e)}');
      }
    }
    expect(cityKeys.length, greaterThan(300));
    expect(bad, isEmpty, reason: bad.join('\n'));
  });

  test('City Service: one word per idea', () {
    final bad = <String>[];
    for (final k in cityKeys) {
      final v = bn[k] as String;
      if (v.contains('মানচিত্র')) bad.add('$k: মানচিত্র (use ম্যাপ)');
      if (RegExp(r'রেট(?!িং)').hasMatch(v)) bad.add('$k: রেট (use হার)');
      if (v.contains('ওপর')) bad.add('$k: ওপর (use উপর)');
    }
    expect(bad, isEmpty, reason: bad.join('\n'));
    // the label quoted in the map-a-stop help is the one on screen
    expect(bn['cityMapHow'], contains('"${bn['cityStatusReported']}"'));
  });

  test('meaning fixes stay fixed', () {
    expect(bn['cityTipBus'], isNot(contains('। চাইলে ভাড়া দিন')));
    expect(bn['cityTipBus'], contains('ভাড়া চাইলে দিন'));
    expect(bn['cityTipMetro'], contains('একক যাত্রার টিকিট'));
    expect(bn['cityFareOfficialHelp'], contains('হার'));
    expect(bn['cityMap3d'], '৩ডি');
    expect(bn['cityGLeaveAt'], '{time}-এ রওনা');
  });
}

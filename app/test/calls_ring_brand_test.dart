// calls-ring (owner 7 Dec: ring delivery PER BRAND). MIUI / HyperOS (Xiaomi,
// Redmi, POCO) and vivo / iQOO block the full-screen incoming-call screen of
// a CLOSED app unless "Show on lock screen" + "background pop-ups" are
// allowed — the call then only peeks as a notification. The ring checklist /
// battery guide now has that step for those brands; on Xiaomi the phone
// itself reports it (MIUI app-ops 10020 + 10021, read natively).
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/calls/ring_checklist.dart';
import 'package:assisto/services/oem_guide.dart';

OemInfo xiaomi({bool? popups}) => OemInfo(
    manufacturer: 'Xiaomi', brand: 'Redmi', model: 'Note 13', sdkInt: 34, release: '14',
    batteryOptIgnored: true, bgRestricted: false, lockPopups: popups);

RingCheckRow popupsRow(OemInfo info, {Set<String> confirmed = const {}}) =>
    ringCheckRows(RingFacts(
            notifications: true, callChannel: true, fullScreen: true, oem: info, confirmed: confirmed))
        .firstWhere((r) => r.step == OemStepId.lockPopups);

void main() {
  group('which brands get the lock-screen / pop-ups step', () {
    test('Xiaomi / Redmi / POCO and vivo / iQOO: right after autostart', () {
      for (final f in [OemFamily.xiaomi, OemFamily.vivo]) {
        final s = oemSteps(f);
        expect(s.indexOf(OemStepId.lockPopups), s.indexOf(OemStepId.autostart) + 1, reason: '$f');
      }
      expect(detectOemFamily('Xiaomi', 'POCO'), OemFamily.xiaomi);
      expect(detectOemFamily('vivo', 'iQOO'), OemFamily.vivo);
    });

    test('realme / OPPO / OnePlus / Samsung / Infinix-Tecno-itel / near-stock: not shown', () {
      for (final f in [OemFamily.realme, OemFamily.oppo, OemFamily.oneplus, OemFamily.samsung,
        OemFamily.transsion, OemFamily.nearStock]) {
        expect(oemSteps(f), isNot(contains(OemStepId.lockPopups)), reason: '$f');
      }
    });

    test('opens the native "lock_popups" screen (MIUI Other permissions / vivo permissions)', () {
      expect(OemStepId.lockPopups.nativeStep, 'lock_popups');
      expect(OemStepId.lockPopups.checkable, isFalse, reason: 'only Xiaomi can report it');
    });
  });

  group('what the phone reports', () {
    test('MIUI says allowed -> OK; says blocked -> Missing (never "confirmed" away)', () {
      expect(popupsRow(xiaomi(popups: true)).state, RingCheckState.ok);
      expect(popupsRow(xiaomi(popups: false)).state, RingCheckState.missing);
      expect(popupsRow(xiaomi(popups: false), confirmed: {'oem_lockPopups'}).state,
          RingCheckState.missing, reason: 'the phone says no: a tap on "done" cannot hide it');
    });

    test('unknown (vivo, Android One Xiaomi) -> Check until the person confirms', () {
      final vivo = const OemInfo(manufacturer: 'vivo', brand: 'vivo', sdkInt: 33);
      expect(popupsRow(vivo).state, RingCheckState.check);
      expect(popupsRow(vivo, confirmed: {'oem_lockPopups'}).state, RingCheckState.ok);
    });

    test('the native map carries it', () {
      expect(OemInfo.fromMap({'manufacturer': 'Xiaomi', 'lockPopups': false}).lockPopups, isFalse);
      expect(OemInfo.fromMap({'manufacturer': 'Xiaomi'}).lockPopups, isNull);
      expect(oemStepKnown(OemStepId.lockPopups, xiaomi(popups: true)), isTrue);
      expect(oemStepKnown(OemStepId.autostart, xiaomi(popups: true)), isNull);
    });

    test('a Xiaomi with pop-ups blocked needs attention (the checklist / after-call offer)', () {
      final rows = ringCheckRows(RingFacts(
          notifications: true, callChannel: true, fullScreen: true, oem: xiaomi(popups: false),
          confirmed: const {'oem_autostart', 'oem_oemBattery', 'oem_lockRecent'}));
      expect(ringNeedsAttention(rows), isTrue);
    });
  });
}

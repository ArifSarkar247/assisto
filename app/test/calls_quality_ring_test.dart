// calls-quality (owner 6 Dec: ring delivery PER BRAND): the ring-setup
// checklist is offered again at the RIGHT moment — right after the person's
// first call — on a phone that still misses a ring setting (realme / OPPO /
// vivo / Xiaomi / Samsung / Infinix / Tecno / itel autostart + battery steps,
// notifications, the Calls channel, Android 14 full-screen). Once only.
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/calls/ring_checklist.dart';
import 'package:assisto/services/oem_guide.dart';

class _Phone implements RingCheckNative {
  _Phone(this.info, {this.notif = true, this.channel = true, this.fsi = true});
  OemInfo? info;
  bool? notif, channel, fsi;
  @override
  Future<bool?> notificationsEnabled() async => notif;
  @override
  Future<bool?> callChannelOk() async => channel;
  @override
  Future<bool?> canFullScreen() async => fsi;
  @override
  Future<OemInfo?> oemInfo() async => info;
  @override
  Future<bool> fixNotifications() async => true;
  @override
  Future<bool> fixCallChannel() async => true;
  @override
  Future<bool> fixFullScreen() async => true;
  @override
  Future<OemOpen> openOemStep(String nativeStep) async => OemOpen.oem;
}

OemInfo phone(String make, String brand) => OemInfo(
    manufacturer: make, brand: brand, model: 'X', sdkInt: 34, release: '14',
    batteryOptIgnored: false, bgRestricted: false);

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    RingChecklist.isAndroid = () => true;
  });

  for (final (make, brand) in [
    ('realme', 'realme'), ('OPPO', 'OPPO'), ('vivo', 'vivo'), ('Xiaomi', 'Redmi'),
    ('samsung', 'samsung'), ('INFINIX MOBILITY LIMITED', 'Infinix'),
    ('TECNO MOBILE LIMITED', 'TECNO'), ('itel', 'itel'),
  ]) {
    test('$brand: after the first call the checklist is offered once (steps not done yet)', () async {
      final n = _Phone(phone(make, brand));
      expect(await RingCheckGate.shouldOfferAfterCall(using: n), isTrue);
      expect(await RingCheckGate.shouldOfferAfterCall(using: n), isFalse, reason: 'once per install');
    });
  }

  test('nothing missing (all steps confirmed, permissions on): no offer', () async {
    final n = _Phone(const OemInfo(
        manufacturer: 'realme', brand: 'realme', model: 'X', sdkInt: 34, release: '14',
        batteryOptIgnored: true, bgRestricted: false)); // battery step checkable + done
    final rows = await RingChecklist.refresh(using: n);
    for (final r in rows) {
      await RingChecklist.setConfirmed(r.key, true);
    }
    expect(await RingCheckGate.shouldOfferAfterCall(using: n), isFalse);
  });

  test('notifications off on any phone: offered', () async {
    final n = _Phone(phone('Google', 'google'), notif: false);
    expect(await RingCheckGate.shouldOfferAfterCall(using: n), isTrue);
  });

  test('the phone could not be read: not offered now, asked after a later call', () async {
    final n = _Phone(null, notif: null, channel: null, fsi: null);
    expect(await RingCheckGate.shouldOfferAfterCall(using: n), isFalse);
    n
      ..info = phone('vivo', 'vivo')
      ..notif = true;
    expect(await RingCheckGate.shouldOfferAfterCall(using: n), isTrue);
  });

  test('not Android / not armed: never', () async {
    RingChecklist.isAndroid = () => false;
    expect(await RingCheckGate.shouldOfferAfterCall(using: _Phone(phone('realme', 'realme'))), isFalse);
    expect(RingCheckGate.armed, isFalse, reason: 'only main.dart arms it (tests / E2E harness stay quiet)');
  });
}

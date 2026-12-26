// tl2: EEA consent debug geography only for LISTED UMP test devices — never
// for a real user. The server holds the allow-list and matches the phone's
// hashed id (backend/web/tests_l3_ump.py); these tests prove the app side:
//  * the hash is sent only when the server asks (consent_debug_probe);
//  * a non-listed phone never reaches UMP with debugEea=true;
//  * debugEea without a test-device list is ignored (Google would apply it to
//    nobody, but we never even send it).
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/ads/ads_service.dart';
import 'package:assisto/ads/consent.dart';
import 'package:assisto/api.dart';
import 'package:assisto/models.dart';
import 'package:assisto/state.dart';

const _listed = '33BE2250B43518CCDA7DE426D04EE231';
const _other = '0123456789ABCDEF0123456789ABCDEF';

/// Mirrors backend core/logic/ads.py ump_debug_for with the switch ON and
/// [_listed] in Integrations -> AdMob -> UMP test device IDs.
class _Api extends ApiClient {
  _Api({this.switchOn = true}) {
    token = 't';
  }
  final bool switchOn;
  final paths = <String>[];

  @override
  Future<Map<String, dynamic>> getJson(String path) async {
    paths.add(path);
    final q = Uri.parse('https://x$path').queryParameters['ump_device'] ?? '';
    final hit = switchOn && q.toUpperCase() == _listed;
    return {
      'configured': false,
      'app_id': '',
      'units': const {},
      'plan': 'free',
      'paid': false,
      'consent_debug_eea': hit,
      'consent_test_devices': hit ? [_listed] : const <String>[],
      'consent_debug_probe': switchOn && q.isEmpty,
    };
  }
}

AppState _app(_Api api) {
  final app = AppState();
  app.api = api;
  app.user = AppUser(
      id: 1, name: 'A', phone: '0', email: '', autonomyLevel: 2, language: 'en');
  app.loading = false;
  return app;
}

void main() {
  final c = AdConsent.instance;
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    AdsService.instance.resetForTest();
    c.resetForTest();
  });

  group('applyServerConfig (defence in depth)', () {
    test('debug EEA without a test-device list is ignored', () {
      c.applyServerConfig({'consent_debug_eea': true, 'consent_test_devices': []});
      expect(c.debugEea, isFalse);
      expect(c.testDeviceIds, isEmpty);
      c.applyServerConfig({'consent_debug_eea': true});
      expect(c.debugEea, isFalse);
    });

    test('this phone known and NOT listed -> never debug, no ids', () {
      c.deviceHash = _other;
      c.applyServerConfig({
        'consent_debug_eea': true,
        'consent_test_devices': [_listed],
      });
      expect(c.debugEea, isFalse);
      expect(c.testDeviceIds, isEmpty);
    });

    test('this phone listed (any case) -> debug with the list', () {
      c.deviceHash = _listed.toLowerCase();
      c.applyServerConfig({
        'consent_debug_eea': true,
        'consent_test_devices': [_listed],
      });
      expect(c.debugEea, isTrue);
      expect(c.testDeviceIds, [_listed]);
    });

    test('switch off -> nothing', () {
      c.deviceHash = _listed;
      c.applyServerConfig({'consent_debug_eea': false, 'consent_test_devices': [_listed]});
      expect(c.debugEea, isFalse);
      expect(c.testDeviceIds, isEmpty);
    });
  });

  group('/ads/config probe (server-side allow-list)', () {
    test('switch off: the hash is never read nor sent', () async {
      var asked = 0;
      AdsService.instance.debugUmpDeviceHash = () async {
        asked++;
        return _listed;
      };
      final api = _Api(switchOn: false);
      await AdsService.instance.configFor(_app(api));
      expect(api.paths, ['/ads/config']);
      expect(asked, 0);
      expect(c.debugEea, isFalse);
    });

    test('a non-listed phone (a real user) never gets EEA debug', () async {
      AdsService.instance.debugUmpDeviceHash = () async => _other;
      final api = _Api();
      await AdsService.instance.configFor(_app(api));
      expect(api.paths, ['/ads/config', '/ads/config?ump_device=$_other']);
      expect(c.debugEea, isFalse);
      expect(c.testDeviceIds, isEmpty);
    });

    test('hash unknown (no native) -> asks once, no debug', () async {
      AdsService.instance.debugUmpDeviceHash = () async => '';
      final api = _Api();
      await AdsService.instance.configFor(_app(api));
      expect(api.paths, ['/ads/config']);
      expect(c.debugEea, isFalse);
    });

    test('the listed test phone gets debug EEA with only its own id', () async {
      AdsService.instance.debugUmpDeviceHash = () async => _listed;
      final api = _Api();
      await AdsService.instance.configFor(_app(api));
      expect(api.paths.last, '/ads/config?ump_device=$_listed');
      expect(c.debugEea, isTrue);
      expect(c.testDeviceIds, [_listed]);
    });
  });
}

// linkchan (board row 50) — "log out a linked phone" must end that phone's
// session AT ONCE, not at its next app start. Before: the linked phone kept
// showing My Circle (its poll got 401 every few seconds and nothing happened)
// until the app was killed and reopened, and its decrypted message copies
// stayed on the phone after the sign-out.
//
// Now: a 401 on any call carrying THIS session's token -> /me -> a server
// "revoked" signs out + wipes the decrypted caches; a 401 for another token,
// a Wi-Fi-portal 401 (no server JSON) or a 403 changes nothing.
import 'dart:async';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/api.dart';
import 'package:assisto/crypto/plain_cache.dart';
import 'package:assisto/models.dart';
import 'package:assisto/offline/net_status.dart';
import 'package:assisto/security/secret_store.dart';
import 'package:assisto/state.dart';

class _Api extends ApiClient {
  _Api(this.answer);
  Future<AppUser> Function() answer;
  int meCalls = 0;
  @override
  Future<List<Map<String, dynamic>>> listMemory() async => [];
  @override
  Future<AppUser> me() {
    meCalls++;
    return answer();
  }
}

Future<void> _until(bool Function() cond, {int ms = 4000}) async {
  final end = DateTime.now().add(Duration(milliseconds: ms));
  while (!cond() && DateTime.now().isBefore(end)) {
    await Future<void>.delayed(const Duration(milliseconds: 20));
  }
}

final _rahim = AppUser(id: 7, name: 'Rahim', autonomyLevel: 2, language: 'bn');
final _revoked = ApiException('Invalid token.', 401, null, null, {'detail': 'Invalid token.'});

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() {
    NetStatus.instance.resetForTest();
    SharedPreferences.setMockInitialValues({'onboarded': true, 'own_guard_uid': 7});
    FlutterSecureStorage.setMockInitialValues({'token': 'tok-linked'});
  });

  group('NetWatchClient', () {
    test('a 401 on a signed-in request is reported with its own token', () async {
      final seen = <String>[];
      NetStatus.instance.onAuthRejected = seen.add;
      var code = 401;
      final c = NetWatchClient(MockClient((_) async => http.Response('{"detail":"x"}', code)));
      await c.get(Uri.parse('https://x.test/a'), headers: {'Authorization': 'Token abc'});
      await c.get(Uri.parse('https://x.test/a')); // no token: a sign-in page, not a revoke
      code = 403;
      await c.get(Uri.parse('https://x.test/a'), headers: {'Authorization': 'Token abc'});
      expect(seen, ['Token abc']);
    });
  });

  group('the main phone logged this phone out', () {
    Future<AppState> signedIn(Future<AppUser> Function() me) async {
      final app = AppState()..api = _Api(me);
      await app.init();
      await _until(() => app.user?.name == 'Rahim');
      expect(app.loggedIn, isTrue);
      return app;
    }

    test('the next 401 signs out at once and wipes the decrypted copies', () async {
      var gone = false;
      final app = await signedIn(() async => gone ? throw _revoked : _rahim);
      // this phone had decrypted (and cached) a message
      await PlainCache.instance.warm(7);
      PlainCache.instance.put('101', 'আজ বিকেলে আসছি');
      await PlainCache.instance.persist();
      expect(await SecretStore.instance.read('e2_plain_cache_v1_7'), isNotNull);

      gone = true; // the main phone tapped "Log out" for this phone
      NetStatus.instance.reportAuthRejected('Token tok-linked'); // e.g. the poll's 401
      await _until(() => !app.loggedIn);
      expect(app.loggedIn, isFalse, reason: 'signed out without an app restart');
      for (var i = 0; i < 100 && await SecretStore.instance.read('token') != null; i++) {
        await Future<void>.delayed(const Duration(milliseconds: 30));
      }
      expect(await SecretStore.instance.read('token'), isNull);
      await _until(() => PlainCache.instance.length == 0);
      expect(PlainCache.instance.get('101'), isNull);
      for (var i = 0;
          i < 100 && await SecretStore.instance.read('e2_plain_cache_v1_7') != null;
          i++) {
        await Future<void>.delayed(const Duration(milliseconds: 30));
      }
      expect(await SecretStore.instance.read('e2_plain_cache_v1_7'), isNull,
          reason: 'no decrypted message text left on the logged-out phone');
    });

    test('a 401 for ANOTHER token (an old cleanup client) is ignored', () async {
      final api = _Api(() async => _rahim);
      final app = AppState()..api = api;
      await app.init();
      await _until(() => app.user?.name == 'Rahim');
      final before = api.meCalls;
      NetStatus.instance.reportAuthRejected('Token some-old-token');
      await Future<void>.delayed(const Duration(milliseconds: 200));
      expect(api.meCalls, before);
      expect(app.loggedIn, isTrue);
    });

    test('a 401 that is not a revoke (e.g. a wrong PIN) keeps the session', () async {
      final api = _Api(() async => _rahim);
      final app = AppState()..api = api;
      await app.init();
      await _until(() => app.user?.name == 'Rahim');
      final before = api.meCalls;
      NetStatus.instance.reportAuthRejected('Token tok-linked');
      await _until(() => api.meCalls > before);
      expect(api.meCalls, before + 1, reason: 'one /me check');
      // a burst of 401s within 10 s = still one check
      NetStatus.instance.reportAuthRejected('Token tok-linked');
      NetStatus.instance.reportAuthRejected('Token tok-linked');
      await Future<void>.delayed(const Duration(milliseconds: 200));
      expect(api.meCalls, before + 1);
      expect(app.loggedIn, isTrue);
    });
  });
}

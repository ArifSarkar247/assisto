// rel-39 — Document vault reliability (board row 39), the phone side:
//   * the open vault locks again after the app sat in the background (and a
//     camera / share hand-off from inside the vault does not count);
//   * a damaged PIN slot is "wrong", never a crash / endless spinner;
//   * a fingerprint unlock ends the wrong-PIN run;
//   * the expiry badge counts calendar days like the server push;
//   * a failed upload says why in the user's words, never the raw exception;
//   * a new recovery code is shown only when the server holds its wrap (else
//     the old code stays in force);
//   * plaintext share / "open with" copies never outlive their use.
import 'dart:io';
import 'dart:math';
import 'dart:typed_data';

import 'package:assisto/api.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/messaging/chat_lock.dart' show ChatLockAuth;
import 'package:assisto/models.dart';
import 'package:assisto/photo_studio/ps_engines.dart' show SecureScreen;
import 'package:assisto/screens/vault_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/vault/vault_api.dart';
import 'package:assisto/vault/vault_e2e.dart';
import 'package:assisto/vault/vault_e2e_api.dart';
import 'package:assisto/vault/vault_lock.dart';
import 'package:assisto/vault/vault_offline.dart';
import 'package:assisto/vault/vault_temp.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:provider/provider.dart';

import 'p3docs_fakes.dart';

const pin = '482173';

class _NoSecure implements SecureScreen {
  @override
  Future<bool> enable() async => true;
  @override
  Future<void> disable() async {}
}

class _Vault implements VaultBackend {
  @override
  Future<Map<String, dynamic>> recoveryStatus() async =>
      {'ok': true, 'sms': false, 'email': false, 'password': true, 'any': true};
  @override
  Future<Map<String, dynamic>> recoveryVerify(Map<String, dynamic> body) async => {'ok': true};
  @override
  Future<void> setExpiryAlerts(int docId, bool on) async {}
}

class _Api extends ApiClient {
  _Api() {
    token = 't';
  }
  @override
  Future<List<Map<String, dynamic>>> listDocuments() async => [];
}

class _FailingE2E extends FakeE2E {
  @override
  Future<void> putRecovery(String wrap) async => throw const SocketException('offline');
}

Future<Directory> _noTempDir() async => throw const FileSystemException('no temp dir in tests');

AppLocalizations get _en => lookupAppLocalizations(const Locale('en'));

void main() {
  group('PIN slot + fingerprint', () {
    test('a damaged PIN hash is "wrong", never a crash', () async {
      final kv = MemoryKv();
      final lock = VaultLock(kv: kv, iterations: 10);
      await lock.setPin(pin);
      kv.values[VaultSlots.pinHash] = 'v1\$10\$@@not-base64@@\$!!';
      expect(await lock.check(pin), PinCheck.wrong);
      kv.values[VaultSlots.pinHash] = 'v1\$10\$AAAA\$';
      expect(await lock.check(pin), PinCheck.wrong);
    });

    test('fingerprint ends the wrong-PIN run: 5 slips + fingerprint + 1 slip is not a lock-out', () async {
      var now = DateTime(2026, 12, 23, 12);
      final lock = VaultLock(kv: MemoryKv(), iterations: 10, clock: () => now);
      await lock.setPin(pin);
      for (var i = 0; i < VaultLock.freeTries - 1; i++) {
        expect(await lock.check('000000'), PinCheck.wrong);
      }
      await lock.resetFails(); // what the fingerprint unlock now does
      expect(await lock.check('000000'), PinCheck.wrong);
      expect(await lock.triesLeftBeforeLockout(), VaultLock.freeTries - 1);
      // without the reset the same run locks out (the guard still works)
      for (var i = 0; i < VaultLock.freeTries - 1; i++) {
        await lock.check('000000');
      }
      expect(await lock.lockedFor(), isNotNull);
      now = now.add(const Duration(minutes: 20));
      expect(await lock.check(pin), PinCheck.ok);
    });
  });

  group('expiry badge days', () {
    test('calendar days like the server push', () {
      final at1500 = DateTime(2026, 12, 23, 15);
      expect(vaultDaysLeft(DateTime.parse('2026-12-26'), at1500), 3);
      expect(vaultDaysLeft(DateTime.parse('2026-12-23'), at1500), 0);
      expect(vaultDaysLeft(DateTime.parse('2026-12-22'), at1500), -1);
      expect(vaultDaysLeft(DateTime.parse('2027-01-01'), DateTime(2026, 12, 31, 23, 59)), 1);
      // across a leap day
      expect(vaultDaysLeft(DateTime.parse('2028-03-01'), DateTime(2028, 2, 28, 1)), 2);
    });
  });

  group('upload failure text', () {
    test('no internet / storage full / our server / other — never the raw exception', () {
      final t = _en;
      expect(vaultUploadFailText(t, const SocketException('x')), t.vaultNeedInternet);
      expect(vaultUploadFailText(t, http.ClientException('x')), t.vaultNeedInternet);
      expect(vaultUploadFailText(t, ApiException('Document upload failed (413)', 413)), t.storageFullBody);
      expect(vaultUploadFailText(t, ApiException('Document upload failed (500)', 500)), t.m3ErrServer);
      final other = vaultUploadFailText(t, ApiException('Document upload failed (400)', 400));
      expect(other, t.saveFailed);
      for (final e in [ApiException('Document upload failed (400)', 400), const SocketException('s')]) {
        expect(vaultUploadFailText(t, e).contains('Exception'), isFalse);
        expect(vaultUploadFailText(t, e).contains('('), isFalse);
      }
    });
  });

  group('recovery code honesty (end-to-end lock open)', () {
    late VaultE2E ring;
    late VaultLock lock;
    setUp(() async {
      ring = VaultE2E(kv: MemoryKv(), pinIters: 1000, codeIters: 1000, rng: Random(7));
      await ring.setUp(pin);
      lock = VaultLock(kv: MemoryKv(), iterations: 10);
    });

    test('server store fails -> no code shown, the OLD code still works for both', () async {
      final old = (await makeVaultRecoveryCode(lock, FakeE2E(), keyring: ring))!;
      final oldWrap = await ring.kv.read(E2ESlots.recLocal);
      expect(await makeVaultRecoveryCode(lock, _FailingE2E(), keyring: ring), isNull);
      expect(await ring.kv.read(E2ESlots.recLocal), oldWrap);
      ring.lock();
      expect(await ring.unlockWithLocalRecovery(old), isTrue); // documents
      expect(await lock.useRecoveryCode(old), PinCheck.ok); // PIN reset
    });

    test('server stores it -> the new code is shown and works; the server wrap is new', () async {
      final be = FakeE2E();
      final code = (await makeVaultRecoveryCode(lock, be, keyring: ring))!;
      expect(be.recovery, isNotNull);
      ring.lock();
      expect(await ring.unlockWithLocalRecovery(code), isTrue);
      expect(await lock.useRecoveryCode(code), PinCheck.ok);
    });

    test('lock off (key closed) -> the phone-only code, as before', () async {
      ring.lock();
      final be = _FailingE2E();
      final code = await makeVaultRecoveryCode(lock, be, keyring: ring);
      expect(code, isNotNull);
      expect(await lock.useRecoveryCode(code!), PinCheck.ok);
    });
  });

  group('plaintext copies', () {
    late Directory dir;
    setUp(() async {
      dir = await Directory.systemTemp.createTemp('rel39_');
      VaultTemp.baseDir = () async => dir;
    });
    tearDown(() async {
      VaultTemp.baseDir = _noTempDir;
      if (dir.existsSync()) await dir.delete(recursive: true);
    });

    test('write -> real extension, discard deletes; sweep clears the folder + old loose copies only', () async {
      final jpg = Uint8List.fromList([0xff, 0xd8, 0xff, 1, 2, 3]);
      final f = await VaultTemp.write('vault_share_7', jpg, 'image/jpeg');
      expect(f.path.endsWith('.jpg'), isTrue);
      expect(f.existsSync(), isTrue);
      await VaultTemp.discard(f.path);
      expect(f.existsSync(), isFalse);
      await VaultTemp.write('vault_view', jpg, 'application/pdf');
      File('${dir.path}/vault_12.jpg').writeAsBytesSync(jpg); // older builds
      File('${dir.path}/vault_view_1734950000000').writeAsBytesSync(jpg);
      final keep = File('${dir.path}/other_cache.png')..writeAsBytesSync(jpg);
      expect(await VaultTemp.sweep(), 3);
      expect(Directory('${dir.path}/${VaultTemp.folder}').listSync(), isEmpty);
      expect(File('${dir.path}/vault_12.jpg').existsSync(), isFalse);
      expect(File('${dir.path}/vault_view_1734950000000').existsSync(), isFalse);
      expect(keep.existsSync(), isTrue);
    });

    test('a picked photo is deleted only when it is inside the app cache', () async {
      final inCache = File('${dir.path}/image_picker_123.jpg')..writeAsBytesSync([1]);
      final outside = await Directory.systemTemp.createTemp('rel39_gallery_');
      final original = File('${outside.path}/DCIM_1.jpg')..writeAsBytesSync([1]);
      await VaultTemp.discardPicked(inCache.path);
      await VaultTemp.discardPicked(original.path);
      expect(inCache.existsSync(), isFalse);
      expect(original.existsSync(), isTrue);
      await outside.delete(recursive: true);
    });
  });

  group('re-lock after the background', () {
    late DateTime now;
    late Directory dir;
    setUp(() async {
      now = DateTime(2026, 12, 23, 12);
      VaultScreen.clock = () => now;
      ChatLockAuth.biometric = (_) async => null;
      VaultE2E.instance = VaultE2E(kv: MemoryKv());
      VaultTemp.baseDir = _noTempDir; // the screen's sweep: no real disk here
      dir = await Directory.systemTemp.createTemp('rel39_off_');
    });
    tearDown(() async {
      VaultScreen.clock = DateTime.now;
      if (dir.existsSync()) await dir.delete(recursive: true);
    });

    Future<void> pumpOpenVault(WidgetTester tester) async {
      final lock = VaultLock(kv: MemoryKv(), iterations: 10);
      await tester.runAsync(() => lock.setPin(pin));
      final app = AppState();
      app.api = _Api();
      app.user = AppUser(id: 1, name: 'A', phone: '0', email: '', autonomyLevel: 2, language: 'en');
      app.loading = false;
      await tester.pumpWidget(ChangeNotifierProvider<AppState>.value(
        value: app,
        child: MaterialApp(
          locale: const Locale('en'),
          localizationsDelegates: const [
            AppLocalizations.delegate,
            GlobalMaterialLocalizations.delegate,
            GlobalWidgetsLocalizations.delegate,
            GlobalCupertinoLocalizations.delegate,
          ],
          supportedLocales: AppLocalizations.supportedLocales,
          home: VaultScreen(
              lock: lock,
              offline: VaultOffline(kv: MemoryKv(), dir: () async => dir),
              backend: _Vault(),
              secure: _NoSecure()),
        ),
      ));
      await tester.pumpAndSettle();
      expect(find.byKey(const Key('vault_pin')), findsOneWidget);
      await tester.enterText(find.byKey(const Key('vault_pin')), pin);
      await tester.tap(find.byKey(const Key('vault_pin_submit')));
      await tester.pumpAndSettle();
      expect(find.byKey(const Key('vault_pin')), findsNothing, reason: 'the vault opened');
    }

    void away(WidgetTester tester) {
      for (final s in [AppLifecycleState.inactive, AppLifecycleState.hidden, AppLifecycleState.paused]) {
        tester.binding.handleAppLifecycleStateChanged(s);
      }
    }

    void back(WidgetTester tester) {
      for (final s in [AppLifecycleState.hidden, AppLifecycleState.inactive, AppLifecycleState.resumed]) {
        tester.binding.handleAppLifecycleStateChanged(s);
      }
    }

    testWidgets('a minute in the background -> the PIN screen again', (tester) async {
      await pumpOpenVault(tester);
      away(tester);
      now = now.add(const Duration(seconds: 61));
      back(tester);
      await tester.pumpAndSettle();
      expect(find.byKey(const Key('vault_pin')), findsOneWidget);
      expect(VaultE2E.instance.unlocked, isFalse);
    });

    testWidgets('a short trip away keeps it open', (tester) async {
      await pumpOpenVault(tester);
      away(tester);
      now = now.add(const Duration(seconds: 20));
      back(tester);
      await tester.pumpAndSettle();
      expect(find.byKey(const Key('vault_pin')), findsNothing);
    });

    testWidgets('a camera / share hand-off from the vault does not re-lock it', (tester) async {
      await pumpOpenVault(tester);
      var done = false;
      final trip = VaultScreen.handoff(() async {
        away(tester);
        now = now.add(const Duration(minutes: 3));
        back(tester);
        done = true;
      });
      await tester.pumpAndSettle();
      await trip;
      expect(done, isTrue);
      expect(find.byKey(const Key('vault_pin')), findsNothing);
    });
  });
}

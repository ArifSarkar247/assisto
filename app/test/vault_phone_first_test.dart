// vault-phone-first (owner decision 017, 25 Dec): files encrypted on the
// phone; backup OFF = nothing uploaded; backup ON = only end-to-end sealed
// blobs leave (passphrase model, restore on a new phone); "move my documents
// to this phone" never deletes a server copy without the user's confirm (and
// never when the phone's copy does not re-check); renewal reminders are
// computed + scheduled on the phone with no network at all.
// Made-up data only.
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:assisto/api.dart';
import 'package:assisto/crypto/key_backup.dart' show KdfParams;
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/messaging/chat_lock.dart' show ChatLockAuth;
import 'package:assisto/models.dart';
import 'package:assisto/photo_studio/ps_engines.dart' show SecureScreen;
import 'package:assisto/screens/vault_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/theme.dart' show AssistoTheme, DsTokens;
import 'package:assisto/vault/vault_api.dart';
import 'package:assisto/vault/vault_backup.dart';
import 'package:assisto/vault/vault_e2e.dart';
import 'package:assisto/vault/vault_local.dart';
import 'package:assisto/vault/vault_lock.dart';
import 'package:assisto/vault/vault_move.dart';
import 'package:assisto/vault/vault_offline.dart';
import 'package:assisto/vault/vault_reminders.dart';
import 'package:assisto/vault/vault_temp.dart';
import 'package:crypto/crypto.dart' as hc;
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

const pin = '482173';
const marker = 'MADE-UP-NID-1990-0042';
final plainA = Uint8List.fromList([0xff, 0xd8, 0xff, 0xe0, ...utf8.encode(marker), ...List.filled(900, 7)]);
final plainB = Uint8List.fromList([0x25, 0x50, 0x44, 0x46, ...utf8.encode('$marker-B'), ...List.filled(300, 3)]);

bool containsBytes(List<int> hay, List<int> needle) {
  outer:
  for (var i = 0; i + needle.length <= hay.length; i++) {
    for (var j = 0; j < needle.length; j++) {
      if (hay[i + j] != needle[j]) continue outer;
    }
    return true;
  }
  return false;
}

String sha(List<int> b) => hc.sha256.convert(b).toString();

VaultLocal newLocal() => VaultLocal(kv: MemoryKv(), blobs: MemoryBlobStore(), useIsolate: false);

List<int> fastDerive(String pass, Uint8List salt, KdfParams p) =>
    hc.sha256.convert([...utf8.encode(pass), ...salt]).bytes;

VaultBackup newBackup() => VaultBackup(kv: MemoryKv(), derive: fastDerive);

class FakeBackupBackend implements VaultBackupBackend {
  final calls = <String>[];
  String? key;
  final docs = <int, ({String box, Uint8List? file})>{};
  var _next = 500;
  @override
  Future<void> putKey(String wrap) async {
    calls.add('putKey');
    key = wrap;
  }

  @override
  Future<String?> getKey() async {
    calls.add('getKey');
    return key;
  }

  @override
  Future<void> deleteKey() async {
    calls.add('deleteKey');
    key = null;
  }

  @override
  Future<int> uploadSealed(String box, Uint8List? file) async {
    calls.add('upload');
    final id = _next++;
    docs[id] = (box: box, file: file);
    return id;
  }

  @override
  Future<void> deleteDoc(int id) async {
    calls.add('delete:$id');
    docs.remove(id);
  }

  @override
  Future<List<Map<String, dynamic>>> sealedDocs() async {
    calls.add('list');
    return [
      for (final e in docs.entries)
        {
          'id': e.key,
          'e2e': true,
          'details': {'e2e': 1, 'box': e.value.box},
          'file_url': e.value.file == null ? null : '/api/v1/documents/${e.key}/file',
        },
    ];
  }

  @override
  Future<List<int>> download(int id) async {
    calls.add('download:$id');
    return docs[id]!.file!;
  }
}

class FakeMove implements VaultMoveBackend {
  FakeMove(this.docs, this.files);
  final List<Map<String, dynamic>> docs;
  final Map<int, List<int>> files;
  final movedCalls = <(int, String)>[];
  bool offline = false;
  @override
  Future<List<Map<String, dynamic>>> serverDocs() async {
    if (offline) throw const SocketException('offline');
    return docs;
  }

  @override
  Future<List<int>> download(int id) async => files[id]!;

  @override
  Future<bool> moved(int id, String sha256) async {
    movedCalls.add((id, sha256));
    // the server's own rule: hash must match its plain file
    final f = files[id];
    if (f != null && sha(f) != sha256) return false;
    docs.removeWhere((d) => d['id'] == id);
    return true;
  }
}

class FakeSink implements VaultReminderSink {
  final scheduled = <String, ({String title, String body, DateTime when})>{};
  final cancelled = <String>[];
  @override
  Future<void> schedule(String localId, String title, String body, DateTime when) async =>
      scheduled[localId] = (title: title, body: body, when: when);
  @override
  Future<void> cancel(String localId) async {
    cancelled.add(localId);
    scheduled.remove(localId);
  }
}

List<Map<String, dynamic>> serverDocs() => [
  {
    'id': 11,
    'title': 'Passport (made-up)',
    'doc_type': 'passport',
    'expiry_date': '2027-02-01',
    'note': '',
    'details': {'number': 'A0000042'},
    'expiry_alerts': true,
    'e2e': false,
    'file_url': '/api/v1/documents/11/file',
  },
  {
    'id': 12,
    'title': 'TIN (made-up)',
    'doc_type': 'other',
    'expiry_date': null,
    'note': 'x',
    'details': <String, dynamic>{},
    'e2e': false,
    'file_url': null,
  },
  {
    'id': 13,
    'title': '',
    'doc_type': 'other',
    'e2e': true,
    'details': {'e2e': 1, 'box': 'x'},
    'file_url': '/api/v1/documents/13/file',
  },
];

void main() {
  group('encryption on the phone', () {
    test('a saved file is ciphertext on disk and opens only to its bytes', () async {
      final blobs = MemoryBlobStore();
      final local = VaultLocal(kv: MemoryKv(), blobs: blobs, useIsolate: false);
      final d = await local.add({'title': 'NID made-up', 'doc_type': 'nid'}, plainA);
      expect(d, isNotNull);
      final raw = await local.rawFileForTest(d!['id'] as int);
      expect(raw, isNot(equals(plainA)));
      expect(containsBytes(raw!, utf8.encode(marker)), isFalse);
      expect(containsBytes(raw, plainA.sublist(0, 32)), isFalse);
      expect(await local.openFile(d['id'] as int), plainA);
      expect(d['sha256'], sha(plainA));
      expect(await local.verifiedSha(d['id'] as int), sha(plainA));
      // tampered on disk -> no bytes, no "verified" (the move flow then keeps
      // the server copy)
      raw[raw.length - 1] ^= 1;
      blobs.files['${d['id']}.bin'] = raw;
      expect(await local.openFile(d['id'] as int), isNull);
      expect(await local.verifiedSha(d['id'] as int), isNull);
    });

    test('details survive a restart (encrypted secret store index)', () async {
      final kv = MemoryKv();
      final blobs = MemoryBlobStore();
      final a = VaultLocal(kv: kv, blobs: blobs, useIsolate: false);
      await a.add({'title': 'Licence made-up', 'doc_type': 'licence', 'expiry_date': '2027-05-01'}, plainB);
      final b = VaultLocal(kv: kv, blobs: blobs, useIsolate: false);
      final l = await b.list();
      expect(l.single['title'], 'Licence made-up');
      expect(await b.openFile(l.single['id'] as int), plainB);
      // a second document never reuses an id
      final c = await b.add({'title': 'x'}, null);
      expect(c!['id'], isNot(l.single['id']));
    });
  });

  group('backup', () {
    test('backup OFF = nothing uploaded, no call at all', () async {
      final local = newLocal();
      await local.add({'title': 'NID made-up'}, plainA);
      await local.add({'title': 'TIN made-up'}, null);
      final fb = FakeBackupBackend();
      final backup = newBackup();
      expect(await backup.isOn(), isFalse);
      expect(await backup.sync(local, fb), 0);
      expect(fb.calls, isEmpty);
    });

    test('a short passphrase turns nothing on and sends nothing', () async {
      final fb = FakeBackupBackend();
      final backup = newBackup();
      await expectLater(backup.turnOn('short', fb), throwsArgumentError);
      expect(fb.calls, isEmpty);
      expect(await backup.isOn(), isFalse);
    });

    test('backup ON: only sealed blobs leave; a new phone restores with the passphrase', () async {
      const pass = 'made up words 7';
      final local = newLocal();
      await local.add({
        'title': 'NID made-up',
        'doc_type': 'nid',
        'expiry_date': '2027-01-10',
        'details': {'number': marker},
      }, plainA);
      await local.add({'title': 'TIN made-up', 'doc_type': 'other'}, null);
      final fb = FakeBackupBackend();
      final backup = newBackup();
      await backup.turnOn(pass, fb);
      final wrap = jsonDecode(utf8.decode(base64Decode(fb.key!))) as Map<String, dynamic>;
      expect(wrap['alg'], 'scrypt-c20p');
      expect(fb.key!.contains(pass), isFalse);
      expect(await backup.sync(local, fb), 2);
      expect(fb.docs.length, 2);
      for (final d in fb.docs.values) {
        final box = base64Decode(d.box);
        expect(utf8.decode(box.sublist(0, 4)), 'AVB1');
        expect(containsBytes(box, utf8.encode('NID made-up')), isFalse);
        expect(containsBytes(box, utf8.encode(marker)), isFalse);
        if (d.file != null) {
          expect(utf8.decode(d.file!.sublist(0, 4)), 'AVE1');
          expect(containsBytes(d.file!, utf8.encode(marker)), isFalse);
        }
      }
      // nothing new -> nothing uploaded again
      final before = fb.calls.where((c) => c == 'upload').length;
      expect(await backup.sync(local, fb), 0);
      expect(fb.calls.where((c) => c == 'upload').length, before);

      // a new phone
      final phone2 = newLocal();
      final b2 = newBackup();
      expect((await b2.restore('wrong passphrase', phone2, fb)).outcome, VaultRestoreOutcome.wrongPassphrase);
      expect(await phone2.list(), isEmpty);
      final r = await b2.restore(pass, phone2, fb);
      expect(r.outcome, VaultRestoreOutcome.restored);
      expect(r.restored, 2);
      final l = await phone2.list();
      final nid = l.firstWhere((d) => d['title'] == 'NID made-up');
      expect(nid['expiry_date'], '2027-01-10');
      expect(await phone2.openFile(nid['id'] as int), plainA);
    });

    test('turning OFF with "delete them" removes the server copies and the key', () async {
      final local = newLocal();
      await local.add({'title': 'NID made-up'}, plainA);
      final fb = FakeBackupBackend();
      final backup = newBackup();
      await backup.turnOn('made up words 7', fb);
      await backup.sync(local, fb);
      await backup.turnOff(local, fb, deleteServerCopies: true);
      expect(fb.docs, isEmpty);
      expect(fb.key, isNull);
      expect(await backup.isOn(), isFalse);
      fb.calls.clear();
      await local.add({'title': 'new one'}, plainB);
      expect(await backup.sync(local, fb), 0);
      expect(fb.calls, isEmpty);
    });
  });

  group('move to this phone', () {
    test('copies (checked), never deletes without the user\'s confirm', () async {
      final local = newLocal();
      final fm = FakeMove(serverDocs(), {11: plainA});
      final mv = VaultMove(local: local, backend: fm);
      final pend = await mv.pending();
      expect(pend.map((d) => d['id']), [11, 12]); // the e2e backup is not "moved"
      final res = await mv.copyAll(pend);
      expect(res.copied, [11, 12]);
      expect(res.failed, isEmpty);
      final copy = await local.bySource(11);
      expect(await local.openFile(copy!['id'] as int), plainA);
      expect(copy['details'], {'number': 'A0000042'});

      // no confirm -> no server call, nothing deleted
      expect(await mv.deleteServerCopies(res.copied, userConfirmed: false), isEmpty);
      expect(fm.movedCalls, isEmpty);
      expect(fm.docs.length, 3);

      // a second run never copies twice
      await mv.copyAll(await mv.pending());
      expect((await local.list()).length, 2);

      // confirmed -> deleted with the phone copy's hash
      final del = await mv.deleteServerCopies(res.copied, userConfirmed: true);
      expect(del, [11, 12]);
      expect(fm.movedCalls.first, (11, sha(plainA)));
      expect(fm.docs.map((d) => d['id']), [13]);
    });

    test('a broken phone copy keeps its server copy even after confirm', () async {
      final blobs = MemoryBlobStore();
      final local = VaultLocal(kv: MemoryKv(), blobs: blobs, useIsolate: false);
      final fm = FakeMove(serverDocs(), {11: plainA});
      final mv = VaultMove(local: local, backend: fm);
      final res = await mv.copyAll(await mv.pending());
      final copy = await local.bySource(11);
      final raw = blobs.files['${copy!['id']}.bin']!;
      raw[20] ^= 1;
      final del = await mv.deleteServerCopies(res.copied, userConfirmed: true);
      expect(del, [12]);
      expect(fm.movedCalls.map((m) => m.$1), [12]);
      expect(fm.docs.any((d) => d['id'] == 11), isTrue);
    });

    test('a failed download copies nothing and deletes nothing', () async {
      final local = newLocal();
      final fm = FakeMove(serverDocs(), {}); // 11's file can't be fetched
      final mv = VaultMove(local: local, backend: fm);
      final res = await mv.copyAll(await mv.pending());
      expect(res.failed, [11]);
      expect(await local.bySource(11), isNull);
      await mv.deleteServerCopies([11], userConfirmed: true);
      expect(fm.movedCalls, isEmpty);
    });
  });

  group('offline renewal reminders (computed on the phone)', () {
    final now = DateTime(2026, 12, 25, 10);
    final docs = <Map<String, dynamic>>[
      {'id': 1, 'title': 'Passport made-up', 'doc_type': 'passport', 'expiry_date': '2027-02-08'},
      {'id': 2, 'title': 'Off', 'doc_type': 'nid', 'expiry_date': '2027-01-01', 'expiry_alerts': false},
      {'id': 3, 'title': 'No date', 'doc_type': 'other'},
    ];

    test('stages still ahead, the switch respected', () {
      final plan = planVaultReminders(docs, now);
      expect(plan.map((r) => r.stage), [30, 7, 1, 0]); // 60 days before is past
      expect(plan.every((r) => r.docId == 1), isTrue);
      expect(plan.first.when, DateTime(2027, 1, 9, 9));
      expect(plan.last.when, DateTime(2027, 2, 8, 9));
    });

    test('scheduled on the phone, cancelled when the document goes; no title on the lock screen', () async {
      final sink = FakeSink();
      final r = VaultReminders(sink: sink, kv: MemoryKv());
      final n = await r.apply(docs, (x) => (title: 'Renewal reminder', body: '${x.docType}: ${x.stage}'), now: now);
      expect(n, 4);
      expect(sink.scheduled.length, 4);
      expect(sink.scheduled.values.any((v) => v.body.contains('Passport made-up')), isFalse);
      // same plan again -> nothing re-scheduled
      await r.apply(docs, (x) => (title: 't', body: 'b'), now: now);
      expect(sink.cancelled, isEmpty);
      // document deleted -> its alarms are cancelled
      await r.apply([docs[2]], (x) => (title: 't', body: 'b'), now: now);
      expect(sink.cancelled.length, 4);
      expect(sink.scheduled, isEmpty);
    });
  });

  group('owner 027 guards', () {
    test('only vault_move.dart talks to documents/<id>/moved', () {
      final hits = [
        for (final f in _libFiles())
          if (RegExp(r'''/moved['"]''').hasMatch(f.readAsStringSync())) f.path.replaceAll('\\', '/'),
      ];
      expect(hits, ['lib/vault/vault_move.dart']);
      final mv = _src('lib/vault/vault_move.dart');
      expect(RegExp(r"'confirm': true").allMatches(mv).length, 1);
    });

    test('backend.moved() is called only by deleteServerCopies, which needs userConfirmed', () {
      final callers = [
        for (final f in _libFiles())
          if (RegExp(r'\.moved\(').hasMatch(f.readAsStringSync())) f.path.replaceAll('\\', '/'),
      ];
      expect(callers, ['lib/vault/vault_move.dart']);
      final mv = _src('lib/vault/vault_move.dart');
      final del = mv.indexOf('Future<List<int>> deleteServerCopies(');
      expect(del, greaterThan(0));
      final call = mv.indexOf('backend.moved(');
      expect(call, greaterThan(del), reason: 'the only call sits inside deleteServerCopies');
      expect(mv.substring(del, call), contains('if (!userConfirmed) return const [];'));
    });

    test('userConfirmed: true only right after the user said yes on the confirm dialog', () {
      final uses = <String>[];
      for (final f in _libFiles()) {
        final s = f.readAsStringSync();
        for (final m in RegExp(r'deleteServerCopies\([^)]*userConfirmed:\s*true').allMatches(s)) {
          uses.add(f.path.replaceAll('\\', '/'));
          final before = s.substring(0, m.start);
          final dlg = before.lastIndexOf('showVaultDeleteServerDialog(');
          expect(dlg, greaterThan(0), reason: '${f.path}: no confirm dialog before');
          expect(before.substring(dlg), contains('if (!yes)'));
        }
      }
      expect(uses, ['lib/screens/vault_screen.dart']);
    });

    test('the delete button uses the danger style with readable contrast (light + dark)', () {
      final sheet = _src('lib/vault/vault_move_sheet.dart');
      final i = sheet.indexOf("Key('vault_move_delete_yes')");
      expect(sheet.substring(sheet.lastIndexOf('DsButton', i), i), startsWith('DsButton.danger('));
      double ratio(Color a, Color b) {
        final la = a.computeLuminance(), lb = b.computeLuminance();
        final hi = la > lb ? la : lb, lo = la > lb ? lb : la;
        return (hi + 0.05) / (lo + 0.05);
      }

      for (final th in [AssistoTheme.light, AssistoTheme.dark]) {
        final tk = th.extension<DsTokens>()!;
        expect(ratio(tk.dangerFill, tk.onDangerFill), greaterThanOrEqualTo(4.5), reason: '${th.brightness}');
      }
    });
  });

  group('the screen (phone-first switch on)', () {
    setUp(() {
      ChatLockAuth.biometric = (_) async => null;
      VaultE2E.instance = VaultE2E(kv: MemoryKv());
      VaultTemp.baseDir = () async => throw const FileSystemException('no temp dir in tests');
    });

    Future<void> pumpOpen(
      WidgetTester tester, {
      required VaultLocal local,
      required FakeMove move,
      required FakeBackupBackend fb,
      required FakeSink sink,
    }) async {
      final lock = VaultLock(kv: MemoryKv(), iterations: 10);
      await tester.runAsync(() => lock.setPin(pin));
      final app = AppState();
      app.api = _Api();
      app.user = AppUser(id: 1, name: 'A', phone: '0', email: '', autonomyLevel: 2, language: 'en');
      app.loading = false;
      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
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
              offline: VaultOffline(kv: MemoryKv(), dir: () async => throw const FileSystemException('x')),
              backend: _Vault(),
              secure: _NoSecure(),
              phoneFirst: true,
              local: local,
              moveBackend: move,
              backupBackend: fb,
              backup: newBackup(),
              reminderSink: sink,
              reminderKv: MemoryKv(),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.enterText(find.byKey(const Key('vault_pin')), pin);
      await tester.tap(find.byKey(const Key('vault_pin_submit')));
      await tester.pumpAndSettle();
    }

    testWidgets('offline: the phone\'s documents, renew card and reminders; nothing uploaded', (tester) async {
      final local = newLocal();
      final soon = DateTime.now().add(const Duration(days: 20));
      final ymd =
          '${soon.year.toString().padLeft(4, '0')}-${soon.month.toString().padLeft(2, '0')}-${soon.day.toString().padLeft(2, '0')}';
      await tester.runAsync(() async {
        await local.add({'title': 'Passport made-up', 'doc_type': 'passport', 'expiry_date': ymd}, plainA);
        await local.add({'title': 'Old NID made-up', 'doc_type': 'nid', 'expiry_date': '2020-01-01'}, null);
      });
      final move = FakeMove([], {})..offline = true;
      final fb = FakeBackupBackend();
      final sink = FakeSink();
      await pumpOpen(tester, local: local, move: move, fb: fb, sink: sink);
      expect(find.text('Passport made-up'), findsOneWidget);
      expect(find.text('Old NID made-up'), findsOneWidget);
      expect(find.byKey(const Key('vault_renew_card')), findsOneWidget);
      expect(find.byKey(const Key('vault_backup_card')), findsOneWidget);
      expect(find.byKey(const Key('vault_offline_banner')), findsNothing);
      expect(find.byKey(const Key('vault_move_sheet')), findsNothing);
      expect(sink.scheduled, isNotEmpty); // planned with no network
      expect(sink.scheduled.values.any((v) => v.body.contains('Passport made-up')), isFalse);
      expect(fb.calls, isEmpty); // backup off: nothing left
    });

    testWidgets('move prompt -> keep for now deletes nothing -> later confirm deletes + says so', (tester) async {
      final local = newLocal();
      final move = FakeMove(serverDocs(), {11: plainA});
      final fb = FakeBackupBackend();
      await pumpOpen(tester, local: local, move: move, fb: fb, sink: FakeSink());
      expect(find.byKey(const Key('vault_move_sheet')), findsOneWidget);
      // backup off -> the warning and the backup offer come FIRST (owner 027)
      expect(find.byKey(const Key('vault_move_no_backup_warn')), findsOneWidget);
      expect(find.byKey(const Key('vault_move_with_backup')), findsOneWidget);
      expect(find.byKey(const Key('vault_move_now')), findsNothing);
      await tester.ensureVisible(find.byKey(const Key('vault_move_without_backup')));
      await tester.tap(find.byKey(const Key('vault_move_without_backup')));
      await tester.pumpAndSettle();
      expect(find.byKey(const Key('vault_move_delete_dialog')), findsOneWidget);
      await tester.tap(find.byKey(const Key('vault_move_keep')));
      await tester.pumpAndSettle();
      expect(move.movedCalls, isEmpty); // never without confirm
      expect(move.docs.length, 3);
      expect(find.text('Passport (made-up)'), findsOneWidget); // the phone copy is listed
      expect(find.byKey(const Key('vault_move_pending')), findsOneWidget);
      // later: the card -> straight to the confirm (copies are already here)
      await tester.tap(find.byKey(const Key('vault_move_pending_go')));
      await tester.pumpAndSettle();
      expect(find.byKey(const Key('vault_move_sheet')), findsNothing);
      await tester.tap(find.byKey(const Key('vault_move_delete_yes')));
      await tester.pumpAndSettle();
      expect(move.movedCalls.map((m) => m.$1).toSet(), {11, 12});
      expect(find.byKey(const Key('vault_move_done_dialog')), findsOneWidget);
      expect(find.textContaining('Deleted the old server copies'), findsOneWidget);
      expect(fb.calls, isEmpty); // backup was never turned on
    });

    testWidgets('backup first: passphrase -> backup on -> move -> confirm still asked', (tester) async {
      final local = newLocal();
      final move = FakeMove(serverDocs(), {11: plainA});
      final fb = FakeBackupBackend();
      await pumpOpen(tester, local: local, move: move, fb: fb, sink: FakeSink());
      await tester.ensureVisible(find.byKey(const Key('vault_move_with_backup')));
      await tester.tap(find.byKey(const Key('vault_move_with_backup')));
      await tester.pumpAndSettle();
      expect(find.byKey(const Key('vault_pass_dialog')), findsOneWidget);
      await tester.enterText(find.byKey(const Key('vault_pass_1')), 'made up words 7');
      await tester.enterText(find.byKey(const Key('vault_pass_2')), 'made up words 7');
      await tester.tap(find.byKey(const Key('vault_pass_ok')));
      await tester.pumpAndSettle();
      expect(fb.key, isNotNull); // the backup is on
      expect(find.byKey(const Key('vault_move_delete_dialog')), findsOneWidget);
      expect(move.movedCalls, isEmpty); // still nothing deleted
      await tester.tap(find.byKey(const Key('vault_move_delete_yes')));
      await tester.pumpAndSettle();
      expect(move.movedCalls.map((m) => m.$1).toSet(), {11, 12});
      expect(find.textContaining('encrypted backup only you can open'), findsOneWidget);
    });

    testWidgets('backup offer cancelled -> nothing moves, nothing deleted', (tester) async {
      final local = newLocal();
      final move = FakeMove(serverDocs(), {11: plainA});
      await pumpOpen(tester, local: local, move: move, fb: FakeBackupBackend(), sink: FakeSink());
      await tester.ensureVisible(find.byKey(const Key('vault_move_with_backup')));
      await tester.tap(find.byKey(const Key('vault_move_with_backup')));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Cancel'));
      await tester.pumpAndSettle();
      expect(await tester.runAsync(() => local.list()), isEmpty);
      expect(move.movedCalls, isEmpty);
      expect(find.byKey(const Key('vault_move_pending')), findsOneWidget);
    });

    testWidgets('"Not now" moves nothing and deletes nothing', (tester) async {
      final local = newLocal();
      final move = FakeMove(serverDocs(), {11: plainA});
      await pumpOpen(tester, local: local, move: move, fb: FakeBackupBackend(), sink: FakeSink());
      await tester.tap(find.byKey(const Key('vault_move_not_now')));
      await tester.pumpAndSettle();
      expect(move.movedCalls, isEmpty);
      expect(await tester.runAsync(() => local.list()), isEmpty);
      expect(find.byKey(const Key('vault_move_pending')), findsOneWidget);
    });
  });
}

// owner 027: no code path other than the confirm on the move screen may ask
// the server to delete a copy (documents/<id>/moved with confirm:true).
String _src(String rel) => File(rel).readAsStringSync();

Iterable<File> _libFiles() =>
    Directory('lib').listSync(recursive: true).whereType<File>().where((f) => f.path.endsWith('.dart'));

class _NoSecure implements SecureScreen {
  @override
  Future<bool> enable() async => true;
  @override
  Future<void> disable() async {}
}

class _Vault implements VaultBackend {
  @override
  Future<Map<String, dynamic>> recoveryStatus() async => {'has_recovery_code': true, 'verified': true};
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

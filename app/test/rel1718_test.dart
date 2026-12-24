// rel-17-18 (24 Dec): reliability of board rows 17 (Personal Secretary) and
// 18 (after-call note + money from notifications). Each test failed before
// its fix:
//  * row 18 money: "Tk 500" and "Tk 500.00" of ONE payment (no TrxID) had
//    two dedupe keys -> auto-save wrote two khata entries;
//  * row 18 money: auto-save saved a payment while its review card was open
//    -> Save on the card wrote the same TrxID a second time;
//  * row 18 money: a fast double tap on Save wrote the payment twice;
//  * row 18 money: Notification access turned off in Android -> the review
//    page said "Nothing waiting" (nothing CAN arrive) instead of the truth;
//  * row 18 call note: a double tap on Confirm saved two reminders;
//  * rows 17/18 offline queue: a create whose answer was lost (timeout after
//    the server saved it) was sent again WITHOUT a key -> a second row; now
//    every retry carries the same Idempotency-Key;
//  * row 17 brief: a refresh that failed with the last brief on screen
//    failed silently (old brief looked current); a slow older load painted
//    over a newer one; a double tap on Done sent two PATCHes;
//  * row 17 pick-up: a double tap on Add made two meetings; a retry after
//    "could not save" now carries the same Idempotency-Key.
import 'dart:async';

import 'package:assisto/api.dart';
import 'package:assisto/db.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/models.dart';
import 'package:assisto/notiflisten/callmoney_screens.dart';
import 'package:assisto/notiflisten/callnote_drafts.dart';
import 'package:assisto/notiflisten/money_notif_parser.dart';
import 'package:assisto/notiflisten/notif_listen_channel.dart';
import 'package:assisto/notiflisten/notif_listen_service.dart';
import 'package:assisto/screens/pa/ps_pickup_sheet.dart';
import 'package:assisto/screens/pa/ps_today_screen.dart';
import 'package:assisto/state.dart';
import 'package:assisto/sync_repo.dart';
import 'package:assisto/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'callmoney_fake.dart';
import 'fake_api.dart';
import 'fake_psec.dart';

final _en = lookupAppLocalizations(const Locale('en'));

// ------------------------------------------------------------------ helpers
AppState _app(ApiClient api) {
  final s = AppState();
  s.api = api;
  api.token = 't';
  s.user = AppUser(
      id: 1, name: 'Arif', phone: '01700000000', email: '', autonomyLevel: 2, language: 'en');
  s.locale = const Locale('en');
  s.loading = false;
  s.accounts.items = [
    {'localId': 'a1', 'serverId': 41, 'pendingOp': 'none', 'data': {'name': 'bKash', 'acc_type': 'bkash'}},
    {'localId': 'a2', 'serverId': 42, 'pendingOp': 'none', 'data': {'name': 'Bank', 'acc_type': 'bank'}},
  ];
  s.txns.items = [];
  return s;
}

Widget _wrap(AppState s, Widget home) => ChangeNotifierProvider<AppState>.value(
      value: s,
      child: MaterialApp(
        locale: const Locale('en'),
        supportedLocales: AppLocalizations.supportedLocales,
        localizationsDelegates: const [
          AppLocalizations.delegate,
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        theme: AssistoTheme.light,
        home: home,
      ),
    );

Future<void> _settle(WidgetTester tester) async {
  for (var i = 0; i < 10; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

/// A bank alert without a TrxID, the SAME payment written two ways.
MoneyQueueItem _bankAlert(int id, String amount) => MoneyQueueItem(
    id: id,
    wallet: 'bank',
    kind: 'app',
    text: 'Your A/C ****5678 is credited with BDT $amount on 24-12-2026 10:15 for SALARY. Avl Bal: BDT 60,500.00',
    at: DateTime(2026, 12, 24, 10, 15, 40));

const _bkashText =
    'You have received Tk 1,500.00 from 01712345678. Fee Tk 0.00. Balance Tk 3,250.50. TrxID BK7Q2M9XAA at 24/12/2026 14:22';

// ------------------------------------------------------------------ fakes
class _MemDb implements LocalDb {
  final Map<String, Map<String, dynamic>> rows = {};

  @override
  Future<List<Map<String, dynamic>>> recAll(String entity) async => [
        for (final r in rows.values)
          if (r['entity'] == entity && r['pending_op'] != 'delete') Map.of(r)
      ];

  @override
  Future<List<Map<String, dynamic>>> recPending(String entity) async => [
        for (final r in rows.values)
          if (r['entity'] == entity && r['pending_op'] != 'none') Map.of(r)
      ];

  @override
  Future<void> recUpsert(String entity, Map<String, dynamic> row) async {
    rows['${row['local_id']}'] = {...row, 'entity': entity};
  }

  @override
  Future<void> recHardDelete(String entity, String localId) async {
    rows.remove(localId);
  }

  @override
  Future<void> recReplaceSynced(String entity, List<Map<String, dynamic>> server) async {
    rows.removeWhere((_, r) => r['entity'] == entity && r['pending_op'] == 'none');
    for (final row in server) {
      final busy = rows.values.any((r) =>
          r['entity'] == entity && r['server_id'] == row['server_id'] && r['pending_op'] != 'none');
      if (!busy) rows['${row['local_id']}'] = {...row, 'entity': entity};
    }
  }

  @override
  dynamic noSuchMethod(Invocation i) => super.noSuchMethod(i);
}

/// The server with the rel-17-18 Idempotency-Key rule. [loseNext]: the next
/// create IS saved, but its answer never reaches the phone (2G timeout).
class _IdemServer extends ApiClient {
  _IdemServer() {
    token = 't';
  }
  final server = <Map<String, dynamic>>[];
  final keys = <String>[];
  final byKey = <String, Map<String, dynamic>>{};
  bool loseNext = false;
  String? _key;
  var _next = 100;

  @override
  Future<Map<String, dynamic>> createItemOnce(String path, Map<String, dynamic> body, String key) {
    keys.add(key);
    _key = key;
    try {
      return createItem(path, body);
    } finally {
      _key = null;
    }
  }

  @override
  Future<Map<String, dynamic>> createItem(String path, Map<String, dynamic> body) async {
    final k = _key;
    _key = null;
    if (k != null && byKey[k] != null) return Map.of(byKey[k]!);
    final j = {...body, 'id': _next++};
    server.add(j);
    if (k != null) byKey[k] = j;
    if (loseNext) {
      loseNext = false;
      throw TimeoutException('the answer was lost on 2G');
    }
    return Map.of(j);
  }

  @override
  Future<List<Map<String, dynamic>>> listItems(String path) async =>
      [for (final s in server) Map.of(s)];
}

class _PsApi extends FakeApi {
  _PsApi() : super(mode: FakeMode.data, lang: 'en');
  bool failToday = false;
  Completer<void>? firstTodayGate;
  Map<String, dynamic>? firstTodayAnswer;
  int todayCalls = 0;
  Completer<void>? updateGate;
  Completer<void>? createGate;
  bool failNextCreate = false;
  final updates = <List<dynamic>>[];
  final creates = <List<dynamic>>[];
  final idemKeys = <String>[];

  @override
  Future<Map<String, dynamic>> getJson(String path) async {
    if (path.startsWith('/ps/today')) {
      todayCalls++;
      if (todayCalls == 1 && firstTodayGate != null) {
        await firstTodayGate!.future;
        return firstTodayAnswer ?? {'empty': true, 'sections': []};
      }
      if (failToday) throw ApiException('offline');
    }
    return super.getJson(path);
  }

  @override
  Future<void> updateItem(String path, int id, Map<String, dynamic> body) async {
    updates.add([path, id, body]);
    if (updateGate != null) await updateGate!.future;
  }

  @override
  Future<Map<String, dynamic>> createItemOnce(String path, Map<String, dynamic> body, String key) {
    idemKeys.add(key);
    return super.createItemOnce(path, body, key);
  }

  @override
  Future<Map<String, dynamic>> createItem(String path, Map<String, dynamic> body) async {
    creates.add([path, body]);
    if (createGate != null) await createGate!.future;
    if (failNextCreate) {
      failNextCreate = false;
      throw TimeoutException('lost');
    }
    return {'id': 99, ...body};
  }
}

void main() {
  tearDown(() => NotifListenService.writeTxnForTest = null);

  // ================================================================ row 18
  group('row 18: money from notifications', () {
    test('"Tk 500" and "Tk 500.00" of one payment share ONE dedupe key', () {
      final a = MoneyNotifParser.parse(_bankAlert(1, '500').text, wallet: 'bank');
      final b = MoneyNotifParser.parse(_bankAlert(2, '500.00').text, wallet: 'bank');
      final c = MoneyNotifParser.parse(_bankAlert(3, '৫০০.০০').text, wallet: 'bank');
      expect(a.ok && b.ok && c.ok, isTrue);
      expect(a.dedupeKey, b.dedupeKey);
      expect(c.dedupeKey, a.dedupeKey); // Bangla digits too
      // a different amount is a different payment
      final d = MoneyNotifParser.parse(_bankAlert(4, '500.50').text, wallet: 'bank');
      expect(d.dedupeKey, isNot(a.dedupeKey));
      expect(MoneyNotif.amountKey(1250.5), '1250.50');
    });

    test('auto-save: the same payment arriving twice (500 / 500.00) is ONE entry', () async {
      SharedPreferences.setMockInitialValues(
          {'cm_consent_money_v1': 'x', 'cm_money_on': true, 'cm_money_auto': true});
      final fake = FakeNotifBridge(queue: [_bankAlert(1, '500'), _bankAlert(2, '500.00')]);
      NotifListenChannel.instance = fake;
      final writes = <Map<String, dynamic>>[];
      NotifListenService.writeTxnForTest = (app, row) async => writes.add(row);
      final app = _app(FakeApi(mode: FakeMode.data, lang: 'en'));
      final n = await NotifListenService.autoSave(app, _en);
      expect(n, 1);
      expect(writes.length, 1);
      expect(writes.single['amount'], '500');
      expect(fake.done.toSet(), {1, 2}); // both handled, nothing left waiting
    });

    test('auto-save got it while the review card was open: Save writes nothing twice', () async {
      SharedPreferences.setMockInitialValues(
          {'cm_consent_money_v1': 'x', 'cm_money_on': true, 'cm_money_auto': true});
      final item = MoneyQueueItem(
          id: 7, wallet: 'bkash', kind: 'app', text: _bkashText, at: DateTime(2026, 12, 24, 14, 22));
      final fake = FakeNotifBridge(queue: [item]);
      NotifListenChannel.instance = fake;
      final writes = <Map<String, dynamic>>[];
      NotifListenService.writeTxnForTest = (app, row) async => writes.add(row);
      final app = _app(FakeApi(mode: FakeMode.data, lang: 'en'));
      final p = MoneyNotifParser.parse(item.text, wallet: 'bkash');
      expect(await NotifListenService.autoSave(app, _en), 1);
      // the review card (loaded before) is tapped now
      final ok = await NotifListenService.saveConfirmed(app, _en, p, 'income', queueId: 7);
      expect(ok, isTrue); // honest: it IS in the khata
      expect(writes.length, 1);
      // and two saves at the very same moment are one entry too
      SharedPreferences.setMockInitialValues({});
      writes.clear();
      await Future.wait([
        NotifListenService.saveConfirmed(app, _en, p, 'income', queueId: 7),
        NotifListenService.saveConfirmed(app, _en, p, 'income', queueId: 7),
      ]);
      expect(writes.length, 1);
    });

    testWidgets('review: a fast double tap on Save writes the payment once', (tester) async {
      SharedPreferences.setMockInitialValues({'cm_consent_money_v1': 'x', 'cm_money_on': true});
      NotifListenChannel.instance = FakeNotifBridge(
          st: const NotifListenStatus(available: true, granted: true), queue: [_bankAlert(5, '850')]);
      final gate = Completer<void>();
      final writes = <Map<String, dynamic>>[];
      NotifListenService.writeTxnForTest = (app, row) async {
        writes.add(row);
        await gate.future;
      };
      await tester.binding.setSurfaceSize(const Size(420, 1400));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      await tester.pumpWidget(
          _wrap(_app(FakeApi(mode: FakeMode.data, lang: 'en')), const MoneyNotifReviewScreen()));
      await _settle(tester);
      final save = find.byKey(const ValueKey('cmn_save_5'));
      expect(save, findsOneWidget);
      await tester.tap(save);
      await tester.tap(save); // same frame: the button is not disabled yet
      gate.complete();
      await _settle(tester);
      expect(writes.length, 1);
      expect(find.byKey(const ValueKey('cmn_row_5')), findsNothing);
    });

    testWidgets('review: Notification access off -> says so, not "Nothing waiting"', (tester) async {
      SharedPreferences.setMockInitialValues({'cm_consent_money_v1': 'x', 'cm_money_on': true});
      NotifListenChannel.instance =
          FakeNotifBridge(st: const NotifListenStatus(available: true, granted: false));
      await tester.pumpWidget(
          _wrap(_app(FakeApi(mode: FakeMode.data, lang: 'en')), const MoneyNotifReviewScreen()));
      await _settle(tester);
      expect(find.text(_en.clnAccessOff), findsOneWidget);
      expect(find.text(_en.clnAccessOffHelp), findsOneWidget);
      expect(find.text(_en.clnReviewEmpty), findsNothing);
      expect(find.byKey(const ValueKey('cmn_review_settings')), findsOneWidget);
    });

    testWidgets('review: access on and nothing waiting -> "Nothing waiting"', (tester) async {
      SharedPreferences.setMockInitialValues({'cm_consent_money_v1': 'x', 'cm_money_on': true});
      NotifListenChannel.instance =
          FakeNotifBridge(st: const NotifListenStatus(available: true, granted: true));
      await tester.pumpWidget(
          _wrap(_app(FakeApi(mode: FakeMode.data, lang: 'en')), const MoneyNotifReviewScreen()));
      await _settle(tester);
      expect(find.text(_en.clnReviewEmpty), findsOneWidget);
      expect(find.text(_en.clnAccessOff), findsNothing);
    });
  });

  group('row 18: after-call note', () {
    testWidgets('a double tap on Confirm saves ONE reminder', (tester) async {
      SharedPreferences.setMockInitialValues({});
      final gate = Completer<void>();
      final writes = <CallNoteDraft>[];
      await tester.binding.setSurfaceSize(const Size(420, 1400));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      await tester.pumpWidget(_wrap(
          _app(FakeApi(mode: FakeMode.data, lang: 'en')),
          Scaffold(
              body: CallNoteSheet(
                  launch: const NotifLaunch(kind: 'callnote', mode: 'type', source: 'sim'),
                  offline: true,
                  writer: (d) async {
                    writes.add(d);
                    await gate.future;
                  }))));
      await tester.enterText(
          find.byKey(const ValueKey('cmn_callnote_text')), 'Call Rahim tomorrow at 5 pm');
      await tester.pump();
      await tester.tap(find.byKey(const ValueKey('cmn_callnote_go')));
      await tester.pumpAndSettle();
      final ok = find.byKey(const ValueKey('cmn_draft_ok_0'));
      expect(ok, findsOneWidget);
      await tester.tap(ok);
      await tester.tap(ok);
      gate.complete();
      await tester.pumpAndSettle();
      expect(writes.length, 1);
      expect(writes.single.kind, CallNoteKind.reminder);
    });
  });

  // ================================================================ rows 17 + 18: offline queue
  group('offline queue: a lost answer is retried with the same key', () {
    test('reminder whose create answer was lost = ONE server row after the retry', () async {
      final api = _IdemServer()..loseNext = true;
      final repo = SyncedRepo('reminder', 'reminders', api, _MemDb());
      await repo.add({'title': 'Call Karim back', 'done': false}); // saved, answer lost
      expect(api.server.length, 1);
      expect(repo.items.single['serverId'], isNull); // the phone still thinks "waiting"
      await repo.sync(); // back online: the queue sends it again
      expect(api.keys.length, 2);
      expect(api.keys[0], api.keys[1]);
      expect(api.server.length, 1);
      expect(repo.items.length, 1);
      expect(repo.items.single['serverId'], 100);
    });

    test('two different items never share a key', () async {
      final api = _IdemServer();
      final repo = SyncedRepo('loan', 'loans', api, _MemDb());
      await repo.add({'person': 'Rahim', 'amount': '500'});
      await repo.add({'person': 'Rahim', 'amount': '500'});
      expect(api.keys.toSet().length, 2);
      expect(api.server.length, 2);
      for (final k in api.keys) {
        expect(RegExp(r'^[A-Za-z0-9._:-]{8,64}$').hasMatch(k), isTrue, reason: k);
      }
    });
  });

  // ================================================================ row 17
  group('row 17: Today brief', () {
    testWidgets('a refresh that fails with the brief on screen says so (brief kept)', (tester) async {
      final api = _PsApi();
      await tester.pumpWidget(_wrap(_app(api), const PsTodayScreen()));
      await _settle(tester);
      expect(find.textContaining('Bank loan meeting'), findsWidgets);
      api.failToday = true;
      await tester.tap(find.byTooltip(_en.retry));
      await _settle(tester);
      expect(find.text(_en.psecLoadFailed), findsOneWidget); // the snack bar
      expect(find.textContaining('Bank loan meeting'), findsWidgets); // last brief still shown
    });

    testWidgets('a slow older load never paints over a newer one', (tester) async {
      final api = _PsApi()..firstTodayGate = Completer<void>();
      await tester.pumpWidget(_wrap(_app(api), const PsTodayScreen()));
      await tester.pump();
      await tester.tap(find.byTooltip(_en.retry)); // the newer load answers first
      await _settle(tester);
      expect(find.textContaining('Bank loan meeting'), findsWidgets);
      api.firstTodayGate!.complete(); // the stale (empty) answer arrives late
      await _settle(tester);
      expect(find.byKey(const ValueKey('ps-today-empty')), findsNothing);
      expect(find.textContaining('Bank loan meeting'), findsWidgets);
    });

    testWidgets('a double tap on Done sends ONE update', (tester) async {
      final api = _PsApi()..updateGate = Completer<void>();
      await tester.pumpWidget(_wrap(_app(api), const PsTodayScreen()));
      await _settle(tester);
      final done = find.byKey(const ValueKey('ps-done-21'));
      await tester.scrollUntilVisible(done, 200, scrollable: find.byType(Scrollable).first);
      await tester.tap(done);
      await tester.tap(done);
      api.updateGate!.complete();
      await _settle(tester);
      expect(api.updates.length, 1);
    });
  });

  group('row 17: pick-up sheet', () {
    Future<_PsApi> open(WidgetTester tester, _PsApi api) async {
      await tester.pumpWidget(_wrap(
          _app(api),
          Builder(
              builder: (ctx) => Scaffold(
                    body: Center(
                      child: TextButton(
                        onPressed: () => Navigator.of(ctx).push(MaterialPageRoute(
                            builder: (_) => Scaffold(
                                body: PsPickupSheet(
                                    initialText:
                                        kPsecShotMessage.replaceAll('Gulshan office', 'office'),
                                    now: DateTime(2026, 10, 13, 10))))),
                        child: const Text('open'),
                      ),
                    ),
                  ))));
      await tester.tap(find.text('open'));
      await _settle(tester);
      return api;
    }

    testWidgets('a double tap on Add makes ONE meeting', (tester) async {
      final api = await open(tester, _PsApi()..createGate = Completer<void>());
      final add = find.byKey(const ValueKey('ps-pickup-add'));
      await tester.ensureVisible(add);
      await tester.pump();
      await tester.tap(add);
      await tester.tap(add);
      api.createGate!.complete();
      await _settle(tester);
      expect(api.creates.length, 1);
      expect(api.creates.single[0], 'pa_schedule');
    });

    testWidgets('Add again after "could not save" carries the SAME key', (tester) async {
      final api = await open(tester, _PsApi()..failNextCreate = true);
      final add = find.byKey(const ValueKey('ps-pickup-add'));
      await tester.ensureVisible(add);
      await tester.pump();
      await tester.tap(add);
      await _settle(tester);
      expect(find.text(_en.saveFailed), findsOneWidget); // honest, sheet stays open
      expect(find.byType(PsPickupSheet), findsOneWidget);
      await tester.pump(const Duration(seconds: 5)); // the snack bar leaves the button free
      await _settle(tester);
      await tester.ensureVisible(add);
      await tester.pump();
      await tester.tap(add);
      await _settle(tester);
      expect(api.idemKeys.length, 2);
      expect(api.idemKeys[0], api.idemKeys[1]);
      expect(api.idemKeys[0], startsWith('pspick-'));
      expect(find.byType(PsPickupSheet), findsNothing); // saved and closed
    });
  });
}

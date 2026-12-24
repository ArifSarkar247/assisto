// callnote-refusal (24 Dec): board row 18 (after-call note). Before this fix,
// when the server REFUSED a create from the call-note sheet (POST /reminders/
// -> 429 today's cap, or 400 / 403) the phone kept the item locally, the
// server never got it, and the sheet still said "Saved". Now the sheet shows
// the server's own words, never "Saved", and drops the refused local copy;
// a 201 still says "Saved"; no internet still queues it and says "Saved"
// (unchanged: it is sent when the internet is back).
import 'dart:async';

import 'package:assisto/api.dart';
import 'package:assisto/db.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/models.dart';
import 'package:assisto/notiflisten/callmoney_screens.dart';
import 'package:assisto/notiflisten/callnote_drafts.dart';
import 'package:assisto/notiflisten/notif_listen_channel.dart';
import 'package:assisto/reminders/exact_alarm_ui.dart';
import 'package:assisto/state.dart';
import 'package:assisto/sync_repo.dart';
import 'package:assisto/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';

final _en = lookupAppLocalizations(const Locale('en'));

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
      rows['${row['local_id']}'] = {...row, 'entity': entity};
    }
  }

  @override
  dynamic noSuchMethod(Invocation i) => super.noSuchMethod(i);
}

/// The server: saves creates (201), or refuses them with [refuseStatus], or
/// never answers ([offline]).
class _Server extends ApiClient {
  _Server() : super(token: 't');
  int? refuseStatus;
  String refuseMsg = '';
  bool offline = false;
  final saved = <String, List<Map<String, dynamic>>>{};
  final createCalls = <String>[];
  Map<String, dynamic> understand = const {'ok': false};
  var _next = 100;

  @override
  Future<Map<String, dynamic>> createItemOnce(String path, Map<String, dynamic> body, String key) async {
    createCalls.add(path);
    if (offline) throw TimeoutException('no internet');
    final st = refuseStatus;
    if (st != null) throw ApiException(refuseMsg, st);
    final j = {...body, 'id': _next++};
    (saved[path] ??= []).add(j);
    return Map.of(j);
  }

  @override
  Future<List<Map<String, dynamic>>> listItems(String path) async {
    if (offline) throw TimeoutException('no internet');
    return [for (final s in saved[path] ?? const <Map<String, dynamic>>[]) Map.of(s)];
  }

  @override
  Future<Map<String, dynamic>> postJsonRaw(String path, [Map<String, dynamic> body = const {}]) async {
    if (path == '/callnote/understand') return Map.of(understand);
    throw ApiException('not in this test', 404);
  }
}

class _Rig {
  _Rig() {
    for (final k in CallNoteKind.values) {
      final (entity, path) = switch (k) {
        CallNoteKind.reminder => ('reminder', 'reminders'),
        CallNoteKind.note => ('note', 'notes'),
        CallNoteKind.due => ('loan', 'loans'),
      };
      repos[k] = SyncedRepo(entity, path, server, _MemDb());
    }
  }
  final server = _Server();
  final repos = <CallNoteKind, SyncedRepo>{};

  Future<void> open(WidgetTester tester, String words, {bool offline = true}) async {
    final s = AppState();
    s.api = server;
    s.user = AppUser(
        id: 1, name: 'Arif', phone: '01700000000', email: '', autonomyLevel: 2, language: 'en');
    s.locale = const Locale('en');
    s.loading = false;
    await tester.pumpWidget(ChangeNotifierProvider<AppState>.value(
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
        home: Scaffold(
            body: CallNoteSheet(
                launch: const NotifLaunch(kind: 'callnote', mode: 'type', source: 'sim'),
                offline: offline,
                repoFor: (k) => repos[k]!)),
      ),
    ));
    await tester.enterText(find.byKey(const ValueKey('cmn_callnote_text')), words);
    await tester.pump();
    await tester.tap(find.byKey(const ValueKey('cmn_callnote_go')));
    await tester.pumpAndSettle();
  }

  Future<void> confirm(WidgetTester tester) async {
    final ok = find.byKey(const ValueKey('cmn_draft_ok_0'));
    expect(ok, findsOneWidget);
    await tester.tap(ok);
    await tester.pumpAndSettle();
  }
}

void main() {
  setUp(() => ExactAlarmHooks.shouldExplain = () async => false);

  const capMsg = 'Daily limit reached: you can add 50 reminders a day. Try again tomorrow.';

  testWidgets('reminder refused (429 daily cap): the server words, never "Saved"', (tester) async {
    final rig = _Rig();
    rig.server
      ..refuseStatus = 429
      ..refuseMsg = capMsg;
    await rig.open(tester, 'Call Rahim tomorrow at 5 pm');
    await rig.confirm(tester);

    expect(rig.server.createCalls, ['reminders']);
    expect(find.text(_en.rnSyncRefused(capMsg)), findsWidgets); // snackbar + card line
    expect(find.byKey(const ValueKey('cmn_draft_refused_0')), findsOneWidget);
    expect(find.text(_en.clnSaved), findsNothing);
    // nothing half-saved: the phone matches the server
    final repo = rig.repos[CallNoteKind.reminder]!;
    expect(repo.items, isEmpty);
    expect(rig.server.saved['reminders'], isNull);
    expect(repo.refusal, isNull); // no stale "not saved" strip on Reminders
    // Confirm stays so the person can try again later
    expect(find.byKey(const ValueKey('cmn_draft_ok_0')), findsOneWidget);

    // tomorrow the cap is reset: the same Confirm saves it, honestly
    rig.server.refuseStatus = null;
    await rig.confirm(tester);
    expect(find.text(_en.clnSaved), findsWidgets);
    expect(find.byKey(const ValueKey('cmn_draft_refused_0')), findsNothing);
    expect(rig.server.saved['reminders']!.length, 1);
    expect(repo.items.length, 1);
  });

  testWidgets('reminder saved (201): "Saved" as before', (tester) async {
    final rig = _Rig();
    await rig.open(tester, 'Call Rahim tomorrow at 5 pm');
    await rig.confirm(tester);
    expect(find.text(_en.clnSaved), findsWidgets);
    expect(find.byKey(const ValueKey('cmn_draft_refused_0')), findsNothing);
    final repo = rig.repos[CallNoteKind.reminder]!;
    expect(repo.items.single['serverId'], 100);
    expect(rig.server.saved['reminders']!.single['source'], 'callnote');
  });

  testWidgets('no internet (no answer): queued on the phone and "Saved", unchanged', (tester) async {
    final rig = _Rig();
    rig.server.offline = true;
    await rig.open(tester, 'Call Rahim tomorrow at 5 pm');
    await rig.confirm(tester);
    expect(find.text(_en.clnSaved), findsWidgets);
    expect(find.byKey(const ValueKey('cmn_draft_refused_0')), findsNothing);
    final repo = rig.repos[CallNoteKind.reminder]!;
    expect(repo.items.single['serverId'], isNull);
    expect(repo.items.single['pendingOp'], 'create'); // sent when the internet is back
    expect(repo.createRefusal(repo.items.single), isNull);
  });

  testWidgets('note refused (403): the server words, never "Saved"', (tester) async {
    final rig = _Rig();
    rig.server
      ..refuseStatus = 403
      ..refuseMsg = 'Your plan does not include more notes.';
    await rig.open(tester, 'Shop opens at the new address');
    await rig.confirm(tester);
    expect(rig.server.createCalls, ['notes']);
    expect(find.text(_en.rnSyncRefused('Your plan does not include more notes.')), findsWidgets);
    expect(find.text(_en.clnSaved), findsNothing);
    expect(rig.repos[CallNoteKind.note]!.items, isEmpty);
  });

  testWidgets('khata due refused (400): the server words, never "Saved"', (tester) async {
    final rig = _Rig();
    rig.server
      ..understand = {
        'ok': true,
        'items': [
          {'kind': 'due', 'title': 'Karim will pay 500 taka', 'amount': 500, 'person': 'Karim', 'direction': 'they_owe'},
        ],
      }
      ..refuseStatus = 400
      ..refuseMsg = 'Amount is not valid.';
    await rig.open(tester, 'Karim will pay 500 taka', offline: false);
    await rig.confirm(tester);
    expect(rig.server.createCalls, ['loans']);
    expect(find.text(_en.rnSyncRefused('Amount is not valid.')), findsWidgets);
    expect(find.text(_en.clnSaved), findsNothing);
    expect(rig.repos[CallNoteKind.due]!.items, isEmpty);
  });

  test('createRefusal names only the refused item, and forgets it once saved', () async {
    final server = _Server()
      ..refuseStatus = 429
      ..refuseMsg = capMsg;
    final repo = SyncedRepo('reminder', 'reminders', server, _MemDb());
    final a = await repo.add({'title': 'A', 'done': false});
    expect(repo.createRefusal(a), capMsg);
    server.refuseStatus = null;
    final b = await repo.add({'title': 'B', 'done': false}); // the sync also retries A
    expect(repo.createRefusal(b), isNull);
    expect(repo.createRefusal(a), isNull);
    expect(server.saved['reminders']!.length, 2);
  });
}

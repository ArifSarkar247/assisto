// famledger (REMAINING_WORK P1 #13, board row 10): the family ledger is ONE
// ledger the whole family shares — proven with two real accounts + a third:
//   1 B is in A's family (by consent, as in 13c)
//   2 A adds a spend on A's phone (the real sheet) -> B's account reads the
//     SAME row from the server, with who paid and who wrote it
//   3 B records a spend A paid, sending it TWICE with one client_ref (a retry
//     after a lost reply) -> ONE row; A's open ledger shows it after a
//     refresh, and the server names B as the one who wrote it
//   4 both read the family history (who added what)
//   5 D — signed in, but in nobody's family — gets 404 on read and on add
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/api.dart';
import 'package:assisto/famacct_api.dart';
import 'package:assisto/family_v3/fc_section_page.dart';
import 'package:assisto/widgets/famacct_history.dart'; // mock19

import '../support/harness.dart';

const _phoneD = String.fromEnvironment('REALITY_PHONE_D', defaultValue: '01700000004');

void registerFamLedgerFlows() {
  realityFlow('13d_family_ledger_two_phones', 'Family & safety',
      'Family ledger: A adds on the phone, B sees the same row; a retried add counts once; a non-member is locked out',
      (f) async {
    await f.home();
    final api = await f.h.backend();
    final apiB = await f.h.backend(userB: true);
    late int fid;
    late int aId;
    late int bId;
    final tag = '${DateTime.now().millisecondsSinceEpoch % 1000000}';
    await f.step('B is in A\'s family (by consent)', () async {
      final fams = await f.net(() => api.getJson('/family/v3/families'));
      fid = (((fams['families'] as List).first as Map)['id'] as num).toInt();
      var board = await f.net(() => api.getJson('/family/v3/families/$fid/board'));
      if (!(board['members'] as List).any((m) => (m as Map)['me'] != true)) {
        final pick = await f.net(() => api.getJson('/family/circle-pick'));
        final b = (pick['results'] as List).cast<Map>().firstWhere(
            (r) => '${r['name']}' == Seed.nameB,
            orElse: () => throw TestFailure('seeded B not in A\'s My Circle'));
        await f.net(() => api.postJson('/family/v3/families/$fid/invite',
            {'circle_member_id': b['circle_id'], 'role': 'adult'}));
        final inv = await f.net(() => apiB.getJson('/family/v3/families'));
        final mine = (inv['invites'] as List).cast<Map>().where((x) => x['family_id'] == fid);
        if (mine.isEmpty) throw TestFailure('B has no invite: $inv');
        await f.net(() => apiB.postJson('/family/v3/invites/${mine.first['membership_id']}/accept'));
        board = await f.net(() => api.getJson('/family/v3/families/$fid/board'));
      }
      aId = ((board['me'] as Map)['user_id'] as num).toInt();
      bId = (((board['members'] as List).cast<Map>().firstWhere((m) => m['me'] != true))['user_id']
              as num)
          .toInt();
      f.note('family $fid: A=u$aId B=u$bId');
    });
    final noteA = 'ledger A rice $tag';
    await f.step('A adds a spend on A\'s phone -> B reads the same row', () async {
      await f.pushScreen(
          FcSectionPage(section: FcSection.ledger, title: f.t.fc3MoreLedger,
              familyId: fid, familyMembers: [{'id': 'u$bId', 'name': Seed.nameB}]),
          settleSeconds: 4);
      await f.waitFor(find.byKey(const ValueKey('fcg-ledger-shared')), what: 'shared ledger header');
      await f.tap(find.byTooltip(f.t.faAddExpense).first, settleSeconds: 2);
      await f.waitFor(find.byKey(const ValueKey('fa-expense-amount')), what: 'add-spend sheet');
      await f.tester.enterText(find.byKey(const ValueKey('fa-expense-amount')), '123.45');
      await f.tester.enterText(find.widgetWithText(TextField, f.t.faNote), noteA);
      await f.pumpFor(const Duration(milliseconds: 500));
      await f.shot('a_sheet');
      await f.tap(find.byKey(const ValueKey('fa-expense-save')), settleSeconds: 3);
      await f.waitFor(find.text(noteA), seconds: 20, what: 'A\'s spend on A\'s ledger');
      f.expectHttp('POST', '/family/accounting/expenses');
      await f.eventually('B reads A\'s spend from the server', () async {
        final r = await apiB.getJson('/family/accounting/expenses?family=$fid');
        final rows = (r['expenses'] as List).cast<Map>().where((e) => e['note'] == noteA).toList();
        if (rows.isEmpty) return false;
        final e = rows.first;
        final sum = (e['shares'] as List).fold<int>(0, (a, s) => a + ((s as Map)['share_poisha'] as num).toInt());
        if (e['payer'] != 'u$aId' || e['added_by'] != 'u$aId' || e['total_poisha'] != 12345 ||
            sum != 12345 || (e['shares'] as List).length != 2) {
          throw TestFailure('row as B sees it is wrong: $e');
        }
        return true;
      });
      await f.shot('a_added');
    });
    final noteB = 'ledger B gas $tag';
    await f.step('B records a spend A paid, sent twice -> one row, on A\'s phone; server says B wrote it', () async {
      final body = {
        'family': fid, 'payer': 'u$aId', 'total_poisha': 50001,
        'members': ['self', 'u$aId'], 'note': noteB, 'client_ref': 'e2e-b-$tag',
      };
      final r1 = await f.net(() => apiB.postJson('/family/accounting/expenses', body));
      final r2 = await f.net(() => apiB.postJson('/family/accounting/expenses', body));
      if (r1['id'] != r2['id']) throw TestFailure('retry made a second row: ${r1['id']} ${r2['id']}');
      final eid = (r1['id'] as num).toInt();
      final all = await f.net(() => api.getJson('/family/accounting/expenses?family=$fid'));
      final n = (all['expenses'] as List).cast<Map>().where((e) => e['note'] == noteB).length;
      if (n != 1) throw TestFailure('A sees $n copies of B\'s spend (want 1)');
      await f.tap(find.byTooltip(f.t.refresh).first, settleSeconds: 3);
      await f.scrollToBuilt(find.text(noteB), seconds: 20, what: 'B\'s spend on A\'s ledger');
      // who wrote it is proven on the server (the card line awaits the owner's yes)
      final mineRow = (all['expenses'] as List).cast<Map>().firstWhere((e) => e['id'] == eid);
      if (mineRow['added_by'] != 'u$bId' || '${mineRow['added_by_name']}'.isEmpty) {
        throw TestFailure('A does not see that B wrote it: $mineRow');
      }
      await f.shot('b_row_on_a');
    });
    await f.step('both read the family history (who added what)', () async {
      for (final c in [api, apiB]) {
        final h = await f.net(() => c.getJson('/family/accounting/history?family=$fid&limit=50'));
        final ev = (h['events'] as List).cast<Map>();
        final a = ev.where((e) => e['kind'] == 'added' && e['note'] == noteA);
        final b = ev.where((e) => e['kind'] == 'added' && e['note'] == noteB);
        if (a.isEmpty || b.isEmpty) throw TestFailure('history misses a row: $ev');
        if ('${a.first['by_name']}'.isEmpty || '${b.first['by_name']}'.isEmpty) {
          throw TestFailure('history without names: ${a.first} ${b.first}');
        }
      }
    });
    await f.step('D (in nobody\'s family) cannot read or add', () async {
      final apiD = await f.net(() => f.h.backendAs(_phoneD, 'reality-harness-d'));
      // run 50902006776: an error thrown INSIDE f.net (tester.runAsync) did
      // not reach a try/catch around it (the server said 404, the flow read
      // "200") — so the status is caught inside the async call itself.
      Future<int?> code(Future<Object?> Function() call) async =>
          f.net<int?>(() async {
            try {
              await call();
              return 200;
            } on ApiException catch (e) {
              return e.status;
            }
          });
      final read = await code(() => apiD.getJson('/family/accounting/summary?family=$fid'));
      final rows = await code(() => apiD.getJson('/family/accounting/expenses?family=$fid'));
      final hist = await code(() => apiD.getJson('/family/accounting/history?family=$fid'));
      final add = await code(() => apiD.postJson('/family/accounting/expenses', {
            'family': fid, 'payer': 'self', 'total_poisha': 100, 'members': ['self'],
          }));
      f.note('D: summary $read, rows $rows, history $hist, add $add');
      if ([read, rows, hist, add].any((c) => c != 404)) {
        throw TestFailure('non-member got in: $read $rows $hist $add');
      }
    });
  });

  // mock19 (owner mockup 19): the ledger history page + the "Added by" line,
  // on A's phone, with B writing / changing a spend from B's own account.
  realityFlow('13e_family_ledger_history', 'Family & safety',
      'Family ledger history: B writes a spend A paid -> "Added by B" on A\'s card; B changes it, A deletes it on the phone -> history shows who did what (deleted = struck, not counted); a non-member gets 404',
      (f) async {
    await f.home();
    final api = await f.h.backend();
    final apiB = await f.h.backend(userB: true);
    late int fid;
    late int aId;
    late int bId;
    final tag = '${DateTime.now().millisecondsSinceEpoch % 1000000}';
    await f.step('B is in A\'s family (by consent)', () async {
      final ids = await _bInAsFamily(f, api, apiB);
      fid = ids.$1;
      aId = ids.$2;
      bId = ids.$3;
      f.note('family $fid: A=u$aId B=u$bId');
    });
    final note = 'hist gas $tag';
    late int eid;
    late String bName;
    late int totalBefore;
    await f.step('B writes a spend A paid -> A\'s card says "Added by B"', () async {
      final s0 = await f.net(() => api.getJson('/family/accounting/summary?family=$fid'));
      totalBefore = (s0['total_poisha'] as num).toInt();
      final r = await f.net(() => apiB.postJson('/family/accounting/expenses', {
            'family': fid, 'payer': 'u$aId', 'total_poisha': 125000,
            'members': ['self', 'u$aId'], 'note': note, 'client_ref': 'e2e-h-$tag',
          }));
      eid = (r['id'] as num).toInt();
      final rows = await f.net(() => api.getJson('/family/accounting/expenses?family=$fid'));
      final row = (rows['expenses'] as List).cast<Map>().firstWhere((e) => e['id'] == eid);
      bName = '${row['added_by_name']}';
      if (row['added_by'] != 'u$bId' || row['payer'] != 'self' || bName.isEmpty) {
        throw TestFailure('A\'s view of B\'s row is wrong: $row');
      }
      await f.pushScreen(
          FcSectionPage(section: FcSection.ledger, title: f.t.fc3MoreLedger,
              familyId: fid, familyMembers: [{'id': 'u$bId', 'name': Seed.nameB}]),
          settleSeconds: 4);
      await f.waitFor(find.byKey(const ValueKey('fcg-ledger-shared')), what: 'shared ledger header');
      final line = await f.scrollToBuilt(find.byKey(ValueKey('fa-added-by-$eid')), seconds: 20,
          what: '"Added by" line on B\'s spend');
      final txt = (f.tester.widget<Text>(line.first)).data;
      if (txt != f.t.faAddedBy(bName)) throw TestFailure('card line "$txt" != "${f.t.faAddedBy(bName)}"');
      await f.shot('card_added_by');
    });
    await f.step('B changes the amount -> A\'s history shows the change', () async {
      final r = await f.net(() => apiB.postJson('/family/accounting/expenses/edit',
          {'family': fid, 'id': eid, 'total_poisha': 130000}));
      final sum = (r['shares'] as List).fold<int>(0, (a, s) => a + ((s as Map)['share_poisha'] as num).toInt());
      if (r['total_poisha'] != 130000 || sum != 130000) throw TestFailure('edit split wrong: $r');
    });
    await f.step('A deletes it on the phone -> not counted, kept in the history', () async {
      await f.tap(find.byTooltip(f.t.refresh).first, settleSeconds: 3);
      final line = await f.scrollToBuilt(find.byKey(ValueKey('fa-added-by-$eid')), seconds: 20,
          what: 'B\'s spend after the edit');
      final card = find.ancestor(of: line.first, matching: find.byType(Card));
      await f.tap(find.descendant(of: card.first, matching: find.byIcon(Icons.delete_outline_rounded)),
          settleSeconds: 1);
      await f.tap(find.widgetWithText(FilledButton, f.t.delete).last, settleSeconds: 3);
      f.expectHttp('POST', '/family/accounting/expenses/delete');
      await f.eventually('the spend is gone from the ledger and its totals', () async {
        final rows = await api.getJson('/family/accounting/expenses?family=$fid');
        if ((rows['expenses'] as List).cast<Map>().any((e) => e['id'] == eid)) return false;
        final s1 = await apiB.getJson('/family/accounting/summary?family=$fid');
        if ((s1['total_poisha'] as num).toInt() != totalBefore) {
          throw TestFailure('deleted spend still counted: ${s1['total_poisha']} vs $totalBefore');
        }
        return true;
      });
    });
    await f.step('history on A\'s phone: B added, B changed, You deleted (struck, with the amount)', () async {
      // both members read the same audit, each with their own names
      int? edited, removed;
      for (final c in [api, apiB]) {
        final h = await f.net(() => c.getJson('/family/accounting/history?family=$fid&limit=50'));
        final ev = (h['events'] as List).cast<Map>().where((e) => e['id'] == eid).toList();
        final kinds = ev.map((e) => e['kind']).toList();
        if (kinds.join(',') != 'removed,edited,added') throw TestFailure('history of $eid: $ev');
        final rm = ev.first;
        if (rm['amount_poisha'] != 130000 || rm['counted'] != false) {
          throw TestFailure('removed row wrong: $rm');
        }
        if (identical(c, api)) {
          removed = (rm['event_id'] as num).toInt();
          edited = (ev[1]['event_id'] as num).toInt();
          if (rm['by'] != 'self' || ev[1]['by'] != 'u$bId' || ev[2]['by'] != 'u$bId') {
            throw TestFailure('who did what (A\'s view) wrong: $ev');
          }
        } else if (rm['by'] != 'u$aId' || ev[1]['by'] != 'self') {
          throw TestFailure('who did what (B\'s view) wrong: $ev');
        }
      }
      await f.tap(find.byKey(const ValueKey('fa-history')), settleSeconds: 3);
      await f.waitFor(find.byType(FamLedgerHistoryPage), what: 'history page');
      final rmRow = await f.scrollToBuilt(find.byKey(ValueKey('fah-removed-$removed')),
          seconds: 20, what: 'the delete in the history');
      final struck = f.t.faHistItemWritten(note, FamAcctLocal.fmtPoisha(130000), bName);
      final txt = find.descendant(of: rmRow.first, matching: find.text(struck));
      if (txt.evaluate().isEmpty) throw TestFailure('struck line "$struck" missing');
      if (f.tester.widget<Text>(txt.first).style?.decoration != TextDecoration.lineThrough) {
        throw TestFailure('deleted spend is not struck through');
      }
      if (find.descendant(of: rmRow.first, matching: find.text(f.t.faHistRemoved(f.t.faHistYou)))
          .evaluate().isEmpty) {
        throw TestFailure('"You deleted" missing');
      }
      await f.shot('history_removed');
      final edRow = await f.scrollToBuilt(find.byKey(ValueKey('fah-edited-$edited')),
          seconds: 10, what: 'the change in the history');
      if (find.descendant(of: edRow.first, matching: find.text(f.t.faHistEdited(bName)))
          .evaluate().isEmpty) {
        throw TestFailure('"$bName changed" missing');
      }
      await f.scrollToBuilt(find.byKey(const ValueKey('fah-privacy')), what: 'privacy note');
      f.expectHttp('GET', '/family/accounting/history');
      await f.shot('history');
      await f.back();
    });
    await f.step('D (in nobody\'s family) cannot read the history or edit', () async {
      final apiD = await f.net(() => f.h.backendAs(_phoneD, 'reality-harness-d'));
      Future<int?> code(Future<Object?> Function() call) async =>
          f.net<int?>(() async {
            try {
              await call();
              return 200;
            } on ApiException catch (e) {
              return e.status;
            }
          });
      final hist = await code(() => apiD.getJson('/family/accounting/history?family=$fid'));
      final edit = await code(() => apiD.postJson('/family/accounting/expenses/edit',
          {'family': fid, 'id': eid, 'note': 'x'}));
      f.note('D: history $hist, edit $edit');
      if (hist != 404 || edit != 404) throw TestFailure('non-member got in: $hist $edit');
    });
  });
}

/// mock19: make sure B is an active member of A's (first) family — by B's own
/// consent, like a real invite — and return (family id, A's id, B's id).
Future<(int, int, int)> _bInAsFamily(RFlow f, ApiClient api, ApiClient apiB) async {
  final fams = await f.net(() => api.getJson('/family/v3/families'));
  final fid = (((fams['families'] as List).first as Map)['id'] as num).toInt();
  var board = await f.net(() => api.getJson('/family/v3/families/$fid/board'));
  if (!(board['members'] as List).any((m) => (m as Map)['me'] != true)) {
    final pick = await f.net(() => api.getJson('/family/circle-pick'));
    final b = (pick['results'] as List).cast<Map>().firstWhere(
        (r) => '${r['name']}' == Seed.nameB,
        orElse: () => throw TestFailure('seeded B not in A\'s My Circle'));
    await f.net(() => api.postJson('/family/v3/families/$fid/invite',
        {'circle_member_id': b['circle_id'], 'role': 'adult'}));
    final inv = await f.net(() => apiB.getJson('/family/v3/families'));
    final mine = (inv['invites'] as List).cast<Map>().where((x) => x['family_id'] == fid);
    if (mine.isEmpty) throw TestFailure('B has no invite: $inv');
    await f.net(() => apiB.postJson('/family/v3/invites/${mine.first['membership_id']}/accept'));
    board = await f.net(() => api.getJson('/family/v3/families/$fid/board'));
  }
  final aId = ((board['me'] as Map)['user_id'] as num).toInt();
  final bId = (((board['members'] as List).cast<Map>().firstWhere((m) => m['me'] != true))['user_id']
          as num)
      .toInt();
  return (fid, aId, bId);
}

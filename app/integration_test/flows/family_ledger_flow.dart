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
import 'package:assisto/family_v3/fc_section_page.dart';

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
}

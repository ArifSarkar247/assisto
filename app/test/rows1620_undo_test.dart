// rows-16-20: voice "Undo" on a reminder / expense it just created must
// delete the SERVER row. Before the fix the item SyncedRepo.add returned
// kept serverId == null after the sync, so remove() only dropped a local row
// that no longer existed and the reminder stayed on the server (and came
// back on the next refresh). Real SyncedRepo over an in-memory LocalDb.
import 'package:assisto/api.dart';
import 'package:assisto/db.dart';
import 'package:assisto/sync_repo.dart';
import 'package:flutter_test/flutter_test.dart';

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
          r['entity'] == entity &&
          r['server_id'] == row['server_id'] &&
          r['pending_op'] != 'none');
      if (!busy) rows['${row['local_id']}'] = {...row, 'entity': entity};
    }
  }

  @override
  dynamic noSuchMethod(Invocation i) => super.noSuchMethod(i);
}

class _Server extends ApiClient {
  _Server() {
    token = 't';
  }
  final server = <Map<String, dynamic>>[];
  final deleted = <int>[];
  final patched = <int>[];
  var creates = 0;
  var _next = 6;
  bool down = false;

  @override
  Future<Map<String, dynamic>> createItem(String path, Map<String, dynamic> body) async {
    if (down) throw ApiException('down', 503);
    creates++;
    final j = {...body, 'id': _next++};
    server.add(j);
    return j;
  }

  @override
  Future<void> updateItem(String path, int id, Map<String, dynamic> body) async {
    patched.add(id);
  }

  @override
  Future<void> deleteItem(String path, int id) async {
    if (down) throw ApiException('down', 503);
    deleted.add(id);
    server.removeWhere((j) => j['id'] == id);
  }

  @override
  Future<List<Map<String, dynamic>>> listItems(String path) async {
    if (down) throw ApiException('down', 503);
    return [for (final s in server) Map.of(s)];
  }
}

void main() {
  test('Undo right after a synced create deletes it on the server', () async {
    final api = _Server();
    final repo = SyncedRepo('reminder', 'reminders', api, _MemDb());
    final created = await repo.add({'title': 'Pay the gas bill', 'done': false});
    expect(api.server.map((j) => j['id']), [6]);
    expect(repo.items.length, 1);
    await repo.remove(created); // the voice result card's Undo
    expect(api.deleted, [6]);
    expect(api.server, isEmpty);
    expect(repo.items, isEmpty);
    await repo.sync(); // nothing comes back on the next refresh
    expect(repo.items, isEmpty);
    expect(api.creates, 1);
  });

  test('Undo of a create that never reached the server stays local', () async {
    final api = _Server()..down = true;
    final repo = SyncedRepo('txn', 'transactions', api, _MemDb());
    final created = await repo.add({'amount': '500', 'kind': 'expense'});
    expect(created['serverId'], isNull);
    await repo.remove(created);
    expect(repo.items, isEmpty);
    api.down = false;
    await repo.sync();
    expect(api.creates, 0); // the undone expense is never sent later
    expect(api.server, isEmpty);
  });

  test('an edit of the returned item is an update, never a second create', () async {
    final api = _Server();
    final repo = SyncedRepo('reminder', 'reminders', api, _MemDb());
    final created = await repo.add({'title': 'Call Ammu', 'done': false});
    await repo.update(created, {'done': true});
    expect(api.creates, 1);
    expect(api.patched, [6]);
    expect(repo.items.length, 1);
  });
}

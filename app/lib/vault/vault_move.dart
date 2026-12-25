// vault-phone-first (owner decision 017) — "move my documents to this phone".
//
// 1. copy: each old server document (not end-to-end) is downloaded, sealed
//    into the phone's store (vault_local.dart) and READ BACK + hashed. The
//    server copy is untouched.
// 2. delete — ONLY after the user's own confirm: for every copied document
//    the phone re-opens its local copy, re-checks the SHA-256 and sends it
//    with confirm:true; the server compares it with the plain file before it
//    deletes (core/views.py DocumentMovedView). A missing or broken local
//    copy -> that server copy is NOT deleted.
// Never deletes without `userConfirmed: true` (the dialog's answer).
import '../api.dart';
import 'vault_local.dart';

abstract class VaultMoveBackend {
  /// The account's documents on the server (the /documents/ list).
  Future<List<Map<String, dynamic>>> serverDocs();
  Future<List<int>> download(int id);

  /// POST documents/<id>/moved {confirm: true, sha256}. True = deleted.
  Future<bool> moved(int id, String sha256);
}

class ApiVaultMoveBackend implements VaultMoveBackend {
  ApiVaultMoveBackend(this.api);
  final ApiClient api;

  @override
  Future<List<Map<String, dynamic>>> serverDocs() => api.listDocuments();

  @override
  Future<List<int>> download(int id) => api.getBytes('/documents/$id/file');

  @override
  Future<bool> moved(int id, String sha256) async {
    final j = await api.postJson('/documents/$id/moved', {'confirm': true, 'sha256': sha256});
    return j['deleted'] == true;
  }
}

class VaultCopyResult {
  final List<int> copied; // server ids now safely on this phone
  final List<int> failed; // server ids that could not be copied (kept on server)
  const VaultCopyResult(this.copied, this.failed);
}

class VaultMove {
  VaultMove({required this.local, required this.backend});
  final VaultLocal local;
  final VaultMoveBackend backend;

  /// Old server copies still waiting to move (end-to-end backups excluded).
  Future<List<Map<String, dynamic>>> pending() async => [
    for (final d in await backend.serverDocs())
      if (d['e2e'] != true && d['id'] is int) d,
  ];

  /// Step 1: copy every pending document onto this phone. Already copied
  /// (an earlier, interrupted run) -> reused, never copied twice.
  Future<VaultCopyResult> copyAll(
    List<Map<String, dynamic>> docs, {
    void Function(int done, int total)? onProgress,
  }) async {
    final copied = <int>[], failed = <int>[];
    var i = 0;
    for (final d in docs) {
      final sid = d['id'] as int;
      try {
        final have = await local.bySource(sid);
        if (have != null && await local.verifiedSha(have['id'] as int) != null) {
          copied.add(sid);
        } else {
          if (have != null) await local.remove(have['id'] as int);
          final bytes = d['file_url'] != null ? await backend.download(sid) : null;
          final saved = await local.add(
            {
              'title': d['title'] ?? '',
              'doc_type': d['doc_type'] ?? 'other',
              'expiry_date': d['expiry_date'],
              'note': d['note'] ?? '',
              'details': d['details'] is Map ? d['details'] : <String, dynamic>{},
              'expiry_alerts': d['expiry_alerts'] != false,
            },
            bytes,
            sourceId: sid,
          );
          (saved == null ? failed : copied).add(sid);
        }
      } catch (_) {
        failed.add(sid);
      }
      onProgress?.call(++i, docs.length);
    }
    return VaultCopyResult(copied, failed);
  }

  /// Step 2: delete the old server copies of [serverIds] — only with the
  /// user's confirm, and only where the phone's copy re-checks intact.
  /// Returns the ids the server deleted.
  Future<List<int>> deleteServerCopies(List<int> serverIds, {required bool userConfirmed}) async {
    if (!userConfirmed) return const [];
    final deleted = <int>[];
    for (final sid in serverIds) {
      try {
        final have = await local.bySource(sid);
        if (have == null) continue;
        final sha = await local.verifiedSha(have['id'] as int);
        if (sha == null) continue; // broken local copy: keep the server one
        if (await backend.moved(sid, sha)) {
          deleted.add(sid);
          await local.update(have['id'] as int, {'server_deleted': true});
        }
      } catch (_) {}
    }
    return deleted;
  }
}

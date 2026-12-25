// vault-phone-first (owner decision 017) — renewal reminders COMPUTED ON THE
// PHONE from the phone's own copy of the documents and scheduled with the
// phone's own alarms, so they fire with no internet and the server never
// needs a document's type or expiry date.
//
// Stages: 60 / 30 / 7 / 1 days before expiry and the expiry day itself, at
// 09:00 local time; a stage already in the past is skipped. A reminder never
// carries the document's title or numbers (lock screen) — only its kind.
import 'dart:convert';

import 'vault_lock.dart' show SecretKv, VaultKv;

const kVaultReminderStages = [60, 30, 7, 1, 0];
const kVaultReminderHour = 9;

class VaultReminder {
  final String localId; // stable: vault:<doc>:<stage>:<expiry>
  final int docId;
  final int stage; // days before expiry (0 = the day)
  final String docType;
  final DateTime when;
  const VaultReminder(this.localId, this.docId, this.stage, this.docType, this.when);
}

DateTime? _date(Object? v) {
  final d = DateTime.tryParse('${v ?? ''}');
  return d == null ? null : DateTime(d.year, d.month, d.day);
}

/// Pure: every reminder still ahead of [now] for [docs] (switch respected).
List<VaultReminder> planVaultReminders(List<Map<String, dynamic>> docs, DateTime now) {
  final out = <VaultReminder>[];
  for (final d in docs) {
    final id = d['id'];
    if (id is! int || d['expiry_alerts'] == false) continue;
    final exp = _date(d['expiry_date']);
    if (exp == null) continue;
    final ymd = '${exp.year}-${exp.month}-${exp.day}';
    for (final s in kVaultReminderStages) {
      final day = exp.subtract(Duration(days: s));
      final when = DateTime(day.year, day.month, day.day, kVaultReminderHour);
      if (!when.isAfter(now)) continue;
      out.add(VaultReminder('vault:$id:$s:$ymd', id, s, '${d['doc_type'] ?? 'other'}', when));
    }
  }
  out.sort((a, b) => a.when.compareTo(b.when));
  return out;
}

/// Where reminders go (the app: core Notifications; tests: a fake).
abstract class VaultReminderSink {
  Future<void> schedule(String localId, String title, String body, DateTime when);
  Future<void> cancel(String localId);
}

/// Keeps the phone's alarms equal to the plan: cancels what is no longer
/// planned (deleted document, switch off, date changed), adds what is new.
class VaultReminders {
  VaultReminders({required this.sink, VaultKv? kv}) : _kv = kv ?? const SecretKv();

  static const slot = 'vault_local_reminders';
  final VaultReminderSink sink;
  final VaultKv _kv;

  Future<Set<String>> _scheduled() async {
    try {
      final raw = await _kv.read(slot);
      if (raw == null) return {};
      return {for (final x in jsonDecode(raw) as List) '$x'};
    } catch (_) {
      return {};
    }
  }

  /// [text] makes (title, body) for one reminder — the screen passes its
  /// localized strings. Returns the number of reminders now planned.
  Future<int> apply(
    List<Map<String, dynamic>> docs,
    ({String title, String body}) Function(VaultReminder r) text, {
    DateTime? now,
  }) async {
    final plan = planVaultReminders(docs, now ?? DateTime.now());
    final want = {for (final r in plan) r.localId};
    final had = await _scheduled();
    for (final id in had.difference(want)) {
      await sink.cancel(id);
    }
    for (final r in plan) {
      if (had.contains(r.localId)) continue;
      final tx = text(r);
      await sink.schedule(r.localId, tx.title, tx.body, r.when);
    }
    await _kv.write(slot, jsonEncode(want.toList()..sort()));
    return plan.length;
  }
}

// remreliab (rows 6 + 13): "Snooze 10 min" on the notification of a one-off
// reminder that has "remind me N min before" moved due_at to tap+10 but kept
// the lead, so the new alarm time was tap+10-N = in the PAST: the real alarm
// was never set, the stand-in was cancelled, and the snoozed reminder never
// rang again.
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:assisto/reminders/alarm_plan.dart';
import 'package:assisto/reminders/reminder_actions.dart';

Map<String, dynamic> _rem(String lid, int? sid, Map<String, dynamic> d) =>
    {'localId': lid, 'serverId': sid, 'pendingOp': 'none', 'data': d};

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('snooze of a reminder with a lead rings exactly 10 min after the tap',
      () async {
    final tap = DateTime(2026, 12, 22, 14, 30);
    final t0 = tap.millisecondsSinceEpoch;
    SharedPreferences.setMockInitialValues({
      ReminderActions.pendingKey: '[{"a":"rem_snooze","k":"rem-7","t":$t0}]',
    });
    final item = _rem('srv-7', 7, {
      'title': 'meeting',
      'due_at': DateTime(2026, 12, 22, 15, 0).toUtc().toIso8601String(),
      'remind_before_min': 30,
      'done': false,
    });
    final items = [item];
    final n = await ReminderActions.applyTo(items, (it, p) async {
      (it['data'] as Map<String, dynamic>).addAll(p);
    }, now: tap.add(const Duration(seconds: 5)));
    expect(n, 1);
    final plan = planReminderAlarms(items, now: tap.add(const Duration(seconds: 5)));
    expect(plan, hasLength(1),
        reason: 'the snoozed reminder must still have an alarm');
    expect(plan.single.at, DateTime(2026, 12, 22, 14, 40));
  });

  test('snooze patch drops the lead (the snooze time IS the ring time)', () {
    final p = ReminderActions.snoozePatch(DateTime(2026, 12, 22, 8));
    expect(p['remind_before_min'], 0);
    expect(DateTime.parse(p['due_at'] as String).toLocal(),
        DateTime(2026, 12, 22, 8, 10));
  });
}

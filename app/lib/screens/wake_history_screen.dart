import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../ds/ds.dart';
import '../l10n/app_localizations.dart';
import '../theme.dart';
import '../voice/va_wake.dart';
import '../voice/va_wake_logic.dart';
import '../voice/wake_history.dart';
import '../widgets/ladder_common.dart' show fmtInt;

/// mock-02 (board rows 19/20, owner mockup 02_wake_history): when "Hey
/// Assisto" woke up in the last 7 days and what the user then asked. A
/// wake-up that heard nothing asks "I didn't say it" / "Yes, me": the first
/// nudges the detector threshold up ON THIS PHONE only (WakeTuning). The
/// header shows today's wake-ups, the maybe-wrong ones and an honest battery
/// ESTIMATE (labelled est.; tap explains how it is worked out). Nothing on
/// this page is ever uploaded; no recording exists.
class WakeHistoryScreen extends StatefulWidget {
  /// Gallery/tests: fixed events + status, no native calls.
  final List<WakeEvent>? debugEvents;
  final WakeStatus? debugStatus;
  final DateTime? debugNow;
  const WakeHistoryScreen({super.key, this.debugEvents, this.debugStatus, this.debugNow});

  @override
  State<WakeHistoryScreen> createState() => _WakeHistoryScreenState();
}

class _WakeHistoryScreenState extends State<WakeHistoryScreen> {
  List<WakeEvent>? _events;
  WakeStatus _st = WakeStatus.unknown;

  bool get _debug => widget.debugEvents != null;
  DateTime get _now => widget.debugNow ?? DateTime.now();
  AppLocalizations get t => AppLocalizations.of(context);

  @override
  void initState() {
    super.initState();
    if (_debug) {
      _events = [...widget.debugEvents!];
      _st = widget.debugStatus ?? const WakeStatus(WakeRun.listening, wanted: true);
    } else {
      _load();
    }
  }

  Future<void> _load() async {
    final ev = await WakeHistory.load();
    final st = await VaWake.status();
    if (!mounted) return;
    setState(() {
      _events = ev;
      _st = st;
    });
  }

  Future<void> _answer(WakeEvent e, WakeVerdict v) async {
    final i = _events!.indexOf(e);
    setState(() => _events![i] =
        WakeEvent(e.id, e.at, said: e.said, done: e.done, verdict: v));
    if (_debug) return;
    await WakeHistory.answer(e.id, v, currentBias: _st.bias);
    await _load();
  }

  Future<void> _clear() async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: Text(t.vaWhClearTitle),
        content: Text(t.vaWhClearBody),
        actions: [
          TextButton(
              key: const Key('wake-history-clear-cancel'),
              onPressed: () => Navigator.pop(c, false),
              child: Text(t.vaWhCancel)),
          TextButton(
              key: const Key('wake-history-clear-yes'),
              onPressed: () => Navigator.pop(c, true),
              child: Text(t.vaWhClear)),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    if (!_debug) await WakeHistory.clear();
    if (!mounted) return;
    setState(() => _events = []);
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.vaWhCleared)));
  }

  String _digits(String s) {
    if (Localizations.localeOf(context).languageCode != 'bn') return s;
    final b = StringBuffer();
    for (final cu in s.codeUnits) {
      b.writeCharCode(cu >= 0x30 && cu <= 0x39 ? 0x09E6 + (cu - 0x30) : cu);
    }
    return b.toString();
  }

  /// "9:12 PM" in English; day-part word + Bangla digits in Bangla (no
  /// Latin AM/PM in the Bangla UI — same rule as Assisto Voice).
  String _time(DateTime at) {
    final lang = Localizations.localeOf(context).languageCode;
    if (lang != 'bn') return DateFormat.jm('en').format(at);
    final h = at.hour;
    final part = h < 12 && h >= 4
        ? t.vaPartMorning
        : h >= 12 && h < 15
            ? t.vaPartNoon
            : h >= 15 && h < 18
                ? t.vaPartAfternoon
                : h >= 18 && h < 20
                    ? t.vaPartEvening
                    : t.vaPartNight;
    return '$part ${_digits(DateFormat('h:mm', 'en').format(at))}';
  }

  String _dayTitle(DateTime d) {
    final today = DateTime(_now.year, _now.month, _now.day);
    if (d == today) return t.vaWhToday;
    if (d == today.subtract(const Duration(days: 1))) return t.vaWhYesterday;
    final loc = Localizations.localeOf(context).languageCode;
    return _digits(DateFormat.MMMEd(loc).format(d));
  }

  String _listenText() {
    final mins = (_st.listenMsToday / 60000).round();
    final h = mins ~/ 60, m = mins % 60;
    return h > 0
        ? t.vaWhHoursMinutes(fmtInt(context, h), fmtInt(context, m))
        : t.vaWhMinutes(fmtInt(context, m));
  }

  String _what(WakeEvent e) {
    if (e.heardSomething) {
      final tail = switch (e.done) {
        'call' => ' ${t.vaWhDoneCall}',
        'alarm' => ' ${t.vaWhDoneAlarm}',
        'timer' => ' ${t.vaWhDoneTimer}',
        _ => '',
      };
      return '${t.vaWhSaid(e.said)}$tail';
    }
    return switch (e.verdict) {
      WakeVerdict.notMe => t.vaWhMarkedNotMe,
      WakeVerdict.me => t.vaWhMarkedMe,
      WakeVerdict.none => t.vaWhNothing,
    };
  }

  @override
  Widget build(BuildContext context) {
    final ds = DsTokens.of(context);
    final ev = _events;
    final empty = ev != null && ev.isEmpty;
    return Scaffold(
      backgroundColor: ds.bg,
      appBar: AppBar(backgroundColor: ds.bg, title: Text(t.vaWhTitle)),
      body: ev == null
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              key: const Key('wake-history-list'),
              padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.xs, Gap.lg, Gap.xl),
              children: [
                _header(ds, ev),
                if (empty) ...[
                  const SizedBox(height: Gap.lg),
                  DsEmptyState(
                      icon: Icons.hearing_rounded,
                      title: t.vaWhEmpty,
                      benefit: t.vaWhEmptyBody),
                ],
                for (final d in WakeDay.group(ev)) ...[
                  DsSectionHeader(_dayTitle(d.day)),
                  _group(ds, [for (final e in d.events) _item(ds, e)]),
                ],
                const SizedBox(height: Gap.md),
                _note(ds, Icons.lock_rounded, t.vaWhPrivacy),
              ],
            ),
      bottomNavigationBar: ev == null
          ? null
          : Container(
              color: ds.bg,
              padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.md),
              child: SafeArea(
                top: false,
                child: DsButton.danger(
                    buttonKey: const Key('wake-history-clear'),
                    label: t.vaWhClear,
                    icon: Icons.delete_outline_rounded,
                    expand: true,
                    onPressed: empty ? null : _clear),
              ),
            ),
    );
  }

  Widget _header(DsTokens ds, List<WakeEvent> ev) {
    final s = WakeTodayStats.of(ev, _now);
    final batt = _digits(WakeBattery.label(_st.listenMsToday, s.woke));
    return DsCard(
      child: Row(children: [
        _stat(ds, t.vaWhTimes(fmtInt(context, s.woke)), t.vaWhWokeToday,
            key: const Key('wake-history-woke')),
        _stat(ds, t.vaWhTimes(fmtInt(context, s.maybeWrong)), t.vaWhMaybeWrong,
            color: Brand.warnInk(context), key: const Key('wake-history-wrong')),
        Expanded(
          child: MergeSemantics(
              child: Tooltip(
            message: t.vaWhBatteryHow(_listenText()),
            child: InkWell(
              key: const Key('wake-history-battery'),
              borderRadius: BorderRadius.circular(DsRadius.small),
              onTap: () => ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(content: Text(t.vaWhBatteryHow(_listenText())))),
              child: ConstrainedBox(
                constraints: const BoxConstraints(minHeight: kMinTap),
                child: _statBody(ds, batt, t.vaWhBattery),
              ),
            ),
          )),
        ),
      ]),
    );
  }

  Widget _stat(DsTokens ds, String n, String label, {Color? color, Key? key}) =>
      Expanded(child: KeyedSubtree(key: key, child: _statBody(ds, n, label, color: color)));

  Widget _statBody(DsTokens ds, String n, String label, {Color? color}) {
    final tx = Theme.of(context).textTheme;
    return Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(n,
              style: tx.titleLarge
                  ?.copyWith(color: color ?? ds.text, fontWeight: FontWeight.w700)),
          Text(label, style: tx.bodySmall?.copyWith(color: ds.muted)),
        ]);
  }

  Widget _group(DsTokens ds, List<Widget> rows) => DsCard(
        padding: const EdgeInsets.symmetric(vertical: Gap.xs),
        child: Column(children: [
          for (var i = 0; i < rows.length; i++) ...[
            if (i > 0) Divider(height: 1, indent: Gap.lg, endIndent: Gap.lg, color: ds.border),
            rows[i],
          ]
        ]),
      );

  Widget _bubble(DsTokens ds, IconData icon, Color col) => Container(
        width: 36,
        height: 36,
        decoration: BoxDecoration(
            color: col.withValues(alpha: ds.isDark ? 0.22 : 0.12),
            borderRadius: BorderRadius.circular(DsRadius.small + 2)),
        child: Icon(icon,
            size: 20, color: ds.isDark ? Color.lerp(col, Colors.white, 0.35) : col),
      );

  Widget _item(DsTokens ds, WakeEvent e) {
    final unsure = !e.heardSomething;
    final tx = Theme.of(context).textTheme;
    return Padding(
      key: ValueKey('wake-history-item-${e.id}'),
      padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.sm + 2),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          _bubble(
              ds,
              unsure ? Icons.help_outline_rounded : Icons.record_voice_over_rounded,
              unsure ? Brand.warning : ds.primary),
          const SizedBox(width: Gap.md),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(_time(e.at),
                  style: tx.bodyLarge?.copyWith(color: ds.text, fontWeight: FontWeight.w600)),
              Text(_what(e), style: tx.bodyMedium?.copyWith(color: ds.muted)),
            ]),
          ),
        ]),
        if (e.asks) ...[
          const SizedBox(height: Gap.sm),
          Row(children: [
            const SizedBox(width: 48),
            Expanded(
                child: DsButton.secondary(
                    buttonKey: ValueKey('wake-history-notme-${e.id}'),
                    label: t.vaWhNotMe,
                    expand: true,
                    onPressed: () => _answer(e, WakeVerdict.notMe))),
            const SizedBox(width: Gap.sm),
            Expanded(
                child: DsButton.secondary(
                    buttonKey: ValueKey('wake-history-me-${e.id}'),
                    label: t.vaWhYesMe,
                    expand: true,
                    onPressed: () => _answer(e, WakeVerdict.me))),
          ]),
        ],
      ]),
    );
  }

  Widget _note(DsTokens ds, IconData icon, String text) => Container(
        padding: const EdgeInsets.all(Gap.md),
        decoration: BoxDecoration(
            color: ds.successBg, borderRadius: BorderRadius.circular(DsRadius.card)),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(icon, size: 20, color: ds.successInk),
          const SizedBox(width: Gap.sm),
          Expanded(
              child: Text(text,
                  style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: ds.successInk))),
        ]),
      );
}

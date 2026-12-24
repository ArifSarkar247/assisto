import 'package:flutter/material.dart';
import '../../ds/ds.dart';
import 'package:provider/provider.dart';

import '../../l10n/app_localizations.dart';
import '../../ps/ps_circle.dart';
import '../../state.dart';
import '../../theme.dart';
import '../../widgets/app_sheet.dart' show withNavBarInset;
import 'liaison_screen.dart';
import 'pa_schedule_screen.dart';
import 'ps_pickup_sheet.dart';

/// pssec: Personal Secretary "Today" — one page for today's meetings (with
/// clash warnings), follow-ups that are late / due, today's reminders and
/// bills. Built by the server ONLY from the user's own rows (GET /ps/today;
/// no AI, nothing invented). Meeting people and follow-up counterparts picked
/// from My Circle get a one-tap "Tell / Remind" that opens their encrypted
/// chat with a ready draft. Flag `ps_secretary`.
class PsTodayScreen extends StatefulWidget {
  const PsTodayScreen({super.key});

  @override
  State<PsTodayScreen> createState() => _PsTodayScreenState();
}

class _PsTodayScreenState extends State<PsTodayScreen> {
  Map<String, dynamic>? _brief;
  bool _failed = false;
  int _loadSeq = 0; // rel-17-18: only the newest load may paint
  final _doneBusy = <int>{}; // rel-17-18: Done in flight

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final seq = ++_loadSeq;
    setState(() => _failed = false);
    try {
      // rows-15-17: the brief is judged on THIS phone's clock (meeting times
      // are saved as the phone's wall time; a phone abroad is not on Dhaka time)
      final off = DateTime.now().timeZoneOffset.inMinutes;
      final b = await context.read<AppState>().api.getJson('/ps/today?tz_offset_min=$off');
      // rel-17-18: a slow older load (pull-to-refresh, then Done) must not
      // paint over a newer one (the done follow-up came back)
      if (!mounted || seq != _loadSeq) return;
      setState(() => _brief = b);
    } catch (_) {
      if (!mounted || seq != _loadSeq) return;
      setState(() => _failed = true);
      // rel-17-18: a REFRESH that fails while the last brief is on screen
      // used to fail silently — the old brief looked current (a follow-up
      // just marked Done still listed). Say it honestly; the brief stays.
      if (_brief != null) {
        final t = AppLocalizations.of(context);
        ScaffoldMessenger.maybeOf(context)
            ?.showSnackBar(SnackBar(content: Text(t.psecLoadFailed)));
      }
    }
  }

  bool get _bn => Localizations.localeOf(context).languageCode == 'bn';
  String _txt(Map m, String key) => '${m['${key}_${_bn ? 'bn' : 'en'}'] ?? ''}';
  String _line(Map m) => '${m[_bn ? 'bn' : 'en'] ?? ''}';

  Future<void> _open(Widget screen) async {
    await Navigator.of(context).push(MaterialPageRoute(builder: (_) => screen));
    if (mounted) _load();
  }

  Future<void> _pickup() async {
    final added = await showPsPickupSheet(context);
    if (added == true && mounted) _load();
  }

  Future<void> _markDone(Map line) async {
    final t = AppLocalizations.of(context);
    final id = (line['src'] as Map?)?['id'];
    if (id is! int || _doneBusy.contains(id)) return; // rel-17-18: double tap = one Done
    _doneBusy.add(id);
    try {
      await context.read<AppState>().api.updateItem('pa/followups', id, {
        'status': 'done',
        'completed_at': DateTime.now().toUtc().toIso8601String(),
      });
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(t.psecDoneToast)));
      _load();
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(t.saveFailed)));
    } finally {
      _doneBusy.remove(id);
    }
  }

  Future<void> _tell(Map line, Map<String, dynamic> p) async {
    final t = AppLocalizations.of(context);
    final at = DateTime.tryParse('${line['start'] ?? ''}');
    final when = at == null ? '' : psWhen(context, at);
    final place = '${line['place'] ?? ''}'.trim();
    await psOpenChatWithDraft(context,
        circleId: p['id'] as int,
        name: '${p['name']}',
        text: t.psecInviteText('${p['name']}', '${line['title'] ?? ''}',
            place.isEmpty ? when : '$when, $place'));
  }

  Future<void> _remind(Map line, Map<String, dynamic> p) async {
    final t = AppLocalizations.of(context);
    final id = (line['src'] as Map?)?['id'];
    await psOpenChatWithDraft(context,
        circleId: p['id'] as int,
        name: '${p['name']}',
        text: t.psecNudgeText('${p['name']}', '${line['title'] ?? ''}'));
    if (!mounted || id is! int) return;
    try {
      await context.read<AppState>().api.updateItem('pa/followups', id,
          {'last_nudged_at': DateTime.now().toUtc().toIso8601String()});
    } catch (_) {} // best-effort: the nudge time is a convenience; the chat already opened
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final b = _brief;
    final children = <Widget>[_actions(t)];
    if (_failed && b == null) {
      children.add(_failedBox(t));
    } else if (b == null) {
      children.add(const Padding(
          padding: EdgeInsets.all(Gap.xl),
          child: Center(child: CircularProgressIndicator())));
    } else if (b['empty'] == true) {
      children.add(_empty(t));
    } else {
      final next = b['next'];
      if (next is Map) children.add(_nextCard(next));
      for (final s in (b['sections'] as List? ?? const [])) {
        if (s is Map) children.add(_section(t, s));
      }
      children.add(Padding(
        padding: const EdgeInsets.only(top: Gap.sm),
        child: Text(t.psecGroundedNote,
            style: Theme.of(context).textTheme.bodySmall?.copyWith(
                color: Theme.of(context).colorScheme.ds.muted)),
      ));
    }
    return Scaffold(
      appBar: AppBar(title: Text(t.psecTodayTitle), actions: [
        IconButton(
            tooltip: t.retry,
            onPressed: _load,
            icon: const Icon(Icons.refresh_rounded)),
      ]),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          key: const ValueKey('ps-today-list'),
          padding: withNavBarInset(context, const EdgeInsets.all(Gap.md)),
          children: children,
        ),
      ),
    );
  }

  /// design-1-batch-a: the three ways to add something sit in ONE row of
  /// equal tiles (icon over a word) instead of three stacked, uneven buttons
  /// that took a third of the screen.
  Widget _actions(AppLocalizations t) => Padding(
        padding: const EdgeInsets.only(bottom: Gap.md),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Expanded(child: _actionTile(const ValueKey('ps-act-pickup'), Icons.content_paste_go_rounded, t.psecPickupTitle, _pickup)),
          const SizedBox(width: Gap.sm),
          Expanded(child: _actionTile(const ValueKey('ps-act-meeting'), Icons.event_rounded, t.psecAddMeeting, () => _open(const PaScheduleScreen()))),
          const SizedBox(width: Gap.sm),
          Expanded(child: _actionTile(const ValueKey('ps-act-followup'), Icons.forward_to_inbox_rounded, t.psecAddFollowup, () => _open(const LiaisonScreen()))),
        ]),
      );

  Widget _actionTile(Key key, IconData icon, String label, VoidCallback onTap) {
    final cs = Theme.of(context).colorScheme;
    return OutlinedButton(
      key: key,
      onPressed: onTap,
      style: OutlinedButton.styleFrom(
        backgroundColor: cs.ds.card,
        foregroundColor: cs.ds.primaryInk,
        side: BorderSide(color: cs.ds.border, width: 1.2),
        minimumSize: const Size(kMinTap, 88),
        padding: const EdgeInsets.symmetric(horizontal: Gap.xs, vertical: Gap.sm),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(DsRadius.button)),
      ),
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        Icon(icon, size: 24),
        const SizedBox(height: Gap.xs),
        Text(label,
            textAlign: TextAlign.center,
            softWrap: true,
            style: Theme.of(context).textTheme.labelLarge?.copyWith(color: cs.ds.primaryInk)),
      ]),
    );
  }

  Widget _failedBox(AppLocalizations t) => Padding(
        padding: const EdgeInsets.all(Gap.lg),
        child: Column(children: [
          Text(t.psecLoadFailed, textAlign: TextAlign.center),
          const SizedBox(height: Gap.md),
          DsButton(onPressed: _load, icon: Icons.refresh_rounded, label: t.retry),
        ]),
      );

  Widget _empty(AppLocalizations t) {
    final cs = Theme.of(context).colorScheme;
    return Container(
      key: const ValueKey('ps-today-empty'),
      padding: const EdgeInsets.all(Gap.lg),
      decoration: BoxDecoration(
        color: cs.ds.cardHighest,
        borderRadius: BorderRadius.circular(Radii.md),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Icon(Icons.wb_sunny_rounded, size: 40, color: cs.primary),
        const SizedBox(height: Gap.sm),
        Text(t.psecEmptyBenefit,
            textAlign: TextAlign.center,
            style: Theme.of(context)
                .textTheme
                .titleMedium
                ?.copyWith(fontWeight: FontWeight.w700)),
        const SizedBox(height: Gap.sm),
        Text(t.psecEmptyHow,
            textAlign: TextAlign.center,
            style: AType.bodyMedium.copyWith(color: cs.ds.muted)),
        const SizedBox(height: Gap.md),
        DsButton(buttonKey: const ValueKey('ps-empty-add'), onPressed: () => _open(const PaScheduleScreen()), icon: Icons.event_rounded, label: t.psecAddMeeting),
      ]),
    );
  }

  Widget _nextCard(Map next) {
    final cs = Theme.of(context).colorScheme;
    return Padding(padding: const EdgeInsets.only(bottom: Gap.md), child: DsSurface(color: cs.ds.primarySoft,
        padding: const EdgeInsets.all(Gap.md),
        child: Row(children: [
          Icon(Icons.schedule_rounded, color: cs.ds.primaryInk),
          const SizedBox(width: Gap.md),
          Expanded(
            child: Text(_line(next),
                style: AType.bodyMedium.copyWith(
                    color: cs.ds.primaryInk, fontWeight: FontWeight.w700)),
          ),
        ]),
      ));
  }

  Widget _section(AppLocalizations t, Map s) {
    final cs = Theme.of(context).colorScheme;
    final key = '${s['key']}';
    final lines = (s['lines'] as List? ?? const []).whereType<Map>().toList();
    return Padding(padding: const EdgeInsets.only(bottom: Gap.md), child: DsSurface(flat: true, borderColor: Theme.of(context).colorScheme.ds.border,
        padding: const EdgeInsets.all(Gap.md),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Semantics(
            header: true,
            child: Text(_txt(s, 'title'),
                style: AType.titleSmall
                    .copyWith(color: cs.primary, fontWeight: FontWeight.w700)),
          ),
          const SizedBox(height: Gap.sm),
          for (final l in lines) _lineTile(t, key, l),
        ]),
      ));
  }

  Widget _lineTile(AppLocalizations t, String section, Map l) {
    final cs = Theme.of(context).colorScheme;
    final people = psCirclePeople(l['circle']);
    final state = '${l['state'] ?? ''}';
    final late = state == 'overdue';
    // design-1-batch-a: the server joins a time clash with a warning sign;
    // the clash becomes its own small red line (the icon already warns).
    final full = _line(l);
    final cut = full.indexOf('\u26a0');
    final main = cut < 0 ? full : full.substring(0, cut).trim();
    final clash = cut < 0 ? '' : full.substring(cut + 1).replaceFirst('\ufe0f', '').trim();
    final buttons = <Widget>[];
    if (section == 'meetings') {
      for (final p in people) {
        buttons.add(DsButton.secondary(buttonKey: ValueKey('ps-tell-${p['id']}'), onPressed: () => _tell(l, p), icon: Icons.chat_rounded, label: t.psecTell('${p['name']}')));
      }
    } else if (section == 'followups') {
      for (final p in people) {
        buttons.add(DsButton.secondary(buttonKey: ValueKey('ps-remind-${p['id']}'), onPressed: () => _remind(l, p), icon: Icons.chat_rounded, label: t.psecRemind('${p['name']}')));
      }
      buttons.add(TextButton.icon(
        key: ValueKey('ps-done-${(l['src'] as Map?)?['id']}'),
        style: TextButton.styleFrom(minimumSize: const Size(48, 48)),
        onPressed: () => _markDone(l),
        icon: const Icon(Icons.check_circle_outline_rounded, size: 18),
        label: Text(t.psecMarkDone),
      ));
    }
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: Gap.xs),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Padding(
            padding: const EdgeInsets.only(top: 2),
            child: Icon(
                late
                    ? Icons.error_rounded
                    : (l['clash'] == true
                        ? Icons.warning_amber_rounded
                        : Icons.circle_outlined),
                size: 16,
                color: late || l['clash'] == true ? cs.error : cs.ds.muted),
          ),
          const SizedBox(width: Gap.sm),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(main,
                  style: AType.bodyMedium.copyWith(
                      color: late ? cs.error : cs.ds.text,
                      fontWeight: late ? FontWeight.w600 : FontWeight.normal)),
              if (clash.isNotEmpty)
                Text(clash,
                    key: const ValueKey('ps-clash-note'),
                    style: AType.bodySmall.copyWith(color: cs.error)),
            ]),
          ),
        ]),
        // design-1-batch-a: the buttons start exactly under the text (not
        // under the dot) and wrap onto a second line with room between.
        if (buttons.isNotEmpty)
          Padding(
            padding: const EdgeInsetsDirectional.only(start: 16 + Gap.sm, top: Gap.xs),
            child: Wrap(spacing: Gap.sm, runSpacing: Gap.sm, crossAxisAlignment: WrapCrossAlignment.center, children: buttons),
          ),
      ]),
    );
  }
}

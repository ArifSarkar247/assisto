import 'dart:async';
import 'dart:io';

import 'package:flutter/material.dart';
import '../../widgets/circle_people_filter.dart'; // circlea
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../api.dart';
import '../../kids_watch_api.dart';
import '../../l10n/app_localizations.dart';
import '../../state.dart';
import '../../theme.dart';
import '../../widgets/skeleton.dart' show SkeletonList;
import '../../ds/ds.dart';
import '../../widgets/app_sheet.dart';
import '../../widgets/fam_empty.dart';
import '../../widgets/notif_models.dart' show notifLocalizeDigits;
import '../../widgets/where_to_buy.dart';
import 'chip_widgets.dart';
import 'kw_recorder.dart';
import 'kw_settings_sheet.dart'; // gap-kidswatch
import 'school_plan_form.dart';
import 'package:assisto/safety/ad_block_context.dart' show AdBlockedState;
import '../../safe_plans/safe_plans_screen.dart' show showSafeCreditsOutSheet; // safeplans
import '../../widgets/num_input.dart'; // savesweep

/// kidswatch (owner idea 2, 28 Oct) — the PARENT side: kids GPS watches and
/// School Mode plans. Behind the server flag `kids_watch` (route owned by it).
///
/// Honest by design:
///  * a WATCH is fully automatic (left home / reached school / left the school
///    area / home / late); on a PHONE, School Mode is one big button the child
///    presses — no background location;
///  * SOS, school alerts and the last location are free on every plan; an
///    unpaid watch runs in "safety only" mode;
///  * there is NO listen-in feature, and the screen says so.
class KidsWatchScreen extends StatefulWidget {
  const KidsWatchScreen({super.key});

  @override
  State<KidsWatchScreen> createState() => _KidsWatchScreenState();
}

class _KidsWatchScreenState extends State<KidsWatchScreen>
    with AdBlockedState<KidsWatchScreen> {
  ApiClient get _api => context.read<AppState>().api;
  bool _loading = true;
  bool _failed = false;
  List<Map<String, dynamic>> _watches = const [];
  List<Map<String, dynamic>> _plans = const [];
  Map<String, dynamic> _cfg = const {};
  // chipbuy: tracker chips (bag / shoe) + chips the signed-in CHILD carries
  List<Map<String, dynamic>> _chips = const [];
  List<Map<String, dynamic>> _worn = const [];

  @override
  void initState() {
    super.initState();
    unawaited(_load());
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _failed = false;
    });
    // speed359: the chip list is requested together with the other three
    // (it used to wait for them); its failure still never hides the watches.
    final chipsF = _api.chipList().then<Map<String, dynamic>>((v) => v,
        onError: (Object _) => const <String, dynamic>{});
    try {
      final r = await Future.wait([_api.kwWatches(), _api.smPlans(), _api.kwConfig()]);
      // a chip list failure never hides the watches (shown as empty)
      // best-effort: chips are optional here; watches + plans still show
      final Map<String, dynamic> chips = await chipsF;
      if (!mounted) return;
      setState(() {
        _chips = kwRows(chips, 'chips');
        _worn = kwRows(chips, 'worn');
        _watches = kwRows(r[0], 'watches');
        _plans = kwRows(r[1], 'plans');
        _cfg = r[2];
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _failed = true;
      });
    }
  }

  String _d(String s) => notifLocalizeDigits(context, s);

  void _snack(String msg) =>
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));

  void _fail(Object e) {
    final t = AppLocalizations.of(context);
    _snack(e is ApiException && e.message.isNotEmpty ? e.message : t.kwActionFailed);
  }

  // ------------------------------------------------------------- actions

  Future<void> _addWatch() async {
    final ok = await showAppSheet<bool>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => _PairWatchSheet(cfg: _cfg),
    );
    if (ok == true) await _load();
  }

  Future<void> _addChip() async {
    // the chip exists as soon as the form is sent: reload however it closed
    await showAppSheet<bool>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => const ChipPairSheet(),
    );
    if (mounted) await _load();
  }

  bool get _nothing =>
      _watches.isEmpty && _plans.isEmpty && _chips.isEmpty && _worn.isEmpty;

  Future<void> _addPhonePlan() async {
    final ok = await showSchoolPlanForm(context);
    if (ok == true) await _load();
  }

  Future<void> _command(Map<String, dynamic> w, String kind) async {
    final t = AppLocalizations.of(context);
    try {
      await _api.kwCommand(w['id'] as int, kind);
      _snack(kind == 'find_watch' ? t.kwFindSent : t.kwLocateSent);
      await _load();
    } on ApiException catch (e) {
      if (!mounted) return;
      // safeplans: location requests used up -> the approved sheet
      if (e.reason == 'safe_credits_out') {
        await showSafeCreditsOutSheet(context, (e.body?['sheet'] as Map?)?.cast<String, dynamic>());
        return;
      }
      _fail(e);
    } catch (e) {
      if (mounted) _fail(e);
    }
  }

  Future<void> _openMap(Map<String, dynamic> live) async {
    final lat = live['lat'], lng = live['lng'];
    final uri = Uri.parse('https://www.google.com/maps/search/?api=1&query=$lat,$lng');
    try {
      if (!await launchUrl(uri, mode: LaunchMode.externalApplication) && mounted) {
        _snack(AppLocalizations.of(context).kwActionFailed);
      }
    } catch (_) {
      if (mounted) _snack(AppLocalizations.of(context).kwActionFailed);
    }
  }

  Future<void> _voice(Map<String, dynamic> w) async {
    await showAppSheet<void>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => _VoiceSheet(watch: w),
    );
    await _load();
  }

  // gap-kidswatch: one tap to CALL the watch — a normal call through the
  // phone's dialer (the watch rings and shows it; nothing silent, no
  // permission). The honest "emergency audio" for a watch.
  Future<void> _callWatch(Map<String, dynamic> w) async {
    final n = '${w['sim_phone'] ?? ''}';
    if (n.isEmpty) return;
    try {
      if (!await launchUrl(Uri(scheme: 'tel', path: n)) && mounted) {
        _snack(AppLocalizations.of(context).kwActionFailed);
      }
    } catch (_) {
      if (mounted) _snack(AppLocalizations.of(context).kwActionFailed);
    }
  }

  Future<void> _settings(Map<String, dynamic> w) async {
    final ok = await showAppSheet<bool>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => KwWatchSettingsSheet(watch: w),
    );
    if (ok == true) {
      if (mounted) _snack(AppLocalizations.of(context).kwgSaved);
      await _load();
    }
  }

  Future<void> _sms(Map<String, dynamic> w) => showAppSheet<void>(
        context: context,
        isScrollControlled: true,
        showDragHandle: true,
        builder: (_) => _SmsSheet(cfg: _cfg, code: '${w['code'] ?? ''}'),
      );

  Future<void> _plan(Map<String, dynamic>? plan, {Map<String, dynamic>? watch}) async {
    final ok = await showSchoolPlanForm(context, plan: plan, watch: watch);
    if (ok == true) await _load();
  }

  Future<void> _remove(Map<String, dynamic> w) async {
    final t = AppLocalizations.of(context);
    final yes = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true,
        title: Text(t.kwRemoveQ),
        content: Text(t.kwRemoveBody),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(t.cancel)),
          FilledButton(
              style: Brand.dangerButton(),
              onPressed: () => Navigator.pop(ctx, true),
              child: Text(t.kwRemove)),
        ],
      ),
    );
    if (yes != true || !mounted) return;
    try {
      await _api.kwRemove(w['id'] as int);
      await _load();
    } catch (e) {
      if (mounted) _fail(e);
    }
  }

  Future<void> _repair(Map<String, dynamic> w) async {
    try {
      await _api.kwRepair(w['id'] as int);
      if (mounted) await _sms(w);
      await _load();
    } catch (e) {
      if (mounted) _fail(e);
    }
  }

  Future<void> _deletePlan(Map<String, dynamic> p) async {
    final t = AppLocalizations.of(context);
    final yes = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true,
        title: Text(t.kwPlanDeleteQ),
        content: Text(t.kwPlanDeleteBody),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(t.cancel)),
          FilledButton(
              style: Brand.dangerButton(),
              onPressed: () => Navigator.pop(ctx, true),
              child: Text(t.kwRemove)),
        ],
      ),
    );
    if (yes != true || !mounted) return;
    try {
      await _api.smDelete(p['id'] as int);
      await _load();
    } catch (e) {
      if (mounted) _fail(e);
    }
  }

  // ------------------------------------------------------------- build

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(t.kwTitle)),
      floatingActionButton: _nothing || _loading || _failed
          ? null
          : FloatingActionButton.extended(
              heroTag: 'kw-fab',
              onPressed: _addMenu,
              icon: const Icon(Icons.add_rounded),
              label: Text(t.kwAdd)),
      body: _body(t),
    );
  }

  Future<void> _addMenu() async {
    final t = AppLocalizations.of(context);
    final pick = await showAppSheet<String>(
      context: context,
      showDragHandle: true,
      builder: (ctx) => Column(mainAxisSize: MainAxisSize.min, children: [
        ListTile(
          leading: const Icon(Icons.watch_rounded),
          title: Text(t.kwAddWatch),
          subtitle: Text(t.kwAddWatchSub),
          onTap: () => Navigator.pop(ctx, 'watch'),
        ),
        ListTile(
          leading: const Icon(Icons.smartphone_rounded),
          title: Text(t.kwAddPhonePlan),
          subtitle: Text(t.kwAddPhonePlanSub),
          onTap: () => Navigator.pop(ctx, 'phone'),
        ),
        ListTile(
          key: const ValueKey('kw-add-chip'),
          leading: const Icon(Icons.backpack_rounded),
          title: Text(t.chipAddTitle),
          subtitle: Text(t.chipAddSub),
          onTap: () => Navigator.pop(ctx, 'chip'),
        ),
      ]),
    );
    if (pick == 'chip') await _addChip();
    if (pick == 'watch') await _addWatch();
    if (pick == 'phone') await _addPhonePlan();
  }

  Widget _body(AppLocalizations t) {
    // designv2: DS loader + error states
    if (_loading) return const SkeletonList(count: 3);
    if (_failed) {
      return ListView(padding: const EdgeInsets.all(Gap.lg), children: [
        DsEmptyState(
            icon: Icons.cloud_off_rounded, title: t.kwLoadFailed, actionLabel: t.kwRetry, onAction: _load),
      ]);
    }
    if (_nothing) {
      return FamEmptyState(
        icon: Icons.watch_rounded,
        title: t.kwEmptyTitle,
        benefit: t.kwEmptyBenefit,
        primaryLabel: t.kwAddWatch,
        primaryIcon: Icons.watch_rounded,
        onPrimary: _addWatch,
        secondaryLabel: t.kwAddPhonePlan,
        onSecondary: _addPhonePlan,
        steps: [t.kwStep1, t.kwStep2, t.kwStep3, t.kwStep4],
        header: _HonestCard(),
        footer: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          SizedBox(
            height: 48,
            child: OutlinedButton.icon(
              key: const ValueKey('kw-empty-chip'),
              onPressed: _addChip,
              icon: const Icon(Icons.backpack_rounded),
              label: Text(t.chipAddTitle, textAlign: TextAlign.center),
            ),
          ),
          const WhereToBuyLink(product: BuyProduct.kidsWatch),
          const WhereToBuyLink(product: BuyProduct.chip),
        ]),
      );
    }
    final phonePlans = _plans.where((p) => p['mode'] == 'phone').toList();
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.md, 96)),
        children: [
          for (final w in _worn) ChipWornCard(worn: w),
          // design-1-batch-e: the child's card comes first; the honest card
          // (always visible) moves under the cards instead of above them
          for (final w in _watches) _watchCard(t, w),
          for (final c in _chips)
            ChipCard(
              chip: c,
              plan: c['school_plan_id'] == null
                  ? null
                  : _plans.firstWhere((p) => p['id'] == c['school_plan_id'],
                      orElse: () => <String, dynamic>{}),
              onChanged: _load,
            ),
          if (phonePlans.isNotEmpty) ...[
            Padding(
              padding: const EdgeInsets.fromLTRB(Gap.xs, Gap.md, Gap.xs, Gap.xs),
              child: Text(t.kwPhonePlansHeading,
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
            ),
            for (final p in phonePlans) _planCard(t, p),
          ],
          const SizedBox(height: Gap.sm),
          _HonestCard(),
        ],
      ),
    );
  }

  Widget _chip(String text, Color bg, Color fg) => Container(
        padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xxs),
        decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(12)),
        child: Text(text, style: AType.labelMedium.copyWith(color: fg)),
      );

  Widget _watchCard(AppLocalizations t, Map<String, dynamic> w) {
    final mine = w['mine'] == true;
    final paired = w['state'] == 'paired';
    final full = w['mode'] == 'full';
    final live = w['live'] is Map ? (w['live'] as Map).cast<String, dynamic>() : null;
    final battery = w['battery'];
    final tk = DsTokens.of(context);
    final lowBattery = battery is num && battery <= 20;
    final planId = w['school_plan_id'];
    final plan = planId == null
        ? null
        : _plans.firstWhere((p) => p['id'] == planId, orElse: () => <String, dynamic>{});
    return Card(
      margin: const EdgeInsets.only(bottom: Gap.md),
      child: Padding(
        padding: const EdgeInsets.all(Gap.md),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            DsAvatar(size: 40, child: Icon(Icons.watch_rounded, size: 22, color: tk.primaryInk)),
            const SizedBox(width: Gap.md),
            Expanded(
                child: Text('${w['child_name']}',
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                        color: tk.text, fontWeight: FontWeight.w700))),
            if (battery != null) ...[
              Icon(lowBattery ? Icons.battery_alert_rounded : Icons.battery_std_rounded,
                  size: 18, color: lowBattery ? tk.dangerInk : tk.muted),
              const SizedBox(width: Gap.xxs),
              Text(t.kwBattery(_d('$battery')),
                  style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                      color: lowBattery ? tk.dangerInk : tk.text,
                      fontWeight: lowBattery ? FontWeight.w700 : null)),
            ],
          ]),
          const SizedBox(height: Gap.xs),
          Wrap(spacing: Gap.xs, runSpacing: Gap.xs, children: [
            if (!paired)
              _chip(w['state'] == 'pending' ? t.kwWaitingWatch : t.kwPairExpired,
                  w['state'] == 'pending' ? tk.cardHighest : tk.dangerBg,
                  w['state'] == 'pending' ? tk.text : tk.dangerInk),
            if (paired)
              _chip(w['online'] == true ? t.kwOnline : t.kwOffline,
                  w['online'] == true ? DsTokens.of(context).primarySoft : DsTokens.of(context).cardHighest,
                  w['online'] == true ? DsTokens.of(context).primaryInk : DsTokens.of(context).muted),
            if (paired)
              _chip(full ? t.kwModeFull : t.kwModeSafety,
                  full ? tk.primarySoft : tk.cardHighest,
                  full ? tk.primaryInk : tk.text),
          ]),
          if (w['sos_at'] != null) ...[
            const SizedBox(height: Gap.sm),
            _sosBanner(t, w, live),
          ],
          if (paired && !full) ...[
            const SizedBox(height: Gap.xs),
            Text(t.kwSafetyOnlyNote(_d('${_cfg['month_credits'] ?? ''}')),
                style: AType.bodySmall.copyWith(color: DsTokens.of(context).muted)),
          ],
          const SizedBox(height: Gap.sm),
          if (live != null)
            ListTile(
              contentPadding: EdgeInsets.zero,
              leading: const Icon(Icons.place_rounded),
              title: Text(t.kwLastSeenAt(_d(kwClock(live['at'])))),
              subtitle: Text(live['source'] == 'wifi' ? t.kwSourceWifi : t.kwSourceGps),
              trailing: const Icon(Icons.open_in_new_rounded),
              onTap: () => _openMap(live),
            )
          else
            Text(paired ? t.kwNoLocationYet : t.kwPairHint,
                style: AType.bodyMedium.copyWith(color: DsTokens.of(context).muted)),
          if (plan != null && plan.isNotEmpty) _todayLine(t, plan),
          if (mine) _sosLine(t, w),
          const SizedBox(height: Gap.md),
          // design-1-batch-e: the everyday actions as equal tiles (they were
          // up to nine mixed buttons wrapping in any order)
          _quickRow([
            if ('${w['sim_phone'] ?? ''}'.isNotEmpty)
              _quick(ValueKey('kwg-call-${w['id']}'), Icons.call_rounded, t.kwgCallWatch,
                  () => _callWatch(w)),
            if (paired) ...[
              _quick(null, Icons.my_location_rounded, t.kwLocateNow,
                  () => _command(w, 'locate_now')),
              _quick(null, Icons.notifications_active_rounded, t.kwRingWatch,
                  () => _command(w, 'find_watch')),
              _quick(null, Icons.record_voice_over_rounded, t.kwVoiceMessages, () => _voice(w)),
            ],
          ]),
          if (mine) ...[
            const SizedBox(height: Gap.sm),
            // review fix: both buttons the same height when one label wraps
            IntrinsicHeight(child: Row(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Expanded(
                child: OutlinedButton.icon(
                    style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(kMinTap)),
                    onPressed: () => _plan(plan != null && plan.isNotEmpty ? plan : null, watch: w),
                    icon: const Icon(Icons.school_rounded),
                    label: Text(plan != null && plan.isNotEmpty ? t.kwEditSchoolMode : t.kwSetSchoolMode,
                        textAlign: TextAlign.center)),
              ),
              const SizedBox(width: Gap.sm),
              Expanded(
                child: OutlinedButton.icon(
                    key: ValueKey('kwg-settings-${w['id']}'),
                    style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(kMinTap)),
                    onPressed: () => _settings(w),
                    icon: const Icon(Icons.tune_rounded),
                    label: Text(t.kwgSettings, textAlign: TextAlign.center)),
              ),
            ])),
            if (!paired) ...[
              const SizedBox(height: Gap.sm),
              OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(kMinTap)),
                  onPressed: () => _repair(w),
                  icon: const Icon(Icons.sms_rounded),
                  label: Text(t.kwSmsSetup)),
            ],
            const SizedBox(height: Gap.xs),
            Row(children: [
              if (paired)
                TextButton.icon(
                    onPressed: () => _sms(w),
                    icon: const Icon(Icons.sms_rounded),
                    label: Text(t.kwSmsSetup)),
              const Spacer(),
              TextButton.icon(
                  onPressed: () => _remove(w),
                  icon: Icon(Icons.delete_outline_rounded, color: tk.dangerInk),
                  label: Text(t.kwRemove,
                      style: Theme.of(context).textTheme.labelLarge?.copyWith(color: tk.dangerInk))),
            ]),
          ],
        ]),
      ),
    );
  }

  /// Equal-width action tiles, two per row (four in one row on wide screens).
  Widget _quickRow(List<Widget> tiles) {
    if (tiles.isEmpty) return const SizedBox.shrink();
    final rows = <Widget>[];
    for (var i = 0; i < tiles.length; i += 2) {
      if (i > 0) rows.add(const SizedBox(height: Gap.sm));
      rows.add(IntrinsicHeight(
        child: Row(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Expanded(child: tiles[i]),
          const SizedBox(width: Gap.sm),
          Expanded(child: i + 1 < tiles.length ? tiles[i + 1] : const SizedBox()),
        ]),
      ));
    }
    return Column(children: rows);
  }

  Widget _quick(Key? key, IconData icon, String label, VoidCallback onTap) {
    final tk = DsTokens.of(context);
    return Material(
      color: tk.primarySoft,
      borderRadius: BorderRadius.circular(DsRadius.card),
      child: InkWell(
        key: key,
        borderRadius: BorderRadius.circular(DsRadius.card),
        onTap: onTap,
        child: ConstrainedBox(
          constraints: const BoxConstraints(minHeight: 64),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.sm),
            child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
              Icon(icon, color: tk.primaryInk),
              const SizedBox(height: Gap.xs),
              Text(label,
                  textAlign: TextAlign.center,
                  style: Theme.of(context).textTheme.labelLarge?.copyWith(color: tk.primaryInk)),
            ]),
          ),
        ),
      ),
    );
  }

  // gap-kidswatch: an SOS from the watch in the last hour — red, first, with
  // the two things a parent does next: call the watch, see where.
  Widget _sosBanner(AppLocalizations t, Map<String, dynamic> w, Map<String, dynamic>? live) {
    final tk = DsTokens.of(context);
    final sim = '${w['sim_phone'] ?? ''}';
    return Container(
      key: ValueKey('kwg-sos-${w['id']}'),
      padding: const EdgeInsets.all(Gap.md),
      decoration: BoxDecoration(color: tk.dangerBg, borderRadius: BorderRadius.circular(12)),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Icon(Icons.sos_rounded, color: tk.dangerInk),
          const SizedBox(width: Gap.sm),
          Expanded(
              child: Text(t.kwgSosNowTitle('${w['child_name']}', _d(kwClock(w['sos_at']))),
                  style: AType.titleSmall.copyWith(color: tk.dangerInk))),
        ]),
        const SizedBox(height: Gap.xs),
        Text(sim.isNotEmpty ? t.kwgSosNowBody : t.kwgSosNowNoSim,
            style: AType.bodyMedium.copyWith(color: tk.dangerInk)),
        const SizedBox(height: Gap.sm),
        Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
          if (sim.isNotEmpty)
            FilledButton.icon(
                key: ValueKey('kwg-sos-call-${w['id']}'),
                style: Brand.dangerButton(),
                onPressed: () => _callWatch(w),
                icon: const Icon(Icons.call_rounded),
                label: Text(t.kwgCallWatch)),
          if (live != null)
            OutlinedButton.icon(
                onPressed: () => _openMap(live),
                icon: const Icon(Icons.place_rounded),
                label: Text(t.kwgSeeWhere)),
        ]),
      ]),
    );
  }

  // gap-kidswatch: say plainly who the SOS button calls — or that it calls
  // nobody (then one tap to fix it).
  Widget _sosLine(AppLocalizations t, Map<String, dynamic> w) {
    final tk = DsTokens.of(context);
    final nums = ((w['sos_numbers'] as List?) ?? const []).map((e) => '$e').toList();
    if (nums.isNotEmpty) {
      return Padding(
        padding: const EdgeInsets.only(top: Gap.xs),
        child: Text(t.kwgSosCalls(_d(nums.join(', '))),
            key: ValueKey('kwg-sosline-${w['id']}'),
            style: AType.bodySmall.copyWith(color: tk.muted)),
      );
    }
    return Padding(
      padding: const EdgeInsets.only(top: Gap.xs),
      child: Row(key: ValueKey('kwg-sosnone-${w['id']}'), children: [
        Icon(Icons.warning_amber_rounded, color: tk.dangerInk),
        const SizedBox(width: Gap.xs),
        Expanded(
            child: Text(t.kwgSosNone,
                style: AType.bodyMedium.copyWith(color: tk.dangerInk))),
      ]),
    );
  }

  Widget _todayLine(AppLocalizations t, Map<String, dynamic> plan) {
    final today = (plan['today'] as Map?)?.cast<String, dynamic>() ?? const {};
    final st = '${today['state'] ?? 'idle'}';
    final label = switch (st) {
      'at_home' => t.kwStateAtHome,
      'to_school' => t.kwStateToSchool,
      'at_school' => t.kwStateAtSchool,
      'to_home' => t.kwStateToHome,
      'home' => t.kwStateHome,
      _ => today['school_day'] == true ? t.kwStateIdle : t.kwStateNoSchool,
    };
    return Padding(
      padding: const EdgeInsets.only(top: Gap.xs),
      child: Row(children: [
        const Icon(Icons.school_rounded, size: 18),
        const SizedBox(width: Gap.xs),
        Expanded(child: Text(t.kwTodayLine(label), style: AType.bodyMedium)),
      ]),
    );
  }

  Widget _planCard(AppLocalizations t, Map<String, dynamic> p) {
    final scheme = Theme.of(context).colorScheme;
    final accepted = p['accepted'] == true;
    final enabled = p['enabled'] == true;
    // circlea: a co-guardian sees the plan read-only (the parent who set it
    // up edits / removes it); everyone sees who else watches.
    final mine = p['mine'] != false;
    final watchers = [
      for (final w in (p['watchers'] as List? ?? const []))
        if (w is Map && '${w['name'] ?? ''}'.trim().isNotEmpty) '${w['name']}'.trim()
    ];
    final owners = [
      for (final w in (p['watchers'] as List? ?? const []))
        if (w is Map && w['owner'] == true) '${w['name'] ?? ''}'.trim()
    ];
    final ownerName = owners.isEmpty ? '' : owners.first;
    return Card(
      margin: const EdgeInsets.only(bottom: Gap.md),
      child: Padding(
        padding: const EdgeInsets.all(Gap.md),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Icon(Icons.smartphone_rounded, color: scheme.primary),
            const SizedBox(width: Gap.sm),
            Expanded(child: Text('${p['child_name']}', style: AType.titleMedium)),
          ]),
          const SizedBox(height: Gap.xs),
          Text(!enabled
              ? t.kwPlanStopped
              : (accepted ? t.kwPlanActivePhone : t.kwPlanWaitingChild),
              style: AType.bodyMedium.copyWith(color: DsTokens.of(context).muted)),
          if (enabled && accepted) _todayLine(t, p),
          if (watchers.isNotEmpty) ...[
            const SizedBox(height: Gap.xs),
            Text(t.cgaSeenBy(watchers.join(', ')),
                key: ValueKey('cga-plan-watchers-${p['id']}'),
                style: AType.bodyMedium.copyWith(color: DsTokens.of(context).muted)),
          ],
          if (!mine && ownerName.isNotEmpty) ...[
            const SizedBox(height: Gap.xxs),
            Text(t.cgaSetUpBy(ownerName),
                style: AType.bodyMedium.copyWith(color: DsTokens.of(context).muted)),
          ],
          const SizedBox(height: Gap.sm),
          Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
            if (mine)
              OutlinedButton.icon(
                  onPressed: () => _plan(p),
                  icon: const Icon(Icons.edit_rounded),
                  label: Text(t.kwEditSchoolMode)),
            OutlinedButton.icon(
                onPressed: () => showSchoolEvents(context, p),
                icon: const Icon(Icons.history_rounded),
                label: Text(t.kwHistory)),
            if (mine)
              TextButton.icon(
                  onPressed: () => _deletePlan(p),
                  icon: Icon(Icons.delete_outline_rounded, color: DsTokens.of(context).dangerInk),
                  label: Text(t.kwRemove, style: AType.bodyMedium.copyWith(color: DsTokens.of(context).dangerInk))),
          ]),
        ]),
      ),
    );
  }
}

/// Always visible: what is automatic, what is not, and what we never do.
class _HonestCard extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    return Card(
      color: DsTokens.of(context).cardHigh,
      margin: const EdgeInsets.only(bottom: Gap.md),
      child: Padding(
        padding: const EdgeInsets.all(Gap.md),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Icon(Icons.verified_user_rounded, color: scheme.primary),
            const SizedBox(width: Gap.sm),
            Expanded(child: Text(t.kwHonestTitle, style: AType.titleSmall)),
          ]),
          const SizedBox(height: Gap.xs),
          Text(t.kwHonestWatch, style: AType.bodyMedium),
          const SizedBox(height: Gap.xs),
          Text(t.kwHonestPhone, style: AType.bodyMedium),
          const SizedBox(height: Gap.xs),
          Text(t.kwHonestFree, style: AType.bodyMedium),
          const SizedBox(height: Gap.xs),
          Text(t.kwNoListening, style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w600)),
        ]),
      ),
    );
  }
}

// =================================================================== pair

class _PairWatchSheet extends StatefulWidget {
  const _PairWatchSheet({required this.cfg});
  final Map<String, dynamic> cfg;

  @override
  State<_PairWatchSheet> createState() => _PairWatchSheetState();
}

class _PairWatchSheetState extends State<_PairWatchSheet> {
  final _code = TextEditingController();
  final _name = TextEditingController();
  final _sos = TextEditingController();
  final _sim = TextEditingController(); // gap-kidswatch
  List<Map<String, dynamic>> _people = const [];
  final Set<int> _guardians = {};
  bool _busy = false;
  String _error = '';
  Map<String, dynamic>? _done;

  @override
  void initState() {
    super.initState();
    // gap-kidswatch: the watch's SOS button must call SOMEONE — start with
    // the parent's own number (they can change or add more)
    _sos.text = context.read<AppState>().user?.phone ?? '';
    unawaited(_loadPeople());
  }

  Future<void> _loadPeople() async {
    try {
      final r = await context.read<AppState>().api.smPeople();
      if (mounted) setState(() => _people = kwRows(r, 'people'));
    } catch (_) {}
  }

  @override
  void dispose() {
    _code.dispose();
    _name.dispose();
    _sos.dispose();
    _sim.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    final t = AppLocalizations.of(context);
    final code = _code.text.replaceAll(RegExp(r'\D'), '');
    if (code.length < 10 || code.length > 15) {
      setState(() => _error = t.kwCodeInvalid);
      return;
    }
    if (_name.text.trim().isEmpty) {
      setState(() => _error = t.kwNameRequired);
      return;
    }
    // gap-kidswatch: every SOS number must be dialable (the server refuses
    // the whole pairing otherwise, with a vaguer message)
    final sosIn = kwSplitNumbers(_sos.text);
    final simIn = kwLatinDigits(_sim.text);
    if (sosIn.any((n) => !kwPhoneOk(n)) || (simIn.isNotEmpty && !kwPhoneOk(simIn))) {
      setState(() => _error = t.kwgBadPhone);
      return;
    }
    setState(() {
      _busy = true;
      _error = '';
    });
    try {
      final sos = kwSplitNumbers(_sos.text);
      final r = await context.read<AppState>().api.kwPair(
          code: code, childName: _name.text.trim(), guardianIds: _guardians.toList(),
          sosNumbers: sos, simPhone: kwLatinDigits(_sim.text));
      if (mounted) setState(() => _done = r);
    } catch (e) {
      if (mounted) {
        setState(() => _error = e is ApiException && e.message.isNotEmpty ? e.message : t.kwActionFailed);
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    if (_done != null) {
      return _SmsSheet(cfg: widget.cfg, code: _code.text.replaceAll(RegExp(r'\D'), ''),
          onDone: () => Navigator.of(context).pop(true));
    }
    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Text(t.kwAddWatch, style: AType.titleLarge),
        const SizedBox(height: Gap.xs),
        Text(t.kwPairIntro, style: AType.bodyMedium),
        const WhereToBuyLink(product: BuyProduct.kidsWatch, dense: true),
        const SizedBox(height: Gap.sm),
        TextField(
          controller: _name,
          textCapitalization: TextCapitalization.words,
          decoration: InputDecoration(labelText: t.kwChildName, border: const OutlineInputBorder()),
        ),
        const SizedBox(height: Gap.md),
        TextField(
          controller: _code,
          keyboardType: TextInputType.number,
          inputFormatters: [const LatinDigitsFormatter(), FilteringTextInputFormatter.digitsOnly],
          decoration: InputDecoration(
              labelText: t.kwCodeLabel,
              helperText: t.kwCodeHelp,
              helperMaxLines: 3,
              border: const OutlineInputBorder()),
        ),
        const SizedBox(height: Gap.md),
        TextField(
          key: const ValueKey('kwg-pair-sos'),
          controller: _sos,
          keyboardType: TextInputType.phone,
          inputFormatters: const [LatinDigitsFormatter()],
          decoration: InputDecoration(
              labelText: t.kwSosNumbers,
              helperText: t.kwgSosHelpDefault,
              helperMaxLines: 4,
              border: const OutlineInputBorder()),
        ),
        const SizedBox(height: Gap.md),
        TextField(
          key: const ValueKey('kwg-pair-sim'),
          controller: _sim,
          keyboardType: TextInputType.phone,
          inputFormatters: const [LatinDigitsFormatter()],
          decoration: InputDecoration(
              labelText: t.kwgSimLabel,
              helperText: t.kwgSimHelp,
              helperMaxLines: 3,
              border: const OutlineInputBorder()),
        ),
        if (_people.isNotEmpty) ...[
          const SizedBox(height: Gap.md),
          Text(t.kwWhoElseSees, style: AType.titleSmall),
          // circlea: Family first + chips/search
          CirclePeopleList(
            listKey: 'pick-kidswatch',
            rows: _people,
            rowBuilder: (_, p) => CheckboxListTile(
              value: _guardians.contains(p['id']),
              title: Text('${p['name']}'),
              onChanged: (v) => setState(() {
                if (v == true) {
                  _guardians.add(p['id'] as int);
                } else {
                  _guardians.remove(p['id']);
                }
              }),
            ),
          ),
        ],
        if (_error.isNotEmpty) ...[
          const SizedBox(height: Gap.sm),
          Text(_error, style: AType.bodyMedium.copyWith(color: DsTokens.of(context).dangerInk)),
        ],
        const SizedBox(height: Gap.lg),
        FilledButton(
          style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(52)),
          onPressed: _busy ? null : _save,
          child: Text(t.kwPairNext),
        ),
      ]),
    );
  }
}

// =================================================================== SMS steps

class _SmsSheet extends StatelessWidget {
  const _SmsSheet({required this.cfg, required this.code, this.onDone});
  final Map<String, dynamic> cfg;
  final String code;
  final VoidCallback? onDone;

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final steps = kwRows(cfg, 'sms');
    final labels = {
      'check': t.kwSmsCheck,
      'server': t.kwSmsServer,
      'timezone': t.kwSmsTimezone,
      'interval': t.kwSmsInterval,
      'new_password': t.kwSmsPassword,
    };
    final mins = notifLocalizeDigits(context, '${cfg['pair_window_min'] ?? 30}');
    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Text(t.kwSmsTitle, style: AType.titleLarge),
        const SizedBox(height: Gap.xs),
        Text(t.kwSmsIntro(mins), style: AType.bodyMedium),
        const SizedBox(height: Gap.md),
        for (var i = 0; i < steps.length; i++)
          Card(
            child: ListTile(
              leading: CircleAvatar(child: Text(notifLocalizeDigits(context, '${i + 1}'))),
              title: Text(labels[steps[i]['step']] ?? ''),
              subtitle: SelectableText('${steps[i]['sms']}',
                  style: AType.bodyMedium.copyWith(fontFeatures: AFonts.tabular, letterSpacing: 1.2 /* design3: the app font (monospace is not bundled) */)),
              trailing: IconButton(
                tooltip: t.kwCopy,
                icon: const Icon(Icons.copy_rounded),
                onPressed: () async {
                  await Clipboard.setData(ClipboardData(text: '${steps[i]['sms']}'));
                  if (context.mounted) {
                    ScaffoldMessenger.of(context)
                        .showSnackBar(SnackBar(content: Text(t.kwCopied)));
                  }
                },
              ),
            ),
          ),
        const SizedBox(height: Gap.sm),
        Text(t.kwSmsPasswordNote, style: AType.bodySmall),
        const SizedBox(height: Gap.xs),
        Text(t.kwSmsLockedNote, style: AType.bodySmall),
        const SizedBox(height: Gap.lg),
        FilledButton(
          style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(52)),
          onPressed: onDone ?? () => Navigator.of(context).pop(),
          child: Text(t.kwDone),
        ),
      ]),
    );
  }
}

// =================================================================== voice

class _VoiceSheet extends StatefulWidget {
  const _VoiceSheet({required this.watch});
  final Map<String, dynamic> watch;

  @override
  State<_VoiceSheet> createState() => _VoiceSheetState();
}

class _VoiceSheetState extends State<_VoiceSheet> {
  ApiClient get _api => context.read<AppState>().api;
  List<Map<String, dynamic>> _notes = const [];
  bool _loading = true;
  bool _sending = false;
  final Map<int, String> _files = {};
  final Map<int, String> _transcripts = {};

  int get _id => widget.watch['id'] as int;

  @override
  void initState() {
    super.initState();
    unawaited(_load());
  }

  Future<void> _load() async {
    try {
      final r = await _api.kwVoiceList(_id);
      if (mounted) setState(() => _notes = kwRows(r, 'notes'));
    } catch (_) {} // best-effort: a refresh; the list keeps its last rows (send errors are shown)
    if (mounted) setState(() => _loading = false);
  }

  void _snack(String m) =>
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(m)));

  Future<void> _play(Map<String, dynamic> n) async {
    final t = AppLocalizations.of(context);
    final id = n['id'] as int;
    try {
      var path = _files[id];
      if (path == null) {
        final bytes = await _api.kwVoiceAudio(id);
        final ext = '${n['mime']}'.contains('amr') ? 'amr' : 'm4a';
        final f = File('${Directory.systemTemp.path}/kwv_$id.$ext');
        await f.writeAsBytes(bytes, flush: true);
        path = f.path;
        _files[id] = path;
      }
      await kwStartPlayback(path);
      if (mounted) setState(() {});
    } catch (_) {
      if (mounted) _snack(t.kwPlayFailed);
    }
  }

  Future<void> _transcript(Map<String, dynamic> n) async {
    final t = AppLocalizations.of(context);
    try {
      final r = await _api.kwTranscript(n['id'] as int);
      if (mounted) setState(() => _transcripts[n['id'] as int] = '${r['text'] ?? ''}');
    } on ApiException catch (e) {
      if (!mounted) return;
      _snack(switch (e.status) {
        402 => t.kwTranscriptPaidOnly,
        429 => t.kwTranscriptCap,
        503 => t.kwTranscriptNoKey,
        _ => t.kwActionFailed,
      });
    } catch (_) {
      if (mounted) _snack(t.kwActionFailed);
    }
  }

  Future<void> _reply() async {
    final t = AppLocalizations.of(context);
    final bytes = await showKwRecorder(context, amr: true);
    if (bytes == null || !mounted) return;
    setState(() => _sending = true);
    try {
      await _api.kwSendVoice(_id, bytes);
      if (mounted) _snack(t.kwReplyQueued);
      await _load();
    } catch (e) {
      if (mounted) {
        _snack(e is ApiException && e.status == 402 ? t.kwVoiceNeedsFull : t.kwActionFailed);
      }
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Text(t.kwVoiceTitle('${widget.watch['child_name']}'), style: AType.titleLarge),
        const SizedBox(height: Gap.xs),
        Text(t.kwVoiceIntro, style: AType.bodyMedium),
        const SizedBox(height: Gap.md),
        FilledButton.icon(
          style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(52)),
          onPressed: _sending ? null : _reply,
          icon: const Icon(Icons.mic_rounded),
          label: Text(t.kwRecordReply),
        ),
        const SizedBox(height: Gap.md),
        if (_loading)
          const SkeletonList(count: 2)
        else if (_notes.isEmpty)
          Text(t.kwVoiceEmpty, style: AType.bodyMedium.copyWith(color: DsTokens.of(context).muted))
        else
          for (final n in _notes)
            Card(
              child: Padding(
                padding: const EdgeInsets.symmetric(vertical: Gap.xs),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  ListTile(
                    leading: Icon(n['direction'] == 'up'
                        ? Icons.call_received_rounded
                        : Icons.call_made_rounded),
                    title: Text(n['direction'] == 'up'
                        ? t.kwFromChild(notifLocalizeDigits(context, kwClock(n['at'])))
                        : t.kwFromYou(notifLocalizeDigits(context, kwClock(n['at'])))),
                    subtitle: Text(_noteState(t, n)),
                    trailing: IconButton(
                      tooltip: t.kwPlay,
                      icon: const Icon(Icons.play_circle_fill_rounded, size: 36),
                      onPressed: () => _play(n),
                    ),
                  ),
                  if (n['direction'] == 'up')
                    Padding(
                      padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.xs),
                      child: (_transcripts[n['id']] ?? '${n['transcript'] ?? ''}').isNotEmpty
                          ? Text(_transcripts[n['id']] ?? '${n['transcript']}',
                              style: AType.bodyMedium)
                          : TextButton.icon(
                              onPressed: () => _transcript(n),
                              icon: const Icon(Icons.subject_rounded),
                              label: Text(t.kwTranscribe)),
                    ),
                ]),
              ),
            ),
        const SizedBox(height: Gap.sm),
        Text(t.kwVoiceKeepNote(notifLocalizeDigits(context, '14')),
            style: AType.bodySmall.copyWith(color: DsTokens.of(context).muted)),
      ]),
    );
  }

  String _noteState(AppLocalizations t, Map<String, dynamic> n) {
    if (n['direction'] == 'up') return n['heard'] == true ? t.kwHeard : t.kwNew;
    return switch ('${n['state']}') {
      'acked' => t.kwDelivered,
      'failed' => t.kwNotDelivered,
      _ => t.kwSending,
    };
  }
}

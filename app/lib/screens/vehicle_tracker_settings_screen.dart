import 'package:flutter/material.dart';
import '../widgets/circle_people_filter.dart'; // circlea
import 'package:provider/provider.dart';

import '../l10n/app_localizations.dart';
import '../state.dart';
import '../theme.dart';
import '../ds/ds.dart';
import '../vehicle/veh_format.dart';
import '../vehicle/vehicle_api.dart';
import 'package:assisto/widgets/app_sheet.dart';
import '../services/action_feedback.dart'; // db1
import '../widgets/notif_models.dart' show notifLocalizeDigits; // qa1
import 'vehicle_fence_editor_screen.dart'; // veh100
import '../widgets/cv_empty.dart';
import 'messenger/messenger_home_screen.dart';
import '../widgets/local_counter.dart';
import '../widgets/num_input.dart'; // savesweep

/// Owner-only tracker settings: alerts (over-speed, night ignition,
/// geofences), reporting interval, engine-cut family approval, who can see /
/// control the vehicle, and removal. Every rule is enforced SERVER-side.
class VehicleTrackerSettingsScreen extends StatefulWidget {
  final Map<String, dynamic> tracker;
  const VehicleTrackerSettingsScreen({super.key, required this.tracker});

  @override
  State<VehicleTrackerSettingsScreen> createState() =>
      _VehicleTrackerSettingsScreenState();
}

class _VehicleTrackerSettingsScreenState extends State<VehicleTrackerSettingsScreen> {
  late final TextEditingController _name;
  late int _speed;
  late bool _night;
  late String _nightStart, _nightEnd;
  late int _moving, _parked;
  late bool _approval;
  int? _approver;
  late List<Map<String, dynamic>> _fences;
  List<Map<String, dynamic>> _members = [];
  List<Map<String, dynamic>> _grants = [];
  bool _saving = false;
  // veh100: opt-in alert switches + quiet hours + odometer base
  late bool _ignOn, _ignOff;
  late int _stopMin, _silentMin;
  late String _quietStart, _quietEnd;
  late final TextEditingController _odo;
  late final String _odoStart;

  int get _id => widget.tracker['id'] as int;

  @override
  void initState() {
    super.initState();
    final s = vehMap(widget.tracker['settings']);
    _name = TextEditingController(text: '${widget.tracker['name'] ?? ''}');
    _speed = vehInt(s['speed_limit_kmh']) ?? 0;
    _night = s['night_ignition_alert'] != false;
    _nightStart = '${s['night_start'] ?? '23:00'}';
    _nightEnd = '${s['night_end'] ?? '05:00'}';
    _moving = vehInt(s['moving_interval_s']) ?? 5;
    _parked = vehInt(s['parked_interval_s']) ?? 180;
    _approval = s['cutoff_requires_approval'] == true;
    _approver = vehInt(s['approver_member_id']);
    _fences = vehList(s['geofences']);
    final ap = vehMap(s['alert_prefs']);
    _ignOn = ap['ignition_on'] == true;
    _ignOff = ap['ignition_off'] == true;
    _stopMin = vehInt(ap['stop_alert_min']) ?? 0;
    _silentMin = vehInt(ap['silent_min']) ?? 30;
    _quietStart = '${ap['quiet_start'] ?? ''}';
    _quietEnd = '${ap['quiet_end'] ?? ''}';
    final odo = vehNum(widget.tracker['odometer_km']);
    _odoStart = odo == null || odo <= 0 ? '' : odo.toStringAsFixed(0);
    _odo = TextEditingController(text: _odoStart);
    _loadPeople();
  }

  Future<void> _loadPeople() async {
    final api = context.read<AppState>().api;
    try {
      final m = await api.getJson('/circle/members');
      _members = vehList(m['results']);
    } catch (_) {}
    try {
      _grants = vehList((await api.vehGrants(_id))['grants']);
    } catch (_) {}
    if (mounted) setState(() {});
  }

  void _snack(String m) {
    ScaffoldMessenger.of(context)
      ..clearSnackBars()
      ..showSnackBar(SnackBar(content: Text(m)));
  }

  Future<void> _save() async {
    final tr = AppLocalizations.of(context);
    setState(() => _saving = true);
    try {
      await context.read<AppState>().api.vehUpdate(_id, {
        'name': _name.text.trim(),
        'speed_limit_kmh': _speed,
        'night_ignition_alert': _night,
        'night_start': _nightStart,
        'night_end': _nightEnd,
        'moving_interval_s': _moving,
        'parked_interval_s': _parked,
        'geofences': _fences,
        'cutoff_requires_approval': _approval,
        'approver_member_id': _approval ? _approver : null,
        'alert_prefs': {
          'ignition_on': _ignOn,
          'ignition_off': _ignOff,
          'stop_alert_min': _stopMin,
          'silent_min': _silentMin,
          'quiet_start': _quietStart,
          'quiet_end': _quietEnd,
        },
        if (_odo.text.trim().isNotEmpty && _odo.text.trim() != _odoStart)
          'odometer_km': parseNumInput(_odo.text.trim()) ?? -1,
      });
      _snack(tr.vehSaved);
    } catch (e) {
      _snack(vehReasonText(tr, e));
    }
    if (mounted) setState(() => _saving = false);
  }

  Future<void> _pickTime(bool start) async {
    final cur = start ? _nightStart : _nightEnd;
    final parts = cur.split(':');
    final t = await showTimePicker(
      context: context,
      initialTime: TimeOfDay(
          hour: int.tryParse(parts.first) ?? 23,
          minute: int.tryParse(parts.length > 1 ? parts[1] : '0') ?? 0),
    );
    if (t == null) return;
    final s = '${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}';
    setState(() => start ? _nightStart = s : _nightEnd = s);
  }

  Future<void> _pickQuiet(bool start) async {
    final cur = (start ? _quietStart : _quietEnd).isEmpty
        ? (start ? '23:00' : '06:00')
        : (start ? _quietStart : _quietEnd);
    final parts = cur.split(':');
    final t = await showTimePicker(
      context: context,
      initialTime: TimeOfDay(
          hour: int.tryParse(parts.first) ?? 23,
          minute: int.tryParse(parts.length > 1 ? parts[1] : '0') ?? 0),
    );
    if (t == null) return;
    final v = '${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}';
    setState(() => start ? _quietStart = v : _quietEnd = v);
  }

  Future<void> _drawFence() async {
    final live = vehMap(widget.tracker['live']);
    final f = await Navigator.push<Map<String, dynamic>>(
      context,
      MaterialPageRoute(
        builder: (_) => VehicleFenceEditorScreen(
            centerLat: vehNum(live['lat']), centerLng: vehNum(live['lng'])),
      ),
    );
    if (f == null || !mounted) return;
    setState(() => _fences = [..._fences, f]);
  }

  Future<void> _addFenceHere() async {
    final tr = AppLocalizations.of(context);
    final live = vehMap(widget.tracker['live']);
    final lat = vehNum(live['lat']), lng = vehNum(live['lng']);
    if (lat == null || lng == null) {
      _snack(tr.vehErrNoFix);
      return;
    }
    final nameC = TextEditingController(text: tr.vehFenceDefaultName);
    var radius = 300;
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setD) => AlertDialog(
          scrollable: true, // insets: 200% text / keyboard
          title: Text(tr.vehFenceAddTitle),
          content: Column(mainAxisSize: MainAxisSize.min, children: [
            Text(tr.vehFenceAddBody, style: Theme.of(ctx).textTheme.bodySmall),
            const SizedBox(height: Gap.sm),
            TextField(
                controller: nameC,
                maxLength: 40,
                buildCounter: localCounter,
                decoration: InputDecoration(labelText: tr.vehFenceName)),
            DropdownButtonFormField<int>(
              initialValue: radius,
              isExpanded: true,
              decoration: InputDecoration(labelText: tr.vehFenceRadius),
              items: [
                for (final r in [200, 300, 500, 1000, 5000])
                  DropdownMenuItem(
                      value: r, child: Text(tr.vehMeters(vehNumStr(ctx, r)))),
              ],
              onChanged: (v) => setD(() => radius = v ?? 300),
            ),
          ]),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(tr.cancel)),
            FilledButton(onPressed: () => Navigator.pop(ctx, true), child: Text(tr.save)),
          ],
        ),
      ),
    );
    if (ok != true) return;
    setState(() => _fences = [
          ..._fences,
          {
            'id': '${DateTime.now().millisecondsSinceEpoch % 100000}',
            'name': nameC.text.trim(),
            'lat': lat,
            'lng': lng,
            'radius_m': radius,
          }
        ]);
  }

  /// cctvveh: share with a My Circle person in ONE tap (was: dialog →
  /// dropdown → name → confirm). The control switch sits above the list;
  /// with an empty Circle the sheet offers "Add someone to My Circle".
  Future<void> _addGrant() async {
    final tr = AppLocalizations.of(context);
    var canCmd = false;
    final pick = await showAppSheet<int>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setD) => SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg),
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Text(tr.cvvShareWhoTitle,
                style: Theme.of(ctx).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w700)),
            const SizedBox(height: Gap.sm),
            if (_members.isEmpty)
              CvEmptyBlock(
                compact: true,
                icon: Icons.group_add_rounded,
                title: tr.cvvCircleEmptyTitle,
                benefit: tr.cvvCircleEmptyBody,
                primaryIcon: Icons.person_add_alt_1_rounded,
                primaryLabel: tr.cvvOpenMyCircle,
                onPrimary: () {
                  Navigator.pop(ctx);
                  Navigator.of(context).push(MaterialPageRoute(
                      builder: (_) => const MessengerHomeScreen(startAdd: true)));
                },
              )
            else ...[
              Text(tr.cvvShareTapName, style: TextStyle(color: Theme.of(ctx).colorScheme.onSurfaceVariant)),
              SwitchListTile(
                key: const ValueKey('veh-grant-control'),
                contentPadding: EdgeInsets.zero,
                value: canCmd,
                onChanged: (v) => setD(() => canCmd = v),
                title: Text(tr.vehShareCanControl),
                subtitle: Text(tr.vehShareCanControlBody),
              ),
              // circlea: Family first + chips/search
              CirclePeopleList(
                listKey: 'pick-vehicle',
                rows: _members,
                rowBuilder: (_, m) => ListTile(
                  key: ValueKey('veh-grant-${m['id']}'),
                  minTileHeight: 56,
                  contentPadding: EdgeInsets.zero,
                  leading: const CircleAvatar(child: Icon(Icons.person_rounded)),
                  title: Text('${m['name'] ?? ''}', maxLines: 1, overflow: TextOverflow.ellipsis),
                  trailing: const Icon(Icons.chevron_right_rounded),
                  onTap: () => Navigator.pop(ctx, m['id'] as int),
                ),
              ),
            ],
          ]),
        ),
      ),
    );
    if (pick == null || !mounted) return;
    try {
      await context.read<AppState>().api.vehGrantFamily(_id, pick, canCommand: canCmd);
      _loadPeople();
    } catch (e) {
      _snack(vehReasonText(tr, e));
    }
  }

  Future<void> _revoke(int gid) async {
    try {
      await context.read<AppState>().api.vehRevokeGrant(_id, gid);
    } catch (e) {
      showActionFailed(context, 'vehSettings.revoke', e); // db1
    }
    _loadPeople();
  }

  Future<void> _remove() async {
    final tr = AppLocalizations.of(context);
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true, // insets: 200% text / keyboard
        title: Text(tr.vehRemoveTitle),
        content: Text(tr.vehRemoveBody),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(tr.cancel)),
          FilledButton(
              style: FilledButton.styleFrom(
                  backgroundColor: Theme.of(ctx).colorScheme.error,
                  foregroundColor: Theme.of(ctx).colorScheme.onError),
              onPressed: () => Navigator.pop(ctx, true),
              child: Text(tr.delete)),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    try {
      await context.read<AppState>().api.vehRemove(_id);
      if (mounted) Navigator.of(context)
        ..pop()
        ..pop();
    } catch (e) {
      _snack(vehReasonText(tr, e));
    }
  }

  /// track-1215 (privacy): erase the stored route history now (the tracker
  /// and its live location stay). Owner-only on the server too.
  Future<void> _deleteHistory() async {
    final tr = AppLocalizations.of(context);
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true, // insets: 200% text / keyboard
        title: Text(tr.vehHistoryDelete),
        content: Text(tr.vehHistoryDeleteBody),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(tr.cancel)),
          FilledButton(
              key: const ValueKey('veh-history-confirm'),
              style: FilledButton.styleFrom(
                  backgroundColor: Theme.of(ctx).colorScheme.error,
                  foregroundColor: Theme.of(ctx).colorScheme.onError),
              onPressed: () => Navigator.pop(ctx, true),
              child: Text(tr.delete)),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    try {
      await context.read<AppState>().api.vehDeleteHistory(_id);
      if (mounted) _snack(tr.vehHistoryDeleted);
    } catch (e) {
      if (mounted) _snack(vehReasonText(tr, e));
    }
  }

  String _fenceSub(AppLocalizations tr, Map<String, dynamic> f) {
    final pts = f['points'];
    final shape = pts is List
        ? tr.v100FenceShape(vehNumStr(context, pts.length))
        : tr.vehMeters(vehNumStr(context, vehInt(f['radius_m']) ?? 300));
    final dir = switch ('${f['alert'] ?? 'both'}') {
      'enter' => tr.v100FenceAlertEnter,
      'exit' => tr.v100FenceAlertExit,
      _ => tr.v100FenceAlertBoth,
    };
    return '$shape · $dir';
  }

  String _memberName(int? id) {
    for (final m in _members) {
      if (m['id'] == id) return '${m['name'] ?? ''}';
    }
    return '';
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    // each settings group = a DS section header + one alive DS card
    Widget section(String title) => DsSectionHeader(title);
    Widget card(List<Widget> c) => DsCard(
          padding: const EdgeInsets.fromLTRB(Gap.md, Gap.sm, Gap.md, Gap.sm),
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: c),
        );
    return Scaffold(
      appBar: AppBar(title: Text(tr.vehSettingsTitle)),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(Gap.md),
          child: DsButton(
            onPressed: _saving ? null : _save,
            busy: _saving,
            label: tr.save,
            expand: true,
          ),
        ),
      ),
      body: ListView(
        padding: withNavBarInset(context, const EdgeInsets.symmetric(horizontal: Gap.md)),
        children: [
          const SizedBox(height: Gap.sm),
          card([
          TextField(
            controller: _name,
            maxLength: 40,
            buildCounter: localCounter,
            decoration: InputDecoration(labelText: tr.vehNameLabel),
          ),
          ]),
          section(tr.vehAlertsSection),
          card([
          Text(_speed == 0
              ? tr.vehSpeedLimitOff
              : tr.vehSpeedLimitOn(vehNumStr(context, _speed))),
          Slider(
            value: _speed.toDouble(),
            min: 0,
            max: 150,
            divisions: 15,
            label: _speed == 0 ? tr.vehOff : tr.vehKmh(vehNumStr(context, _speed)),
            onChanged: (v) => setState(() => _speed = v.round()),
          ),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            value: _night,
            onChanged: (v) => setState(() => _night = v),
            title: Text(tr.vehNightAlert),
            // qa1: the "HH:mm" values (kept as-is for the API) shown in the UI's digits
            subtitle: Text(notifLocalizeDigits(context, tr.vehNightWindow(_nightStart, _nightEnd))),
          ),
          if (_night)
            Wrap(spacing: Gap.sm, children: [
              OutlinedButton(
                  onPressed: () => _pickTime(true),
                  child: Text(notifLocalizeDigits(context, tr.vehNightFrom(_nightStart)))),
              OutlinedButton(
                  onPressed: () => _pickTime(false),
                  child: Text(notifLocalizeDigits(context, tr.vehNightTo(_nightEnd)))),
            ]),
          SwitchListTile(
            key: const ValueKey('veh-ign-on'),
            contentPadding: EdgeInsets.zero,
            value: _ignOn,
            onChanged: (v) => setState(() => _ignOn = v),
            title: Text(tr.v100IgnOnAlert),
          ),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            value: _ignOff,
            onChanged: (v) => setState(() => _ignOff = v),
            title: Text(tr.v100IgnOffAlert),
            subtitle: Text(tr.v100IgnNote),
          ),
          const SizedBox(height: Gap.sm),
          DropdownButtonFormField<int>(
            initialValue: [0, 10, 15, 30, 60, 120].contains(_stopMin) ? _stopMin : 0,
            isExpanded: true,
            decoration: InputDecoration(labelText: tr.v100StopAlert),
            items: [
              for (final m in [0, 10, 15, 30, 60, 120])
                DropdownMenuItem(
                    value: m,
                    child: Text(m == 0 ? tr.vehOff : tr.v100Minutes(vehNumStr(context, m)))),
            ],
            onChanged: (v) => setState(() => _stopMin = v ?? 0),
          ),
          const SizedBox(height: Gap.sm),
          DropdownButtonFormField<int>(
            initialValue: [0, 15, 30, 60, 120].contains(_silentMin) ? _silentMin : 30,
            isExpanded: true,
            decoration: InputDecoration(
                labelText: tr.v100SilentAlert, helperText: tr.v100SilentHelp, helperMaxLines: 3),
            items: [
              for (final m in [0, 15, 30, 60, 120])
                DropdownMenuItem(
                    value: m,
                    child: Text(m == 0 ? tr.vehOff : tr.v100Minutes(vehNumStr(context, m)))),
            ],
            onChanged: (v) => setState(() => _silentMin = v ?? 30),
          ),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            value: _quietStart.isNotEmpty && _quietEnd.isNotEmpty,
            onChanged: (v) => setState(() {
              _quietStart = v ? '23:00' : '';
              _quietEnd = v ? '06:00' : '';
            }),
            title: Text(tr.v100QuietTitle),
            subtitle: Text(tr.v100QuietBody),
          ),
          if (_quietStart.isNotEmpty && _quietEnd.isNotEmpty)
            Wrap(spacing: Gap.sm, children: [
              OutlinedButton(
                  onPressed: () => _pickQuiet(true),
                  child: Text(notifLocalizeDigits(context, tr.vehNightFrom(_quietStart)))),
              OutlinedButton(
                  onPressed: () => _pickQuiet(false),
                  child: Text(notifLocalizeDigits(context, tr.vehNightTo(_quietEnd)))),
            ]),
          ]),
          section(tr.vehFencesSection),
          card([
          if (_fences.isEmpty)
            Text(tr.vehFencesEmpty, style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
          for (final f in _fences)
            ListTile(
              contentPadding: EdgeInsets.zero,
              leading: Icon(
                  f['points'] is List
                      ? Icons.pentagon_outlined
                      : Icons.radio_button_checked_rounded,
                  color: Brand.purple),
              title: Text('${f['name'] ?? ''}'),
              subtitle: Text(_fenceSub(tr, f), maxLines: 2),
              trailing: IconButton(
                tooltip: tr.delete,
                icon: const Icon(Icons.delete_outline_rounded),
                onPressed: () => setState(() => _fences = [..._fences]..remove(f)),
              ),
            ),
          Wrap(spacing: Gap.sm, children: [
            TextButton.icon(
              style: TextButton.styleFrom(minimumSize: const Size(48, 48)),
              onPressed: _fences.length >= 10 ? null : _addFenceHere,
              icon: const Icon(Icons.add_location_alt_rounded),
              label: Text(tr.vehFenceAddHere),
            ),
            TextButton.icon(
              key: const ValueKey('veh-fence-draw'),
              style: TextButton.styleFrom(minimumSize: const Size(48, 48)),
              onPressed: _fences.length >= 10 ? null : _drawFence,
              icon: const Icon(Icons.draw_rounded),
              label: Text(tr.v100FenceDraw),
            ),
          ]),
          ]),
          section(tr.v100OdoSection),
          card([
          TextField(
            key: const ValueKey('veh-odo'),
            controller: _odo,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            maxLength: 9,
            buildCounter: localCounter,
            decoration: InputDecoration(
                labelText: tr.v100OdoLabel, helperText: tr.v100OdoHelp, helperMaxLines: 3),
          ),
          ]),
          section(tr.vehIntervalSection),
          card([
          const SizedBox(height: Gap.sm),
          DropdownButtonFormField<int>(
            initialValue: [5, 10, 30, 60].contains(_moving) ? _moving : 5,
            isExpanded: true,
            decoration: InputDecoration(labelText: tr.vehIntervalMoving),
            items: [
              for (final s in [5, 10, 30, 60])
                DropdownMenuItem(value: s, child: Text(tr.vehEverySec(vehNumStr(context, s)))),
            ],
            onChanged: (v) => setState(() => _moving = v ?? 5),
          ),
          const SizedBox(height: Gap.sm),
          DropdownButtonFormField<int>(
            initialValue: [60, 180, 300, 600].contains(_parked) ? _parked : 180,
            isExpanded: true,
            decoration: InputDecoration(labelText: tr.vehIntervalParked),
            items: [
              for (final s in [60, 180, 300, 600])
                DropdownMenuItem(value: s, child: Text(tr.vehEverySec(vehNumStr(context, s)))),
            ],
            onChanged: (v) => setState(() => _parked = v ?? 180),
          ),
          Padding(
            padding: const EdgeInsets.only(top: Gap.xs),
            child: Text(tr.vehIntervalNote,
                style: AType.bodySmall.copyWith(color: scheme.onSurfaceVariant)),
          ),
          ]),
          section(tr.vehApprovalSection),
          card([
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            value: _approval,
            onChanged: (v) => setState(() => _approval = v),
            title: Text(tr.vehApprovalToggle),
            subtitle: Text(tr.vehApprovalBody),
          ),
          if (_approval)
            DropdownButtonFormField<int>(
              key: ValueKey('approver-${_members.length}'),
              initialValue: _members.any((m) => m['id'] == _approver) ? _approver : null,
              isExpanded: true,
              decoration: InputDecoration(labelText: tr.vehApprover),
              items: [
                for (final m in _members)
                  DropdownMenuItem(
                      value: m['id'] as int,
                      child: Text('${m['name'] ?? ''}',
                          maxLines: 1, overflow: TextOverflow.ellipsis)),
              ],
              onChanged: (v) => setState(() => _approver = v),
            ),
          if (_approval && _approver != null && _memberName(_approver).isEmpty)
            Text(tr.vehNoCircleMembers, style: AType.bodyMedium.copyWith(color: scheme.ds.dangerInk)),
          ]),
          section(tr.vehSharingSection),
          card([
          Text(tr.vehSharingBody, style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
          for (final g in _grants)
            ListTile(
              contentPadding: EdgeInsets.zero,
              leading: Icon(g['can_command'] == true ? Icons.admin_panel_settings_rounded : Icons.visibility_rounded),
              title: Text('${g['name'] ?? ''}'),
              subtitle: Text(g['can_command'] == true ? tr.vehShareCanControl : tr.vehShareViewOnly),
              trailing: IconButton(
                tooltip: tr.vehShareRevoke,
                icon: const Icon(Icons.person_remove_rounded),
                onPressed: () => _revoke(g['id'] as int),
              ),
            ),
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: TextButton.icon(
              onPressed: _addGrant,
              icon: const Icon(Icons.person_add_alt_rounded),
              label: Text(tr.vehShareCta),
            ),
          ),
          const Divider(height: Gap.lg),
          Text(
            tr.vehHistoryKept(vehNumStr(context, vehInt(vehMap(widget.tracker['settings'])['history_days']) ?? 30)),
            key: const ValueKey('veh-history-kept'),
            style: AType.bodyMedium.copyWith(color: scheme.ds.muted),
          ),
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: TextButton.icon(
              key: const ValueKey('veh-history-delete'),
              style: TextButton.styleFrom(foregroundColor: scheme.ds.dangerInk),
              onPressed: _deleteHistory,
              icon: const Icon(Icons.delete_sweep_rounded),
              label: Text(tr.vehHistoryDelete),
            ),
          ),
          ]),
          const SizedBox(height: Gap.lg),
          OutlinedButton.icon(
            style: OutlinedButton.styleFrom(
                foregroundColor: scheme.ds.dangerInk,
                side: BorderSide(color: scheme.ds.dangerInk),
                minimumSize: const Size.fromHeight(48)),
            onPressed: _remove,
            icon: const Icon(Icons.link_off_rounded),
            label: Text(tr.vehRemoveTitle),
          ),
          const SizedBox(height: Gap.xl),
        ],
      ),
    );
  }
}

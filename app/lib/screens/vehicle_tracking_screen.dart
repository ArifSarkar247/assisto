import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../l10n/app_localizations.dart';
import '../state.dart';
import '../theme.dart';
import '../ds/ds.dart';
import '../vehicle/veh_format.dart';
import '../vehicle/vehicle_api.dart';
import '../vehicle/veh_setup.dart'; // veh100
import '../vehicle/tracker_wizard.dart'; // tracker-wizard
import '../widgets/skeleton.dart';
import '../widgets/cv_empty.dart';
import '../widgets/where_to_buy.dart'; // chipbuy
import 'car_mode_screen.dart';
import 'fleet_dashboard_screen.dart';
import 'vehicle_tracker_screen.dart';
import 'package:assisto/widgets/app_sheet.dart';
import '../services/error_kind.dart' show honestFailText; // qa2
import '../widgets/local_counter.dart';
import '../feature_flags.dart' show FeatureFlags; // vehicle-sale
import '../vehicle/vehicle_sale_screens.dart'; // vehicle-sale (mockup 84)
import '../widgets/num_input.dart'; // savesweep

/// LIVE TRACKING — the list of paired hardware trackers (v1-vehicle).
///
/// Honest scope: live tracking needs a GPS tracker (Concox GT06 family or
/// Teltonika FMxxx) with its own SIM, pointed at track.lifeassisto.com:5023.
/// A phone or head unit alone cannot follow a parked car; we say so up front.
class VehicleTrackingScreen extends StatefulWidget {
  const VehicleTrackingScreen({super.key});

  @override
  State<VehicleTrackingScreen> createState() => _VehicleTrackingScreenState();
}

class _VehicleTrackingScreenState extends State<VehicleTrackingScreen> {
  List<Map<String, dynamic>> _trackers = [];
  int _monthCredits = 0;
  bool _loading = true, _error = false;
  Object? _failCause; // qa2: why it failed (5xx = our server, not the internet)

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = false;
    });
    try {
      final r = await context.read<AppState>().api.vehTrackers();
      _trackers = vehList(r['trackers']);
      _monthCredits = vehInt(r['month_credits']) ?? 0;
    } catch (e) {
      _error = true;
      _failCause = e;
    }
    if (mounted) setState(() => _loading = false);
  }

  // tracker-wizard (mockup 29): "Add a tracker" is the 7-step self-setup
  // wizard; "Other model / not sure" there opens the pair-by-ID sheet below.
  Future<void> _pair() async {
    final r = await Navigator.push<TwResult>(
        context, MaterialPageRoute(builder: (_) => const TrackerWizardScreen()));
    if (!mounted) return;
    if (r == TwResult.otherModel) return _pairById();
    _load(); // added, or left half-way (a pending tracker shows its setup again)
  }

  Future<void> _pairById() async {
    final ok = await showAppSheet<bool>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      builder: (_) => PairTrackerSheet(monthCredits: _monthCredits),
    );
    if (ok == true) _load();
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(
        title: Text(tr.vehTrackingTitle, maxLines: 1, overflow: TextOverflow.ellipsis),
        actions: [
          // vehicle-sale (mockup 84): the buyer types the seller's code
          if (FeatureFlags.instance.isOn('vehicle_safe_sale'))
            IconButton(
              key: const ValueKey('veh-receive'),
              tooltip: vsStr(context, 'vsReceiveTitle'),
              icon: const Icon(Icons.key_rounded),
              onPressed: () async {
                await Navigator.push(
                    context,
                    MaterialPageRoute(
                        builder: (_) => VehicleReceiveScreen(
                            source: ApiVehicleSaleSource(context.read<AppState>().api))));
                if (mounted) _load();
              },
            ),
          IconButton(
            tooltip: tr.vehCarModeTitle,
            icon: const Icon(Icons.drive_eta_rounded),
            onPressed: () => Navigator.push(context,
                MaterialPageRoute(builder: (_) => const CarModeScreen())),
          ),
          IconButton(
            tooltip: tr.vehFleetTitle,
            icon: const Icon(Icons.local_shipping_rounded),
            onPressed: () => Navigator.push(context,
                MaterialPageRoute(builder: (_) => const FleetDashboardScreen())),
          ),
        ],
      ),
      // cctvveh: when empty the big button in the empty state is the one CTA
      floatingActionButton: _loading || _error || _trackers.isEmpty
          ? null
          : FloatingActionButton.extended(
              onPressed: _pair,
              icon: const Icon(Icons.add_link_rounded),
              label: Text(tr.vehPairCta),
            ),
      body: _body(tr, scheme),
    );
  }

  Widget _body(AppLocalizations tr, ColorScheme scheme) {
    if (_loading) return const SkeletonList();
    if (_error) {
      return ListView(shrinkWrap: true, padding: const EdgeInsets.all(Gap.lg), children: [DsEmptyState(icon: Icons.cloud_off_rounded, danger: true, title: tr.loadFailed, benefit: honestFailText(tr, _failCause, otherwise: tr.vehLoadError), actionLabel: tr.retry, onAction: _load)]);
    }
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.md, 96)),
        children: [
          // design3 (page rule): the vehicles first; the hardware note
          // (a long explanation) moves under them
          if (_trackers.isEmpty) ...[
            _HonestCard(),
            const SizedBox(height: Gap.md),
          ],
          if (_trackers.isEmpty)
            CvEmptyBlock(
              icon: Icons.gps_not_fixed_rounded,
              title: tr.vehEmptyTitle,
              benefit: tr.cvvVehEmptyBody,
              primaryIcon: Icons.add_link_rounded,
              primaryLabel: tr.vehPairCta,
              onPrimary: _pair,
              steps: [tr.cvvVehStep1, tr.cvvVehStep2, tr.cvvVehStep3],
            ),
          if (_trackers.isEmpty) const WhereToBuyLink(product: BuyProduct.vehicle),
          for (final t in _trackers) ...[
            _TrackerCard(t: t, onChanged: _load),
            const SizedBox(height: Gap.sm),
          ],
          if (_trackers.isNotEmpty) ...[
            const SizedBox(height: Gap.sm),
            _HonestCard(),
          ],
        ],
      ),
    );
  }
}

class _HonestCard extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    return DsCard(padding: const EdgeInsets.all(Gap.md), child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(Icons.info_outline_rounded, color: scheme.ds.primaryInk),
          const SizedBox(width: Gap.sm),
          Expanded(
            child: Text(tr.vehHonestHardware,
                style: AType.bodyMedium.copyWith(color: scheme.ds.text, height: 1.35)),
          ),
        ]));
  }
}

/// design3: a readable text ink for a status fill colour.
Color _ink(BuildContext context, Color c) {
  final ds = DsTokens.of(context);
  if (c == Brand.warning) return Brand.warnInk(context);
  if (c == Brand.success) return ds.successInk;
  if (c == Brand.blue) return ds.primaryInk;
  return c;
}

class _TrackerCard extends StatelessWidget {
  final Map<String, dynamic> t;
  final VoidCallback onChanged;
  const _TrackerCard({required this.t, required this.onChanged});

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    final state = '${t['state']}';
    final online = t['online'] == true;
    final live = vehMap(t['live']);
    final name = '${t['name'] ?? ''}'.trim();
    final speed = vehNum(live['speed_kmh']);
    String status;
    Color color;
    switch (state) {
      case 'pending':
        status = tr.vehStatePending;
        color = Brand.warning;
        break;
      case 'expired':
        status = tr.vehStateExpired;
        color = scheme.error;
        break;
      case 'disabled':
        status = '${t['disabled_reason']}' == 'no_credits'
            ? tr.vehStateUnpaid
            : tr.vehStateOff;
        color = scheme.onSurfaceVariant;
        break;
      default:
        if (!online) {
          status = tr.vehOfflineSince(vehAgo(context, tr, vehDate(t['last_seen_at'])));
          color = scheme.onSurfaceVariant;
        } else if (live['moving'] == true && speed != null) {
          status = tr.vehMovingAt(vehNumStr(context, speed));
          color = Brand.success;
        } else {
          status = tr.vehParked;
          color = Brand.blue;
        }
    }
    final shared = t['is_owner'] != true;
    final setupAgain = !shared && (state == 'pending' || state == 'expired');
    return DsCard(padding: const EdgeInsets.all(Gap.md), onTap: state == 'paired'
            ? () async {
                await Navigator.push(
                    context,
                    MaterialPageRoute(
                        builder: (_) => VehicleTrackerScreen(trackerId: t['id'] as int)));
                onChanged();
              }
            // cctvveh: a waiting / expired tracker was a dead tap — it now
            // reopens the setup SMS steps (with "Try again" when expired).
            : setupAgain
                ? () async {
                    await showVehSetupAgain(context, t);
                    onChanged();
                  }
                : null, child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              CircleAvatar(
                backgroundColor: color.withValues(alpha: 0.15),
                child: Icon(Icons.gps_fixed_rounded, color: color),
              ),
              const SizedBox(width: Gap.md),
              Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(name.isEmpty ? tr.vehUnnamedTracker : name,
                      style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w700),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis),
                  Text(status,
                      // design3: AA ink for the status text (warning/success
                      // fills as text were ~2.3–3:1 on the card)
                      style: AType.bodyMedium.copyWith(color: _ink(context, color), fontWeight: FontWeight.w600),
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis),
                ]),
              ),
              if (shared)
                Chip(
                  label: Text(tr.vehSharedWithYou, maxLines: 1),
                  visualDensity: VisualDensity.compact,
                ),
              if (state == 'paired' || setupAgain) const Icon(Icons.chevron_right_rounded),
            ]),
            if (state == 'pending' || state == 'expired') ...[
              const SizedBox(height: Gap.sm),
              Text(
                state == 'pending'
                    ? tr.vehPendingBody(vehTime(context, vehDate(t['pair_expires_at'])))
                    : tr.vehExpiredBody,
                style: AType.bodyMedium.copyWith(color: scheme.onSurfaceVariant, height: 1.35),
              ),
              if (setupAgain)
                Padding(
                  padding: const EdgeInsets.only(top: Gap.xs),
                  child: Text(state == 'pending' ? tr.cvvVehPendingTap : tr.cvvVehExpiredTap,
                      style: AType.bodyMedium.copyWith(color: scheme.primary, fontWeight: FontWeight.w600)),
                ),
            ],
          ]));
  }
}

/// The brand chip that matches a stored protocol (setup guide wording).
String vehBrandForProtocol(String p) => switch (p) {
      'h02' => 'sinotrack',
      'gt06' => 'concox',
      'tk103' => 'coban',
      'teltonika' => 'teltonika',
      _ => 'auto',
    };

/// cctvveh: reopen the SMS setup steps of a waiting / expired tracker.
Future<void> showVehSetupAgain(BuildContext context, Map<String, dynamic> t) {
  return showAppSheet<void>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    builder: (ctx) => SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.lg),
      child: VehSetupView(
        tracker: t,
        brand: vehBrandForProtocol('${t['protocol'] ?? 'auto'}'),
        operator: 'gp',
        onClose: () => Navigator.pop(ctx),
      ),
    ),
  );
}

/// Bottom sheet: pair a tracker by IMEI (+ optional My Vehicles record).
class PairTrackerSheet extends StatefulWidget {
  final int monthCredits;
  const PairTrackerSheet({super.key, required this.monthCredits});

  @override
  State<PairTrackerSheet> createState() => _PairTrackerSheetState();
}

class _PairTrackerSheetState extends State<PairTrackerSheet> {
  final _imei = TextEditingController();
  final _name = TextEditingController();
  String _protocol = 'auto';
  String _brand = 'auto'; // veh100: brand -> protocol (kVehBrands)
  String _operator = 'gp';
  final _sim = TextEditingController();
  int? _vehicleId;
  List<Map<String, dynamic>> _vehicles = [];
  bool _busy = false;
  bool _inferred = false;
  String? _err;
  Map<String, dynamic>? _done;

  @override
  void initState() {
    super.initState();
    _loadVehicles();
  }

  Future<void> _loadVehicles() async {
    try {
      final v = await context.read<AppState>().api.listItems('vehicle/records');
      if (mounted) setState(() => _vehicles = v);
    } catch (_) {}
  }

  Future<void> _submit() async {
    final tr = AppLocalizations.of(context);
    final imei = _imei.text.replaceAll(RegExp(r'\D'), '');
    // cctvveh: a 10–14 digit id can only be a Sinotrack (H02) device id —
    // pick it instead of failing "bad IMEI" and making the user guess.
    if (_protocol == 'auto' && imei.length >= 10 && imei.length < 15) {
      setState(() {
        _brand = 'sinotrack';
        _protocol = 'h02';
        _inferred = true;
      });
    }
    // H02 (Sinotrack ST-901 family) trackers use a 10-digit device id.
    final ok = _protocol == 'h02' ? (imei.length >= 10 && imei.length <= 15) : imei.length == 15;
    if (!ok) {
      setState(() => _err = _protocol == 'h02' ? tr.e2eVehBadDeviceId : tr.vehErrBadImei);
      return;
    }
    setState(() {
      _busy = true;
      _err = null;
    });
    try {
      final r = await context.read<AppState>().api.vehPair(imei,
          name: _name.text.trim(), vehicleRecordId: _vehicleId, protocol: _protocol);
      // veh100: remember the tracker SIM so the setup screen can open the SMS
      // app with each command filled in (stays on this phone only).
      if (mounted) setState(() => _done = r);
    } catch (e) {
      if (mounted) setState(() => _err = vehReasonText(tr, e));
    }
    if (mounted) setState(() => _busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    // insets (owner 28 Oct): the "Start pairing" button sat under the phone's
    // navigation bar. showAppSheet keeps the sheet above the bar / keyboard and
    // AppSheetBody pins the button while the form scrolls.
    if (_done != null) {
      return SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.lg),
        child: VehSetupView(
          tracker: vehMap(_done!['tracker']),
          brand: _brand,
          operator: _operator,
          simNumber: _sim.text.trim(),
          onClose: () => Navigator.pop(context, true),
        ),
      );
    }
    return AppSheetBody(
      child: _form(tr, scheme),
      primary: DsButton(
        key: const ValueKey('veh-pair-submit'),
        onPressed: _submit,
        busy: _busy,
        expand: true,
        icon: Icons.link_rounded,
        label: tr.vehPairSubmit,
      ),

    );
  }

  Widget _form(AppLocalizations tr, ColorScheme scheme) {
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Text(tr.vehPairTitle, style: Theme.of(context).textTheme.titleLarge),
      const SizedBox(height: Gap.xs),
      Text(tr.vehPairBody, style: AType.bodyMedium.copyWith(color: scheme.onSurfaceVariant, height: 1.35)),
      const WhereToBuyLink(product: BuyProduct.vehicle, dense: true),
      const SizedBox(height: Gap.sm),
      TextField(
        key: const ValueKey('veh-pair-imei'), // vehicle-e2e
        controller: _imei,
        keyboardType: TextInputType.number,
        maxLength: 15,
        buildCounter: localCounter,
        inputFormatters: [const LatinDigitsFormatter(), FilteringTextInputFormatter.digitsOnly],
        decoration: InputDecoration(
            labelText: tr.vehImeiLabel,
            helperText: _protocol == 'h02' ? tr.e2eVehH02Help : tr.vehImeiHelp,
            helperMaxLines: 2),
      ),
      const SizedBox(height: Gap.sm),
      TextField(
        key: const ValueKey('veh-pair-name'), // vehicle-e2e
        controller: _name,
        maxLength: 40,
        buildCounter: localCounter,
        decoration: InputDecoration(labelText: tr.vehNameLabel),
      ),
      if (_vehicles.isNotEmpty) ...[
        const SizedBox(height: Gap.sm),
        DropdownButtonFormField<int?>(
          initialValue: _vehicleId,
          isExpanded: true,
          decoration: InputDecoration(labelText: tr.vehLinkVehicle),
          items: [
            DropdownMenuItem<int?>(value: null, child: Text(tr.vehLinkNone)),
            for (final v in _vehicles)
              DropdownMenuItem<int?>(
                value: v['id'] as int?,
                child: Text(
                  '${vehMap(v['data'])['name'] ?? vehMap(v['data'])['registration_no'] ?? v['id']}',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
          ],
          onChanged: (v) => setState(() => _vehicleId = v),
        ),
      ],
      const SizedBox(height: Gap.md),
      // veh100: pick the BRAND printed on the box (the protocol follows);
      // chips wrap at 400 dp / large font (48 dp targets).
      Text(tr.v100BrandLabel, style: Theme.of(context).textTheme.labelLarge),
      const SizedBox(height: Gap.xs),
      Wrap(spacing: Gap.sm, runSpacing: Gap.xs, children: [
        for (final b in kVehBrands)
          ChoiceChip(
            key: ValueKey('veh-brand-${b.$1}'),
            materialTapTargetSize: MaterialTapTargetSize.padded,
            label: Text(vehBrandLabel(tr, b.$1)),
            selected: _brand == b.$1,
            onSelected: (_) => setState(() {
              _brand = b.$1;
              _protocol = b.$2;
            }),
          ),
      ]),
      const SizedBox(height: Gap.sm),
      Text(tr.v100OperatorLabel, style: Theme.of(context).textTheme.labelLarge),
      const SizedBox(height: Gap.xs),
      Wrap(spacing: Gap.sm, runSpacing: Gap.xs, children: [
        for (final o in kVehOperators)
          ChoiceChip(
            materialTapTargetSize: MaterialTapTargetSize.padded,
            label: Text(vehOperatorLabel(tr, o)),
            selected: _operator == o,
            onSelected: (_) => setState(() => _operator = o),
          ),
      ]),
      const SizedBox(height: Gap.sm),
      TextField(
        controller: _sim,
        keyboardType: TextInputType.phone,
        maxLength: 14,
        buildCounter: localCounter,
        decoration: InputDecoration(
            labelText: tr.v100SimLabel, helperText: tr.v100SimHelp, helperMaxLines: 3),
      ),
      const SizedBox(height: Gap.md),
      Text(tr.vehMonthlyCost(vehNumStr(context, widget.monthCredits)),
          style: AType.bodyMedium.copyWith(color: scheme.onSurfaceVariant)),
      if (_inferred) ...[
        const SizedBox(height: Gap.sm),
        Text(tr.cvvH02Picked, style: AType.bodyMedium.copyWith(color: scheme.primary)),
      ],
      if (_err != null) ...[
        const SizedBox(height: Gap.sm),
        Text(_err!, style: AType.bodyMedium.copyWith(color: scheme.error, fontWeight: FontWeight.w600)),
      ],
    ]);
  }

}

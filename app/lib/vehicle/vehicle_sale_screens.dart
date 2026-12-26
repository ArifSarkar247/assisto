// vehicle-sale (REMAINING_WORK new-11; owner yes with conditions, inbox 031,
// mockup 84): sell a vehicle safely.
//
//   VehicleSellScreen     the owner: start -> code + QR -> the buyer's name
//                         appears -> "Confirm handover" (warns: you lose live
//                         location, alerts and engine cut-off) -> dated record.
//   VehicleReceiveScreen  the buyer: type the code -> confirm -> wait for the
//                         seller -> dated record -> check the tracker label
//                         (last 6 IMEI digits) to turn on engine cut-off.
//
// Both sides confirm (owner condition); the server moves the tracker only on
// the seller's confirm, wipes everything from before the handover, and keeps
// engine cut-off off on a moving vehicle (backend core/vehicle_sale.py,
// core/vehicle_service.cutoff_gate). Behind the switch vehicle_safe_sale.
// Strings: the bilingual table below (no Bangla glyphs in this file).
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../api.dart';
import '../ds/ds.dart';
import '../theme.dart';

// ------------------------------------------------------------------ source
abstract class VehicleSaleSource {
  Future<Map<String, dynamic>> start(int trackerId);
  Future<Map<String, dynamic>> get(int saleId);
  Future<Map<String, dynamic>> accept(String code);
  Future<Map<String, dynamic>> confirm(int saleId);
  Future<Map<String, dynamic>> cancel(int saleId);
  Future<List<Map<String, dynamic>>> mine();
  Future<Map<String, dynamic>> cutVerify(int trackerId, String labelTail);
}

Map<String, dynamic> vsMap(Object? v) => v is Map ? v.cast<String, dynamic>() : <String, dynamic>{};

class ApiVehicleSaleSource implements VehicleSaleSource {
  final ApiClient api;
  ApiVehicleSaleSource(this.api);
  @override
  Future<Map<String, dynamic>> start(int trackerId) async =>
      vsMap((await api.postJson('/vehicle/trackers/$trackerId/sell'))['sale']);
  @override
  Future<Map<String, dynamic>> get(int saleId) async => vsMap((await api.getJson('/vehicle/sales/$saleId'))['sale']);
  @override
  Future<Map<String, dynamic>> accept(String code) async =>
      vsMap((await api.postJson('/vehicle/sales/accept', {'code': code}))['sale']);
  @override
  Future<Map<String, dynamic>> confirm(int saleId) async =>
      vsMap((await api.postJson('/vehicle/sales/$saleId/confirm'))['sale']);
  @override
  Future<Map<String, dynamic>> cancel(int saleId) => api.postJson('/vehicle/sales/$saleId/cancel');
  @override
  Future<List<Map<String, dynamic>>> mine() async {
    final v = (await api.getJson('/vehicle/sales/mine'))['sales'];
    return v is List ? v.map(vsMap).toList() : const [];
  }

  @override
  Future<Map<String, dynamic>> cutVerify(int trackerId, String labelTail) =>
      api.postJson('/vehicle/trackers/$trackerId/cut-verify', {'label_tail': labelTail});
}

// ----------------------------------------------------------------- strings
bool _bn(BuildContext c) => Localizations.localeOf(c).languageCode == 'bn';

String vsStr(BuildContext c, String key) {
  final p = _vsStrings[key];
  if (p == null) return key;
  return _bn(c) ? p[0] : p[1];
}

String vsErr(BuildContext c, Object e) {
  final r = e is ApiException ? (e.reason ?? e.message) : '';
  const known = {
    'recent_theft_signal', 'not_owner', 'not_paired', 'expired', 'closed', 'buyer_must_differ',
    'not_found', 'bad_label', 'locked', 'not_vehicle',
  };
  return vsStr(c, known.contains(r) ? 'vsErr_$r' : 'vsErrGeneric');
}

const Map<String, List<String>> _vsStrings = {
  'vsSellTitle': ['\u0997\u09BE\u09A1\u09BC\u09BF \u09A8\u09BF\u09B0\u09BE\u09AA\u09A6\u09C7 \u09AC\u09BF\u0995\u09CD\u09B0\u09BF', 'Sell vehicle safely'],
  'vsReceiveTitle': ['\u0997\u09BE\u09A1\u09BC\u09BF \u0997\u09CD\u09B0\u09B9\u09A3', 'Receive a vehicle'],
  'vsCodeHint': ['\u0995\u09CD\u09B0\u09C7\u09A4\u09BE Assisto-\u09A4\u09C7 \u098F\u0987 \u0995\u09CB\u09A1 \u09A6\u09C7\u09AC\u09C7\u09A8 · \u09E8\u09EA \u0998\u09A3\u09CD\u099F\u09BE \u09AC\u09C8\u09A7', 'The buyer enters this code in Assisto · valid 24 hours'],
  'vsBuyerGets': ['\u0995\u09CD\u09B0\u09C7\u09A4\u09BE \u09AA\u09BE\u09AC\u09C7\u09A8', 'The buyer gets'],
  'vsBuyerNot': ['\u0995\u09CD\u09B0\u09C7\u09A4\u09BE \u09AA\u09BE\u09AC\u09C7\u09A8 \u09A8\u09BE', 'The buyer does not get'],
  'vsCutoff': ['\u0987\u099E\u09CD\u099C\u09BF\u09A8-\u09AC\u09A8\u09CD\u09A7 \u0995\u09CD\u09B7\u09AE\u09A4\u09BE', 'Engine cut-off'],
  'vsTheftNote': ['\u099A\u09C1\u09B0\u09BF\u09B0 \u09B0\u09BF\u09AA\u09CB\u09B0\u09CD\u099F \u0996\u09CB\u09B2\u09BE \u09A5\u09BE\u0995\u09B2\u09C7 \u09AC\u09BE \u0997\u09A4 \u09ED \u09A6\u09BF\u09A8\u09C7 \u099A\u09C1\u09B0\u09BF\u09B0 \u09B8\u0982\u0995\u09C7\u09A4 \u09A5\u09BE\u0995\u09B2\u09C7 \u09B9\u09B8\u09CD\u09A4\u09BE\u09A8\u09CD\u09A4\u09B0 \u0986\u099F\u0995\u09C7 \u09A5\u09BE\u0995\u09AC\u09C7।', 'The transfer is blocked while a theft report is open or after a theft signal in the last 7 days.'],
  'vsWaitBuyer': ['\u0995\u09CD\u09B0\u09C7\u09A4\u09BE\u09B0 \u0995\u09CB\u09A1 \u09A6\u09C7\u0993\u09AF\u09BC\u09BE\u09B0 \u0985\u09AA\u09C7\u0995\u09CD\u09B7\u09BE\u09AF\u09BC…', 'Waiting for the buyer to enter the code…'],
  'vsBuyerReady': ['\u0995\u09CD\u09B0\u09C7\u09A4\u09BE \u0995\u09CB\u09A1 \u09A6\u09BF\u09AF\u09BC\u09C7\u099B\u09C7\u09A8', 'The buyer entered the code'],
  'vsConfirmHandover': ['\u09B9\u09B8\u09CD\u09A4\u09BE\u09A8\u09CD\u09A4\u09B0 \u09A8\u09BF\u09B6\u09CD\u099A\u09BF\u09A4 \u0995\u09B0\u09C1\u09A8', 'Confirm handover'],
  'vsConfirmTitle': ['\u0997\u09BE\u09A1\u09BC\u09BF \u09B9\u09B8\u09CD\u09A4\u09BE\u09A8\u09CD\u09A4\u09B0 \u0995\u09B0\u09AC\u09C7\u09A8?', 'Hand over the vehicle?'],
  'vsCancel': ['\u09AC\u09BE\u09A4\u09BF\u09B2', 'Cancel'],
  'vsKeep': ['\u098F\u0996\u09A8 \u09A8\u09BE', 'Not now'],
  'vsCancelSale': ['\u09AC\u09BF\u0995\u09CD\u09B0\u09BF \u09AC\u09BE\u09A4\u09BF\u09B2', 'Cancel the sale'],
  'vsDone': ['\u09B9\u09B8\u09CD\u09A4\u09BE\u09A8\u09CD\u09A4\u09B0 \u09B9\u09AF\u09BC\u09C7\u099B\u09C7', 'Handed over'],
  'vsSellerLost': ['\u098F\u0996\u09A8 \u09A5\u09C7\u0995\u09C7 \u0986\u09AA\u09A8\u09BF \u098F\u0987 \u0997\u09BE\u09A1\u09BC\u09BF\u09B0 \u09B2\u09BE\u0987\u09AD \u09B2\u09CB\u0995\u09C7\u09B6\u09A8, \u09B8\u09A4\u09B0\u09CD\u0995\u09A4\u09BE \u09AC\u09BE \u0987\u099E\u09CD\u099C\u09BF\u09A8-\u09AC\u09A8\u09CD\u09A7 \u09AA\u09BE\u09AC\u09C7\u09A8 \u09A8\u09BE।', "From now on you no longer get this vehicle's live location, alerts or engine cut-off."],
  'vsEnterCode': ['\u09AC\u09BF\u0995\u09CD\u09B0\u09C7\u09A4\u09BE\u09B0 \u09A6\u09C7\u0993\u09AF\u09BC\u09BE \u09EE \u0985\u0995\u09CD\u09B7\u09B0\u09C7\u09B0 \u0995\u09CB\u09A1', 'The 8-character code from the seller'],
  'vsReceiveBtn': ['\u0995\u09CB\u09A1 \u09A6\u09BF\u09AF\u09BC\u09C7 \u09A8\u09BF\u09B6\u09CD\u099A\u09BF\u09A4 \u0995\u09B0\u09C1\u09A8', 'Confirm with the code'],
  'vsWaitSeller': ['\u09AC\u09BF\u0995\u09CD\u09B0\u09C7\u09A4\u09BE\u09B0 \u09A8\u09BF\u09B6\u09CD\u099A\u09BF\u09A4 \u0995\u09B0\u09BE\u09B0 \u0985\u09AA\u09C7\u0995\u09CD\u09B7\u09BE\u09AF\u09BC… \u09A4\u09BF\u09A8\u09BF \u09A8\u09BF\u09B6\u09CD\u099A\u09BF\u09A4 \u0995\u09B0\u09B2\u09C7 \u09A4\u09AC\u09C7\u0987 \u0997\u09BE\u09A1\u09BC\u09BF \u0986\u09AA\u09A8\u09BE\u09B0।', 'Waiting for the seller to confirm… the vehicle is yours only after they do.'],
  'vsReceived': ['\u0997\u09BE\u09A1\u09BC\u09BF \u0986\u09AA\u09A8\u09BE\u09B0 \u0985\u09CD\u09AF\u09BE\u0995\u09BE\u0989\u09A8\u09CD\u099F\u09C7 \u098F\u09B8\u09C7\u099B\u09C7', 'The vehicle is now in your account'],
  'vsLabelTitle': ['\u0987\u099E\u09CD\u099C\u09BF\u09A8-\u09AC\u09A8\u09CD\u09A7 \u099A\u09BE\u09B2\u09C1 \u0995\u09B0\u09A4\u09C7: \u099F\u09CD\u09B0\u09CD\u09AF\u09BE\u0995\u09BE\u09B0\u09C7\u09B0 \u09B2\u09C7\u09AC\u09C7\u09B2\u09C7 IMEI-\u098F\u09B0 \u09B6\u09C7\u09B7 \u09EC\u099F\u09BF \u09B8\u0982\u0996\u09CD\u09AF\u09BE', 'To turn on engine cut-off: the last 6 digits of the IMEI on the tracker label'],
  'vsLabelBtn': ['\u09AE\u09BF\u09B2\u09BF\u09AF\u09BC\u09C7 \u09A6\u09C7\u0996\u09C1\u09A8', 'Check'],
  'vsLabelOk': ['\u09AF\u09BE\u099A\u09BE\u0987 \u09B9\u09AF\u09BC\u09C7\u099B\u09C7 — \u0987\u099E\u09CD\u099C\u09BF\u09A8-\u09AC\u09A8\u09CD\u09A7 \u0986\u09AA\u09A8\u09BE\u09B0 \u099C\u09A8\u09CD\u09AF \u099A\u09BE\u09B2\u09C1 (\u099A\u09B2\u09A8\u09CD\u09A4 \u0997\u09BE\u09A1\u09BC\u09BF\u09A4\u09C7 \u0995\u0996\u09A8\u09CB \u09A8\u09AF\u09BC)।', 'Checked — engine cut-off is on for you (never on a moving vehicle).'],
  'vsRecords': ['\u0986\u09AE\u09BE\u09B0 \u0997\u09BE\u09A1\u09BC\u09BF \u09B9\u09B8\u09CD\u09A4\u09BE\u09A8\u09CD\u09A4\u09B0\u09C7\u09B0 \u09B0\u09C7\u0995\u09B0\u09CD\u09A1', 'My vehicle handover records'],
  'vsRetry': ['\u0986\u09AC\u09BE\u09B0 \u099A\u09C7\u09B7\u09CD\u099F\u09BE', 'Try again'],
  'vsErrGeneric': ['\u098F\u0996\u09A8 \u0995\u09B0\u09BE \u0997\u09C7\u09B2 \u09A8\u09BE — \u0986\u09AC\u09BE\u09B0 \u099A\u09C7\u09B7\u09CD\u099F\u09BE \u0995\u09B0\u09C1\u09A8।', 'Could not do that now — please try again.'],
  'vsErr_recent_theft_signal': ['\u0997\u09A4 \u09ED \u09A6\u09BF\u09A8\u09C7 \u099A\u09C1\u09B0\u09BF\u09B0 \u09AE\u09A4\u09CB \u09B8\u0982\u0995\u09C7\u09A4 \u0986\u099B\u09C7 — \u09A8\u09BF\u09B0\u09BE\u09AA\u09A4\u09CD\u09A4\u09BE\u09B0 \u099C\u09A8\u09CD\u09AF \u098F\u0996\u09A8 \u09B9\u09B8\u09CD\u09A4\u09BE\u09A8\u09CD\u09A4\u09B0 \u09AC\u09A8\u09CD\u09A7।', 'A theft-like signal in the last 7 days — the transfer is blocked for safety.'],
  'vsErr_not_owner': ['\u09B6\u09C1\u09A7\u09C1 \u0997\u09BE\u09A1\u09BC\u09BF\u09B0 \u09AE\u09BE\u09B2\u09BF\u0995 \u09AC\u09BF\u0995\u09CD\u09B0\u09BF \u0995\u09B0\u09A4\u09C7 \u09AA\u09BE\u09B0\u09C7\u09A8।', "Only the vehicle's owner can sell it."],
  'vsErr_not_paired': ['\u099F\u09CD\u09B0\u09CD\u09AF\u09BE\u0995\u09BE\u09B0 \u098F\u0996\u09A8\u09CB \u09AF\u09C1\u0995\u09CD\u09A4 \u09B9\u09AF\u09BC\u09A8\u09BF।', 'The tracker is not connected yet.'],
  'vsErr_not_vehicle': ['\u098F\u099F\u09BF \u0997\u09BE\u09A1\u09BC\u09BF\u09B0 \u099F\u09CD\u09B0\u09CD\u09AF\u09BE\u0995\u09BE\u09B0 \u09A8\u09AF\u09BC।', 'This is not a vehicle tracker.'],
  'vsErr_expired': ['\u0995\u09CB\u09A1\u09C7\u09B0 \u09AE\u09C7\u09AF\u09BC\u09BE\u09A6 \u09B6\u09C7\u09B7 — \u09A8\u09A4\u09C1\u09A8 \u0995\u09CB\u09A1 \u09A8\u09BF\u09A8।', 'The code has expired — get a new one.'],
  'vsErr_closed': ['\u098F\u0987 \u09AC\u09BF\u0995\u09CD\u09B0\u09BF \u0986\u09B0 \u099A\u09BE\u09B2\u09C1 \u09A8\u09C7\u0987।', 'This sale is no longer open.'],
  'vsErr_buyer_must_differ': ['\u09A8\u09BF\u099C\u09C7\u09B0 \u0997\u09BE\u09A1\u09BC\u09BF \u09A8\u09BF\u099C\u09C7 \u0995\u09BF\u09A8\u09A4\u09C7 \u09AA\u09BE\u09B0\u09AC\u09C7\u09A8 \u09A8\u09BE।', 'You cannot buy your own vehicle.'],
  'vsErr_not_found': ['\u0995\u09CB\u09A1\u099F\u09BF \u09AE\u09C7\u09B2\u09C7\u09A8\u09BF।', 'That code was not found.'],
  'vsErr_bad_label': ['\u09B8\u0982\u0996\u09CD\u09AF\u09BE\u0997\u09C1\u09B2\u09CB \u09AE\u09C7\u09B2\u09C7\u09A8\u09BF।', 'The digits do not match.'],
  'vsErr_locked': ['\u0985\u09A8\u09C7\u0995\u09AC\u09BE\u09B0 \u09AD\u09C1\u09B2 \u09B9\u09AF\u09BC\u09C7\u099B\u09C7 — Assisto \u09B8\u09BE\u09AA\u09CB\u09B0\u09CD\u099F\u09C7 \u09AF\u09CB\u0997\u09BE\u09AF\u09CB\u0997 \u0995\u09B0\u09C1\u09A8।', 'Too many wrong tries — contact Assisto support.'],
};

// ------------------------------------------------------------- small parts
Widget _note(BuildContext c, IconData icon, String text, {bool ok = false, Key? key}) {
  final a = AssistoTokens.of(c);
  final (bg, ink) = ok ? (a.successContainer, a.onSuccessContainer) : (a.infoContainer, a.onInfoContainer);
  return Container(
    key: key,
    width: double.infinity,
    padding: const EdgeInsets.all(Gap.md),
    decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(DsRadius.card)),
    child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Icon(icon, color: ink, size: 20),
      const SizedBox(width: Gap.sm),
      Expanded(child: Text(text, style: AType.bodyMedium.copyWith(color: ink))),
    ]),
  );
}

Widget _facts(BuildContext c, Map<String, dynamic> s) => DsCard(
      padding: const EdgeInsets.symmetric(vertical: Gap.xs),
      child: Column(children: [
        ListTile(
            leading: const Icon(Icons.check_rounded),
            title: Text(vsStr(c, 'vsBuyerGets')),
            subtitle: Text('${s['buyer_gets'] ?? ''}')),
        ListTile(
            leading: const Icon(Icons.block_rounded),
            title: Text(vsStr(c, 'vsBuyerNot')),
            subtitle: Text('${s['buyer_does_not_get'] ?? ''}')),
        ListTile(
            leading: const Icon(Icons.power_settings_new_rounded),
            title: Text(vsStr(c, 'vsCutoff')),
            subtitle: Text('${s['cutoff_note'] ?? ''}')),
      ]),
    );

String _codeGroups(String code) =>
    code.length == 8 ? '${code.substring(0, 4)} ${code.substring(4)}' : code;

// ================================================================== seller
class VehicleSellScreen extends StatefulWidget {
  final VehicleSaleSource source;
  final int trackerId;

  /// How often the page asks whether the buyer has confirmed (null = never;
  /// tests drive it by hand).
  final Duration? pollEvery;
  const VehicleSellScreen(
      {super.key, required this.source, required this.trackerId, this.pollEvery = const Duration(seconds: 5)});

  @override
  State<VehicleSellScreen> createState() => _VehicleSellScreenState();
}

class _VehicleSellScreenState extends State<VehicleSellScreen> {
  Map<String, dynamic>? _sale;
  String? _error;
  bool _busy = false;
  Timer? _poll;

  @override
  void initState() {
    super.initState();
    _start();
  }

  @override
  void dispose() {
    _poll?.cancel();
    super.dispose();
  }

  Future<void> _start() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      _sale = await widget.source.start(widget.trackerId);
      _arm();
    } catch (e) {
      if (mounted) _error = vsErr(context, e);
    }
    if (mounted) setState(() => _busy = false);
  }

  void _arm() {
    _poll?.cancel();
    final every = widget.pollEvery;
    if (every == null) return;
    _poll = Timer.periodic(every, (_) => refresh());
  }

  /// Re-read the sale (the buyer may have confirmed).
  Future<void> refresh() async {
    final id = _sale?['id'];
    if (id is! int) return;
    try {
      final s = await widget.source.get(id);
      if (!mounted) return;
      setState(() => _sale = {..._sale!, ...s});
      if (!{'open', 'buyer_ok'}.contains(s['state'])) _poll?.cancel();
    } catch (_) {} // best-effort: background poll; the next tick tries again
  }

  Future<void> _confirm() async {
    final s = _sale!;
    final go = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        scrollable: true,
        icon: const Icon(Icons.key_rounded),
        title: Text(vsStr(ctx, 'vsConfirmTitle')),
        content: Text('${s['seller_loses'] ?? ''}', key: const ValueKey('vs-confirm-warning')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(vsStr(ctx, 'vsKeep'))),
          FilledButton(
              key: const ValueKey('vs-confirm-yes'),
              onPressed: () => Navigator.pop(ctx, true),
              child: Text(vsStr(ctx, 'vsConfirmHandover'))),
        ],
      ),
    );
    if (go != true || !mounted) return;
    setState(() => _busy = true);
    try {
      final r = await widget.source.confirm(s['id'] as int);
      _poll?.cancel();
      if (mounted) setState(() => _sale = {...s, ...r});
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(vsErr(context, e))));
    }
    if (mounted) setState(() => _busy = false);
  }

  Future<void> _cancel() async {
    final id = _sale?['id'];
    if (id is! int) return;
    try {
      await widget.source.cancel(id);
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(vsErr(context, e))));
      return;
    }
    if (mounted) Navigator.of(context).maybePop();
  }

  @override
  Widget build(BuildContext context) {
    final s = _sale;
    final state = '${s?['state'] ?? ''}';
    return Scaffold(
      appBar: AppBar(title: Text(vsStr(context, 'vsSellTitle'))),
      body: _busy && s == null
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? ListView(padding: const EdgeInsets.all(Gap.lg), children: [
                  _note(context, Icons.error_outline_rounded, _error!, key: const ValueKey('vs-error')),
                  const SizedBox(height: Gap.md),
                  DsButton.secondary(label: vsStr(context, 'vsRetry'), onPressed: _start),
                ])
              : ListView(padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, 120), children: [
                  if (state == 'open') ..._codeBlock(context, s!),
                  if (state == 'buyer_ok') ...[
                    _note(context, Icons.person_rounded,
                        '${vsStr(context, 'vsBuyerReady')}: ${s!['buyer_name'] ?? ''}',
                        key: const ValueKey('vs-buyer-ready')),
                    const SizedBox(height: Gap.md),
                    _note(context, Icons.info_outline_rounded, '${s['seller_loses'] ?? ''}'),
                    const SizedBox(height: Gap.md),
                  ],
                  if (state == 'accepted') ...[
                    _note(context, Icons.verified_rounded, '${s!['record'] ?? vsStr(context, 'vsDone')}',
                        ok: true, key: const ValueKey('vs-record')),
                    const SizedBox(height: Gap.md),
                    _note(context, Icons.location_off_rounded, vsStr(context, 'vsSellerLost'),
                        key: const ValueKey('vs-seller-lost')),
                  ],
                  if (state == 'expired' || state == 'cancelled')
                    _note(context, Icons.timer_off_rounded, vsStr(context, 'vsErr_closed')),
                  if (state == 'open' || state == 'buyer_ok') ...[
                    const SizedBox(height: Gap.md),
                    _facts(context, s!),
                    const SizedBox(height: Gap.md),
                    _note(context, Icons.shield_rounded, vsStr(context, 'vsTheftNote'), ok: true),
                  ],
                ]),
      bottomNavigationBar: s == null || !{'open', 'buyer_ok'}.contains(state)
          ? null
          : SafeArea(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.md),
                child: Column(mainAxisSize: MainAxisSize.min, children: [
                  if (state == 'buyer_ok')
                    DsButton(
                        key: const ValueKey('vs-confirm'),
                        label: vsStr(context, 'vsConfirmHandover'),
                        icon: Icons.key_rounded,
                        busy: _busy,
                        expand: true,
                        onPressed: _busy ? null : _confirm),
                  TextButton(
                      key: const ValueKey('vs-cancel'),
                      onPressed: _cancel,
                      child: Text(vsStr(context, 'vsCancelSale'))),
                ]),
              ),
            ),
    );
  }

  List<Widget> _codeBlock(BuildContext context, Map<String, dynamic> s) {
    final scheme = Theme.of(context).colorScheme;
    final code = '${s['code'] ?? ''}';
    final token = '${s['token'] ?? ''}';
    return [
      if (token.isNotEmpty)
        Center(
          child: Container(
            color: Colors.white,
            padding: const EdgeInsets.all(Gap.sm),
            child: QrImageView(data: 'assisto-vehicle-sale:$token', size: 168, backgroundColor: Colors.white),
          ),
        ),
      const SizedBox(height: Gap.sm),
      Center(
        child: SelectableText(_codeGroups(code),
            key: const ValueKey('vs-code'),
            style: AType.headlineSmall.copyWith(fontWeight: FontWeight.w700, letterSpacing: 2)),
      ),
      Center(
        child: Text(vsStr(context, 'vsCodeHint'),
            textAlign: TextAlign.center, style: AType.bodySmall.copyWith(color: scheme.ds.muted)),
      ),
      const SizedBox(height: Gap.md),
      _note(context, Icons.hourglass_top_rounded, vsStr(context, 'vsWaitBuyer')),
    ];
  }
}

// =================================================================== buyer
class VehicleReceiveScreen extends StatefulWidget {
  final VehicleSaleSource source;
  final Duration? pollEvery;
  const VehicleReceiveScreen({super.key, required this.source, this.pollEvery = const Duration(seconds: 5)});

  @override
  State<VehicleReceiveScreen> createState() => _VehicleReceiveScreenState();
}

class _VehicleReceiveScreenState extends State<VehicleReceiveScreen> {
  final _code = TextEditingController();
  final _label = TextEditingController();
  Map<String, dynamic>? _sale;
  String? _error, _labelMsg;
  bool _busy = false, _labelOk = false;
  Timer? _poll;

  @override
  void dispose() {
    _poll?.cancel();
    _code.dispose();
    _label.dispose();
    super.dispose();
  }

  Future<void> _accept() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      _sale = await widget.source.accept(_code.text.trim());
      final every = widget.pollEvery;
      if (every != null) _poll = Timer.periodic(every, (_) => refresh());
    } catch (e) {
      if (mounted) _error = vsErr(context, e);
    }
    if (mounted) setState(() => _busy = false);
  }

  Future<void> refresh() async {
    final id = _sale?['id'];
    if (id is! int) return;
    try {
      final s = await widget.source.get(id);
      if (!mounted) return;
      setState(() => _sale = {..._sale!, ...s});
      if (!{'open', 'buyer_ok'}.contains(s['state'])) _poll?.cancel();
    } catch (_) {} // best-effort: background poll; the next tick tries again
  }

  Future<void> _verify() async {
    final tid = _sale?['tracker_id'];
    if (tid is! int) return;
    setState(() => _busy = true);
    try {
      await widget.source.cutVerify(tid, _label.text.trim());
      _labelOk = true;
      _labelMsg = null;
    } catch (e) {
      if (mounted) _labelMsg = vsErr(context, e);
    }
    if (mounted) setState(() => _busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final s = _sale;
    final state = '${s?['state'] ?? ''}';
    return Scaffold(
      appBar: AppBar(title: Text(vsStr(context, 'vsReceiveTitle'))),
      body: ListView(padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, 120), children: [
        if (s == null) ...[
          TextField(
            key: const ValueKey('vs-code-input'),
            controller: _code,
            textCapitalization: TextCapitalization.characters,
            inputFormatters: [LengthLimitingTextInputFormatter(12)],
            decoration: InputDecoration(labelText: vsStr(context, 'vsEnterCode')),
          ),
          const SizedBox(height: Gap.md),
          if (_error != null) ...[
            _note(context, Icons.error_outline_rounded, _error!, key: const ValueKey('vs-error')),
            const SizedBox(height: Gap.md),
          ],
          DsButton(
              key: const ValueKey('vs-accept'),
              label: vsStr(context, 'vsReceiveBtn'),
              busy: _busy,
              expand: true,
              onPressed: _busy ? null : _accept),
        ] else ...[
          if (state == 'buyer_ok') ...[
            _note(context, Icons.hourglass_top_rounded, vsStr(context, 'vsWaitSeller'),
                key: const ValueKey('vs-wait-seller')),
            const SizedBox(height: Gap.md),
            _facts(context, s),
          ],
          if (state == 'accepted') ...[
            _note(context, Icons.verified_rounded, '${s['record'] ?? vsStr(context, 'vsReceived')}',
                ok: true, key: const ValueKey('vs-record')),
            const SizedBox(height: Gap.md),
            if (!_labelOk && s['cut_verified'] != true) ...[
              Text(vsStr(context, 'vsLabelTitle'), style: AType.titleSmall.copyWith(fontWeight: FontWeight.w700)),
              const SizedBox(height: Gap.sm),
              TextField(
                key: const ValueKey('vs-label-input'),
                controller: _label,
                keyboardType: TextInputType.number,
                inputFormatters: [LengthLimitingTextInputFormatter(6)],
              ),
              const SizedBox(height: Gap.sm),
              if (_labelMsg != null) ...[
                _note(context, Icons.error_outline_rounded, _labelMsg!, key: const ValueKey('vs-label-error')),
                const SizedBox(height: Gap.sm),
              ],
              DsButton.secondary(
                  key: const ValueKey('vs-label-check'),
                  label: vsStr(context, 'vsLabelBtn'),
                  onPressed: _busy ? null : _verify),
            ] else
              _note(context, Icons.power_settings_new_rounded, vsStr(context, 'vsLabelOk'),
                  ok: true, key: const ValueKey('vs-label-ok')),
          ],
          if (state == 'expired' || state == 'cancelled')
            _note(context, Icons.timer_off_rounded, vsStr(context, 'vsErr_closed')),
        ],
      ]),
    );
  }
}

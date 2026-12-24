// tracker-wizard (owner-approved mockup 29; owner orders 17-18 Nov + inbox 013):
// the user buys a GPS tracker and sets it up HIMSELF in 7 steps —
//   1 supported trackers (+ where to buy)   2 the model + what you need
//   3 tracker ID (scan or type, checked as you type)
//   4 the tracker's SIM: operator (APN follows it) + the SIM's number
//   5 the setup SMS: each button opens the phone's SMS app with the message
//     written; the user taps Send. Assisto never reads or sends an SMS.
//   6 a real wait for the first packet (server state pending -> paired)
//   7 tracker connected (+ the help screen: Assisto chat first, a person
//     only for hard cases).
// Binding is the existing owner-only pairing (POST /vehicle/trackers); the
// SMS text comes from GET /vehicle/wizard/plan (server-side DNS / IP choice).
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api.dart' show ApiException;
import '../ds/ds.dart';
import '../feature_flags.dart';
import '../l10n/app_localizations.dart';
import '../plans_v2/buy_inside.dart';
import '../screens/ai_chat_screen.dart';
import '../screens/itag/itag_screen.dart';
import '../screens/support_center_screen.dart';
import '../screens/vehicle_tracker_screen.dart';
import '../state.dart';
import '../theme.dart' show Brand, AFonts;
import '../widgets/num_input.dart' show LatinDigitsFormatter;
import '../widgets/qr_scan_view.dart';
import '../widgets/where_to_buy.dart';
import 'tracker_wizard_logic.dart';
import 'veh_format.dart';
import 'veh_setup.dart' show vehSmsUri;
import 'veh_share_sheet.dart';
import 'vehicle_api.dart';

/// What the wizard returns to the vehicle screen.
enum TwResult { added, otherModel }

typedef TwSmsLauncher = Future<bool> Function(Uri uri);

Future<bool> _launchSms(Uri uri) => launchUrl(uri);

String _locDigits(BuildContext context, String s) {
  if (!vehIsBn(context)) return s;
  return s.replaceAllMapped(RegExp('[0-9]'), (m) => String.fromCharCode(0x09E6 + int.parse(m[0]!)));
}

String twOperatorName(AppLocalizations tr, String id) => switch (id) {
  'gp' => tr.twOpGp,
  'robi' => tr.twOpRobi,
  'airtel' => tr.twOpAirtel,
  'banglalink' => tr.twOpBanglalink,
  _ => tr.twOpTeletalk,
};

String twOperatorShort(AppLocalizations tr, String id) => switch (id) {
  'gp' => tr.twOpGpShort,
  'robi' => tr.twOpRobi,
  'airtel' => tr.twOpAirtel,
  'banglalink' => tr.twOpBanglalink,
  _ => tr.twOpTeletalk,
};

String _formLabel(AppLocalizations tr, String form) => switch (form) {
  'portable' => tr.twFormPortable,
  'car' => tr.twFormCar,
  _ => tr.twFormBikeCar,
};

class TrackerWizardScreen extends StatefulWidget {
  const TrackerWizardScreen({super.key, this.smsLauncher, this.pollEvery = const Duration(seconds: 5)});

  /// Tests inject a fake; the app opens the phone's SMS app (never sends).
  final TwSmsLauncher? smsLauncher;
  final Duration pollEvery;

  @override
  State<TrackerWizardScreen> createState() => _TrackerWizardScreenState();
}

class _TrackerWizardScreenState extends State<TrackerWizardScreen> {
  int _step = 1;
  List<TwModel> _models = kTwModels;
  TwModel? _model;
  final _id = TextEditingController();
  final _sim = TextEditingController();
  String? _operator;
  bool _operatorByHand = false;
  String _password = '';

  Map<String, dynamic>? _tracker; // after binding (POST /vehicle/trackers)
  Map<String, dynamic>? _plan; // GET /vehicle/wizard/plan
  final Set<int> _sent = {};
  Map<String, dynamic> _status = const {};
  bool _busy = false;
  String? _err;
  bool _noCredits = false;

  Timer? _poll, _clock;
  DateTime? _waitStarted;
  Duration? _took;

  @override
  void initState() {
    super.initState();
    _loadModels();
  }

  @override
  void dispose() {
    _poll?.cancel();
    _clock?.cancel();
    _id.dispose();
    _sim.dispose();
    super.dispose();
  }

  Future<void> _loadModels() async {
    try {
      final r = await context.read<AppState>().api.vehWizardModels();
      final list = vehList(r['models']).map(TwModel.fromJson).whereType<TwModel>().toList();
      if (mounted && list.isNotEmpty) setState(() => _models = list);
    } catch (_) {} // the built-in table (same as the server's) stays
  }

  void _go(int step) {
    setState(() {
      _err = null;
      _step = step;
    });
    if (step == 6) _startWait();
  }

  void _back() {
    if (_step == 6) {
      _poll?.cancel();
      _clock?.cancel();
    }
    if (_step > 1 && _step < 7) _go(_step - 1);
  }

  // ------------------------------------------------------------ bind + plan

  Future<void> _bindAndPlan() async {
    final tr = AppLocalizations.of(context);
    final m = _model!;
    final api = context.read<AppState>().api;
    setState(() {
      _busy = true;
      _err = null;
      _noCredits = false;
    });
    try {
      final r = await api.vehPair(twDigits(_id.text), name: m.name, protocol: m.protocol);
      _tracker = vehMap(r['tracker']);
      await _loadPlan();
      if (mounted) _go(5);
    } catch (e) {
      if (mounted) {
        setState(() {
          _err = vehReasonText(tr, e);
          _noCredits = '${(e is ApiException ? e.reason : null) ?? ''}' == 'no_credits' || _err == tr.vehErrNoCredits;
        });
      }
    }
    if (mounted) setState(() => _busy = false);
  }

  Future<void> _loadPlan() async {
    final p = await context.read<AppState>().api.vehWizardPlan(_model!.id, _operator!, password: _password);
    if (mounted) setState(() => _plan = p);
  }

  // ------------------------------------------------------------ wait

  int get _trackerId => vehInt(_tracker?['id']) ?? 0;

  void _startWait() {
    _waitStarted ??= DateTime.now();
    _poll?.cancel();
    _clock?.cancel();
    _poll = Timer.periodic(widget.pollEvery, (_) => _check());
    _clock = Timer.periodic(const Duration(seconds: 1), (_) {
      if (mounted) setState(() {});
    });
    _check();
  }

  Future<void> _check() async {
    if (!mounted || _trackerId == 0) return;
    try {
      final s = await context.read<AppState>().api.vehWizardStatus(_trackerId);
      if (!mounted) return;
      setState(() => _status = s);
      if (s['connected'] == true && s['has_fix'] == true) {
        _poll?.cancel();
        _clock?.cancel();
        final secs = vehInt(s['setup_s']);
        _took = secs != null ? Duration(seconds: secs) : DateTime.now().difference(_waitStarted!);
        _go(7);
      }
    } catch (_) {} // keep waiting; the next poll tries again
  }

  Future<void> _retryPairing() async {
    final tr = AppLocalizations.of(context);
    setState(() => _busy = true);
    try {
      final r = await context.read<AppState>().api.vehPair(
        twDigits(_id.text),
        name: _model!.name,
        protocol: _model!.protocol,
      );
      _tracker = vehMap(r['tracker']);
      _status = const {};
      _waitStarted = DateTime.now();
      _startWait();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
          ..clearSnackBars()
          ..showSnackBar(SnackBar(content: Text(vehReasonText(tr, e))));
      }
    }
    if (mounted) setState(() => _busy = false);
  }

  // ------------------------------------------------------------ build

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final (title, body, bottom) = switch (_step) {
      1 => (tr.twS1Title, _devices(tr), null),
      2 => (tr.twS2Title, _pick(tr), _continue(tr, () => _go(3))),
      3 => (tr.twS3Title, _idStep(tr), _continue(tr, _idOk ? () => _go(4) : null)),
      4 => (tr.twS4Title, _simStep(tr), _continue(tr, _simOk && !_busy ? _bindAndPlan : null, busy: _busy)),
      5 => (tr.twS5Title, _smsStep(tr), _smsNext(tr)),
      6 => (tr.twS6Title, _waitStep(tr), null),
      _ => (tr.twS7Title, _connected(tr), null),
    };
    return PopScope(
      canPop: _step == 1 || _step == 7,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) _back();
      },
      child: Scaffold(
        appBar: AppBar(
          title: Text(title, maxLines: 2, overflow: TextOverflow.ellipsis),
          leading: _step == 7
              ? IconButton(
                  tooltip: tr.vehDone,
                  icon: const Icon(Icons.close_rounded),
                  onPressed: () => Navigator.pop(context, TwResult.added),
                )
              : null,
        ),
        // a plain scroll column (every row is built: short lists, and tests /
        // TalkBack can reach "Another model" on the smallest phones)
        body: SingleChildScrollView(
          key: ValueKey('tw-step-$_step'),
          padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.xl),
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [_progress(tr), ...body]),
        ),
        bottomNavigationBar: bottom == null
            ? null
            : SafeArea(
                child: Padding(padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.md), child: bottom),
              ),
      ),
    );
  }

  Widget _progress(AppLocalizations tr) {
    final ds = DsTokens.of(context);
    return Semantics(
      label: tr.twStepOf(_locDigits(context, '$_step'), _locDigits(context, '7')),
      excludeSemantics: true,
      child: Padding(
        padding: const EdgeInsets.only(bottom: Gap.md),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                for (var i = 1; i <= 7; i++) ...[
                  Expanded(
                    child: Container(
                      height: 6,
                      decoration: BoxDecoration(
                        color: i <= _step ? ds.primary : ds.border,
                        borderRadius: BorderRadius.circular(DsRadius.chip),
                      ),
                    ),
                  ),
                  if (i < 7) const SizedBox(width: Gap.xs),
                ],
              ],
            ),
            const SizedBox(height: Gap.xs),
            Text(
              tr.twStepOf(_locDigits(context, '$_step'), _locDigits(context, '7')),
              style: AType.bodySmall.copyWith(color: ds.muted),
            ),
          ],
        ),
      ),
    );
  }

  Widget _continue(AppLocalizations tr, VoidCallback? onPressed, {bool busy = false}) => DsButton(
    buttonKey: const ValueKey('tw-continue'),
    expand: true,
    busy: busy,
    label: tr.twContinue,
    onPressed: onPressed,
  );

  Widget _badge(String text) {
    final ds = DsTokens.of(context);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xxs),
      decoration: BoxDecoration(
        color: Color.alphaBlend(Brand.warning.withValues(alpha: 0.16), ds.card),
        borderRadius: BorderRadius.circular(DsRadius.chip),
      ),
      child: Text(
        text,
        style: AType.labelMedium.copyWith(fontWeight: FontWeight.w700, color: Brand.warnInk(context)),
      ),
    );
  }

  String _statusLabel(AppLocalizations tr, TwModel m) => m.status == 'testing' ? tr.twStatusTesting : tr.twStatusEarly;

  // ------------------------------------------------------------ 1 devices

  List<Widget> _devices(AppLocalizations tr) {
    final ds = DsTokens.of(context);
    final testing = _models.where((m) => m.status == 'testing').toList();
    final early = _models.where((m) => m.status != 'testing').toList();
    final itagOn = FeatureFlags.instance.isOn('itag_tags');
    return [
      DsHeroCard(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(tr.twS1Hero, style: AType.titleLarge.copyWith(fontWeight: FontWeight.w800)),
            const SizedBox(height: Gap.xs),
            Text(tr.twS1HeroBody, style: AType.bodyMedium.copyWith(color: ds.muted)),
          ],
        ),
      ),
      DsSectionHeader(tr.twS1Supported),
      for (final m in testing)
        Padding(
          padding: const EdgeInsets.only(bottom: Gap.sm),
          child: DsCard(
            key: ValueKey('tw-model-${m.id}'),
            onTap: () => _pickModel(m),
            semanticLabel: '${m.name}, ${_statusLabel(tr, m)}',
            child: Row(
              children: [
                Container(
                  width: 52,
                  height: 52,
                  decoration: BoxDecoration(color: ds.primarySoft, borderRadius: BorderRadius.circular(DsRadius.card)),
                  child: Icon(Icons.gps_fixed_rounded, color: ds.primaryInk),
                ),
                const SizedBox(width: Gap.md),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(m.name, style: AType.titleMedium.copyWith(fontWeight: FontWeight.w800)),
                      Text(
                        tr.twSpecLine(m.network, _formLabel(tr, m.form)),
                        style: AType.bodySmall.copyWith(color: ds.muted),
                      ),
                      const SizedBox(height: Gap.xs),
                      _badge(_statusLabel(tr, m)),
                    ],
                  ),
                ),
                const Icon(Icons.chevron_right_rounded),
              ],
            ),
          ),
        ),
      DsGroup(
        margin: EdgeInsets.zero,
        flat: true,
        children: [
          for (final m in early)
            DsListRow(
              key: ValueKey('tw-model-${m.id}'),
              leading: const Icon(Icons.more_horiz_rounded),
              title: m.name,
              subtitle: tr.twEarlyLine,
              trailing: const Icon(Icons.chevron_right_rounded),
              onTap: () => _pickModel(m),
            ),
          DsListRow(
            key: const ValueKey('tw-itag'),
            leading: const Icon(Icons.bluetooth_rounded),
            title: tr.twItag,
            trailing: itagOn ? const Icon(Icons.chevron_right_rounded) : _badge(tr.twStatusComing),
            onTap: itagOn ? () => Navigator.push(context, MaterialPageRoute(builder: (_) => const ItagScreen())) : null,
          ),
          DsListRow(
            key: const ValueKey('tw-other-model'),
            leading: const Icon(Icons.help_outline_rounded),
            title: tr.twOtherModel,
            subtitle: tr.twOtherModelSub,
            trailing: const Icon(Icons.chevron_right_rounded),
            onTap: () => Navigator.pop(context, TwResult.otherModel),
          ),
        ],
      ),
      const SizedBox(height: Gap.sm),
      const WhereToBuyLink(product: BuyProduct.vehicle),
      const SizedBox(height: Gap.sm),
      Text(tr.twTestingMeans, style: AType.bodySmall.copyWith(color: ds.muted)),
    ];
  }

  void _pickModel(TwModel m) {
    if (_model?.id != m.id) {
      _id.clear();
      _plan = null;
      _tracker = null;
      _sent.clear();
      _password = '';
    }
    _model = m;
    _go(2);
  }

  // ------------------------------------------------------------ 2 pick

  List<Widget> _pick(AppLocalizations tr) {
    final ds = DsTokens.of(context);
    final m = _model!;
    return [
      DsHeroCard(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(Icons.check_circle_rounded, color: ds.successInk),
                const SizedBox(width: Gap.sm),
                Expanded(
                  child: Text(m.name, style: AType.headlineSmall.copyWith(fontWeight: FontWeight.w800)),
                ),
              ],
            ),
            const SizedBox(height: Gap.sm),
            _badge(_statusLabel(tr, m)),
          ],
        ),
      ),
      DsSectionHeader(tr.twS2Need),
      DsGroup(
        margin: EdgeInsets.zero,
        children: [
          DsListRow(leading: const Icon(Icons.sim_card_rounded), title: tr.twNeedSim, subtitle: tr.twNeedSimSub),
          DsListRow(leading: const Icon(Icons.power_rounded), title: tr.twNeedPower, subtitle: tr.twNeedPowerSub),
          DsListRow(
            leading: const Icon(Icons.qr_code_rounded),
            title: tr.twNeedId,
            subtitle: m.id10 ? tr.twNeedId10 : tr.twNeedImei,
          ),
        ],
      ),
    ];
  }

  // ------------------------------------------------------------ 3 id

  TwIdCheck get _idCheck => twCheckId(_model!, _id.text);
  bool get _idOk => _idCheck == TwIdCheck.ok;

  String _idHelper(AppLocalizations tr) {
    final m = _model!;
    final n = _locDigits(context, '${twDigits(_id.text).length}');
    return switch (_idCheck) {
      TwIdCheck.ok => m.id10 ? tr.twIdHelper10 : tr.twIdHelper15,
      TwIdCheck.empty => m.id10 ? tr.twIdHelper10 : tr.twIdHelper15,
      TwIdCheck.imeiNotId => tr.twIdIsImei,
      TwIdCheck.badCheckDigit => tr.twIdBadCheck,
      _ => m.id10 ? tr.twIdCount10(n) : tr.twIdCount15(n),
    };
  }

  Future<void> _scan() async {
    final tr = AppLocalizations.of(context);
    final code = await showAppSheet<String>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      builder: (ctx) => Padding(
        padding: const EdgeInsets.all(Gap.lg),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(tr.twScanTitle, style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700)),
            const SizedBox(height: Gap.md),
            QrScanView(
              barcodes: true,
              onCode: (c) => Navigator.pop(ctx, c),
              onUnavailable: (_) => Navigator.pop(ctx, ''),
            ),
            const SizedBox(height: Gap.sm),
            Text(tr.twScanHint, textAlign: TextAlign.center, style: AType.bodySmall),
          ],
        ),
      ),
    );
    if (!mounted || code == null) return;
    final id = code.isEmpty ? null : twIdFromScan(_model!, code);
    if (id != null) {
      setState(() => _id.text = id);
    } else {
      ScaffoldMessenger.of(context)
        ..clearSnackBars()
        ..showSnackBar(SnackBar(content: Text(code.isEmpty ? tr.twScanNoCamera : tr.twScanNoId)));
    }
  }

  List<Widget> _idStep(AppLocalizations tr) {
    final ds = DsTokens.of(context);
    final m = _model!;
    final c = _idCheck;
    final bad = c == TwIdCheck.imeiNotId || c == TwIdCheck.badCheckDigit || c == TwIdCheck.tooLong;
    return [
      DsButton.secondary(
        buttonKey: const ValueKey('tw-scan'),
        expand: true,
        icon: Icons.qr_code_scanner_rounded,
        label: tr.twScan,
        onPressed: _scan,
      ),
      const SizedBox(height: Gap.md),
      Center(
        child: Text(tr.twOrType, style: AType.bodySmall.copyWith(color: ds.muted)),
      ),
      const SizedBox(height: Gap.md),
      TextField(
        key: const ValueKey('tw-id-field'),
        controller: _id,
        keyboardType: TextInputType.number,
        inputFormatters: [
          const LatinDigitsFormatter(),
          FilteringTextInputFormatter.digitsOnly,
          LengthLimitingTextInputFormatter(17),
        ],
        onChanged: (_) => setState(() {}),
        decoration: InputDecoration(
          labelText: tr.twS3Title,
          helperText: bad ? null : _idHelper(tr),
          helperMaxLines: 3,
          errorText: bad ? _idHelper(tr) : null,
          errorMaxLines: 3,
          suffixIcon: c == TwIdCheck.ok ? Icon(Icons.check_circle_rounded, color: ds.successInk) : null,
        ),
      ),
      const SizedBox(height: Gap.lg),
      DsCard(
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(Icons.lightbulb_outline_rounded, color: ds.primaryInk),
            const SizedBox(width: Gap.sm),
            Expanded(child: Text(m.id10 ? tr.twIdWhere10 : tr.twIdWhere15, style: AType.bodyMedium)),
          ],
        ),
      ),
    ];
  }

  // ------------------------------------------------------------ 4 sim

  String? get _simNumber => twNormalizeBdMobile(_sim.text);
  bool get _simOk => _operator != null && _simNumber != null;

  List<Widget> _simStep(AppLocalizations tr) {
    final ds = DsTokens.of(context);
    final guess = twOperatorFromNumber(_sim.text);
    final mismatch = guess != null && _operator != null && guess != _operator;
    final typed = twDigits(_sim.text).length >= 11;
    return [
      Text(tr.twS4Which, style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700)),
      const SizedBox(height: Gap.md),
      LayoutBuilder(
        builder: (context, box) {
          final w = (box.maxWidth - Gap.md) / 2;
          return Wrap(
            spacing: Gap.md,
            runSpacing: Gap.md,
            children: [
              for (final (op, _) in kTwOperators)
                SizedBox(
                  width: w,
                  child: DsTile(
                    key: ValueKey('tw-op-$op'),
                    icon: _operator == op ? Icons.sim_card_rounded : Icons.sim_card_outlined,
                    label: twOperatorShort(tr, op),
                    selected: _operator == op,
                    onTap: () => setState(() {
                      _operator = op;
                      _operatorByHand = true;
                      _plan = null;
                    }),
                  ),
                ),
            ],
          );
        },
      ),
      if (_operator != null) ...[
        const SizedBox(height: Gap.sm),
        Text(
          tr.twApnWillUse(twApnFor(_operator!), twOperatorName(tr, _operator!)),
          key: const ValueKey('tw-apn-preview'),
          style: AType.bodySmall.copyWith(color: ds.muted),
        ),
      ],
      const SizedBox(height: Gap.lg),
      TextField(
        key: const ValueKey('tw-sim-field'),
        controller: _sim,
        keyboardType: TextInputType.phone,
        inputFormatters: [
          const LatinDigitsFormatter(),
          FilteringTextInputFormatter.allow(RegExp(r'[0-9+\- ]')),
          LengthLimitingTextInputFormatter(16),
        ],
        onChanged: (_) => setState(() {
          final g = twOperatorFromNumber(_sim.text);
          if (!_operatorByHand && g != null) {
            _operator = g;
            _plan = null;
          }
        }),
        decoration: InputDecoration(
          labelText: tr.twSimLabel,
          helperText: tr.twSimHelper,
          errorText: typed && _simNumber == null ? tr.twSimBad : null,
        ),
      ),
      if (mismatch) ...[
        const SizedBox(height: Gap.sm),
        Text(
          tr.twSimMismatch(twOperatorName(tr, guess)),
          style: AType.bodySmall.copyWith(color: Brand.warnInk(context)),
        ),
      ],
      const SizedBox(height: Gap.lg),
      DsCard(
        child: Text(tr.twSimNeeds, style: AType.bodyMedium.copyWith(color: ds.text)),
      ),
      if (_err != null) ...[
        const SizedBox(height: Gap.md),
        Text(
          _err!,
          key: const ValueKey('tw-error'),
          style: AType.bodyMedium.copyWith(color: Theme.of(context).colorScheme.error),
        ),
        if (_noCredits) ...[
          const SizedBox(height: Gap.sm),
          DsButton(
            buttonKey: const ValueKey('tw-buy-credits'),
            icon: Icons.bolt_rounded,
            label: tr.biGetCredits,
            onPressed: () => BuyInside.open(context, 'vehicle'),
          ),
        ],
      ],
    ];
  }

  // ------------------------------------------------------------ 5 sms

  List<Map<String, dynamic>> get _steps => vehList(_plan?['steps']);

  String _whatTitle(AppLocalizations tr, String what) => switch (what) {
    'apn' => tr.twSmsApn,
    'server' => tr.twSmsServer,
    'gprs_on' => tr.twSmsGprs,
    'interval' => tr.twSmsInterval,
    'reset' => tr.twSmsReset,
    _ => what,
  };

  Future<void> _openSms(int i, String body) async {
    final tr = AppLocalizations.of(context);
    final uri = vehSmsUri(_simNumber ?? '', body);
    var ok = false;
    try {
      ok = await (widget.smsLauncher ?? _launchSms)(uri);
    } catch (_) {} // best-effort: no SMS app -> ok stays false and the copy fallback below tells the user
    if (!mounted) return;
    if (ok) {
      setState(() => _sent.add(i));
    } else {
      ScaffoldMessenger.of(context)
        ..clearSnackBars()
        ..showSnackBar(SnackBar(content: Text(tr.twSmsNoApp)));
      unawaited(Clipboard.setData(ClipboardData(text: body)));
    }
  }

  Future<void> _askPassword() async {
    final tr = AppLocalizations.of(context);
    final c = TextEditingController(text: _password);
    final v = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(tr.twPwTitle),
        content: TextField(
          key: const ValueKey('tw-pw-field'),
          controller: c,
          keyboardType: TextInputType.number,
          inputFormatters: [
            const LatinDigitsFormatter(),
            FilteringTextInputFormatter.digitsOnly,
            LengthLimitingTextInputFormatter(12),
          ],
          decoration: InputDecoration(
            labelText: tr.twPwLabel,
            helperText: _model!.defaultPassword.isEmpty ? tr.twPwNoDefault : tr.twPwDefault(_model!.defaultPassword),
            helperMaxLines: 2,
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: Text(tr.cancel)),
          FilledButton(onPressed: () => Navigator.pop(ctx, c.text.trim()), child: Text(tr.twPwSave)),
        ],
      ),
    );
    // (c is not disposed here: the closing dialog may still show its field)
    if (v == null || !mounted) return;
    setState(() {
      _password = v;
      _sent.clear();
    });
    try {
      await _loadPlan();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
          ..clearSnackBars()
          ..showSnackBar(SnackBar(content: Text(vehReasonText(tr, e))));
      }
    }
  }

  List<Widget> _smsStep(AppLocalizations tr) {
    final ds = DsTokens.of(context);
    final steps = _steps;
    if (_plan == null) {
      return [
        const Padding(
          padding: EdgeInsets.all(Gap.xl),
          child: Center(child: CircularProgressIndicator()),
        ),
      ];
    }
    final next = List.generate(steps.length, (i) => i).firstWhere((i) => !_sent.contains(i), orElse: () => -1);
    final server = vehMap(_plan!['server']);
    final op = '${vehMap(_plan!['operator'])['id'] ?? _operator}';
    return [
      Text(
        tr.twSmsIntro(_locDigits(context, '${steps.length}'), '${_plan!['reply_ok'] ?? 'OK'}'),
        style: AType.bodyMedium.copyWith(color: ds.muted),
      ),
      const SizedBox(height: Gap.md),
      for (var i = 0; i < steps.length; i++)
        Padding(
          padding: const EdgeInsets.only(bottom: Gap.sm),
          child: _smsCard(
            tr,
            i,
            '${steps[i]['sms']}',
            '${steps[i]['what']}',
            i == next,
            note: switch ('${steps[i]['what']}') {
              'apn' => tr.twApnUsed('${_plan!['apn']}', twOperatorName(tr, op)),
              'server' =>
                '${server['kind']}' == 'dns'
                    ? tr.twServerDns('${server['address']}')
                    : tr.twServerIp('${server['address']}'),
              _ => null,
            },
          ),
        ),
      Text(tr.twSmsNever, style: AType.bodySmall.copyWith(color: ds.muted)),
      Align(
        alignment: AlignmentDirectional.centerStart,
        child: TextButton.icon(
          key: const ValueKey('tw-password'),
          style: TextButton.styleFrom(minimumSize: const Size(48, 48)),
          onPressed: _askPassword,
          icon: const Icon(Icons.password_rounded),
          label: Text(tr.twPwChanged),
        ),
      ),
    ];
  }

  Widget _smsCard(AppLocalizations tr, int i, String sms, String what, bool isNext, {String? note}) {
    final ds = DsTokens.of(context);
    final done = _sent.contains(i);
    return DsCard(
      key: ValueKey('tw-sms-card-$i'),
      tone: done ? DsTone.success : DsTone.normal,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              done ? Icon(Icons.check_circle_rounded, color: ds.successInk) : DsStepNumber(i + 1),
              const SizedBox(width: Gap.sm),
              Expanded(
                child: Text(_whatTitle(tr, what), style: AType.titleSmall.copyWith(fontWeight: FontWeight.w700)),
              ),
              if (done) Text(tr.twSmsSent, style: AType.bodySmall.copyWith(color: ds.successInk)),
            ],
          ),
          const SizedBox(height: Gap.sm),
          Container(
            padding: const EdgeInsets.fromLTRB(Gap.sm, Gap.xxs, Gap.xxs, Gap.xxs),
            decoration: BoxDecoration(color: ds.cardHighest, borderRadius: BorderRadius.circular(DsRadius.small)),
            child: Row(
              children: [
                Expanded(
                  child: SelectableText(
                    sms,
                    key: ValueKey('tw-sms-text-$i'),
                    style: AType.bodyMedium.copyWith(fontFeatures: AFonts.tabular, letterSpacing: 0.5),
                  ),
                ),
                IconButton(
                  tooltip: tr.vehCopy,
                  icon: const Icon(Icons.copy_rounded, size: 20),
                  onPressed: () {
                    Clipboard.setData(ClipboardData(text: sms));
                    ScaffoldMessenger.of(context)
                      ..clearSnackBars()
                      ..showSnackBar(SnackBar(content: Text(tr.vehCopied)));
                  },
                ),
              ],
            ),
          ),
          if (note != null) ...[
            const SizedBox(height: Gap.xs),
            Text(
              note,
              key: ValueKey('tw-sms-note-$i'),
              style: AType.bodySmall.copyWith(color: ds.muted),
            ),
          ],
          if (!done) ...[
            const SizedBox(height: Gap.sm),
            isNext
                ? DsButton(
                    buttonKey: ValueKey('tw-sms-open-$i'),
                    icon: Icons.sms_rounded,
                    label: tr.twSmsOpen,
                    onPressed: () => _openSms(i, sms),
                  )
                : DsButton.secondary(
                    buttonKey: ValueKey('tw-sms-open-$i'),
                    icon: Icons.sms_outlined,
                    label: tr.twSmsOpen,
                    onPressed: () => _openSms(i, sms),
                  ),
          ],
        ],
      ),
    );
  }

  Widget? _smsNext(AppLocalizations tr) {
    if (_plan == null) return null;
    final all = _sent.length >= _steps.length;
    return all
        ? DsButton(
            buttonKey: const ValueKey('tw-sms-done'),
            expand: true,
            label: tr.twSmsAllSent,
            onPressed: () => _go(6),
          )
        : DsButton.secondary(
            buttonKey: const ValueKey('tw-sms-done'),
            expand: true,
            label: tr.twSmsAllSent,
            onPressed: () => _go(6),
          );
  }

  // ------------------------------------------------------------ 6 wait

  List<Widget> _waitStep(AppLocalizations tr) {
    final ds = DsTokens.of(context);
    final state = '${_status['state'] ?? _tracker?['state'] ?? 'pending'}';
    final connected = _status['connected'] == true;
    final expires = vehDate(_status['pair_expires_at'] ?? _tracker?['pair_expires_at']);
    final expired = state == 'expired' || (state == 'pending' && expires != null && expires.isBefore(DateTime.now()));
    final disabled = state == 'disabled';
    final elapsed = DateTime.now().difference(_waitStarted ?? DateTime.now());
    final lastCmd = _steps.isEmpty ? '' : '${_steps.last['sms']}';
    final (IconData icon, String line, String sub) = expired
        ? (Icons.timer_off_rounded, tr.twWaitExpired, tr.twWaitExpiredBody)
        : disabled
        ? (
            Icons.error_outline_rounded,
            tr.v100SetupDisabled,
            '${_status['disabled_reason']}' == 'no_credits' ? tr.vehErrNoCredits : tr.vehErrGeneric,
          )
        : connected
        ? (Icons.satellite_alt_rounded, tr.twWaitConnectedNoFix, tr.twWaitConnectedNoFixBody)
        : (Icons.satellite_alt_rounded, tr.twWaitLine, tr.twWaitBody);
    return [
      DsHeroCard(
        child: Semantics(
          liveRegion: true,
          child: Column(
            children: [
              DsIllustration(icon: icon, size: 80),
              const SizedBox(height: Gap.md),
              Text(
                _locDigits(context, twMmSs(elapsed)),
                key: const ValueKey('tw-wait-timer'),
                style: AType.displaySmall.copyWith(fontWeight: FontWeight.w800, fontFeatures: AFonts.tabular),
              ),
              Text(
                line,
                textAlign: TextAlign.center,
                style: AType.bodyMedium.copyWith(color: ds.muted),
              ),
              const SizedBox(height: Gap.sm),
              Text(
                sub,
                textAlign: TextAlign.center,
                style: AType.bodySmall.copyWith(color: ds.muted),
              ),
              if (expired) ...[
                const SizedBox(height: Gap.md),
                DsButton(
                  buttonKey: const ValueKey('tw-retry'),
                  icon: Icons.refresh_rounded,
                  busy: _busy,
                  label: tr.v100SetupRetry,
                  onPressed: _busy ? null : _retryPairing,
                ),
              ],
              if (disabled && '${_status['disabled_reason']}' == 'no_credits') ...[
                const SizedBox(height: Gap.md),
                DsButton(
                  icon: Icons.bolt_rounded,
                  label: tr.biGetCredits,
                  onPressed: () => BuyInside.open(context, 'vehicle'),
                ),
              ],
            ],
          ),
        ),
      ),
      DsSectionHeader(tr.twWaitCheck),
      DsGroup(
        margin: EdgeInsets.zero,
        children: [
          DsListRow(leading: const Icon(Icons.wb_sunny_outlined), title: tr.twChkSky, subtitle: tr.twChkSkySub),
          DsListRow(leading: const Icon(Icons.network_cell_rounded), title: tr.twChkData),
          DsListRow(
            leading: const Icon(Icons.mark_chat_read_outlined),
            title: tr.twChkOk,
            subtitle: lastCmd.isEmpty ? null : tr.twChkOkSub(lastCmd),
          ),
          DsListRow(leading: const Icon(Icons.power_rounded), title: tr.twChkPower),
        ],
      ),
      const SizedBox(height: Gap.md),
      DsButton.secondary(
        buttonKey: const ValueKey('tw-help'),
        expand: true,
        icon: Icons.support_agent_rounded,
        label: tr.twGetHelp,
        onPressed: _openHelp,
      ),
    ];
  }

  void _openHelp() {
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => TrackerHelpScreen(
          model: _model,
          operator: _operator,
          apn: '${_plan?['apn'] ?? (_operator == null ? '' : twApnFor(_operator!))}',
          server: '${vehMap(_plan?['server'])['address'] ?? ''}',
          state: '${_status['state'] ?? _tracker?['state'] ?? ''}',
        ),
      ),
    );
  }

  // ------------------------------------------------------------ 7 connected

  List<Widget> _connected(AppLocalizations tr) {
    final ds = DsTokens.of(context);
    final m = _model!;
    final mins = ((_took?.inSeconds ?? 0) / 60).ceil().clamp(1, 999);
    final op = _operator ?? 'gp';
    return [
      DsCard(
        tone: DsTone.success,
        child: Column(
          children: [
            DsIllustration(icon: Icons.check_circle_rounded, color: ds.success, size: 88),
            const SizedBox(height: Gap.md),
            Text(
              tr.twDoneTitle,
              style: AType.headlineSmall.copyWith(fontWeight: FontWeight.w800),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: Gap.xs),
            Text(
              tr.twDoneBody(
                _locDigits(context, '$mins'),
                m.name.replaceFirst('SinoTrack ', ''),
                twOperatorShort(tr, op),
              ),
              key: const ValueKey('tw-done-body'),
              style: AType.bodyMedium.copyWith(color: ds.muted),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: Gap.xxs),
            Text(
              tr.twApnUsed('${_plan?['apn'] ?? twApnFor(op)}', twOperatorName(tr, op)),
              style: AType.bodySmall.copyWith(color: ds.muted),
              textAlign: TextAlign.center,
            ),
          ],
        ),
      ),
      const SizedBox(height: Gap.lg),
      DsButton(
        buttonKey: const ValueKey('tw-see-live'),
        expand: true,
        icon: Icons.map_rounded,
        label: tr.twSeeLive,
        onPressed: _openTracker,
      ),
      const SizedBox(height: Gap.sm),
      DsButton.secondary(
        buttonKey: const ValueKey('tw-share'),
        expand: true,
        icon: Icons.family_restroom_rounded,
        label: tr.twShareFamily,
        onPressed: () => showAppSheet<void>(
          context: context,
          isScrollControlled: true,
          useSafeArea: true,
          builder: (_) => VehShareSheet(trackerId: _trackerId),
        ),
      ),
      DsSectionHeader(tr.twNextIfYouWant),
      DsGroup(
        margin: EdgeInsets.zero,
        children: [
          DsListRow(
            leading: const Icon(Icons.fence_rounded),
            title: tr.twNextGeofence,
            trailing: const Icon(Icons.chevron_right_rounded),
            onTap: _openTracker,
          ),
          DsListRow(
            leading: const Icon(Icons.speed_rounded),
            title: tr.twNextSpeed,
            trailing: const Icon(Icons.chevron_right_rounded),
            onTap: _openTracker,
          ),
        ],
      ),
    ];
  }

  void _openTracker() {
    Navigator.pushReplacement(
      context,
      MaterialPageRoute(builder: (_) => VehicleTrackerScreen(trackerId: _trackerId)),
      result: TwResult.added,
    );
  }
}

// ===================================================================== help

/// Tracker help: Assisto chat first (the question already written with the
/// model, SIM, APN, server address and live status), common problems, and a
/// person only for hard cases.
class TrackerHelpScreen extends StatelessWidget {
  const TrackerHelpScreen({super.key, this.model, this.operator, this.apn = '', this.server = '', this.state = ''});

  final TwModel? model;
  final String? operator;
  final String apn, server, state;

  /// The chat question, already filled in (the user reads it and taps Send).
  String chatDraft(AppLocalizations tr, String problem) => tr.twChatDraft(
    model?.name ?? tr.twUnknown,
    operator == null ? tr.twUnknown : twOperatorName(tr, operator!),
    apn.isEmpty ? tr.twUnknown : apn,
    server.isEmpty ? tr.twUnknown : server,
    state.isEmpty ? tr.twUnknown : state,
    problem,
  );

  void _ask(BuildContext context, String problem) {
    final tr = AppLocalizations.of(context);
    Navigator.push(context, MaterialPageRoute(builder: (_) => AiChatScreen(initialDraft: chatDraft(tr, problem))));
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    final pw = model?.defaultPassword ?? '';
    final problems = <(String, String, List<String>)>[
      ('nook', tr.twProbNoOk, [tr.twFixNoOk1, tr.twFixNoOk2, tr.twFixNoOk3, tr.twFixNoOk4]),
      ('offline', tr.twProbOffline, [tr.twFixOffline1, tr.twFixOffline2, tr.twFixOffline3]),
      ('far', tr.twProbFar, [tr.twFixFar1, tr.twFixFar2, tr.twFixFar3]),
      ('password', tr.twProbPassword, [pw.isEmpty ? tr.twPwNoDefault : tr.twPwDefault(pw), tr.twFixPw2, tr.twFixPw3]),
    ];
    return Scaffold(
      appBar: AppBar(title: Text(tr.twHelpTitle)),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.xl),
        children: [
          DsHeroCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  children: [
                    Icon(Icons.auto_awesome_rounded, color: ds.primaryInk),
                    const SizedBox(width: Gap.sm),
                    Expanded(
                      child: Text(tr.twHelpAsk, style: AType.titleMedium.copyWith(fontWeight: FontWeight.w800)),
                    ),
                  ],
                ),
                const SizedBox(height: Gap.xs),
                Text(tr.twHelpAskBody, style: AType.bodyMedium.copyWith(color: ds.muted)),
                const SizedBox(height: Gap.md),
                DsButton(
                  buttonKey: const ValueKey('tw-ask-chat'),
                  icon: Icons.chat_rounded,
                  label: tr.twHelpAskBtn,
                  onPressed: () => _ask(context, tr.twProbGeneral),
                ),
              ],
            ),
          ),
          DsSectionHeader(tr.twHelpCommon),
          DsGroup(
            margin: EdgeInsets.zero,
            children: [
              for (final p in problems)
                DsListRow(
                  key: ValueKey('tw-prob-${p.$1}'),
                  leading: const Icon(Icons.help_outline_rounded),
                  title: p.$2,
                  trailing: const Icon(Icons.chevron_right_rounded),
                  onTap: () => showAppSheet<void>(
                    context: context,
                    isScrollControlled: true,
                    useSafeArea: true,
                    builder: (ctx) => SingleChildScrollView(
                      padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.lg),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Text(p.$2, style: AType.titleMedium.copyWith(fontWeight: FontWeight.w800)),
                          const SizedBox(height: Gap.sm),
                          for (var i = 0; i < p.$3.length; i++)
                            Padding(
                              padding: const EdgeInsets.only(bottom: Gap.sm),
                              child: Row(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  DsStepNumber(i + 1),
                                  const SizedBox(width: Gap.sm),
                                  Expanded(child: Text(p.$3[i], style: AType.bodyMedium)),
                                ],
                              ),
                            ),
                          const SizedBox(height: Gap.sm),
                          DsButton(
                            buttonKey: ValueKey('tw-prob-ask-${p.$1}'),
                            expand: true,
                            icon: Icons.chat_rounded,
                            label: tr.twHelpAskBtn,
                            onPressed: () {
                              Navigator.pop(ctx);
                              _ask(context, p.$2);
                            },
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
            ],
          ),
          const SizedBox(height: Gap.lg),
          Center(
            child: TextButton.icon(
              key: const ValueKey('tw-person'),
              style: TextButton.styleFrom(minimumSize: const Size(48, 48)),
              icon: const Icon(Icons.person_outline_rounded),
              label: Text(tr.twHelpPerson),
              onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const SupportCenterScreen())),
            ),
          ),
          Text(
            tr.twHelpPersonBody,
            textAlign: TextAlign.center,
            style: AType.bodySmall.copyWith(color: ds.muted),
          ),
        ],
      ),
    );
  }
}

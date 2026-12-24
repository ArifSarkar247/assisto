import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../../api.dart';
import '../../ds/ds.dart';
import '../../l10n/app_localizations.dart';
import '../../state.dart';
import '../../theme.dart';
import '../../widgets/app_sheet.dart';
import '../../widgets/local_counter.dart';
import '../../widgets/skeleton.dart';
import 'market_source.dart';
import 'market_widgets.dart';

/// mock08-20 (owner mockup 08_market_seller_verify, board row 24): a Market
/// seller's four verification steps — national ID (both sides), trade
/// licence, a LIVE shop photo (camera only, never the gallery), and the
/// bKash / Nagad number proven by an SMS code. Documents go to the server
/// encrypted, only the Assisto owner reviews them, buyers only ever see the
/// "Verified seller" badge. Without the SMS gateway the number step waits
/// honestly — it is never shown as done. Server: core/market_verify.py.
abstract class SellerVerifySource {
  Future<Map<String, dynamic>> load();
  Future<Map<String, dynamic>> upload(String step, List<(List<int>, String)> files, {String source = ''});
  Future<Map<String, dynamic>> walletStart(String provider, String number);
  Future<Map<String, dynamic>> walletConfirm(String code);
  Future<Map<String, dynamic>> deleteAll();
}

class ApiSellerVerifySource implements SellerVerifySource {
  final ApiClient api;
  ApiSellerVerifySource(this.api);

  @override
  Future<Map<String, dynamic>> load() => api.getJson('/market/verify');

  @override
  Future<Map<String, dynamic>> upload(String step, List<(List<int>, String)> files, {String source = ''}) {
    final names = ['file', 'file2'];
    return api.postMultipart(
      '/market/verify/$step',
      fields: {if (source.isNotEmpty) 'source': source},
      files: {for (var i = 0; i < files.length && i < 2; i++) names[i]: files[i]},
    );
  }

  @override
  Future<Map<String, dynamic>> walletStart(String provider, String number) =>
      api.postJson('/market/verify/wallet', {'provider': provider, 'number': number});

  @override
  Future<Map<String, dynamic>> walletConfirm(String code) =>
      api.postJson('/market/verify/wallet/confirm', {'code': code});

  @override
  Future<Map<String, dynamic>> deleteAll() => api.postJson('/market/verify/delete');
}

/// Picks one photo: camera (always allowed) or gallery (only when the step
/// allows it). Returns (bytes, file name) or null. Injectable for tests.
typedef SvPicker = Future<(List<int>, String)?> Function(bool camera);

Future<(List<int>, String)?> _realPicker(bool camera) async {
  final x = await ImagePicker().pickImage(
    source: camera ? ImageSource.camera : ImageSource.gallery,
    imageQuality: 85,
    maxWidth: 2000,
  );
  if (x == null) return null;
  return (await x.readAsBytes(), x.name);
}

const kSvSteps = ['nid', 'trade', 'shop_photo', 'wallet'];

class SellerVerifyScreen extends StatefulWidget {
  final SellerVerifySource? source;
  final SvPicker? picker;
  const SellerVerifyScreen({super.key, this.source, this.picker});

  @override
  State<SellerVerifyScreen> createState() => _SellerVerifyScreenState();
}

class _SellerVerifyScreenState extends State<SellerVerifyScreen> {
  late final SellerVerifySource _src = widget.source ?? ApiSellerVerifySource(context.read<AppState>().api);
  Map<String, dynamic>? _d;
  Object? _err;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _err = null);
    try {
      final d = await _src.load();
      if (mounted) setState(() => _d = d);
    } catch (e) {
      if (mounted) setState(() => _err = e);
    }
  }

  List<Map<String, dynamic>> get _steps => mkList(_d?['steps']);

  Map<String, dynamic> _step(String s) =>
      _steps.firstWhere((x) => x['step'] == s, orElse: () => {'step': s, 'state': 'none'});

  String _title(AppLocalizations t, String s) => switch (s) {
    'nid' => t.svfNid,
    'trade' => t.svfTrade,
    'shop_photo' => t.svfShop,
    _ => t.svfWallet,
  };

  String _sub(AppLocalizations t, String s) => switch (s) {
    'nid' => t.svfNidSub,
    'trade' => t.svfTradeSub,
    'shop_photo' => t.svfShopSub,
    _ => t.svfWalletSub,
  };

  String _next(AppLocalizations t, String s) => switch (s) {
    'nid' => t.svfNextNid,
    'trade' => t.svfNextTrade,
    'shop_photo' => t.svfNextShop,
    _ => t.svfNextWallet,
  };

  Future<void> _open(String step) async {
    final st = _step(step);
    if (st['state'] == 'approved' || st['state'] == 'submitted') return;
    final changed = await showAppSheet<Map<String, dynamic>>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => _StepSheet(
        step: step,
        src: _src,
        picker: widget.picker ?? _realPicker,
        smsReady: _d?['sms_ready'] == true,
        state: '${st['state']}',
      ),
    );
    if (changed != null && mounted) {
      setState(() => _d = changed);
      if (changed['_wallet_state'] != 'pending_sms' && changed['_wallet_state'] != 'code_sent') {
        mkSnack(context, AppLocalizations.of(context).svfSent);
      }
    }
  }

  Future<void> _deleteAll() async {
    final t = AppLocalizations.of(context);
    final yes = await showAppSheet<bool>(
      context: context,
      showDragHandle: true,
      builder: (ctx) => Padding(
        key: const Key('svf-delete-sheet'),
        padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(t.svfDeleteAsk, style: Theme.of(ctx).textTheme.titleMedium),
            const SizedBox(height: Gap.lg),
            DsButton.danger(
              key: const Key('svf-delete-yes'),
              label: t.svfDeleteYes,
              icon: Icons.delete_outline_rounded,
              expand: true,
              onPressed: () => Navigator.pop(ctx, true),
            ),
            const SizedBox(height: Gap.sm),
            TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(t.svfCancel)),
          ],
        ),
      ),
    );
    if (yes != true || !mounted) return;
    try {
      final d = await _src.deleteAll();
      if (!mounted) return;
      setState(() => _d = d);
      mkSnack(context, t.svfDeleted);
    } catch (e) {
      if (mounted) mkSnack(context, mkMessage(context, e));
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(t.svfTitle)),
      body: _body(t),
      bottomNavigationBar: _bottom(t),
    );
  }

  Widget? _bottom(AppLocalizations t) {
    final d = _d;
    if (d == null) return null;
    final next = d['next_step'];
    final verified = d['verified'] == true;
    return SafeArea(
      top: false,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.lg),
        child: next is String
            ? DsButton(
                key: const Key('svf-next'),
                label: _next(t, next),
                icon: next == 'wallet' ? Icons.sms_outlined : Icons.photo_camera_outlined,
                expand: true,
                onPressed: () => _open(next),
              )
            : Text(
                verified ? t.svfVerifiedNow : t.svfAllSent,
                key: const Key('svf-all-sent'),
                textAlign: TextAlign.center,
                style: Theme.of(context).textTheme.bodyLarge,
              ),
      ),
    );
  }

  Widget _body(AppLocalizations t) {
    if (_err != null && _d == null) return MkError(error: _err!, onRetry: _load);
    final d = _d;
    if (d == null) return const SkeletonList();
    final ds = DsTokens.of(context);
    final at = AssistoTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final cat = '${d['category_label'] ?? ''}';
    final where = ['${d['area_label'] ?? ''}', if (cat.isNotEmpty) cat].where((s) => s.isNotEmpty).join(' · ');
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        key: const Key('svf-list'),
        padding: const EdgeInsets.all(Gap.lg),
        children: [
          DsSurface(
            child: Row(
              children: [
                Container(
                  width: 48,
                  height: 48,
                  decoration: BoxDecoration(color: ds.primarySoft, borderRadius: BorderRadius.circular(DsRadius.card)),
                  child: Icon(Icons.storefront_rounded, color: ds.primaryInk),
                ),
                const SizedBox(width: Gap.md),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        '${d['shop_name'] ?? ''}'.isEmpty ? t.amkSellerYou : '${d['shop_name']}',
                        style: tx.titleMedium?.copyWith(color: ds.text, fontWeight: FontWeight.w700),
                      ),
                      if (where.isNotEmpty) Text(where, style: tx.bodyMedium?.copyWith(color: ds.muted)),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: Gap.lg),
          Semantics(
            header: true,
            child: Text(
              t.svfSteps,
              style: tx.titleMedium?.copyWith(color: ds.text, fontWeight: FontWeight.w700),
            ),
          ),
          const SizedBox(height: Gap.sm),
          DsSurface(
            padding: EdgeInsets.zero,
            child: Column(
              children: [
                for (var i = 0; i < kSvSteps.length; i++) ...[
                  if (i > 0) Divider(height: 1, indent: Gap.lg, endIndent: Gap.lg, color: ds.border),
                  _row(t, i + 1, _step(kSvSteps[i])),
                ],
              ],
            ),
          ),
          const SizedBox(height: Gap.md),
          Wrap(
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: Gap.sm,
            runSpacing: Gap.xs,
            children: [
              Text(t.svfBuyersSee, style: tx.bodyMedium?.copyWith(color: ds.muted)),
              SvBadge(label: t.svfBadge),
              SvBadge(label: t.svfLicenceBadge, licence: true),
            ],
          ),
          const SizedBox(height: Gap.md),
          Container(
            key: const Key('svf-privacy'),
            padding: const EdgeInsets.all(Gap.lg),
            decoration: BoxDecoration(color: at.successContainer, borderRadius: BorderRadius.circular(DsRadius.card)),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(Icons.lock_rounded, color: at.onSuccessContainer),
                const SizedBox(width: Gap.md),
                Expanded(
                  child: Text(
                    t.svfPrivacy(mkNum(context, d['purge_days'] ?? 90)),
                    style: tx.bodyMedium?.copyWith(color: at.onSuccessContainer),
                  ),
                ),
              ],
            ),
          ),
          if (_steps.any((s) => s['state'] != 'none'))
            Align(
              alignment: Alignment.centerLeft,
              child: TextButton.icon(
                key: const Key('svf-delete'),
                onPressed: _deleteAll,
                icon: const Icon(Icons.delete_outline_rounded),
                label: Text(t.svfDeleteAll),
              ),
            ),
          const SizedBox(height: Gap.xl),
        ],
      ),
    );
  }

  Widget _row(AppLocalizations t, int n, Map<String, dynamic> s) {
    final ds = DsTokens.of(context);
    final at = AssistoTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final step = '${s['step']}';
    final state = '${s['state']}';
    final done = state == 'approved';
    final note = '${s['note'] ?? ''}';
    Widget? chip;
    switch (state) {
      case 'approved':
        chip = MkBadge(t.svfDone, color: ds.successBg, onColor: ds.successInk);
      case 'submitted':
        chip = MkBadge(t.svfInReview, color: at.warningContainer, onColor: at.onWarningContainer);
      case 'rejected':
        chip = MkBadge(t.svfRedo, color: ds.dangerBg, onColor: ds.dangerInk);
      case 'pending_sms':
        chip = MkBadge(t.svfWaitSms, color: at.warningContainer, onColor: at.onWarningContainer);
      case 'none' when s['required'] == false:
        // owner 24 Dec: the trade licence is optional (extra badge)
        chip = MkBadge(t.svfOptional, color: ds.cardHighest, onColor: ds.text);
    }
    final tappable = !(state == 'approved' || state == 'submitted');
    return InkWell(
      key: ValueKey('svf-step-$step'),
      onTap: tappable ? () => _open(step) : null,
      child: ConstrainedBox(
        constraints: const BoxConstraints(minHeight: 64),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.md),
          child: Row(
            children: [
              Container(
                width: 40,
                height: 40,
                alignment: Alignment.center,
                decoration: BoxDecoration(color: done ? ds.successBg : ds.primarySoft, shape: BoxShape.circle),
                child: done
                    ? Icon(Icons.check_rounded, color: ds.successInk)
                    : Text(
                        mkNum(context, n),
                        style: tx.titleSmall?.copyWith(color: ds.primaryInk, fontWeight: FontWeight.w700),
                      ),
              ),
              const SizedBox(width: Gap.md),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      _title(t, step),
                      style: tx.titleMedium?.copyWith(color: ds.text, fontWeight: FontWeight.w600),
                    ),
                    Text(_sub(t, step), style: tx.bodyMedium?.copyWith(color: ds.muted)),
                    if (state == 'rejected' && note.isNotEmpty)
                      Text(t.svfReason(note), style: tx.bodySmall?.copyWith(color: ds.dangerInk)),
                  ],
                ),
              ),
              const SizedBox(width: Gap.sm),
              chip ?? Icon(Icons.chevron_right_rounded, color: ds.muted),
            ],
          ),
        ),
      ),
    );
  }
}

/// The public "Verified seller" badge (the only thing buyers see).
class SvBadge extends StatelessWidget {
  final String label;
  final bool licence; // the optional trade-licence badge
  const SvBadge({super.key, required this.label, this.licence = false});

  @override
  Widget build(BuildContext context) {
    final ds = DsTokens.of(context);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.xs + 2),
      decoration: BoxDecoration(color: ds.successBg, borderRadius: BorderRadius.circular(Radii.pill)),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(licence ? Icons.workspace_premium_outlined : Icons.verified_rounded, size: 18, color: ds.successInk),
          const SizedBox(width: Gap.xs),
          Flexible(
            child: Text(
              label,
              style: Theme.of(context).textTheme.labelLarge
                  ?.copyWith(color: ds.successInk, fontWeight: FontWeight.w700),
            ),
          ),
        ],
      ),
    );
  }
}

class _StepSheet extends StatefulWidget {
  final String step;
  final SellerVerifySource src;
  final SvPicker picker;
  final bool smsReady;
  final String state;
  const _StepSheet({
    required this.step,
    required this.src,
    required this.picker,
    required this.smsReady,
    required this.state,
  });

  @override
  State<_StepSheet> createState() => _StepSheetState();
}

class _StepSheetState extends State<_StepSheet> {
  final _files = <(List<int>, String)?>[null, null];
  final _number = TextEditingController();
  final _code = TextEditingController();
  String _provider = 'bkash';
  bool _busy = false;
  bool _codeSent = false;
  bool _waitingSms = false;
  String _last4 = '';
  String? _error;

  @override
  void initState() {
    super.initState();
    _waitingSms = widget.step == 'wallet' && widget.state == 'pending_sms' && !widget.smsReady;
  }

  @override
  void dispose() {
    _number.dispose();
    _code.dispose();
    super.dispose();
  }

  int get _need => widget.step == 'nid' ? 2 : 1;
  bool get _cameraOnly => widget.step == 'shop_photo';

  Future<void> _pick(int i, bool camera) async {
    final f = await widget.picker(camera);
    if (f != null && mounted) setState(() => _files[i] = f);
  }

  Future<void> _send() async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final files = [for (var i = 0; i < _need; i++) _files[i]!];
      final d = await widget.src.upload(widget.step, files, source: _cameraOnly ? 'camera' : '');
      if (mounted) Navigator.pop(context, d);
    } catch (e) {
      if (mounted) setState(() => _error = mkMessage(context, e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _walletStart() async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final d = await widget.src.walletStart(_provider, _number.text.trim());
      if (!mounted) return;
      final st = '${d['state']}';
      _last4 = '${d['last4'] ?? ''}';
      if (st == 'code_sent') {
        setState(() => _codeSent = true);
      } else {
        // honest: no SMS gateway -> saved, waiting; never "done"
        Navigator.pop(context, {...d, '_wallet_state': st});
      }
    } catch (e) {
      if (mounted) setState(() => _error = mkMessage(context, e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _walletConfirm() async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final d = await widget.src.walletConfirm(_code.text.trim());
      if (mounted) Navigator.pop(context, d);
    } catch (e) {
      if (mounted) setState(() => _error = mkMessage(context, e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final tx = Theme.of(context).textTheme;
    final ds = DsTokens.of(context);
    final title = switch (widget.step) {
      'nid' => t.svfNid,
      'trade' => t.svfTrade,
      'shop_photo' => t.svfShop,
      _ => t.svfWallet,
    };
    final how = switch (widget.step) {
      'nid' => t.svfNidHow,
      'trade' => t.svfTradeHow,
      'shop_photo' => t.svfShopHow,
      _ => t.svfWalletHow,
    };
    return SingleChildScrollView(
      key: ValueKey('svf-sheet-${widget.step}'),
      padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(title, style: tx.titleLarge?.copyWith(color: ds.text)),
          const SizedBox(height: Gap.xs),
          Text(how, style: tx.bodyMedium?.copyWith(color: ds.muted)),
        if (widget.step == 'trade')
          Text(t.svfTradeOptionalNote, key: const Key('svf-trade-optional'), style: tx.bodyMedium?.copyWith(color: ds.muted)),
          const SizedBox(height: Gap.lg),
          if (widget.step == 'wallet') ..._wallet(t) else ..._photos(t),
          if (_error != null) ...[
            const SizedBox(height: Gap.sm),
            Text(
              _error!,
              key: const Key('svf-error'),
              style: tx.bodyMedium?.copyWith(color: ds.dangerInk),
            ),
          ],
        ],
      ),
    );
  }

  List<Widget> _photos(AppLocalizations t) {
    final ds = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final ready = [for (var i = 0; i < _need; i++) _files[i] != null].every((x) => x);
    return [
      for (var i = 0; i < _need; i++) ...[
        if (_need == 2)
          Padding(
            padding: const EdgeInsets.only(bottom: Gap.xs),
            child: Text(i == 0 ? t.svfNidFront : t.svfNidBack, style: tx.titleSmall?.copyWith(color: ds.text)),
          ),
        Row(
          children: [
            Icon(
              _files[i] != null ? Icons.check_circle_rounded : Icons.image_outlined,
              color: _files[i] != null ? ds.successInk : ds.muted,
            ),
            const SizedBox(width: Gap.sm),
            Expanded(
              child: Wrap(
                spacing: Gap.sm,
                runSpacing: Gap.sm,
                children: [
                  DsButton.secondary(
                    key: ValueKey('svf-cam-$i'),
                    label: t.svfTakePhoto,
                    icon: Icons.photo_camera_outlined,
                    onPressed: _busy ? null : () => _pick(i, true),
                  ),
                  if (!_cameraOnly)
                    DsButton.secondary(
                      key: ValueKey('svf-gal-$i'),
                      label: t.svfFromGallery,
                      icon: Icons.photo_library_outlined,
                      onPressed: _busy ? null : () => _pick(i, false),
                    ),
                ],
              ),
            ),
          ],
        ),
        const SizedBox(height: Gap.md),
      ],
      DsButton(
        key: const Key('svf-send'),
        label: t.svfSend,
        icon: Icons.lock_outline_rounded,
        expand: true,
        busy: _busy,
        onPressed: ready ? _send : null,
      ),
    ];
  }

  List<Widget> _wallet(AppLocalizations t) {
    final at = AssistoTokens.of(context);
    final tx = Theme.of(context).textTheme;
    return [
      Wrap(
        spacing: Gap.sm,
        children: [
          for (final p in const ['bkash', 'nagad'])
            DsChip(
              key: ValueKey('svf-prov-$p'),
              label: p == 'bkash' ? 'bKash' : 'Nagad',
              selected: _provider == p,
              onSelected: _codeSent ? null : (_) => setState(() => _provider = p),
            ),
        ],
      ),
      const SizedBox(height: Gap.md),
      TextField(
        key: const Key('svf-number'),
        controller: _number,
        enabled: !_codeSent,
        keyboardType: TextInputType.phone,
        decoration: InputDecoration(labelText: t.svfNumber, prefixIcon: const Icon(Icons.phone_android_rounded)),
      ),
      const SizedBox(height: Gap.md),
      if (!widget.smsReady || _waitingSms)
        Container(
          key: const Key('svf-no-sms'),
          padding: const EdgeInsets.all(Gap.md),
          margin: const EdgeInsets.only(bottom: Gap.md),
          decoration: BoxDecoration(color: at.warningContainer, borderRadius: BorderRadius.circular(DsRadius.card)),
          child: Text(t.svfNoSms, style: tx.bodyMedium?.copyWith(color: at.onWarningContainer)),
        ),
      if (!_codeSent)
        DsButton(
          key: const Key('svf-send-code'),
          label: t.svfSendCode,
          icon: Icons.sms_outlined,
          expand: true,
          busy: _busy,
          onPressed: _walletStart,
        )
      else ...[
        Text(t.svfCodeSent(mkNum(context, _last4)), style: tx.bodyMedium),
        const SizedBox(height: Gap.sm),
        TextField(
          key: const Key('svf-code'),
          controller: _code,
          keyboardType: TextInputType.number,
          maxLength: 6,
          buildCounter: localCounter,
          decoration: InputDecoration(labelText: t.svfCode),
        ),
        DsButton(
          key: const Key('svf-confirm'),
          label: t.svfConfirm,
          icon: Icons.check_rounded,
          expand: true,
          busy: _busy,
          onPressed: _walletConfirm,
        ),
      ],
    ];
  }
}

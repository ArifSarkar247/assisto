import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../../api.dart';
import '../../ds/ds.dart';
import '../../l10n/app_localizations.dart';
import '../../state.dart';
import '../../theme.dart';
import '../../widgets/app_sheet.dart';
import '../../widgets/local_counter.dart';
import '../../widgets/skeleton.dart';
import '../market/market_source.dart' show mkList;
import '../market/market_widgets.dart' show MkBadge, MkError, mkMessage, mkNum, mkSnack, mkTaka;
import '../../feature_flags.dart' show FeatureFlags; // shop-offers
import 'shop_offers_screens.dart'; // shop-offers (mockup 80)

/// mock08-20 (owner mockup 08_prochar_offer_code, board row 23): the shop's
/// own OFFER CODES and how many orders each post brought — counted only from
/// orders where the code was entered in the shop's ledger (POS checkout or
/// an online order), never a guess. Each post can get its own variant of the
/// code (SHEET50-WA for the WhatsApp status). Server: core/offer_codes.py
/// (GET/POST bizai/offers ...).
abstract class OfferCodeSource {
  Future<Map<String, dynamic>> list();
  Future<Map<String, dynamic>> create(Map<String, dynamic> body);
  Future<Map<String, dynamic>> addPost(int id, Map<String, dynamic> body);
  Future<Map<String, dynamic>> stop(int id);
}

class ApiOfferCodeSource implements OfferCodeSource {
  final ApiClient api;
  ApiOfferCodeSource(this.api);
  @override
  Future<Map<String, dynamic>> list() => api.getJson('/bizai/offers');
  @override
  Future<Map<String, dynamic>> create(Map<String, dynamic> body) => api.postJson('/bizai/offers', body);
  @override
  Future<Map<String, dynamic>> addPost(int id, Map<String, dynamic> body) =>
      api.postJson('/bizai/offers/$id/variant', body);
  @override
  Future<Map<String, dynamic>> stop(int id) => api.postJson('/bizai/offers/$id/stop');
}

const kOfcChannels = ['facebook', 'whatsapp', 'instagram', 'sms', 'poster', 'other'];

String ofcChannelLabel(AppLocalizations t, String c) => switch (c) {
  'facebook' => t.ofcChFacebook,
  'whatsapp' => t.ofcChWhatsapp,
  'instagram' => t.ofcChInstagram,
  'sms' => t.ofcChSms,
  'poster' => t.ofcChPoster,
  _ => t.ofcChOther,
};

IconData _channelIcon(String c) => switch (c) {
  'facebook' => Icons.campaign_rounded,
  'whatsapp' => Icons.chat_rounded,
  'instagram' => Icons.photo_camera_outlined,
  'sms' => Icons.sms_outlined,
  'poster' => Icons.description_outlined,
  _ => Icons.local_offer_outlined,
};

class OfferCodesScreen extends StatefulWidget {
  final OfferCodeSource? source;
  const OfferCodesScreen({super.key, this.source});

  @override
  State<OfferCodesScreen> createState() => _OfferCodesScreenState();
}

class _OfferCodesScreenState extends State<OfferCodesScreen> {
  late final OfferCodeSource _src = widget.source ?? ApiOfferCodeSource(context.read<AppState>().api);
  List<Map<String, dynamic>> _codes = const [];
  List<Map<String, dynamic>> _posts = const [];
  bool _loaded = false;
  Object? _err;
  int? _sel;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _err = null);
    try {
      final d = await _src.list();
      if (!mounted) return;
      setState(() {
        _codes = mkList(d['codes']);
        _posts = mkList(d['posts']);
        _loaded = true;
        if (_sel == null || !_codes.any((c) => c['id'] == _sel)) {
          _sel = _codes.isEmpty ? null : (_codes.first['id'] as num).toInt();
        }
      });
    } catch (e) {
      if (mounted) setState(() => _err = e);
    }
  }

  Map<String, dynamic>? get _cur => _codes.where((c) => c['id'] == _sel).cast<Map<String, dynamic>?>().firstOrNull;

  Future<void> _new() async {
    final res = await showAppSheet<Map<String, dynamic>>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => _NewCodeSheet(src: _src, posts: _posts),
    );
    if (res != null && mounted) {
      _sel = ((res['code'] as Map)['id'] as num).toInt();
      await _load();
    }
  }

  Future<void> _addPost(Map<String, dynamic> c) async {
    final res = await showAppSheet<Map<String, dynamic>>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => _AddPostSheet(src: _src, code: c, posts: _posts),
    );
    if (res != null && mounted) await _load();
  }

  Future<void> _stop(Map<String, dynamic> c) async {
    try {
      await _src.stop((c['id'] as num).toInt());
      await _load();
    } catch (e) {
      if (mounted) mkSnack(context, mkMessage(context, e));
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(t.ofcTitle), actions: [
        // shop-offers (mockup 80): put a code on the public Offers page
        if (FeatureFlags.instance.isOn('shop_offers_public'))
          IconButton(
            key: const ValueKey('ofc-public'),
            tooltip: soStr(context, 'soMineTitle'),
            icon: const Icon(Icons.storefront_rounded),
            onPressed: () => Navigator.push(
                context,
                MaterialPageRoute(
                    builder: (_) => MyShopOffersScreen(source: ApiShopOffersSource(context.read<AppState>().api)))),
          ),
      ]),
      body: _body(t),
      bottomNavigationBar: !_loaded
          ? null
          : SafeArea(
              top: false,
              child: Padding(
                padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.lg),
                child: DsButton(
                  key: const Key('ofc-new'),
                  label: t.ofcNew,
                  icon: Icons.add_rounded,
                  expand: true,
                  onPressed: _new,
                ),
              ),
            ),
    );
  }

  Widget _body(AppLocalizations t) {
    if (_err != null && !_loaded) return MkError(error: _err!, onRetry: _load);
    if (!_loaded) return const SkeletonList();
    final c = _cur;
    if (c == null) {
      return ListView(
        padding: const EdgeInsets.all(Gap.lg),
        children: [
          DsEmptyState(
            key: const Key('ofc-empty'),
            icon: Icons.local_offer_outlined,
            title: t.ofcEmptyTitle,
            benefit: t.ofcEmptyBody,
          ),
          const SizedBox(height: Gap.lg),
          _honest(t),
        ],
      );
    }
    final ds = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final r = (c['results'] as Map?)?.cast<String, dynamic>() ?? const {};
    final sources = mkList(c['sources']);
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        key: const Key('ofc-list'),
        padding: const EdgeInsets.all(Gap.lg),
        children: [
          if (_codes.length > 1) ...[
            Text(t.ofcMoreCodes, style: tx.labelLarge?.copyWith(color: ds.muted)),
            const SizedBox(height: Gap.xs),
            Wrap(
              spacing: Gap.sm,
              runSpacing: Gap.xs,
              children: [
                for (final x in _codes)
                  DsChip(
                    key: ValueKey('ofc-pick-${x['id']}'),
                    label: '${x['code']}',
                    selected: x['id'] == _sel,
                    onSelected: (_) => setState(() => _sel = (x['id'] as num).toInt()),
                  ),
              ],
            ),
            const SizedBox(height: Gap.md),
          ],
          DsHeroCard(child: _codeCard(t, c)),
          const SizedBox(height: Gap.lg),
          Semantics(header: true, child: Text(t.ofcResults, style: _h(tx, ds))),
          const SizedBox(height: Gap.sm),
          DsSurface(
            key: const Key('ofc-results'),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(child: _stat(t.ofcCount(mkNum(context, r['orders'] ?? 0)), t.ofcOrders)),
                Expanded(child: _stat(mkTaka(context, r['sales'] ?? 0), t.ofcSales)),
                Expanded(child: _stat(mkTaka(context, r['discount'] ?? 0), t.ofcDiscount)),
              ],
            ),
          ),
          const SizedBox(height: Gap.lg),
          Semantics(header: true, child: Text(t.ofcWhichPost, style: _h(tx, ds))),
          const SizedBox(height: Gap.sm),
          DsSurface(
            padding: EdgeInsets.zero,
            child: Column(
              children: [
                for (var i = 0; i < sources.length; i++) ...[
                  if (i > 0) Divider(height: 1, indent: Gap.lg, endIndent: Gap.lg, color: ds.border),
                  _sourceRow(t, sources[i]),
                ],
              ],
            ),
          ),
          const SizedBox(height: Gap.sm),
          if (c['status'] == 'live')
            Align(
              alignment: Alignment.centerLeft,
              child: TextButton.icon(
                key: const Key('ofc-add-post'),
                onPressed: () => _addPost(c),
                icon: const Icon(Icons.add_link_rounded),
                label: Text(t.ofcAddPost),
              ),
            ),
          const SizedBox(height: Gap.sm),
          _honest(t),
          if (c['status'] == 'live')
            Align(
              alignment: Alignment.centerLeft,
              child: TextButton.icon(
                key: const Key('ofc-stop'),
                onPressed: () => _stop(c),
                icon: const Icon(Icons.block_rounded),
                label: Text(t.ofcStop),
              ),
            ),
          const SizedBox(height: Gap.xl),
        ],
      ),
    );
  }

  TextStyle? _h(TextTheme tx, DsTokens ds) => tx.titleMedium?.copyWith(color: ds.text, fontWeight: FontWeight.w700);

  Widget _codeCard(AppLocalizations t, Map<String, dynamic> c) {
    final ds = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final st = '${c['status']}';
    final chip = switch (st) {
      'live' => MkBadge(t.ofcLive, color: ds.successBg, onColor: ds.successInk),
      'expired' => MkBadge(t.ofcExpired, color: ds.cardHighest, onColor: ds.text),
      _ => MkBadge(t.ofcStopped, color: ds.dangerBg, onColor: ds.dangerInk),
    };
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Flexible(
              child: InkWell(
                key: const Key('ofc-code'),
                borderRadius: BorderRadius.circular(DsRadius.card),
                onTap: () async {
                  await Clipboard.setData(ClipboardData(text: '${c['code']}'));
                  if (mounted) mkSnack(context, t.ofcCopied);
                },
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.sm),
                  decoration: BoxDecoration(
                    border: Border.all(color: ds.primaryInk, width: 2),
                    borderRadius: BorderRadius.circular(DsRadius.card),
                  ),
                  child: Text(
                    '${c['code']}',
                    style: tx.headlineSmall?.copyWith(
                      color: ds.primaryInk,
                      fontWeight: FontWeight.w800,
                      letterSpacing: 2,
                    ),
                  ),
                ),
              ),
            ),
            const SizedBox(width: Gap.sm),
            const Spacer(),
            chip,
          ],
        ),
        const SizedBox(height: Gap.md),
        Text('${c['terms'] ?? ''}', style: tx.bodyLarge?.copyWith(color: ds.text)),
      ],
    );
  }

  Widget _stat(String value, String label) {
    final ds = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        FittedBox(
          fit: BoxFit.scaleDown,
          alignment: Alignment.centerLeft,
          child: Text(
            value,
            style: tx.headlineSmall?.copyWith(color: ds.text, fontWeight: FontWeight.w800),
          ),
        ),
        Text(label, style: tx.bodyMedium?.copyWith(color: ds.muted)),
      ],
    );
  }

  Widget _sourceRow(AppLocalizations t, Map<String, dynamic> s) {
    final ds = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final ch = '${s['channel'] ?? ''}';
    final title = [
      if (ch.isNotEmpty) ofcChannelLabel(t, ch) else t.ofcCodeLine('${s['code']}'),
      if ('${s['date_text'] ?? ''}'.isNotEmpty) '${s['date_text']}',
    ].join(' · ');
    final pt = '${s['post_title'] ?? ''}';
    final sub = (s['main'] == true && pt.isNotEmpty) ? '"$pt"' : t.ofcCodeLine('${s['code']}');
    final wa = ch == 'whatsapp';
    return Padding(
      key: ValueKey('ofc-src-${s['code']}'),
      padding: const EdgeInsets.symmetric(horizontal: Gap.lg, vertical: Gap.md),
      child: Row(
        children: [
          Container(
            width: 48,
            height: 48,
            decoration: BoxDecoration(
              color: wa ? ds.successBg : ds.primarySoft,
              borderRadius: BorderRadius.circular(DsRadius.card),
            ),
            child: Icon(_channelIcon(ch), color: wa ? ds.successInk : ds.primaryInk),
          ),
          const SizedBox(width: Gap.md),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: tx.titleMedium?.copyWith(color: ds.text, fontWeight: FontWeight.w600),
                ),
                Text(sub, style: tx.bodyMedium?.copyWith(color: ds.muted)),
              ],
            ),
          ),
          const SizedBox(width: Gap.sm),
          MkBadge(t.ofcCount(mkNum(context, s['orders'] ?? 0)), color: ds.successBg, onColor: ds.successInk),
        ],
      ),
    );
  }

  Widget _honest(AppLocalizations t) {
    final ds = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    return Container(
      key: const Key('ofc-honest'),
      padding: const EdgeInsets.all(Gap.lg),
      decoration: BoxDecoration(color: ds.cardHigh, borderRadius: BorderRadius.circular(DsRadius.card)),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.info_outline_rounded, color: ds.text),
          const SizedBox(width: Gap.md),
          Expanded(
            child: Text(t.ofcHonest, style: tx.bodyMedium?.copyWith(color: ds.text)),
          ),
        ],
      ),
    );
  }
}

// ------------------------------------------------------------ new code sheet
class _NewCodeSheet extends StatefulWidget {
  final OfferCodeSource src;
  final List<Map<String, dynamic>> posts;
  const _NewCodeSheet({required this.src, required this.posts});
  @override
  State<_NewCodeSheet> createState() => _NewCodeSheetState();
}

class _NewCodeSheetState extends State<_NewCodeSheet> {
  final _code = TextEditingController();
  final _amount = TextEditingController();
  final _min = TextEditingController();
  final _title = TextEditingController();
  String _kind = 'flat';
  String _channel = 'facebook';
  bool _once = true;
  DateTime? _until;
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _code.dispose();
    _amount.dispose();
    _min.dispose();
    _title.dispose();
    super.dispose();
  }

  Future<void> _pickDate() async {
    final now = DateTime.now();
    final d = await showDatePicker(
      context: context,
      initialDate: _until ?? now.add(const Duration(days: 7)),
      firstDate: DateTime(now.year, now.month, now.day),
      lastDate: now.add(const Duration(days: 365)),
    );
    if (d != null && mounted) setState(() => _until = d);
  }

  String _iso(DateTime d) =>
      '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

  Future<void> _save() async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final r = await widget.src.create({
        'code': _code.text.trim(),
        'kind': _kind,
        'amount': _amount.text.trim(),
        'min_order': _min.text.trim(),
        if (_until != null) 'expires_on': _iso(_until!),
        'once_per_customer': _once,
        'channel': _channel,
        if (_title.text.trim().isNotEmpty) 'post_title': _title.text.trim(),
      });
      if (mounted) Navigator.pop(context, r);
    } catch (e) {
      if (mounted) setState(() => _error = mkMessage(context, e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    final loc = MaterialLocalizations.of(context);
    return SingleChildScrollView(
      key: const Key('ofc-form'),
      padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(t.ofcNew, style: tx.titleLarge?.copyWith(color: ds.text)),
          const SizedBox(height: Gap.md),
          TextField(
            key: const Key('ofc-f-code'),
            controller: _code,
            textCapitalization: TextCapitalization.characters,
            maxLength: 12,
            buildCounter: localCounter,
            inputFormatters: [FilteringTextInputFormatter.allow(RegExp(r'[A-Za-z0-9-]'))],
            decoration: InputDecoration(labelText: t.ofcFormCode, hintText: 'SHEET50'),
          ),
          Wrap(
            spacing: Gap.sm,
            children: [
              DsChip(
                key: const Key('ofc-f-flat'),
                label: t.ofcFormFlat,
                selected: _kind == 'flat',
                onSelected: (_) => setState(() => _kind = 'flat'),
              ),
              DsChip(
                key: const Key('ofc-f-percent'),
                label: t.ofcFormPercent,
                selected: _kind == 'percent',
                onSelected: (_) => setState(() => _kind = 'percent'),
              ),
            ],
          ),
          const SizedBox(height: Gap.sm),
          TextField(
            key: const Key('ofc-f-amount'),
            controller: _amount,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: InputDecoration(labelText: t.ofcFormAmount, suffixText: _kind == 'percent' ? '%' : null),
          ),
          const SizedBox(height: Gap.sm),
          TextField(
            key: const Key('ofc-f-min'),
            controller: _min,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: InputDecoration(labelText: t.ofcFormMin),
          ),
          const SizedBox(height: Gap.sm),
          ListTile(
            key: const Key('ofc-f-until'),
            contentPadding: EdgeInsets.zero,
            minTileHeight: 48,
            leading: const Icon(Icons.event_rounded),
            title: Text(t.ofcFormUntil),
            subtitle: Text(_until == null ? t.ofcFormNoEnd : loc.formatMediumDate(_until!)),
            onTap: _pickDate,
          ),
          SwitchListTile(
            key: const Key('ofc-f-once'),
            contentPadding: EdgeInsets.zero,
            title: Text(t.ofcFormOnce),
            value: _once,
            onChanged: (v) => setState(() => _once = v),
          ),
          const SizedBox(height: Gap.xs),
          Text(t.ofcFormWhere, style: tx.titleSmall?.copyWith(color: ds.text)),
          const SizedBox(height: Gap.xs),
          Wrap(
            spacing: Gap.sm,
            runSpacing: Gap.xs,
            children: [
              for (final c in kOfcChannels)
                DsChip(
                  key: ValueKey('ofc-f-ch-$c'),
                  label: ofcChannelLabel(t, c),
                  selected: _channel == c,
                  onSelected: (_) => setState(() => _channel = c),
                ),
            ],
          ),
          const SizedBox(height: Gap.sm),
          TextField(
            key: const Key('ofc-f-title'),
            controller: _title,
            maxLength: 120,
            buildCounter: localCounter,
            decoration: InputDecoration(labelText: t.ofcFormPostTitle),
          ),
          if (_error != null) ...[
            Text(
              _error!,
              key: const Key('ofc-f-error'),
              style: tx.bodyMedium?.copyWith(color: ds.dangerInk),
            ),
            const SizedBox(height: Gap.sm),
          ],
          DsButton(
            key: const Key('ofc-f-save'),
            label: t.ofcSave,
            icon: Icons.check_rounded,
            expand: true,
            busy: _busy,
            onPressed: _save,
          ),
        ],
      ),
    );
  }
}

// ------------------------------------------------------------ add a post
class _AddPostSheet extends StatefulWidget {
  final OfferCodeSource src;
  final Map<String, dynamic> code;
  final List<Map<String, dynamic>> posts;
  const _AddPostSheet({required this.src, required this.code, required this.posts});
  @override
  State<_AddPostSheet> createState() => _AddPostSheetState();
}

class _AddPostSheetState extends State<_AddPostSheet> {
  final _title = TextEditingController();
  String _channel = 'whatsapp';
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _title.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final r = await widget.src.addPost((widget.code['id'] as num).toInt(), {
        'channel': _channel,
        if (_title.text.trim().isNotEmpty) 'post_title': _title.text.trim(),
      });
      if (mounted) Navigator.pop(context, r);
    } catch (e) {
      if (mounted) setState(() => _error = mkMessage(context, e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    final tx = Theme.of(context).textTheme;
    return SingleChildScrollView(
      key: const Key('ofc-post-form'),
      padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(t.ofcAddPost, style: tx.titleLarge?.copyWith(color: ds.text)),
          const SizedBox(height: Gap.xs),
          Text(t.ofcAddPostHow('${widget.code['code']}'), style: tx.bodyMedium?.copyWith(color: ds.muted)),
          const SizedBox(height: Gap.md),
          Wrap(
            spacing: Gap.sm,
            runSpacing: Gap.xs,
            children: [
              for (final c in kOfcChannels)
                DsChip(
                  key: ValueKey('ofc-p-ch-$c'),
                  label: ofcChannelLabel(t, c),
                  selected: _channel == c,
                  onSelected: (_) => setState(() => _channel = c),
                ),
            ],
          ),
          const SizedBox(height: Gap.sm),
          TextField(
            key: const Key('ofc-p-title'),
            controller: _title,
            maxLength: 120,
            buildCounter: localCounter,
            decoration: InputDecoration(labelText: t.ofcFormPostTitle),
          ),
          if (_error != null) ...[
            Text(
              _error!,
              key: const Key('ofc-p-error'),
              style: tx.bodyMedium?.copyWith(color: ds.dangerInk),
            ),
            const SizedBox(height: Gap.sm),
          ],
          DsButton(
            key: const Key('ofc-p-save'),
            label: t.ofcAddPost,
            icon: Icons.add_rounded,
            expand: true,
            busy: _busy,
            onPressed: _save,
          ),
        ],
      ),
    );
  }
}

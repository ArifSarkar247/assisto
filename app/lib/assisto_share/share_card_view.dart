// Assisto Share — ONE generic, server-driven card bubble for My Circle group
// messages (docs/share_contract.md v1). Nothing here is specific to a card
// kind: title, badge, lines, levels, chart, image, body text, decision,
// buttons and the edit form all come from the card JSON, so later Share
// changes need only a server change. The disclaimer is ALWAYS shown.
import 'dart:async';
import 'dart:math';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../billing/billing_format.dart' show billDate;
import '../config.dart';
import '../l10n/app_localizations.dart';
import '../messaging/chat_opener.dart';
import '../p3/assisto_card_view.dart' show p3When;
import '../screens/credits_screen.dart';
import '../state.dart';
import '../theme.dart';
import '../widgets/app_sheet.dart';
import '../widgets/notif_models.dart' show notifLocalizeDigits;
import 'share_api.dart';
import 'share_card.dart';
import 'share_chart.dart';
import 'share_edit_sheet.dart';

class ShareCardView extends StatefulWidget {
  /// The snapshot that rode in the E2E message.
  final ShareCard card;

  /// Tests inject a fake; null = the signed-in [AppState.api].
  final ShareApi? api;
  final VoidCallback? onLongPress;

  const ShareCardView({super.key, required this.card, this.api, this.onLongPress});

  /// Fresh cards fetched in this chat session (state url -> card JSON).
  static final Map<String, Map<String, dynamic>> _fresh = {};
  static final Set<String> _fetched = {};

  /// Bumped when a fresh card lands, so a second bubble of the same card
  /// (the pinned copy and the one in the history) shows it too.
  static final ValueNotifier<int> _bus = ValueNotifier(0);

  static void _store(String url, Map<String, dynamic> card) {
    if (url.isEmpty) return;
    _fresh[url] = card;
    _bus.value++;
  }

  /// Forget fetched states (chat opened again / pull-to-refresh), so every
  /// card asks the server once more for its current decision.
  static void refreshAll() {
    _fresh.clear();
    _fetched.clear();
  }

  /// v1.1: something new arrived in the open chat (a TP / SL reply, an edit
  /// or a delete): every card on screen asks the server once more, so its
  /// status changes without leaving the chat.
  static void refetchVisible() {
    _fetched.clear();
    _refetch.value++;
  }

  static final ValueNotifier<int> _refetch = ValueNotifier(0);

  /// Tests: replace the "Buy credits" screen and "open group" navigation.
  static Future<void> Function(BuildContext context)? debugOpenCredits;
  static Future<void> Function(BuildContext context, int groupId)? debugOpenGroup;
  static Future<bool> Function(Uri uri)? debugLaunch;

  /// Tests / mockups: draw a card picture without the network.
  static Widget Function(String url)? debugImage;

  @override
  State<ShareCardView> createState() => _ShareCardViewState();
}

class _ShareCardViewState extends State<ShareCardView> {
  late ShareCard _card = _initial();
  bool _busy = false; // one request in flight -> every button disabled
  String _note = ''; // honest inline error
  VoidCallback? _retry; // "Try again" for the last offline failure
  Map<String, dynamic>? _vip; // GET share/vip (vip_offer cards only)
  bool _vipLoading = false;

  ShareApi get _api =>
      widget.api ?? ShareApi(Provider.of<AppState>(context, listen: false).api);

  bool get _bn => Localizations.localeOf(context).languageCode == 'bn';

  ShareCard _initial() {
    final f = ShareCardView._fresh[widget.card.stateUrl];
    return f == null ? widget.card : ShareCard.fromJson(f, cardId: widget.card.id);
  }

  void _onBus() {
    final f = ShareCardView._fresh[widget.card.stateUrl];
    if (f != null && mounted && !identical(f, _card.raw)) {
      setState(() => _card = ShareCard.fromJson(f, cardId: widget.card.id));
    }
  }

  @override
  void dispose() {
    ShareCardView._bus.removeListener(_onBus);
    ShareCardView._refetch.removeListener(_fetchOnce);
    super.dispose();
  }

  /// One GET per state url, however many bubbles show the same card.
  void _fetchOnce() {
    final url = widget.card.stateUrl;
    if (url.isEmpty || ShareCardView._fetched.contains(url)) return;
    ShareCardView._fetched.add(url);
    WidgetsBinding.instance
      ..addPostFrameCallback((_) => _refresh())
      ..scheduleFrame(); // a refetch can come between frames
  }

  @override
  void initState() {
    super.initState();
    ShareCardView._bus.addListener(_onBus);
    ShareCardView._refetch.addListener(_fetchOnce);
    _fetchOnce();
    if (_wantsVip(widget.card)) {
      WidgetsBinding.instance.addPostFrameCallback((_) => _loadVip());
    }
  }

  @override
  void didUpdateWidget(ShareCardView old) {
    super.didUpdateWidget(old);
    if (old.card.stateUrl != widget.card.stateUrl || old.card.id != widget.card.id) {
      _card = _initial();
    }
  }

  bool _wantsVip(ShareCard c) =>
      c.kind == ShareKind.vip || c.actions.any((a) => a.type == ShareActionType.buy);

  Future<void> _refresh() async {
    final url = widget.card.stateUrl;
    if (url.isEmpty || !mounted) return;
    final r = await _api.state(url);
    if (!mounted) return;
    final c = r.card;
    if (r.ok && c != null) {
      setState(() => _card = ShareCard.fromJson(c, cardId: widget.card.id));
      ShareCardView._store(url, c);
    } else if (r.gone) {
      setState(() => _card = _card.withoutActions());
    } else if (r.offline) {
      ShareCardView._fetched.remove(url); // ask again next time it is shown
    }
  }

  Future<void> _loadVip() async {
    if (_vipLoading || !mounted) return;
    _vipLoading = true;
    final r = await _api.vip();
    _vipLoading = false;
    if (!mounted) return;
    if (r.ok) setState(() => _vip = r.body);
  }

  void _apply(Map<String, dynamic>? card) {
    if (card == null) return;
    _card = ShareCard.fromJson(card, cardId: widget.card.id);
    final url = widget.card.stateUrl;
    WidgetsBinding.instance
        .addPostFrameCallback((_) => ShareCardView._store(url, card));
  }

  void _snack(String text) {
    if (text.isEmpty || !mounted) return;
    ScaffoldMessenger.maybeOf(context)
      ?..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(text)));
  }

  /// The server's message for [r], else ours for its status.
  String _errorText(AppLocalizations t, ShareResult r) {
    final m = r.message(_bn);
    if (m.isNotEmpty) return m;
    if (r.forbidden) return t.shareNotAdmin;
    if (r.alreadyDecided) return t.shareAlreadyDecided;
    return t.shareErrGeneric;
  }

  /// Common handling of an act / buy answer. True when it succeeded.
  bool _handle(ShareResult r, VoidCallback retry) {
    final t = AppLocalizations.of(context);
    if (r.offline) {
      setState(() {
        _note = t.shareErrOffline;
        _retry = retry;
      });
      return false;
    }
    setState(() {
      _note = '';
      _retry = null;
      if (r.ok || r.alreadyDecided) _apply(r.card);
      if (r.gone) _card = _card.withoutActions();
    });
    if (!r.ok) _snack(_errorText(t, r));
    return r.ok;
  }

  Future<bool> _confirm(String text) async {
    if (text.isEmpty) return true;
    final t = AppLocalizations.of(context);
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(t.shareConfirmTitle),
        content: Text(text),
        actions: [
          TextButton(
              key: const ValueKey('share-confirm-no'),
              onPressed: () => Navigator.pop(ctx, false),
              child: Text(t.shareCancel)),
          FilledButton(
              key: const ValueKey('share-confirm-yes'),
              onPressed: () => Navigator.pop(ctx, true),
              child: Text(t.shareConfirmYes)),
        ],
      ),
    );
    return ok == true;
  }

  Future<void> _run(ShareAction a) async {
    if (_busy || a.disabled) return; // double tap / greyed
    switch (a.type) {
      case ShareActionType.post:
        if (!await _confirm(a.confirm(_bn)) || !mounted) return;
        await _post(a.id, const {});
      case ShareActionType.editSheet:
        await _edit();
      case ShareActionType.buy:
        await _buy(a);
      case ShareActionType.link:
        await _link(a.url);
    }
  }

  Future<void> _post(String action, Map<String, dynamic> values) async {
    if (_busy) return;
    setState(() => _busy = true);
    final r = await _api.post(_card.actPath, {'action': action, 'values': values});
    if (!mounted) return;
    setState(() => _busy = false);
    _handle(r, () => _post(action, values));
  }

  Future<void> _edit() async {
    final form = _card.form;
    if (form == null) {
      _snack(AppLocalizations.of(context).shareErrGeneric);
      return;
    }
    setState(() => _busy = true);
    final r = await showShareEditSheet(context,
        form: form,
        send: (id, values) =>
            _api.post(_card.actPath, {'action': id, 'values': values}));
    if (!mounted) return;
    setState(() => _busy = false);
    if (r != null) _handle(r, _edit);
  }

  static final Random _rng = Random.secure();
  static String _newIdem() =>
      List.generate(16, (_) => _rng.nextInt(256).toRadixString(16).padLeft(2, '0')).join();

  Future<void> _buy(ShareAction a, {String? idem}) async {
    final t = AppLocalizations.of(context);
    final buy = a.buy.isNotEmpty ? a.buy : _vipBuy;
    final endpoint = '${buy['endpoint'] ?? ''}';
    if (endpoint.isEmpty) {
      _snack(t.shareVipPriceNotSet);
      return;
    }
    if (idem == null) {
      final c = sharePick(buy, 'confirm', _bn);
      if (!await _confirm(c.isNotEmpty ? c : a.confirm(_bn)) || !mounted) return;
    }
    final key = idem ?? _newIdem(); // one per tap; a retry re-sends the same
    setState(() => _busy = true);
    final r = await _api.post(endpoint, {'product': '${buy['product'] ?? ''}', 'idem': key});
    if (!mounted) return;
    setState(() => _busy = false);
    if (r.outOfCredits) {
      setState(() {
        _note = '';
        _retry = null;
      });
      _snack(_errorText(t, r));
      final open = ShareCardView.debugOpenCredits;
      if (open != null) {
        await open(context);
      } else {
        await Navigator.of(context).push(MaterialPageRoute(
            builder: (_) => const CreditsScreen(jumpToPacks: true)));
      }
      return;
    }
    if (!_handle(r, () => _buy(a, idem: key))) return;
    final vip = r.body['vip'];
    if (vip is Map) setState(() => _vip = vip.map((k, v) => MapEntry('$k', v)));
    ShareCardView._fetched.remove(widget.card.stateUrl);
    unawaited(_refresh());
    if (mounted) await _bought();
  }

  Future<void> _bought() async {
    final t = AppLocalizations.of(context);
    final status = '${_vip?['status_text'] ?? ''}';
    final gid = _vip?['vip_group_id'];
    final groupId = gid is num ? gid.toInt() : int.tryParse('$gid');
    final open = await showAppSheet<bool>(
      context: context,
      showDragHandle: true,
      useSafeArea: true,
      builder: (ctx) => Padding(
        padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Icon(Icons.workspace_premium_rounded, size: 40, color: Brand.purple),
            const SizedBox(height: Gap.sm),
            Text(t.shareVipDoneTitle,
                textAlign: TextAlign.center,
                style: Theme.of(ctx).textTheme.titleLarge),
            if (status.isNotEmpty) ...[
              const SizedBox(height: Gap.xs),
              Text(status, textAlign: TextAlign.center),
            ],
            const SizedBox(height: Gap.lg),
            if (groupId != null)
              FilledButton(
                key: const ValueKey('share-vip-open-group'),
                onPressed: () => Navigator.pop(ctx, true),
                child: Text(t.shareVipOpenGroup, textAlign: TextAlign.center),
              ),
            TextButton(
                onPressed: () => Navigator.pop(ctx, false), child: Text(t.shareClose)),
          ],
        ),
      ),
    );
    if (open != true || groupId == null || !mounted) return;
    final dbg = ShareCardView.debugOpenGroup;
    if (dbg != null) return dbg(context, groupId);
    final app = Provider.of<AppState>(context, listen: false);
    await ChatOpener.open(Navigator.of(context), app.api, 'group', groupId);
  }

  Future<void> _link(String url) async {
    final u = Uri.tryParse(url);
    if (u == null || (u.scheme != 'https' && u.scheme != 'assisto')) return;
    final launch = ShareCardView.debugLaunch;
    final ok = launch != null
        ? await launch(u)
        : await launchUrl(u, mode: LaunchMode.externalApplication).catchError((_) => false);
    if (!ok && mounted) _snack(AppLocalizations.of(context).shareErrGeneric);
  }

  Map<String, dynamic> get _vipBuy {
    final b = _vip?['buy'];
    return b is Map ? b.map((k, v) => MapEntry('$k', v)) : const {};
  }

  /// "Price not set yet": the server says it cannot be bought and there is
  /// no credit price (contract section 6).
  bool get _priceNotSet {
    final v = _vip;
    if (v == null) return false;
    final p = v['price'];
    final credits = p is Map ? p['credits'] : null;
    return v['can_buy'] == false && (credits == null || (credits is num && credits <= 0));
  }

  // ------------------------------------------------------------------ build

  @override
  Widget build(BuildContext context) {
    final card = _card;
    if (card.hidden) return const SizedBox.shrink();
    final t = AppLocalizations.of(context);
    if (card.isEmptyGeneric) return _plain(context, t, card);
    final scheme = Theme.of(context).colorScheme;
    final width = MediaQuery.sizeOf(context).width;
    final bn = _bn;
    final decided = card.decided;
    final actions = [
      for (final a in card.knownActions)
        // a decided card never offers review buttons again (buy / link stay)
        if (decided == null || a.type == ShareActionType.buy || a.type == ShareActionType.link)
          a,
    ];
    final newer = card.v > 1 || card.actions.any((a) => !a.known);
    return Align(
      alignment: Alignment.centerLeft,
      child: GestureDetector(
        onLongPress: widget.onLongPress,
        child: Container(
          key: ValueKey('share-card-${card.id ?? card.kind}'),
          constraints: BoxConstraints(maxWidth: min(width * 0.9, 520)),
          margin: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xs),
          decoration: BoxDecoration(
            color: scheme.surfaceContainerHigh,
            borderRadius: BorderRadius.circular(Radii.md),
            border: Border.all(color: scheme.outlineVariant),
          ),
          clipBehavior: Clip.antiAlias,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                height: 3,
                decoration: BoxDecoration(
                  gradient: _toneOf(card.badgeTone) == null ? Brand.gradient : null,
                  color: _toneOf(card.badgeTone),
                ),
              ),
              Padding(
                padding: const EdgeInsets.fromLTRB(Gap.md, Gap.sm, Gap.md, Gap.md),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    _header(context, t, card),
                    if (card.title.isNotEmpty) ...[
                      const SizedBox(height: Gap.sm),
                      Text(card.title,
                          key: const ValueKey('share-card-title'),
                          style: _ts(context, fontWeight: FontWeight.w700, fontSize: 16)),
                    ],
                    if (card.subtitle.isNotEmpty)
                      Text(card.subtitle,
                          style: _ts(context, color: scheme.onSurfaceVariant, fontSize: 12.5)),
                    if (card.image != null) ...[
                      const SizedBox(height: Gap.sm),
                      _ShareNetImage(image: card.image!, failed: t.shareImageFailed),
                    ],
                    if (card.levels != null) ...[
                      const SizedBox(height: Gap.sm),
                      _levels(context, t, card.levels!),
                    ],
                    if (card.score != null) ...[
                      const SizedBox(height: Gap.sm),
                      _score(context, t, card.score!),
                    ],
                    if (card.chart != null) ...[
                      const SizedBox(height: Gap.sm),
                      _chart(context, t, card),
                    ],
                    for (final l in card.lines)
                      if (!_drawnNatively(card, l)) ...[
                      const SizedBox(height: Gap.xs),
                      _line(context, l),
                    ],
                    if (card.text.isNotEmpty) ...[
                      const SizedBox(height: Gap.sm),
                      Text(card.text, key: const ValueKey('share-card-text')),
                    ],
                    if (_wantsVip(card)) _vipStatus(context, t),
                    if (decided != null) ...[
                      const SizedBox(height: Gap.sm),
                      _decided(context, t, decided),
                    ],
                    if (card.statusText.isNotEmpty) ...[
                      const SizedBox(height: Gap.xs),
                      Text(card.statusText,
                          style: _ts(context, color: scheme.onSurfaceVariant, fontSize: 12.5)),
                    ],
                    if (_note.isNotEmpty) ...[
                      const SizedBox(height: Gap.sm),
                      _noteRow(context, t),
                    ],
                    if (actions.isNotEmpty) ...[
                      const SizedBox(height: Gap.md),
                      Wrap(
                        spacing: Gap.sm,
                        runSpacing: Gap.sm,
                        children: [for (final a in actions) _button(context, t, a, bn)],
                      ),
                    ],
                    if (newer) ...[
                      const SizedBox(height: Gap.sm),
                      Text(t.shareUpdateHint,
                          style: _ts(context, color: scheme.onSurfaceVariant, fontSize: 12)),
                    ],
                    const SizedBox(height: Gap.md),
                    _disclaimer(context, t, card),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  /// Plain text card: nothing in the JSON this build can lay out.
  Widget _plain(BuildContext context, AppLocalizations t, ShareCard card) {
    final scheme = Theme.of(context).colorScheme;
    return Align(
      alignment: Alignment.centerLeft,
      child: GestureDetector(
        onLongPress: widget.onLongPress,
        child: Container(
          key: const ValueKey('share-card-plain'),
          constraints: BoxConstraints(maxWidth: MediaQuery.sizeOf(context).width * 0.86),
          margin: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xs),
          padding: const EdgeInsets.all(Gap.md),
          decoration: BoxDecoration(
            color: scheme.surfaceContainerHigh,
            borderRadius: BorderRadius.circular(Radii.md),
            border: Border.all(color: scheme.outlineVariant),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              _header(context, t, card),
              const SizedBox(height: Gap.sm),
              Text(card.fallbackText.isNotEmpty ? card.fallbackText : t.shareUpdateHint),
              const SizedBox(height: Gap.md),
              _disclaimer(context, t, card),
            ],
          ),
        ),
      ),
    );
  }

  /// Success green readable on both the light and the dark card.
  Color _good(BuildContext context) => Theme.of(context).brightness == Brightness.dark
      ? Color.lerp(Brand.success, Colors.white, 0.35)!
      : Brand.successFill;

  Color? _toneOf(String tone) => switch (tone) {
        'vip' => Brand.purple,
        'public' => Brand.blue,
        'admin' => Brand.warning,
        'good' => Brand.success,
        'bad' => Brand.danger,
        'info' => Brand.info,
        'warn' => Brand.warning,
        _ => null,
      };

  Widget _header(BuildContext context, AppLocalizations t, ShareCard card) {
    final scheme = Theme.of(context).colorScheme;
    final tone = _toneOf(card.badgeTone) ?? scheme.primary;
    return Row(children: [
      Container(
        width: 24,
        height: 24,
        decoration: const BoxDecoration(shape: BoxShape.circle, gradient: Brand.gradient),
        child: const Icon(Icons.show_chart_rounded, size: 15, color: Colors.white),
      ),
      const SizedBox(width: Gap.sm),
      Expanded(
        child: Text(t.shareBotName,
            style: _ts(context, 
                fontWeight: FontWeight.w700, fontSize: 13, color: scheme.onSurface)),
      ),
      if (card.badge.isNotEmpty)
        ConstrainedBox(
          constraints: BoxConstraints(maxWidth: MediaQuery.sizeOf(context).width * 0.4),
          child: Container(
            key: const ValueKey('share-card-badge'),
            padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: 2),
            decoration: BoxDecoration(
              color: tone.withValues(alpha: 0.16),
              borderRadius: BorderRadius.circular(Radii.pill),
              border: Border.all(color: tone.withValues(alpha: 0.6)),
            ),
            child: Text(card.badge,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: _ts(context, 
                    fontSize: 11.5, fontWeight: FontWeight.w700, color: scheme.onSurface)),
          ),
        ),
    ]);
  }

  String _num(double v, String currency) =>
      notifLocalizeDigits(context, '$currency${shareValueText(v)}');

  Widget _levels(BuildContext context, AppLocalizations t, ShareLevels l) {
    final scheme = Theme.of(context).colorScheme;
    Widget tile(String key, String label, String value, Color tone, {bool hit = false}) =>
        Semantics(
          label: hit ? '$label, $value, ${t.shareTargetHit}' : null,
          excludeSemantics: hit,
          child: Container(
            key: ValueKey(key),
            constraints: const BoxConstraints(minWidth: 88),
            padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xs),
            decoration: BoxDecoration(
              color: tone.withValues(alpha: hit ? 0.20 : 0.10),
              borderRadius: BorderRadius.circular(Radii.sm),
              border: Border(left: BorderSide(color: tone, width: 3)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Row(mainAxisSize: MainAxisSize.min, children: [
                  Flexible(
                      child: Text(label,
                          style: _ts(context, fontSize: 11.5, color: scheme.onSurfaceVariant))),
                  if (hit) ...[
                    const SizedBox(width: Gap.xs),
                    Icon(Icons.check_circle_rounded, size: 14, color: _good(context)),
                  ],
                ]),
                Text(value, style: _ts(context, fontWeight: FontWeight.w700, fontSize: 15)),
              ],
            ),
          ),
        );
    String money(double? v) => v == null ? '-' : _num(v, l.currency);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      mainAxisSize: MainAxisSize.min,
      children: [
        if (l.side == 'buy' || l.side == 'sell')
          Padding(
            padding: const EdgeInsets.only(bottom: Gap.xs),
            child: Text(l.side == 'sell' ? t.shareSideSell : t.shareSideBuy,
                style: _ts(context, 
                    fontWeight: FontWeight.w700,
                    color: l.side == 'sell' ? scheme.error : _good(context))),
          ),
        Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
          // v1.1: the buy zone replaces the single entry when both ends came
          if (l.hasZone)
            tile('share-level-zone', t.shareBuyZone,
                '${money(l.zoneLow)}\u2013${notifLocalizeDigits(context, shareValueText(l.zoneHigh!))}',
                Brand.blue)
          else
            tile('share-level-entry', t.shareEntry, money(l.entry), Brand.blue),
          tile('share-level-stop', t.shareStopLoss, money(l.stop), Brand.danger),
          // v1.1: every target (T1, T2 ...), ticked once reached
          if (l.targets.isNotEmpty)
            for (var i = 0; i < l.targets.length; i++)
              tile('share-level-target-${i + 1}',
                  t.shareTargetN(notifLocalizeDigits(context, '${i + 1}')),
                  money(l.targets[i].value), Brand.success,
                  hit: l.targets[i].hit)
          else
            tile('share-level-target', t.shareTarget, money(l.target), Brand.success),
        ]),
      ],
    );
  }

  /// v1.1: the signal score as a small meter (0-100).
  Widget _score(BuildContext context, AppLocalizations t, double score) {
    final scheme = Theme.of(context).colorScheme;
    final v = score.round();
    final text = notifLocalizeDigits(context, t.shareScoreOf('$v'));
    return Semantics(
      label: '${t.shareScore} $text',
      excludeSemantics: true,
      child: Column(
        key: const ValueKey('share-card-score'),
        crossAxisAlignment: CrossAxisAlignment.stretch,
        mainAxisSize: MainAxisSize.min,
        children: [
          Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
            Flexible(
                child: Text(t.shareScore,
                    style: _ts(context, fontSize: 12.5, color: scheme.onSurfaceVariant))),
            const SizedBox(width: Gap.sm),
            Flexible(
                child: Text(text,
                    textAlign: TextAlign.end,
                    style: _ts(context, fontWeight: FontWeight.w700, fontSize: 13))),
          ]),
          const SizedBox(height: Gap.xs),
          ClipRRect(
            borderRadius: BorderRadius.circular(Radii.pill),
            child: LinearProgressIndicator(
              value: v / 100,
              minHeight: 6,
              backgroundColor: scheme.surfaceContainerHighest,
              color: scheme.primary,
            ),
          ),
        ],
      ),
    );
  }

  /// v1.1: a line the server marked with a role this build draws natively.
  bool _drawnNatively(ShareCard card, ShareLine l) => switch (l.role) {
        'zone' => card.levels?.hasZone ?? false,
        'targets' => card.levels?.targets.isNotEmpty ?? false,
        'score' => card.score != null,
        _ => false,
      };

  Widget _chart(BuildContext context, AppLocalizations t, ShareCard card) {
    final c = card.chart!;
    if (c.points.length >= 2) {
      return ShareSparkline(
        key: const ValueKey('share-card-chart'),
        points: c.points,
        line: Theme.of(context).colorScheme.primary,
        semanticLabel: t.shareChartLabel,
        entry: c.entry,
        stop: c.stop,
        target: c.target,
      );
    }
    return _ShareNetImage(
        image: ShareImage(c.imageUrl, null, null), failed: t.shareImageFailed);
  }

  Widget _line(BuildContext context, ShareLine l) {
    final scheme = Theme.of(context).colorScheme;
    final (Color? color, FontWeight? weight) = switch (l.style) {
      'muted' => (scheme.onSurfaceVariant, null),
      'good' => (_good(context), FontWeight.w600),
      'bad' => (scheme.error, FontWeight.w600),
      'bold' => (null, FontWeight.w700),
      _ => (null, null),
    };
    return Text(l.text, style: _ts(context, color: color, fontWeight: weight));
  }

  Widget _vipStatus(BuildContext context, AppLocalizations t) {
    final v = _vip;
    if (v == null) return const SizedBox.shrink();
    final scheme = Theme.of(context).colorScheme;
    final server = '${v['status_text'] ?? ''}'.trim();
    String text;
    if (server.isNotEmpty) {
      text = server;
    } else {
      final exp = DateTime.tryParse('${v['expires_at'] ?? ''}');
      final date = exp == null
          ? ''
          : notifLocalizeDigits(context, billDate(context, exp));
      text = v['active'] == true
          ? (date.isEmpty ? t.shareVipActive : t.shareVipActiveUntil(date))
          : (date.isEmpty ? t.shareVipNotActive : t.shareVipEnded(date));
    }
    final p = v['price'];
    final price = p is Map
        ? sharePick(p.map((a, b) => MapEntry('$a', b)), 'text', _bn)
        : '';
    return Padding(
      padding: const EdgeInsets.only(top: Gap.sm),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Icon(
                v['active'] == true
                    ? Icons.workspace_premium_rounded
                    : Icons.workspace_premium_outlined,
                size: 18,
                color: v['active'] == true ? Brand.purple : scheme.onSurfaceVariant),
            const SizedBox(width: Gap.xs),
            Expanded(
                child: Text(text,
                    key: const ValueKey('share-vip-status'),
                    style: _ts(context, fontWeight: FontWeight.w600))),
          ]),
          if (_priceNotSet)
            Padding(
              padding: const EdgeInsets.only(top: Gap.xs),
              child: Text(t.shareVipPriceNotSet,
                  key: const ValueKey('share-vip-price-not-set'),
                  style: _ts(context, color: scheme.onSurfaceVariant)),
            )
          else if (price.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(top: Gap.xs),
              child: Text(price,
                  key: const ValueKey('share-vip-price'),
                  style: _ts(context, color: scheme.onSurfaceVariant)),
            ),
        ],
      ),
    );
  }

  Widget _decided(BuildContext context, AppLocalizations t, ShareDecided d) {
    final scheme = Theme.of(context).colorScheme;
    final rejected = d.decision == 'reject';
    String text = d.text;
    if (text.isEmpty) {
      final who = d.byName.isEmpty ? t.shareAnAdmin : d.byName;
      final when = d.at == null ? '' : notifLocalizeDigits(context, p3When(context, d.at!));
      text = switch (d.decision) {
        'approve' => t.shareDecidedApprove(who, when),
        'reject' => t.shareDecidedReject(who, when),
        'edit_approve' => t.shareDecidedEdit(who, when),
        _ => t.shareDecidedOther(who, when),
      };
    }
    final tone = rejected ? scheme.error : _good(context);
    return Container(
      key: const ValueKey('share-card-decided'),
      padding: const EdgeInsets.all(Gap.sm),
      decoration: BoxDecoration(
        color: tone.withValues(alpha: 0.10),
        borderRadius: BorderRadius.circular(Radii.sm),
      ),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(rejected ? Icons.cancel_rounded : Icons.check_circle_rounded,
            size: 18, color: tone),
        const SizedBox(width: Gap.xs),
        Expanded(child: Text(text, style: _ts(context, fontWeight: FontWeight.w600))),
      ]),
    );
  }

  Widget _noteRow(BuildContext context, AppLocalizations t) {
    final scheme = Theme.of(context).colorScheme;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      mainAxisSize: MainAxisSize.min,
      children: [
        Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(Icons.wifi_off_rounded, size: 18, color: scheme.error),
          const SizedBox(width: Gap.xs),
          Expanded(
              child: Text(_note,
                  key: const ValueKey('share-card-note'),
                  style: _ts(context, color: scheme.error))),
        ]),
        if (_retry != null)
          TextButton.icon(
            key: const ValueKey('share-card-retry'),
            onPressed: _busy
                ? null
                : () {
                    final r = _retry;
                    setState(() {
                      _note = '';
                      _retry = null;
                    });
                    r?.call();
                  },
            icon: const Icon(Icons.refresh_rounded),
            label: Text(t.shareTryAgain),
          ),
      ],
    );
  }

  Widget _button(BuildContext context, AppLocalizations t, ShareAction a, bool bn) {
    var label = a.label(bn);
    final buyBlocked = a.type == ShareActionType.buy && _priceNotSet;
    if (buyBlocked) label = t.shareVipPriceNotSet;
    if (label.isEmpty) {
      label = switch (a.id) {
        'approve' => t.shareActApprove,
        'reject' => t.shareActReject,
        'edit' => t.shareActEdit,
        _ => a.type == ShareActionType.buy ? t.shareActBuy : t.shareActOpen,
      };
    }
    final enabled = !_busy && !a.disabled && !buyBlocked;
    final onPressed = enabled ? () => _run(a) : null;
    final child = Text(label, textAlign: TextAlign.center);
    final key = ValueKey('share-act-${a.id}');
    return switch (a.style) {
      'primary' => FilledButton(key: key, onPressed: onPressed, child: child),
      'danger' => OutlinedButton(
          key: key,
          onPressed: onPressed,
          style: OutlinedButton.styleFrom(
              foregroundColor: Theme.of(context).colorScheme.error,
              side: BorderSide(color: Theme.of(context).colorScheme.error)),
          child: child),
      _ => OutlinedButton(key: key, onPressed: onPressed, child: child),
    };
  }

  Widget _disclaimer(BuildContext context, AppLocalizations t, ShareCard card) {
    final scheme = Theme.of(context).colorScheme;
    return Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Icon(Icons.info_outline_rounded, size: 14, color: scheme.onSurfaceVariant),
      const SizedBox(width: Gap.xs),
      Expanded(
        child: Text(
          card.disclaimer.isNotEmpty ? card.disclaimer : t.shareDisclaimerDefault,
          key: const ValueKey('share-card-disclaimer'),
          style: _ts(context, fontSize: 11.5, color: scheme.onSurfaceVariant),
        ),
      ),
    ]);
  }
}

/// A server image (card picture / chart image), fetched with the app token
/// when it is our own server's url. Honest placeholder when it cannot load.
class _ShareNetImage extends StatelessWidget {
  final ShareImage image;
  final String failed;
  const _ShareNetImage({required this.image, required this.failed});

  static Uri? resolve(String url) {
    final u = Uri.tryParse(url.trim());
    if (u == null) return null;
    if (u.hasScheme) return u.scheme == 'https' || u.scheme == 'http' ? u : null;
    return Uri.parse(AppConfig.apiBase).resolveUri(u);
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final u = resolve(image.url);
    final own = u != null && u.host == Uri.parse(AppConfig.apiBase).host;
    final token = AppConfig.authToken;
    final aspect = (image.aspect ?? 4 / 3).clamp(0.5, 2.5);
    Widget fail() => Container(
          color: scheme.surfaceContainerHighest,
          alignment: Alignment.center,
          padding: const EdgeInsets.all(Gap.sm),
          child: Row(mainAxisSize: MainAxisSize.min, children: [
            Icon(Icons.broken_image_outlined, color: scheme.onSurfaceVariant),
            const SizedBox(width: Gap.xs),
            Flexible(
                child: Text(failed, style: _ts(context, color: scheme.onSurfaceVariant))),
          ]),
        );
    return ClipRRect(
      borderRadius: BorderRadius.circular(Radii.sm),
      child: AspectRatio(
        aspectRatio: aspect.toDouble(),
        child: ShareCardView.debugImage != null
            ? ShareCardView.debugImage!(image.url)
            : u == null
            ? fail()
            : Image.network(
                u.toString(),
                key: const ValueKey('share-card-image'),
                fit: BoxFit.cover,
                headers: own && token != null ? {'Authorization': 'Token $token'} : null,
                loadingBuilder: (_, child, p) => p == null
                    ? child
                    : Container(color: scheme.surfaceContainerHighest),
                errorBuilder: (_, __, ___) => fail(),
              ),
      ),
    );
  }
}

/// Text style from the theme's body text (design-system rule: no raw text
/// styles), with only the given overrides.
TextStyle _ts(BuildContext context, {double? fontSize, FontWeight? fontWeight, Color? color}) =>
    Theme.of(context).textTheme.bodyMedium!
        .copyWith(fontSize: fontSize, fontWeight: fontWeight, color: color);

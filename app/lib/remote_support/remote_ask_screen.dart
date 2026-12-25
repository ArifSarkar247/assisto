import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api.dart';
import '../ds/ds.dart' show DsTokens;
import '../l10n/app_localizations.dart';
import '../screens/circle_call_screen.dart';
import '../state.dart';
import '../theme.dart';
import '../widgets/notif_models.dart' show notifLocalizeDigits;
import 'remote_support_api.dart';
import 'screen_guard.dart';

/// remote support — 04_remote_ask (owner yes 24 Dec): the page of the
/// person who GETS help (e.g. Mum). Clear can / cannot list from the server
/// (see your screen, draw arrows, talk — CANNOT tap anything), the green
/// "bKash, Nagad, bank or password screens are covered automatically" line,
/// the one-time 6-digit code, No / Yes, show. Her "Yes, show" is ALWAYS the
/// step that starts sharing (server-enforced); then Android's own screen
/// recording dialog asks, and the screen travels on a 1:1 Circle video call
/// she places to the helper (CircleCallScreen with remoteSupportId).
class RemoteAskScreen extends StatefulWidget {
  const RemoteAskScreen({
    super.key,
    this.sessionId,
    this.makeCode = false,
    this.api,
    this.source,
    this.initial,
    this.onShare,
  });

  /// The session to answer (an offer from her Circle, or her own ask).
  final int? sessionId;

  /// true: make a one-time code first (someone helps over the phone).
  final bool makeCode;

  /// Tests / gallery seams.
  final RemoteSupportApi? api;
  final ForegroundSource? source;
  final Map<String, dynamic>? initial;

  /// Tests: what "Yes, show" opens after the server said live (default: the
  /// 1:1 video call that carries the screen).
  final void Function(BuildContext context, Map<String, dynamic> live)? onShare;

  @override
  State<RemoteAskScreen> createState() => _RemoteAskScreenState();

  /// Sessions whose page is on screen right now (the live-event watcher
  /// never opens a second page for the same session).
  static final Set<int> showing = {};
}

class _RemoteAskScreenState extends State<RemoteAskScreen> {
  Map<String, dynamic>? _s;
  bool _loading = true;
  bool _failed = false;
  bool _busy = false;
  String? _error;
  bool? _usageAccess;
  Timer? _poll;
  AppLifecycleListener? _life;

  late final RemoteSupportApi _api =
      widget.api ?? RemoteSupportApi(context.read<AppState>().api);
  late final ForegroundSource _source =
      widget.source ?? const NativeForegroundSource();
  AppLocalizations get _t => AppLocalizations.of(context);

  int? get _id => (_s?['session_id'] as num?)?.toInt() ?? widget.sessionId;

  @override
  void initState() {
    super.initState();
    if (widget.initial != null) {
      _s = widget.initial;
      _loading = false;
    }
    _life = AppLifecycleListener(onResume: _checkAccess);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      _checkAccess();
      if (widget.initial == null) _load();
      _poll = Timer.periodic(const Duration(seconds: 3), (_) => _refresh());
    });
  }

  @override
  void dispose() {
    final id = _id;
    if (id != null) RemoteAskScreen.showing.remove(id);
    _poll?.cancel();
    _life?.dispose();
    super.dispose();
  }

  Future<void> _checkAccess() async {
    final ok = await _source.hasAccess();
    if (mounted) setState(() => _usageAccess = ok);
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _failed = false;
    });
    try {
      final s = widget.makeCode && widget.sessionId == null && _s == null
          ? await _api.makeCode()
          : await _api.get(_id!);
      if (!mounted) return;
      setState(() {
        _s = s;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _failed = true;
        _error = e is ApiException ? e.message : null;
      });
    }
  }

  Future<void> _refresh() async {
    final id = _id;
    final st = '${_s?['state'] ?? ''}';
    if (id == null || _busy || !(st == 'asking' || st == 'consent')) return;
    try {
      final s = await _api.get(id);
      if (mounted) setState(() => _s = s);
    } catch (_) {
      // best-effort: the next tick tries again
    }
  }

  Future<void> _no() async {
    final id = _id;
    if (id != null) {
      try {
        await _api.decline(id);
      } catch (_) {
        // best-effort: closing the page is the answer
      }
    }
    if (mounted) Navigator.of(context).maybePop();
  }

  Future<void> _yes() async {
    final id = _id;
    if (id == null || _busy) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final live = await _api.accept(id);
      if (!mounted) return;
      setState(() => _s = live);
      if ('${live['state']}' != 'live') {
        setState(() => _busy = false);
        return;
      }
      final open = widget.onShare ?? _openCall;
      open(context, live);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _busy = false;
        _error = e is ApiException ? e.message : _t.rsTryAgain;
      });
    }
  }

  /// The 1:1 Circle VIDEO call to the helper that carries her screen.
  void _openCall(BuildContext context, Map<String, dynamic> live) {
    final other = (live['other'] as Map?)?.cast<String, dynamic>() ?? const {};
    final memberId = (other['member_id'] as num?)?.toInt();
    if (memberId == null) {
      setState(() {
        _busy = false;
        _error = _t.rsNeedCircle('${other['name'] ?? ''}');
      });
      return;
    }
    Navigator.of(context).pushReplacement(
      MaterialPageRoute(
        builder: (_) => CircleCallScreen(
          member: {'id': memberId, 'name': '${other['name'] ?? ''}'},
          kind: 'video',
          outgoing: true,
          origin: 'remote_support',
          remoteSupportId: (live['session_id'] as num?)?.toInt(),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final id = _id;
    if (id != null) RemoteAskScreen.showing.add(id);
    final t = _t;
    return Scaffold(
      appBar: AppBar(title: Text(t.rsAskTitle)),
      body: SafeArea(child: _body(t)),
    );
  }

  Widget _body(AppLocalizations t) {
    if (_loading) {
      return const Center(child: CircularProgressIndicator());
    }
    final s = _s;
    if (_failed || s == null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(Gap.xl),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                _error ?? t.rsLoadFailed,
                textAlign: TextAlign.center,
                style: AType.bodyLarge,
              ),
              const SizedBox(height: Gap.lg),
              FilledButton(onPressed: _load, child: Text(t.rsTryAgain)),
            ],
          ),
        ),
      );
    }
    final state = '${s['state'] ?? ''}';
    final consent =
        (s['consent'] as Map?)?.cast<String, dynamic>() ??
        const <String, dynamic>{};
    final other = (s['other'] as Map?)?.cast<String, dynamic>() ?? const {};
    final name = '${other['name'] ?? ''}'.trim();
    final rel = '${other['relation'] ?? ''}'.trim();
    final who = name.isEmpty ? '' : (rel.isEmpty ? name : '$name ($rel)');
    final mine = '${s['my_step'] ?? ''}' == 'accept';
    final closed = state == 'closed';
    final scheme = Theme.of(context).colorScheme;
    final hasCode = '${consent['code'] ?? ''}'.isNotEmpty;
    final codeFirst = hasCode && name.isEmpty;
    List<Widget> codeBlock() => [
      if (!codeFirst) const SizedBox(height: Gap.lg),
      Text(
        '${consent['code_hint'] ?? ''}',
        style: AType.bodyLarge.copyWith(color: scheme.onSurfaceVariant),
      ),
      const SizedBox(height: Gap.xs),
      SelectableText(
        notifLocalizeDigits(context, '${consent['code']}'),
        key: const Key('rs-code'),
        style: AType.displaySmall.copyWith(
          fontWeight: FontWeight.w800,
          letterSpacing: 2,
        ),
      ),
    ];
    return Column(
      children: [
        Expanded(
          child: ListView(
            padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.lg),
            children: [
              // code path, nobody joined yet: the code is what she needs
              // first (read it out on the phone call)
              if (codeFirst) ...[
                ...codeBlock(),
                const SizedBox(height: Gap.lg),
              ],
              Card(
                key: const Key('rs-ask-card'),
                margin: EdgeInsets.zero,
                child: Padding(
                  padding: const EdgeInsets.all(Gap.lg),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          CircleAvatar(
                            radius: 26,
                            backgroundColor: scheme.primaryContainer,
                            child: Text(
                              name.isEmpty ? '?' : name.characters.first,
                              style: AType.titleLarge.copyWith(
                                color: scheme.onPrimaryContainer,
                              ),
                            ),
                          ),
                          const SizedBox(width: Gap.md),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  who.isEmpty
                                      ? t.rsWaitingHelper
                                      : (state == 'asking' &&
                                                '${s['asked_by']}' == 'helped'
                                            ? t.rsAskedWaiting(who)
                                            : t.rsWantsToHelp(who)),
                                  style: AType.titleMedium.copyWith(
                                    fontWeight: FontWeight.w700,
                                  ),
                                ),
                                if ('${consent['from'] ?? ''}'.isNotEmpty)
                                  Text(
                                    '${consent['from']}',
                                    style: AType.bodyMedium.copyWith(
                                      color: consent['warn'] == true
                                          ? scheme.error
                                          : scheme.onSurfaceVariant,
                                    ),
                                  ),
                              ],
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: Gap.lg),
                      if ('${consent['title'] ?? ''}'.isNotEmpty &&
                          name.isNotEmpty)
                        Text(
                          '${consent['title']}',
                          style: AType.headlineSmall.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      const SizedBox(height: Gap.md),
                      for (final line in (consent['can'] as List? ?? const []))
                        _line(
                          Icons.check_circle_rounded,
                          Brand.successFill,
                          '$line',
                        ),
                      for (final line
                          in (consent['cannot'] as List? ?? const []))
                        _line(
                          Icons.cancel_rounded,
                          Brand.dangerFill,
                          '$line',
                          key: const Key('rs-cannot'),
                        ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: Gap.lg),
              if ('${consent['covered'] ?? ''}'.isNotEmpty)
                _note(
                  Icons.shield_rounded,
                  '${consent['covered']}',
                  key: const Key('rs-covered'),
                ),
              if (_usageAccess == false) ...[
                const SizedBox(height: Gap.md),
                _usageCard(t),
              ],
              if (hasCode && !codeFirst) ...codeBlock(),
              if (closed) ...[
                const SizedBox(height: Gap.lg),
                Text(t.rsEnded, style: AType.bodyLarge),
              ],
              if (_error != null) ...[
                const SizedBox(height: Gap.md),
                Text(
                  _error!,
                  key: const Key('rs-error'),
                  style: AType.bodyMedium.copyWith(color: scheme.error),
                ),
              ],
            ],
          ),
        ),
        if (!closed)
          Padding(
            padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg),
            child: Row(
              children: [
                Expanded(
                  flex: 2,
                  child: OutlinedButton(
                    key: const Key('rs-no'),
                    style: OutlinedButton.styleFrom(
                      minimumSize: const Size.fromHeight(56),
                    ),
                    onPressed: _busy ? null : _no,
                    child: Text(t.rsNo),
                  ),
                ),
                const SizedBox(width: Gap.md),
                Expanded(
                  flex: 4,
                  child: FilledButton.icon(
                    key: const Key('rs-yes'),
                    style: FilledButton.styleFrom(
                      minimumSize: const Size.fromHeight(56),
                    ),
                    onPressed: (_busy || !mine) ? null : _yes,
                    icon: _busy
                        ? const SizedBox.square(
                            dimension: 20,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Icon(Icons.screen_share_rounded),
                    label: Text(mine ? t.rsYesShow : t.rsWaitingShort),
                  ),
                ),
              ],
            ),
          ),
      ],
    );
  }

  Widget _line(IconData icon, Color color, String text, {Key? key}) => Padding(
    key: key,
    padding: const EdgeInsets.symmetric(vertical: Gap.xs),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, color: color, size: 26),
        const SizedBox(width: Gap.md),
        Expanded(child: Text(text, style: AType.bodyLarge)),
      ],
    ),
  );

  Widget _note(IconData icon, String text, {Key? key}) {
    final ds = DsTokens.of(context);
    final bg = ds.successBg;
    final fg = ds.successInk;
    return Container(
      key: key,
      padding: const EdgeInsets.all(Gap.lg),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(Radii.lg),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: fg),
          const SizedBox(width: Gap.md),
          Expanded(
            child: Text(text, style: AType.bodyLarge.copyWith(color: fg)),
          ),
        ],
      ),
    );
  }

  Widget _usageCard(AppLocalizations t) => Card(
    key: const Key('rs-usage'),
    margin: EdgeInsets.zero,
    child: Padding(
      padding: const EdgeInsets.all(Gap.lg),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            t.rsUsageTitle,
            style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: Gap.xs),
          Text(t.rsUsageBody, style: AType.bodyMedium),
          const SizedBox(height: Gap.sm),
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: OutlinedButton(
              key: const Key('rs-usage-allow'),
              onPressed: () async {
                final opened = await _source.openAccessSettings();
                if (!opened && mounted) {
                  // this phone has no direct link: say where it is
                  ScaffoldMessenger.of(context)
                      .showSnackBar(SnackBar(content: Text(_t.rsUsageManual)));
                }
              },
              child: Text(t.rsUsageAllow),
            ),
          ),
        ],
      ),
    ),
  );
}

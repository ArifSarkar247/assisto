import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../api.dart';
import '../l10n/app_localizations.dart';
import '../state.dart';
import '../theme.dart';
import '../widgets/notif_models.dart' show notifLocalizeDigits;
import 'remote_ask_screen.dart';
import 'remote_support_api.dart';

/// remote support (mockup 04): "Help on the phone" — the one place for it.
/// With a Circle [member]: "Help X on their phone" / "Ask X for help on my
/// phone". Always: "Show a code" (I need help over a phone call) and "Help
/// with a code", my open sessions, and the list of who saw my screen and
/// when (only mine). See + draw arrows + talk only — never phone control.
class RemoteSupportHubScreen extends StatefulWidget {
  const RemoteSupportHubScreen({super.key, this.member, this.api});

  /// A Circle person {id: circle member id, user_id?, name} (optional).
  final Map<String, dynamic>? member;
  final RemoteSupportApi? api;

  @override
  State<RemoteSupportHubScreen> createState() => _RemoteSupportHubScreenState();
}

class _RemoteSupportHubScreenState extends State<RemoteSupportHubScreen> {
  late final RemoteSupportApi _api =
      widget.api ?? RemoteSupportApi(context.read<AppState>().api);
  List<Map<String, dynamic>> _open = const [];
  List<Map<String, dynamic>> _history = const [];
  bool _loading = true;
  bool _failed = false;
  String? _msg;
  bool _busy = false;
  final _code = TextEditingController();

  AppLocalizations get _t => AppLocalizations.of(context);
  String get _name => '${widget.member?['name'] ?? ''}';
  int? get _userId => int.tryParse(
    '${widget.member?['user_id'] ?? widget.member?['peer_user_id'] ?? ''}',
  );

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) unawaited(_load());
    });
  }

  @override
  void dispose() {
    _code.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _failed = false;
    });
    try {
      final open = await _api.open();
      final hist = await _api.history();
      if (!mounted) return;
      setState(() {
        _open = open;
        _history = hist;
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

  Future<void> _run(
    Future<Map<String, dynamic>> Function() call, {
    bool openAsk = false,
  }) async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _msg = null;
    });
    try {
      final s = await call();
      if (!mounted) return;
      final sid = (s['session_id'] as num?)?.toInt();
      if (openAsk && sid != null) {
        await Navigator.of(context).push(
          MaterialPageRoute(
            builder: (_) =>
                RemoteAskScreen(sessionId: sid, api: _api, initial: s),
          ),
        );
      } else {
        setState(
          () => _msg = _t.rsOfferSent(
            _name.isEmpty ? '${(s['other'] as Map?)?['name'] ?? ''}' : _name,
          ),
        );
      }
      await _load();
    } catch (e) {
      if (!mounted) return;
      setState(() => _msg = e is ApiException ? e.message : _t.rsTryAgain);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = _t;
    final scheme = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(title: Text(t.rsHubTitle)),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.all(Gap.lg),
          children: [
            Text(t.rsHubIntro, style: AType.bodyLarge),
            const SizedBox(height: Gap.lg),
            if (_userId != null) ...[
              FilledButton.icon(
                key: const Key('rs-offer'),
                style: FilledButton.styleFrom(
                  minimumSize: const Size.fromHeight(52),
                ),
                onPressed: _busy
                    ? null
                    : () => _run(() => _api.ask(_userId!, iHelp: true)),
                icon: const Icon(Icons.support_agent_rounded),
                label: Text(t.rsOfferHelp(_name)),
              ),
              const SizedBox(height: Gap.sm),
              OutlinedButton.icon(
                key: const Key('rs-ask'),
                style: OutlinedButton.styleFrom(
                  minimumSize: const Size.fromHeight(52),
                ),
                onPressed: _busy
                    ? null
                    : () => _run(
                        () => _api.ask(_userId!, iHelp: false),
                        openAsk: true,
                      ),
                icon: const Icon(Icons.phone_android_rounded),
                label: Text(t.rsAskHelp(_name)),
              ),
              const SizedBox(height: Gap.lg),
            ],
            Card(
              margin: EdgeInsets.zero,
              child: Column(
                children: [
                  ListTile(
                    key: const Key('rs-show-code'),
                    leading: const Icon(Icons.pin_rounded),
                    title: Text(t.rsShowCode),
                    subtitle: Text(t.rsShowCodeSub),
                    trailing: const Icon(Icons.chevron_right_rounded),
                    onTap: () => Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) =>
                            RemoteAskScreen(makeCode: true, api: _api),
                      ),
                    ),
                  ),
                  const Divider(height: 1),
                  Padding(
                    padding: const EdgeInsets.all(Gap.lg),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(t.rsUseCode, style: AType.titleMedium),
                        const SizedBox(height: Gap.sm),
                        Row(
                          children: [
                            Expanded(
                              child: TextField(
                                key: const Key('rs-code-field'),
                                controller: _code,
                                keyboardType: TextInputType.number,
                                maxLength: 7,
                                inputFormatters: [
                                  FilteringTextInputFormatter.allow(
                                    RegExp(r'[0-9\u09E6-\u09EF ]'),
                                  ),
                                ],
                                decoration: InputDecoration(
                                  hintText: t.rsCodeHint,
                                  counterText: '',
                                ),
                              ),
                            ),
                            const SizedBox(width: Gap.sm),
                            FilledButton(
                              key: const Key('rs-code-go'),
                              onPressed: _busy
                                  ? null
                                  : () => _run(() => _api.joinCode(_code.text)),
                              child: Text(t.rsHelp),
                            ),
                          ],
                        ),
                        Text(
                          t.rsCodeWarn,
                          style: AType.bodySmall.copyWith(
                            color: scheme.onSurfaceVariant,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            if (_msg != null) ...[
              const SizedBox(height: Gap.md),
              Text(_msg!, key: const Key('rs-hub-msg'), style: AType.bodyLarge),
            ],
            const SizedBox(height: Gap.xl),
            if (_loading)
              const Center(child: CircularProgressIndicator())
            else if (_failed)
              Row(
                children: [
                  Expanded(child: Text(t.rsLoadFailed)),
                  TextButton(onPressed: _load, child: Text(t.rsTryAgain)),
                ],
              )
            else ...[
              if (_open.isNotEmpty) ...[
                Text(t.rsOpenNow, style: AType.titleMedium),
                for (final s in _open) _openRow(s),
                const SizedBox(height: Gap.lg),
              ],
              Text(t.rsHistoryTitle, style: AType.titleMedium),
              const SizedBox(height: Gap.xs),
              if (_history.isEmpty)
                Text(
                  t.rsHistoryEmpty,
                  style: AType.bodyMedium.copyWith(
                    color: scheme.onSurfaceVariant,
                  ),
                )
              else
                for (final h in _history) _historyRow(h),
            ],
          ],
        ),
      ),
    );
  }

  Widget _openRow(Map<String, dynamic> s) {
    final t = _t;
    final other = (s['other'] as Map?) ?? const {};
    final name = '${other['name'] ?? ''}';
    final helped = '${s['my_side']}' == 'helped';
    final sid = (s['session_id'] as num?)?.toInt();
    return ListTile(
      contentPadding: EdgeInsets.zero,
      leading: Icon(
        helped ? Icons.phone_android_rounded : Icons.support_agent_rounded,
      ),
      title: Text(helped ? t.rsOpenHelped(name) : t.rsOpenHelper(name)),
      subtitle: Text(_stateText(s)),
      trailing: TextButton(
        onPressed: sid == null
            ? null
            : () async {
                try {
                  await _api.end(sid);
                } catch (
                  _
                ) {} // best-effort: the reload below shows the true state
                await _load();
              },
        child: Text(t.rsEnd),
      ),
      onTap: helped && sid != null
          ? () => Navigator.of(context).push(
              MaterialPageRoute(
                builder: (_) =>
                    RemoteAskScreen(sessionId: sid, api: _api, initial: s),
              ),
            )
          : null,
    );
  }

  String _stateText(Map<String, dynamic> s) {
    final t = _t;
    switch ('${s['state']}') {
      case 'live':
        return t.rsStateLive;
      case 'consent':
        return '${s['my_side']}' == 'helped'
            ? t.rsStateYourYes
            : t.rsStateTheirYes;
      default:
        return t.rsStateAsking;
    }
  }

  Widget _historyRow(Map<String, dynamic> h) {
    final t = _t;
    final at = DateTime.tryParse(
      '${h['accepted_at'] ?? h['created_at'] ?? ''}',
    );
    final secs = (h['seconds'] as num?)?.toInt() ?? 0;
    final when = at == null
        ? ''
        : MaterialLocalizations.of(context).formatShortDate(at.toLocal());
    return ListTile(
      contentPadding: EdgeInsets.zero,
      leading: const Icon(Icons.history_rounded),
      title: Text('${h['helper_name'] ?? ''}'),
      subtitle: Text(
        notifLocalizeDigits(context, t.rsHistoryLine(when, (secs / 60).ceil())),
      ),
    );
  }
}

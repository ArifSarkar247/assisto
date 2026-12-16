// Assisto Share — a one-tap "Join" row in the My Circle groups list for the
// Share groups the server says this user can join (GET share/home, contract
// section 1). Hidden entirely while the server's switch is off, on an old
// server, offline, or when there is nothing to join. Names and the group list
// come from the server only.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n/app_localizations.dart';
import '../state.dart';
import '../theme.dart';
import 'share_api.dart';

class ShareJoinBanner extends StatefulWidget {
  /// Called with the joined circle group id (the caller opens it).
  final Future<void> Function(int circleGroupId) onJoined;
  final ShareApi? api; // tests
  const ShareJoinBanner({super.key, required this.onJoined, this.api});

  @override
  State<ShareJoinBanner> createState() => _ShareJoinBannerState();
}

class _ShareJoinBannerState extends State<ShareJoinBanner> {
  List<Map<String, dynamic>> _joinable = const [];
  String? _busy;

  ShareApi get _api =>
      widget.api ?? ShareApi(Provider.of<AppState>(context, listen: false).api);

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _load());
  }

  Future<void> _load() async {
    if (!mounted) return;
    final r = await _api.state('/share/home');
    if (!mounted || !r.ok || r.body['enabled'] != true) return;
    final groups = r.body['groups'];
    setState(() => _joinable = [
          if (groups is List)
            for (final g in groups)
              if (g is Map && g['joined'] != true && g['can_join'] == true)
                g.map((k, v) => MapEntry('$k', v)),
        ]);
  }

  Future<void> _join(Map<String, dynamic> g) async {
    if (_busy != null) return;
    final t = AppLocalizations.of(context);
    final bn = Localizations.localeOf(context).languageCode == 'bn';
    setState(() => _busy = '${g['key']}');
    final r = await _api.post('/share/join', {'group': '${g['key']}'});
    if (!mounted) return;
    setState(() => _busy = null);
    final id = r.body['circle_group_id'] ?? g['circle_group_id'];
    final gid = id is num ? id.toInt() : int.tryParse('$id');
    if (r.ok && gid != null) {
      setState(() => _joinable = [for (final x in _joinable) if (x != g) x]);
      await widget.onJoined(gid);
      return;
    }
    final m = r.message(bn);
    ScaffoldMessenger.maybeOf(context)?.showSnackBar(SnackBar(
        content: Text(r.offline ? t.shareErrOffline : (m.isNotEmpty ? m : t.shareErrGeneric))));
  }

  @override
  Widget build(BuildContext context) {
    if (_joinable.isEmpty) return const SizedBox.shrink();
    final t = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, 0),
      child: Column(children: [
        for (final g in _joinable)
          Container(
            key: ValueKey('share-join-${g['key']}'),
            margin: const EdgeInsets.only(bottom: Gap.sm),
            decoration: BoxDecoration(
              color: scheme.surfaceContainerHigh,
              borderRadius: BorderRadius.circular(Radii.md),
              border: Border.all(color: scheme.outlineVariant),
            ),
            padding: const EdgeInsets.all(Gap.md),
            child: Wrap(
              crossAxisAlignment: WrapCrossAlignment.center,
              spacing: Gap.md,
              runSpacing: Gap.sm,
              children: [
                Row(mainAxisSize: MainAxisSize.min, children: [
                  Container(
                    width: 32,
                    height: 32,
                    decoration: const BoxDecoration(
                        shape: BoxShape.circle, gradient: Brand.gradient),
                    child: const Icon(Icons.show_chart_rounded, size: 18, color: Colors.white),
                  ),
                  const SizedBox(width: Gap.sm),
                  ConstrainedBox(
                    constraints: BoxConstraints(
                        maxWidth: MediaQuery.sizeOf(context).width - 140),
                    child: Text('${g['name'] ?? t.shareBotName}',
                        style: _ts(context, fontWeight: FontWeight.w700)),
                  ),
                ]),
                FilledButton(
                  key: ValueKey('share-join-btn-${g['key']}'),
                  onPressed: _busy == null ? () => _join(g) : null,
                  child: Text(t.shareJoin),
                ),
              ],
            ),
          ),
      ]),
    );
  }
}

/// Text style from the theme's body text (design-system rule: no raw text
/// styles), with only the given overrides.
TextStyle _ts(BuildContext context, {double? fontSize, FontWeight? fontWeight, Color? color}) =>
    Theme.of(context).textTheme.bodyMedium!
        .copyWith(fontSize: fontSize, fontWeight: fontWeight, color: color);

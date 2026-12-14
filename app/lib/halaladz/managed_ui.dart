import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api.dart';
import '../l10n/app_localizations.dart';
import '../state.dart';
import 'managed_switch.dart';

/// hzteam — the app-wide strip "You are acting as HalalAdz Team · Switch
/// back" (mgdBanner / mgdSwitchBack) while this phone acts as a managed official profile. Sits above every
/// screen (MaterialApp.builder, like the offline strip); draws NOTHING
/// otherwise. Text + icon (never colour-only), 48dp button, wraps at 200%.
class ManagedBannerHost extends StatelessWidget {
  const ManagedBannerHost({super.key, required this.child, this.debugActive});

  final Widget child;

  /// Gallery / tests: show the strip for this sample profile.
  final ManagedActive? debugActive;

  @override
  Widget build(BuildContext context) {
    return ValueListenableBuilder<ManagedActive?>(
      valueListenable: ManagedSwitch.instance.active,
      child: child,
      builder: (context, live, child) {
        final a = debugActive ?? live;
        return Column(children: [
          if (a != null) ManagedBanner(active: a),
          Expanded(
            child: MediaQuery.removePadding(
                context: context, removeTop: a != null, child: child!),
          ),
        ]);
      },
    );
  }
}

class ManagedBanner extends StatefulWidget {
  const ManagedBanner({super.key, required this.active});
  final ManagedActive active;

  @override
  State<ManagedBanner> createState() => _ManagedBannerState();
}

class _ManagedBannerState extends State<ManagedBanner> {
  bool _busy = false;

  Future<void> _back() async {
    setState(() => _busy = true);
    try {
      await context.read<AppState>().switchBackFromManaged();
    } catch (_) {
      // best-effort: nothing changed on the phone; the strip and its button
      // stay, so the next tap simply tries again
    }
    if (mounted) setState(() => _busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    final mq = MediaQuery.of(context);
    return Semantics(
      key: const Key('managed-banner'),
      container: true,
      liveRegion: true,
      child: Material(
        color: scheme.secondaryContainer,
        child: Padding(
          padding: EdgeInsets.fromLTRB(12 + mq.padding.left, mq.padding.top + 2,
              4 + mq.padding.right, 2),
          child: Row(children: [
            Icon(Icons.switch_account_rounded,
                size: 20, color: scheme.onSecondaryContainer),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                t.mgdBanner(widget.active.name),
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                    fontSize: 13,
                    fontWeight: FontWeight.w700,
                    color: scheme.onSecondaryContainer),
              ),
            ),
            ConstrainedBox(
              constraints: const BoxConstraints(minHeight: 48, minWidth: 48),
              child: TextButton.icon(
                key: const Key('managed-banner-back'),
                onPressed: _busy ? null : _back,
                icon: _busy
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2))
                    : const Icon(Icons.undo_rounded, size: 18),
                label: Text(t.mgdSwitchBack),
              ),
            ),
          ]),
        ),
      ),
    );
  }
}

/// hzteam — drawer entry: "Switch to HalalAdz Team" (mgdSwitchTo) for each
/// official profile this account manages (server list; NOTHING drawn when
/// there is none — never a dead tile), or "Switch back" while switched.
class ManagedSwitchTile extends StatefulWidget {
  const ManagedSwitchTile({super.key, this.api, this.debugProfiles});

  final ApiClient? api;
  final List<Map<String, dynamic>>? debugProfiles;

  @override
  State<ManagedSwitchTile> createState() => _ManagedSwitchTileState();
}

class _ManagedSwitchTileState extends State<ManagedSwitchTile> {
  List<Map<String, dynamic>> _profiles = const [];

  @override
  void initState() {
    super.initState();
    _profiles = widget.debugProfiles ?? ManagedSwitch.instance.profilesCached;
    if (widget.debugProfiles == null && !ManagedSwitch.instance.isActive) {
      _load();
    }
  }

  Future<void> _load() async {
    try {
      final api = widget.api ?? context.read<AppState>().api;
      final p = await ManagedSwitch.instance.profiles(api);
      if (mounted) setState(() => _profiles = p);
    } catch (_) {}
  }

  Future<void> _switch(Map<String, dynamic> p) async {
    final t = AppLocalizations.of(context);
    final name = '${p['name'] ?? ''}';
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(t.mgdConfirmTitle(name)),
        content: Text(t.mgdConfirmBody),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(ctx, false),
              child: Text(MaterialLocalizations.of(ctx).cancelButtonLabel)),
          FilledButton(
              onPressed: () => Navigator.pop(ctx, true),
              child: Text(t.mgdContinue)),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    final app = context.read<AppState>();
    final messenger = ScaffoldMessenger.maybeOf(context);
    final nav = Navigator.of(context);
    showDialog<void>(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => AlertDialog(
        content: Row(children: [
          const CircularProgressIndicator(),
          const SizedBox(width: 16),
          Expanded(child: Text(t.mgdSwitching)),
        ]),
      ),
    );
    var done = false;
    try {
      done = await app.switchToManaged(int.parse('${p['id']}'), name);
    } catch (_) {
      done = false;
    }
    nav.pop(); // progress
    if (done) {
      nav.popUntil((r) => r.isFirst);
    } else {
      messenger?.showSnackBar(SnackBar(content: Text(t.mgdSwitchFailed)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    final a = ManagedSwitch.instance.active.value;
    if (a != null) {
      return ListTile(
        key: const Key('drawer_managed_back'),
        leading: Icon(Icons.undo_rounded, color: scheme.primary),
        title: Text(t.mgdSwitchBack,
            style: Theme.of(context)
                .textTheme
                .titleSmall
                ?.copyWith(fontWeight: FontWeight.w600)),
        subtitle: Text(t.mgdBanner(a.name), maxLines: 2),
        onTap: () => context.read<AppState>().switchBackFromManaged(),
      );
    }
    if (_profiles.isEmpty) return const SizedBox.shrink();
    return Column(mainAxisSize: MainAxisSize.min, children: [
      for (final p in _profiles)
        ListTile(
          key: ValueKey('drawer_managed_${p['id']}'),
          leading: Icon(Icons.switch_account_rounded, color: scheme.primary),
          title: Text(t.mgdSwitchTo('${p['name'] ?? ''}'),
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: Theme.of(context)
                  .textTheme
                  .titleSmall
                  ?.copyWith(fontWeight: FontWeight.w600)),
          subtitle: Text(t.mgdSwitchSub, maxLines: 2),
          onTap: () => _switch(p),
        ),
    ]);
  }
}

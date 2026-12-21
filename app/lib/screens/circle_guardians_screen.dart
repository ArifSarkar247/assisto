import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api.dart';
import '../l10n/app_localizations.dart';
import '../state.dart';
import '../theme.dart';
import '../ds/ds.dart';
import '../widgets/skeleton.dart' show SkeletonList, StateMessage;
import '../widgets/app_sheet.dart';
import 'guardian2_panel.dart'; // guardian2: two guardians
import 'guardian_journey_screen.dart';
import 'package:assisto/safety/ad_block_context.dart' show AdBlockedState; // ads-nine

/// circlea — many-to-many guardianship in one place (Google Family Link
/// benchmark: several parents per child, one parent many children, and the
/// child always sees every parent).
///
///   "Who can see me"        GET  /guardians/mine  — every guardian by name,
///                           what they see (kids watch / school mode / trip),
///                           and Remove where the child decides (consent
///                           rules: school mode + trips yes; a kids watch is
///                           set up by its parent — the screen says who).
///   "Children I look after" GET  /guardians/children — each child with the
///                           OTHER guardians ("also: Dad").
/// Never flag-gated: transparency + removal must always work. Free.

/// Tests / gallery: replace the API ({mine:{guardians}, children:{children}}).
Future<Map<String, dynamic>> Function(String path)? guardiansLoaderOverride;
Future<Map<String, dynamic>> Function(int uid)? guardianRemoveOverride;

class CircleGuardiansScreen extends StatefulWidget {
  const CircleGuardiansScreen({super.key});
  @override
  State<CircleGuardiansScreen> createState() => _CircleGuardiansScreenState();
}

class _CircleGuardiansScreenState extends State<CircleGuardiansScreen>
    with AdBlockedState<CircleGuardiansScreen> {
  List<Map<String, dynamic>> _mine = const [];
  List<Map<String, dynamic>> _kids = const [];
  // guardian2: people who asked to see me — NOT approved, see nothing yet
  List<Map<String, dynamic>> _pending = const [];
  final _g2 = GlobalKey<Guardian2PanelState>();
  bool _loading = true;
  bool _failed = false;
  int? _busy;

  ApiClient get _api => context.read<AppState>().api;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _load());
  }

  Future<Map<String, dynamic>> _get(String path) =>
      guardiansLoaderOverride != null ? guardiansLoaderOverride!(path) : _api.getJson(path);

  List<Map<String, dynamic>> _rows(Map<String, dynamic> j, String k) => [
        for (final x in (j[k] as List? ?? const []))
          if (x is Map) x.cast<String, dynamic>()
      ];

  Future<void> _load() async {
    if (!mounted) return;
    setState(() {
      _loading = true;
      _failed = false;
    });
    try {
      _g2.currentState?.reload(); // guardian2 panel refreshes with the page
      final r = await Future.wait([_get('/guardians/mine'), _get('/guardians/children')]);
      if (!mounted) return;
      setState(() {
        _mine = _rows(r[0], 'guardians');
        _pending = _rows(r[0], 'pending');
        _kids = _rows(r[1], 'children');
        _loading = false;
      });
    } catch (_) {
      if (mounted) {
        setState(() {
          _loading = false;
          _failed = true;
        });
      }
    }
  }

  String _src(AppLocalizations t, String kind) => switch (kind) {
        'kids_watch' => t.cgaSrcWatch,
        'school_mode' => t.cgaSrcSchool,
        'chip' => t.cgaSrcChip, // finish1: bag / shoe tracker chip
        'co_guardian' => t.g2SrcCoGuardian, // guardian2: approved second guardian
        _ => t.cgaSrcJourney,
      };

  Future<void> _remove(Map<String, dynamic> g) async {
    final t = AppLocalizations.of(context);
    final name = '${g['name'] ?? ''}';
    final ok = await showAppSheet<bool>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      builder: (ctx) => SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.lg, Gap.lg),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Text(t.cgaRemoveTitle(name),
              style: AType.titleLarge.copyWith(fontWeight: FontWeight.w700)),
          const SizedBox(height: Gap.sm),
          Text(t.cgaRemoveBody(name), style: AType.bodyMedium),
          const SizedBox(height: Gap.lg),
          FilledButton(
            key: const Key('cga-remove-confirm'),
            style: FilledButton.styleFrom(
                minimumSize: const Size.fromHeight(52),
                backgroundColor: Theme.of(ctx).colorScheme.error,
                foregroundColor: Theme.of(ctx).colorScheme.onError),
            onPressed: () => Navigator.pop(ctx, true),
            child: Text(t.cgaRemoveYes),
          ),
          const SizedBox(height: Gap.sm),
          TextButton(
            style: TextButton.styleFrom(minimumSize: const Size.fromHeight(48)),
            onPressed: () => Navigator.pop(ctx, false),
            child: Text(t.cancel),
          ),
        ]),
      ),
    );
    if (ok != true || !mounted) return;
    final uid = (g['id'] as num).toInt();
    setState(() => _busy = uid);
    try {
      final r = guardianRemoveOverride != null
          ? await guardianRemoveOverride!(uid)
          : await _api.postJson('/guardians/mine/$uid/remove');
      if (!mounted) return;
      // rows-31-49-43: an approved second guardian staying is the news
      final kept = [..._rows(r, 'kept')]
        ..sort((a, b) => (b['kind'] == 'co_guardian' ? 1 : 0) - (a['kind'] == 'co_guardian' ? 1 : 0));
      setState(() {
        _mine = _rows(r, 'guardians');
        _busy = null;
      });
      ScaffoldMessenger.maybeOf(context)?.showSnackBar(SnackBar(
          content: Text(kept.isEmpty
              ? t.cgaRemoved(name)
              : (kept.first['kind'] == 'chip'
                  ? t.cgaRemovedButChip(name, '${kept.first['set_up_by'] ?? ''}')
                  // rows-31-49-43: an approved second guardian stays
                  : kept.first['kind'] == 'co_guardian'
                      ? t.g2RemovedButGuardian(name, '${kept.first['set_up_by'] ?? ''}')
                      : t.cgaRemovedButWatch(name, '${kept.first['set_up_by'] ?? ''}')))));
    } catch (_) {
      if (!mounted) return;
      setState(() => _busy = null);
      ScaffoldMessenger.maybeOf(context)
          ?.showSnackBar(SnackBar(content: Text(t.cgaRemoveFailed)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(t.cgaTitle)),
      // DS skeleton while loading; the DS error card with one big retry
      body: _loading
          ? const SkeletonList()
          : _failed
              ? StateMessage(
                  icon: Icons.cloud_off_rounded,
                  title: t.cgaLoadFailed,
                  action: DsButton(
                      onPressed: _load, icon: Icons.refresh_rounded, label: t.retry))
              : RefreshIndicator(
                  onRefresh: _load,
                  child: ListView(
                    key: const Key('cga-list'),
                    padding: withNavBarInset(
                        context, const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.md, Gap.xl)),
                    children: [
                      _header(t.cgaWhoSeesMe, Icons.visibility_rounded),
                      if (_mine.isEmpty) _emptyMine(t) else for (final g in _mine) _guardian(t, g),
                      for (final p in _pending) _pendingRow(t, p),
                      const SizedBox(height: Gap.lg),
                      _header(t.cgaMyChildren, Icons.family_restroom_rounded),
                      if (_kids.isEmpty) _emptyKids(t) else for (final k in _kids) _child(t, k),
                      // guardian2: approve / co-guardians / my codes / join with a code
                      Guardian2Panel(key: _g2, onChanged: _load, getOverride: guardiansLoaderOverride),
                      const SizedBox(height: Gap.md),
                      Text(t.cgaFree,
                          style: AType.bodySmall
                              .copyWith(color: Theme.of(context).colorScheme.ds.muted)),
                    ],
                  ),
                ),
    );
  }

  Widget _header(String s, IconData icon) => Semantics(
        header: true,
        child: Padding(
          padding: const EdgeInsets.only(bottom: Gap.sm),
          child: Row(children: [
            DsAvatar(
                size: 36,
                child: Icon(icon, size: 18, color: Theme.of(context).colorScheme.ds.primaryInk)),
            const SizedBox(width: Gap.sm),
            Expanded(
                child: Text(s, style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700))),
          ]),
        ),
      );

  Widget _emptyMine(AppLocalizations t) => Padding(key: const Key('cga-mine-empty'), padding: const EdgeInsets.only(bottom: Gap.sm), child: DsCard(
      padding: const EdgeInsets.all(Gap.md),
      child: Row(children: [
            Icon(Icons.visibility_off_rounded, color: Theme.of(context).colorScheme.primary),
            const SizedBox(width: Gap.sm),
            Expanded(child: Text(t.cgaNobodySeesMe, style: AType.bodyMedium)),
          ]),
    ));

  Widget _pendingRow(AppLocalizations t, Map<String, dynamic> p) {
    final scheme = Theme.of(context).colorScheme;
    return Padding(key: ValueKey('g2-pending-${p['id']}'), padding: const EdgeInsets.only(bottom: Gap.sm), child: DsCard(
        padding: const EdgeInsets.all(Gap.md),
        child: Row(children: [
          Icon(Icons.hourglass_top_rounded, color: scheme.ds.muted),
          const SizedBox(width: Gap.sm),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(t.g2PendingTitle, style: AType.titleMedium),
              Text(t.g2PendingBody('${p['name'] ?? ''}'),
                  style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
            ]),
          ),
        ]),
      ));
  }

  Widget _emptyKids(AppLocalizations t) => Padding(key: const Key('cga-kids-empty'), padding: const EdgeInsets.only(bottom: Gap.sm), child: DsCard(
      padding: const EdgeInsets.all(Gap.md),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Text(t.cgaKidsEmptyBenefit, style: AType.bodyLarge),
            const SizedBox(height: Gap.xs),
            Text(t.cgaKidsEmptyHow,
                style: AType.bodyMedium
                    .copyWith(color: Theme.of(context).colorScheme.ds.muted)),
            const SizedBox(height: Gap.md),
            DsButton(
              buttonKey: const Key('cga-kids-start'),
              expand: true,
              onPressed: () async {
                await Navigator.of(context).push(
                    MaterialPageRoute(builder: (_) => const GuardianJourneyScreen()));
                if (mounted) _load();
              },
              icon: Icons.route_rounded,
              label: t.cgaKidsStart,
            ),
          ]),
    ));

  Widget _chips(AppLocalizations t, List sources) => Wrap(
        spacing: Gap.xs,
        runSpacing: Gap.xs,
        children: [
          for (final k in {for (final s in sources) if (s is Map) '${s['kind']}'})
            Chip(
              visualDensity: VisualDensity.compact,
              backgroundColor: Theme.of(context).colorScheme.ds.primarySoft,
              side: BorderSide.none,
              labelStyle: AType.labelLarge.copyWith(color: Theme.of(context).colorScheme.ds.primaryInk),
              avatar: Icon(
                  switch (k) {
                    'kids_watch' => Icons.watch_rounded,
                    'school_mode' => Icons.school_rounded,
                    'chip' => Icons.backpack_rounded,
                    'co_guardian' => Icons.verified_user_rounded,
                    _ => Icons.route_rounded,
                  },
                  size: 16),
              label: Text(_src(t, k)),
            ),
        ],
      );

  Widget _guardian(AppLocalizations t, Map<String, dynamic> g) {
    final scheme = Theme.of(context).colorScheme;
    final name = '${g['name'] ?? ''}';
    final sources = (g['sources'] as List?) ?? const [];
    final watchOwners = {
      for (final s in sources)
        if (s is Map && s['kind'] == 'kids_watch' && s['removable'] != true)
          '${s['set_up_by'] ?? ''}'
    }..removeWhere((x) => x.isEmpty);
    final chipOwners = {
      for (final s in sources)
        if (s is Map && s['kind'] == 'chip' && s['removable'] != true)
          '${s['set_up_by'] ?? ''}'
    }..removeWhere((x) => x.isEmpty);
    // rows-31-49-43: an approved second guardian — only a guardian removes
    final coOwners = {
      for (final s in sources)
        if (s is Map && s['kind'] == 'co_guardian') '${s['set_up_by'] ?? ''}'
    }..removeWhere((x) => x.isEmpty);
    final uid = (g['id'] as num?)?.toInt();
    return Padding(key: ValueKey('cga-guardian-$uid'), padding: const EdgeInsets.only(bottom: Gap.sm), child: DsCard(
        padding: const EdgeInsets.all(Gap.md),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Row(children: [
            DsAvatar(name: name.trim().isEmpty ? '?' : name),
            const SizedBox(width: Gap.md),
            Expanded(
                child: Text(name,
                    style: AType.titleMedium.copyWith(
                        color: scheme.ds.text, fontWeight: FontWeight.w700))),
          ]),
          // guardian2: since when this person can see me
          if (g2Date(context, g['since']).isNotEmpty)
            Text(t.g2Since(g2Date(context, g['since'])),
                key: ValueKey('g2-since-$uid'),
                style: AType.bodySmall.copyWith(color: scheme.ds.muted)),
          const SizedBox(height: Gap.xs),
          _chips(t, sources),
          if (watchOwners.isNotEmpty) ...[
            const SizedBox(height: Gap.xs),
            Text(t.cgaWatchOnlyOwner(watchOwners.join(', ')),
                style: AType.bodySmall.copyWith(color: scheme.ds.muted)),
          ],
          if (chipOwners.isNotEmpty) ...[
            const SizedBox(height: Gap.xs),
            Text(t.cgaChipOnlyOwner(chipOwners.join(', ')),
                style: AType.bodySmall.copyWith(color: scheme.ds.muted)),
          ],
          if (coOwners.isNotEmpty) ...[
            const SizedBox(height: Gap.xs),
            Text(t.g2CoGuardianOnlyGuardian(coOwners.join(', ')),
                key: ValueKey('cga-co-only-$uid'),
                style: AType.bodySmall.copyWith(color: scheme.ds.muted)),
          ],
          if (g['removable'] == true) ...[
            const SizedBox(height: Gap.sm),
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: OutlinedButton.icon(
                key: ValueKey('cga-remove-$uid'),
                style: OutlinedButton.styleFrom(
                    minimumSize: const Size(48, 48),
                    foregroundColor: scheme.ds.dangerInk,
                    side: BorderSide(color: scheme.ds.dangerInk)),
                onPressed: _busy != null || uid == null ? null : () => _remove(g),
                icon: _busy == uid
                    ? const SizedBox(
                        width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                    : const Icon(Icons.person_remove_rounded),
                label: Text(t.cgaRemove),
              ),
            ),
          ],
        ]),
      ));
  }

  Widget _child(AppLocalizations t, Map<String, dynamic> k) {
    final scheme = Theme.of(context).colorScheme;
    final co = [
      for (final g in (k['co_guardians'] as List? ?? const []))
        if (g is Map) '${g['name'] ?? ''}'
    ]..removeWhere((x) => x.isEmpty);
    return Padding(key: ValueKey('cga-child-${k['key']}'), padding: const EdgeInsets.only(bottom: Gap.sm), child: DsCard(
        padding: const EdgeInsets.all(Gap.md),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Row(children: [
            DsAvatar(child: Icon(Icons.child_care_rounded, size: 22, color: scheme.ds.primaryInk)),
            const SizedBox(width: Gap.md),
            Expanded(
                child: Text('${k['name'] ?? ''}',
                    style: AType.titleMedium.copyWith(
                        color: scheme.ds.text, fontWeight: FontWeight.w700))),
          ]),
          const SizedBox(height: Gap.xs),
          _chips(t, (k['sources'] as List?) ?? const []),
          const SizedBox(height: Gap.xs),
          Text(co.isEmpty ? t.cgaOnlyYou : t.cgaAlsoWatching(co.join(', ')),
              key: ValueKey('cga-co-${k['key']}'),
              style: AType.bodyMedium.copyWith(
                  color: co.isEmpty ? scheme.ds.muted : scheme.ds.text)),
          // guardian2: invite a second guardian (needs the child's own account)
          const SizedBox(height: Gap.sm),
          if (k['child_user_id'] is num)
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: OutlinedButton.icon(
                key: ValueKey('g2-invite-btn-${k['key']}'),
                style: OutlinedButton.styleFrom(minimumSize: const Size(48, 48)),
                onPressed: () async {
                  final ok = await showGuardianInvite(
                      context, (k['child_user_id'] as num).toInt(), '${k['name'] ?? ''}');
                  if (ok && mounted) _g2.currentState?.reload();
                },
                icon: const Icon(Icons.person_add_alt_1_rounded),
                label: Text(t.g2InviteBtn),
              ),
            )
          else
            Text(t.g2NeedsAccount('${k['name'] ?? ''}'),
                style: AType.bodySmall.copyWith(color: scheme.ds.muted)),
        ]),
      ));
  }
}

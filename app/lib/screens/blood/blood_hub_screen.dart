import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../api.dart';
import '../../blood_panel_api.dart';
import '../../l10n/app_localizations.dart';
import '../../state.dart';
import '../../theme.dart';
import '../../ds/ds.dart';
import '../../widgets/app_sheet.dart';
import 'blood_donor_setup_screen.dart';
import 'blood_request_detail_screen.dart';
import 'blood_request_form_screen.dart';
import 'blood_saved_screen.dart'; // ownerfix
import 'blood_thread_screen.dart';
import 'blood_threads_screen.dart';
import 'blood_verify_screen.dart';
import 'bp_common.dart';
import '../../widgets/local_counter.dart';
import 'package:assisto/safety/ad_block_context.dart' show AdBlockedState;

/// blood (owner 2 Nov) — Blood donor panel hub (route `blood_panel`, flag
/// `blood_donors`). Three tabs:
///   * Find donors — group chips, radius (default 5 km), "can donate now";
///     cards show first name, group, AREA + rounded km, eligibility, the
///     verified badge; contact = in-app message (number never shown unless
///     the donor made it public: then Call / SMS from the user's own phone);
///   * Requests — my urgent requests (responders inside) + requests near me
///     that I can answer ("I can donate");
///   * Me — become a donor (separate consent), eligibility + "available
///     again on", I donated today, pause, verify, leave.
/// ownerfix (owner 3 Nov): the ONLY blood donor screen — the Find tab opens
/// "My saved donors" (the old personal registry's donors, private).
/// FAB: urgent blood request. App bar: messages, blood banks.
class BloodHubScreen extends StatefulWidget {
  const BloodHubScreen({super.key, this.initialTab = 0, this.locate, this.pickDate});
  final int initialTab;

  /// Test seam for the approximate location.
  final Future<({double lat, double lng})?> Function()? locate;

  /// Test seam for "I donated on another day" (gap-quranblood B8).
  final Future<DateTime?> Function(BuildContext context)? pickDate;

  @override
  State<BloodHubScreen> createState() => _BloodHubScreenState();
}

class _BloodHubScreenState extends State<BloodHubScreen>
    with AdBlockedState<BloodHubScreen>, SingleTickerProviderStateMixin {
  ApiClient get _api => context.read<AppState>().api;
  late final TabController _tabs =
      TabController(length: 3, vsync: this, initialIndex: widget.initialTab.clamp(0, 2));

  bool _loading = true;
  bool _failed = false;
  Map<String, dynamic> _cfg = const {};
  Map<String, dynamic> _reqs = const {};

  // search
  String _group = '';
  bool _compatible = false; // gap-quranblood B3: every group that can give
  int _radius = 5;
  Map<String, dynamic> _counts = const {}; // finish1: total / now / soon
  String _district = '';
  ({double lat, double lng})? _here;
  bool _searching = false;
  bool _searched = false;
  String? _searchErr;
  List<Map<String, dynamic>> _donors = const [];
  int? _savedN; // ownerfix: My saved donors (null = not loaded)

  Map<String, dynamic> get _me => bpMap(_cfg['me']);
  bool get _isDonor => _me['enabled'] == true;

  @override
  void initState() {
    super.initState();
    // designv2: the Find tab carries the red "Need blood urgently" hero, so
    // the fixed request bar shows on the other two tabs only.
    _tabs.addListener(_onTab);
    unawaited(_load());
  }

  void _onTab() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    _tabs.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _failed = false;
    });
    try {
      // speed (row 46): both at once — one round trip before the donor
      // search starts, not two in a row
      final cf = _api.bpConfig(), rf = _api.bpRequests();
      unawaited(rf.catchError((Object _) => <String, dynamic>{})); // no stray error if cf fails
      final c = await cf;
      final r = await rf;
      if (!mounted) return;
      setState(() {
        _cfg = c;
        _reqs = r;
        _loading = false;
        _radius = (c['default_radius'] as int?) ?? 5;
        final me = bpMap(c['me']);
        if (_district.isEmpty) _district = '${me['district'] ?? ''}';
        if (_group.isEmpty) _group = '${me['blood_group'] ?? ''}';
      });
      if (_district.isNotEmpty || _here != null) unawaited(_search());
      unawaited(_loadSaved());
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _failed = true;
      });
    }
  }

  /// ownerfix: the count on the "My saved donors" row (never blocks the hub).
  Future<void> _loadSaved() async {
    try {
      final r = await _api.bpSaved();
      if (mounted) setState(() => _savedN = bpRows(r, 'donors').length);
    } catch (_) {/* the row still opens the list (it has its own retry) */}
  }

  Future<void> _openSaved() async {
    await Navigator.of(context)
        .push(MaterialPageRoute(builder: (_) => const BloodSavedScreen()));
    if (mounted) unawaited(_loadSaved());
  }

  Future<void> _reloadRequests() async {
    try {
      final rf = _api.bpRequests(), cf = _api.bpConfig(); // speed: together
      unawaited(cf.catchError((Object _) => <String, dynamic>{}));
      final r = await rf;
      final c = await cf;
      if (mounted) {
        setState(() {
          _reqs = r;
          _cfg = c;
        });
      }
    } catch (_) {
      if (mounted) _snack(AppLocalizations.of(context).bpLoadFailed);
    }
  }

  void _snack(String m) =>
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(m)));

  Future<void> _search() async {
    setState(() {
      _searching = true;
      _searchErr = null;
    });
    final q = <String, String>{
      if (_group.isNotEmpty) 'group': _group,
      if (_group.isNotEmpty && _compatible) 'compatible': '1',
      'radius': '$_radius',
      if (_here != null) ...{'lat': '${bpCoarse(_here!.lat)}', 'lng': '${bpCoarse(_here!.lng)}'},
      if (_here == null && _district.isNotEmpty) 'district': _district,
    };
    try {
      final r = await _api.bpDonors(q);
      if (!mounted) return;
      setState(() {
        _donors = bpRows(r, 'donors');
        _counts = bpMap(r['counts']);
        _searching = false;
        _searched = true;
      });
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() {
        _searching = false;
        _searched = true;
        _donors = const [];
        // gap-quranblood B5: a failure without a server reason is still a
        // failure (it used to read as "no donors near you")
        _searchErr = e.reason ?? 'error';
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _searching = false;
        _searched = true;
        _donors = const [];
        _searchErr = 'error';
      });
    }
  }

  Future<void> _useHere() async {
    final t = AppLocalizations.of(context);
    final p = await (widget.locate ?? () => bpLocate(context))();
    if (!mounted) return;
    if (p == null) {
      _snack(t.bpLocationFailed);
      return;
    }
    setState(() => _here = p);
    unawaited(_search());
  }

  Future<void> _becomeDonor() async {
    final done = await Navigator.of(context).push<bool>(MaterialPageRoute(
        builder: (_) => BloodDonorSetupScreen(initial: _me, config: _cfg)));
    if (done == true && mounted) unawaited(_load());
  }

  Future<void> _newRequest() async {
    final id = await Navigator.of(context).push<int>(MaterialPageRoute(
        builder: (_) => BloodRequestFormScreen(config: _cfg, initialGroup: _group)));
    if (!mounted) return;
    if (id != null) {
      await Navigator.of(context)
          .push(MaterialPageRoute(builder: (_) => BloodRequestDetailScreen(requestId: id)));
    }
    if (mounted) unawaited(_reloadRequests());
  }

  Future<void> _openRequest(Map<String, dynamic> r) async {
    final id = r['id'];
    if (id is! int) return;
    await Navigator.of(context)
        .push(MaterialPageRoute(builder: (_) => BloodRequestDetailScreen(requestId: id)));
    if (mounted) unawaited(_reloadRequests());
  }

  Future<void> _message(Map<String, dynamic> d) async {
    final t = AppLocalizations.of(context);
    final ctrl = TextEditingController(text: t.bpMsgDefault);
    final text = await showAppSheet<String>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => Padding(
        padding: EdgeInsets.fromLTRB(
            Gap.lg, Gap.lg, Gap.lg, Gap.md + MediaQuery.of(ctx).viewInsets.bottom),
        child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Text(t.bpMsgTitle('${d['name'] ?? ''}'), style: Theme.of(ctx).textTheme.titleMedium),
          const SizedBox(height: Gap.xs),
          Text(t.bpMsgPrivacy, style: Theme.of(ctx).textTheme.bodySmall),
          const SizedBox(height: Gap.md),
          TextField(
            key: const ValueKey('bp-msg-field'),
            controller: ctrl,
            minLines: 2,
            maxLines: 5,
            maxLength: 600,
            buildCounter: localCounter,
            decoration: InputDecoration(labelText: t.bpMsgLabel, border: const OutlineInputBorder()),
          ),
          const SizedBox(height: Gap.sm),
          ConstrainedBox(constraints: const BoxConstraints(minHeight: 52),
            child: FilledButton.icon(
              key: const ValueKey('bp-msg-send'),
              onPressed: () => Navigator.pop(ctx, ctrl.text.trim()),
              icon: const Icon(Icons.send_rounded),
              label: Text(t.bpSend),
            ),
          ),
        ]),
      ),
    );
    if (text == null || text.length < 2 || !mounted) return;
    try {
      final r = await _api.bpMessageDonor(d['id'] as int, text);
      if (!mounted) return;
      final th = bpMap(r['thread']);
      if (th['id'] is int) {
        await Navigator.of(context).push(MaterialPageRoute(
            builder: (_) => BloodThreadScreen(threadId: th['id'] as int)));
      } else {
        _snack(bpReason(t, r['reason'] as String?));
      }
    } catch (_) {
      if (mounted) _snack(t.bpErrGeneric);
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return Scaffold(
      appBar: AppBar(
        title: Text(t.hv2TileBloodDonor),
        actions: [
          IconButton(
            key: const ValueKey('bp-threads'),
            tooltip: t.bpMessages,
            onPressed: () => Navigator.of(context)
                .push(MaterialPageRoute(builder: (_) => const BloodThreadsScreen())),
            icon: const Icon(Icons.forum_outlined),
          ),
          // finish1 (owner final 2 Nov): no blood bank list at launch — the
          // section is hidden (the server import tool stays, unused).
        ],
        bottom: TabBar(
          controller: _tabs,
          isScrollable: true,
          tabs: [
            Tab(key: const ValueKey('bp-tab-find'), text: t.bpTabFind),
            Tab(key: const ValueKey('bp-tab-requests'), text: t.bpTabRequests),
            Tab(key: const ValueKey('bp-tab-me'), text: t.bpTabMe),
          ],
        ),
      ),
      // flipready (owner 2 Nov): a floating button covered the empty state's
      // big button on a 360 dp phone / 200% text until the user scrolled. The
      // emergency action now sits in a fixed bar BELOW the list (the body is
      // laid out above it, so it can never cover anything) and the bar keeps
      // clear of the system navigation bar.
      bottomNavigationBar: _loading || _failed || _tabs.index == 0
          ? null
          : DecoratedBox(
              decoration: BoxDecoration(
                color: DsTokens.of(context).card,
                border: Border(top: BorderSide(color: DsTokens.of(context).border)),
              ),
              child: SafeArea(
                top: false,
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.sm),
                  child: DsButton.danger(
                    key: const ValueKey('bp-request-fab'),
                    onPressed: _newRequest,
                    icon: Icons.bloodtype_rounded,
                    label: t.bpRequestCta,
                    expand: true,
                  ),
                ),
              ),
            ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _failed
              ? Center(child: BpError(onRetry: _load, onRequest: _newRequest))
              : TabBarView(controller: _tabs, children: [
                  RefreshIndicator(onRefresh: _search, child: _findTab(context)),
                  RefreshIndicator(onRefresh: _reloadRequests, child: _requestsTab(context)),
                  RefreshIndicator(onRefresh: _load, child: _meTab(context)),
                ]),
    );
  }

  EdgeInsets _pad(BuildContext context) =>
      withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, Gap.xl));

  // ------------------------------------------------------------------ find
  // designv2 (owner's Blood donor layout, 10 Nov): red "Need blood urgently"
  // hero with Send request → blood group 4×2 grid → distance / area →
  // "Available near you now" → My donor card. Same data, same actions.
  Widget _findTab(BuildContext context) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    final text = Theme.of(context).textTheme;
    final districts = bpRows(_cfg, 'districts');
    final radii = ((_cfg['radius_choices'] as List?) ?? const [2, 5, 10, 25]).whereType<int>().toList();
    return ListView(
      padding: _pad(context),
      children: [
        _urgentHero(context),
        DsSectionHeader(t.bpGroupPick),
        _groupGrid(context),
        // gap-quranblood B3: O-/O+/B- donors can also give to B+ — one chip
        if (_group.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(top: Gap.xs),
            child: DsChipRow(children: [
              DsChip(
                key: const ValueKey('bp-compatible'),
                label: t.bpCompatChip(_group),
                selected: _compatible,
                onSelected: (_) {
                  setState(() => _compatible = !_compatible);
                  unawaited(_search());
                },
              ),
            ]),
          ),
        const SizedBox(height: Gap.md),
        DsCard(
          padding: const EdgeInsets.symmetric(vertical: Gap.md),
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Padding(
              padding: Gap.screen,
              child: Text(t.bpRadius, style: text.titleSmall?.copyWith(color: ds.text)),
            ),
            const SizedBox(height: Gap.xs),
            DsChipRow(children: [
              for (final r in radii)
                DsChip(
                  key: ValueKey('bp-r-$r'),
                  label: bpD(context, t.bpKm(r)),
                  selected: _radius == r,
                  onSelected: (_) {
                    setState(() => _radius = r);
                    unawaited(_search());
                  },
                ),
            ]),
            const SizedBox(height: Gap.sm),
            Padding(
              padding: Gap.screen,
              child: Wrap(spacing: Gap.sm, runSpacing: Gap.xs, crossAxisAlignment: WrapCrossAlignment.center, children: [
                DsButton.secondary(
                  key: const ValueKey('bp-here'),
                  onPressed: _useHere,
                  icon: _here != null ? Icons.my_location_rounded : Icons.location_searching_rounded,
                  label: _here != null ? t.bpHereOn : t.bpHere,
                ),
                // designv2: isExpanded — a long district name at 200% text
                // wraps to its own line instead of overflowing the Wrap
                // design-1-batch-d: the district picker is a boxed field with
                // a place icon (it read as plain text before)
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: Gap.md),
                  decoration: BoxDecoration(
                    color: ds.inputFill,
                    border: Border.all(color: ds.border),
                    borderRadius: BorderRadius.circular(DsRadius.button),
                  ),
                  child: Row(children: [
                    Icon(Icons.place_outlined, size: 20, color: ds.muted),
                    const SizedBox(width: Gap.sm),
                    Expanded(
                      child: DropdownButton<String>(
                  key: const ValueKey('bp-district'),
                  isExpanded: true,
                  value: districts.any((d) => d['code'] == _district) ? _district : null,
                  hint: Text(t.bpDistrict),
                  underline: const SizedBox.shrink(),
                  items: [
                    for (final d in districts)
                      DropdownMenuItem(value: '${d['code']}', child: Text('${d['name']}')),
                  ],
                  onChanged: (v) {
                    setState(() {
                      _district = v ?? '';
                      _here = null;
                    });
                    unawaited(_search());
                  },
                ),
                    ),
                  ]),
                ),
              ]),
            ),
          ]),
        ),
        // finish1 (owner final): no "now only" filter — a donor is never
        // hidden; the list is sorted (can donate now, nearest first).
        DsSectionHeader(t.dsBloodNearNow),
        if (_searching) ...[
          DsSkeleton.card(lines: 2),
          const SizedBox(height: Gap.md),
          DsSkeleton.card(lines: 2),
        ],
        if (!_searching && !_searched)
          BpEmpty(
            icon: Icons.travel_explore_rounded,
            title: t.bpFindEmptyTitle,
            steps: [t.bpFindStep1, t.bpFindStep2, t.bpFindStep3],
            cta: t.bpHere,
            ctaKey: const ValueKey('bp-find-cta'),
            onCta: _useHere,
          ),
        // design-1-batch-d: the search error is one DS danger panel (icon,
        // reason, Try again inside) instead of red loose text + a far button
        if (!_searching && _searched && _searchErr != null)
          Container(
            padding: const EdgeInsets.all(Gap.md),
            decoration: BoxDecoration(
              color: ds.dangerBg,
              border: Border.all(color: ds.dangerBorder),
              borderRadius: BorderRadius.circular(DsRadius.card),
            ),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Icon(Icons.error_outline_rounded, color: ds.dangerInk),
                const SizedBox(width: Gap.sm),
                Expanded(
                  child: Text(bpReason(t, _searchErr == 'error' ? null : _searchErr),
                      style: text.bodyMedium?.copyWith(color: ds.dangerInk)),
                ),
              ]),
              const SizedBox(height: Gap.sm),
              // gap-quranblood B5: never a dead end — one tap to try again
              DsButton.secondary(
                key: const ValueKey('bp-search-retry'),
                onPressed: _search,
                icon: Icons.refresh_rounded,
                label: t.bpRetry,
              ),
            ]),
          ),
        if (!_searching && _searched && _searchErr == null && _donors.isEmpty)
          BpEmpty(
            icon: Icons.bloodtype_outlined,
            title: t.bpNoDonors,
            steps: [t.bpNoDonorsStep1, t.bpNoDonorsStep2, t.bpNoDonorsStep3],
            cta: t.bpRequestCta,
            ctaKey: const ValueKey('bp-nodonor-cta'),
            onCta: _newRequest,
          ),
        if (!_searching && _donors.isNotEmpty) ...[
          Semantics(
            key: const ValueKey('bp-counts'),
            liveRegion: true,
            child: Text(
                bpD(context, t.bpListCounts(
                    (_counts['total'] as num?)?.toInt() ?? _donors.length,
                    (_counts['available'] as num?)?.toInt() ?? 0,
                    (_counts['soon'] as num?)?.toInt() ?? 0)),
                style: text.bodyMedium?.copyWith(color: ds.muted)),
          ),
          const SizedBox(height: Gap.sm),
          for (final d in _donors) _donorCard(context, d),
          Text(t.bpDoctorDecides,
              key: const ValueKey('bp-doctor-decides'),
              style: text.bodySmall?.copyWith(fontStyle: FontStyle.italic, color: ds.muted)),
        ],
        DsSectionHeader(t.dsBloodMyCard),
        _myDonorCard(context),
        const SizedBox(height: Gap.md),
        // ownerfix (owner 3 Nov): the old personal list lives here now.
        DsCard(
          padding: EdgeInsets.zero,
          child: DsListRow(
            key: const ValueKey('bp-saved'),
            leading: DsAvatar(child: Icon(Icons.contacts_rounded, color: ds.primaryInk, size: 22)),
            title: t.bsvTitle,
            subtitle: _savedN == null || _savedN == 0
                ? t.bsvTileSub
                : bpD(context, t.bsvCount(_savedN!)),
            trailing: Icon(Icons.chevron_right_rounded, color: ds.muted),
            onTap: _openSaved,
          ),
        ),
        const SizedBox(height: Gap.lg),
        const BpPrivacyCard(),
      ],
    );
  }

  /// The red urgent hero: the most important action comes first.
  Widget _urgentHero(BuildContext context) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    final text = Theme.of(context).textTheme;
    return DsHeroCard(
      danger: true,
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Container(
            width: 48,
            height: 48,
            decoration: BoxDecoration(
              color: ds.onDangerHero.withValues(alpha: 0.18),
              shape: BoxShape.circle,
            ),
            child: Icon(Icons.bloodtype_rounded, color: ds.onDangerHero, size: 28),
          ),
          const SizedBox(width: Gap.md),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(t.dsBloodHeroTitle,
                  style: text.titleLarge?.copyWith(color: ds.onDangerHero)),
              const SizedBox(height: Gap.xxs),
              Text(t.dsBloodHeroSub,
                  style: text.bodyMedium?.copyWith(color: ds.onDangerHeroSoft)),
            ]),
          ),
        ]),
        const SizedBox(height: Gap.md),
        FilledButton.icon(
          key: const ValueKey('bp-hero-request'),
          style: FilledButton.styleFrom(
            backgroundColor: ds.onDangerHero,
            foregroundColor: ds.dangerHero.last,
            minimumSize: const Size(kMinTap, kMinTap + 4),
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(DsRadius.button)),
          ),
          onPressed: _newRequest,
          icon: const Icon(Icons.send_rounded),
          label: Text(t.dsBloodHeroCta, textAlign: TextAlign.center),
        ),
      ]),
    );
  }

  /// Blood group 4 × 2 grid (rows of Expanded cells — grows with the font,
  /// never overflows).
  Widget _groupGrid(BuildContext context) {
    final ds = DsTokens.of(context);
    final text = Theme.of(context).textTheme;
    Widget cell(String g) {
      final on = _group == g;
      return Expanded(
        child: Padding(
          padding: const EdgeInsets.all(Gap.xs),
          child: Semantics(
            selected: on,
            button: true,
            label: AppLocalizations.of(context).bpGroupLabel(g),
            child: DsSurface(
              key: ValueKey('bp-g-$g'),
              padding: const EdgeInsets.symmetric(vertical: Gap.md),
              color: on ? ds.dangerFill : null,
              borderColor: on ? ds.dangerFill : null,
              onTap: () {
                setState(() => _group = on ? '' : g);
                unawaited(_search());
              },
              child: ConstrainedBox(
                constraints: const BoxConstraints(minHeight: kMinTap - Gap.md),
                child: Center(
                  child: ExcludeSemantics(child: FittedBox(fit: BoxFit.scaleDown, child: Text(g, maxLines: 1,
                      style: text.titleLarge?.copyWith(
                        fontWeight: FontWeight.w800,
                        letterSpacing: -0.4,
                        color: on ? ds.onDangerFill : ds.dangerInk,
                      )))),
                ),
              ),
            ),
          ),
        ),
      );
    }

    return Column(children: [
      for (var row = 0; row < 2; row++)
        Row(children: [for (final g in kBloodGroups.skip(row * 4).take(4)) cell(g)]),
    ]);
  }

  /// My donor card: next eligible date, last donation, the listed switch.
  Widget _myDonorCard(BuildContext context) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    final text = Theme.of(context).textTheme;
    final me = _me;
    if (!_isDonor) {
      return DsCard(
        padding: EdgeInsets.zero,
        child: DsListRow(
          key: const ValueKey('bp-find-become'),
          leading: DsAvatar(
              color: ds.dangerInk,
              child: Icon(Icons.volunteer_activism_rounded, color: ds.dangerInk, size: 22)),
          title: me['consented'] == true ? t.bpResume : t.bpBecomeTitle,
          subtitle: t.bpNearNeedsDonor,
          trailing: Icon(Icons.chevron_right_rounded, color: ds.muted),
          onTap: _becomeDonor,
        ),
      );
    }
    final listed = me['available'] == true;
    final eligible = me['eligible'] == true;
    return DsCard(
      key: const ValueKey('bp-my-card'),
      onTap: () => _tabs.animateTo(2),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Row(children: [
          BpGroupBadge('${me['blood_group'] ?? ''}', size: 52),
          const SizedBox(width: Gap.md),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(children: [
                DsStatusDot(color: eligible ? ds.success : ds.muted, pulse: eligible && listed),
                const SizedBox(width: Gap.xs),
                Flexible(
                  child: Text(
                    eligible ? t.dsBloodCanGiveNow : t.bpAgainOn(bpDate(context, me['next_date'] as String?)),
                    style: text.titleSmall?.copyWith(color: eligible ? ds.successInk : ds.text),
                  ),
                ),
              ]),
              if (me['last_donation'] != null)
                Text(t.bpLastOn(bpDate(context, me['last_donation'] as String?)),
                    style: text.bodyMedium?.copyWith(color: ds.muted)),
            ]),
          ),
        ]),
        const Divider(height: Gap.xl),
        MergeSemantics(
          child: Row(children: [
            Expanded(
              child: Text(t.dsBloodListedToggle,
                  style: text.bodyLarge?.copyWith(color: ds.text, fontWeight: FontWeight.w600)),
            ),
            Switch(
              key: const ValueKey('bp-listed-switch'),
              value: listed,
              onChanged: (_) => _toggleAvailable(),
            ),
          ]),
        ),
      ]),
    );
  }

  /// "Available near you now" row: group, first name, area + distance,
  /// status; message (in-app) + call only when the donor made it public.
  /// Never an address.
  Widget _donorCard(BuildContext context, Map<String, dynamic> d) {
    final t = AppLocalizations.of(context);
    final ds = DsTokens.of(context);
    final text = Theme.of(context).textTheme;
    final phone = d['phone'] as String?;
    final km = d['km'];
    final helped = (d['helped'] as num?)?.toInt() ?? 0;
    final area = [
      if ('${d['area_text'] ?? ''}'.isNotEmpty) '${d['area_text']}',
      if ('${d['district_name'] ?? ''}'.isNotEmpty) '${d['district_name']}',
      if (km is int) t.bpAboutKm(km),
    ].join(' · ');
    final hasPhone = phone != null && phone.isNotEmpty;
    return Padding(
      key: ValueKey('bp-donor-${d['id']}'),
      padding: const EdgeInsets.only(bottom: Gap.md),
      child: DsCard(
        padding: const EdgeInsets.all(Gap.md),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            BpGroupBadge('${d['blood_group'] ?? ''}'),
            const SizedBox(width: Gap.md),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('${d['name'] ?? ''}',
                    style: text.titleMedium?.copyWith(color: ds.text)),
                if (d['verified'] == true) const BpVerifiedChip(),
                Row(children: [
                  Icon(Icons.place_outlined, size: 16, color: ds.muted),
                  const SizedBox(width: Gap.xxs),
                  Flexible(
                    child: Text(bpD(context, area),
                        style: text.bodyMedium?.copyWith(color: ds.muted)),
                  ),
                ]),
                if (helped > 0)
                  Text(bpD(context, t.bpHelped(helped)),
                      style: text.bodySmall?.copyWith(color: ds.muted)),
                const SizedBox(height: Gap.xs),
                BpDonorStatus(donor: d),
              ]),
            ),
          ]),
          const SizedBox(height: Gap.sm),
          Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
            DsButton(
              key: ValueKey('bp-donor-msg-${d['id']}'),
              onPressed: () => _message(d),
              icon: Icons.chat_bubble_outline_rounded,
              label: t.bpMessage,
            ),
            if (hasPhone) ...[
              DsButton.secondary(
                key: ValueKey('bp-donor-call-${d['id']}'),
                onPressed: () => bpLaunch(context, 'tel', phone ?? ''),
                icon: Icons.call_rounded,
                label: t.bpCall,
              ),
              DsButton.secondary(
                key: ValueKey('bp-donor-sms-${d['id']}'),
                onPressed: () => bpLaunch(context, 'sms', phone ?? ''),
                icon: Icons.sms_outlined,
                label: t.bpSms,
              ),
            ],
          ]),
          if (!hasPhone)
            Padding(
              padding: const EdgeInsets.only(top: Gap.xs),
              child: Text(t.bpNumberPrivate,
                  style: text.bodySmall?.copyWith(color: ds.muted)),
            ),
        ]),
      ),
    );
  }

  // ------------------------------------------------------------------ requests
  Widget _requestsTab(BuildContext context) {
    final t = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    final mine = bpRows(_reqs, 'mine');
    final near = bpRows(_reqs, 'near');
    return ListView(
      padding: _pad(context),
      children: [
        if (mine.isEmpty && near.isEmpty)
          BpEmpty(
            icon: Icons.bloodtype_rounded,
            title: t.bpReqEmptyTitle,
            steps: [t.bpReqStep1, t.bpReqStep2, t.bpReqStep3],
            cta: t.bpRequestCta,
            ctaKey: const ValueKey('bp-req-empty-cta'),
            onCta: _newRequest,
          ),
        if (mine.isNotEmpty) ...[
          Text(t.bpMine, style: text.titleMedium),
          const SizedBox(height: Gap.sm),
          for (final r in mine) _requestTile(context, r, mine: true),
          const SizedBox(height: Gap.lg),
        ],
        if (near.isNotEmpty) ...[
          Text(t.bpNear, style: text.titleMedium),
          const SizedBox(height: Gap.sm),
          for (final r in near) _requestTile(context, r),
          const SizedBox(height: Gap.lg),
        ],
        if (!_isDonor && near.isEmpty)
          Card(
            margin: EdgeInsets.zero,
            child: ListTile(
              key: const ValueKey('bp-req-become'),
              minVerticalPadding: Gap.md,
              leading: const Icon(Icons.volunteer_activism_rounded),
              title: Text(t.bpBecomeTitle),
              subtitle: Text(t.bpNearNeedsDonor),
              trailing: const Icon(Icons.chevron_right_rounded),
              onTap: _becomeDonor,
            ),
          ),
      ],
    );
  }

  Widget _requestTile(BuildContext context, Map<String, dynamic> r, {bool mine = false}) {
    final t = AppLocalizations.of(context);
    final s = Theme.of(context).colorScheme;
    final n = bpRows(r, 'responders').length;
    final km = r['km'];
    final sub = <String>[
      '${r['hospital'] ?? ''}',
      if ('${r['area_text'] ?? ''}'.isNotEmpty) '${r['area_text']}',
      if (km is int) t.bpAboutKm(km),
    ].join(' · ');
    final status = mine
        ? '${bpStateLabel(t, '${r['state']}')} · ${t.bpResponders(n)}'
        : (r['my_response'] == 'can' ? t.bpYouSaidCan : t.bpNeededBy(bpWhen(context, r['needed_by'] as String?)));
    return Card(
      key: ValueKey('bp-req-${r['id']}'),
      margin: const EdgeInsets.only(bottom: Gap.md),
      child: ListTile(
        minVerticalPadding: Gap.md,
        leading: BpGroupBadge('${r['blood_group'] ?? ''}', size: 44),
        title: Text(bpD(context, t.bpUnits('${r['blood_group']}', r['units'] as int? ?? 1))),
        subtitle: Text(bpD(context, '$sub\n$status')),
        isThreeLine: true,
        trailing: Icon(Icons.chevron_right_rounded, color: s.onSurfaceVariant),
        onTap: () => _openRequest(r),
      ),
    );
  }

  // ------------------------------------------------------------------ me
  Widget _meTab(BuildContext context) {
    final t = AppLocalizations.of(context);
    final me = _me;
    if (!_isDonor) {
      return ListView(padding: _pad(context), children: [
        BpEmpty(
          icon: Icons.volunteer_activism_rounded,
          title: t.bpBecomeLead,
          steps: [t.bpBecomeStep1, t.bpBecomeStep2, t.bpBecomeStep3],
          cta: me['consented'] == true ? t.bpResume : t.bpBecomeTitle,
          ctaKey: const ValueKey('bp-become'),
          onCta: _becomeDonor,
        ),
        const SizedBox(height: Gap.lg),
        const BpPrivacyCard(),
      ]);
    }
    final text = Theme.of(context).textTheme;
    final ver = '${me['verification'] ?? ''}';
    return ListView(padding: _pad(context), children: [
      Card(
        margin: EdgeInsets.zero,
        child: Padding(
          padding: const EdgeInsets.all(Gap.lg),
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Row(children: [
              BpGroupBadge('${me['blood_group'] ?? ''}', size: 56),
              const SizedBox(width: Gap.md),
              Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(me['available'] == true ? t.bpListed : t.bpPaused, style: text.titleMedium),
                  if (me['verified'] == true) const BpVerifiedChip(),
                  Text(bpD(context, [
                    if ('${me['area_text'] ?? ''}'.isNotEmpty) '${me['area_text']}',
                    if ('${me['district_name'] ?? ''}'.isNotEmpty) '${me['district_name']}',
                  ].join(' · '))),
                ]),
              ),
            ]),
            const SizedBox(height: Gap.md),
            BpEligibility(eligible: me['eligible'] == true, nextDate: me['next_date'] as String?),
            if (((me['helped'] as num?)?.toInt() ?? 0) > 0)
              Padding(
                padding: const EdgeInsets.only(top: Gap.xs),
                child: Text(bpD(context, t.bpHelped((me['helped'] as num).toInt())),
                    key: const ValueKey('bp-helped'),
                    style: text.titleSmall),
              ),
            if (me['last_donation'] != null)
              Text(t.bpLastOn(bpDate(context, me['last_donation'] as String?)),
                  style: text.bodySmall),
            const SizedBox(height: Gap.xs),
            Text(bpD(context, t.bpIntervalNote(me['interval_days'] as int? ?? 120)),
                style: text.bodySmall),
          ]),
        ),
      ),
      const SizedBox(height: Gap.md),
      _pushAreaCard(context, me),
      const SizedBox(height: Gap.md),
      ConstrainedBox(
        constraints: const BoxConstraints(minHeight: 52),
        child: FilledButton.icon(
          key: const ValueKey('bp-donated'),
          onPressed: _donatedToday,
          icon: const Icon(Icons.favorite_rounded),
          label: Text(t.bpDonatedToday),
        ),
      ),
      const SizedBox(height: Gap.sm),
      _tile(Icons.edit_rounded, t.bpEdit, _becomeDonor, 'bp-edit'),
      // gap-quranblood B4: the donor always sees whether the number is open
      _tile(me['phone_public'] == true ? Icons.phone_in_talk_rounded : Icons.phone_locked_rounded,
          me['phone_public'] == true ? t.bpMePhoneShown : t.bpMePhoneHidden, _togglePhone, 'bp-me-phone',
          sub: me['phone_public'] == true ? t.bpMePhoneShownSub : t.bpMePhoneHiddenSub),
      _tile(me['available'] == true ? Icons.pause_circle_outline_rounded : Icons.play_circle_outline_rounded,
          me['available'] == true ? t.bpPause : t.bpResumeListing, _toggleAvailable, 'bp-pause',
          sub: me['available'] == true ? t.bpPauseSub : null),
      if (me['verified'] != true)
        _tile(Icons.verified_outlined, ver == 'pending' ? t.bpVerifyPending : t.bpVerifyCta,
            ver == 'pending' ? null : _verify, 'bp-verify',
            sub: ver == 'rejected' ? t.bpVerifyRejected : t.bpVerifySub),
      _tile(Icons.logout_rounded, t.bpLeave, _leave, 'bp-leave', sub: t.bpLeaveSub),
      const SizedBox(height: Gap.lg),
      const BpPrivacyCard(),
    ]);
  }

  /// finish1 (push-area honesty): urgent requests reach a donor by the area
  /// they SAVED — never by where the phone is now (no background location).
  /// Said plainly, with a one-tap "still here" after 180 quiet days.
  Widget _pushAreaCard(BuildContext context, Map<String, dynamic> me) {
    final t = AppLocalizations.of(context);
    final text = Theme.of(context).textTheme;
    final scheme = Theme.of(context).colorScheme;
    final stale = me['details_stale'] == true;
    final area = [
      if ('${me['area_text'] ?? ''}'.isNotEmpty) '${me['area_text']}',
      if ('${me['district_name'] ?? ''}'.isNotEmpty) '${me['district_name']}',
    ].join(' · ');
    return Card(
      key: const ValueKey('bp-push-area'),
      margin: EdgeInsets.zero,
      color: stale ? scheme.tertiaryContainer : null,
      child: Padding(
        padding: const EdgeInsets.all(Gap.lg),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Row(children: [
            Icon(Icons.notifications_active_outlined,
                color: stale ? scheme.onTertiaryContainer : scheme.primary),
            const SizedBox(width: Gap.sm),
            Expanded(child: Text(t.bpPushAreaTitle, style: text.titleSmall)),
          ]),
          const SizedBox(height: Gap.xs),
          Text(bpD(context, area.isEmpty ? '—' : area), style: text.titleMedium),
          if (me['has_point'] == true) Text(t.bpPushAreaPoint, style: text.bodySmall),
          const SizedBox(height: Gap.xs),
          Text(t.bpPushAreaHonest, style: text.bodySmall),
          if (stale) ...[
            const SizedBox(height: Gap.sm),
            Text(bpD(context, t.bpPushAreaStale(bpDate(context, me['details_checked'] as String?))),
                style: text.bodyMedium?.copyWith(fontWeight: FontWeight.w600)),
          ],
          const SizedBox(height: Gap.sm),
          Wrap(spacing: Gap.sm, runSpacing: Gap.xs, children: [
            if (stale)
              FilledButton(
                key: const ValueKey('bp-area-still'),
                style: FilledButton.styleFrom(minimumSize: const Size(48, 48)),
                onPressed: _confirmArea,
                child: Text(t.bpPushAreaStill),
              ),
            OutlinedButton(
              key: const ValueKey('bp-area-update'),
              style: OutlinedButton.styleFrom(minimumSize: const Size(48, 48)),
              onPressed: _becomeDonor,
              child: Text(t.bpPushAreaUpdate),
            ),
          ]),
        ]),
      ),
    );
  }

  Future<void> _confirmArea() async {
    final t = AppLocalizations.of(context);
    try {
      final r = await _api.bpSaveMe({'area_confirmed': true});
      if (!mounted) return;
      _snack(r['ok'] == true ? t.bpPushAreaKept : bpReason(t, r['reason'] as String?));
    } catch (_) {
      if (mounted) _snack(t.bpErrGeneric);
    }
    unawaited(_load());
  }

  Widget _tile(IconData icon, String title, VoidCallback? onTap, String key, {String? sub}) => Card(
        margin: const EdgeInsets.only(bottom: Gap.sm),
        child: ListTile(
          key: ValueKey(key),
          minVerticalPadding: Gap.md,
          leading: Icon(icon),
          title: Text(title),
          subtitle: sub == null ? null : Text(sub),
          trailing: onTap == null ? null : const Icon(Icons.chevron_right_rounded),
          onTap: onTap,
        ),
      );

  Future<void> _donatedToday() async {
    final t = AppLocalizations.of(context);
    // gap-quranblood B8: today, or pick the real day (gave blood 3 days ago)
    final pick = await showAppSheet<String>(
      context: context,
      builder: (ctx) => Padding(
        padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.lg, Gap.lg, Gap.md),
        child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Text(t.bpDonatedConfirmTitle, style: Theme.of(ctx).textTheme.titleMedium),
          const SizedBox(height: Gap.sm),
          Text(t.bpDonatedConfirmBody),
          const SizedBox(height: Gap.lg),
          ConstrainedBox(constraints: const BoxConstraints(minHeight: 52),
            child: FilledButton(
              key: const ValueKey('bp-confirm'),
              onPressed: () => Navigator.pop(ctx, 'today'),
              child: Text(t.bpDonatedToday),
            ),
          ),
          const SizedBox(height: Gap.xs),
          ConstrainedBox(constraints: const BoxConstraints(minHeight: 48),
            child: OutlinedButton(
              key: const ValueKey('bp-donated-other'),
              onPressed: () => Navigator.pop(ctx, 'other'),
              child: Text(t.bpDonatedOtherDay),
            ),
          ),
          TextButton(onPressed: () => Navigator.pop(ctx), child: Text(AppLocalizations.of(ctx).bpCancel)),
        ]),
      ),
    );
    if (pick == null || !mounted) return;
    String? date;
    if (pick == 'other') {
      final now = DateTime.now();
      final picker = widget.pickDate;
      final d = picker != null
          ? await picker(context)
          : await showDatePicker(
              context: context, initialDate: now, firstDate: DateTime(now.year - 1), lastDate: now);
      if (d == null || !mounted) return;
      date = '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';
    }
    try {
      final r = await _api.bpDonated(date);
      if (!mounted) return;
      _snack(r['ok'] == true ? t.bpDonatedThanks : bpReason(t, r['reason'] as String?));
    } catch (_) {
      if (mounted) _snack(t.bpErrGeneric);
    }
    unawaited(_load());
  }

  Future<void> _toggleAvailable() async {
    final t = AppLocalizations.of(context);
    try {
      final r = await _api.bpSaveMe({'available': _me['available'] != true});
      if (!mounted) return;
      if (r['ok'] != true) _snack(bpReason(t, r['reason'] as String?));
    } catch (_) {
      if (mounted) _snack(t.bpErrGeneric);
    }
    unawaited(_load());
  }

  Future<void> _togglePhone() async {
    final t = AppLocalizations.of(context);
    final on = _me['phone_public'] != true;
    if (on) {
      final yes = await bpConfirmPhonePublic(context);
      if (yes != true || !mounted) return;
    }
    try {
      final r = await _api.bpSaveMe({'phone_public': on});
      if (!mounted) return;
      if (r['ok'] != true) _snack(bpReason(t, r['reason'] as String?));
    } catch (_) {
      if (mounted) _snack(t.bpErrGeneric);
    }
    unawaited(_load());
  }

  Future<void> _verify() async {
    final sent = await Navigator.of(context)
        .push<bool>(MaterialPageRoute(builder: (_) => const BloodVerifyScreen()));
    if (sent == true && mounted) unawaited(_load());
  }

  Future<void> _leave() async {
    final t = AppLocalizations.of(context);
    final yes = await _confirm(t.bpLeaveConfirmTitle, t.bpLeaveConfirmBody, t.bpLeave);
    if (yes != true || !mounted) return;
    try {
      await _api.bpLeave();
      if (mounted) _snack(t.bpLeft);
    } catch (_) {
      if (mounted) _snack(t.bpErrGeneric);
    }
    unawaited(_load());
  }

  Future<bool?> _confirm(String title, String body, String ok) => showAppSheet<bool>(
        context: context,
        builder: (ctx) => Padding(
          padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.lg, Gap.lg, Gap.md),
          child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Text(title, style: Theme.of(ctx).textTheme.titleMedium),
            const SizedBox(height: Gap.sm),
            Text(body),
            const SizedBox(height: Gap.lg),
            ConstrainedBox(constraints: const BoxConstraints(minHeight: 52),
              child: FilledButton(
                key: const ValueKey('bp-confirm'),
                onPressed: () => Navigator.pop(ctx, true),
                child: Text(ok),
              ),
            ),
            TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(AppLocalizations.of(ctx).bpCancel)),
          ]),
        ),
      );
}

import '../feature_flags.dart' show FeatureFlags; // feature-flags
import '../account_mode.dart'; // acctmode
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state.dart';
import '../theme.dart';
import '../l10n/app_localizations.dart';
import '../widgets/sidebar_sections.dart';
import 'settings_screen.dart';
import 'ring_checklist_screen.dart' show RingCheckBadge;
import 'plans_screen.dart';
import 'messenger/messenger_home_screen.dart';
import 'assisto_chats_screen.dart';
import '../widgets/robo_id.dart';
import '../widgets/circle_badges.dart';
import '../growth/invite_screen.dart';
import '../halaladz/managed_ui.dart' show ManagedSwitchTile; // hzteam

/// Left sidebar — the app's navigation hub (modern AI-chat style). The main
/// screen is only the chat; everything else lives here.
///
/// Layout (owner-final): the WHOLE drawer is ONE scroll list — nothing pinned
/// below it.
///   TOP of scroll: brand header, "Assisto AI" (-> [AssistoChatsScreen]:
///     New chat + every saved chat; owner order after build 146 replaced the
///     sidebar New-chat button + growing chat list with this one entry),
///     Messages hub quick-link ([MessengerHomeScreen]), search box.
///   SECTIONS: 8 collapsible [SidebarSections] (My Circle, Reminders & Memory,
///     My Account, Family & Safety, Contacts & Profile, Daily Life, Work,
///     Business) — open/closed state is remembered across drawer opens.
///   END of scroll: Settings (In-progress / Connected apps / Battery / Legal
///     live inside it), Plans & points.
class AppDrawer extends StatefulWidget {
  /// Start a fresh HOME chat (used by the chats page's "New chat").
  final VoidCallback? onNewChat;

  /// Reopen a saved HOME conversation on the home screen (chats page rows).
  final void Function(String sessionId)? onOpenHomeChat;

  /// Preview/test seed for the My Circle entry's badges (else the shared
  /// [CircleBadges] state the home screen keeps fresh).
  final CircleBadgeState? debugCircle;
  const AppDrawer(
      {super.key, this.onNewChat, this.onOpenHomeChat, this.debugCircle});

  @override
  State<AppDrawer> createState() => _AppDrawerState();
}

class _AppDrawerState extends State<AppDrawer> {
  final _searchCtrl = TextEditingController();
  String _q = '';

  /// Persisted open/closed state per section id (survives drawer re-opens for
  /// the app session). Defaults to collapsed.
  static final Set<String> _expanded = <String>{};

  // acctmode: the accounts mode (personal / business / both) decides which
  // money/business modules the menu lists; refreshed from the server once per
  // drawer open (cached locally, so the menu is right at once).
  @override
  void initState() {
    super.initState();
    AccountModeController.instance.addListener(_onMode);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) {
        AccountModeController.instance.refresh(context.read<AppState>().api);
      }
    });
  }

  void _onMode() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    AccountModeController.instance.removeListener(_onMode);
    _searchCtrl.dispose();
    super.dispose();
  }

  void _push(WidgetBuilder builder) {
    Navigator.pop(context);
    Navigator.push(context, MaterialPageRoute(builder: builder));
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    context.watch<AppState>();

    final searching = _q.trim().isNotEmpty;
    final sections = SidebarSections.filter(t, _q);
    // m3-circle: root cause of the owner's "circle -> no match": My Circle is
    // the fixed quick-link ABOVE the search box, not a section, so a search
    // for it found nothing and printed "No matching modules". It is now a
    // search result too (label in the current language + English synonyms).
    // feature-flags: My Circle has its own flag (my_circle).
    final circleOn = FeatureFlags.instance.isOn('my_circle');
    final circleHit = circleOn && searching && _matchesCircle(t, _q);

    return Drawer(
      child: Column(children: [
        // ---- brand header ----
        Container(
          width: double.infinity,
          decoration: const BoxDecoration(gradient: Brand.heroDark),
          padding: EdgeInsets.fromLTRB(Gap.lg,
              MediaQuery.of(context).padding.top + Gap.lg, Gap.lg, Gap.lg),
          child: Row(children: [
            _logoMark(44),
            const SizedBox(width: Gap.md),
            Expanded(
              child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('Assisto',
                        style: TextStyle(
                            color: Colors.white,
                            fontSize: 20,
                            fontWeight: FontWeight.w800)),
                    Text(t.tagline,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                            color: Colors.white70, fontSize: 11)),
                  ]),
            ),
          ]),
        ),
        const SizedBox(height: Gap.sm),
        // Profile card REMOVED from the sidebar (OWNER UI FIX v2 §4) — the
        // profile now lives as a card at the top of SettingsScreen and in the
        // Messenger hub-settings. The sidebar opens straight into the quick
        // actions below.
        // ---- Assisto AI (chats page) + My Circle hub quick-link ----
        // ONE entry for all chats: the page has New chat at the top and every
        // saved chat (home + AI) below, so the sidebar never fills up.
        ListTile(
          key: const ValueKey('drawer_assisto_ai'),
          dense: true,
          leading: Icon(Icons.auto_awesome_rounded, color: scheme.primary),
          title: Text(t.aichatTitle,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(fontWeight: FontWeight.w600)),
          subtitle: Text(t.p1ChatsSidebarSub,
              maxLines: 1, overflow: TextOverflow.ellipsis),
          onTap: () {
            // Capture the home hooks before the drawer closes.
            final onNew = widget.onNewChat;
            final onOpen = widget.onOpenHomeChat;
            _push((_) => AssistoChatsScreen(
                onNewHomeChat: onNew, onOpenHomeChat: onOpen));
          },
        ),
        // The ONLY entry point to the Messenger hub (Chats · Updates ·
        // Communities · Calls). Labelled "My Circle" — the old expandable
        // "My Circle" sidebar group is gone; circle management (people,
        // privacy, calls) now lives INSIDE the hub (OWNER UI FIX v2 §1–2).
        // home-circle (owner 26 Oct): same size/style as Assisto AI above —
        // bold title + one-line subtitle — plus the unread pill and the
        // missed-call dot (same counts as the home tile / top bar).
        if (circleOn)
        RoboId(id: 'tl_drawer_my_circle', // tl1: Test Lab Robo target
          child: _circleBadges((b) => ListTile(
                key: const ValueKey('drawer_my_circle'),
                dense: true,
                leading: CircleBadgeDot(
                  missed: b.missed,
                  child: Icon(Icons.diversity_3_rounded, color: scheme.primary),
                ),
                title: Text(t.sidebarMyCircle,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontWeight: FontWeight.w600)),
                subtitle: Text(t.hcDrawerSub,
                    key: const ValueKey('drawer_my_circle_sub'),
                    // wraps only at very large text: never cut off
                    maxLines:
                        MediaQuery.textScalerOf(context).scale(1) > 1.3 ? 3 : 1,
                    overflow: TextOverflow.ellipsis),
                trailing:
                    b.unread > 0 ? CircleUnreadPill(count: b.unread) : null,
                onTap: () => _push((_) => const MessengerHomeScreen()),
              )),
        ),
        // ---- search box ----
        Padding(
          padding: const EdgeInsets.fromLTRB(Gap.md, Gap.xs, Gap.md, Gap.xs),
          child: TextField(
            controller: _searchCtrl,
            onChanged: (v) => setState(() => _q = v),
            decoration: InputDecoration(
              isDense: true,
              prefixIcon: const Icon(Icons.search_rounded, size: 20),
              hintText: t.search,
              suffixIcon: searching
                  ? IconButton(
                      icon: const Icon(Icons.clear_rounded, size: 18),
                      onPressed: () {
                        _searchCtrl.clear();
                        setState(() => _q = '');
                      },
                    )
                  : null,
              border:
                  OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
              contentPadding:
                  const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
            ),
          ),
        ),
        const Divider(height: Gap.md),
        // ---- grouped modules ----
        Expanded(
          child: ListView(
            padding: const EdgeInsets.symmetric(vertical: Gap.xs),
            children: [
              if (circleHit)
                ListTile(
                  key: const ValueKey('drawer_search_my_circle'),
                  leading: Icon(Icons.diversity_3_rounded,
                      color: scheme.onSurfaceVariant),
                  title: Text(t.sidebarMyCircle,
                      style: const TextStyle(fontWeight: FontWeight.w600)),
                  onTap: () => _push((_) => const MessengerHomeScreen()),
                ),
              if (sections.isEmpty && !circleHit)
                Padding(
                  padding: const EdgeInsets.all(24),
                  child: Text(t.sidebarNoResults,
                      textAlign: TextAlign.center,
                      style: TextStyle(color: scheme.onSurfaceVariant)),
                ),
              for (final s in sections)
                // OWNER UI FIX: a group with exactly ONE item is NOT an
                // expandable group — render it as a single direct entry
                // (tap opens that item). Applies to every section now and
                // in future (e.g. Contacts).
                if (s.items.length == 1)
                  // rt1 (reality audit): a SEARCH that narrows a group to one
                  // hit shows that ITEM (its own icon + name, the group as a
                  // hint) — not the group's name, which hid what was found
                  // ("Notes/Tasks" used to show only "Reminders & Memory").
                  _singleEntry(s, searching, scheme, t)
                else
                  ExpansionTile(
                    key: PageStorageKey('sidebar_${s.id}_$searching'),
                    // Searching force-opens matches; otherwise honour the
                    // remembered open/closed state.
                    initiallyExpanded: searching || _expanded.contains(s.id),
                    onExpansionChanged: (open) {
                      if (searching) return;
                      if (open) {
                        _expanded.add(s.id);
                      } else {
                        _expanded.remove(s.id);
                      }
                    },
                    leading: Icon(s.icon, color: scheme.onSurfaceVariant),
                    title: Text(s.title(t),
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(fontWeight: FontWeight.w600)),
                    childrenPadding: const EdgeInsets.only(left: Gap.sm),
                    children: [
                      for (final item in s.items)
                        ListTile(
                          leading: Icon(item.icon,
                              color: scheme.onSurfaceVariant, size: 22),
                          title: Text(item.label(t),
                              maxLines: 2, overflow: TextOverflow.ellipsis),
                          // owner feedback 27 Oct: preview-only entries
                          trailing: item.preview ? const PreviewTag() : null,
                          visualDensity: VisualDensity.compact,
                          onTap: () => _push(item.builder),
                        ),
                    ],
                  ),
              // ---- END of scroll: Settings + Plans & points (moved in
              // from the old pinned bottom; nothing is pinned now) ----
              if (!searching) ...[
                const Divider(height: Gap.md),
                ListTile(
                  // ring-everywhere: warning dot while calls may not ring
                  leading: RingCheckBadge(
                      child: Icon(Icons.settings_rounded,
                          color: scheme.onSurfaceVariant)),
                  title: Text(t.settingsTitle),
                  onTap: () => _push((_) => const SettingsScreen()),
                ),
                // hzteam: act as a managed official profile (HalalAdz Team) /
                // switch back — drawn only for its managers
                const ManagedSwitchTile(),
                ListTile(
                  leading: Icon(Icons.workspace_premium_rounded,
                      color: scheme.onSurfaceVariant),
                  title: Text(t.sidebarPlansPoints),
                  onTap: () => _push((_) => const PlansScreen()),
                ),
                // p5-growth: invite friends (referral) + Founding Members
                ListTile(
                  key: const ValueKey('drawer_invite_friends'),
                  leading: Icon(Icons.card_giftcard_rounded,
                      color: scheme.onSurfaceVariant),
                  title: Text(t.p5InviteTitle),
                  onTap: () => _push((_) => const InviteScreen()),
                ),
                SizedBox(
                    height: MediaQuery.of(context).padding.bottom + Gap.sm),
              ],
            ],
          ),
        ),
      ]),
    );
  }

  Widget _singleEntry(SidebarSection s, bool searching, ColorScheme scheme,
      AppLocalizations t) {
    final item = s.items.first;
    final itemLabel = item.label(t);
    final group = s.title(t);
    final showItem = searching && itemLabel != group;
    return ListTile(
      leading: Icon(showItem ? item.icon : s.icon,
          color: scheme.onSurfaceVariant),
      title: Text(showItem ? itemLabel : group,
          maxLines: 2,
          overflow: TextOverflow.ellipsis,
          style: const TextStyle(fontWeight: FontWeight.w600)),
      subtitle: showItem
          ? Text(group, maxLines: 1, overflow: TextOverflow.ellipsis)
          : null,
      trailing: item.preview ? const PreviewTag() : null,
      onTap: () => _push(item.builder),
    );
  }

  Widget _circleBadges(Widget Function(CircleBadgeState) builder) {
    final seed = widget.debugCircle;
    if (seed != null) return builder(seed);
    return ValueListenableBuilder<CircleBadgeState>(
      valueListenable: CircleBadges.instance.state,
      builder: (_, v, __) => builder(v),
    );
  }

  static const _circleSynonyms = [
    'circle', 'my circle', 'messages', 'messenger', 'chats', 'contacts on',
    'add someone', 'add to my circle', 'friends', 'family chat', 'requests',
  ];

  static bool _matchesCircle(AppLocalizations t, String query) {
    final q = query.trim().toLowerCase();
    if (q.isEmpty) return false;
    if (t.sidebarMyCircle.toLowerCase().contains(q)) return true;
    if (t.m3AddToCircle.toLowerCase().contains(q)) return true;
    return _circleSynonyms.any((s) => s.contains(q) || q.contains(s));
  }

  Widget _logoMark(double size) => ClipRRect(
        borderRadius: BorderRadius.circular(size * 0.24),
        child: Image.asset('assets/branding/new_logo.png',
            width: size, height: size, fit: BoxFit.cover),
      );
}

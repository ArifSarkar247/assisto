import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../ads/ad_placements.dart' show AdExit, AdExitPlacement;
import '../ads/ad_banner_slot.dart' show AdBannerSlot;
import '../l10n/app_localizations.dart';
import '../state.dart';
import '../theme.dart';
import '../widgets/skeleton.dart';
import '../widgets/app_sheet.dart' show withNavBarInset; // lifebar
import '../widgets/guide_data.dart';
import '../widgets/guide_cache.dart'; // rel-40
import '../widgets/safe_open.dart'; // rel-40
import '../widgets/guide_service_card.dart';
import '../widgets/guide_need_sheet.dart';
import '../ds/ds.dart';

/// ADVANCED Government / Service Guide (feature 30, SPEC v2.1 §21).
///
/// Step-by-step how-to guides for real Bangladesh public services (NID,
/// e-passport, birth registration, driving licence, TIN/e-return, land records
/// / porcha, trade licence, utility connections, police clearance, BRTA
/// vehicle registration). Each card carries: process steps, a required-documents
/// checklist, fee, where/office, official link, processing time, common
/// mistakes, a source note and a "verify on the official portal" disclaimer —
/// fees are NEVER invented, always marked verify-on-portal.
///
/// Features: search, category filter, bookmark/save (persisted), offline cache
/// (the whole guide works with no network), and a "what do I need for X" flow.
/// Honest Section-21 states: loading skeleton, empty, error-with-retry, an
/// offline/cached banner, bilingual (all copy via AppLocalizations), WCAG
/// contrast via the theme, and a realistic use scenario (open offline → search
/// "passport" → tap "what do I need" → open official site).
class GuideScreen extends StatefulWidget {
  const GuideScreen({super.key});
  @override
  State<GuideScreen> createState() => _GuideScreenState();
}

class _GuideScreenState extends State<GuideScreen> {
  static const _bookmarkKey = 'guide_bookmarks';
  static const _docsKey = 'guide_docs_v1'; // p3guides: ticked documents

  /// p3guides: service key -> ticked document indexes (kept on the phone).
  Map<String, Set<int>> _ticked = {};

  GuideData? _data;
  bool _loading = true;
  bool _needNet = false; // lifebar: first run offline in Bangla
  bool _error = false;
  bool _fromCache = false; // served from cache / fallback (not a fresh fetch)
  String _query = '';
  String? _category; // null = all
  bool _onlySaved = false;
  Set<String> _saved = {};

  final _searchCtrl = TextEditingController();

  @override
  void initState() {
    super.initState();
    _loadBookmarks();
    _loadTicks();
    _load();
  }

  @override
  void dispose() {
    // OWNER ADS FINAL: leaving after a finished task -> exit placement
    AdExit.maybeShow(AdExitPlacement.estimateAfterFinish);
    _searchCtrl.dispose();
    super.dispose();
  }

  Future<void> _loadBookmarks() async {
    final raw = await Settings.getString(_bookmarkKey);
    if (raw != null && raw.isNotEmpty) {
      _saved = raw.split(',').where((e) => e.isNotEmpty).toSet();
      if (mounted) setState(() {});
    }
  }

  Future<void> _loadTicks() async {
    final raw = await Settings.getString(_docsKey);
    if (raw == null || raw.isEmpty) return;
    try {
      final m = jsonDecode(raw) as Map<String, dynamic>;
      _ticked = {
        for (final e in m.entries)
          e.key: ((e.value as List?) ?? const []).whereType<int>().toSet(),
      };
      if (mounted) setState(() {});
    } catch (_) {}
  }

  Future<void> _toggleDoc(String key, int i) async {
    final set = _ticked.putIfAbsent(key, () => <int>{});
    setState(() {
      if (!set.remove(i)) set.add(i);
    });
    await Settings.setString(_docsKey,
        jsonEncode({for (final e in _ticked.entries) e.key: e.value.toList()}));
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = false;
      _needNet = false;
    });
    final app = context.read<AppState>();
    final api = app.api;
    // rel-40: fresh when the server answers WITH guides; an empty answer never
    // replaces the good copy, and the copy is kept per language — the one the
    // server answers in (the app's Accept-Language)
    final lang = api.lang ?? app.locale?.languageCode ?? 'bn';
    final r = await loadGuide(api.guides, lang);
    if (r.data != null) {
      _data = r.data;
      _fromCache = r.fromCache;
    } else if (mounted &&
        Localizations.localeOf(context).languageCode == 'bn') {
      // lifebar: the bundled fallback is English-only — a Bangla user gets
      // an honest "needs internet once" state instead of English guides.
      _data = null;
      _error = true;
      _needNet = true;
    } else {
      _data = kGuideFallback;
      _fromCache = true;
      if (kGuideFallback.isEmpty) _error = true;
    }
    if (mounted) setState(() => _loading = false);
  }

  Future<void> _toggleBookmark(String key) async {
    setState(() {
      if (!_saved.remove(key)) _saved.add(key);
    });
    await Settings.setString(_bookmarkKey, _saved.join(','));
    if (_saved.contains(key)) {
      AdExit.taskDone(AdExitPlacement.estimateAfterFinish);
    }
  }

  Future<void> _open(String url) async {
    if (url.isEmpty) return;
    // rel-40: a bad link or a phone with no browser never throws (it said
    // nothing before) — the honest "could not open" message instead
    if (!await openExternalSafely(url) && mounted) {
      final tr = AppLocalizations.of(context);
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(tr.guideCouldNotOpen)));
    }
  }

  List<GuideService> get _filtered {
    final d = _data;
    if (d == null) return const [];
    final q = _query.trim().toLowerCase();
    return d.services.where((s) {
      if (_onlySaved && !_saved.contains(s.key)) return false;
      if (_category != null && s.category != _category) return false;
      if (q.isEmpty) return true;
      final hay = [
        s.name,
        s.portal,
        ...s.steps,
        ...s.docs,
        ...s.mistakes,
      ].join(' ').toLowerCase();
      return hay.contains(q);
    }).toList();
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    return Scaffold(
      // banners-everywhere (owner 26 Oct): one bottom banner, Free only
      bottomNavigationBar: const AdBannerSlot(screen: 'guide'),
      appBar: AppBar(title: Text(tr.serviceGuide)),
      body: _loading
          ? const SkeletonList()
          : (_error || _data == null)
              ? StateMessage(
                  icon: Icons.cloud_off_rounded,
                  tint: scheme.error,
                  title: _needNet ? tr.lifebarGuideNeedNetTitle : tr.loadFailed,
                  message: _needNet ? tr.lifebarGuideNeedNetBody : tr.guideErrorBody,
                  action: FilledButton.tonalIcon(
                    onPressed: _load,
                    icon: const Icon(Icons.refresh_rounded),
                    label: Text(tr.retry),
                  ),
                )
              : _buildBody(tr, scheme),
    );
  }

  Widget _buildBody(AppLocalizations tr, ColorScheme scheme) {
    final d = _data!;
    final results = _filtered;
    return Column(children: [
      // ---- search ----
      Padding(
        padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, Gap.sm),
        child: TextField(
          controller: _searchCtrl,
          textInputAction: TextInputAction.search,
          onChanged: (v) => setState(() => _query = v),
          decoration: InputDecoration(
            isDense: true,
            prefixIcon: const Icon(Icons.search_rounded),
            hintText: tr.guideSearchHint,
            suffixIcon: _query.isEmpty
                ? null
                : IconButton(
                    icon: const Icon(Icons.clear_rounded),
                    tooltip: tr.guideClear,
                    onPressed: () {
                      _searchCtrl.clear();
                      setState(() => _query = '');
                    },
                  ),
          ),
        ),
      ),
      // ---- category chips ----
      // lifebar: no fixed 44 px height — chips grow with 200% font
      SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        padding: const EdgeInsets.symmetric(horizontal: Gap.lg),
        child: Row(
          children: [
            _chip(
              label: tr.guideAll,
              selected: _category == null && !_onlySaved,
              onTap: () => setState(() {
                _category = null;
                _onlySaved = false;
              }),
              scheme: scheme,
            ),
            _chip(
              label: tr.guideSaved,
              icon: Icons.bookmark_rounded,
              selected: _onlySaved,
              onTap: () => setState(() {
                _onlySaved = !_onlySaved;
                if (_onlySaved) _category = null;
              }),
              scheme: scheme,
            ),
            for (final c in d.categories)
              _chip(
                label: c.name,
                icon: guideCatMeta(c.key).icon,
                selected: _category == c.key,
                onTap: () => setState(() {
                  _onlySaved = false;
                  _category = _category == c.key ? null : c.key;
                }),
                scheme: scheme,
              ),
          ],
        ),
      ),
      // ---- offline / cache banner (honest) ----
      if (_fromCache)
        DsOfflineStrip(
          label: tr.guideOfflineBanner,
          retryLabel: context.watch<AppState>().online ? tr.retry : null,
          onRetry: _load,
        ),
      // ---- results ----
      Expanded(
        child: results.isEmpty
            ? _emptyState(tr, scheme)
            : RefreshIndicator(
                onRefresh: _load,
                child: ListView(
                  padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.xl)),
                  children: [
                    // top-level verify disclaimer, always visible
                    _DisclaimerStrip(
                      text: d.disclaimer.isEmpty ? tr.guideDisclaimer : d.disclaimer,
                      scheme: scheme,
                    ),
                    const SizedBox(height: Gap.sm),
                    for (final s in results)
                      Padding(
                        padding: const EdgeInsets.only(bottom: Gap.sm),
                        child: GuideServiceCard(
                          service: s,
                          bookmarked: _saved.contains(s.key),
                          onToggleBookmark: () => _toggleBookmark(s.key),
                          onOpenLink: _open,
                          onWhatDoINeed: () =>
                              showGuideNeedSheet(context, s, onOpenLink: _open),
                          initiallyExpanded:
                              results.length == 1 && _query.isNotEmpty,
                          checkedDocs: _ticked[s.key] ?? const {},
                          onToggleDoc:
                              s.key.isEmpty ? null : (i) => _toggleDoc(s.key, i),
                        ),
                      ),
                  ],
                ),
              ),
      ),
    ]);
  }

  Widget _emptyState(AppLocalizations tr, ColorScheme scheme) {
    final searching = _query.isNotEmpty || _category != null || _onlySaved;
    return LayoutBuilder(
      builder: (_, c) => SingleChildScrollView(
        physics: const AlwaysScrollableScrollPhysics(),
        child: ConstrainedBox(
          constraints: BoxConstraints(minHeight: c.maxHeight),
          child: StateMessage(
            icon: _onlySaved
                ? Icons.bookmark_border_rounded
                : (searching ? Icons.search_off_rounded : Icons.description_rounded),
            title: _onlySaved
                ? tr.guideNoSavedTitle
                : (searching ? tr.guideNoResultsTitle : tr.guideWelcomeTitle),
            message: _onlySaved
                ? tr.guideNoSavedBody
                : (searching ? tr.guideNoResultsBody : tr.guideWelcomeBody),
            action: searching
                ? FilledButton.tonalIcon(
                    onPressed: () {
                      _searchCtrl.clear();
                      setState(() {
                        _query = '';
                        _category = null;
                        _onlySaved = false;
                      });
                    },
                    icon: const Icon(Icons.clear_all_rounded),
                    label: Text(tr.guideClearFilters),
                  )
                : null,
          ),
        ),
      ),
    );
  }

  Widget _chip({
    required String label,
    required bool selected,
    required VoidCallback onTap,
    required ColorScheme scheme,
    IconData? icon,
  }) {
    return Padding(
      padding: const EdgeInsets.only(right: Gap.sm),
      child: ChoiceChip(
        selected: selected,
        onSelected: (_) => onTap(),
        avatar: icon == null
            ? null
            : Icon(icon,
                size: 17,
                color: selected ? scheme.ds.primaryInk : scheme.ds.muted),
        label: Text(label),
      ),
    );
  }
}

/// design-1-batch-c: a soft box with an "info" mark and upright text —
/// before: a green "verified" tick (it said the opposite: please verify) and
/// slanted Bangla, which is hard to read.
class _DisclaimerStrip extends StatelessWidget {
  final String text;
  final ColorScheme scheme;
  const _DisclaimerStrip({required this.text, required this.scheme});
  @override
  Widget build(BuildContext context) {
    final ds = scheme.ds;
    return Container(
      padding: const EdgeInsets.all(Gap.sm + Gap.xxs),
      decoration: BoxDecoration(
        color: ds.cardAlt,
        borderRadius: BorderRadius.circular(DsRadius.card),
        border: Border.all(color: ds.border),
      ),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Padding(
          padding: const EdgeInsets.only(top: 2),
          child: Icon(Icons.info_outline_rounded, size: 16, color: ds.primaryInk),
        ),
        const SizedBox(width: Gap.sm),
        Expanded(
          child: Text(text, style: AType.bodySmall.copyWith(color: ds.text)),
        ),
      ]),
    );
  }
}

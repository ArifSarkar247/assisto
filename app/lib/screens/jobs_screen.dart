import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../ads/ad_banner_slot.dart' show AdBannerSlot;
import '../l10n/app_localizations.dart';
import '../state.dart';
import '../theme.dart';
import '../widgets/skeleton.dart';
import '../widgets/jobs_store.dart';
import '../widgets/jobs_card.dart';
import '../widgets/jobs_filters.dart';
import '../widgets/jobs_detail.dart';
import '../services/error_kind.dart' show honestFailText; // qa2
import '../widgets/subs_common.dart' show fmtInt;
import '../ds/ds.dart';
import '../feature_gates.dart' show kJobsFeedConnected; // f6
import '../widgets/app_sheet.dart' show withNavBarInset; // lifebar
import '../widgets/local_digits.dart'; // lifebar
import '../feature_flags.dart'; // p2career
import 'career/job_find_screen.dart'; // p2career
import '../widgets/num_input.dart'; // savesweep

/// Job Hunter — ADVANCED (feature 37, SPEC v2.1 §21). Three tabs:
///   • Discover — curated sample feed + search/filters + salary insight, with an
///     honest "connect a source" banner (we NEVER scrape; live jobs arrive only
///     via an official API / owner-provided feed, key-gated server-side).
///   • Saved — bookmarked jobs, offline-capable (local store).
///   • Tracker — the applied pipeline (matched→saved→applied→interview→offer/
///     rejected) with dates, notes, reminders and interview prep.
///
/// All AI (CV tailoring, cover-letter draft) is MOCK + key-gated via the
/// existing api.jobTailor. NEVER auto-applies. Zero Bangla literals (ARB only).
class JobsScreen extends StatefulWidget {
  const JobsScreen({super.key});
  @override
  State<JobsScreen> createState() => _JobsScreenState();
}

class _JobsScreenState extends State<JobsScreen> {
  static bool _scrollTabs(BuildContext context) =>
      MediaQuery.textScalerOf(context).scale(1) > 1.2 ||
      Localizations.localeOf(context).languageCode == 'bn';

  List<Map<String, dynamic>> _jobs = [];
  Set<String> _saved = {};
  bool _loading = true, _error = false;
  Object? _failCause; // qa2: why it failed (5xx = our server, not the internet)
  JobFilter _filter = JobFilter();
  final _search = TextEditingController();

  /// Discovery feed is NOT connected to a live source yet → curated sample +
  /// honest banner. A real feed is key-gated server-side (official API / owner
  /// feed); flip this when that endpoint is wired. We never scrape.
  /// f6: while it is not connected, the made-up sample openings are NOT
  /// shown (no showpieces) — Discover lists only the user's own jobs.
  static const bool _feedConnected = kJobsFeedConnected;

  /// Curated sample openings — only when a real feed is connected.
  static List<Map<String, dynamic>> get _samples =>
      _feedConnected ? kSampleJobs : const <Map<String, dynamic>>[];

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() { _loading = true; _error = false; });
    try {
      _jobs = await context.read<AppState>().api.listItems('jobs');
      _saved = await JobsLocal.savedIds();
    } catch (e) {
      // offline / token issue — keep any saved bookmarks working
      _saved = await JobsLocal.savedIds();
      if (_jobs.isEmpty) {
        _error = true;
        _failCause = e;
      }
    }
    if (mounted) setState(() => _loading = false);
  }

  Future<void> _toggleSave(String id) async {
    await JobsLocal.toggleSaved(id);
    final s = await JobsLocal.savedIds();
    if (mounted) setState(() => _saved = s);
  }

  /// lifebar: the form now captures the fields the filters and the salary
  /// insight read (category, type, experience, location, monthly salary) —
  /// before, any filter hid every user job. Errors are reported, never thrown.
  Future<void> _add(AppLocalizations tr) async {
    final title = TextEditingController();
    final company = TextEditingController();
    final location = TextEditingController();
    final salary = TextEditingController();
    final jd = TextEditingController();
    String cat = '', type = '', exp = '';
    bool titleMissing = false;
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(builder: (ctx, setD) {
        DropdownButtonFormField<String> dd(String label, String value,
                List<String> keys, String Function(String) lbl, void Function(String) on) =>
            DropdownButtonFormField<String>(
              initialValue: value.isEmpty ? null : value,
              isExpanded: true,
              decoration: InputDecoration(labelText: label),
              items: [
                for (final k in keys)
                  DropdownMenuItem(value: k, child: Text(lbl(k), overflow: TextOverflow.ellipsis)),
              ],
              onChanged: (v) => setD(() => on(v ?? '')),
            );
        return AlertDialog(
          scrollable: true,
          title: Text(tr.addJob),
          content: Column(mainAxisSize: MainAxisSize.min, children: [
            TextField(
                controller: title,
                decoration: InputDecoration(
                    labelText: tr.title,
                    errorText: titleMissing ? tr.lbWJobsTitleRequired : null)),
            TextField(controller: company, decoration: InputDecoration(labelText: tr.company)),
            dd(tr.jobsFilterCategory, cat, kCategories, (k) => jobsCatLabel(tr, k), (v) => cat = v),
            dd(tr.jobsFilterType, type, kJobTypes, (k) => jobsTypeLabel(tr, k), (v) => type = v),
            dd(tr.jobsFilterExperience, exp, kExperience, (k) => jobsExpLabel(tr, k), (v) => exp = v),
            TextField(controller: location, decoration: InputDecoration(labelText: tr.lbWJobsLocation)),
            TextField(
                controller: salary,
                keyboardType: TextInputType.number,
                decoration: InputDecoration(
                    labelText: tr.lbWJobsSalary, helperText: tr.lbWJobsSalaryHelp, helperMaxLines: 2)),
            TextField(controller: jd, maxLines: 4, decoration: InputDecoration(labelText: tr.jobDescription)),
          ]),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(tr.cancel)),
            FilledButton(
                onPressed: () {
                  if (title.text.trim().isEmpty) {
                    setD(() => titleMissing = true);
                    return;
                  }
                  Navigator.pop(ctx, true);
                },
                child: Text(tr.add)),
          ],
        );
      }),
    );
    if (ok != true || !mounted) return;
    // e2e-27-34: a salary typed on a Bangla keyboard was stripped to nothing by a
    // Latin-only filter -> the salary was silently lost
    final sal = parseIntInput(salary.text.replaceAll(RegExp('[^0-9\u09E6-\u09EF]'), ''));
    await _post({
      'title': title.text.trim(),
      'company': company.text.trim(),
      'jd': jd.text.trim(),
      if (cat.isNotEmpty) 'category': cat,
      if (type.isNotEmpty) 'job_type': type,
      if (exp.isNotEmpty) 'experience': exp,
      if (location.text.trim().isNotEmpty) 'location': location.text.trim(),
      if (sal != null && sal > 0) 'salary': sal,
    }, tr);
  }

  /// e2e-27-34: a job added with no network was lost with the dialog; the
  /// failure now keeps the typed job and offers Try again (saved once).
  Future<void> _post(Map<String, dynamic> body, AppLocalizations tr) async {
    final messenger = ScaffoldMessenger.of(context);
    try {
      await context.read<AppState>().api.createItem('jobs', body);
      messenger
        ..clearSnackBars()
        ..showSnackBar(SnackBar(content: Text(tr.lbWJobsAdded)));
      await _load();
    } catch (_) {
      messenger
        ..clearSnackBars()
        ..showSnackBar(SnackBar(
            key: const ValueKey('jh-add-failed'),
            duration: const Duration(seconds: 30),
            content: Text(tr.lbWJobsAddFailed),
            action: SnackBarAction(label: tr.retry, onPressed: () => _post(body, tr))));
    }
  }

  /// lifebar: ids may come back as int, num or String.
  static int _idOf(Object? v) =>
      v is int ? v : (v is num ? v.toInt() : int.tryParse('$v') ?? 0);

  void _openFilters(AppLocalizations tr) async {
    final r = await JobsFilterSheet.show(context, _filter);
    if (r != null) setState(() => _filter = r);
  }

  /// Discovery = curated sample ∪ user-added server jobs (both searchable).
  List<Map<String, dynamic>> get _discover {
    final f = JobFilter(
      query: _search.text, category: _filter.category, location: _filter.location,
      jobType: _filter.jobType, experience: _filter.experience,
      minSalary: _filter.minSalary, maxSalary: _filter.maxSalary,
    );
    final all = [
      ..._samples.map((j) => {...j, 'source': kSampleSource}),
      ..._jobs,
    ];
    return all.where(f.matches).toList();
  }

  List<Map<String, dynamic>> get _savedList {
    final all = [..._samples, ..._jobs];
    return all.where((j) => _saved.contains('${j['id']}')).toList();
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    return DefaultTabController(
      length: 3,
      child: Scaffold(
        // banners-everywhere (owner 26 Oct): one bottom banner, Free only
        bottomNavigationBar: const AdBannerSlot(screen: 'jobs'),
        appBar: AppBar(
          title: Text(tr.jobHunter),
          actions: [
            IconButton(
              icon: Badge(
                isLabelVisible: _filter.isActive,
                label: Text(ld(context, _filter.activeCount)),
                child: const Icon(Icons.tune_rounded),
              ),
              tooltip: tr.jobsFiltersTitle,
              onPressed: () => _openFilters(tr),
            ),
          ],
          bottom: TabBar(
              // large font or the longer Bangla labels (the tracker tab):
              // scroll instead of cutting a tab label
              isScrollable: _scrollTabs(context),
              tabAlignment: _scrollTabs(context) ? TabAlignment.start : null,
              tabs: [
            Tab(child: Text(tr.jobsTabDiscover, maxLines: 1, softWrap: false, overflow: TextOverflow.ellipsis)),
            Tab(child: Text(tr.jobsTabSaved, maxLines: 1, softWrap: false, overflow: TextOverflow.ellipsis)),
            Tab(child: Text(tr.jobsTabTracker, maxLines: 1, softWrap: false, overflow: TextOverflow.ellipsis)),
          ]),
        ),
        floatingActionButton: FloatingActionButton.extended(
            onPressed: () => _add(tr), icon: const Icon(Icons.add_rounded), label: Text(tr.job)),
        body: _loading
            ? const SkeletonList()
            : _error
                ? StateMessage(
                    icon: Icons.cloud_off_rounded,
                    tint: scheme.error,
                    title: tr.loadFailed,
                    message: honestFailText(tr, _failCause, otherwise: tr.jobsOfflineSavedHint),
                    action: FilledButton.tonalIcon(
                        onPressed: _load, icon: const Icon(Icons.refresh_rounded), label: Text(tr.retry)))
                : TabBarView(children: [
                    _discoverTab(tr, scheme),
                    _savedTab(tr, scheme),
                    _trackerTab(tr, scheme),
                  ]),
      ),
    );
  }

  // ----- Discover ---------------------------------------------------------
  Widget _findJobsCard(AppLocalizations tr, ColorScheme scheme) => Padding(
        padding: const EdgeInsets.fromLTRB(Gap.md, 0, Gap.md, Gap.sm),
        child: Material(
          color: scheme.primaryContainer,
          borderRadius: BorderRadius.circular(12),
          child: InkWell(
            borderRadius: BorderRadius.circular(12),
            onTap: () async {
              await Navigator.of(context).push(MaterialPageRoute(builder: (_) => const JobFindScreen()));
              if (mounted) await _load();
            },
            child: ConstrainedBox(
              constraints: const BoxConstraints(minHeight: 48),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.sm),
                child: Row(children: [
                  Icon(Icons.travel_explore_rounded, color: scheme.onPrimaryContainer),
                  const SizedBox(width: Gap.sm),
                  Expanded(
                    child: Text(tr.crrJobsFindEntry,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: AType.bodyMedium.copyWith(color: scheme.onPrimaryContainer, fontWeight: FontWeight.w600)),
                  ),
                  Icon(Icons.chevron_right_rounded, color: scheme.onPrimaryContainer),
                ]),
              ),
            ),
          ),
        ),
      );

  Widget _discoverTab(AppLocalizations tr, ColorScheme scheme) {
    final list = _discover;
    final insight = salaryInsight(list, category: _filter.category);
    return Column(children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.md, Gap.sm),
        child: TextField(
          controller: _search,
          onChanged: (_) => setState(() {}),
          decoration: InputDecoration(
            hintText: tr.jobsSearchHint,
            prefixIcon: const Icon(Icons.search_rounded),
            suffixIcon: _search.text.isEmpty
                ? null
                : IconButton(tooltip: MaterialLocalizations.of(context).clearButtonTooltip, icon: const Icon(Icons.close_rounded),
                    onPressed: () => setState(() => _search.clear())),
            border: const OutlineInputBorder(),
            isDense: true,
          ),
        ),
      ),
      // p2career: real jobs from legal sources (flag career_plus)
      if (FeatureFlags.instance.isOn('career_plus'))
        _findJobsCard(tr, scheme)
      else if (!_feedConnected)
        _sourceBanner(tr, scheme),
      if (insight != null) _salaryInsight(tr, scheme, insight),
      Expanded(
        child: list.isEmpty
            ? SingleChildScrollView(
                child: StateMessage(
                    icon: Icons.search_off_rounded,
                    title: tr.jobsNoResultsTitle,
                    message: _filter.isActive || _search.text.isNotEmpty
                        ? tr.jobsNoResultsFilterHint
                        : tr.lbWJobsDiscoverEmpty,
                    // lifebar: a real next step, not just a line
                    action: _filter.isActive || _search.text.isNotEmpty
                        ? FilledButton.tonalIcon(
                            onPressed: () => setState(() {
                                  _filter = JobFilter();
                                  _search.clear();
                                }),
                            icon: const Icon(Icons.filter_alt_off_rounded),
                            label: Text(tr.lbWJobsClearFilters))
                        : FilledButton.icon(
                            onPressed: () => _add(tr),
                            icon: const Icon(Icons.add_rounded),
                            label: Text(tr.addJob))),
              )
            : RefreshIndicator(
                onRefresh: _load,
                child: ListView.builder(
                  padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.md, 0, Gap.md, 88)),
                  itemCount: list.length,
                  itemBuilder: (_, i) {
                    final j = list[i];
                    final id = '${j['id']}';
                    return JobsCard(
                      job: j,
                      saved: _saved.contains(id),
                      onToggleSave: () => _toggleSave(id),
                      onTap: () => JobsDetailSheet.show(context, j,
                          isServerJob: _idOf(j['id']) > 0, onChanged: _load),
                    );
                  },
                ),
              ),
      ),
    ]);
  }

  Widget _sourceBanner(AppLocalizations tr, ColorScheme scheme) => Container(
        margin: const EdgeInsets.symmetric(horizontal: Gap.md),
        padding: const EdgeInsets.all(Gap.md),
        decoration: BoxDecoration(
          color: scheme.tertiaryContainer,
          borderRadius: BorderRadius.circular(Radii.md),
        ),
        child: Row(children: [
          Icon(Icons.rss_feed_rounded, size: 20, color: scheme.onTertiaryContainer),
          const SizedBox(width: Gap.sm),
          Expanded(child: Text(tr.f6JobsNoFeedBanner,
              style: AType.bodySmall.copyWith(color: scheme.onTertiaryContainer, height: 1.3))),
        ]),
      );

  /// qa1: thousands separators + locale digits for the salary insight line.
  String _n(dynamic v) => v is num ? fmtInt(context, v.round()) : '${v ?? ''}';

  Widget _salaryInsight(AppLocalizations tr, ColorScheme scheme, Map<String, dynamic> ins) => Container(
        margin: const EdgeInsets.fromLTRB(Gap.md, Gap.sm, Gap.md, 0),
        padding: const EdgeInsets.all(Gap.md),
        decoration: BoxDecoration(
          color: scheme.surfaceContainerHighest.withValues(alpha: 0.5),
          borderRadius: BorderRadius.circular(Radii.md),
        ),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Icon(Icons.payments_rounded, size: 18, color: scheme.primary),
            const SizedBox(width: Gap.sm),
            Text(tr.jobsSalaryInsight,
                style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w700, color: scheme.onSurface)),
          ]),
          const SizedBox(height: Gap.xs),
          // NB: generated signature order is (median, min, max, count) even
          // though the rendered string reads "min – median – max". Pass values
          // in the SIGNATURE order so each placeholder gets its intended value
          // and the range reads ascending (min ≤ median ≤ max).
          Text(tr.jobsSalaryRange(_n(ins['median']), _n(ins['min']), _n(ins['max']), _n(ins['count'])),
              style: AType.bodyMedium.copyWith(color: scheme.onSurface)),
          Text(tr.jobsSalarySourceNote,
              style: AType.bodySmall.copyWith(color: scheme.ds.muted)),
        ]),
      );

  // ----- Saved ------------------------------------------------------------
  Widget _savedTab(AppLocalizations tr, ColorScheme scheme) {
    final list = _savedList;
    if (list.isEmpty) {
      return SingleChildScrollView(
        child: StateMessage(
          icon: Icons.bookmark_border_rounded,
          title: tr.jobsNoSavedTitle,
          message: tr.lbWJobsSavedEmpty,
          action: Builder(
              builder: (c) => FilledButton.tonalIcon(
                  onPressed: () => DefaultTabController.of(c).animateTo(0),
                  icon: const Icon(Icons.explore_rounded),
                  label: Text(tr.jobsTabDiscover))),
        ),
      );
    }
    return ListView.builder(
      padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.md, 88)),
      itemCount: list.length,
      itemBuilder: (_, i) {
        final j = list[i];
        final id = '${j['id']}';
        return JobsCard(
          job: j,
          saved: true,
          onToggleSave: () => _toggleSave(id),
          onTap: () => JobsDetailSheet.show(context, j,
              isServerJob: _idOf(j['id']) > 0, onChanged: _load),
        );
      },
    );
  }

  // ----- Tracker ----------------------------------------------------------
  Widget _trackerTab(AppLocalizations tr, ColorScheme scheme) {
    if (_jobs.isEmpty) {
      return StateMessage(
        icon: Icons.work_outline_rounded,
        title: tr.noJobsYet,
        message: tr.addAJobDescriptionI,
        action: DsButton(
          onPressed: () => _add(tr),
          icon: Icons.add_rounded,
          label: tr.addJob),
      );
    }
    // group by pipeline stage for a kanban-ish read
    final byStage = <String, List<Map<String, dynamic>>>{};
    for (final j in _jobs) {
      byStage.putIfAbsent((j['status'] ?? kStageMatched).toString(), () => []).add(j);
    }
    final order = [...kPipeline, kStageRejected, kStageWithdrawn];
    return ListView(
      padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.md, Gap.md, Gap.md, 88)),
      children: [
        Padding(
          padding: const EdgeInsets.only(bottom: Gap.sm, left: Gap.xs),
          child: Text(tr.iNeverAutoApplyYou,
              style: AType.bodySmall.copyWith(color: scheme.ds.muted)),
        ),
        for (final stage in order)
          if ((byStage[stage] ?? []).isNotEmpty) ...[
            Padding(
              padding: const EdgeInsets.fromLTRB(Gap.xs, Gap.sm, Gap.xs, Gap.sm),
              child: Row(children: [
                StageBadge(status: stage),
                const SizedBox(width: Gap.sm),
                Text(ld(context, byStage[stage]!.length),
                    style: AType.bodyMedium.copyWith(color: scheme.ds.muted, fontWeight: FontWeight.w700)),
              ]),
            ),
            for (final j in byStage[stage]!)
              JobsCard(
                job: j,
                saved: _saved.contains('${j['id']}'),
                onToggleSave: () => _toggleSave('${j['id']}'),
                onTap: () => JobsDetailSheet.show(context, j, isServerJob: true, onChanged: _load),
              ),
          ],
      ],
    );
  }
}

import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../ads/ad_banner_slot.dart';
import '../api.dart' show ApiClient;
import '../l10n/app_localizations.dart';
import '../services/error_kind.dart' show honestFailText;
import '../state.dart';
import '../ds/ds.dart';
import '../theme.dart';
import '../widgets/app_sheet.dart' show withNavBarInset;
import '../widgets/local_digits.dart';
import '../widgets/skeleton.dart';
import 'lp2/lp_companion.dart';
import 'lp2/lp_data.dart';
import 'lp2/lp_engine.dart' show bandText;
import 'lp2/lp_life.dart';
import 'lp2/lp_mock.dart';
import 'lp2/teach/teach_api.dart' show TeachApi, kLpIeltsPrep;
import 'lp2/teach/teach_path_screen.dart' show TeachEntryScreen;
import 'lp2/lp_track.dart';
import 'lp2/lp_vocab.dart';

/// LANGUAGE PARTNER V2 — Start (owner-approved screen 1, 9 Nov).
///
/// Today goal + streak · IELTS card · Life English card · Going abroad chips ·
/// Other languages chips. Same drawer entry and class name as before; the old
/// flash-card decks are replaced by the vocabulary trainer (lp2/lp_vocab.dart).
/// Life English and vocabulary are bundled (offline); mocks come from
/// /lp/mocks (owner_actions/LANGUAGE_PARTNER_API.md).
/// English course card (owner mockup 78 — YES, inbox 028): ON. Its own course
/// card right under today's goal, so a beginner finds it first. A build can
/// still switch it off with --dart-define=LP_EN_COURSE=false.
const bool kLpEnglishCourseEntry = bool.fromEnvironment('LP_EN_COURSE', defaultValue: true);

/// The English course card's level badge from the levels the server offers
/// (live levels, in order): "A1", "A1–A2", … — "A1" when nothing is known yet.
String lpCourseLevelBadge(List<String> levels) {
  final l = levels.where((x) => x.trim().isNotEmpty).toList();
  if (l.isEmpty) return 'A1';
  return l.length == 1 ? l.first : '${l.first}–${l.last}';
}

class LanguagePartnerScreen extends StatefulWidget {
  /// null = [kLpEnglishCourseEntry]; tests and the gallery can force it.
  final bool? showEnglishCourse;
  /// null = [kLpIeltsPrep] (OFF until mockup 79 is approved); tests and the gallery can force it.
  final bool? showIeltsPrep;

  /// The English course's live levels; null = from the server (/lp/teach/catalog). Tests and the gallery can force it.
  @visibleForTesting
  final List<String>? enCourseLevels;
  const LanguagePartnerScreen({super.key, this.showEnglishCourse, this.showIeltsPrep, this.enCourseLevels});
  @override
  State<LanguagePartnerScreen> createState() => _LanguagePartnerScreenState();
}

class _LanguagePartnerScreenState extends State<LanguagePartnerScreen> {
  LpProgress _p = LpProgress.empty;
  bool _loading = true;
  Object? _fail;
  List<String>? _enLevels; // live English course levels from the teaching engine

  @override
  void initState() {
    super.initState();
    _load();
    unawaited(LpContent.refresh(context.read<AppState>().api));
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _fail = null;
    });
    final api = context.read<AppState>().api;
    try {
      _p = await LpProgress.load(api);
    } catch (e) {
      _fail = e;
    }
    if (widget.enCourseLevels == null) unawaited(_loadEnLevels(api));
    if (mounted) setState(() => _loading = false);
  }

  /// The English course badge ("A1", "A1–A2") from the live levels; never blocks
  /// the screen and keeps "A1" on any error.
  Future<void> _loadEnLevels(ApiClient api) async {
    try {
      final c = await TeachApi(api).catalog();
      for (final x in (c['courses'] as List? ?? const [])) {
        if (x is Map && x['lang'] == 'en') {
          final levels = [for (final l in (x['levels'] as List? ?? const [])) if (l is Map) '${l['id']}'];
          if (mounted) setState(() => _enLevels = levels);
        }
      }
    } catch (_) {}
  }

  Future<void> _open(Widget w) async {
    await Navigator.of(context).push(MaterialPageRoute(builder: (_) => w));
    if (mounted) unawaited(_load());
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    if (_loading) {
      return Scaffold(appBar: AppBar(title: Text(tr.lpTitle)), body: const SkeletonList());
    }
    return Scaffold(
      // owner 10 Nov PART B: Free users only, allowlisted, no space without a fill
      bottomNavigationBar: const AdBannerSlot(screen: 'lp_home'),
      appBar: AppBar(title: Text(tr.lpTitle)),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, Gap.xxl)),
          children: [
            if (_fail != null)
              DsCard(
                padding: EdgeInsets.zero,
                child: ListTile(
                  leading: Icon(Icons.cloud_off_rounded, color: DsTokens.of(context).dangerInk),
                  title: Text(honestFailText(tr, _fail, otherwise: tr.lp2ProgressOffline)),
                  trailing: TextButton(onPressed: _load, child: Text(tr.retry)),
                ),
              ),
            _GoalCard(p: _p, onVocab: () => _open(const LpVocabScreen())),
            const SizedBox(height: Gap.md),
            // English A1 course (teaching engine) — its own course card, mockup 78 (YES, inbox 028)
            if (widget.showEnglishCourse ?? kLpEnglishCourseEntry) ...[
              _BigCard(
                key: const Key('lp2-en-course'),
                icon: Icons.school_rounded,
                colour: Brand.purple,
                title: tr.lp2EnglishCourse,
                badge: lpCourseLevelBadge(widget.enCourseLevels ?? _enLevels ?? const []),
                body: tr.lp2EnglishCourseBody,
                actions: [
                  (
                    tr.lp2LifeStart,
                    Icons.play_arrow_rounded,
                    () => _open(TeachEntryScreen(lang: 'en', title: tr.lp2EnglishCourse, fallbackTracks: const [])),
                  ),
                ],
              ),
              const SizedBox(height: Gap.md),
            ],
            _BigCard(
              key: const Key('lp2-ielts'),
              icon: Icons.school_rounded,
              colour: Brand.blue,
              title: tr.lp2IeltsTitle,
              body: tr.lp2IeltsBody,
              extra: _p.lastMock == null
                  ? null
                  : tr.lp2LastMock(ld(context, bandText(((_p.lastMock!['overall'] as num?) ?? 0).toDouble()))),
              actions: [
                (tr.lp2MockTests, Icons.timer_rounded, () => _open(const LpIeltsHub())),
                (tr.lp2BookCompanion, Icons.menu_book_rounded, () => _open(const LpCompanionScreen())),
                // IELTS-style preparation course (teaching engine, course "iel") — mockup 79, hidden until the owner's yes
                if (widget.showIeltsPrep ?? kLpIeltsPrep)
                  (
                    tr.lp2IeltsPrepCourse,
                    Icons.school_rounded,
                    () => _open(TeachEntryScreen(lang: 'iel', title: tr.lp2IeltsPrepCourse, fallbackTracks: const [])),
                  ),
              ],
            ),
            const SizedBox(height: Gap.md),
            _BigCard(
              key: const Key('lp2-life'),
              icon: Icons.record_voice_over_rounded,
              colour: Brand.green,
              title: tr.lp2LifeTitle,
              body: tr.lp2LifeBody,
              extra: () {
                final done = _p.days.where((d) => '${d['kind']}'.startsWith('life:')).map((d) => d['kind']).toSet().length;
                return done == 0 ? null : tr.lp2LifeDone(ld(context, done));
              }(),
              actions: [
                (tr.lp2LifeStart, Icons.play_arrow_rounded, () => _open(const LpLifeListScreen())),
              ],
            ),
            const SizedBox(height: Gap.lg),
            _ChipGroup(
              key: const Key('lp2-abroad'),
              title: tr.lp2AbroadTitle,
              chips: [
                (kLpAbroadChips[0], tr.lp2AbroadJapan),
                (kLpAbroadChips[1], tr.lp2AbroadKorea),
                (kLpAbroadChips[2], tr.lp2AbroadGermany),
                (kLpAbroadChips[3], tr.lp2AbroadGulf),
              ],
            ),
            const SizedBox(height: Gap.md),
            _ChipGroup(
              key: const Key('lp2-other'),
              title: tr.lp2OtherLangTitle,
              chips: [
                (kLpOtherChips[0], tr.lp2LangChineseHsk),
                (kLpOtherChips[1], tr.lp2LangFrenchA1),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _GoalCard extends StatelessWidget {
  final LpProgress p;
  final VoidCallback onVocab;
  const _GoalCard({required this.p, required this.onVocab});
  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    final done = p.minutesToday;
    final s = p.streak;
    final reached = done >= kLpDailyGoalMin;
    // design2: today's goal + streak is the soft hero (most important first)
    return DsHeroCard(
      key: const Key('lp2-goal'),
      padding: const EdgeInsets.all(Gap.lg),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Row(children: [
            Icon(Icons.flag_rounded, color: scheme.primary),
            const SizedBox(width: Gap.sm),
            Expanded(
                child: Text(tr.lp2GoalTitle,
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700))),
            Icon(Icons.local_fire_department_rounded,
                color: s.current > 0 ? Brand.warning : scheme.ds.muted),
            const SizedBox(width: Gap.xs),
            Text(tr.lp2Streak(ld(context, s.current)), style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w700)),
          ]),
          const SizedBox(height: Gap.md),
          ClipRRect(
            borderRadius: BorderRadius.circular(6),
            child: LinearProgressIndicator(
              value: (done / kLpDailyGoalMin).clamp(0.0, 1.0),
              minHeight: 10,
              color: reached ? DsTokens.of(context).success : DsTokens.of(context).primary,
              backgroundColor: scheme.ds.cardHighest,
            ),
          ),
          const SizedBox(height: Gap.sm),
          Text(
              reached
                  ? tr.lp2GoalDone
                  : tr.lp2GoalMin(ld(context, done), ld(context, kLpDailyGoalMin)),
              style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
          if (s.best > 0)
            Text(tr.lp2StreakBest(ld(context, s.best)), style: AType.bodySmall.copyWith(color: scheme.ds.muted)),
          const SizedBox(height: Gap.sm),
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: FilledButton.tonalIcon(
              key: const Key('lp2-vocab'),
              style: FilledButton.styleFrom(minimumSize: const Size(kMinTap, kMinTap)),
              onPressed: onVocab,
              icon: const Icon(Icons.style_rounded),
              label: Text(tr.lp2VocabOpen),
            ),
          ),
        ]),
    );
  }
}

class _BigCard extends StatelessWidget {
  final IconData icon;
  final Color colour;
  final String title, body;
  final String? extra;
  final String? badge; // level badge next to the title (e.g. "A1")
  final List<(String, IconData, VoidCallback)> actions;
  const _BigCard(
      {super.key,
      required this.icon,
      required this.colour,
      required this.title,
      required this.body,
      this.extra,
      this.badge,
      required this.actions});
  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    // design2: alive DS card (lifts on press), icon in a tinted bubble
    return DsSurface(
      onTap: actions.first.$3,
      padding: const EdgeInsets.all(Gap.lg),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Row(children: [
              Container(
                width: 48,
                height: 48,
                decoration: BoxDecoration(
                  color: colour.withValues(alpha: DsTokens.of(context).isDark ? 0.22 : 0.12),
                  borderRadius: BorderRadius.circular(DsRadius.card),
                ),
                child: Icon(icon, color: Brand.onTint(context, colour)),
              ),
              const SizedBox(width: Gap.md),
              Expanded(
                child: Text(title,
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w700)),
              ),
              if (badge != null)
                Container(
                  key: const Key('lp2-level-badge'),
                  padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xs),
                  decoration: BoxDecoration(
                    color: colour.withValues(alpha: DsTokens.of(context).isDark ? 0.22 : 0.12),
                    borderRadius: BorderRadius.circular(DsRadius.chip),
                  ),
                  child: Text(badge!,
                      style: AType.labelLarge.copyWith(fontWeight: FontWeight.w800, color: Brand.onTint(context, colour))),
                ),
            ]),
            const SizedBox(height: Gap.sm),
            Text(body, style: AType.bodyMedium.copyWith(color: scheme.ds.muted, height: 1.4)),
            if (extra != null) ...[
              const SizedBox(height: Gap.sm),
              Text(extra!, style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w700, color: Brand.onTint(context, colour))),
            ],
            const SizedBox(height: Gap.md),
            Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
              for (final (i, a) in actions.indexed)
                i == 0
                    ? FilledButton.icon(
                        style: FilledButton.styleFrom(minimumSize: const Size(kMinTap, kMinTap)),
                        onPressed: a.$3,
                        icon: Icon(a.$2),
                        label: Text(a.$1))
                    : OutlinedButton.icon(
                        style: OutlinedButton.styleFrom(minimumSize: const Size(kMinTap, kMinTap)),
                        onPressed: a.$3,
                        icon: Icon(a.$2),
                        label: Text(a.$1)),
            ]),
          ]),
    );
  }
}

/// Going-abroad / other-language chips (lpfinish): each opens that language's
/// REAL course — syllabus, weekly lessons taught from Bangla and practice tests
/// in the public exam format (lp2/lp_track.dart). One course = one chip.
class _ChipGroup extends StatelessWidget {
  final String title;
  final List<(LpTrackChip, String)> chips;
  const _ChipGroup({super.key, required this.title, required this.chips});

  @override
  Widget build(BuildContext context) => Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Text(title, style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
        const SizedBox(height: Gap.sm),
        Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
          for (final (chip, label) in chips)
            ActionChip(
              key: ValueKey('lp2-chip-${chip.id}'),
              avatar: Icon(chip.icon, size: 18),
              label: Text(label),
              materialTapTargetSize: MaterialTapTargetSize.padded,
              // lpteach: German opens the teaching-engine course when a level is live
              onPressed: () => Navigator.of(context).push(MaterialPageRoute(
                  builder: (_) => chip.id == 'de'
                      ? TeachEntryScreen(lang: 'de', title: label, fallbackTracks: chip.tracks)
                      : LpTrackScreen(title: label, tracks: chip.tracks))),
            ),
        ]),
      ]);
}

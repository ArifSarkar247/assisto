/// lpteach — COURSE PATH (approved design, owner inbox 006): the level's
/// step path from zero — units, lessons in order (done / now / locked),
/// each unit's test — with today's goal and the streak on top. Lessons open
/// one after another; the server decides what is open, never the phone.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../ds/ds.dart';
import '../../../l10n/app_localizations.dart';
import '../../../state.dart';
import '../../../theme.dart';
import '../../../widgets/local_digits.dart';
import '../lp_track.dart' show LpTrackScreen;
import 'quran/qs_review_screen.dart';
import 'teach_api.dart';
import 'teach_lesson_screen.dart';
import 'teach_test_screen.dart';

/// Entry from the Language Partner chip: opens the teaching-engine course when
/// the server has a LIVE level for [lang] (complete + validated), otherwise
/// the existing weekly track ([fallbackTracks]) — never an empty screen.
class TeachEntryScreen extends StatefulWidget {
  final String lang;
  final String title;
  final List<String> fallbackTracks;
  const TeachEntryScreen({super.key, required this.lang, required this.title, required this.fallbackTracks});
  @override
  State<TeachEntryScreen> createState() => _TeachEntryScreenState();
}

class _TeachEntryScreenState extends State<TeachEntryScreen> {
  List<String>? _levels;
  bool _done = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final c = await TeachApi(context.read<AppState>().api).catalog();
      for (final course in tList(c['courses'])) {
        if (course['lang'] == widget.lang) {
          _levels = [for (final l in tList(course['levels'])) '${l['id']}'];
        }
      }
    } catch (_) {
      _levels = null;
    }
    if (mounted) setState(() => _done = true);
  }

  @override
  Widget build(BuildContext context) {
    if (!_done) return const Scaffold(body: Center(child: CircularProgressIndicator()));
    final lv = _levels;
    if (lv == null || lv.isEmpty) return LpTrackScreen(title: widget.title, tracks: widget.fallbackTracks);
    return TeachPathScreen(lang: widget.lang, level: lv.first, levels: lv);
  }
}

class TeachPathScreen extends StatefulWidget {
  final String lang;
  final String level;
  final List<String> levels;
  const TeachPathScreen({super.key, this.lang = 'de', this.level = 'A1', this.levels = const []});

  @override
  State<TeachPathScreen> createState() => _TeachPathScreenState();
}

class _TeachPathScreenState extends State<TeachPathScreen> {
  late String _level = widget.level;
  Map<String, dynamic>? _p;
  Object? _err;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _err = null;
    });
    try {
      final r = await TeachApi(context.read<AppState>().api).path(widget.lang, _level);
      _p = r;
    } catch (e) {
      _err = e;
    }
    if (mounted) setState(() => _loading = false);
  }

  Future<void> _open(Map<String, dynamic> lesson) async {
    await Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => TeachLessonScreen(lessonId: '${lesson['id']}', title: tl(context, lesson['title'])),
      ),
    );
    if (mounted) _load();
  }

  Future<void> _test(Map<String, dynamic> unit) async {
    await Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => TeachTestScreen(unitId: '${unit['id']}', title: tl(context, unit['title'])),
      ),
    );
    if (mounted) _load();
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final p = _p;
    final name = p == null ? '' : tl(context, tMap(p['course'])['name']);
    final lvName = p == null ? null : tMap(tMap(p['course'])['level_names'])[_level];
    // quranshikhi: a short title that never clips ("Quran Shikhi · Qaida"); the
    // level's full name is on its chip below
    final title = p == null
        ? tr.ltCourseTitle
        : lvName != null
        ? tr.qsPathTitle(name, tl(context, lvName).split(' — ').first)
        : tr.ltPathTitle(name, _level);
    return Scaffold(
      appBar: AppBar(title: Text(title, key: const Key('lt-path-title'), maxLines: 2, softWrap: true)),
      body: _loading && p == null
          ? const Center(child: CircularProgressIndicator())
          : _err != null && p == null
          ? Padding(
              padding: Gap.screen,
              child: DsEmptyState(
                icon: Icons.school_outlined,
                title: teachError(tr, _err!),
                actionKey: const Key('lt-retry'),
                actionLabel: tr.ltRetry,
                onAction: _load,
              ),
            )
          : RefreshIndicator(onRefresh: _load, child: _body(context, p!)),
    );
  }

  Widget _body(BuildContext context, Map<String, dynamic> p) {
    final tr = AppLocalizations.of(context);
    final units = tList(p['units']);
    // quranshikhi: the Quran course (Arabic script) names its levels, adds
    // review / mistakes / goal on top and uses Quran wording; no ads.
    final quran = tMap(p['course'])['script'] == 'arabic';
    final names = tMap(tMap(p['course'])['level_names']);
    var total = 0, done = 0;
    for (final u in units) {
      for (final l in tList(u['lessons'])) {
        total++;
        if (l['state'] == 'done') done++;
      }
    }
    return ListView(
      key: const Key('lt-path'),
      padding: Gap.screen,
      children: [
        if (widget.levels.length > 1) ...[
          Wrap(
            spacing: Gap.sm,
            children: [
              for (final lv in widget.levels)
                ChoiceChip(
                  key: ValueKey('lt-level-$lv'),
                  label: Text(names[lv] != null ? tl(context, names[lv]) : lv),
                  selected: lv == _level,
                  onSelected: (_) {
                    if (lv == _level) return;
                    setState(() {
                      _level = lv;
                      _p = null;
                    });
                    _load();
                  },
                ),
            ],
          ),
          const SizedBox(height: Gap.md),
        ],
        _Header(summary: tMap(p['summary']), gates: tMap(p['gates']), done: done, total: total, level: _level),
        if (quran) ...[
          const SizedBox(height: Gap.md),
          QsPathTools(lang: widget.lang, summary: tMap(p['summary']), onChanged: _load),
        ],
        const SizedBox(height: Gap.lg),
        for (final u in units) ...[
          _UnitBlock(unit: u, quran: quran, onLesson: _open, onTest: () => _test(u)),
          const SizedBox(height: Gap.lg),
        ],
        Padding(
          padding: const EdgeInsets.symmetric(vertical: Gap.sm),
          child: Text(
            tl(context, p['practice_label']),
            style: AType.bodySmall.copyWith(color: Theme.of(context).colorScheme.ds.muted),
          ),
        ),
        Text(
          tl(context, {'bn': tMap(p['audio'])['licence_bn'], 'en': tMap(p['audio'])['licence_en']}),
          style: AType.bodySmall.copyWith(color: Theme.of(context).colorScheme.ds.muted),
        ),
        const SizedBox(height: Gap.xl),
        Text(
          quran ? tr.qsHonestLine : tr.ltHonestLine,
          style: AType.bodySmall.copyWith(color: Theme.of(context).colorScheme.ds.muted),
        ),
        const SizedBox(height: Gap.xxl),
      ],
    );
  }
}

class _Header extends StatelessWidget {
  final Map<String, dynamic> summary;
  final Map<String, dynamic> gates;
  final int done;
  final int total;
  final String level;
  const _Header({
    required this.summary,
    required this.gates,
    required this.done,
    required this.total,
    required this.level,
  });

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final goal = tInt(summary['goal'], 20);
    final today = tInt(summary['today']);
    final streak = tInt(summary['streak']);
    final free = gates['free_lessons_left_today'];
    return DsHeroCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            tr.ltLevelProgress(ld(context, done), ld(context, total)),
            style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700, color: t.text),
          ),
          const SizedBox(height: Gap.sm),
          ClipRRect(
            borderRadius: BorderRadius.circular(6),
            child: LinearProgressIndicator(
              minHeight: 8,
              value: total == 0 ? 0 : done / total,
              semanticsLabel: tr.ltLevelProgress(ld(context, done), ld(context, total)),
            ),
          ),
          const SizedBox(height: Gap.md),
          Wrap(
            spacing: Gap.sm,
            runSpacing: Gap.sm,
            children: [
              _Stat(
                icon: Icons.local_fire_department_rounded,
                color: Brand.warning,
                text: tr.ltStreakDays(ld(context, streak)),
              ),
              _Stat(
                icon: summary['met_today'] == true ? Icons.check_circle_rounded : Icons.flag_rounded,
                color: summary['met_today'] == true ? Brand.success : Brand.info,
                text: tr.ltGoalToday(ld(context, today), ld(context, goal)),
              ),
              if (free is num)
                _Stat(
                  icon: Icons.lock_clock_rounded,
                  color: Brand.info,
                  text: tr.ltFreeLeft(ld(context, free.toInt())),
                ),
            ],
          ),
        ],
      ),
    );
  }
}

class _Stat extends StatelessWidget {
  final IconData icon;
  final Color color;
  final String text;
  const _Stat({required this.icon, required this.color, required this.text});
  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xs),
    decoration: BoxDecoration(color: color.withValues(alpha: 0.14), borderRadius: BorderRadius.circular(20)),
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 18, color: Brand.onTint(context, color)),
        const SizedBox(width: Gap.xs),
        Flexible(
          child: Text(
            text,
            style: AType.labelLarge.copyWith(fontWeight: FontWeight.w700, color: Brand.onTint(context, color)),
          ),
        ),
      ],
    ),
  );
}

class _UnitBlock extends StatelessWidget {
  final Map<String, dynamic> unit;
  final bool quran;
  final void Function(Map<String, dynamic>) onLesson;
  final VoidCallback onTest;
  const _UnitBlock({required this.unit, required this.onLesson, required this.onTest, this.quran = false});

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final lessons = tList(unit['lessons']);
    final test = tMap(unit['test']);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          tr.ltUnitN(ld(context, tInt(unit['unit'])), tl(context, unit['title'])),
          style: AType.titleMedium.copyWith(fontWeight: FontWeight.w800, color: t.text),
        ),
        const SizedBox(height: Gap.xs),
        Text(tl(context, unit['can_do']), style: AType.bodyMedium.copyWith(color: t.muted)),
        const SizedBox(height: Gap.sm),
        for (var i = 0; i < lessons.length; i++)
          _Node(
            key: ValueKey('lt-lesson-${lessons[i]['id']}'),
            icon: quran ? qsKindIcon('${lessons[i]['kind']}') : teachKindIcon('${lessons[i]['kind']}'),
            title: tl(context, lessons[i]['title']),
            subtitle: tr.ltLessonSub(
              quran ? qsKindName(tr, '${lessons[i]['kind']}') : teachKindName(tr, '${lessons[i]['kind']}'),
              ld(context, tInt(lessons[i]['items'])),
            ),
            state: '${lessons[i]['state']}',
            last: false,
            onTap: () => onLesson(lessons[i]),
          ),
        _Node(
          key: ValueKey('lt-test-${unit['id']}'),
          icon: Icons.fact_check_rounded,
          title: tr.ltUnitTest,
          subtitle: test['state'] == 'passed'
              ? tr.ltTestPassed(ld(context, tInt(test['best_pct'])))
              : tr.ltTestSub(ld(context, tInt(test['questions'])), ld(context, tInt(test['pass_pct'], 60))),
          state: test['state'] == 'passed' ? 'done' : '${test['state']}',
          last: true,
          onTap: onTest,
        ),
      ],
    );
  }
}

/// One step on the path: a round marker on a vertical line + title. Done =
/// green tick, now = filled brand circle with a Start button, locked = lock.
class _Node extends StatelessWidget {
  final IconData icon;
  final String title;
  final String subtitle;
  final String state; // done | open | started | locked
  final bool last;
  final VoidCallback onTap;
  const _Node({
    super.key,
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.state,
    required this.last,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final locked = state == 'locked';
    final done = state == 'done';
    final now = state == 'open' || state == 'started';
    final fill = done
        ? Brand.success
        : now
        ? t.primary
        : t.cardHighest;
    final ink = done || now ? t.onPrimary : t.muted;
    return Semantics(
      button: !locked,
      label:
          '$title. $subtitle. ${done
              ? tr.ltStateDone
              : now
              ? tr.ltStateNow
              : tr.ltStateLocked}',
      excludeSemantics: true,
      child: InkWell(
        onTap: locked
            ? () => ScaffoldMessenger.of(context)
                ..clearSnackBars()
                ..showSnackBar(SnackBar(content: Text(tr.ltLockedHint)))
            : onTap,
        borderRadius: BorderRadius.circular(12),
        child: IntrinsicHeight(
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              SizedBox(
                width: 52,
                child: Column(
                  children: [
                    Container(
                      width: 44,
                      height: 44,
                      margin: const EdgeInsets.only(top: Gap.xs),
                      decoration: BoxDecoration(
                        color: fill,
                        shape: BoxShape.circle,
                        border: now ? Border.all(color: t.primarySoft, width: 4) : null,
                      ),
                      child: Icon(
                        done
                            ? Icons.check_rounded
                            : locked
                            ? Icons.lock_rounded
                            : icon,
                        color: ink,
                        size: 22,
                      ),
                    ),
                    if (!last) Expanded(child: Container(width: 3, color: done ? Brand.success : t.border)),
                  ],
                ),
              ),
              const SizedBox(width: Gap.sm),
              Expanded(
                child: Padding(
                  padding: const EdgeInsets.symmetric(vertical: Gap.sm),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        title,
                        style: AType.bodyLarge.copyWith(
                          fontWeight: now ? FontWeight.w800 : FontWeight.w600,
                          color: locked ? t.muted : t.text,
                        ),
                      ),
                      Text(subtitle, style: AType.bodySmall.copyWith(color: t.muted)),
                      if (now) ...[
                        const SizedBox(height: Gap.xs),
                        DsButton(
                          label: state == 'started' ? tr.ltContinue : tr.ltStart,
                          icon: Icons.play_arrow_rounded,
                          onPressed: onTap,
                        ),
                      ],
                      const SizedBox(height: Gap.sm),
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

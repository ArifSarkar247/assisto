/// lpteach — PRACTICE EXAM (mockup 62): the level's own practice exam in the
/// public level format (listening, reading, writing, speaking), module by
/// module with its real timer, graded on the server. Writing and speaking
/// get a rule-based ESTIMATE and say so. "Practice exam — not official" on
/// every screen; the practice certificate only after a real pass. No ads.
library;

import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../api.dart' show ApiException;
import '../../../ds/ds.dart';
import '../../../l10n/app_localizations.dart';
import '../../../state.dart';
import '../../../theme.dart';
import '../../../widgets/local_digits.dart';
import '../../../widgets/voice_input.dart';
import '../../learn_cert_screen.dart' show courseResult;
import '../lp_ui.dart' show LpHoldToSpeak;
import 'teach_api.dart';
import 'teach_question.dart';

String teachModuleName(AppLocalizations tr, String skill) => switch (skill) {
  'listening' => tr.ltKindListening,
  'reading' => tr.ltKindReading,
  'writing' => tr.ltKindWriting,
  _ => tr.ltKindSpeaking,
};

class TeachExamScreen extends StatefulWidget {
  final String examId;
  const TeachExamScreen({super.key, required this.examId});

  @override
  State<TeachExamScreen> createState() => _TeachExamScreenState();
}

class _TeachExamScreenState extends State<TeachExamScreen> {
  Map<String, dynamic>? _s;
  Object? _err;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      _s = await TeachApi(context.read<AppState>().api).exam(widget.examId);
      _err = null;
    } catch (e) {
      _err = e;
    }
    if (mounted) setState(() {});
  }

  Future<void> _start(Map<String, dynamic> m) async {
    final tr = AppLocalizations.of(context);
    try {
      final run = await TeachApi(context.read<AppState>().api).examStart(widget.examId, '${m['id']}');
      if (!mounted) return;
      await Navigator.of(context).push(MaterialPageRoute(builder: (_) => TeachExamModuleScreen(run: run, lang: ltLangOf(widget.examId))));
      if (mounted) _load();
    } catch (e) {
      if (!mounted) return;
      final premium = e is ApiException && e.reason == 'premium';
      ScaffoldMessenger.of(context)
        ..clearSnackBars()
        ..showSnackBar(SnackBar(content: Text(premium ? tr.ltExamWeekUsed : teachError(tr, e))));
    }
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final s = _s;
    return Scaffold(
      appBar: AppBar(title: Text(s == null ? tr.ltPracticeExam : tl(context, s['title']))),
      body: s == null
          ? (_err == null
                ? const Center(child: CircularProgressIndicator())
                : Padding(
                    padding: Gap.screen,
                    child: DsEmptyState(icon: Icons.error_outline_rounded, title: teachError(tr, _err!)),
                  ))
          : ListView(
              key: const Key('lt-exam'),
              padding: Gap.screen,
              children: [
                DsHeroCard(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        tl(context, s['label']),
                        style: AType.bodyMedium.copyWith(color: t.text, fontWeight: FontWeight.w600),
                      ),
                      const SizedBox(height: Gap.sm),
                      Text(
                        s['total_pct'] == null
                            ? tr.ltExamHow(ld(context, tInt(s['pass_pct'], 60)))
                            : tr.ltExamTotal(ld(context, tInt(s['total_pct'])), ld(context, tInt(s['pass_pct'], 60))),
                        key: const Key('lt-exam-total'),
                        style: AType.titleMedium.copyWith(fontWeight: FontWeight.w800, color: t.text),
                      ),
                      if (s['open'] != true) ...[
                        const SizedBox(height: Gap.xs),
                        Text(tr.ltExamLocked, style: AType.bodyMedium.copyWith(color: t.muted)),
                      ],
                      if (s['free_modules_left_week'] is num) ...[
                        const SizedBox(height: Gap.xs),
                        Text(
                          tr.ltExamFreeLeft(ld(context, tInt(s['free_modules_left_week']))),
                          style: AType.bodySmall.copyWith(color: t.muted),
                        ),
                      ],
                    ],
                  ),
                ),
                const SizedBox(height: Gap.md),
                for (final m in tList(s['modules']))
                  Padding(
                    padding: const EdgeInsets.only(bottom: Gap.sm),
                    child: DsCard(
                      key: ValueKey('lt-exam-mod-${m['id']}'),
                      onTap: s['open'] == true ? () => _start(m) : null,
                      child: Row(
                        children: [
                          Icon(teachKindIcon('${m['skill']}'), color: t.primary),
                          const SizedBox(width: Gap.sm),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  teachModuleName(tr, '${m['skill']}'),
                                  style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700, color: t.text),
                                ),
                                Text(
                                  tr.ltExamModuleSub(
                                    ld(context, tInt(m['minutes'])),
                                    ld(context, tInt(m['parts'])),
                                    ld(context, tInt(m['questions'])),
                                  ),
                                  style: AType.bodySmall.copyWith(color: t.muted),
                                ),
                              ],
                            ),
                          ),
                          if (m['best_pct'] != null)
                            Text(
                              tr.ltScorePct(ld(context, tInt(m['best_pct']))),
                              style: AType.titleMedium.copyWith(fontWeight: FontWeight.w800, color: t.text),
                            )
                          else
                            Icon(s['open'] == true ? Icons.chevron_right_rounded : Icons.lock_rounded, color: t.muted),
                        ],
                      ),
                    ),
                  ),
                if (s['passed'] == true) ...[
                  const SizedBox(height: Gap.sm),
                  DsCard(
                    tone: DsTone.success,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          tr.ltExamPassed,
                          style: AType.titleMedium.copyWith(fontWeight: FontWeight.w800, color: t.text),
                        ),
                        const SizedBox(height: Gap.xs),
                        DsButton(
                          key: const Key('lt-exam-cert'),
                          label: tr.ltPracticeCertificate,
                          icon: Icons.workspace_premium_rounded,
                          // the SERVER's signed offer (learn_cert.offer_for_result) — the
                          // claim sheet confirms the name; nothing is issued without it
                          onPressed: tMap(s['certificate']).isEmpty
                              ? null
                              : () {
                                  final c = tMap(s['certificate']);
                                  courseResult(
                                    context,
                                    course: '${c['course']}',
                                    level: '${c['level']}',
                                    score: c['score'] as num?,
                                    token: '${c['token'] ?? ''}',
                                  );
                                },
                        ),
                      ],
                    ),
                  ),
                ],
                const SizedBox(height: Gap.md),
                Text(tl(context, s['practice_label']), style: AType.bodySmall.copyWith(color: t.muted)),
                const SizedBox(height: Gap.xl),
              ],
            ),
    );
  }
}

class TeachExamModuleScreen extends StatefulWidget {
  final Map<String, dynamic> run;
  final String lang; // course language (the exam id's prefix): the phone voice / speech locale
  const TeachExamModuleScreen({super.key, required this.run, this.lang = 'de'});

  @override
  State<TeachExamModuleScreen> createState() => _TeachExamModuleScreenState();
}

class _TeachExamModuleScreenState extends State<TeachExamModuleScreen> {
  final Map<String, Object?> _answers = {};
  final Map<String, bool> _bangla = {}; // IELTS-style: Bangla help open per task
  final Map<String, TextEditingController> _texts = {};
  late final DateTime _end = DateTime.now().add(Duration(minutes: tInt(widget.run['minutes'], 20)));
  Timer? _tick;
  Map<String, dynamic>? _res;
  bool _busy = false;
  VoiceDictation? _voice;

  bool get _speaking => widget.run['skill'] == 'speaking';

  @override
  void initState() {
    super.initState();
    _tick = Timer.periodic(const Duration(seconds: 1), (_) {
      if (!mounted) return;
      if (_res == null && DateTime.now().isAfter(_end) && !_busy) {
        _submit(timeUp: true);
      } else {
        setState(() {});
      }
    });
  }

  @override
  void dispose() {
    _tick?.cancel();
    for (final c in _texts.values) {
      c.dispose();
    }
    _voice?.dispose();
    super.dispose();
  }

  TextEditingController _ctl(String id) => _texts.putIfAbsent(id, TextEditingController.new);

  Future<void> _submit({bool timeUp = false}) async {
    setState(() => _busy = true);
    final answers = <String, dynamic>{
      for (final e in _answers.entries)
        if (e.value != null) e.key: e.value,
      for (final e in _texts.entries)
        if (e.value.text.trim().isNotEmpty) e.key: e.value.text,
    };
    try {
      _res = await TeachApi(context.read<AppState>().api).examSubmit(tInt(widget.run['attempt']), answers);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
          ..clearSnackBars()
          ..showSnackBar(SnackBar(content: Text(teachError(AppLocalizations.of(context), e))));
      }
    }
    if (mounted) setState(() => _busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final left = _end.difference(DateTime.now());
    final mm = left.isNegative ? 0 : left.inMinutes;
    final ss = left.isNegative ? 0 : left.inSeconds % 60;
    final res = _res;
    return PopScope(
      canPop: res != null,
      onPopInvokedWithResult: (did, _) async {
        if (did) return;
        final leave = await showDialog<bool>(
          context: context,
          builder: (c) => AlertDialog(
            content: Text(tr.ltExamLeaveWarn),
            actions: [
              TextButton(onPressed: () => Navigator.pop(c, false), child: Text(tr.ltKeepAnswering)),
              TextButton(onPressed: () => Navigator.pop(c, true), child: Text(tr.ltSubmit)),
            ],
          ),
        );
        if (leave == true && mounted) {
          await _submit();
        }
      },
      child: Scaffold(
        appBar: AppBar(
          title: Text(teachModuleName(tr, '${widget.run['skill']}')),
          actions: [
            if (res == null)
              Center(
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: Gap.md),
                  child: Text(
                    tr.ltTimeLeft(ld(context, mm), ld(context, ss.toString().padLeft(2, '0'))),
                    key: const Key('lt-exam-timer'),
                    style: AType.titleMedium.copyWith(fontWeight: FontWeight.w800),
                  ),
                ),
              ),
          ],
        ),
        body: SafeArea(child: res != null ? _result(context, res) : _paper(context)),
      ),
    );
  }

  Widget _paper(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final parts = tList(widget.run['parts']);
    return ListView(
      key: const Key('lt-exam-paper'),
      padding: Gap.screen,
      children: [
        Text(tl(context, widget.run['label']), style: AType.bodySmall.copyWith(color: t.muted)),
        const SizedBox(height: Gap.sm),
        for (final (pi, p) in parts.indexed) ...[
          Text(
            tr.ltPartN(ld(context, pi + 1)),
            style: AType.titleMedium.copyWith(fontWeight: FontWeight.w800, color: t.text),
          ),
          Text(tl(context, p['instructions']), style: AType.bodyMedium.copyWith(color: t.text)),
          const SizedBox(height: Gap.sm),
          if (tMap(p['text']).isNotEmpty)
            DsCard(
              child: Text('${tMap(p['text'])['target']}', style: AType.bodyLarge.copyWith(color: t.text, height: 1.6)),
            ),
          for (final q in tList(p['questions'])) ...[
            const SizedBox(height: Gap.md),
            TeachQuestion(
              key: ValueKey('lt-eq-${q['id']}'),
              q: q,
              locale: ltTtsLocale(widget.lang),
              answer: _answers['${q['id']}'],
              onAnswer: (a) => setState(() => _answers['${q['id']}'] = a),
            ),
          ],
          if (tList(p['questions']).isEmpty) ...[
            DsCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  // IELTS-style practice test (owner inbox 035): the question in English first,
                  // the Bangla help under it behind "বাংলায় বুঝুন"
                  if (widget.lang == 'iel') ...[
                    Text(
                      '${tMap(p['task'])['en'] ?? tl(context, p['task'])}',
                      style: AType.bodyLarge.copyWith(fontWeight: FontWeight.w700, color: t.text),
                    ),
                    Align(
                      alignment: AlignmentDirectional.centerStart,
                      child: TextButton.icon(
                        key: ValueKey('lt-exam-bangla-${p['id']}'),
                        style: TextButton.styleFrom(minimumSize: const Size(48, 48)),
                        onPressed: () => setState(() => _bangla['${p['id']}'] = !(_bangla['${p['id']}'] ?? false)),
                        icon: const Icon(Icons.translate_rounded),
                        label: Text(tr.ltExplainInBangla),
                      ),
                    ),
                    if (_bangla['${p['id']}'] ?? false)
                      Text('${tMap(p['task'])['bn'] ?? ''}', style: AType.bodyMedium.copyWith(color: t.muted, height: 1.4)),
                  ] else
                    Text(
                      tl(context, p['task']),
                      style: AType.bodyLarge.copyWith(fontWeight: FontWeight.w700, color: t.text),
                    ),
                  for (final c in tList(p['checks']))
                    Text('• ${tl(context, c)}', style: AType.bodyMedium.copyWith(color: t.muted)),
                  const SizedBox(height: Gap.sm),
                  if (_speaking)
                    LpHoldToSpeak(
                      voice: _voice ??= teachVoice(ltSttLocale(widget.lang)),
                      heard: _ctl('${p['id']}'),
                      label: tr.ltHoldToSpeak,
                      onDone: (_) => setState(() {}),
                    ),
                  const SizedBox(height: Gap.sm),
                  TextField(
                    key: ValueKey('lt-exam-text-${p['id']}'),
                    controller: _ctl('${p['id']}'),
                    minLines: 4,
                    maxLines: 10,
                    decoration: InputDecoration(
                      hintText: _speaking ? tr.ltSpokenHere : tr.ltWriteHere(ltInLang(tr, widget.lang)),
                    ),
                  ),
                ],
              ),
            ),
          ],
          const SizedBox(height: Gap.lg),
        ],
        DsButton(
          key: const Key('lt-exam-submit'),
          label: tr.ltSubmit,
          busy: _busy,
          expand: true,
          onPressed: () => _submit(),
        ),
        const SizedBox(height: Gap.sm),
        Text(tr.ltSkippedWrong, style: AType.bodySmall.copyWith(color: t.muted)),
        const SizedBox(height: Gap.xl),
      ],
    );
  }

  Widget _result(BuildContext context, Map<String, dynamic> res) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final items = tList(res['items']);
    return ListView(
      padding: Gap.screen,
      children: [
        DsHeroCard(
          child: Column(
            children: [
              Text(
                tr.ltScorePct(ld(context, tInt(res['pct']))),
                key: const Key('lt-exam-score'),
                style: AType.displaySmall.copyWith(fontWeight: FontWeight.w800, color: t.text),
              ),
              if (res['counted'] == false)
                Text(
                  res['too_fast'] == true ? tr.ltNotCountedFast : tr.ltNotCountedLate,
                  textAlign: TextAlign.center,
                  style: AType.bodyMedium.copyWith(color: Brand.onTint(context, Brand.danger)),
                ),
            ],
          ),
        ),
        const SizedBox(height: Gap.md),
        for (final (i, it) in items.indexed)
          Padding(
            padding: const EdgeInsets.only(bottom: Gap.sm),
            child: DsCard(
              tone: it['ok'] == true ? DsTone.success : DsTone.danger,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    it['estimate'] == true
                        ? tr.ltTaskPoints(ld(context, tInt(it['points'])), ld(context, tInt(it['max'], 5)))
                        : tr.ltQuestionN(ld(context, i + 1)),
                    style: AType.labelLarge.copyWith(fontWeight: FontWeight.w700, color: t.text),
                  ),
                  if (it['estimate'] == true) ...[
                    for (final c in tList(it['checks']))
                      Text(
                        '${c['ok'] == true ? '✓' : '✗'} ${tl(context, c)}',
                        style: AType.bodyMedium.copyWith(color: t.text),
                      ),
                    Text(tr.ltEstimateNote, style: AType.bodySmall.copyWith(color: t.muted)),
                    if (tMap(it['model']).isNotEmpty) ...[
                      const SizedBox(height: Gap.xs),
                      Text(tr.ltModelAnswer, style: AType.labelLarge.copyWith(color: t.text)),
                      Text('${tMap(it['model'])['target']}', style: AType.bodyMedium.copyWith(color: t.text)),
                      Text(tl(context, it['model']), style: AType.bodySmall.copyWith(color: t.muted)),
                    ],
                  ] else ...[
                    if (it['ok'] != true && '${it['right'] ?? ''}'.isNotEmpty)
                      Text(
                        tr.ltRightAnswer(
                          it['right'] == 'true'
                              ? tr.ltTrue
                              : it['right'] == 'false'
                              ? tr.ltFalse
                              : '${it['right']}',
                        ),
                        style: AType.bodyMedium.copyWith(color: t.text),
                      ),
                    Text(tl(context, it['explain']), style: AType.bodySmall.copyWith(color: t.muted)),
                  ],
                ],
              ),
            ),
          ),
        Text(tl(context, res['practice_label']), style: AType.bodySmall.copyWith(color: t.muted)),
        const SizedBox(height: Gap.md),
        DsButton(label: tr.ltBackToExam, expand: true, onPressed: () => Navigator.of(context).maybePop()),
        const SizedBox(height: Gap.xl),
      ],
    );
  }
}

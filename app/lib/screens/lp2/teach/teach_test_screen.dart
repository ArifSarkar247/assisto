/// lpteach — UNIT TEST: the unit's questions one by one (choice, listen,
/// true/false, gap, word order, typing), graded on the server. Skipped
/// questions count as wrong; the phone shows that before submitting. The
/// result lists every question with the right answer and a Bangla/English
/// explanation, and says plainly when an attempt was not counted.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../ds/ds.dart';
import '../../../l10n/app_localizations.dart';
import '../../../state.dart';
import '../../../theme.dart';
import '../../../widgets/local_digits.dart';
import '../lp_ui.dart' show LpAdExit;
import 'teach_api.dart';
import 'teach_question.dart';

class TeachTestScreen extends StatefulWidget {
  final String unitId;
  final String title;
  final String locale;
  const TeachTestScreen({super.key, required this.unitId, required this.title, this.locale = 'de-DE'});

  @override
  State<TeachTestScreen> createState() => _TeachTestScreenState();
}

class _TeachTestScreenState extends State<TeachTestScreen> {
  Map<String, dynamic>? _t;
  Map<String, dynamic>? _res;
  Object? _err;
  bool _started = false, _busy = false;
  int _at = 0;
  final Map<String, Object?> _answers = {};

  TeachApi get _api => TeachApi(context.read<AppState>().api);

  Future<void> _start() async {
    setState(() {
      _busy = true;
      _err = null;
    });
    try {
      _t = await _api.testStart(widget.unitId);
      _started = true;
      _at = 0;
      _answers.clear();
      _res = null;
    } catch (e) {
      _err = e;
    }
    if (mounted) setState(() => _busy = false);
  }

  Future<void> _submit() async {
    final tr = AppLocalizations.of(context);
    final qs = tList(_t?['questions']);
    final missing = qs.where((q) => _answers['${q['id']}'] == null).length;
    if (missing > 0) {
      final go = await showDialog<bool>(
        context: context,
        builder: (c) => AlertDialog(
          content: Text(tr.ltUnansweredWarn(ld(c, missing))),
          actions: [
            TextButton(onPressed: () => Navigator.pop(c, false), child: Text(tr.ltKeepAnswering)),
            TextButton(
              key: const Key('lt-submit-anyway'),
              onPressed: () => Navigator.pop(c, true),
              child: Text(tr.ltSubmitAnyway),
            ),
          ],
        ),
      );
      if (go != true) return;
    }
    setState(() => _busy = true);
    try {
      _res = await _api.testSubmit(tInt(_t!['attempt']), {
        for (final e in _answers.entries)
          if (e.value != null) e.key: e.value,
      });
    } catch (e) {
      _err = e;
    }
    if (mounted) setState(() => _busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(tr.ltUnitTestOf(widget.title), maxLines: 2)),
      body: SafeArea(
        child: _res != null
            // quranshikhi: no ads on Quran screens (owner 10 Nov default OFF)
            ? (widget.unitId.startsWith('qur-')
                  ? _Result(res: _res!, onAgain: _start)
                  : LpAdExit(
                      child: _Result(res: _res!, onAgain: _start),
                    ))
            : !_started
            ? _Intro(err: _err, busy: _busy, onStart: _start)
            : _question(context),
      ),
    );
  }

  Widget _question(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final qs = tList(_t?['questions']);
    if (qs.isEmpty) return Center(child: Text(tr.ltNotReady));
    final q = qs[_at];
    final id = '${q['id']}';
    final last = _at == qs.length - 1;
    return ListView(
      padding: Gap.screen,
      children: [
        Text(
          tr.ltQuestionOf(ld(context, _at + 1), ld(context, qs.length)),
          style: AType.labelLarge.copyWith(color: t.muted),
        ),
        const SizedBox(height: Gap.xs),
        LinearProgressIndicator(value: (_at + 1) / qs.length, minHeight: 6),
        const SizedBox(height: Gap.md),
        TeachQuestion(
          key: ValueKey('lt-tq-$id'),
          q: q,
          locale: widget.locale,
          answer: _answers[id],
          onAnswer: (a) => setState(() => _answers[id] = a),
        ),
        const SizedBox(height: Gap.lg),
        Row(
          children: [
            if (_at > 0)
              Expanded(
                child: DsButton.secondary(
                  key: const Key('lt-test-back'),
                  label: tr.ltBack,
                  onPressed: () => setState(() => _at--),
                ),
              ),
            if (_at > 0) const SizedBox(width: Gap.sm),
            Expanded(
              child: last
                  ? DsButton(key: const Key('lt-test-submit'), label: tr.ltSubmit, busy: _busy, onPressed: _submit)
                  : DsButton(key: const Key('lt-test-next'), label: tr.ltNext, onPressed: () => setState(() => _at++)),
            ),
          ],
        ),
        const SizedBox(height: Gap.md),
        Text(tr.ltSkippedWrong, style: AType.bodySmall.copyWith(color: t.muted)),
      ],
    );
  }
}

class _Intro extends StatelessWidget {
  final Object? err;
  final bool busy;
  final VoidCallback onStart;
  const _Intro({required this.err, required this.busy, required this.onStart});
  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    return ListView(
      padding: Gap.screen,
      children: [
        const SizedBox(height: Gap.lg),
        Icon(Icons.fact_check_rounded, size: 56, color: t.primary),
        const SizedBox(height: Gap.md),
        Text(
          tr.ltTestIntroTitle,
          textAlign: TextAlign.center,
          style: AType.headlineSmall.copyWith(fontWeight: FontWeight.w800, color: t.text),
        ),
        const SizedBox(height: Gap.sm),
        for (final line in [tr.ltTestRule1, tr.ltTestRule2, tr.ltTestRule3])
          Padding(
            padding: const EdgeInsets.only(bottom: Gap.xs),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(Icons.check_rounded, size: 20, color: t.primaryInk),
                const SizedBox(width: Gap.xs),
                Expanded(
                  child: Text(line, style: AType.bodyLarge.copyWith(color: t.text)),
                ),
              ],
            ),
          ),
        if (err != null) ...[
          const SizedBox(height: Gap.sm),
          Text(
            teachError(tr, err!),
            key: const Key('lt-test-error'),
            style: AType.bodyMedium.copyWith(color: Brand.onTint(context, Brand.danger)),
          ),
        ],
        const SizedBox(height: Gap.lg),
        DsButton(key: const Key('lt-test-start'), label: tr.ltStartTest, busy: busy, expand: true, onPressed: onStart),
      ],
    );
  }
}

class _Result extends StatelessWidget {
  final Map<String, dynamic> res;
  final VoidCallback onAgain;
  const _Result({required this.res, required this.onAgain});
  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final passed = res['passed'] == true;
    final counted = res['counted'] != false;
    final items = tList(res['items']);
    return ListView(
      padding: Gap.screen,
      children: [
        DsHeroCard(
          child: Column(
            children: [
              Text(
                tr.ltScorePct(ld(context, tInt(res['pct']))),
                key: const Key('lt-test-score'),
                style: AType.displaySmall.copyWith(fontWeight: FontWeight.w800, color: t.text),
              ),
              Text(
                tr.ltScoreOf(ld(context, tInt(res['score'])), ld(context, tInt(res['total']))),
                style: AType.bodyLarge.copyWith(color: t.muted),
              ),
              const SizedBox(height: Gap.sm),
              Text(
                !counted
                    ? (res['too_fast'] == true ? tr.ltNotCountedFast : tr.ltNotCountedLate)
                    : passed
                    ? tr.ltTestPassedMsg
                    : tr.ltTestFailedMsg(ld(context, tInt(res['pass_pct'], 60))),
                key: const Key('lt-test-verdict'),
                textAlign: TextAlign.center,
                style: AType.titleMedium.copyWith(
                  fontWeight: FontWeight.w700,
                  color: Brand.onTint(context, passed ? Brand.success : Brand.danger),
                ),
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
                  Row(
                    children: [
                      Icon(
                        it['ok'] == true ? Icons.check_circle_rounded : Icons.cancel_rounded,
                        color: it['ok'] == true ? Brand.success : Brand.danger,
                      ),
                      const SizedBox(width: Gap.xs),
                      Expanded(
                        child: Text(
                          tr.ltQuestionN(ld(context, i + 1)),
                          style: AType.labelLarge.copyWith(fontWeight: FontWeight.w700, color: t.text),
                        ),
                      ),
                    ],
                  ),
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
                  Text(tl(context, it['explain']), style: AType.bodyMedium.copyWith(color: t.muted)),
                ],
              ),
            ),
          ),
        const SizedBox(height: Gap.sm),
        Text(tl(context, res['practice_label']), style: AType.bodySmall.copyWith(color: t.muted)),
        const SizedBox(height: Gap.md),
        if (!passed)
          DsButton(key: const Key('lt-test-again'), label: tr.ltTryTestAgain, expand: true, onPressed: onAgain),
        const SizedBox(height: Gap.sm),
        DsButton.secondary(label: tr.ltBackToPath, expand: true, onPressed: () => Navigator.of(context).maybePop()),
        const SizedBox(height: Gap.xl),
      ],
    );
  }
}

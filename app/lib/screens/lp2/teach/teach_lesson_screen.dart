/// lpteach — LESSON (approved design, owner inbox 006): intro (grammar in
/// Bangla, reading text, listening dialogue), then one LESSON CARD per item —
/// the German, pronunciation in Bangla letters, Bangla AND English meaning,
/// an example sentence, Listen (normal + slow), Speak (pronunciation % + one
/// Bangla tip), Write (typing), a quick meaning check — then the lesson's
/// exercises and its writing/speaking task. The server checks every step;
/// a card moves on only when the server says it passed.
library;

import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../ds/ds.dart';
import '../../../l10n/app_localizations.dart';
import '../../../state.dart';
import '../../../theme.dart';
import '../../../widgets/local_digits.dart';
import '../../../widgets/voice_input.dart';
import '../../../plans_v2/buy_inside.dart';
import '../lp_ui.dart' show LpHoldToSpeak, LpPronChip, LpAdExit;
import 'quran/qs_bits.dart';
import 'quran/qs_tiles.dart';
import 'quran/qs_trace.dart';
import 'teach_api.dart';
import 'teach_question.dart';

part 'teach_quran.dart';

/// The lesson bar (owner inbox 028: "card 1 of 1" showed a half-full bar):
/// position among the lesson's WORK steps (intro, cards, exercises, task) —
/// the closing "done" screen is not a step, so the last step and the done
/// screen are full. On a cards-only lesson the bar equals the card counter
/// (card k of N = k/N).
double ltLessonBarValue(int at, int steps) {
  if (steps <= 1) return 1;
  final work = steps - 1;
  return (at + 1).clamp(1, work) / work;
}

/// The bar's step number for its label: 1 … work steps.
int ltLessonBarStep(int at, int steps) => steps <= 1 ? 1 : (at + 1).clamp(1, steps - 1);

class TeachLessonScreen extends StatefulWidget {
  final String lessonId;
  final String title;

  /// Gallery / owner mockups only: open the card's Write box and the
  /// "phone cannot hear" choice at once (real users reach them by tapping).
  @visibleForTesting
  final bool debugCardOpen;

  /// Gallery / owner mockups only: start at the writing/speaking task step.
  @visibleForTesting
  final bool debugAtTask;

  /// The "AI feedback" link of an IELTS-style task: null = [kLpIeltsPrep]
  /// (OFF until mockup 85 is approved); tests and the gallery can force it.
  final bool? showAiFeedback;
  const TeachLessonScreen({
    super.key,
    required this.lessonId,
    required this.title,
    this.debugCardOpen = false,
    this.debugAtTask = false,
    this.showAiFeedback,
  });

  @override
  State<TeachLessonScreen> createState() => _TeachLessonScreenState();
}

enum _Step { intro, card, exercise, task, done }

class _TeachLessonScreenState extends State<TeachLessonScreen> {
  Map<String, dynamic>? _l;
  Object? _err;
  bool _loading = true;
  final List<(_Step, int)> _steps = [];
  int _at = 0;
  Map<String, dynamic> _progress = {};

  TeachApi get _api => TeachApi(context.read<AppState>().api);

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
      final l = await _api.lesson(widget.lessonId);
      _l = l;
      _progress = tMap(l['progress']);
      _steps
        ..clear()
        ..addAll(_buildSteps(l));
      _at = 0;
      if (_progress['done'] == true) _at = _steps.length - 1;
      if (widget.debugAtTask) {
        final t = _steps.indexWhere((s) => s.$1 == _Step.task);
        if (t >= 0) _at = t;
      }
    } catch (e) {
      _err = e;
    }
    if (mounted) setState(() => _loading = false);
  }

  List<(_Step, int)> _buildSteps(Map<String, dynamic> l) {
    final s = <(_Step, int)>[];
    final hasIntro = l['intro'] != null || l['explain'] != null || l['text'] != null || l['script'] != null;
    if (hasIntro) s.add((_Step.intro, 0));
    final items = tList(l['items']);
    for (var i = 0; i < items.length; i++) {
      s.add((_Step.card, i));
    }
    final ex = tList(l['exercises']);
    for (var i = 0; i < ex.length; i++) {
      s.add((_Step.exercise, i));
    }
    if (l['kind'] == 'writing' || l['kind'] == 'speaking') s.add((_Step.task, 0));
    s.add((_Step.done, 0));
    return s;
  }

  void _next() {
    if (_at < _steps.length - 1) setState(() => _at++);
  }

  void _onProgress(Map<String, dynamic>? p) {
    if (p != null && p.isNotEmpty) setState(() => _progress = p);
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final l = _l;
    return Scaffold(
      appBar: AppBar(
        title: Text(widget.title, maxLines: 2),
        bottom: l == null
            ? null
            : PreferredSize(
                preferredSize: const Size.fromHeight(6),
                child: LinearProgressIndicator(
                  key: const Key('lt-lesson-bar'),
                  value: _steps.isEmpty ? 0 : ltLessonBarValue(_at, _steps.length),
                  minHeight: 6,
                  semanticsLabel: tr.ltStepOf(
                    ld(context, ltLessonBarStep(_at, _steps.length)),
                    ld(context, _steps.length <= 1 ? 1 : _steps.length - 1),
                  ),
                ),
              ),
      ),
      body: _loading && l == null
          ? const Center(child: CircularProgressIndicator())
          : l == null
          ? Padding(
              padding: Gap.screen,
              child: DsEmptyState(
                icon: Icons.school_outlined,
                title: teachError(tr, _err ?? 'x'),
                actionKey: const Key('lt-retry'),
                actionLabel: tr.ltBackToPath,
                onAction: () => Navigator.of(context).maybePop(),
              ),
            )
          : SafeArea(child: _stepView(context, l)),
    );
  }

  Widget _stepView(BuildContext context, Map<String, dynamic> l) {
    final (kind, i) = _steps[_at];
    final locale = '${l['tts_locale'] ?? 'de-DE'}';
    // quranshikhi: the Quran course (Arabic script) uses its own card, intro,
    // recitation task and an ad-free done step — never a machine voice.
    final quran = l['script_kind'] == 'arabic';
    switch (kind) {
      case _Step.intro:
        if (quran) return _QuranIntro(lesson: l, onStart: _next);
        return _Intro(lesson: l, locale: locale, onStart: _next);
      case _Step.card:
        final it = tList(l['items'])[i];
        if (quran) {
          return QuranTeachCard(
            key: ValueKey('qs-card-${it['id']}'),
            lessonId: widget.lessonId,
            item: it,
            sttLocale: '${l['stt_locale'] ?? 'ar-SA'}',
            speakNote: tMap(l['speak_note']),
            tracePass: tInt(l['trace_pass'], 70),
            index: i,
            count: tList(l['items']).length,
            onProgress: _onProgress,
            onNext: _next,
          );
        }
        return TeachCard(
          key: ValueKey('lt-card-${it['id']}'),
          lessonId: widget.lessonId,
          item: it,
          locale: locale,
          sttLocale: '${l['stt_locale'] ?? locale}',
          index: i,
          count: tList(l['items']).length,
          onProgress: _onProgress,
          onNext: _next,
          debugOpen: widget.debugCardOpen,
        );
      case _Step.exercise:
        final q = tList(l['exercises'])[i];
        return _ExerciseStep(
          key: ValueKey('lt-ex-${q['id']}'),
          lessonId: widget.lessonId,
          q: q,
          locale: locale,
          onProgress: _onProgress,
          onNext: _next,
        );
      case _Step.task:
        if (quran) return _QuranTaskStep(lesson: l, onProgress: _onProgress, onNext: _next);
        return _TaskStep(
          lesson: l,
          locale: '${l['stt_locale'] ?? locale}',
          onProgress: _onProgress,
          onNext: _next,
          showAiFeedback: widget.showAiFeedback ?? kLpIeltsPrep,
        );
      case _Step.done:
        // no ads on Quran screens (owner 10 Nov: Quran and Quran Shikhi default OFF)
        if (quran) return _Done(progress: _progress, lessonId: widget.lessonId, onRetry: _load);
        return LpAdExit(
          child: _Done(progress: _progress, lessonId: widget.lessonId, onRetry: _load),
        );
    }
  }
}

// ------------------------------------------------------------------ intro
class _Intro extends StatefulWidget {
  final Map<String, dynamic> lesson;
  final String locale;
  final VoidCallback onStart;
  const _Intro({required this.lesson, required this.locale, required this.onStart});
  @override
  State<_Intro> createState() => _IntroState();
}

class _IntroState extends State<_Intro> {
  bool _meaning = false;
  bool _script = false;

  Future<void> _playScript({bool slow = false}) async {
    for (final line in tList(widget.lesson['script'])) {
      if (!mounted) return;
      final r = await teachSpeak(context, '${line['text']}', widget.locale, slow: slow);
      if (r != 'ok') return;
    }
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final l = widget.lesson;
    final text = tMap(l['text']);
    final script = tList(l['script']);
    final table = (l['table'] as List?) ?? const [];
    return ListView(
      padding: Gap.screen,
      children: [
        Row(
          children: [
            Icon(teachKindIcon('${l['kind']}'), color: t.primary),
            const SizedBox(width: Gap.sm),
            Expanded(
              child: Text(
                teachKindName(tr, '${l['kind']}'),
                style: AType.labelLarge.copyWith(color: t.primaryInk, fontWeight: FontWeight.w700),
              ),
            ),
          ],
        ),
        const SizedBox(height: Gap.sm),
        if (l['intro'] != null) Text(tl(context, l['intro']), style: AType.bodyLarge.copyWith(color: t.text)),
        if (l['explain'] != null) ...[
          DsCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  tr.ltGrammarInBangla,
                  style: AType.titleMedium.copyWith(fontWeight: FontWeight.w800, color: t.text),
                ),
                const SizedBox(height: Gap.sm),
                Text(tl(context, l['explain']), style: AType.bodyLarge.copyWith(color: t.text, height: 1.6)),
              ],
            ),
          ),
          if (table.isNotEmpty) ...[
            const SizedBox(height: Gap.md),
            DsCard(
              padding: const EdgeInsets.all(Gap.sm),
              child: Column(
                children: [
                  for (final row in table)
                    if (row is List)
                      Padding(
                        padding: const EdgeInsets.symmetric(vertical: Gap.xs),
                        child: Row(
                          children: [
                            for (var c = 0; c < row.length; c++)
                              Expanded(
                                child: Text(
                                  '${row[c]}',
                                  style: AType.bodyMedium.copyWith(
                                    color: t.text,
                                    fontWeight: c == 0 ? FontWeight.w700 : FontWeight.w500,
                                  ),
                                ),
                              ),
                          ],
                        ),
                      ),
                ],
              ),
            ),
          ],
        ],
        if (text.isNotEmpty) ...[
          DsCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('${text['target']}', style: AType.titleMedium.copyWith(color: t.text, height: 1.6)),
                const SizedBox(height: Gap.sm),
                Wrap(
                  spacing: Gap.sm,
                  runSpacing: Gap.sm,
                  children: [
                    DsButton.secondary(
                      key: const Key('lt-read-listen'),
                      label: tr.ltListen,
                      icon: Icons.volume_up_rounded,
                      onPressed: () => teachSpeak(context, '${text['target']}', widget.locale),
                    ),
                    DsButton.secondary(
                      label: tr.ltSlow,
                      icon: Icons.slow_motion_video_rounded,
                      onPressed: () => teachSpeak(context, '${text['target']}', widget.locale, slow: true),
                    ),
                    DsButton.secondary(
                      key: const Key('lt-read-meaning'),
                      label: _meaning ? tr.ltHideMeaning : tr.ltShowMeaning,
                      icon: Icons.translate_rounded,
                      onPressed: () => setState(() => _meaning = !_meaning),
                    ),
                  ],
                ),
                if (_meaning) ...[
                  const SizedBox(height: Gap.sm),
                  Text(tl(context, text), style: AType.bodyLarge.copyWith(color: t.muted, height: 1.6)),
                ],
              ],
            ),
          ),
        ],
        if (script.isNotEmpty) ...[
          DsCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(tr.ltListenFirst, style: AType.bodyLarge.copyWith(color: t.text)),
                const SizedBox(height: Gap.sm),
                Wrap(
                  spacing: Gap.sm,
                  runSpacing: Gap.sm,
                  children: [
                    DsButton(
                      key: const Key('lt-script-play'),
                      label: tr.ltPlayDialogue,
                      icon: Icons.play_arrow_rounded,
                      onPressed: () => _playScript(),
                    ),
                    DsButton.secondary(
                      label: tr.ltSlow,
                      icon: Icons.slow_motion_video_rounded,
                      onPressed: () => _playScript(slow: true),
                    ),
                    DsButton.secondary(
                      key: const Key('lt-script-text'),
                      label: _script ? tr.ltHideText : tr.ltShowText,
                      icon: Icons.subject_rounded,
                      onPressed: () => setState(() => _script = !_script),
                    ),
                  ],
                ),
                if (_script)
                  for (final line in script)
                    Padding(
                      padding: const EdgeInsets.only(top: Gap.sm),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            '${line['spk'] ?? ''}: ${line['text']}',
                            style: AType.bodyLarge.copyWith(fontWeight: FontWeight.w600, color: t.text),
                          ),
                          Text(tl(context, line), style: AType.bodyMedium.copyWith(color: t.muted)),
                        ],
                      ),
                    ),
              ],
            ),
          ),
        ],
        const SizedBox(height: Gap.lg),
        DsButton(
          key: const Key('lt-intro-start'),
          label: tr.ltStartPractice,
          icon: Icons.arrow_forward_rounded,
          expand: true,
          onPressed: widget.onStart,
        ),
        const SizedBox(height: Gap.xl),
      ],
    );
  }
}

// ------------------------------------------------------------------ the card
/// The approved lesson card. Public for the gallery and widget tests.
class TeachCard extends StatefulWidget {
  final String lessonId; // "review" for spaced repetition
  final Map<String, dynamic> item;
  final String locale;
  final String sttLocale;
  final int index;
  final int count;
  final ValueChanged<Map<String, dynamic>?> onProgress;
  final VoidCallback onNext;
  const TeachCard({
    super.key,
    required this.lessonId,
    required this.item,
    required this.locale,
    required this.sttLocale,
    required this.index,
    required this.count,
    required this.onProgress,
    required this.onNext,
    this.debugOpen = false,
  });

  /// Gallery / owner mockups only (see TeachLessonScreen.debugCardOpen).
  final bool debugOpen;

  @override
  State<TeachCard> createState() => _TeachCardState();
}

class _TeachCardState extends State<TeachCard> {
  late final VoiceDictation _voice = teachVoice(widget.sttLocale);
  final TextEditingController _heard = TextEditingController();
  final TextEditingController _typed = TextEditingController();
  Map<String, dynamic>? _speak; // server answer
  Map<String, dynamic>? _write;
  int? _choice;
  bool? _choiceOk;
  bool _checkOk = false, _writeOk = false, _speakOk = false, _speakSkipped = false;
  bool _passed = false;
  bool _busy = false;
  late bool _writing = widget.debugOpen;
  late bool _noSpeech = widget.debugOpen;
  Timer? _heardCheck;

  TeachApi get _api => TeachApi(context.read<AppState>().api);
  String get _id => '${widget.item['id']}';

  @override
  void dispose() {
    _heardCheck?.cancel();
    _heard.dispose();
    _typed.dispose();
    _voice.dispose();
    super.dispose();
  }

  Future<Map<String, dynamic>?> _post(String mode, Object? value) async {
    setState(() => _busy = true);
    try {
      final r = await _api.card(widget.lessonId, _id, mode, value);
      if (r['card_passed'] == true) _passed = true;
      widget.onProgress(tMap(r['lesson']));
      return r;
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
          ..clearSnackBars()
          ..showSnackBar(SnackBar(content: Text(teachError(AppLocalizations.of(context), e))));
      }
      return null;
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _listen({bool slow = false}) async {
    final it = widget.item;
    // letters / sounds: the letter itself, then the word to say with it
    final say = '${it['say'] ?? ''}';
    final text = say.isNotEmpty && say != '${it['target']}' ? '${it['target']}. $say' : '${it['target']}';
    await teachSpeak(context, text, widget.locale, slow: slow);
    if (widget.lessonId != 'review') _post('listen', true);
  }

  Future<void> _heardText(String text) async {
    final r = await _post('speak', text);
    if (r == null || !mounted) return;
    setState(() {
      _speak = r;
      _speakOk = _speakOk || r['ok'] == true;
      _noSpeech = false;
    });
  }

  Future<void> _noGermanSpeech() async {
    final r = await _post('speak', 'unavailable');
    if (r == null || !mounted) return;
    setState(() => _speakSkipped = true);
  }

  Future<void> _checkWrite() async {
    final r = await _post('write', _typed.text);
    if (r == null || !mounted) return;
    setState(() {
      _write = r;
      _writeOk = _writeOk || r['ok'] == true;
    });
  }

  Future<void> _pick(int i) async {
    setState(() => _choice = i);
    final r = await _post('check', i);
    if (r == null || !mounted) return;
    setState(() {
      _choiceOk = r['ok'] == true;
      _checkOk = _checkOk || _choiceOk == true;
    });
  }

  bool get _review => widget.lessonId == 'review';

  /// Write from memory (owner inbox 028): while the word is hidden nothing may
  /// give the answer away — the word, its plural, the Bangla pronunciation, the
  /// "say" word and the example (text and audio) stay hidden until the learner
  /// presses Check once. Listen / Slow for the card itself stay.
  bool get _hideAnswer => _writing && !_writeOk && _write == null;

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final it = widget.item;
    final ex = tMap(it['example']);
    final gender = '${it['gender'] ?? ''}';
    final type = '${it['type']}';
    final done = _review ? _choiceOk != null : _passed;
    return ListView(
      padding: Gap.screen,
      children: [
        Row(
          children: [
            Text(
              tr.ltCardOf(ld(context, widget.index + 1), ld(context, widget.count)),
              style: AType.labelLarge.copyWith(color: t.muted),
            ),
            const Spacer(),
            if (it['state'] == 'flag' || it['review'] == 'auto')
              Tooltip(
                message: tr.ltAutoChecked,
                child: Icon(Icons.verified_outlined, size: 18, color: t.muted),
              ),
          ],
        ),
        const SizedBox(height: Gap.sm),
        DsHeroCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  _Tag(
                    text: switch (type) {
                      'letter' => tr.ltTypeLetter,
                      'sound' => tr.ltTypeSound,
                      'word' => tr.ltTypeWord,
                      'phrase' => tr.ltTypePhrase,
                      _ => tr.ltTypeSentence,
                    },
                    color: Brand.info,
                  ),
                  if (it['plural_only'] == true) ...[
                    const SizedBox(width: Gap.xs),
                    _Tag(text: tr.ltPluralOnly, color: Brand.info),
                  ] else if (gender.isNotEmpty) ...[
                    const SizedBox(width: Gap.xs),
                    _Tag(
                      text: switch (gender) {
                        'm' => tr.ltGenderM,
                        'f' => tr.ltGenderF,
                        _ => tr.ltGenderN,
                      },
                      color: switch (gender) {
                        'm' => Brand.info,
                        'f' => Brand.danger,
                        _ => Brand.success,
                      },
                    ),
                  ],
                ],
              ),
              const SizedBox(height: Gap.sm),
              Semantics(
                label: _hideAnswer ? tr.ltHiddenWhileWriting : '${it['target']}',
                excludeSemantics: true,
                child: Text(
                  _hideAnswer ? '• • •' : '${it['target']}',
                  key: ValueKey('lt-target-$_id'),
                  style: AType.displaySmall.copyWith(fontWeight: FontWeight.w800, color: t.text),
                ),
              ),
              if (!_hideAnswer && '${it['plural'] ?? ''}'.isNotEmpty && it['plural'] != '-')
                Text(tr.ltPlural('${it['plural']}'), style: AType.bodyMedium.copyWith(color: t.muted)),
              const SizedBox(height: Gap.sm),
              Row(
                children: [
                  Icon(Icons.record_voice_over_outlined, size: 18, color: t.primaryInk),
                  const SizedBox(width: Gap.xs),
                  Expanded(
                    child: _hideAnswer
                        ? Text(
                            tr.ltHiddenUntilCheck,
                            key: ValueKey('lt-pron-hidden-$_id'),
                            style: AType.bodyMedium.copyWith(color: t.muted),
                          )
                        : Text(
                            tr.ltSayBn('${it['pron_bn']}'),
                            key: ValueKey('lt-pron-$_id'),
                            style: AType.titleMedium.copyWith(color: t.primaryInk, fontWeight: FontWeight.w700),
                          ),
                  ),
                ],
              ),
              const SizedBox(height: Gap.md),
              _MeaningRow(label: tr.ltBangla, text: '${it['bn']}', strong: true),
              const SizedBox(height: Gap.xs),
              _MeaningRow(label: tr.ltEnglish, text: '${it['en']}'),
            ],
          ),
        ),
        const SizedBox(height: Gap.md),
        // ---- Listen / Speak / Write (approved: three big actions)
        Row(
          children: [
            Expanded(
              child: _Action(
                key: ValueKey('lt-listen-$_id'),
                icon: Icons.volume_up_rounded,
                label: tr.ltListen,
                onTap: () => _listen(),
              ),
            ),
            const SizedBox(width: Gap.sm),
            Expanded(
              child: _Action(
                key: ValueKey('lt-slow-$_id'),
                icon: Icons.slow_motion_video_rounded,
                label: tr.ltSlow,
                onTap: () => _listen(slow: true),
              ),
            ),
            const SizedBox(width: Gap.sm),
            Expanded(
              child: _Action(
                key: ValueKey('lt-write-$_id'),
                icon: Icons.edit_rounded,
                label: tr.ltWrite,
                done: _writeOk,
                onTap: () => setState(() => _writing = !_writing),
              ),
            ),
          ],
        ),
        const SizedBox(height: Gap.md),
        if (!_hideAnswer && '${it['say'] ?? ''}'.isNotEmpty && '${it['say']}' != '${it['target']}') ...[
          Text(
            tr.ltSayWord('${it['say']}'),
            key: ValueKey('lt-sayword-$_id'),
            style: AType.bodyLarge.copyWith(fontWeight: FontWeight.w700, color: t.text),
          ),
          const SizedBox(height: Gap.xs),
        ],
        LpHoldToSpeak(
          voice: _voice,
          heard: _heard,
          label: tr.ltHoldToSpeak,
          enabled: !_busy,
          onDone: _heardText,
          onHeld: (_) {
            if (!_voice.lastStartListened && mounted) setState(() => _noSpeech = true);
            // nothing heard at all (no German speech engine, or no sound
            // reached it): offer the honest "cannot hear German" choice
            _heardCheck?.cancel();
            _heardCheck = Timer(const Duration(milliseconds: 700), () {
              if (mounted && _heard.text.trim().isEmpty) setState(() => _noSpeech = true);
            });
          },
        ),
        if (_speak != null && _speak!['pct'] != null) ...[const SizedBox(height: Gap.sm), _SpeakFeedback(r: _speak!)],
        if (_noSpeech && !_speakOk && !_speakSkipped && !_review) ...[
          const SizedBox(height: Gap.xs),
          TextButton.icon(
            key: ValueKey('lt-nospeech-$_id'),
            onPressed: _busy ? null : _noGermanSpeech,
            icon: const Icon(Icons.mic_off_rounded),
            label: Text(tr.ltNoGermanSpeech(ltLangName(tr, ltLangOf(widget.locale)))),
          ),
        ],
        if (_speakSkipped)
          Padding(
            padding: const EdgeInsets.only(top: Gap.xs),
            child: Text(tr.ltSpeakNotChecked, style: AType.bodySmall.copyWith(color: t.muted)),
          ),
        if (_writing) ...[
          const SizedBox(height: Gap.md),
          DsCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(tr.ltWriteFromMemory, style: AType.bodyMedium.copyWith(color: t.text)),
                const SizedBox(height: Gap.sm),
                TextField(
                  key: ValueKey('lt-type-$_id'),
                  controller: _typed,
                  autocorrect: false,
                  enableSuggestions: false,
                  decoration: InputDecoration(hintText: tr.ltTypeHint(ltInLang(tr, ltLangOf(widget.locale)))),
                  onSubmitted: (_) => _checkWrite(),
                ),
                const SizedBox(height: Gap.sm),
                DsButton(key: ValueKey('lt-type-check-$_id'), label: tr.ltCheck, busy: _busy, onPressed: _checkWrite),
                if (_write != null) ...[
                  const SizedBox(height: Gap.sm),
                  _WriteFeedback(r: _write!, target: '${it['write'] ?? it['target']}'),
                ],
              ],
            ),
          ),
        ],
        const SizedBox(height: Gap.md),
        DsCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                tr.ltExample,
                style: AType.labelLarge.copyWith(color: t.muted, fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: Gap.xs),
              if (_hideAnswer)
                Text(
                  tr.ltHiddenUntilCheck,
                  key: ValueKey('lt-example-hidden-$_id'),
                  style: AType.bodyMedium.copyWith(color: t.muted),
                )
              else ...[
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: Text(
                      '${ex['target']}',
                      key: ValueKey('lt-example-$_id'),
                      style: AType.bodyLarge.copyWith(color: t.text, fontWeight: FontWeight.w600),
                    ),
                  ),
                  IconButton(
                    key: ValueKey('lt-example-listen-$_id'),
                    tooltip: tr.ltListenExample,
                    constraints: const BoxConstraints(minWidth: kMinTap, minHeight: kMinTap),
                    icon: const Icon(Icons.volume_up_rounded),
                    onPressed: () => teachSpeak(context, '${ex['target']}', widget.locale),
                  ),
                ],
              ),
              Text('${ex['bn']}', style: AType.bodyMedium.copyWith(color: t.text)),
              Text('${ex['en']}', style: AType.bodyMedium.copyWith(color: t.muted)),
              ],
            ],
          ),
        ),
        const SizedBox(height: Gap.md),
        // ---- quick check
        Text(
          tr.ltQuickCheck,
          style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700, color: t.text),
        ),
        const SizedBox(height: Gap.sm),
        for (final (i, o) in tList(it['check']).indexed)
          Padding(
            padding: const EdgeInsets.only(bottom: Gap.sm),
            child: _CheckOption(
              key: ValueKey('lt-check-$_id-$i'),
              text: tl(context, o),
              selected: _choice == i,
              ok: _choice == i ? _choiceOk : null,
              onTap: _busy || _checkOk ? null : () => _pick(i),
            ),
          ),
        if (_choiceOk == false)
          Text(tr.ltTryAgain, style: AType.bodyMedium.copyWith(color: Brand.onTint(context, Brand.danger))),
        const SizedBox(height: Gap.md),
        if (!_review)
          _Checklist(
            check: _checkOk,
            write: _writeOk,
            speak: _speakOk,
            speakSkipped: _speakSkipped,
            lang: ltLangOf(widget.locale),
          ),
        const SizedBox(height: Gap.md),
        DsButton(
          key: ValueKey('lt-next-$_id'),
          label: done ? tr.ltNext : tr.ltFinishCardFirst,
          icon: done ? Icons.arrow_forward_rounded : null,
          expand: true,
          onPressed: done ? widget.onNext : null,
        ),
        const SizedBox(height: Gap.xl),
      ],
    );
  }
}

class _Tag extends StatelessWidget {
  final String text;
  final Color color;
  const _Tag({required this.text, required this.color});
  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xxs),
    decoration: BoxDecoration(color: color.withValues(alpha: 0.15), borderRadius: BorderRadius.circular(10)),
    child: Text(
      text,
      style: AType.labelMedium.copyWith(fontWeight: FontWeight.w700, color: Brand.onTint(context, color)),
    ),
  );
}

class _MeaningRow extends StatelessWidget {
  final String label;
  final String text;
  final bool strong;
  const _MeaningRow({required this.label, required this.text, this.strong = false});
  @override
  Widget build(BuildContext context) {
    final t = Theme.of(context).colorScheme.ds;
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        SizedBox(
          width: 72,
          child: Text(
            label,
            style: AType.labelMedium.copyWith(color: t.muted, fontWeight: FontWeight.w700),
          ),
        ),
        Expanded(
          child: Text(
            text,
            style: (strong ? AType.titleMedium : AType.bodyLarge).copyWith(
              color: strong ? t.text : t.muted,
              fontWeight: strong ? FontWeight.w700 : FontWeight.w500,
            ),
          ),
        ),
      ],
    );
  }
}

class _Action extends StatelessWidget {
  final IconData icon;
  final String label;
  final bool done;
  final VoidCallback onTap;
  const _Action({super.key, required this.icon, required this.label, required this.onTap, this.done = false});
  @override
  Widget build(BuildContext context) {
    final t = Theme.of(context).colorScheme.ds;
    return Semantics(
      button: true,
      label: label,
      excludeSemantics: true,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(14),
        child: Container(
          constraints: const BoxConstraints(minHeight: 72),
          padding: const EdgeInsets.symmetric(vertical: Gap.sm, horizontal: Gap.xs),
          decoration: BoxDecoration(
            color: done ? t.successBg : t.primarySoft,
            borderRadius: BorderRadius.circular(14),
            border: Border.all(color: done ? Brand.success : t.border),
          ),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(done ? Icons.check_circle_rounded : icon, color: done ? t.successInk : t.primaryInk),
              const SizedBox(height: Gap.xxs),
              Text(
                label,
                textAlign: TextAlign.center,
                style: AType.labelLarge.copyWith(
                  fontWeight: FontWeight.w700,
                  color: done ? t.successInk : t.primaryInk,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _SpeakFeedback extends StatelessWidget {
  final Map<String, dynamic> r;
  const _SpeakFeedback({required this.r});
  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final words = tList(r['words']);
    final tip = r['tip'];
    return DsCard(
      key: const Key('lt-speak-feedback'),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              LpPronChip(percent: tInt(r['pct'])),
              const SizedBox(width: Gap.sm),
              Expanded(
                child: Text(
                  r['ok'] == true ? tr.ltSaidWell : tr.ltSayAgain,
                  style: AType.bodyMedium.copyWith(color: t.text, fontWeight: FontWeight.w600),
                ),
              ),
            ],
          ),
          if (words.isNotEmpty) ...[
            const SizedBox(height: Gap.sm),
            Wrap(
              spacing: Gap.xs,
              runSpacing: Gap.xs,
              children: [
                for (final w in words)
                  Text(
                    '${w['w']}',
                    style: AType.bodyLarge.copyWith(
                      fontWeight: FontWeight.w700,
                      color: Brand.onTint(context, w['ok'] == true ? Brand.success : Brand.danger),
                      decoration: w['ok'] == true ? null : TextDecoration.underline,
                    ),
                  ),
              ],
            ),
          ],
          if (tip != null) ...[
            const SizedBox(height: Gap.sm),
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(Icons.lightbulb_outline_rounded, size: 18, color: Brand.onTint(context, Brand.warning)),
                const SizedBox(width: Gap.xs),
                Expanded(
                  child: Text(
                    tl(context, tip),
                    key: const Key('lt-tip'),
                    style: AType.bodyMedium.copyWith(color: t.text),
                  ),
                ),
              ],
            ),
          ],
          const SizedBox(height: Gap.xs),
          Text(tr.ltPronEstimate, style: AType.bodySmall.copyWith(color: t.muted)),
        ],
      ),
    );
  }
}

class _WriteFeedback extends StatelessWidget {
  final Map<String, dynamic> r;
  final String target;
  const _WriteFeedback({required this.r, required this.target});
  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final ok = r['ok'] == true;
    final c = ok ? Brand.success : Brand.danger;
    final msg = r['exact'] == true
        ? tr.ltWriteExact
        : ok
        ? (r['tip'] == 'umlaut' ? tr.ltWriteUmlaut(target) : tr.ltWriteCapital(target))
        : r['almost'] == true
        ? tr.ltWriteAlmost
        : tr.ltWriteWrong;
    return Row(
      children: [
        Icon(ok ? Icons.check_circle_rounded : Icons.cancel_rounded, color: c),
        const SizedBox(width: Gap.xs),
        Expanded(
          child: Text(
            msg,
            key: const Key('lt-write-feedback'),
            style: AType.bodyMedium.copyWith(color: Brand.onTint(context, c)),
          ),
        ),
      ],
    );
  }
}

class _CheckOption extends StatelessWidget {
  final String text;
  final bool selected;
  final bool? ok;
  final VoidCallback? onTap;
  const _CheckOption({super.key, required this.text, required this.selected, required this.ok, required this.onTap});
  @override
  Widget build(BuildContext context) {
    final t = Theme.of(context).colorScheme.ds;
    final c = ok == null ? (selected ? t.primary : t.border) : (ok! ? Brand.success : Brand.danger);
    return Semantics(
      button: true,
      selected: selected,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(12),
        child: Container(
          constraints: const BoxConstraints(minHeight: kMinTap),
          padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.sm),
          decoration: BoxDecoration(
            color: selected ? c.withValues(alpha: 0.12) : t.card,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: c, width: selected ? 2 : 1),
          ),
          child: Row(
            children: [
              Expanded(
                child: Text(text, style: AType.bodyLarge.copyWith(color: t.text)),
              ),
              if (ok != null && selected) Icon(ok! ? Icons.check_circle_rounded : Icons.cancel_rounded, color: c),
            ],
          ),
        ),
      ),
    );
  }
}

class _Checklist extends StatelessWidget {
  final bool check, write, speak, speakSkipped;
  final String lang;
  const _Checklist({
    required this.check,
    required this.write,
    required this.speak,
    required this.speakSkipped,
    required this.lang,
  });
  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    Widget row(bool ok, String text) => Row(
      children: [
        Icon(
          ok ? Icons.check_circle_rounded : Icons.radio_button_unchecked_rounded,
          size: 20,
          color: ok ? Brand.success : Theme.of(context).colorScheme.ds.muted,
        ),
        const SizedBox(width: Gap.xs),
        Expanded(child: Text(text, style: AType.bodyMedium)),
      ],
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        row(check, tr.ltStepMeaning),
        row(write, tr.ltStepWrite),
        row(speak || speakSkipped, speakSkipped ? tr.ltStepSpeakSkipped(ltLangName(tr, lang)) : tr.ltStepSpeak),
      ],
    );
  }
}

// ------------------------------------------------------------------ exercises
class _ExerciseStep extends StatefulWidget {
  final String lessonId;
  final Map<String, dynamic> q;
  final String locale;
  final ValueChanged<Map<String, dynamic>?> onProgress;
  final VoidCallback onNext;
  const _ExerciseStep({
    super.key,
    required this.lessonId,
    required this.q,
    required this.locale,
    required this.onProgress,
    required this.onNext,
  });
  @override
  State<_ExerciseStep> createState() => _ExerciseStepState();
}

class _ExerciseStepState extends State<_ExerciseStep> {
  Object? _answer;
  Map<String, dynamic>? _res;
  bool _busy = false;

  Future<void> _check() async {
    setState(() => _busy = true);
    try {
      final r = await TeachApi(context.read<AppState>().api).exercise(widget.lessonId, '${widget.q['id']}', _answer);
      _res = r;
      widget.onProgress(tMap(r['lesson']));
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
    final r = _res;
    return ListView(
      padding: Gap.screen,
      children: [
        Text(tr.ltExercise, style: AType.labelLarge.copyWith(color: t.muted)),
        const SizedBox(height: Gap.sm),
        TeachQuestion(
          q: widget.q,
          locale: widget.locale,
          answer: _answer,
          enabled: r == null,
          correct: r == null ? null : r['ok'] == true,
          onAnswer: (a) => setState(() => _answer = a),
        ),
        const SizedBox(height: Gap.md),
        if (r != null) ...[
          DsCard(
            tone: r['ok'] == true ? DsTone.success : DsTone.danger,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  r['ok'] == true ? tr.ltRight : tr.ltWrongAnswer('${r['right'] ?? ''}'),
                  key: const Key('lt-ex-result'),
                  style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700, color: t.text),
                ),
                const SizedBox(height: Gap.xs),
                Text(tl(context, r['explain']), style: AType.bodyMedium.copyWith(color: t.text)),
              ],
            ),
          ),
          const SizedBox(height: Gap.md),
          DsButton(
            key: const Key('lt-ex-next'),
            label: tr.ltNext,
            icon: Icons.arrow_forward_rounded,
            expand: true,
            onPressed: widget.onNext,
          ),
        ] else
          DsButton(
            key: const Key('lt-ex-check'),
            label: tr.ltCheck,
            busy: _busy,
            expand: true,
            onPressed: _answer == null ? null : _check,
          ),
        const SizedBox(height: Gap.xl),
      ],
    );
  }
}

// ------------------------------------------------------------------ writing / speaking task
class _TaskStep extends StatefulWidget {
  final Map<String, dynamic> lesson;
  final String locale;
  final ValueChanged<Map<String, dynamic>?> onProgress;
  final VoidCallback onNext;
  final bool showAiFeedback;
  const _TaskStep({
    required this.lesson,
    required this.locale,
    required this.onProgress,
    required this.onNext,
    this.showAiFeedback = false,
  });
  @override
  State<_TaskStep> createState() => _TaskStepState();
}

class _TaskStepState extends State<_TaskStep> {
  final TextEditingController _text = TextEditingController();
  late final VoiceDictation _voice = teachVoice(widget.locale);
  Map<String, dynamic>? _res;
  bool _busy = false;
  Map<String, dynamic>? _ai; // the AI feedback answer (IELTS-style tasks)
  bool _aiBusy = false;
  bool _bangla = false; // "বাংলায় বুঝুন": the Bangla help under the English question

  bool get _speaking => widget.lesson['kind'] == 'speaking';

  /// IELTS-style preparation: the question in English first (the real test is in English).
  bool get _ielts => ltLangOf('${widget.lesson['id']}') == 'iel';

  Future<void> _askAi() async {
    setState(() => _aiBusy = true);
    try {
      _ai = await TeachApi(context.read<AppState>().api).taskAi('${widget.lesson['id']}', _text.text);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
          ..clearSnackBars()
          ..showSnackBar(SnackBar(content: Text(teachError(AppLocalizations.of(context), e))));
      }
    }
    if (mounted) setState(() => _aiBusy = false);
  }

  @override
  void dispose() {
    _text.dispose();
    _voice.dispose();
    super.dispose();
  }

  Future<void> _check() async {
    setState(() => _busy = true);
    try {
      final r = await TeachApi(context.read<AppState>().api).task('${widget.lesson['id']}', _text.text);
      _res = r;
      widget.onProgress(tMap(r['lesson']));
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
    final l = widget.lesson;
    final r = _res;
    final model = tMap(l['model']);
    final checks = r != null ? tList(r['checks']) : tList(l['checks']);
    return ListView(
      padding: Gap.screen,
      children: [
        Text(_speaking ? tr.ltSpeakTask : tr.ltWriteTask, style: AType.labelLarge.copyWith(color: t.muted)),
        const SizedBox(height: Gap.sm),
        if (_ielts) ...[
          Text(
            '${tMap(l['task'])['en'] ?? tl(context, l['task'])}',
            key: const Key('lt-task-en'),
            style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700, color: t.text),
          ),
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: TextButton.icon(
              key: const Key('lt-task-bangla'),
              style: TextButton.styleFrom(minimumSize: const Size(48, 48)),
              onPressed: () => setState(() => _bangla = !_bangla),
              icon: Icon(_bangla ? Icons.expand_less_rounded : Icons.translate_rounded),
              label: Text(tr.ltExplainInBangla),
            ),
          ),
          if (_bangla)
            Text(
              '${tMap(l['task'])['bn'] ?? ''}',
              key: const Key('lt-task-bn'),
              style: AType.bodyMedium.copyWith(color: t.muted, height: 1.4),
            ),
        ] else
          Text(
            tl(context, l['task']),
            style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700, color: t.text),
          ),
        const SizedBox(height: Gap.sm),
        for (final c in checks)
          Row(
            children: [
              Icon(
                c['ok'] == true
                    ? Icons.check_circle_rounded
                    : c['ok'] == false
                    ? Icons.cancel_rounded
                    : Icons.radio_button_unchecked_rounded,
                size: 20,
                color: c['ok'] == true
                    ? Brand.success
                    : c['ok'] == false
                    ? Brand.danger
                    : t.muted,
              ),
              const SizedBox(width: Gap.xs),
              Expanded(
                child: Text(tl(context, c), style: AType.bodyMedium.copyWith(color: t.text)),
              ),
            ],
          ),
        const SizedBox(height: Gap.md),
        if (_speaking)
          LpHoldToSpeak(voice: _voice, heard: _text, label: tr.ltHoldToSpeak, onDone: (_) => setState(() {})),
        const SizedBox(height: Gap.sm),
        TextField(
          key: const Key('lt-task-text'),
          controller: _text,
          minLines: 4,
          maxLines: 8,
          decoration: InputDecoration(
            hintText: _speaking ? tr.ltSpokenHere : tr.ltWriteHere(ltInLang(tr, ltLangOf(widget.locale))),
          ),
          onChanged: (_) => setState(() {}),
        ),
        // live word counter (IELTS-style tasks): Bangla digits in Bangla
        if (_ielts && tInt(l['min_words']) > 0)
          Padding(
            padding: const EdgeInsets.only(top: Gap.xs),
            child: Text(
              ld(context, tr.ieltsWordCount(ltWordCount(_text.text), tInt(l['min_words']))),
              key: const Key('lt-task-words'),
              style: AType.bodySmall.copyWith(
                color: ltWordCount(_text.text) >= tInt(l['min_words']) ? Brand.success : t.muted,
              ),
            ),
          ),
        const SizedBox(height: Gap.sm),
        DsButton(
          key: const Key('lt-task-check'),
          label: tr.ltCheck,
          busy: _busy,
          expand: true,
          onPressed: _text.text.trim().isEmpty ? null : _check,
        ),
        // IELTS-style task (mockup 85, YES inbox 035): AI feedback with the exact live price on the
        // button (the same price the server charges for the IELTS writing/speaking feedback);
        // disabled while the answer box is empty; never shown in a free sample lesson
        if (widget.showAiFeedback && tMap(l['ai_feedback']).isNotEmpty) ...[
          const SizedBox(height: Gap.sm),
          DsButton(
            key: const Key('lt-task-ai'),
            label: ld(context, tr.ltAiFeedbackPrice(tInt(tMap(l['ai_feedback'])['credits']))),
            icon: Icons.auto_awesome_rounded,
            kind: DsButtonKind.secondary,
            busy: _aiBusy,
            expand: true,
            onPressed: _text.text.trim().isEmpty ? null : _askAi,
          ),
          if (_ai != null) _AiFeedbackBlock(result: _ai!),
        ],
        if (_ielts && l['affiliation_note'] != null)
          Padding(
            padding: const EdgeInsets.only(top: Gap.sm),
            child: Text(
              tl(context, l['affiliation_note']),
              key: const Key('lt-task-affiliation'),
              style: AType.bodySmall.copyWith(color: t.muted),
            ),
          ),
        if (r != null) ...[
          const SizedBox(height: Gap.md),
          DsCard(
            tone: r['passed'] == true ? DsTone.success : DsTone.danger,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  r['passed'] == true ? tr.ltTaskPassed : tr.ltTaskNotYet,
                  key: const Key('lt-task-result'),
                  style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700, color: t.text),
                ),
                Text(
                  tr.ltWordsCount(ld(context, tInt(r['words'])), ld(context, tInt(r['min_words']))),
                  style: AType.bodySmall.copyWith(color: t.muted),
                ),
                if (model.isNotEmpty) ...[
                  const SizedBox(height: Gap.sm),
                  Text(
                    tr.ltModelAnswer,
                    style: AType.labelLarge.copyWith(fontWeight: FontWeight.w700, color: t.text),
                  ),
                  Text('${model['target']}', style: AType.bodyLarge.copyWith(color: t.text)),
                  Text(tl(context, model), style: AType.bodyMedium.copyWith(color: t.muted)),
                ],
              ],
            ),
          ),
          const SizedBox(height: Gap.md),
          if (r['passed'] == true)
            DsButton(
              key: const Key('lt-task-next'),
              label: tr.ltNext,
              icon: Icons.arrow_forward_rounded,
              expand: true,
              onPressed: widget.onNext,
            ),
        ],
        const SizedBox(height: Gap.xl),
      ],
    );
  }
}

// ------------------------------------------------------------------ AI feedback (IELTS-style)
String _ltBand(Object? b) {
  if (b is! num) return '';
  return b == b.roundToDouble() ? '${b.toInt()}' : b.toStringAsFixed(1);
}

String _ltCrit(AppLocalizations tr, String id) => switch (id) {
  'task' => tr.ieltsCritTask,
  'coherence' => tr.ieltsCritCoherence,
  'lexical' => tr.ieltsCritLexical,
  'grammar' => tr.ieltsCritGrammar,
  'fluency' => tr.ieltsCritFluency,
  _ => tr.ieltsCritPronunciation,
};

class _AiFeedbackBlock extends StatelessWidget {
  final Map<String, dynamic> result;
  const _AiFeedbackBlock({required this.result});

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final state = '${result['ai_state'] ?? ''}';
    final ai = tMap(result['ai']);
    final charged = tInt(result['credits_charged']);
    final msg = switch (state) {
      'no_key' => tr.ieltsAiNotConnected,
      'credits' || 'user_limit' => tr.ieltsAiNoCredits,
      'unreadable' => tr.ieltsAiUnreadable,
      'busy' || 'budget' => tr.ieltsAiBusy,
      _ => null,
    };
    return Padding(
      key: const Key('lt-task-ai-result'),
      padding: const EdgeInsets.only(top: Gap.md),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (msg != null) DsCard(child: Text(msg, style: AType.bodyMedium.copyWith(color: t.text))),
          if (state == 'credits')
            TextButton.icon(
              style: TextButton.styleFrom(minimumSize: const Size.fromHeight(48)),
              onPressed: () => BuyInside.open(context, 'ielts', draftKept: true),
              icon: const Icon(Icons.bolt_rounded),
              label: Text(tr.biGetCredits),
            ),
          if (ai.isNotEmpty) ...[
            Text(tr.ieltsAiTitle, style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700, color: t.text)),
            if (ai['overall'] is num)
              Text(
                ld(context, '${tr.ieltsOverall}: ${tr.ieltsBandEstimate(_ltBand(ai['overall']))}'),
                style: AType.titleMedium.copyWith(color: t.text),
              ),
            for (final c in tList(ai['criteria']))
              Padding(
                padding: const EdgeInsets.only(top: Gap.sm),
                child: DsCard(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        ld(
                          context,
                          '${_ltCrit(tr, '${c['id']}')} — '
                          '${c['band'] is num ? tr.ieltsBandEstimate(_ltBand(c['band'])) : tr.ieltsNoBandText}',
                        ),
                        style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w700, color: t.text),
                      ),
                      const SizedBox(height: Gap.xs),
                      Text(tl(context, c), style: AType.bodyMedium.copyWith(color: t.text, height: 1.4)),
                    ],
                  ),
                ),
              ),
            if (tList(ai['fixes']).isNotEmpty) ...[
              const SizedBox(height: Gap.sm),
              Text(tr.ieltsFixes, style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w700, color: t.text)),
              for (final f in tList(ai['fixes']))
                Text('• ${tl(context, f)}', style: AType.bodyMedium.copyWith(color: t.text, height: 1.4)),
            ],
          ],
          if (charged > 0)
            Padding(
              padding: const EdgeInsets.only(top: Gap.xs),
              child: Text(ld(context, tr.ieltsAiCharged(charged)), style: AType.bodySmall.copyWith(color: t.muted)),
            ),
          if (result['estimate_label'] != null)
            Padding(
              padding: const EdgeInsets.only(top: Gap.xs),
              child: Text(tl(context, result['estimate_label']), style: AType.bodySmall.copyWith(color: t.muted)),
            ),
        ],
      ),
    );
  }
}

// ------------------------------------------------------------------ done
class _Done extends StatelessWidget {
  final Map<String, dynamic> progress;
  final String lessonId;
  final VoidCallback onRetry;
  const _Done({required this.progress, required this.lessonId, required this.onRetry});
  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final done = progress['done'] == true;
    final exN = tInt(progress['exercises']);
    final exRight = tInt(progress['exercises_right']);
    final unchecked = tInt(progress['speak_unchecked']);
    return ListView(
      padding: Gap.screen,
      children: [
        const SizedBox(height: Gap.xl),
        Icon(
          done ? Icons.emoji_events_rounded : Icons.replay_rounded,
          size: 64,
          color: done ? Brand.success : t.primary,
        ),
        const SizedBox(height: Gap.md),
        Text(
          done ? tr.ltLessonDone : tr.ltLessonNotDone,
          key: const Key('lt-done-title'),
          textAlign: TextAlign.center,
          style: AType.headlineSmall.copyWith(fontWeight: FontWeight.w800, color: t.text),
        ),
        const SizedBox(height: Gap.sm),
        Text(
          tr.ltCardsPassed(ld(context, tInt(progress['cards_passed'])), ld(context, tInt(progress['cards']))),
          textAlign: TextAlign.center,
          style: AType.bodyLarge.copyWith(color: t.text),
        ),
        if (exN > 0)
          Text(
            tr.ltExercisesRight(ld(context, exRight), ld(context, exN)),
            textAlign: TextAlign.center,
            style: AType.bodyLarge.copyWith(color: t.text),
          ),
        if (unchecked > 0)
          Text(
            tr.ltSpeakUncheckedN(ld(context, unchecked)),
            textAlign: TextAlign.center,
            style: AType.bodyMedium.copyWith(color: t.muted),
          ),
        const SizedBox(height: Gap.lg),
        if (!done && exN > 0 && tInt(progress['exercises_answered']) == exN)
          DsButton(
            key: const Key('lt-redo-ex'),
            label: tr.ltRedoExercises,
            icon: Icons.replay_rounded,
            expand: true,
            onPressed: () async {
              await TeachApi(context.read<AppState>().api).retryExercises(lessonId);
              onRetry();
            },
          ),
        if (!done && !(exN > 0 && tInt(progress['exercises_answered']) == exN))
          Text(
            tr.ltFinishAllCards,
            textAlign: TextAlign.center,
            style: AType.bodyMedium.copyWith(color: t.muted),
          ),
        const SizedBox(height: Gap.sm),
        DsButton.secondary(
          key: const Key('lt-back-path'),
          label: tr.ltBackToPath,
          expand: true,
          onPressed: () => Navigator.of(context).maybePop(),
        ),
      ],
    );
  }
}

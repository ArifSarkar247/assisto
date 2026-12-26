// quranshikhi — the Quran Shikhi LESSON CARD, intro, recitation task and done
// step on the shared teaching engine (owner 24 Dec, inbox 004 C + 006; Quran
// bilingual vision 9 Nov). Part of teach_lesson_screen.dart so it reuses the
// approved card's pieces (actions, speak feedback, quick-check options,
// checklist).
//
// Every card: the Arabic (Tanzil Uthmani, verbatim, Amiri Quran font, right to
// left), the Bangla pronunciation ("under review" until a qari approves), the
// Bangla AND English meaning where one applies (ayat: QuranEnc verbatim with
// source; letters / syllables / words: our own label or rule — never a written
// Quran meaning). Practice: Listen (licensed recitation, normal + slow; honest
// line when a card has none), Speak (Arabic speech-to-text, letters-only % +
// one Bangla tip, honest note), Write (tracing / building from pieces), quick
// check. No ads anywhere (no LpAdExit), no machine voice for Quran text.
part of 'teach_lesson_screen.dart';

String qsKindName(AppLocalizations tr, String kind) => switch (kind) {
  'letters' => tr.qsKindLetters,
  'grammar' => tr.qsKindRule,
  'ayat' => tr.qsKindAyat,
  'speaking' => tr.qsKindRecite,
  _ => teachKindName(tr, kind),
};

IconData qsKindIcon(String kind) => switch (kind) {
  'ayat' => Icons.menu_book_rounded,
  'grammar' => Icons.rule_rounded,
  'letters' => Icons.translate_rounded,
  _ => teachKindIcon(kind),
};

class _QuranIntro extends StatelessWidget {
  final Map<String, dynamic> lesson;
  final VoidCallback onStart;
  const _QuranIntro({required this.lesson, required this.onStart});

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final l = lesson;
    return ListView(
      padding: Gap.screen,
      children: [
        Row(
          children: [
            Icon(qsKindIcon('${l['kind']}'), color: t.primary),
            const SizedBox(width: Gap.sm),
            Expanded(
              child: Text(
                qsKindName(tr, '${l['kind']}'),
                style: AType.labelLarge.copyWith(color: t.primaryInk, fontWeight: FontWeight.w700),
              ),
            ),
          ],
        ),
        const SizedBox(height: Gap.sm),
        if (l['intro'] != null) QsBoth(pair: l['intro'], strongBangla: false),
        if (l['explain'] != null) ...[
          const SizedBox(height: Gap.sm),
          DsCard(
            key: const Key('qs-rule-explain'),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        tr.qsRuleTitle,
                        style: AType.titleMedium.copyWith(fontWeight: FontWeight.w800, color: t.text),
                      ),
                    ),
                    const QsPronReviewChip(),
                  ],
                ),
                const SizedBox(height: Gap.xs),
                // owner 25 Dec (inbox 020): tajweed texts keep "under review" until a
                // qualified teacher signs them off
                Text(
                  tr.qsRuleNeedsTeacher,
                  key: const Key('qs-rule-needs-teacher'),
                  style: AType.bodySmall.copyWith(color: t.muted),
                ),
                const SizedBox(height: Gap.sm),
                QsBoth(pair: l['explain'], style: AType.bodyLarge.copyWith(height: 1.6)),
              ],
            ),
          ),
        ],
        const SizedBox(height: Gap.md),
        Text(tr.qsSourceLine, style: AType.bodySmall.copyWith(color: t.muted)),
        const SizedBox(height: Gap.lg),
        DsButton(
          key: const Key('lt-intro-start'),
          label: tr.ltStartPractice,
          icon: Icons.arrow_forward_rounded,
          expand: true,
          onPressed: onStart,
        ),
        const SizedBox(height: Gap.xl),
      ],
    );
  }
}

/// The Quran Shikhi lesson card. Public for the gallery, the review screen
/// and widget tests. [lessonId] "review" = spaced-repetition review (quick
/// check only, as on the language card).
class QuranTeachCard extends StatefulWidget {
  final String lessonId;
  final Map<String, dynamic> item;
  final String sttLocale;
  final Map<String, dynamic> speakNote;
  final int tracePass;
  final int index;
  final int count;
  final ValueChanged<Map<String, dynamic>?> onProgress;
  final VoidCallback onNext;

  /// Gallery / mockup states: pronunciation already shown, write area open.
  final bool startRevealed;
  final bool startWriting;
  const QuranTeachCard({
    super.key,
    required this.lessonId,
    required this.item,
    this.sttLocale = 'ar-SA',
    this.speakNote = const {},
    this.tracePass = 70,
    required this.index,
    required this.count,
    required this.onProgress,
    required this.onNext,
    this.startRevealed = false,
    this.startWriting = false,
  });

  @override
  State<QuranTeachCard> createState() => _QuranTeachCardState();
}

class _QuranTeachCardState extends State<QuranTeachCard> {
  late final VoiceDictation _voice = teachVoice(widget.sttLocale);
  final TextEditingController _heard = TextEditingController();
  Map<String, dynamic>? _speak;
  int? _choice;
  bool? _choiceOk;
  bool? _tilesOk;
  bool _checkOk = false, _writeOk = false, _speakOk = false, _speakSkipped = false;
  bool _passed = false;
  bool _busy = false;
  late bool _writing = widget.startWriting;
  bool _noSpeech = false;
  late bool _reveal = widget.startRevealed;
  Timer? _heardCheck;

  TeachApi get _api => TeachApi(context.read<AppState>().api);
  String get _id => '${widget.item['id']}';
  bool get _review => widget.lessonId == 'review';
  String get _type => '${widget.item['type']}';

  @override
  void dispose() {
    _heardCheck?.cancel();
    _heard.dispose();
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

  Future<void> _pick(int i) async {
    setState(() => _choice = i);
    final r = await _post('check', i);
    if (r == null || !mounted) return;
    setState(() {
      _choiceOk = r['ok'] == true;
      _checkOk = _checkOk || _choiceOk == true;
      if (_choiceOk == true) _reveal = true;
    });
  }

  Future<void> _traced(QsTraceResult res) async {
    final r = await _post('write', res.toJson());
    if (r == null || !mounted) return;
    setState(() => _writeOk = _writeOk || r['ok'] == true);
  }

  Future<void> _built(List<String> order) async {
    final r = await _post('write', order);
    if (r == null || !mounted) return;
    setState(() {
      _tilesOk = r['ok'] == true;
      _writeOk = _writeOk || _tilesOk == true;
    });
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

  Future<void> _noArabicSpeech() async {
    final r = await _post('speak', 'unavailable');
    if (r == null || !mounted) return;
    setState(() => _speakSkipped = true);
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final it = widget.item;
    final ref = tMap(it['quran']);
    final forms = tMap(it['forms']);
    final ex = tMap(it['example']);
    final audio = tMap(it['audio']);
    final kind = '${it['check_kind'] ?? 'meaning'}';
    final trace = it['write_mode'] == 'trace';
    final hideTarget = _writing && !_writeOk && !trace;
    // owner inbox 028: while the ayah/word is hidden for building, nothing gives
    // it away — the Bangla reading, the meaning pair, the "say" name and the
    // example stay hidden until the learner presses Check once (the licensed
    // recitation for the card itself stays).
    final hideAnswer = hideTarget && _tilesOk == null;
    final showPron = _reveal || _checkOk || _review && _choiceOk != null;
    final done = _review ? _choiceOk != null : _passed;
    return ListView(
      padding: Gap.screen,
      children: [
        Row(
          children: [
            Expanded(
              child: Text(
                tr.ltCardOf(ld(context, widget.index + 1), ld(context, widget.count)),
                style: AType.labelLarge.copyWith(color: t.muted),
              ),
            ),
            if (it['heavy'] == true) _Tag(text: tr.qsHeavy, color: Brand.warning),
          ],
        ),
        const SizedBox(height: Gap.sm),
        DsHeroCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: [
                  _Tag(
                    text: switch (_type) {
                      'letter' => tr.qsTypeLetter,
                      'sound' => tr.qsTypeSound,
                      'word' => tr.qsTypeWord,
                      _ => tr.qsTypeAyah,
                    },
                    color: Brand.info,
                  ),
                  const SizedBox(width: Gap.sm),
                  if (ref.isNotEmpty)
                    Expanded(
                      child: Text(
                        qsRefLabel(context, ref),
                        key: ValueKey('qs-ref-$_id'),
                        textAlign: TextAlign.end,
                        style: AType.labelMedium.copyWith(color: t.muted),
                      ),
                    ),
                ],
              ),
              const SizedBox(height: Gap.sm),
              Semantics(
                label: hideTarget ? tr.ltHiddenWhileWriting : '${it['target']}',
                excludeSemantics: true,
                child: Text(
                  hideTarget ? '• • •' : '${it['target']}',
                  key: ValueKey('qs-target-$_id'),
                  textAlign: TextAlign.center,
                  textDirection: TextDirection.rtl,
                  style: qsArabicStyle(context, _type),
                ),
              ),
              if (ref.isNotEmpty) const SizedBox(height: Gap.sm),
              if (ref.isNotEmpty)
                Text(
                  tr.qvSourceTanzil,
                  textAlign: TextAlign.center,
                  style: AType.bodySmall.copyWith(color: t.muted),
                ),
              const SizedBox(height: Gap.sm),
              // ---- Bangla pronunciation (hidden until the learner has tried to read)
              Row(
                children: [
                  Icon(Icons.record_voice_over_outlined, size: 18, color: t.primaryInk),
                  const SizedBox(width: Gap.xs),
                  Expanded(
                    child: hideAnswer
                        ? Text(
                            tr.ltHiddenUntilCheck,
                            key: ValueKey('qs-pron-hidden-$_id'),
                            style: AType.bodyMedium.copyWith(color: t.muted),
                          )
                        : showPron
                        ? Text(
                            '${it['pron_bn']}',
                            key: ValueKey('qs-pron-$_id'),
                            style: AType.titleMedium.copyWith(color: t.primaryInk, fontWeight: FontWeight.w700),
                          )
                        : TextButton(
                            key: ValueKey('qs-reveal-$_id'),
                            style: TextButton.styleFrom(alignment: Alignment.centerLeft, padding: EdgeInsets.zero),
                            onPressed: () => setState(() => _reveal = true),
                            child: Text(tr.qsShowPron),
                          ),
                  ),
                  const SizedBox(width: Gap.xs),
                  QsPronReviewChip(human: it['pron_review'] == 'human'),
                ],
              ),
              const SizedBox(height: Gap.md),
              if (_type == 'ayah' && ref.isNotEmpty)
                QsMeaning(surah: tInt(ref['s']), ayah: tInt(ref['a']))
              else if ((showPron || kind == 'pron') && !hideAnswer)
                QsBoth(pair: it, strongBangla: true),
            ],
          ),
        ),
        if (forms.length > 1) ...[
          const SizedBox(height: Gap.md),
          DsCard(
            key: ValueKey('qs-forms-$_id'),
            padding: const EdgeInsets.all(Gap.md),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(
                  tr.qsForms,
                  style: AType.labelLarge.copyWith(color: t.muted, fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: Gap.xs),
                Wrap(
                  alignment: WrapAlignment.spaceAround,
                  spacing: Gap.md,
                  runSpacing: Gap.sm,
                  textDirection: TextDirection.rtl,
                  children: [
                    for (final k in const ['isolated', 'initial', 'medial', 'final'])
                      if (forms[k] != null)
                        Column(
                          children: [
                            Text(
                              '${forms[k]}',
                              textDirection: TextDirection.rtl,
                              style: AType.bodyLarge.copyWith(
                                fontFamily: kQsArabicFont,
                                fontSize: 36,
                                height: 1.5,
                                color: t.text,
                              ),
                            ),
                            Text(switch (k) {
                              'isolated' => tr.qsFormIsolated,
                              'initial' => tr.qsFormInitial,
                              'medial' => tr.qsFormMedial,
                              _ => tr.qsFormFinal,
                            }, style: AType.labelSmall.copyWith(color: t.muted)),
                          ],
                        ),
                  ],
                ),
              ],
            ),
          ),
        ],
        if (it['note'] != null) ...[
          const SizedBox(height: Gap.md),
          DsCard(
            padding: const EdgeInsets.all(Gap.md),
            child: QsBoth(pair: it['note'], style: AType.bodyMedium.copyWith(height: 1.5)),
          ),
        ],
        const SizedBox(height: Gap.md),
        // ---- Listen (licensed) / Write
        QsListen(
          key: ValueKey('qs-listen-row-$_id'),
          audio: audio,
          onListened: _review ? null : () => _post('listen', true),
        ),
        const SizedBox(height: Gap.sm),
        _Action(
          key: ValueKey('lt-write-$_id'),
          icon: trace ? Icons.gesture_rounded : Icons.view_week_rounded,
          label: trace ? tr.qsTrace : tr.qsBuild,
          done: _writeOk,
          onTap: () => setState(() => _writing = !_writing),
        ),
        if (_writing) ...[
          const SizedBox(height: Gap.md),
          DsCard(
            padding: const EdgeInsets.all(Gap.md),
            child: trace
                ? QsTracePad(
                    key: ValueKey('qs-trace-$_id'),
                    glyph: '${it['target']}',
                    busy: _busy,
                    passPct: widget.tracePass,
                    onResult: _traced,
                  )
                : QsTileBuilder(
                    key: ValueKey('qs-tiles-$_id'),
                    tiles: [for (final x in (it['tiles'] as List? ?? const [])) '$x'],
                    busy: _busy,
                    ok: _tilesOk,
                    onSubmit: _built,
                  ),
          ),
        ],
        const SizedBox(height: Gap.md),
        // ---- Speak (Arabic speech-to-text, letters only — honest note)
        if (!hideAnswer && '${it['say'] ?? ''}'.isNotEmpty && '${it['say']}' != '${it['target']}') ...[
          Text(
            tr.qsSayName('${it['say']}'),
            key: ValueKey('qs-sayname-$_id'),
            style: AType.bodyLarge.copyWith(fontWeight: FontWeight.w700, color: t.text),
          ),
          const SizedBox(height: Gap.xs),
        ],
        LpHoldToSpeak(
          voice: _voice,
          heard: _heard,
          label: tr.qsHoldToRecite,
          enabled: !_busy,
          onDone: _heardText,
          onHeld: (_) {
            if (!_voice.lastStartListened && mounted) setState(() => _noSpeech = true);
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
            key: ValueKey('qs-nospeech-$_id'),
            onPressed: _busy ? null : _noArabicSpeech,
            icon: const Icon(Icons.mic_off_rounded),
            label: Text(tr.qsNoArabicSpeech),
          ),
        ],
        if (_speakSkipped)
          Padding(
            padding: const EdgeInsets.only(top: Gap.xs),
            child: Text(
              tr.qsReciteNotChecked,
              key: const Key('qs-speak-skipped'),
              style: AType.bodySmall.copyWith(color: t.muted),
            ),
          ),
        if (widget.speakNote.isNotEmpty) ...[
          const SizedBox(height: Gap.xs),
          QsBoth(key: const Key('qs-speak-note'), pair: widget.speakNote, style: AType.bodySmall),
        ],
        if (ex.isNotEmpty && hideAnswer) ...[
          const SizedBox(height: Gap.md),
          DsCard(
            key: ValueKey('qs-example-hidden-$_id'),
            padding: const EdgeInsets.all(Gap.md),
            child: Text(tr.ltHiddenUntilCheck, style: AType.bodyMedium.copyWith(color: t.muted)),
          ),
        ],
        if (ex.isNotEmpty && !hideAnswer) ...[
          const SizedBox(height: Gap.md),
          DsCard(
            key: ValueKey('qs-example-$_id'),
            padding: const EdgeInsets.all(Gap.md),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(
                  tr.qsExampleQuran,
                  style: AType.labelLarge.copyWith(color: t.muted, fontWeight: FontWeight.w700),
                ),
                Text(
                  '${ex['target']}',
                  textDirection: TextDirection.rtl,
                  textAlign: TextAlign.center,
                  style: AType.bodyLarge.copyWith(fontFamily: kQsArabicFont, fontSize: 34, height: 1.8, color: t.text),
                ),
                Text(
                  '${ex['pron_bn']}',
                  style: AType.bodyLarge.copyWith(color: t.primaryInk, fontWeight: FontWeight.w600),
                ),
                if (tMap(ex['quran']).isNotEmpty)
                  Text(qsRefLabel(context, tMap(ex['quran'])), style: AType.bodySmall.copyWith(color: t.muted)),
              ],
            ),
          ),
        ],
        const SizedBox(height: Gap.md),
        // ---- quick check
        Text(
          tr.qsQuickCheck,
          style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700, color: t.text),
        ),
        if (it['check_prompt'] != null) QsBoth(pair: it['check_prompt'], style: AType.bodyMedium),
        const SizedBox(height: Gap.sm),
        // the reading choices would read the ayah aloud while it is being built
        if (hideAnswer && kind == 'pron')
          Text(
            tr.ltHiddenUntilCheck,
            key: ValueKey('qs-check-hidden-$_id'),
            style: AType.bodyMedium.copyWith(color: t.muted),
          )
        else
        for (final (i, o) in tList(it['check']).indexed)
          Padding(
            padding: const EdgeInsets.only(bottom: Gap.sm),
            child: _CheckOption(
              key: ValueKey('lt-check-$_id-$i'),
              text: kind == 'pron' || '${o['bn']}' == '${o['en']}' ? '${o['bn']}' : '${o['bn']}\n${o['en']}',
              selected: _choice == i,
              ok: _choice == i ? _choiceOk : null,
              onTap: _busy || _checkOk ? null : () => _pick(i),
            ),
          ),
        if (_choiceOk == false)
          Text(
            tr.qsTryAgain,
            key: const Key('qs-try-again'),
            style: AType.bodyMedium.copyWith(color: Brand.onTint(context, Brand.danger)),
          ),
        const SizedBox(height: Gap.md),
        if (!_review)
          _QsChecklist(check: _checkOk, write: _writeOk, speak: _speakOk, speakSkipped: _speakSkipped, trace: trace),
        const SizedBox(height: Gap.md),
        DsButton(
          key: ValueKey('lt-next-$_id'),
          label: done ? tr.ltNext : (_review ? tr.ltFinishCardFirst : tr.qsFinishCardFirst),
          icon: done ? Icons.arrow_forward_rounded : null,
          expand: true,
          onPressed: done ? widget.onNext : null,
        ),
        const SizedBox(height: Gap.xl),
      ],
    );
  }
}

class _QsChecklist extends StatelessWidget {
  final bool check, write, speak, speakSkipped, trace;
  const _QsChecklist({
    required this.check,
    required this.write,
    required this.speak,
    required this.speakSkipped,
    required this.trace,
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
        row(check, tr.qsStepCheck),
        row(write, trace ? tr.qsStepTrace : tr.qsStepBuild),
        row(speak || speakSkipped, speakSkipped ? tr.qsStepReciteSkipped : tr.qsStepRecite),
      ],
    );
  }
}

/// Full recitation / speaking task: recite with the Arabic speech engine (or,
/// on a phone without one, write what you read — it is still checked), then
/// the server checks each part letter by letter. No machine voice.
class _QuranTaskStep extends StatefulWidget {
  final Map<String, dynamic> lesson;
  final ValueChanged<Map<String, dynamic>?> onProgress;
  final VoidCallback onNext;
  const _QuranTaskStep({required this.lesson, required this.onProgress, required this.onNext});
  @override
  State<_QuranTaskStep> createState() => _QuranTaskStepState();
}

class _QuranTaskStepState extends State<_QuranTaskStep> {
  final TextEditingController _text = TextEditingController();
  late final VoiceDictation _voice = teachVoice('${widget.lesson['stt_locale'] ?? 'ar-SA'}');
  Map<String, dynamic>? _res;
  bool _busy = false;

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
        Text(tr.qsKindRecite, style: AType.labelLarge.copyWith(color: t.muted)),
        const SizedBox(height: Gap.sm),
        QsBoth(pair: l['task'], style: AType.titleMedium, strongBangla: true),
        const SizedBox(height: Gap.sm),
        for (final c in checks)
          Padding(
            padding: const EdgeInsets.only(bottom: Gap.xxs),
            child: Row(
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
          ),
        if (model.isNotEmpty) ...[
          const SizedBox(height: Gap.sm),
          DsCard(
            padding: const EdgeInsets.all(Gap.md),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(
                  '${model['target']}',
                  textDirection: TextDirection.rtl,
                  textAlign: TextAlign.center,
                  style: AType.bodyLarge.copyWith(fontFamily: kQsArabicFont, fontSize: 26, height: 2.0, color: t.text),
                ),
                Text('${model['bn']}', style: AType.bodyMedium.copyWith(color: t.primaryInk)),
              ],
            ),
          ),
        ],
        const SizedBox(height: Gap.md),
        LpHoldToSpeak(voice: _voice, heard: _text, label: tr.qsHoldToRecite, onDone: (_) => setState(() {})),
        const SizedBox(height: Gap.sm),
        TextField(
          key: const Key('lt-task-text'),
          controller: _text,
          minLines: 3,
          maxLines: 8,
          textDirection: TextDirection.rtl,
          decoration: InputDecoration(hintText: tr.qsRecitedHere),
          onChanged: (_) => setState(() {}),
        ),
        const SizedBox(height: Gap.xs),
        if (l['speak_note'] != null) QsBoth(pair: l['speak_note'], style: AType.bodySmall),
        const SizedBox(height: Gap.sm),
        DsButton(
          key: const Key('lt-task-check'),
          label: tr.ltCheck,
          busy: _busy,
          expand: true,
          onPressed: _text.text.trim().isEmpty ? null : _check,
        ),
        if (r != null) ...[
          const SizedBox(height: Gap.md),
          DsCard(
            tone: r['passed'] == true ? DsTone.success : DsTone.danger,
            child: Text(
              r['passed'] == true ? tr.qsTaskPassed : tr.qsTaskNotYet,
              key: const Key('lt-task-result'),
              style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700, color: t.text),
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

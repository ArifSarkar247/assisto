// sales-setup (REMAINING_WORK new-2; owner yes with condition, inbox 031,
// mockup 81): "5-minute shop setup" for the AI sales agent — five short
// questions (delivery, shop address, hours, payment, returns). The server
// parses each answer by rules (no AI cost), shows what it understood before
// anything is saved, and "Later" keeps a field NOT SET — the AI then says the
// shop will confirm, never \u09F30 and never an invented address or return rule
// (backend core/bizai_setup.py). Behind the switch sales_setup_interview.
// Strings: the bilingual table below (no Bangla glyphs in this file).
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../api.dart';
import '../ds/ds.dart';
import '../theme.dart';

abstract class SalesSetupSource {
  Future<Map<String, dynamic>> state();
  Future<Map<String, dynamic>> preview(String key, String text);
  Future<Map<String, dynamic>> save(String key, String text);
}

class ApiSalesSetupSource implements SalesSetupSource {
  final ApiClient api;
  ApiSalesSetupSource(this.api);
  @override
  Future<Map<String, dynamic>> state() => api.getJson('/bizai/setup');
  @override
  Future<Map<String, dynamic>> preview(String key, String text) =>
      api.postJson('/bizai/setup/preview', {'key': key, 'text': text});
  @override
  Future<Map<String, dynamic>> save(String key, String text) =>
      api.postJson('/bizai/setup/save', {'key': key, 'text': text});
}

bool _bn(BuildContext c) => Localizations.localeOf(c).languageCode == 'bn';

String ssStr(BuildContext c, String key) {
  final p = _ssStrings[key];
  if (p == null) return key;
  return _bn(c) ? p[0] : p[1];
}

String _digits(BuildContext c, int n) {
  if (!_bn(c)) return '$n';
  return String.fromCharCodes('$n'.runes.map((r) => 0x09E6 + r - 0x30));
}

const Map<String, List<String>> _ssStrings = {
  'ssTitle': ['\u09EB \u09AE\u09BF\u09A8\u09BF\u099F\u09C7 \u09A6\u09CB\u0995\u09BE\u09A8 \u09B8\u09C7\u099F\u0986\u09AA', '5-minute shop setup'],
  'ssQ': ['\u09AA\u09CD\u09B0\u09B6\u09CD\u09A8 {n}/{t}', 'Question {n} of {t}'],
  'ssInside': ['\u09A2\u09BE\u0995\u09BE\u09B0 \u09AD\u09C7\u09A4\u09B0\u09C7 (\u099F\u09BE\u0995\u09BE)', 'Inside Dhaka (taka)'],
  'ssOutside': ['\u09A2\u09BE\u0995\u09BE\u09B0 \u09AC\u09BE\u0987\u09B0\u09C7 (\u099F\u09BE\u0995\u09BE)', 'Outside Dhaka (taka)'],
  'ssFreeOver': ['\u098F\u09B0 \u09AC\u09C7\u09B6\u09BF \u0995\u09C7\u09A8\u09BE\u09AF\u09BC \u09AB\u09CD\u09B0\u09BF (\u0990\u099A\u09CD\u099B\u09BF\u0995)', 'Free over (optional)'],
  'ssAnswer': ['\u0986\u09AA\u09A8\u09BE\u09B0 \u0989\u09A4\u09CD\u09A4\u09B0', 'Your answer'],
  'ssCheck': ['\u09A6\u09C7\u0996\u09C1\u09A8 \u0995\u09C0 \u09AC\u09C1\u099D\u09B2\u09BE\u09AE', 'See what I understood'],
  'ssSave': ['\u09B8\u09C7\u09AD \u0995\u09B0\u09C1\u09A8', 'Save'],
  'ssLater': ['\u09AA\u09B0\u09C7', 'Later'],
  'ssUnderstood': ['\u09AF\u09BE \u09B8\u09C7\u09AD \u09B9\u09AC\u09C7:', 'What will be saved:'],
  'ssSaved': ['\u09B8\u09C7\u09AD \u09B9\u09AF\u09BC\u09C7\u099B\u09C7:', 'Saved:'],
  'ssReviewNote': ['\u09AA\u09CD\u09B0\u09A4\u09BF\u099F\u09BF \u0989\u09A4\u09CD\u09A4\u09B0 \u0986\u09AA\u09A8\u09BF \u09A6\u09C7\u0996\u09C7 "\u09B8\u09C7\u09AD" \u099A\u09BE\u09AA\u09B2\u09C7 \u09A4\u09AC\u09C7\u0987 \u0995\u09BE\u099C\u09C7 \u09B2\u09BE\u0997\u09C7। \u09AF\u09BE \u09B8\u09C7\u09AD \u09A8\u09C7\u0987, AI \u09A4\u09BE \u0995\u0996\u09A8\u09CB \u09AC\u09B2\u09AC\u09C7 \u09A8\u09BE — \u0995\u09CD\u09B0\u09C7\u09A4\u09BE\u0995\u09C7 \u09AC\u09B2\u09AC\u09C7 \u09A6\u09CB\u0995\u09BE\u09A8 \u099C\u09BE\u09A8\u09BE\u09AC\u09C7।', 'Each answer is used only after you review it and tap "Save". The AI never states what is not saved — it tells the buyer the shop will confirm.'],
  'ssDone': ['\u09B8\u09C7\u099F\u0986\u09AA \u09B6\u09C7\u09B7 — AI \u098F\u0996\u09A8 \u0986\u09AA\u09A8\u09BE\u09B0 \u09A8\u09BF\u099C\u09C7\u09B0 \u0995\u09A5\u09BE\u09AF\u09BC \u0989\u09A4\u09CD\u09A4\u09B0 \u09A6\u09C7\u09AC\u09C7।', 'Setup complete — the AI now answers in your own words.'],
  'ssSkipped': ['\u098F\u09A1\u09BC\u09BF\u09AF\u09BC\u09C7 \u09AF\u09BE\u0993\u09AF\u09BC\u09BE \u09AA\u09CD\u09B0\u09B6\u09CD\u09A8 \u09B6\u09C7\u09B7\u09C7 \u0986\u09AC\u09BE\u09B0 \u0986\u09B8\u09AC\u09C7।', 'Skipped questions come back at the end.'],
  'ssLoadFail': ['\u09B2\u09CB\u09A1 \u09B9\u09AF\u09BC\u09A8\u09BF — \u0986\u09AC\u09BE\u09B0 \u099A\u09C7\u09B7\u09CD\u099F\u09BE \u0995\u09B0\u09C1\u09A8।', 'Could not load — try again.'],
  'ssRetry': ['\u0986\u09AC\u09BE\u09B0 \u099A\u09C7\u09B7\u09CD\u099F\u09BE', 'Try again'],
  'ssErr_no_amount': ['\u099F\u09BE\u0995\u09BE\u09B0 \u0985\u0999\u09CD\u0995 \u09AA\u09BE\u0987\u09A8\u09BF — \u09AF\u09C7\u09AE\u09A8 \u09EC\u09E6 \u0993 \u09E7\u09E8\u09E6 \u09B2\u09BF\u0996\u09C1\u09A8।', 'No amount found — write e.g. 60 and 120.'],
  'ssErr_bad_amount': ['\u098F\u0987 \u09A1\u09C7\u09B2\u09BF\u09AD\u09BE\u09B0\u09BF \u099A\u09BE\u09B0\u09CD\u099C\u099F\u09BF \u09A0\u09BF\u0995 \u09AE\u09A8\u09C7 \u09B9\u099A\u09CD\u099B\u09C7 \u09A8\u09BE — \u0986\u09AC\u09BE\u09B0 \u09A6\u09C7\u0996\u09C7 \u09B2\u09BF\u0996\u09C1\u09A8।', 'That delivery charge does not look right — check it and write it again.'],
  'ssErr_too_short': ['\u0986\u09B0\u09C7\u0995\u099F\u09C1 \u09B2\u09BF\u0996\u09C1\u09A8।', 'Write a little more.'],
  'ssErr_too_long': ['\u09E9\u09E6\u09E6 \u0985\u0995\u09CD\u09B7\u09B0\u09C7\u09B0 \u09AE\u09A7\u09CD\u09AF\u09C7 \u09B2\u09BF\u0996\u09C1\u09A8।', 'Keep it within 300 characters.'],
  'ssErr_empty': ['\u0989\u09A4\u09CD\u09A4\u09B0 \u09B2\u09BF\u0996\u09C1\u09A8, \u09AC\u09BE "\u09AA\u09B0\u09C7" \u099A\u09BE\u09AA\u09C1\u09A8।', 'Write an answer, or tap "Later".'],
  'ssErrGeneric': ['\u098F\u0996\u09A8 \u0995\u09B0\u09BE \u0997\u09C7\u09B2 \u09A8\u09BE — \u0986\u09AC\u09BE\u09B0 \u099A\u09C7\u09B7\u09CD\u099F\u09BE \u0995\u09B0\u09C1\u09A8।', 'Could not do that now — please try again.'],
};

class SalesSetupScreen extends StatefulWidget {
  final SalesSetupSource source;
  const SalesSetupScreen({super.key, required this.source});

  @override
  State<SalesSetupScreen> createState() => _SalesSetupScreenState();
}

class _SalesSetupScreenState extends State<SalesSetupScreen> {
  Map<String, dynamic>? _st;
  bool _loading = true, _failed = false, _busy = false;
  String? _preview, _savedLine, _err;
  final _answer = TextEditingController();
  final _inside = TextEditingController();
  final _outside = TextEditingController();
  final _freeOver = TextEditingController();

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    for (final c in [_answer, _inside, _outside, _freeOver]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _failed = false;
    });
    try {
      _st = await widget.source.state();
    } catch (_) {
      _failed = true;
    }
    if (mounted) setState(() => _loading = false);
  }

  String get _key => '${_st?['next'] ?? ''}';

  String _text() {
    if (_key != 'delivery') return _answer.text.trim();
    final parts = <String>[];
    if (_inside.text.trim().isNotEmpty) parts.add('inside ${_inside.text.trim()}');
    if (_outside.text.trim().isNotEmpty) parts.add('outside ${_outside.text.trim()}');
    if (_freeOver.text.trim().isNotEmpty) parts.add('free over ${_freeOver.text.trim()}');
    return parts.join(', ');
  }

  String _errText(Object e) {
    final r = e is ApiException ? (e.reason ?? '') : '';
    final k = 'ssErr_$r';
    return _ssStrings.containsKey(k) ? ssStr(context, k) : ssStr(context, 'ssErrGeneric');
  }

  Future<void> _check() async {
    setState(() {
      _busy = true;
      _err = null;
    });
    try {
      final r = await widget.source.preview(_key, _text());
      _preview = '${r['preview'] ?? ''}';
    } catch (e) {
      _preview = null;
      if (mounted) _err = _errText(e);
    }
    if (mounted) setState(() => _busy = false);
  }

  Future<void> _save({bool later = false}) async {
    setState(() {
      _busy = true;
      _err = null;
    });
    try {
      final r = await widget.source.save(_key, later ? 'later' : _text());
      _savedLine = '${r['saved'] ?? ''}';
      _st = (r['state'] as Map?)?.cast<String, dynamic>() ?? _st;
      _preview = null;
      for (final c in [_answer, _inside, _outside, _freeOver]) {
        c.clear();
      }
    } catch (e) {
      if (mounted) _err = _errText(e);
    }
    if (mounted) setState(() => _busy = false);
  }

  Widget _note(IconData icon, String text, {bool ok = false, bool warn = false, Key? key}) {
    final a = AssistoTokens.of(context);
    final (bg, ink) = ok
        ? (a.successContainer, a.onSuccessContainer)
        : warn
            ? (a.warningContainer, a.onWarningContainer)
            : (a.infoContainer, a.onInfoContainer);
    return Container(
      key: key,
      width: double.infinity,
      padding: const EdgeInsets.all(Gap.md),
      decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(DsRadius.card)),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(icon, color: ink, size: 20),
        const SizedBox(width: Gap.sm),
        Expanded(child: Text(text, style: AType.bodyMedium.copyWith(color: ink))),
      ]),
    );
  }

  Widget _money(TextEditingController c, String label, Key key) => Padding(
        padding: const EdgeInsets.only(bottom: Gap.sm),
        child: TextField(
          key: key,
          controller: c,
          keyboardType: TextInputType.number,
          inputFormatters: [LengthLimitingTextInputFormatter(7)],
          decoration: InputDecoration(labelText: label, prefixText: '\u09F3 '),
        ),
      );

  @override
  Widget build(BuildContext context) {
    final st = _st;
    return Scaffold(
      appBar: AppBar(title: Text(ssStr(context, 'ssTitle'))),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _failed || st == null
              ? ListView(padding: const EdgeInsets.all(Gap.lg), children: [
                  _note(Icons.cloud_off_rounded, ssStr(context, 'ssLoadFail'), warn: true),
                  const SizedBox(height: Gap.md),
                  DsButton.secondary(label: ssStr(context, 'ssRetry'), onPressed: _load),
                ])
              : _content(st),
    );
  }

  Widget _content(Map<String, dynamic> st) {
    final total = (st['total'] as num?)?.toInt() ?? 5;
    final done = (st['done'] as num?)?.toInt() ?? 0;
    final complete = st['complete'] == true;
    return ListView(padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, 120), children: [
      ClipRRect(
        borderRadius: BorderRadius.circular(Radii.pill),
        child: LinearProgressIndicator(value: total == 0 ? 0 : done / total, minHeight: 6),
      ),
      const SizedBox(height: Gap.xs),
      Text(
        ssStr(context, 'ssQ')
            .replaceFirst('{n}', _digits(context, complete ? total : done + 1))
            .replaceFirst('{t}', _digits(context, total)),
        key: const ValueKey('ss-progress'),
        style: AType.bodySmall.copyWith(color: Theme.of(context).colorScheme.ds.muted),
      ),
      const SizedBox(height: Gap.md),
      if (_savedLine != null && _savedLine!.isNotEmpty) ...[
        _note(Icons.check_circle_rounded, '${ssStr(context, 'ssSaved')} $_savedLine', ok: true,
            key: const ValueKey('ss-saved')),
        const SizedBox(height: Gap.md),
      ],
      if (complete)
        _note(Icons.verified_rounded, ssStr(context, 'ssDone'), ok: true, key: const ValueKey('ss-done'))
      else ...[
        _note(Icons.smart_toy_rounded, '${st['question'] ?? ''}', key: const ValueKey('ss-question')),
        const SizedBox(height: Gap.md),
        if (_key == 'delivery') ...[
          _money(_inside, ssStr(context, 'ssInside'), const ValueKey('ss-inside')),
          _money(_outside, ssStr(context, 'ssOutside'), const ValueKey('ss-outside')),
          _money(_freeOver, ssStr(context, 'ssFreeOver'), const ValueKey('ss-free-over')),
        ] else
          TextField(
            key: const ValueKey('ss-answer'),
            controller: _answer,
            minLines: 1,
            maxLines: 4,
            inputFormatters: [LengthLimitingTextInputFormatter(300)],
            decoration: InputDecoration(labelText: ssStr(context, 'ssAnswer')),
          ),
        const SizedBox(height: Gap.sm),
        if (_err != null) ...[
          _note(Icons.error_outline_rounded, _err!, warn: true, key: const ValueKey('ss-error')),
          const SizedBox(height: Gap.sm),
        ],
        if (_preview != null) ...[
          _note(Icons.visibility_rounded, '${ssStr(context, 'ssUnderstood')} $_preview',
              key: const ValueKey('ss-preview')),
          const SizedBox(height: Gap.sm),
        ],
        Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
          DsButton.secondary(
              key: const ValueKey('ss-check'),
              label: ssStr(context, 'ssCheck'),
              onPressed: _busy ? null : _check),
          DsButton(
              key: const ValueKey('ss-save'),
              label: ssStr(context, 'ssSave'),
              busy: _busy,
              onPressed: _busy || _preview == null ? null : _save),
          TextButton(
              key: const ValueKey('ss-later'),
              onPressed: _busy ? null : () => _save(later: true),
              child: Text(ssStr(context, 'ssLater'))),
        ]),
        if ((st['skipped'] as List?)?.isNotEmpty == true) ...[
          const SizedBox(height: Gap.sm),
          Text(ssStr(context, 'ssSkipped'),
              style: AType.bodySmall.copyWith(color: Theme.of(context).colorScheme.ds.muted)),
        ],
      ],
      const SizedBox(height: Gap.md),
      Text(ssStr(context, 'ssReviewNote'),
          style: AType.bodySmall.copyWith(color: Theme.of(context).colorScheme.ds.muted)),
    ]);
  }
}

import '../ads/ad_placements.dart' show AdExit, AdExitPlacement;
import '../feature_gates.dart' show kShowKeySeams;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../ads/ad_banner_slot.dart' show AdBannerSlot;
import '../api.dart' show ApiException;
import '../payments/credits_out_sheet.dart' show CreditsOut; // nai-3: 402
import '../l10n/app_localizations.dart';
import '../state.dart';
import '../theme.dart';
import '../ds/ds.dart';
import '../widgets/skeleton.dart';
import '../services/error_kind.dart' show serverFailText; // qa2
import '../widgets/local_digits.dart'; // lifebar
import 'package:assisto/widgets/app_sheet.dart' show withNavBarInset; // lifebar

/// CONTRACT / AGREEMENT ANALYZER (#30, SPEC v2.1 §8, ADVANCED).
///
/// Paste the text of a contract, lease, loan agreement or terms-of-service and
/// a DETERMINISTIC rule engine flags common RISK clauses (auto-renewal,
/// penalty, lock-in, one-sided termination, hidden fees, jurisdiction, …),
/// gives a plain-language summary, and a "things to verify before you sign"
/// checklist. Analyses can be saved and reopened.
///
/// The on-screen rules MIRROR backend/core/logic/contract_analyzer.py VERBATIM
/// (same seed phrases, same severities, same worst-first sort) so the result
/// is identical offline and the backend tests pin it.
///
/// NEVER LEGAL ADVICE — this is a review helper, not a lawyer. Every result
/// shows the honest marker + "consult a professional". A DEEPER, model-read
/// analysis is key-gated: when the owner connects an AI key (Integrations →
/// Anthropic/AI), the executor can route the text to the real provider; until
/// then the deterministic layer works fully. See up_contractcost_integration.md.
///
/// Persistence (generic api helpers, no api.dart edit):
///   listItems('contract/analyses') → [{id, title, text, saved_at}]
/// create/update/deleteItem on the same path; each row round-trips as
/// {id, ...data} through one flexible per-user JSON collection.
///
/// ZERO Bangla literals — every string is an AppLocalizations getter; the
/// rule-seed phrases used for matching live in the engine mirror below as
/// neutral ASCII English seeds (the bn seeds stay server-side, matched there);
/// the Dart layer matches English seeds locally and is honest that a deeper
/// read needs the key. No U+0980–U+09FF appears in this file.
class ContractAnalyzerScreen extends StatefulWidget {
  const ContractAnalyzerScreen({super.key});
  @override
  State<ContractAnalyzerScreen> createState() => _ContractAnalyzerScreenState();
}

const String _analysesPath = 'contract/analyses';

// ------------------------------------------------------- engine mirror
// Deterministic rule set mirroring contract_analyzer.py. English ASCII seeds
// only (keeps this file Bangla-free); the server adds bn seeds for pasted
// Bangla text. Severity keys are localised + coloured by the UI.
class _Rule {
  final String kind;
  final String severity; // high | medium | low
  final List<String> patterns;
  const _Rule(this.kind, this.severity, this.patterns);
}

const List<_Rule> _rules = [
  _Rule('auto_renewal', 'high', [
    'auto-renew', 'auto renew', 'automatically renew', 'automatic renewal',
    'renews automatically', 'shall renew',
  ]),
  _Rule('penalty', 'high', [
    'penalty', 'liquidated damages', 'late fee', 'late fine',
    'default interest', 'forfeit', 'forfeiture',
  ]),
  _Rule('lock_in', 'high', [
    'lock-in', 'lock in period', 'minimum term', 'minimum commitment',
    'non-cancellable', 'non cancellable', 'binding for a period',
  ]),
  _Rule('one_sided_termination', 'high', [
    'terminate at its sole discretion', 'may terminate at any time without',
    'terminate without cause', 'terminate for convenience',
    'sole discretion to terminate', 'without notice to you',
  ]),
  _Rule('hidden_fees', 'medium', [
    'additional charges', 'additional fees', 'service charge', 'processing fee',
    'subject to change', 'as applicable', 'plus applicable taxes',
    'convenience fee',
  ]),
  _Rule('jurisdiction', 'medium', [
    'governing law', 'exclusive jurisdiction', 'courts of', 'arbitration',
    'venue shall be', 'subject to the jurisdiction',
  ]),
  _Rule('auto_debit', 'medium', [
    'auto-debit', 'auto debit', 'standing instruction', 'recurring payment',
    'automatically charged',
  ]),
  _Rule('liability_waiver', 'medium', [
    'as is', 'no warranty', 'disclaim all liability', 'not be liable',
    'limitation of liability', 'indemnify', 'hold harmless',
  ]),
  _Rule('data_sharing', 'low', [
    'share your data', 'third party', 'third-party', 'marketing purposes',
    'may disclose', 'data with partners',
  ]),
  _Rule('price_increase', 'low', [
    'price may increase', 'revise the price', 'increase fees',
    'adjust the price', 'at our discretion increase',
  ]),
];

const Map<String, int> _severityRank = {'high': 0, 'medium': 1, 'low': 2};
const List<String> _alwaysCheck = [
  'parties', 'dates', 'payment_terms', 'exit', 'signatures'
];
const Map<String, String> _clauseCheck = {
  'auto_renewal': 'verify_renewal',
  'penalty': 'verify_penalty',
  'lock_in': 'verify_lockin',
  'one_sided_termination': 'verify_termination',
  'hidden_fees': 'verify_fees',
  'jurisdiction': 'verify_jurisdiction',
  'auto_debit': 'verify_autodebit',
  'liability_waiver': 'verify_liability',
  'data_sharing': 'verify_data',
  'price_increase': 'verify_price',
};
const int _snippetPad = 48;
const int _maxText = 60000;

class _Flag {
  final String kind, severity, matched, snippet;
  const _Flag(this.kind, this.severity, this.matched, this.snippet);
}

class _Analysis {
  final List<_Flag> flags;
  final Map<String, int> counts;
  final List<String> checklist;
  const _Analysis(this.flags, this.counts, this.checklist);
}

String _norm(String text) {
  final clipped = text.length > _maxText ? text.substring(0, _maxText) : text;
  return clipped.split(RegExp(r'\s+')).where((w) => w.isNotEmpty).join(' ').toLowerCase();
}

String _snippetFor(String lower, String original, String needle) {
  final idx = lower.indexOf(needle);
  if (idx < 0) return '';
  final normOrig =
      original.split(RegExp(r'\s+')).where((w) => w.isNotEmpty).join(' ');
  final start = (idx - _snippetPad).clamp(0, normOrig.length);
  final end = (idx + needle.length + _snippetPad).clamp(0, normOrig.length);
  var snip = normOrig.substring(start, end).trim();
  if (start > 0) snip = '… $snip';
  if (end < normOrig.length) snip = '$snip …';
  return snip;
}

_Analysis _analyze(String text) {
  final lower = _norm(text);
  final flags = <_Flag>[];
  for (final r in _rules) {
    String? hit;
    for (final p in r.patterns) {
      if (lower.contains(p)) {
        hit = p;
        break;
      }
    }
    if (hit != null) {
      flags.add(_Flag(r.kind, r.severity, hit, _snippetFor(lower, text, hit)));
    }
  }
  flags.sort((a, b) =>
      (_severityRank[a.severity] ?? 9).compareTo(_severityRank[b.severity] ?? 9));
  final counts = {'high': 0, 'medium': 0, 'low': 0};
  for (final f in flags) {
    counts[f.severity] = (counts[f.severity] ?? 0) + 1;
  }
  final checklist = <String>[..._alwaysCheck];
  final seen = checklist.toSet();
  for (final f in flags) {
    final key = _clauseCheck[f.kind];
    if (key != null && !seen.contains(key)) {
      seen.add(key);
      checklist.add(key);
    }
  }
  return _Analysis(flags, counts, checklist);
}

// ------------------------------------------------------- label helpers

String _clauseLabel(AppLocalizations t, String kind) {
  switch (kind) {
    case 'auto_renewal':
      return t.caClauseAutoRenewal;
    case 'penalty':
      return t.caClausePenalty;
    case 'lock_in':
      return t.caClauseLockIn;
    case 'one_sided_termination':
      return t.caClauseTermination;
    case 'hidden_fees':
      return t.caClauseHiddenFees;
    case 'jurisdiction':
      return t.caClauseJurisdiction;
    case 'auto_debit':
      return t.caClauseAutoDebit;
    case 'liability_waiver':
      return t.caClauseLiability;
    case 'data_sharing':
      return t.caClauseDataSharing;
    default:
      return t.caClausePriceIncrease;
  }
}

String _severityLabel(AppLocalizations t, String sev) {
  switch (sev) {
    case 'high':
      return t.caSeverityHigh;
    case 'medium':
      return t.caSeverityMedium;
    default:
      return t.caSeverityLow;
  }
}

Color _severityColor(String sev) {
  switch (sev) {
    case 'high':
      return Brand.danger;
    case 'medium':
      return Brand.warning;
    default:
      return Brand.blue;
  }
}

String _checkLabel(AppLocalizations t, String key) {
  switch (key) {
    case 'parties':
      return t.caCheckParties;
    case 'dates':
      return t.caCheckDates;
    case 'payment_terms':
      return t.caCheckPayment;
    case 'exit':
      return t.caCheckExit;
    case 'signatures':
      return t.caCheckSignatures;
    case 'verify_renewal':
      return t.caCheckRenewal;
    case 'verify_penalty':
      return t.caCheckPenalty;
    case 'verify_lockin':
      return t.caCheckLockIn;
    case 'verify_termination':
      return t.caCheckTermination;
    case 'verify_fees':
      return t.caCheckFees;
    case 'verify_jurisdiction':
      return t.caCheckJurisdiction;
    case 'verify_autodebit':
      return t.caCheckAutoDebit;
    case 'verify_liability':
      return t.caCheckLiability;
    case 'verify_data':
      return t.caCheckData;
    default:
      return t.caCheckPrice;
  }
}

class _ContractAnalyzerScreenState extends State<ContractAnalyzerScreen>
    with SingleTickerProviderStateMixin {
  late final TabController _tabs = TabController(length: 2, vsync: this);
  final TextEditingController _title = TextEditingController();
  final TextEditingController _text = TextEditingController();

  _Analysis? _result;
  int? _editingId;

  List<Map<String, dynamic>> _saved = [];
  bool _loading = true, _error = false;
  Object? _failCause; // qa2: why it failed (5xx = our server, not the internet)

  AppLocalizations get t => AppLocalizations.of(context);

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    // OWNER ADS FINAL: leaving after a finished task -> exit placement
    AdExit.maybeShow(AdExitPlacement.scanAfterSave);
    _tabs.dispose();
    _title.dispose();
    _text.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = false;
    });
    try {
      final list = await context.read<AppState>().api.listItems(_analysesPath);
      if (!mounted) return;
      setState(() {
        _saved = list;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = true;
        _failCause = e;
        _loading = false;
      });
    }
  }

  void _toast(String msg) => ScaffoldMessenger.of(context)
    ..clearSnackBars()
    ..showSnackBar(SnackBar(content: Text(msg)));

  void _analyzeNow() {
    FocusScope.of(context).unfocus();
    final body = _text.text.trim();
    if (body.isEmpty) {
      _toast(t.caErrEmpty);
      return;
    }
    if (body.length < 40) {
      _toast(t.caErrTooShort);
      return;
    }
    setState(() => _result = _analyze(body));
  }

  Future<void> _saveAnalysis() async {
    final body = _text.text.trim();
    if (body.isEmpty) {
      _toast(t.caErrEmpty);
      return;
    }
    final row = {
      'title': _title.text.trim().isEmpty ? t.caUntitled : _title.text.trim(),
      'text': body,
      'saved_at': DateTime.now().toIso8601String(),
    };
    try {
      final api = context.read<AppState>().api;
      if (_editingId != null) {
        await api.updateItem(_analysesPath, _editingId!, row);
      } else {
        await api.createItem(_analysesPath, row);
      }
      AdExit.taskDone(AdExitPlacement.scanAfterSave);
      await _load();
      if (!mounted) return;
      _toast(t.caSaved);
    } catch (_) {
      _toast(t.caErrSave);
    }
  }

  void _openSaved(Map<String, dynamic> row) {
    setState(() {
      _editingId = row['id'] as int?;
      _title.text = (row['title'] ?? '').toString();
      _text.text = (row['text'] ?? '').toString();
      _result = _analyze(_text.text.trim());
    });
    _tabs.animateTo(0);
  }

  Future<void> _deleteSaved(Map<String, dynamic> row) async {
    final id = row['id'] as int?;
    if (id == null) return;
    try {
      await context.read<AppState>().api.deleteItem(_analysesPath, id);
      if (_editingId == id) _editingId = null;
      await _load();
      if (!mounted) return;
      _toast(t.caDeleted);
    } catch (_) {
      _toast(t.caErrSave);
    }
  }

  Future<void> _copyChecklist() async {
    final r = _result;
    if (r == null) return;
    final lines = r.checklist.map((k) => '• ${_checkLabel(t, k)}').join('\n');
    await Clipboard.setData(ClipboardData(text: lines));
    if (!mounted) return;
    _toast(t.caCopied);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      // banners-everywhere (owner 26 Oct): one bottom banner, Free only
      bottomNavigationBar: const AdBannerSlot(screen: 'contract'),
      appBar: AppBar(
        title: Text(t.caTitle),
        bottom: TabBar(
          controller: _tabs,
          tabs: [
            Tab(
                child: Text(t.caTabAnalyze,
                    maxLines: 1,
                    softWrap: false,
                    overflow: TextOverflow.ellipsis)),
            Tab(
                child: Text(t.caTabSaved,
                    maxLines: 1,
                    softWrap: false,
                    overflow: TextOverflow.ellipsis)),
          ],
        ),
      ),
      body: TabBarView(
        controller: _tabs,
        children: [_analyzeTab(), _savedTab()],
      ),
    );
  }

  // ------------------------------------------------------- analyze tab

  Widget _analyzeTab() {
    return ListView(
      padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.lg, Gap.lg, Gap.lg, Gap.xxl)),
      children: [
        const _HonestMarker(),
        const SizedBox(height: Gap.lg),
        TextField(
          controller: _title,
          textInputAction: TextInputAction.next,
          decoration: InputDecoration(
            labelText: t.caTitleLabel,
            hintText: t.caTitleHint,
            border: const OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: Gap.lg),
        TextField(
          controller: _text,
          maxLines: null,
          minLines: 7,
          decoration: InputDecoration(
            labelText: t.caTextLabel,
            hintText: t.caTextHint,
            alignLabelWithHint: true,
            border: const OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: Gap.lg),
        Row(children: [
          Expanded(
            child: DsButton(onPressed: _analyzeNow, icon: Icons.search_rounded, label: t.caAnalyze),
          ),
          const SizedBox(width: Gap.sm),
          DsButton.secondary(onPressed: _saveAnalysis, icon: Icons.bookmark_outline_rounded, label: t.save),
        ]),
        if (_result != null) ...[
          const SizedBox(height: Gap.xl),
          _resultView(_result!),
        ],
      ],
    );
  }

  Widget _resultView(_Analysis r) {
    final scheme = Theme.of(context).colorScheme;
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      // severity summary chips
      Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
        _CountChip(
            label: _severityLabel(t, 'high'),
            count: r.counts['high'] ?? 0,
            color: Brand.danger),
        _CountChip(
            label: _severityLabel(t, 'medium'),
            count: r.counts['medium'] ?? 0,
            color: Brand.warning),
        _CountChip(
            label: _severityLabel(t, 'low'),
            count: r.counts['low'] ?? 0,
            color: Brand.blue),
      ]),
      const SizedBox(height: Gap.lg),

      // flags
      Text(t.caFlagsTitle,
          style: AType.titleMedium.copyWith(fontWeight: FontWeight.w800)),
      const SizedBox(height: Gap.sm),
      if (r.flags.isEmpty)
        Container(
          padding: const EdgeInsets.all(Gap.md),
          decoration: BoxDecoration(
            color: Brand.success.withValues(alpha: 0.10),
            borderRadius: BorderRadius.circular(Radii.sm),
          ),
          child: Row(children: [
            const Icon(Icons.verified_rounded,
                size: 18, color: Brand.success),
            const SizedBox(width: Gap.sm),
            Expanded(
                child: Text(t.caNoFlags,
                    style: AType.bodyMedium.copyWith(height: 1.4))),
          ]),
        )
      else
        ...r.flags.map((f) => _FlagCard(
              title: _clauseLabel(t, f.kind),
              severity: _severityLabel(t, f.severity),
              color: _severityColor(f.severity),
              snippet: f.snippet,
            )),

      const SizedBox(height: Gap.xl),

      // checklist
      Row(children: [
        Expanded(
          child: Text(t.caChecklistTitle,
              style: AType.titleMedium.copyWith(fontWeight: FontWeight.w800)),
        ),
        TextButton.icon(
          onPressed: _copyChecklist,
          icon: const Icon(Icons.copy_rounded, size: 16),
          label: Text(t.copy),
        ),
      ]),
      const SizedBox(height: Gap.sm),
      ...r.checklist.map((k) => Padding(
            padding: const EdgeInsets.only(bottom: Gap.sm),
            child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Icon(Icons.check_box_outline_blank_rounded,
                  size: 18, color: scheme.ds.muted),
              const SizedBox(width: Gap.sm),
              Expanded(
                  child: Text(_checkLabel(t, k),
                      style: AType.bodyMedium.copyWith(height: 1.4))),
            ]),
          )),

      const SizedBox(height: Gap.xl),
      // vision-3: the real AI read (server /contract/ai); still behind the
      // key-seam gate until the owner says yes to the result-card mockup
      _DeeperAiCard(textOf: () => _text.text.trim()),
      const SizedBox(height: Gap.lg),
      // never-legal-advice disclaimer
      Container(
        padding: const EdgeInsets.all(Gap.md),
        decoration: BoxDecoration(
          color: scheme.ds.cardHighest,
          borderRadius: BorderRadius.circular(Radii.sm),
        ),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(Icons.gavel_rounded, size: 18, color: scheme.ds.muted),
          const SizedBox(width: Gap.sm),
          Expanded(
              child: Text(t.caDisclaimer,
                  style: AType.bodySmall.copyWith(color: scheme.ds.muted,
                      height: 1.4))),
        ]),
      ),
    ]);
  }

  // ------------------------------------------------------- saved tab

  Widget _savedTab() {
    if (_loading) return const SkeletonList(count: 4);
    if (_error) {
      return StateMessage(
        icon: Icons.cloud_off_rounded,
        tint: Brand.danger,
        title: t.caLoadError,
        message: serverFailText(t, _failCause),
        action: DsButton(onPressed: _load, label: t.retry),
      );
    }
    if (_saved.isEmpty) {
      return StateMessage(
        icon: Icons.description_rounded,
        title: t.caEmptyTitle,
        message: t.caEmptyBody,
        action: DsButton(onPressed: () => _tabs.animateTo(0), icon: Icons.search_rounded, label: t.caTabAnalyze),
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView.separated(
        padding: withNavBarInset(context, const EdgeInsets.all(Gap.lg)),
        itemCount: _saved.length,
        separatorBuilder: (_, __) => const SizedBox(height: Gap.md),
        itemBuilder: (_, i) {
          final row = _saved[i];
          final preview = (row['text'] ?? '').toString();
          return DsCard(padding: EdgeInsets.zero, child: ListTile(
              title: Text((row['title'] ?? t.caUntitled).toString(),
                  maxLines: 1, overflow: TextOverflow.ellipsis),
              subtitle: Text(
                  preview.length > 90 ? '${preview.substring(0, 90)}…' : preview,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis),
              onTap: () => _openSaved(row),
              trailing: IconButton(
                icon: const Icon(Icons.delete_outline_rounded),
                tooltip: t.delete,
                onPressed: () => _deleteSaved(row),
              ),
            ));
        },
      ),
    );
  }
}

// ------------------------------------------------------- small widgets

class _HonestMarker extends StatelessWidget {
  const _HonestMarker();
  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.all(Gap.md),
      decoration: BoxDecoration(
        color: scheme.ds.successBg,
        borderRadius: BorderRadius.circular(Radii.sm),
      ),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(Icons.auto_awesome_rounded, size: 18, color: scheme.ds.successInk),
        const SizedBox(width: Gap.sm),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(t.f6QtRuleMarker, // truth: rule-based, not AI
                style: AType.bodySmall.copyWith(color: scheme.ds.successInk,
                    fontWeight: FontWeight.w700,
                    height: 1.4)),
            const SizedBox(height: Gap.xxs),
            Text(t.caMarkerSub,
                style: AType.bodySmall.copyWith(color: scheme.ds.successInk,
                    height: 1.4)),
          ]),
        ),
      ]),
    );
  }
}

/// vision-3: the DEEPER AI read — POST /contract/ai (core/contract_ai.py).
/// Tap -> a free price quote (dry_run) -> confirm -> the AI reply with the
/// server's "not legal advice" line on top. A cut reply shows its complete
/// part (not charged) + Continue from the cut point. Every failure state is
/// the server's own honest message (no credits used). Photo / scan OCR is
/// not offered (the card text says it comes later). Still hidden behind
/// [kShowKeySeams] — the visible result card waits for the owner's yes.
///
/// nai-3 (price before use, the meetings / CV pattern): the run carries
/// `expected_credits` = the price the dialog showed (Continue: the price the
/// cut message named), so the server never charges more; a 409
/// price_changed shows the server's message and the next tap shows the new
/// price; a short balance (quote `enough: false` or a 402) opens the shared
/// buy-credits sheet, then the quote runs again once.
class _DeeperAiCard extends StatefulWidget {
  const _DeeperAiCard({required this.textOf});
  final String Function() textOf;
  @override
  State<_DeeperAiCard> createState() => _DeeperAiCardState();
}

class _DeeperAiCardState extends State<_DeeperAiCard> {
  bool _busy = false;
  String? _answer, _note, _continueAfter;
  int? _continueCredits;

  Future<Map<String, dynamic>> _post(Map<String, dynamic> body) =>
      context.read<AppState>().api.postJson('/contract/ai', body);

  int? _int(Object? v) => v is num ? v.toInt() : int.tryParse('${v ?? ''}');

  /// Out of credits: the server's message, then the shared buy-credits
  /// sheet; credits landed -> the quote runs again (once).
  Future<void> _outOfCredits(String msg, int need, bool retried) async {
    setState(() => _note = msg);
    final ok = await CreditsOut.offer(context, screen: 'contract', need: need);
    if (ok && mounted && !retried) await _run(retried: true);
  }

  Future<void> _run({String? continueAfter, bool retried = false}) async {
    final t = AppLocalizations.of(context);
    final text = widget.textOf();
    if (text.isEmpty) return;
    setState(() => _busy = true);
    try {
      int? expected = continueAfter == null ? null : _continueCredits;
      if (continueAfter == null) {
        final q = await _post({'text': text, 'dry_run': true});
        if (!mounted) return;
        if (q['ai_state'] != 'quote') {
          setState(() => _note = '${q['message'] ?? ''}');
          return;
        }
        expected = _int(q['credits_needed']);
        if (q['enough'] == false) {
          setState(() => _busy = false);
          await _outOfCredits('${q['message'] ?? ''}', expected ?? 0, retried);
          return;
        }
        final ok = await showDialog<bool>(
          context: context,
          builder: (ctx) => AlertDialog(
            scrollable: true,
            title: Text(t.caDeeperTitle),
            content: Text(t.caAiRun(ld(context, '${q['credits_needed'] ?? ''}'))),
            actions: [
              TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(t.cancel)),
              DsButton(onPressed: () => Navigator.pop(ctx, true), label: t.continueLabel),
            ],
          ),
        );
        if (ok != true || !mounted) return;
      }
      final r = await _post({
        'text': text,
        if (continueAfter != null) 'continue_after': continueAfter,
        if (expected != null) 'expected_credits': expected,
      });
      if (!mounted) return;
      final state = '${r['ai_state'] ?? ''}';
      final body = '${r['text'] ?? ''}';
      setState(() {
        if (state == 'used' || state == 'cut') {
          _answer = continueAfter == null ? body : '${_answer ?? ''}\n\n$body';
          _continueAfter = state == 'cut' ? '${r['continue_after'] ?? ''}' : null;
          _continueCredits = state == 'cut' ? _int(r['continue_credits']) : null;
          _note = state == 'cut' ? '${r['message'] ?? ''}' : null;
        } else {
          _note = '${r['message'] ?? ''}';
        }
      });
    } on ApiException catch (e) {
      if (!mounted) return;
      final b = e.body ?? const <String, dynamic>{};
      final msg = '${b['message'] ?? ''}';
      if (e.status == 402 && b['ai_state'] == 'credits') {
        setState(() => _busy = false);
        await _outOfCredits(msg, _int(b['credits_needed']) ?? 0, retried);
      } else if (e.status == 409 && b['ai_state'] == 'price_changed') {
        // nothing charged: say so; Continue keeps the new price it was told
        setState(() {
          _note = msg;
          if (continueAfter != null) _continueCredits = _int(b['credits_needed']);
        });
      } else {
        setState(() => _note = serverFailText(t, e));
      }
    } catch (e) {
      if (mounted) setState(() => _note = serverFailText(t, e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (!kShowKeySeams) return const SizedBox.shrink(); // truth: no key dead end
    final t = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    return InkWell(
      key: const Key('ca-deeper-ai'),
      borderRadius: BorderRadius.circular(Radii.sm),
      onTap: _busy || _answer != null ? null : () => _run(),
      child: Container(
        padding: const EdgeInsets.all(Gap.md),
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(Radii.sm),
          border: Border.all(color: scheme.ds.border),
        ),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(Icons.auto_awesome_rounded, size: 18, color: scheme.primary),
          const SizedBox(width: Gap.sm),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(t.caDeeperTitle,
                  style: AType.titleSmall.copyWith(fontWeight: FontWeight.w700, height: 1.4)),
              const SizedBox(height: Gap.xxs),
              if (_answer != null)
                SelectableText(_answer!,
                    key: const Key('ca-deeper-answer'),
                    style: AType.bodySmall.copyWith(height: 1.5))
              else
                Text(_busy ? t.caAiWorking : t.caDeeperBody,
                    style: AType.bodySmall.copyWith(color: scheme.ds.muted, height: 1.4)),
              if (_note != null && _note!.isNotEmpty) ...[
                const SizedBox(height: Gap.xs),
                Text(_note!,
                    key: const Key('ca-deeper-note'),
                    style: AType.bodySmall.copyWith(color: scheme.ds.muted, height: 1.4)),
              ],
              if (_continueAfter != null && !_busy)
                TextButton(
                  key: const Key('ca-deeper-continue'),
                  onPressed: () => _run(continueAfter: _continueAfter),
                  child: Text(t.continueLabel),
                ),
            ]),
          ),
        ]),
      ),
    );
  }
}

class _CountChip extends StatelessWidget {
  final String label;
  final int count;
  final Color color;
  const _CountChip(
      {required this.label, required this.count, required this.color});
  @override
  Widget build(BuildContext context) {
    final dim = count == 0;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.sm),
      decoration: BoxDecoration(
        color: color.withValues(alpha: dim ? 0.06 : 0.14),
        borderRadius: BorderRadius.circular(Radii.pill),
      ),
      child: Text('${ld(context, count)} · $label',
          style: AType.bodySmall.copyWith(color: dim ? Theme.of(context).colorScheme.ds.muted : color,
              fontWeight: FontWeight.w700)),
    );
  }
}

class _FlagCard extends StatelessWidget {
  final String title, severity, snippet;
  final Color color;
  const _FlagCard(
      {required this.title,
      required this.severity,
      required this.color,
      required this.snippet});
  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      margin: const EdgeInsets.only(bottom: Gap.sm),
      padding: const EdgeInsets.all(Gap.md),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.08),
        borderRadius: BorderRadius.circular(Radii.sm),
        border: Border(left: BorderSide(color: color, width: 3)),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Expanded(
            child: Text(title,
                style: AType.titleSmall.copyWith(fontWeight: FontWeight.w800, height: 1.3)),
          ),
          Container(
            padding:
                const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xxs),
            decoration: BoxDecoration(
              color: color.withValues(alpha: 0.18),
              borderRadius: BorderRadius.circular(Radii.pill),
            ),
            child: Text(severity,
                style: AType.labelSmall.copyWith(color: color, fontWeight: FontWeight.w700)),
          ),
        ]),
        if (snippet.isNotEmpty) ...[
          const SizedBox(height: Gap.xs),
          Text(snippet,
              style: AType.bodySmall.copyWith(color: scheme.ds.muted,
                  height: 1.4,
                  fontStyle: FontStyle.italic)),
        ],
      ]),
    );
  }
}

import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';
import 'package:share_plus/share_plus.dart';
import 'package:url_launcher/url_launcher.dart';

import '../ds/ds.dart';
import '../l10n/app_localizations.dart';
import '../payments/credits_out_sheet.dart';
import '../screens/cv_builder_screen.dart';
import '../services/email_apply.dart';
import '../state.dart';
import 'bn_day_periods.dart' show appDateLocale;
import 'local_digits.dart';

/// e2e-27-34 (board row 27): "Apply by email" — the application goes from
/// the USER'S OWN email app (their address, their Sent folder; the employer
/// replies to them). Assisto never sends it and never auto-applies: the
/// page prepares To / Subject / Letter (the employer address is read from
/// the job text; the tailored cover letter is used when there is one), opens
/// the email app, then asks whether it was sent.
///
/// mock07 (owner mockup 07_job_apply_cv, rows 27/28): a full page, and the
/// user's CV goes WITH it — the CV PDF (server, /career/cv/pdf) is attached
/// through an Android share intent to Gmail (or the email-app chooser),
/// because a mailto link cannot carry a file. No CV / no native support ->
/// the plain mailto as before (honest "attach it yourself" line). No email
/// app -> the letter is copied and the CV PDF can be shared to any app.
/// Zero Bangla literals.
class JobsApplyEmail {
  static final _email = RegExp(r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)+');

  /// The first email address in a job text, or ''.
  static String emailIn(String text) => _email.firstMatch(text)?.group(0) ?? '';

  static bool validEmail(String s) {
    final m = _email.firstMatch(s.trim());
    return m != null && m.group(0) == s.trim();
  }

  /// `mailto:` with RFC 6068 percent-encoding (a space stays %20, never '+').
  static Uri mailto(String to, String subject, String body) =>
      Uri.parse('mailto:${to.trim()}?subject=${Uri.encodeComponent(subject)}&body=${Uri.encodeComponent(body)}');

  /// Opens the page; returns the address when the user says it was SENT.
  static Future<String?> show(
    BuildContext context, {
    required String title,
    required String company,
    required String jd,
    String coverLetter = '',
    int jobId = 0,
    String deadline = '',
  }) async {
    final t = AppLocalizations.of(context);
    final to = await Navigator.of(context).push<String>(
      MaterialPageRoute(
        builder: (_) => JobsApplyPage(
          jobTitle: title,
          company: company,
          deadline: deadline,
          jobId: jobId,
          to: emailIn(jd),
          subject: t.jh27ApplySubjectText(title),
          body: coverLetter.trim().isNotEmpty
              ? coverLetter.trim()
              : t.jh27ApplyBodyText(title, company.trim().isEmpty ? t.jh27ApplyYourOrg : company.trim()),
        ),
      ),
    );
    if (to == null || !context.mounted) return null;
    final sent = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        scrollable: true,
        title: Text(t.jh27ApplySentAsk),
        content: Text(t.jh27ApplySentHelp),
        actions: [
          TextButton(
            key: const ValueKey('jh-apply-sent-no'),
            onPressed: () => Navigator.pop(c, false),
            child: Text(t.jh27ApplySentNo),
          ),
          FilledButton(
            key: const ValueKey('jh-apply-sent-yes'),
            onPressed: () => Navigator.pop(c, true),
            child: Text(t.jh27ApplySentYes),
          ),
        ],
      ),
    );
    return sent == true ? to : null;
  }
}

/// The user's CV for the attachment: display name + PDF bytes, or null (no CV).
typedef CvSource = Future<({String name, List<int> bytes})?> Function();

enum _Cv { loading, ready, none, failed, unsupported }

class JobsApplyPage extends StatefulWidget {
  const JobsApplyPage({
    super.key,
    required this.jobTitle,
    required this.company,
    required this.to,
    required this.subject,
    required this.body,
    this.deadline = '',
    this.jobId = 0,
    this.attachSupported,
    this.gmailOverride,
    this.cvSource,
    this.cvWriter,
  });

  final String jobTitle, company, to, subject, body, deadline;
  final int jobId;

  /// Tests / gallery: force the attach path (default: Android only).
  final bool? attachSupported;

  /// Tests / gallery: is Gmail installed (default: ask the phone).
  final bool? gmailOverride;

  /// Tests / gallery: where the CV comes from (default: the server).
  final CvSource? cvSource;

  /// Tests: where the PDF file is written (default: <cache>/share_plus/).
  final Future<File> Function(List<int> bytes, String fileName)? cvWriter;

  @override
  State<JobsApplyPage> createState() => _JobsApplyPageState();
}

class _JobsApplyPageState extends State<JobsApplyPage> {
  late final _to = TextEditingController(text: widget.to);
  late final _subject = TextEditingController(text: widget.subject);
  late final _body = TextEditingController(text: widget.body);
  bool _badTo = false, _opening = false, _polishing = false, _noEmailApp = false, _gmail = false;
  _Cv _cv = _Cv.loading;
  Future<void>? _preparing;
  String _cvName = '';
  int _cvBytes = 0;
  File? _cvFile;

  AppLocalizations get t => AppLocalizations.of(context);

  bool get _attach => widget.attachSupported ?? Platform.isAndroid;

  @override
  void initState() {
    super.initState();
    if (_attach) {
      _preparing = _prepare();
    } else {
      _cv = _Cv.unsupported; // no native hand-off here: mailto + "attach it yourself"
    }
  }

  @override
  void dispose() {
    _to.dispose();
    _subject.dispose();
    _body.dispose();
    super.dispose();
  }

  Future<({String name, List<int> bytes})?> _serverCv() async {
    final api = context.read<AppState>().api;
    final rows = await api.listItems('cv');
    if (rows.isEmpty) return null;
    final bytes = await api.getBytes('/career/cv/pdf?lang=en');
    return (name: '${rows.first['name'] ?? ''}', bytes: bytes);
  }

  Future<void> _prepare() async {
    if (_cv != _Cv.loading) setState(() => _cv = _Cv.loading);
    final gmail = widget.gmailOverride ?? await EmailApply.hasGmail();
    try {
      final cv = await (widget.cvSource ?? _serverCv)();
      if (!mounted) return;
      if (cv == null) {
        setState(() {
          _gmail = gmail;
          _cv = _Cv.none;
        });
        return;
      }
      if (!EmailApply.looksLikePdf(cv.bytes)) throw const FormatException('not a pdf');
      final name = EmailApply.fileName(cv.name);
      File? f;
      try {
        f = await (widget.cvWriter ?? EmailApply.writeCv)(cv.bytes, name);
      } catch (_) {
        if (widget.cvSource == null) rethrow; // tests / gallery: no file system
      }
      if (!mounted) return;
      setState(() {
        _gmail = gmail;
        _cvName = name;
        _cvBytes = cv.bytes.length;
        _cvFile = f;
        _cv = _Cv.ready;
      });
    } catch (_) {
      if (mounted) {
        setState(() {
          _gmail = gmail;
          _cv = _Cv.failed;
        });
      }
    }
  }

  Future<void> _polish() async {
    if (widget.jobId <= 0 || _polishing) return;
    setState(() => _polishing = true);
    final messenger = ScaffoldMessenger.of(context);
    try {
      var r = await context.read<AppState>().api.jobTailor(widget.jobId);
      if (r['reason'] == 'credits' && mounted) {
        final ok = await CreditsOut.offer(context, screen: 'jobs');
        if (ok && mounted) r = await context.read<AppState>().api.jobTailor(widget.jobId);
      }
      final cover = '${r['cover_letter'] ?? ''}'.trim();
      if (r['needs_key'] == true) {
        messenger.showSnackBar(SnackBar(content: Text(t.jobsAiNeededTitle)));
      } else if (cover.isNotEmpty) {
        _body.text = cover;
        messenger.showSnackBar(SnackBar(content: Text(t.mk07ApplyPolished)));
      } else if (r['reason'] != 'credits') {
        messenger.showSnackBar(SnackBar(content: Text(t.lbWJobsTailorFailed)));
      }
    } catch (_) {
      messenger.showSnackBar(SnackBar(content: Text(t.lbWJobsTailorFailed)));
    }
    if (mounted) setState(() => _polishing = false);
  }

  Future<void> _mailto(String to) async {
    var ok = false;
    try {
      ok = await launchUrl(JobsApplyEmail.mailto(to, _subject.text, _body.text), mode: LaunchMode.externalApplication);
    } catch (_) {
      ok = false; // reported below: the text is copied and the user is told
    }
    if (!ok) {
      await Clipboard.setData(ClipboardData(text: '$to\n${_subject.text}\n\n${_body.text}'));
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.jh27ApplyNoApp)));
    }
    if (mounted) Navigator.pop(context, to);
  }

  Future<void> _open() async {
    if (!JobsApplyEmail.validEmail(_to.text)) {
      setState(() => _badTo = true);
      return;
    }
    final to = _to.text.trim();
    if (_cv == _Cv.loading) {
      setState(() => _opening = true);
      try {
        await _preparing?.timeout(const Duration(seconds: 20));
      } catch (_) {} // best-effort: a slow CV only means the email goes without it (the card says so)
      if (!mounted) return;
      setState(() => _opening = false);
    }
    final file = _cvFile;
    if (_cv != _Cv.ready || file == null) {
      await _mailto(to);
      return;
    }
    setState(() => _opening = true);
    final r = await EmailApply.send(to: to, subject: _subject.text, body: _body.text, path: file.path);
    if (!mounted) return;
    setState(() => _opening = false);
    switch (r) {
      case EmailApply.gmail || EmailApply.chooser:
        Navigator.pop(context, to);
      case EmailApply.noEmailApp:
        await Clipboard.setData(ClipboardData(text: '$to\n${_subject.text}\n\n${_body.text}'));
        if (mounted) setState(() => _noEmailApp = true);
      default:
        await _mailto(to); // no native hand-off: the plain email app, CV attached by hand
    }
  }

  Future<void> _shareCv() async {
    final f = _cvFile;
    if (f == null) return;
    try {
      await Share.shareXFiles(
        [XFile(f.path, mimeType: 'application/pdf')],
        subject: _subject.text,
        text: _body.text,
      );
    } catch (_) {} // best-effort: the system share sheet reports its own failure
  }

  Future<void> _makeCv() async {
    await Navigator.of(context).push(MaterialPageRoute(builder: (_) => const CvBuilderScreen()));
    if (mounted) _preparing = _prepare();
  }

  String get _openLabel {
    if (_cv != _Cv.ready) return t.jh27ApplyOpen;
    return _gmail ? t.mk07ApplyOpenGmail : t.mk07ApplyOpenApp;
  }

  @override
  Widget build(BuildContext context) {
    final tk = DsTokens.of(context);
    final d = DateTime.tryParse(widget.deadline);
    final head = [
      widget.jobTitle,
      if (widget.company.trim().isNotEmpty) widget.company.trim(),
      if (d != null) t.mk07ApplyDeadline(ld(context, DateFormat('d MMMM', appDateLocale(context)).format(d))),
    ].join(' · ');
    return Scaffold(
      appBar: AppBar(title: Text(t.mk07ApplyTitle)),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.md + MediaQuery.viewInsetsOf(context).bottom),
          child: DsButton(
            key: const ValueKey('jh-apply-open'),
            expand: true,
            busy: _opening,
            onPressed: _open,
            icon: Icons.mail_rounded,
            label: _openLabel,
          ),
        ),
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.sm, Gap.lg, Gap.xl),
        children: [
          Text(head, style: AType.bodyLarge.copyWith(color: tk.muted)),
          const SizedBox(height: Gap.lg),
          _label(t.mk07ApplyTo),
          MergeSemantics(
            child: Semantics(
              label: t.mk07ApplyTo,
              child: TextField(
                key: const ValueKey('jh-apply-to'),
                controller: _to,
                keyboardType: TextInputType.emailAddress,
                onChanged: (_) {
                  if (_badTo) setState(() => _badTo = false);
                },
                decoration: InputDecoration(
                  hintText: t.jh27ApplyTo,
                  errorText: _badTo ? t.jh27ApplyBadEmail : null,
                  prefixIcon: const Icon(Icons.alternate_email_rounded),
                ),
              ),
            ),
          ),
          const SizedBox(height: Gap.md),
          _label(t.mk07ApplySubject),
          MergeSemantics(
            child: Semantics(
              label: t.mk07ApplySubject,
              child: TextField(
                key: const ValueKey('jh-apply-subject'),
                controller: _subject,
                minLines: 1,
                maxLines: 3,
                decoration: const InputDecoration(prefixIcon: Icon(Icons.subject_rounded)),
              ),
            ),
          ),
          const SizedBox(height: Gap.lg),
          DsSurface(
            padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, Gap.md),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Wrap(
                  alignment: WrapAlignment.spaceBetween,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  spacing: Gap.sm,
                  runSpacing: Gap.sm,
                  children: [
                    Text(
                      t.mk07ApplyLetter,
                      style: AType.titleMedium.copyWith(color: tk.text, fontWeight: FontWeight.w700),
                    ),
                    if (widget.jobId > 0)
                      ActionChip(
                        key: const ValueKey('mk07-polish'),
                        avatar: _polishing
                            ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                            : Icon(Icons.auto_awesome_rounded, size: 18, color: tk.primary),
                        label: Text(t.mk07ApplyPolish),
                        backgroundColor: tk.primarySoft,
                        side: BorderSide.none,
                        labelStyle: AType.labelLarge.copyWith(color: tk.primaryInk, fontWeight: FontWeight.w600),
                        onPressed: _polishing ? null : _polish,
                      ),
                  ],
                ),
                MergeSemantics(
                  child: Semantics(
                    label: t.mk07ApplyLetter,
                    child: TextField(
                      key: const ValueKey('jh-apply-body'),
                      controller: _body,
                      minLines: 4,
                      maxLines: 12,
                      style: AType.bodyLarge.copyWith(color: tk.text),
                      decoration: const InputDecoration(
                        border: InputBorder.none,
                        enabledBorder: InputBorder.none,
                        focusedBorder: InputBorder.none,
                        filled: false,
                        isDense: true,
                        contentPadding: EdgeInsets.only(top: Gap.sm),
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: Gap.md),
          _cvCard(tk),
          if (_noEmailApp) ...[
            const SizedBox(height: Gap.md),
            DsSurface(
              key: const ValueKey('mk07-no-email-app'),
              flat: true,
              color: tk.dangerBg,
              borderColor: tk.dangerBorder,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Icon(Icons.warning_amber_rounded, color: tk.dangerInk),
                      const SizedBox(width: Gap.md),
                      Expanded(
                        child: Text(t.mk07ApplyNoEmailApp, style: AType.bodyMedium.copyWith(color: tk.dangerInk)),
                      ),
                    ],
                  ),
                  const SizedBox(height: Gap.sm),
                  DsButton.secondary(onPressed: _shareCv, icon: Icons.share_rounded, label: t.mk07ShareCv),
                ],
              ),
            ),
          ],
          const SizedBox(height: Gap.md),
          DsSurface(
            flat: true,
            color: tk.cardHighest,
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(Icons.info_outline_rounded, color: tk.text),
                const SizedBox(width: Gap.md),
                Expanded(
                  child: Text(
                    _cv == _Cv.ready ? (_gmail ? t.mk07ApplyNoteGmail : t.mk07ApplyNoteApp) : t.jh27ApplyCvHint,
                    key: const ValueKey('mk07-apply-note'),
                    style: AType.bodyMedium.copyWith(color: tk.text),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _label(String s) => Padding(
    padding: const EdgeInsets.only(bottom: Gap.xs),
    child: Text(
      s,
      style: AType.titleSmall.copyWith(color: DsTokens.of(context).text, fontWeight: FontWeight.w700),
    ),
  );

  Widget _cvCard(DsTokens tk) {
    if (_cv == _Cv.unsupported) return const SizedBox.shrink();
    final Widget leading = Container(
      width: 52,
      height: 52,
      decoration: BoxDecoration(color: tk.dangerBg, borderRadius: BorderRadius.circular(DsRadius.small)),
      child: Icon(Icons.picture_as_pdf_rounded, color: tk.danger),
    );
    final title = switch (_cv) {
      _Cv.ready => _cvName,
      _Cv.loading => t.mk07CvPreparing,
      _Cv.none => t.mk07CvNoneTitle,
      _ => t.mk07CvFailedTitle,
    };
    final sub = switch (_cv) {
      _Cv.ready => t.mk07CvAttachLine(ld(context, (_cvBytes / 1024).ceil())),
      _Cv.none => t.mk07CvNone,
      _Cv.failed => t.mk07CvFailed,
      _ => '',
    };
    return DsSurface(
      key: ValueKey('mk07-cv-${_cv.name}'),
      padding: const EdgeInsets.all(Gap.md),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              leading,
              const SizedBox(width: Gap.md),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      title,
                      style: AType.bodyLarge.copyWith(color: tk.text, fontWeight: FontWeight.w700),
                    ),
                    if (sub.isNotEmpty) Text(sub, style: AType.bodyMedium.copyWith(color: tk.muted)),
                  ],
                ),
              ),
              const SizedBox(width: Gap.sm),
              switch (_cv) {
                _Cv.ready => Icon(Icons.check_circle_rounded, color: tk.success, size: 32),
                _Cv.loading => const SizedBox(
                  width: 24,
                  height: 24,
                  child: CircularProgressIndicator(strokeWidth: 2.5),
                ),
                _ => const SizedBox.shrink(),
              },
            ],
          ),
          if (_cv == _Cv.none || _cv == _Cv.failed) ...[
            const SizedBox(height: Gap.sm),
            Wrap(
              spacing: Gap.sm,
              runSpacing: Gap.sm,
              children: [
                if (_cv == _Cv.none)
                  DsButton.secondary(
                    key: const ValueKey('mk07-make-cv'),
                    onPressed: _makeCv,
                    icon: Icons.description_outlined,
                    label: t.mk07CvMake,
                  ),
                if (_cv == _Cv.failed)
                  DsButton.secondary(
                    onPressed: () => _preparing = _prepare(),
                    icon: Icons.refresh_rounded,
                    label: t.retry,
                  ),
              ],
            ),
          ],
        ],
      ),
    );
  }
}

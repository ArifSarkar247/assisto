import 'dart:async';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import '../../theme.dart' show AType;

import '../../cashguard/cashguard_source.dart';
import '../../cashguard/clip_crypto.dart';
import '../../cashguard/clip_save.dart';
import '../../cctvx/cctvx_source.dart';
import '../../l10n/app_localizations.dart';
import 'cctvx_actions.dart';
import 'watchman_source.dart';
import 'watchman_widgets.dart';
import '../../widgets/app_sheet.dart';
import '../../phonecam/phonecam_clips.dart' show PhoneCamClipSource;
import '../../phonecam/phonecam_full_video.dart';

/// cashguard — the 3-5 s clip of a cash alert, opened ON THIS PHONE.
///
/// Flow: GET the envelope (only my wrapped key) -> download the ciphertext
/// from its signed link -> decrypt in a background isolate with this phone's
/// private key -> play the JPEG frames. Nothing is written to disk unless the
/// person taps "Save to phone"; closing the sheet drops it from memory.
/// cctv-a (owner decision 016): a watch is only NOTED — the server keeps the
/// clip until its keep time ends (24 h, or 30 days with Premium AI) or until
/// the OWNER deletes it here, so evidence is never lost by one view.
/// Honest states: still coming / already deleted / not sealed for this phone
/// / damaged / network.
class CashClipSheet extends StatefulWidget {
  final CashGuardSource source;
  final int eventId;
  final bool owner;

  /// Tests / gallery: start with this decoded clip (no network, no crypto).
  final CashClip? preview;

  /// cctvx: a person the owner SHARED the clip with — their full watch
  /// deletes their copy too (same 24 h window).
  final bool reportsView;

  /// cctvx: the owner may share the clip with one Circle member and export
  /// the evidence pack while the clip is open on this phone.
  final CctvxSource? extras;
  final String photoUrl;

  /// cctvplay: an alert of a PHONE camera — the preview is kept 24 h for the
  /// family too, and the full video can be fetched from the camera phone.
  /// [previewStatus] 'none' = no preview for this alert (skip loading it).
  final PhoneCamClipSource? phoneSource;
  final String previewStatus;

  /// cctv-a: "Save to phone" (tests inject a fake; default = GIF -> gallery).
  final CashClipSaver? saver;

  /// cctv-a: the keep-until time when opened with [preview] (tests / gallery).
  final DateTime? previewKeptUntil;
  const CashClipSheet(
      {super.key,
      required this.source,
      required this.eventId,
      required this.owner,
      this.preview,
      this.reportsView = false,
      this.extras,
      this.photoUrl = '',
      this.phoneSource,
      this.previewStatus = '',
      this.saver,
      this.previewKeptUntil});

  static Future<void> show(BuildContext context, CashGuardSource source, int eventId, bool owner,
          {bool reportsView = false,
          CctvxSource? extras,
          String photoUrl = '',
          PhoneCamClipSource? phoneSource,
          String previewStatus = ''}) =>
      showAppSheet<void>(
        context: context,
        isScrollControlled: true,
        showDragHandle: true,
        builder: (_) => CashClipSheet(
            source: source,
            eventId: eventId,
            owner: owner,
            reportsView: reportsView,
            extras: extras,
            photoUrl: photoUrl,
            phoneSource: phoneSource,
            previewStatus: previewStatus),
      );

  @override
  State<CashClipSheet> createState() => _CashClipSheetState();
}

enum _St { loading, pending, gone, notSealed, failed, ready, none }

class _CashClipSheetState extends State<CashClipSheet> {
  _St _st = _St.loading;
  String _msg = '';
  CashClip? _clip;
  int _i = 0;
  bool _playing = false;
  bool _reportedViewed = false;
  bool _deletedOnServer = false;
  Timer? _timer;
  // cctvx: the ciphertext + my envelope stay in memory while the sheet is
  // open, so the owner can share the clip even after the server deleted it
  Uint8List? _ct;
  Map<String, dynamic>? _meta;
  // cctvplay: the phone camera's extras from the envelope (limits + full video)
  Map<String, dynamic>? _pc;
  bool _keptForAll = false;
  // cctv-a: until when the server keeps it, and whether I may delete it
  DateTime? _keptUntil;
  bool _canDelete = false;
  bool _saving = false;
  bool _deleting = false;
  bool _confirmDelete = false;

  @override
  void initState() {
    super.initState();
    if (widget.preview != null) {
      _clip = widget.preview;
      _st = _St.ready;
      _keptUntil = widget.previewKeptUntil;
      _canDelete = widget.owner && widget.source is CashClipDeleteSource;
    } else if (widget.previewStatus == 'none') {
      _st = _St.none; // a phone-camera alert without a preview: full video only
    } else {
      _load();
    }
  }

  @override
  void dispose() {
    _timer?.cancel();
    _clip = null; // dropped from memory — never written anywhere
    _ct = null;
    _meta = null;
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _st = _St.loading;
      _msg = '';
    });
    try {
      final env = await widget.source.clip(widget.eventId);
      final status = (env['status'] ?? '').toString();
      if (env['phonecam'] is Map && mounted) {
        setState(() {
          _pc = wmMap(env['phonecam']);
          _keptForAll = env['delete_on_view'] == false;
        });
      }
      if (status == 'pending') {
        if (mounted) setState(() => _st = _St.pending);
        return;
      }
      _keptUntil = DateTime.tryParse((env['expires_at'] ?? '').toString())?.toLocal();
      _canDelete = env['can_delete'] == true && widget.source is CashClipDeleteSource;
      final url = (env['url'] ?? '').toString();
      final meta = wmMap(env['meta']);
      final bytes = await widget.source.download(url);
      final keys = await widget.source.myKeys();
      CashClip clip;
      try {
        // a small clip opens inline; a real one (~0.3-1 MB) in an isolate
        clip = bytes.length < 64 * 1024
            ? openClip(meta: meta, ciphertext: bytes, keys: keys)
            : await openClipInIsolate(meta: meta, ciphertext: bytes, keys: keys);
      } on ClipOpenError catch (e) {
        if (mounted) {
          setState(() => _st = e.code == 'no_key' ? _St.notSealed : _St.failed);
        }
        return;
      }
      if (!mounted) return;
      setState(() {
        _clip = clip;
        _ct = bytes;
        _meta = meta;
        _st = _St.ready;
      });
      _play();
    } catch (e) {
      final code = wmStatus(e);
      if (!mounted) return;
      setState(() {
        _msg = wmError(e) ?? '';
        _st = code == 410
            ? _St.gone
            : code == 409
                ? _St.notSealed
                : _St.failed;
      });
    }
  }

  void _play() {
    final c = _clip;
    if (c == null || c.frames.isEmpty) return;
    _timer?.cancel();
    if (_i >= c.frames.length - 1) _i = 0;
    final ms = (1000 / c.fps).round().clamp(60, 1000);
    setState(() => _playing = true);
    _timer = Timer.periodic(Duration(milliseconds: ms), (t) {
      if (!mounted) {
        t.cancel();
        return;
      }
      if (_i >= c.frames.length - 1) {
        t.cancel();
        setState(() => _playing = false);
        _watchedOnce();
        return;
      }
      setState(() => _i++);
    });
  }

  void _pause() {
    _timer?.cancel();
    setState(() => _playing = false);
  }

  Future<void> _watchedOnce() async {
    if (_reportedViewed || !(widget.owner || widget.reportsView) || widget.preview != null) return;
    _reportedViewed = true;
    try {
      final r = await widget.source.clipViewed(widget.eventId);
      if (mounted) setState(() => _deletedOnServer = r['deleted'] == true);
    } catch (_) {
      // best-effort: only a note; the clip stays until its keep time anyway
    }
  }

  /// cctv-a: "Save to phone" — on this person's tap only.
  Future<void> _save() async {
    final c = _clip;
    if (c == null || _saving) return;
    final t = AppLocalizations.of(context);
    setState(() => _saving = true);
    final r = await (widget.saver ?? saveCashClipToPhone)(c, widget.eventId);
    if (!mounted) return;
    setState(() => _saving = false);
    ScaffoldMessenger.maybeOf(context)?.showSnackBar(SnackBar(
        content: Text(r == 'ok'
            ? t.cgClipSavedPhone
            : r == 'unsupported'
                ? t.md1SaveOld
                : t.cgClipSaveFailed)));
  }

  /// cctv-a: the OWNER deletes the server copy (asked once more inline).
  Future<void> _delete() async {
    final src = widget.source;
    if (src is! CashClipDeleteSource || _deleting) return;
    setState(() => _deleting = true);
    try {
      final r = await (src as CashClipDeleteSource).deleteClip(widget.eventId);
      if (!mounted) return;
      setState(() {
        _deleting = false;
        _confirmDelete = false;
        _deletedOnServer = r['deleted'] == true || r['status'] == 'deleted';
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _deleting = false;
        _confirmDelete = false;
      });
      ScaffoldMessenger.maybeOf(context)
          ?.showSnackBar(SnackBar(
              content: Text(wmError(e) ?? AppLocalizations.of(context).cgClipFailed)));
    }
  }

  String _until(String lang) {
    final u = _keptUntil;
    if (u == null) return '';
    String two(int v) => v.toString().padLeft(2, '0');
    return wmDigits(lang, '${two(u.day)}/${two(u.month)} ${two(u.hour)}:${two(u.minute)}');
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final lang = wmLang(context);
    final scheme = Theme.of(context).colorScheme;
    Widget body;
    switch (_st) {
      case _St.loading:
        body = _note(context, null, t.cgClipOpening, busy: true);
      case _St.pending:
        body = _note(context, Icons.hourglass_top_rounded, t.cgClipPending,
            action: OutlinedButton(
                style: OutlinedButton.styleFrom(minimumSize: const Size(120, 48)),
                onPressed: _load,
                child: Text(t.wmRetry)));
      case _St.gone:
        body = _note(context, Icons.delete_sweep_outlined, _msg.isNotEmpty ? _msg : t.cgClipGone);
      case _St.notSealed:
        body = _note(context, Icons.key_off_outlined, t.cgClipNotSealed);
      case _St.none:
        body = _note(context, Icons.photo_outlined, t.pcpNoPreview);
      case _St.failed:
        body = _note(context, Icons.error_outline_rounded, _msg.isNotEmpty ? _msg : t.cgClipFailed,
            action: OutlinedButton(
                style: OutlinedButton.styleFrom(minimumSize: const Size(120, 48)),
                onPressed: _load,
                child: Text(t.wmRetry)));
      case _St.ready:
        final c = _clip!;
        final secs = c.durationS.round();
        body = Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          AspectRatio(
            aspectRatio: 16 / 9,
            child: Semantics(
              label: t.cgClipLabel(wmDigits(lang, secs)),
              image: true,
              child: ColoredBox(
                color: Colors.black,
                child: c.frames.isEmpty
                    ? const SizedBox.shrink()
                    : Image.memory(c.frames[_i], fit: BoxFit.contain, gaplessPlayback: true,
                        errorBuilder: (_, __, ___) => Center(
                            child: Text(t.cgClipFailed, style: AType.bodyMedium.copyWith(color: Colors.white)))),
              ),
            ),
          ),
          const SizedBox(height: 8),
          LinearProgressIndicator(
            value: c.frames.length <= 1 ? 1 : _i / (c.frames.length - 1),
            semanticsLabel: t.cgClipProgress,
          ),
          const SizedBox(height: 8),
          Row(children: [
            IconButton.filledTonal(
              iconSize: 28,
              constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
              tooltip: _playing ? t.cgPause : t.cgPlay,
              onPressed: _playing ? _pause : _play,
              icon: Icon(_playing ? Icons.pause_rounded : Icons.play_arrow_rounded),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Text(t.cgClipSeconds(wmDigits(lang, secs)),
                  style: Theme.of(context).textTheme.bodyMedium),
            ),
          ]),
          const SizedBox(height: 6),
          Text(
            key: const ValueKey('cg-clip-keep-note'),
            _keptForAll
                ? t.pcpPreviewNote(wmDigits(lang, ((_pc?['preview_keep_h'] as num?) ?? 24).toInt()))
                : _deletedOnServer
                    ? t.cgClipDeletedNow
                    : _keptUntil != null
                        ? (widget.owner
                            ? t.cgClipKeptUntilOwner(_until(lang))
                            : t.cgClipKeptUntilViewer(_until(lang)))
                        : (widget.owner ? t.cgClipKeptOwner : t.cgClipKeptViewer),
            style: Theme.of(context).textTheme.bodySmall,
          ),
          // cctv-a (owner decision 016): keep a copy on this phone, and the
          // owner's own early delete (asked once more, inline)
          const SizedBox(height: 10),
          Wrap(spacing: 8, runSpacing: 8, children: [
            OutlinedButton.icon(
              key: const ValueKey('cg-clip-save'),
              style: OutlinedButton.styleFrom(minimumSize: const Size(48, 48)),
              icon: _saving
                  ? const SizedBox(
                      width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                  : const Icon(Icons.download_rounded),
              label: Text(t.cgClipSavePhone),
              onPressed: _saving ? null : _save,
            ),
            if (_canDelete && !_deletedOnServer && !_confirmDelete)
              TextButton.icon(
                key: const ValueKey('cg-clip-delete'),
                style: TextButton.styleFrom(minimumSize: const Size(48, 48)),
                icon: const Icon(Icons.delete_outline_rounded),
                label: Text(t.cgClipDeleteServer),
                onPressed: () => setState(() => _confirmDelete = true),
              ),
          ]),
          if (_confirmDelete) ...[
            const SizedBox(height: 8),
            DecoratedBox(
              key: const ValueKey('cg-clip-delete-confirm'),
              decoration: BoxDecoration(
                  color: scheme.errorContainer, borderRadius: BorderRadius.circular(12)),
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                  Text(t.cgClipDeleteAsk,
                      style: TextStyle(color: scheme.onErrorContainer)),
                  const SizedBox(height: 8),
                  Wrap(spacing: 8, runSpacing: 8, alignment: WrapAlignment.end, children: [
                    TextButton(
                      style: TextButton.styleFrom(minimumSize: const Size(48, 48)),
                      onPressed: _deleting ? null : () => setState(() => _confirmDelete = false),
                      child: Text(t.cgClipDeleteKeep),
                    ),
                    FilledButton(
                      key: const ValueKey('cg-clip-delete-yes'),
                      style: FilledButton.styleFrom(
                          minimumSize: const Size(48, 48),
                          backgroundColor: scheme.error,
                          foregroundColor: scheme.onError),
                      onPressed: _deleting ? null : _delete,
                      child: Text(t.cgClipDeleteYes),
                    ),
                  ]),
                ]),
              ),
            ),
          ],
          if (widget.owner && widget.extras != null) ...[
            const SizedBox(height: 10),
            Wrap(spacing: 8, runSpacing: 8, children: [
              OutlinedButton.icon(
                style: OutlinedButton.styleFrom(minimumSize: const Size(48, 48)),
                icon: const Icon(Icons.ios_share_rounded),
                label: Text(t.cxShareClip),
                onPressed: () => shareClipFlow(context, widget.source, widget.extras!, widget.eventId,
                    meta: _meta, ciphertext: _ct),
              ),
              OutlinedButton.icon(
                style: OutlinedButton.styleFrom(minimumSize: const Size(48, 48)),
                icon: const Icon(Icons.inventory_2_outlined),
                label: Text(t.cxEvidence),
                onPressed: () => exportEvidenceFlow(context, widget.extras!, widget.eventId,
                    photoUrl: widget.photoUrl, clip: _clip),
              ),
            ]),
          ],
        ]);
    }
    return SafeArea(
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Text(t.cgDecideTitle, style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 4),
          Row(children: [
            Icon(Icons.lock_rounded, size: 16, color: scheme.primary),
            const SizedBox(width: 6),
            Expanded(child: Text(t.cgClipE2e, style: Theme.of(context).textTheme.bodySmall)),
          ]),
          const SizedBox(height: 12),
          body,
          // cctvplay: the full video from the camera phone, on demand
          if (widget.phoneSource != null && (_pc != null || _st == _St.none || _st == _St.failed)) ...[
            const Divider(height: 28),
            PhoneCamFullVideo(
              source: widget.phoneSource!,
              eventId: widget.eventId,
              initial: _pc == null
                  ? null
                  : {
                      ...wmMap(_pc!['full']),
                      'clip_s': _pc!['clip_s'],
                      'keep_h': _pc!['full_keep_h'],
                    },
            ),
          ],
        ]),
      ),
    );
  }

  Widget _note(BuildContext context, IconData? icon, String text, {bool busy = false, Widget? action}) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 24),
      child: Column(children: [
        if (busy) const CircularProgressIndicator() else Icon(icon, size: 44),
        const SizedBox(height: 12),
        Text(text, textAlign: TextAlign.center),
        if (action != null) ...[const SizedBox(height: 12), action],
      ]),
    );
  }
}

/// Synthetic frames for tests / the gallery (no camera, no crypto).
CashClip cashClipPreview(List<Uint8List> frames, {double fps = 5}) =>
    CashClip(fps, frames, [for (var i = 0; i < frames.length; i++) i / fps]);

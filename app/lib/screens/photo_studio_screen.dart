import 'dart:math' as math;
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../ads/ad_placements.dart' show AdExit, AdExitPlacement;
import '../ads/ad_banner_slot.dart' show AdBannerSlot;
import '../l10n/app_localizations.dart';
import '../photo_studio/ps_backend.dart';
import '../photo_studio/ps_controller.dart';
import '../photo_studio/ps_edit.dart';
import '../photo_studio/ps_engines.dart';
import '../photo_studio/ps_enhance.dart' show AiPlan, StudioEnhanceEngine;
import '../photo_studio/ps_gate_sheet.dart';
import '../photo_studio/ps_inapp_exits.dart'; // aileft
import '../photo_studio/ps_models.dart';
import '../photo_studio/ps_report.dart';
import '../photo_studio/ps_tools.dart';
import '../photo_studio/ps_web_import.dart';
import '../state.dart';
import '../ds/ds.dart';
import '../theme.dart';
import '../widgets/ladder_common.dart' show fmtInt;
import '../widgets/photo_compare.dart';
import '../widgets/skeleton.dart';
import '../widgets/voice_input.dart';
import 'photo_edit_screens.dart';
import 'plans_screen.dart';
import 'package:assisto/widgets/app_sheet.dart';

/// PHOTO STUDIO (ps1-photo) — "your face stays yours, just at its best".
///
/// * Free users: entry interstitial first (server-capped, default 30 min),
///   reduced watermarked preview, and EVERY exit (save / share / wallpaper /
///   copy / open-in) goes through [PhotoStudioController.export] -> the one
///   export gate (rewarded ads verified server-side, or credits).
/// * Premium / Business: no ads ever, clean full-quality saves.
/// * One-tap enhance runs on-device ([StudioEnhanceEngine]): the instant
///   classical pipeline on every phone + optional AI restore (downloaded once
///   from our server, then offline), the AI result kept only when the face
///   check passes.
/// * Prompt edits need the cloud image-AI key: without it the section is
///   hidden; the owner sees a small "add a key" note instead.
/// perf2gb: decode width of the on-screen preview. Free users keep the
/// watermarked preview size; everyone else gets twice the screen's pixel
/// width (sharp, room for the compare slider), never the full camera size:
/// a 12 MP photo decoded at full size is ~48 MB per image, and the compare
/// view shows two (2 GB CI run 40594862540: native heap +80 MB). Export and
/// edits always use the original bytes — this is display only.
int? psPreviewCacheWidth({
  required bool free,
  required int previewMaxPx,
  required double screenWidth,
  required double dpr,
}) {
  if (free) return math.min(previewMaxPx, 1024);
  if (screenWidth <= 0 || dpr <= 0) return null;
  return math.min(2048, (screenWidth * dpr * 2).round());
}

class PhotoStudioScreen extends StatefulWidget {
  const PhotoStudioScreen(
      {super.key, this.deps, this.controller, this.webImport, this.initialBytes,
      this.initialPrompt = ''});

  /// aifinal PART 7g: a photo sent from the AI chat ("Edit in Photo Studio")
  /// with the user's instruction pre-filled (they still tap Edit themselves).
  final Uint8List? initialBytes;
  final String initialPrompt;

  /// w1-webphoto: a photo made on lifeassisto.com/photo, opened by the deep
  /// link. Exported through the same gate as every other result.
  final WebPhotoImport? webImport;

  /// Inject for tests / the screenshot gallery; default talks to the server.
  final PsDeps? deps;

  /// A pre-built controller (gallery states). Not disposed by the screen.
  final PhotoStudioController? controller;

  @override
  State<PhotoStudioScreen> createState() => _PhotoStudioScreenState();
}

class _PhotoStudioScreenState extends State<PhotoStudioScreen>
    with WidgetsBindingObserver {
  late final PhotoStudioController _c;

  /// photoperf: every decoded image this screen put in Flutter's image cache
  /// (evicted when the studio closes or memory runs low).
  final Set<ImageProvider> _shown = {};
  late final bool _ownsController;
  final _prompt = TextEditingController();
  /// aifinal PART 7a: the instructions already applied in this session —
  /// shown like a chat; each new one edits the LAST result.
  final List<String> _turns = [];
  late final VoiceDictation _voice = VoiceDictation();

  /// aileft: "Add to business catalog" shows only for a shop owner.
  bool _hasCatalog = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) async {
      if (!mounted) return;
      AppState? app;
      try {
        app = context.read<AppState>();
      } catch (_) {}
      if (app == null) return;
      final has = await psHasCatalog(app.api);
      if (mounted && has != _hasCatalog) setState(() => _hasCatalog = has);
    });
    _ownsController = widget.controller == null;
    _c = widget.controller ??
        PhotoStudioController(widget.deps ??
            PsDeps(backend: ApiPsBackend(context.read<AppState>().api)));
    _c.addListener(_onChange);
    WidgetsBinding.instance.addObserver(this);
    if (_ownsController) {
      WidgetsBinding.instance.addPostFrameCallback((_) async {
        await _c.init();
        final w = widget.webImport;
        if (w != null && !_c.disposed && _c.phase == PsPhase.open) {
          _c.loadWebImport(w);
        }
        final ib = widget.initialBytes;
        if (ib != null && w == null && !_c.disposed && _c.phase == PsPhase.open) {
          await _c.openBytes(ib);
          if (mounted && widget.initialPrompt.isNotEmpty) {
            _prompt.text = widget.initialPrompt;
          }
        }
      });
    }
  }

  void _onChange() {
    if (!mounted) return;
    setState(() {});
    final n = _c.notice;
    if (n == PsNotice.none || n == PsNotice.refused) return;
    final text = _noticeText(AppLocalizations.of(context), n);
    if (text.isEmpty) return;
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(text)));
  }

  /// photoperf: Android says memory is low -> drop our decoded images and
  /// let the controller free the native models (all come back lazily).
  @override
  void didHaveMemoryPressure() {
    _evictShown();
    _c.onMemoryPressure();
  }

  void _evictShown() {
    for (final p in _shown) {
      try {
        p.evict();
      } catch (_) {}
    }
    _shown.clear();
  }

  /// One cached decode of [bytes] at [cacheWidth] (same provider Image.memory
  /// would build), remembered for eviction.
  ImageProvider _provider(Uint8List bytes, int? cacheWidth) {
    final p = ResizeImage.resizeIfNeeded(cacheWidth, null, MemoryImage(bytes));
    if (_shown.length > 64) _evictShown();
    _shown.add(p);
    return p;
  }

  @override
  void dispose() {
    // OWNER ADS FINAL: leaving after a finished task -> exit placement
    AdExit.maybeShow(AdExitPlacement.photoAfterSave);
    WidgetsBinding.instance.removeObserver(this);
    _evictShown();
    _c.removeListener(_onChange);
    if (_ownsController) _c.dispose();
    _prompt.dispose();
    _voice.dispose();
    super.dispose();
  }

  String _noticeText(AppLocalizations t, PsNotice n) => switch (n) {
        PsNotice.enhancePreparing => t.psEnhancePreparing,
        PsNotice.identityCheckMissing => t.psIdentityUnavailable,
        PsNotice.aiFellBack => t.psAiFellBack,
        PsNotice.aiDownloadFailed => t.psAiDownloadFailed,
        PsNotice.identityFailed => t.psIdentityFailed,
        PsNotice.providerMissing => t.psProviderMissing(_c.noticeText),
        PsNotice.sinkUnavailable => t.psSinkUnavailable,
        PsNotice.adUnavailable => t.psAdUnavailable,
        PsNotice.insufficient =>
          _c.noticeText.isNotEmpty ? _c.noticeText : t.psInsufficient,
        PsNotice.failed =>
          _c.noticeText.isNotEmpty ? _c.noticeText : t.psFailed,
        PsNotice.saved => t.psSaved,
        PsNotice.shared => t.psShared,
        PsNotice.opened => t.psOpened,
        PsNotice.cancelled => t.psCancelled,
        PsNotice.needPhoto => t.psNeedPhoto,
        PsNotice.needPrompt => t.psNeedPrompt,
        PsNotice.webImportNoEdit => t.psWebEditNote,
        PsNotice.aiStepFailed => t.d1psAiStepFailed,
        PsNotice.toolFailed => t.d1psToolFailed,
        PsNotice.noSubject => t.d1psNoSubject,
        PsNotice.tooBig => t.d1psTooBig,
        PsNotice.batchDone => t.d1psBatchDone,
        PsNotice.limitReached => _c.noticeText.isNotEmpty ? _c.noticeText : t.d1psLimitReached,
        PsNotice.stillWorking => t.d1psStillWorking,
        PsNotice.reported => t.d1psReported,
        PsNotice.queuedBudget => t.pfQueuedBudget,
        PsNotice.editFailed => t.psbEditFailed,
        PsNotice.savedGallery => t.psbSavedGallery,
        PsNotice.idTooBig => t.psbIdTooBig,
        PsNotice.offline => t.psOffline,
        PsNotice.refused || PsNotice.none => '',
      };

  // ------------------------------------------------------------------ d1-photo helpers
  /// "12 s" / "2 min" (localised) from milliseconds (rounded up, never 0).
  String _dur(AppLocalizations t, int ms) {
    final sec = math.max(1, (ms / 1000).ceil());
    if (sec < 90) return t.d1psSeconds(fmtInt(context, sec));
    return t.d1psMinutes(fmtInt(context, (sec / 60).ceil()));
  }

  String _mb(int bytes) {
    final tenths = (bytes / (1024 * 1024) * 10).round();
    return '${fmtInt(context, tenths ~/ 10)}.${fmtInt(context, tenths % 10)} MB';
  }

  String _toolLabel(AppLocalizations t, PsTool tool) => switch (tool) {
        PsTool.upscale2x => t.d1psToolUpscale2x,
        PsTool.upscale4x => t.d1psToolUpscale4x,
        PsTool.denoise => t.d1psToolDenoise,
        PsTool.lowLight => t.d1psToolLowLight,
        PsTool.bgBlur => t.d1psToolBgBlur,
        PsTool.bgWhite => t.psbToolBgWhite,
        PsTool.bgBlue => t.psbToolBgBlue,
        PsTool.bgRemove => t.psbToolBgRemove,
      };

  IconData _toolIcon(PsTool tool) => switch (tool) {
        PsTool.upscale2x => Icons.zoom_in_rounded,
        PsTool.upscale4x => Icons.zoom_out_map_rounded,
        PsTool.denoise => Icons.grain_rounded,
        PsTool.lowLight => Icons.light_mode_rounded,
        PsTool.bgBlur => Icons.blur_on_rounded,
        PsTool.bgWhite => Icons.format_color_fill_rounded,
        PsTool.bgBlue => Icons.water_drop_rounded,
        PsTool.bgRemove => Icons.layers_clear_rounded,
      };

  String _restoreLabel(AppLocalizations t, PsFeature f) => switch (f) {
        PsFeature.deblur => t.d1psRestoreDeblur,
        PsFeature.colorize => t.d1psRestoreColorize,
        PsFeature.oldRestore => t.d1psRestoreOld,
        _ => f.wire,
      };

  String _stageText(AppLocalizations t, PsProgress p) => switch (p.stage) {
        PsStage.download => t.d1psStageDownload(p.fraction == null
            ? ''
            : '${fmtInt(context, (p.fraction! * 100).round())}%'),
        PsStage.analyse => t.d1psStageAnalyse,
        PsStage.ai => p.total > 0
            ? t.d1psStageAi(fmtInt(context, p.done), fmtInt(context, p.total))
            : t.psWorking,
        PsStage.mask => t.d1psStageMask,
        PsStage.classic => t.d1psStageClassic,
        PsStage.server => p.item > 1
            ? t.d1psStageQueue(fmtInt(context, p.item))
            : t.d1psStageServer,
        PsStage.batch => t.d1psStageBatch(fmtInt(context, p.item), fmtInt(context, p.items)),
        // photoperf: the full-resolution render after the gate (bar + %)
        PsStage.export => p.fraction == null
            ? t.d1psStageClassic
            : '${t.d1psStageClassic} ${fmtInt(context, (p.fraction! * 100).round())}%',
      };

  void _openPlans() => Navigator.of(context)
      .push(MaterialPageRoute(builder: (_) => const PlansScreen()));

  // ------------------------------------------------------------------ build
  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final s = _c.session;
    return Scaffold(
      // banners-everywhere (owner 26 Oct): banner on the Photo Studio
      // landing / picker ("gallery") only — never while a photo is being
      // edited, processed or exported.
      bottomNavigationBar: AdBannerSlot(
          screen: 'photo_gallery',
          enabled: _c.phase == PsPhase.open && s == null),
      appBar: AppBar(
        title: Text(t.psTitle),
        actions: [
          if (s != null) ...[
            IconButton(
                tooltip: t.psUndo,
                onPressed: s.canUndo ? _c.undo : null,
                icon: const Icon(Icons.undo_rounded)),
            IconButton(
                tooltip: t.psRedo,
                onPressed: s.canRedo ? _c.redo : null,
                icon: const Icon(Icons.redo_rounded)),
            IconButton(
                key: const Key('psHistory'),
                tooltip: t.psHistory,
                onPressed: _history,
                icon: const Icon(Icons.history_rounded)),
          ],
        ],
      ),
      body: switch (_c.phase) {
        PsPhase.loading => const SkeletonList(),
        PsPhase.entryAd => _entryTransition(t),
        PsPhase.error => StateMessage(
            icon: Icons.cloud_off_rounded,
            title: t.loadFailed,
            message: t.loadFailedBody,
            tint: Theme.of(context).colorScheme.error,
            action: FilledButton.icon(
                onPressed: _c.init,
                icon: const Icon(Icons.refresh_rounded),
                label: Text(t.retry)),
          ),
        PsPhase.open => _studio(t),
      },
    );
  }

  Widget _entryTransition(AppLocalizations t) => Center(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          Container(
            width: 72,
            height: 72,
            decoration: const BoxDecoration(
                gradient: Brand.gradient, shape: BoxShape.circle),
            child:
                const Icon(Icons.auto_awesome_rounded, color: Colors.white, size: 34),
          ),
          const SizedBox(height: Gap.lg),
          Text(t.psOpening, style: Theme.of(context).textTheme.titleMedium),
        ]),
      );

  Widget _studio(AppLocalizations t) {
    final s = _c.session;
    return Stack(children: [
      ListView(
        padding: const EdgeInsets.fromLTRB(Gap.lg, Gap.md, Gap.lg, Gap.xxl * 2),
        children: [
          if (s == null) _hero(t) else _preview(t),
          const SizedBox(height: Gap.lg),
          if (_c.refusal != null) ...[
            _refusalCard(t),
            const SizedBox(height: Gap.lg)
          ],
          if (_c.webImport)
            _webCard(t)
          else ...[
            if (_c.batch.isNotEmpty) ...[
              _batchCard(t),
              const SizedBox(height: Gap.lg)
            ],
            if (s != null && _c.enhance.ready) ...[
              _enhanceCard(t),
              const SizedBox(height: Gap.lg)
            ],
            if (s != null && _c.tools.any) ...[
              _toolsCard(t),
              const SizedBox(height: Gap.lg)
            ],
            if (s != null && _showServerEnhance) ...[
              _serverEnhanceCard(t),
              const SizedBox(height: Gap.lg)
            ],
            if (s != null && _templates.isNotEmpty) ...[
              _templatesCard(t),
              const SizedBox(height: Gap.lg)
            ],
            if (s != null && _showRestore) ...[
              _restoreCard(t),
              const SizedBox(height: Gap.lg)
            ],
            // d) prompt edits only exist with a cloud image-AI key; without
            // one users see nothing (never a dead button), the owner a note.
            if (_c.config.providerReady)
              _promptCard(t)
            // geminioff: honest "paused for now" + the free on-phone tools
            else if (_c.config.aiEditComingSoon)
              _aiEditSoonCard(t)
            else if (_c.config.isOwner)
              _ownerKeyNote(t),
          ],
          const SizedBox(height: Gap.lg),
          if (s != null) _exportCard(t),
          // photobar: the everyday editor + Bangladesh ID photos (after the
          // export card so the existing flow keeps its place)
          if (s != null && !_c.webImport) ...[
            const SizedBox(height: Gap.lg),
            _editCard(t),
            const SizedBox(height: Gap.lg),
            _idCard(t),
          ],
          const SizedBox(height: Gap.md),
          _footNotes(t),
        ],
      ),
      if (_c.busy)
        Positioned.fill(
          child: ColoredBox(
            color: Colors.black26,
            child: Center(child: _progressCard(t)),
          ),
        ),
    ]);
  }

  /// d1-photo: honest progress — the real stage, real tile/photo counts from
  /// the engine, a time left estimate from THIS phone's measured speed, and
  /// Cancel (nothing is kept or charged).
  Widget _progressCard(AppLocalizations t) {
    final p = _c.progress;
    final scheme = Theme.of(context).colorScheme;
    final canCancel = p != null && p.stage != PsStage.server;
    final eta = p?.etaMs;
    return ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 340),
      child: Padding(key: const Key('psProgress'), padding: const EdgeInsets.symmetric(horizontal: Gap.lg), child: DsCard(
          padding: const EdgeInsets.all(Gap.lg),
          child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Row(children: [
              const SizedBox(
                  width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2.4)),
              const SizedBox(width: Gap.md),
              Expanded(
                  child: Text(
                      _c.cancelling ? t.d1psStopping : (p == null ? t.psWorking : _stageText(t, p)),
                      style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w600))),
            ]),
            if (p?.fraction != null) ...[
              const SizedBox(height: Gap.md),
              LinearProgressIndicator(key: const Key('psProgressBar'), value: p!.fraction),
            ],
            if (eta != null && eta > 0) ...[
              const SizedBox(height: Gap.xs),
              Text(t.d1psLeft(_dur(t, eta)),
                  style: AType.bodySmall.copyWith(color: scheme.ds.muted)),
            ],
            if (canCancel) ...[
              const SizedBox(height: Gap.sm),
              Align(
                alignment: AlignmentDirectional.centerEnd,
                child: TextButton.icon(
                  key: const Key('psCancelRun'),
                  onPressed: _c.cancelling ? null : _c.cancelRun,
                  icon: const Icon(Icons.close_rounded, size: 18),
                  label: Text(t.cancel),
                ),
              ),
            ],
          ]),
        )),
    );
  }

  // ------------------------------------------------------------------ d1 tools
  Widget _toolsCard(AppLocalizations t) {
    final scheme = Theme.of(context).colorScheme;
    final av = _c.tools;
    final list = [for (final x in PsTool.values) if (av.has(x)) x];
    final dl = (av.needsUpscaleModel ? _c.enhance.aiBytes : 0) +
        (av.needsMaskModel ? (_c.config.aiModel.segment?.size ?? 0) : 0);
    return _card(icon: Icons.handyman_rounded, title: t.d1psToolsTitle, children: [
      Text(t.d1psToolsBody, style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
      const SizedBox(height: Gap.md),
      Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
        for (final tool in list)
          ActionChip(
            key: Key('psTool_${tool.wire}'),
            avatar: Icon(_toolIcon(tool), size: 18, color: scheme.primary),
            label: Text(av.etaMs[tool] == null
                ? _toolLabel(t, tool)
                : '${_toolLabel(t, tool)} · ${t.d1psAbout(_dur(t, av.etaMs[tool]!))}'),
            onPressed: _c.busy ? null : () => _c.runTool(tool),
          ),
      ]),
      if (dl > 0) _infoLine(Icons.download_rounded, t.d1psFirstDownload(_mb(dl))),
      if (_c.free) ...[
        const SizedBox(height: Gap.sm),
        _costLine(t, _c.config.quote(PsFeature.enhanceHd)),
      ],
    ]);
  }

  /// Server / GPU restore: only the jobs the server can really run AND
  /// price are shown; the owner sees what is still missing.
  Widget _restoreCard(AppLocalizations t) {
    final scheme = Theme.of(context).colorScheme;
    const feats = [PsFeature.oldRestore, PsFeature.colorize, PsFeature.deblur];
    final ready = [for (final f in feats) if (_c.config.restoreReady(f)) f];
    final owner = _c.config.isOwner;
    return _card(icon: Icons.auto_fix_normal_rounded, title: t.d1psRestoreTitle, children: [
      Text(t.d1psRestoreBody, style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
      if (ready.isNotEmpty) ...[
        const SizedBox(height: Gap.md),
        for (final f in ready) ...[
          SizedBox(
            width: double.infinity,
            child: OutlinedButton.icon(
              key: Key('psRestore_${f.wire}'),
              onPressed: _c.busy
                  ? null
                  : () => _c.runRestore(
                      f, SheetGateUi(context, forRun: true, onPremium: _c.free ? _openPlans : null)),
              icon: const Icon(Icons.cloud_upload_rounded),
              label: Text(_restoreLabel(t, f)),
            ),
          ),
          if (f == PsFeature.oldRestore)
            SwitchListTile(
              key: const Key('psRestoreColorize'),
              contentPadding: EdgeInsets.zero,
              dense: true,
              title: Text(t.d1psRestoreColorizeToo),
              value: _c.restoreColorize,
              onChanged: _c.busy ? null : (v) => setState(() => _c.restoreColorize = v),
            ),
          if (_c.free) _costLine(t, _c.config.quote(f)),
          const SizedBox(height: Gap.sm),
        ],
      ],
      if (owner) ...[
        for (final f in feats)
          if (!_c.config.restoreReady(f))
            _infoLine(
                Icons.key_rounded,
                t.d1psOwnerRestoreNeeds(_restoreLabel(t, f),
                    _c.config.restoreNeeds[f.wire] ?? _c.config.quote(f).message)),
        _infoLine(Icons.face_rounded, t.d1psOwnerNoFaceModel),
      ],
    ]);
  }

  // ------------------------------------------------------------------ photo-final
  /// Shown only when the server can really run it (quote ok) — or for a free
  /// user whose free enhances are used, so the honest reason + Premium shows.
  bool get _showServerEnhance {
    final q = _c.config.quote(PsFeature.enhanceServer);
    return q.ok || q.reason == 'week_free_used' || q.reason == 'daily_limit' ||
        _c.config.restoreReady(PsFeature.ultraHd);
  }

  Widget _serverEnhanceCard(AppLocalizations t) {
    final scheme = Theme.of(context).colorScheme;
    final q = _c.config.quote(PsFeature.enhanceServer);
    final uq = _c.config.quote(PsFeature.ultraHd);
    final cap = _c.config.enhanceCap;
    final gate = SheetGateUi(context, forRun: true, onPremium: _c.free ? _openPlans : null);
    return _card(icon: Icons.hd_rounded, title: t.pfTitle, children: [
      Text(t.pfBody, style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
      const SizedBox(height: Gap.md),
      SizedBox(
        width: double.infinity,
        child: SegmentedButton<EditStrength>(
          key: const Key('pfPreset'),
          showSelectedIcon: false,
          segments: [
            ButtonSegment(value: EditStrength.natural, label: Text(t.pfNatural)),
            ButtonSegment(value: EditStrength.strong, label: Text(t.pfStrong)),
          ],
          selected: {_c.strength == EditStrength.strong ? EditStrength.strong : EditStrength.natural},
          onSelectionChanged: _c.busy ? null : (v) => _c.setStrength(v.first),
        ),
      ),
      if (cap.bgBlur)
        SwitchListTile(
          key: const Key('pfBlur'),
          contentPadding: EdgeInsets.zero,
          dense: true,
          title: Text(t.pfPortraitBlur),
          value: _c.portraitBlur,
          onChanged: _c.busy ? null : _c.setPortraitBlur,
        ),
      const SizedBox(height: Gap.sm),
      if (q.ok || !_c.config.restoreReady(PsFeature.ultraHd))
        SizedBox(
          width: double.infinity,
          child: FilledButton.icon(
            key: const Key('pfEnhance'),
            onPressed: _c.busy ? null : () => _c.runRestore(PsFeature.enhanceServer, gate),
            icon: const Icon(Icons.auto_awesome_rounded),
            label: Text(t.pfEnhanceButton),
          ),
        ),
      if (!q.ok && q.message.isNotEmpty) _infoLine(Icons.info_outline_rounded, q.message),
      if (q.freeLeft != null)
        _infoLine(Icons.card_giftcard_rounded, t.pfFreeLeft(fmtInt(context, q.freeLeft!)))
      else if (q.ads != null)
        _infoLine(Icons.ondemand_video_rounded, t.pfAdsEach(fmtInt(context, q.ads!.ads))),
      if (_c.config.restoreReady(PsFeature.ultraHd)) ...[
        const SizedBox(height: Gap.sm),
        SizedBox(
          width: double.infinity,
          child: OutlinedButton.icon(
            key: const Key('pfUltra'),
            onPressed: _c.busy ? null : () => _c.runRestore(PsFeature.ultraHd, gate),
            icon: const Icon(Icons.four_k_rounded),
            label: Text(t.pfUltraButton(fmtInt(context, uq.leftMonth ?? 0))),
          ),
        ),
      ],
      if (cap.faceLock) _infoLine(Icons.lock_person_rounded, t.d1psFaceLockPromise),
    ]);
  }

  // ------------------------------------------------------------------ d1 v2 templates
  List<PsTemplate> get _templates => [
        for (final tp in _c.config.templates)
          if (tp.feature.isRestore
              ? _c.config.restoreReady(tp.feature)
              : _c.config.providerReady)
            tp
      ];

  Widget _templatesCard(AppLocalizations t) {
    final scheme = Theme.of(context).colorScheme;
    final lim = _c.config.limits, use = _c.config.usage;
    final gifts = ((lim['free_gen_lifetime'] ?? 0) - (use['gen_lifetime'] ?? 0)).clamp(0, 99);
    return _card(icon: Icons.bolt_rounded, title: t.d1psTemplatesTitle, children: [
      Text(t.d1psTemplatesBody, style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
      const SizedBox(height: Gap.md),
      Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
        for (final tp in _templates)
          ActionChip(
            key: Key('psTpl_${tp.id}'),
            avatar: Icon(
                tp.feature == PsFeature.enhanceServer
                    ? Icons.hd_rounded
                    : (tp.feature.isRestore ? Icons.history_edu_rounded : Icons.auto_awesome_rounded),
                size: 18,
                color: scheme.primary),
            label: Text(tp.label),
            onPressed: _c.busy
                ? null
                : () => _c.runTemplate(
                    tp, SheetGateUi(context, forRun: true, onPremium: _c.free ? _openPlans : null)),
          ),
      ]),
      // aileft: the price of every chip BEFORE the tap (never charged on a
      // failed edit — the server refunds at once)
      const SizedBox(height: Gap.sm),
      for (final f in {for (final tp in _templates) tp.feature})
        Padding(
          key: Key('psTplCost_${f.wire}'),
          padding: const EdgeInsets.only(bottom: Gap.xs),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(
                f == PsFeature.enhanceServer
                    ? t.aileftTplCostHd
                    : f.isRestore
                        ? t.aileftTplCostRestore
                        : t.aileftTplCostAi,
                style: AType.bodySmall.copyWith(fontWeight: FontWeight.w700)),
            _costLine(t, _c.config.quote(f)),
          ]),
        ),
      _infoLine(Icons.verified_user_rounded, t.aileftNoChargeOnFail),
      if (_c.free) ...[
        const SizedBox(height: Gap.sm),
        // photo-final: free HD enhance counts live in the HD enhance card
        if (gifts > 0) _infoLine(Icons.card_giftcard_rounded, t.d1psFreeAiLeft(fmtInt(context, gifts))),
      ],
      _infoLine(Icons.lock_person_rounded, t.d1psFaceLockPromise),
    ]);
  }

  Future<void> _reportSheet(AppLocalizations t) async {
    final reasons = <String, String>{
      'face_changed': t.d1psReportFace,
      'offensive': t.d1psReportOffensive,
      'sexual': t.d1psReportSexual,
      'fake_person': t.d1psReportFake,
      'child': t.d1psReportChild,
      'other': t.d1psReportOther,
    };
    final pick = await showAppSheet<String>(
      context: context,
      showDragHandle: true,
      builder: (ctx) => SafeArea(
        child: ListView(shrinkWrap: true, children: [
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: Gap.lg),
            child: Text(t.d1psReportAi, style: AType.titleMedium.copyWith(fontWeight: FontWeight.w800)),
          ),
          for (final e in reasons.entries)
            ListTile(
              key: Key('psReport_${e.key}'),
              title: Text(e.value),
              onTap: () => Navigator.of(ctx).pop(e.key),
            ),
        ]),
      ),
    );
    if (pick != null) await _c.reportCurrent(pick);
  }

  bool get _showRestore {
    const feats = [PsFeature.oldRestore, PsFeature.colorize, PsFeature.deblur];
    return _c.config.isOwner || feats.any(_c.config.restoreReady);
  }

  // ------------------------------------------------------------------ d1 batch
  Widget _batchCard(AppLocalizations t) {
    final scheme = Theme.of(context).colorScheme;
    final av = _c.tools;
    String status(BatchItem it) => switch (it.status) {
          BatchStatus.waiting => t.d1psBatchWaiting,
          BatchStatus.running => t.d1psBatchRunning,
          BatchStatus.done => t.d1psBatchOpen,
          BatchStatus.failed => t.d1psBatchFailed,
          BatchStatus.skipped => t.d1psBatchSkipped,
          BatchStatus.cancelled => t.d1psBatchStopped,
        };
    final running = _c.batchRunning;
    return _card(
        icon: Icons.burst_mode_rounded,
        title: t.d1psBatchTitle(fmtInt(context, _c.batch.length)),
        children: [
          Text(t.d1psBatchBody, style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
          _infoLine(Icons.info_outline_rounded, t.d1psBatchLimit(fmtInt(context, PhotoStudioController.batchMax))),
          const SizedBox(height: Gap.md),
          Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
            FilledButton.icon(
              key: const Key('psBatchEnhance'),
              onPressed: running || _c.busy ? null : () => _c.runBatch(),
              icon: const Icon(Icons.auto_awesome_rounded, size: 18),
              label: Text(t.d1psBatchEnhance),
            ),
            for (final tool in const [PsTool.lowLight, PsTool.denoise, PsTool.bgBlur, PsTool.bgWhite])
              if (!tool.usesMask || av.bgBlur)
                OutlinedButton.icon(
                  key: Key('psBatch_${tool.wire}'),
                  onPressed: running || _c.busy ? null : () => _c.runBatch(tool: tool),
                  icon: Icon(_toolIcon(tool), size: 18),
                  label: Text(_toolLabel(t, tool)),
                ),
          ]),
          const SizedBox(height: Gap.md),
          for (var i = 0; i < _c.batch.length; i++)
            ListTile(
              key: Key('psBatchItem_$i'),
              contentPadding: EdgeInsets.zero,
              leading: ClipRRect(
                borderRadius: BorderRadius.circular(Radii.xs),
                child: SizedBox(
                    width: 48,
                    height: 48,
                    child: Image(
                        image: _provider(_c.batch[i].output ?? _c.batch[i].input, 96),
                        fit: BoxFit.cover,
                        gaplessPlayback: true)),
              ),
              title: Text(t.d1psBatchPhoto(fmtInt(context, i + 1))),
              subtitle: Text(_c.batch[i].status == BatchStatus.skipped ||
                      _c.batch[i].status == BatchStatus.failed
                  ? '${status(_c.batch[i])} — ${_noticeText(t, _c.batch[i].reason)}'
                  : status(_c.batch[i])),
              trailing: _c.batch[i].status == BatchStatus.done
                  ? const Icon(Icons.open_in_full_rounded)
                  : (_c.batch[i].status == BatchStatus.running
                      ? const SizedBox(
                          width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                      : null),
              onTap: _c.batch[i].status == BatchStatus.done && !running
                  ? () => _c.openBatchItem(i)
                  : null,
            ),
          if (!running)
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: TextButton.icon(
                key: const Key('psBatchClear'),
                onPressed: _c.clearBatch,
                icon: const Icon(Icons.clear_all_rounded, size: 18),
                label: Text(t.d1psBatchClear),
              ),
            ),
        ]);
  }

  // ------------------------------------------------------------------ hero
  Widget _hero(AppLocalizations t) {
    final scheme = Theme.of(context).colorScheme;
    // design2: the DS soft hero (light: white -> #F2F7FF; dark: card -> page)
    // design-14-37: the title next to the brand mark (was stacked), what
    // you can make in a soft box, and the buttons in a clear order — one
    // full-width "choose a photo", then camera / many photos side by side.
    final outlined = OutlinedButton.styleFrom(
        // a11y1: primary on the tinted hero was 4.45:1.
        foregroundColor: scheme.ds.primaryInk,
        minimumSize: const Size(48, 48));
    final camera = OutlinedButton.icon(
      style: outlined,
      onPressed: () => _c.pick(camera: true),
      icon: const Icon(Icons.photo_camera_rounded),
      label: Text(t.psPickCamera, textAlign: TextAlign.center),
    );
    final batch = _c.enhance.ready
        ? OutlinedButton.icon(
            key: const Key('psPickBatch'),
            style: outlined,
            onPressed: _c.busy ? null : _c.pickBatch,
            icon: const Icon(Icons.burst_mode_rounded),
            label: Text(t.d1psBatchButton, textAlign: TextAlign.center),
          )
        : null;
    final narrow = MediaQuery.textScalerOf(context).scale(10) > 14;
    return DsHeroCard(
      padding: const EdgeInsets.all(Gap.lg),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Row(children: [
          Container(
            width: 48,
            height: 48,
            decoration: const BoxDecoration(
                gradient: Brand.gradient, shape: BoxShape.circle),
            child: const Icon(Icons.auto_awesome_rounded, color: Colors.white, size: 24),
          ),
          const SizedBox(width: Gap.md),
          Expanded(
            child: Text(t.psTagline,
                style: Theme.of(context)
                    .textTheme
                    .titleLarge
                    ?.copyWith(fontWeight: FontWeight.w800, height: 1.3)),
          ),
        ]),
        const SizedBox(height: Gap.sm),
        Text(_c.config.providerReady ? t.psEmptyBody : t.psEmptyBodyNoPrompt,
            style: AType.bodyMedium.copyWith(color: scheme.ds.muted, height: 1.4)),
        const SizedBox(height: Gap.md),
        // photobar: say what people can make here (they did not know)
        Container(
          padding: const EdgeInsets.all(Gap.md),
          decoration: BoxDecoration(
            color: scheme.ds.primarySoft,
            borderRadius: BorderRadius.circular(DsRadius.card),
          ),
          child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Icon(Icons.badge_outlined, size: 20, color: scheme.ds.primaryInk),
            const SizedBox(width: Gap.sm),
            Expanded(
              child: Text(t.psbHeroCan,
                  key: const Key('psbHeroCan'),
                  style: AType.bodyMedium.copyWith(color: scheme.ds.text, height: 1.4)),
            ),
          ]),
        ),
        const SizedBox(height: Gap.lg),
        FilledButton.icon(
          key: const Key('psPickGallery'),
          style: FilledButton.styleFrom(minimumSize: const Size(48, 52)),
          onPressed: () => _c.pick(camera: false),
          icon: const Icon(Icons.photo_library_rounded),
          label: Text(t.psPickGallery),
        ),
        const SizedBox(height: Gap.sm),
        if (batch == null)
          camera
        else if (narrow) ...[
          camera,
          const SizedBox(height: Gap.sm),
          batch,
        ] else
          IntrinsicHeight(
            child: Row(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Expanded(child: camera),
              const SizedBox(width: Gap.sm),
              Expanded(child: batch),
            ]),
          ),
        if (!_c.free) ...[
          const SizedBox(height: Gap.md),
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: _pill(Icons.workspace_premium_rounded, t.psPremiumClean,
                AssistoTokens.of(context).success),
          ),
        ],
      ]),
    );
  }

  Widget _pill(IconData icon, String text, Color color) => Container(
        padding:
            const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.xs + 2),
        decoration: BoxDecoration(
          color: color.withValues(alpha: 0.12),
          borderRadius: BorderRadius.circular(Radii.pill),
        ),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          Icon(icon, size: 16, color: color),
          const SizedBox(width: Gap.xs),
          Flexible(child: Text(text, style: AType.bodySmall)),
        ]),
      );

  // ------------------------------------------------------------------ preview
  Widget _image(Uint8List bytes) {
    final mq = MediaQuery.maybeOf(context);
    return Image(
      image: _provider(
          bytes,
          psPreviewCacheWidth(
              free: _c.free,
              previewMaxPx: _c.config.previewMaxPx,
              screenWidth: mq?.size.width ?? 0,
              dpr: mq?.devicePixelRatio ?? 0)),
      fit: BoxFit.cover,
      gaplessPlayback: true,
    );
  }

  Widget _preview(AppLocalizations t) {
    final s = _c.session!;
    final cur = s.current;
    final Widget img = _c.webImport
        // website photo: one framed passport/visa picture (no before/after)
        ? ClipRRect(
            borderRadius: BorderRadius.circular(Radii.md),
            child: ColoredBox(
              color: Theme.of(context).colorScheme.ds.cardHighest,
              child: SizedBox(
                  height: 300,
                  width: double.infinity,
                  child: Image.memory(cur.bytes,
                      key: const Key('psWebImage'),
                      fit: BoxFit.contain,
                      gaplessPlayback: true)),
            ),
          )
        : s.edited
        ? PhotoCompare(
            original: _image(_c.shownBytes(0)),
            adjusted: _c.free
                ? Stack(fit: StackFit.expand, children: [
                    _image(cur.bytes),
                    const IgnorePointer(child: _Watermark()),
                  ])
                : _image(cur.bytes),
            height: 300,
          )
        : ClipRRect(
            borderRadius: BorderRadius.circular(Radii.md),
            child: SizedBox(
                height: 300, width: double.infinity, child: _image(_c.shownBytes(s.index))),
          );
    final fl = _c.currentFaceLock;
    final canReport = s.current.aiEdited && _c.jobForCurrent() != null;
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      // aileft: a small "AI edited" mark on every AI result (also burnt
      // into the exported file — see PhotoStudioController.aiMarkFor)
      _c.aiMarkFor(cur)
          ? Stack(children: [
              img,
              PositionedDirectional(
                top: Gap.sm,
                start: Gap.sm,
                child: IgnorePointer(
                  child: Container(
                    key: const Key('psAiEditedMark'),
                    padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: 2),
                    decoration: BoxDecoration(
                        color: Colors.black.withValues(alpha: 0.7),
                        borderRadius: BorderRadius.circular(Radii.pill)),
                    child: Text(t.aileftAiEdited,
                        style: AType.labelSmall.copyWith(color: Colors.white)),
                  ),
                ),
              ),
            ])
          : img,
      const SizedBox(height: Gap.sm),
      // d1-photo v2: FACE LOCK badge — only when the check really ran
      if (fl != null && fl.locked) ...[
        Align(
          alignment: AlignmentDirectional.centerStart,
          child: Container(
            key: const Key('psFaceLock'),
            child: _pill(
                Icons.lock_person_rounded,
                fl.restored > 0
                    ? t.d1psFaceLockRestored
                    : (fl.score == null
                        ? t.d1psFaceLock
                        : t.d1psFaceLockScore('${fmtInt(context, (fl.score! * 100).round())}%')),
                AssistoTokens.of(context).success),
          ),
        ),
        const SizedBox(height: Gap.xs),
      ],
      if (canReport)
        Align(
          alignment: AlignmentDirectional.centerStart,
          child: TextButton.icon(
            key: const Key('psReportAi'),
            onPressed: _c.busy ? null : () => _reportSheet(t),
            icon: const Icon(Icons.flag_rounded, size: 18),
            label: Text(t.d1psReportAi),
          ),
        ),
      if (!_c.webImport)
      Wrap(
          spacing: Gap.sm,
          runSpacing: Gap.xs,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            _pill(Icons.verified_rounded, t.psOriginalKept, AssistoTokens.of(context).success),
            TextButton.icon(
              onPressed: () => _c.pick(camera: false),
              icon: const Icon(Icons.swap_horiz_rounded, size: 18),
              label: Text(t.psChangePhoto),
            ),
          ]),
      if (_c.free) ...[
        _infoLine(Icons.lock_outline_rounded, t.psPreviewNote),
        if (_c.secureActive)
          _infoLine(Icons.no_photography_rounded, t.psSecureOn),
      ],
    ]);
  }

  // w1-webphoto: what this website photo is, and how to edit instead.
  Widget _webCard(AppLocalizations t) {
    final scheme = Theme.of(context).colorScheme;
    return _card(
        icon: Icons.badge_rounded,
        title: t.psWebTitle,
        children: [
          if (_c.webLabel.isNotEmpty) ...[
            Text(_c.webLabel,
                key: const Key('psWebLabel'),
                style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w600)),
            const SizedBox(height: Gap.xs),
          ],
          Text(t.psWebBody,
              style: AType.bodyMedium.copyWith(color: scheme.ds.muted, height: 1.4)),
          const SizedBox(height: Gap.md),
          OutlinedButton.icon(
            key: const Key('psWebPickOriginal'),
            onPressed: () => _c.pick(camera: false),
            icon: const Icon(Icons.photo_library_rounded),
            label: Text(t.psWebPickOriginal),
          ),
        ]);
  }

  Widget _infoLine(IconData icon, String text) {
    final scheme = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.only(top: Gap.xs),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(icon, size: 16, color: scheme.ds.muted),
        const SizedBox(width: Gap.sm),
        Expanded(
            child: Text(text,
                style: AType.bodySmall.copyWith(color: scheme.ds.muted,
                    height: 1.35))),
      ]),
    );
  }

  // ------------------------------------------------------------------ cards
  Widget _card(
      {required IconData icon,
      required String title,
      required List<Widget> children}) {
    final scheme = Theme.of(context).colorScheme;
    // design2: every studio section is an alive DS card with a tinted icon bubble
    return DsCard(
        padding: const EdgeInsets.all(Gap.lg),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Container(
              width: 40,
              height: 40,
              decoration: BoxDecoration(
                color: scheme.ds.primarySoft,
                borderRadius: BorderRadius.circular(DsRadius.card),
              ),
              child: Icon(icon, color: scheme.ds.primaryInk),
            ),
            const SizedBox(width: Gap.md),
            Expanded(
                child: Text(title,
                    style: AType.titleMedium.copyWith(fontWeight: FontWeight.w800))),
          ]),
          const SizedBox(height: Gap.md),
          ...children,
        ]),
    );
  }

  Widget _enhanceCard(AppLocalizations t) {
    final scheme = Theme.of(context).colorScheme;
    final av = _c.enhance;
    return _card(
        icon: Icons.auto_fix_high_rounded,
        title: t.psEnhanceTitle,
        children: [
          // design-14-37: strength + the Enhance button first (they were
          // below the fold), the explanation right under the button
          Text(t.psStrength,
              style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w600)),
          const SizedBox(height: Gap.xs),
          SizedBox(
            width: double.infinity,
            child: SegmentedButton<EditStrength>(
              showSelectedIcon: false,
              segments: [
                ButtonSegment(
                    value: EditStrength.light, label: Text(t.psStrengthLight)),
                ButtonSegment(
                    value: EditStrength.natural,
                    label: Text(t.psStrengthNatural)),
                ButtonSegment(
                    value: EditStrength.strong,
                    label: Text(t.psStrengthStrong)),
              ],
              selected: {_c.strength},
              onSelectionChanged: (v) => _c.setStrength(v.first),
            ),
          ),
          if (_c.aiEligible && av.ai != AiState.notOffered) ...[
            const SizedBox(height: Gap.sm),
            _aiRow(t, av),
          ],
          const SizedBox(height: Gap.md),
          SizedBox(
            width: double.infinity,
            child: FilledButton.icon(
              key: const Key('psEnhance'),
              onPressed: _c.busy ? null : _c.runEnhance,
              icon: const Icon(Icons.auto_awesome_rounded),
              label: Text(t.psEnhanceButton),
            ),
          ),
          const SizedBox(height: Gap.sm),
          Text(t.psEnhanceBody,
              style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
          _infoLine(Icons.face_retouching_natural_rounded, t.psEnhanceHow),
          if (_c.lastReport.aiUsed && _c.session?.edited == true) ...[
            const SizedBox(height: Gap.sm),
            _pill(Icons.verified_user_rounded, t.psAiUsed, AssistoTokens.of(context).success),
          ],
          if (_c.lastReport.aiRejected && _c.session?.edited == true)
            _infoLine(Icons.info_outline_rounded, t.psAiFellBack),
          if (_c.free) ...[
            const SizedBox(height: Gap.sm),
            _costLine(t, _c.config.quote(PsFeature.enhanceHd)),
          ],
        ]);
  }

  /// p2-photo: AI restore & upscale switch with its honest download state.
  Widget _aiRow(AppLocalizations t, EnhanceAvailability av) {
    final scheme = Theme.of(context).colorScheme;
    final tenths = (av.aiBytes / (1024 * 1024) * 10).round();
    final size = '${fmtInt(context, tenths ~/ 10)}.${fmtInt(context, tenths % 10)} MB';
    final String sub;
    switch (av.ai) {
      case AiState.needsDownload:
        sub = t.psAiSubtitleDownload(size);
      case AiState.downloading:
        sub = t.psAiDownloading('${fmtInt(context, (av.progress * 100).round())}%');
      case AiState.failed:
        sub = t.psAiDownloadFailed;
      case AiState.ready:
      case AiState.notOffered:
        sub = t.psAiReady;
    }
    // d1-photo: what the AI step will really do for THIS photo
    final plan = _c.aiPlan;
    final planLine = plan == null
        ? null
        : t.d1psAiCopy(fmtInt(context, plan.targetLong),
            t.d1psAbout(_dur(t, plan.tileCount * _msPerTile)));
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      SwitchListTile(
        key: const Key('psAiSwitch'),
        contentPadding: EdgeInsets.zero,
        secondary: Icon(Icons.auto_fix_high_rounded, color: scheme.primary),
        title: Text(t.psAiTitle, style: AType.titleMedium.copyWith(fontWeight: FontWeight.w600)),
        subtitle: Text(planLine == null ? sub : '$sub\n$planLine',
            style: AType.bodyMedium.copyWith(color: scheme.ds.muted, height: 1.3)),
        value: _c.aiOn,
        onChanged: (_c.busy || av.ai == AiState.downloading) ? null : _c.setAi,
      ),
      if (av.ai == AiState.downloading)
        LinearProgressIndicator(key: const Key('psAiProgress'), value: av.progress),
      if (av.ai == AiState.failed && _c.aiOn)
        Align(
          alignment: AlignmentDirectional.centerStart,
          child: TextButton.icon(
            key: const Key('psAiRetry'),
            onPressed: _c.busy ? null : _c.prepareEnhance,
            icon: const Icon(Icons.refresh_rounded, size: 18),
            label: Text(t.retry),
          ),
        ),
    ]);
  }

  int get _msPerTile {
    final e = _c.deps.engine;
    return e is StudioEnhanceEngine ? e.perf.msPerTile : AiPlan.defaultMsPerTile;
  }

  /// p2-photo d): owner-only note when no cloud image-AI key is connected.
  // geminioff: no button here on purpose — nothing to press until it ships
  Widget _aiEditSoonCard(AppLocalizations t) => Container(
        key: const Key('psAiEditSoon'),
        child: Semantics(
          container: true,
          label: '${t.psAiEditSoonTitle}. ${t.psAiEditSoonBody}',
          excludeSemantics: true,
          child: _statusBox(Icons.auto_awesome_rounded,
              '${t.psAiEditSoonTitle}\n${t.psAiEditSoonBody}',
              Theme.of(context).colorScheme.primary),
        ),
      );

  Widget _ownerKeyNote(AppLocalizations t) => Container(
        key: const Key('psOwnerKeyNote'),
        child: _statusBox(Icons.key_rounded, t.psOwnerAddKey,
            Theme.of(context).colorScheme.ds.muted),
      );

  Widget _statusBox(IconData icon, String text, Color color) => Container(
        width: double.infinity,
        padding: const EdgeInsets.all(Gap.md),
        decoration: BoxDecoration(
          color: color.withValues(alpha: 0.10),
          borderRadius: BorderRadius.circular(Radii.md),
        ),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Icon(icon, size: 20, color: color),
          const SizedBox(width: Gap.sm),
          Expanded(child: Text(text, style: AType.bodyMedium.copyWith(height: 1.35))),
        ]),
      );

  Widget _costLine(AppLocalizations t, FeatureQuote q) {
    final scheme = Theme.of(context).colorScheme;
    final parts = <String>[];
    if (q.free) parts.add(t.psCostIncluded);
    final a = q.ads;
    if (a != null) {
      parts.add(t.qa1PsCostAds(a.ads, fmtInt(context, a.ads)) + // qa1: plural
          (a.trial ? ' · ${t.psFreeTrial}' : ''));
    }
    final c = q.credits;
    if (c != null) {
      parts.add(c.via == 'pool'
          ? t.psCostPool(fmtInt(context, c.credits))
          : t.psCostCredits(fmtInt(context, c.credits)));
    }
    if (parts.isEmpty) return const SizedBox.shrink();
    return Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Icon(Icons.toll_rounded, size: 16, color: scheme.ds.muted),
      const SizedBox(width: Gap.sm),
      Expanded(
          child: Text(parts.join('  ·  '),
              style:
                  AType.bodySmall.copyWith(color: scheme.ds.muted))),
    ]);
  }

  String _optLabel(AppLocalizations t, String id) => switch (id) {
        'bg_change' => t.psOptBgChange,
        'bg_remove' => t.psOptBgRemove,
        'bg_blur' => t.psOptBgBlur,
        'sky_replace' => t.psOptSky,
        'remove_objects' => t.psOptRemoveObjects,
        'lighting' => t.psOptLighting,
        'passport_bd' => t.psOptPassport,
        'visa_bd' => t.psOptVisa,
        'product_photo' => t.psOptProduct,
        'document_cleanup' => t.psOptDocument,
        'crop_straighten' => t.psOptCrop,
        'beauty_retouch' => t.psOptBeauty,
        _ => id,
      };

  String _beautyLabel(AppLocalizations t, String id) => switch (id) {
        'skin_smooth' => t.psBeautySkinSmooth,
        'blemish_remove' => t.psBeautyBlemish,
        'under_eye' => t.psBeautyUnderEye,
        'even_tone' => t.psBeautyEvenTone,
        'glow' => t.psBeautyGlow,
        'teeth_whiten' => t.psBeautyTeeth,
        'eye_brighten' => t.psBeautyEyes,
        'hair_tidy' => t.psBeautyHair,
        'light_makeup' => t.psBeautyMakeup,
        _ => id,
      };

  Widget _promptCard(AppLocalizations t) {
    final scheme = Theme.of(context).colorScheme;
    final hasPhoto = _c.session != null;
    final feature = hasPhoto ? PsFeature.promptEdit : PsFeature.generate;
    final q = _c.config.quote(feature);
    return _card(
        icon: Icons.edit_note_rounded,
        title: t.psPromptTitle,
        children: [
          if (!hasPhoto)
            Padding(
              padding: const EdgeInsets.only(bottom: Gap.sm),
              child: Text(t.psGenerateNoPhoto,
                  style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
            ),
          if (hasPhoto) ...[
            Text(t.psChatHint,
                style: AType.bodySmall.copyWith(color: scheme.ds.muted)),
            const SizedBox(height: Gap.xs),
            for (var i = 0; i < _turns.length; i++)
              Align(
                alignment: Alignment.centerRight,
                child: Container(
                  key: Key('psTurn_$i'),
                  margin: const EdgeInsets.only(bottom: Gap.xs),
                  padding: const EdgeInsets.symmetric(horizontal: Gap.md, vertical: Gap.sm),
                  decoration: BoxDecoration(
                      color: scheme.ds.primarySoft,
                      borderRadius: BorderRadius.circular(Radii.md)),
                  child: Row(mainAxisSize: MainAxisSize.min, children: [
                    Icon(Icons.check_circle_rounded, size: 16, color: scheme.ds.primaryInk),
                    const SizedBox(width: Gap.xs),
                    Flexible(
                        child: Text(_turns[i],
                            style: AType.bodyMedium.copyWith(color: scheme.ds.primaryInk))),
                  ]),
                ),
              ),
          ],
          TextField(
            key: const Key('psPrompt'),
            controller: _prompt,
            minLines: 1,
            maxLines: 4,
            maxLength: 500,
            textInputAction: TextInputAction.newline,
            decoration: InputDecoration(
              hintText: t.psPromptHint,
              border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(Radii.md)),
              counterText: '',
              suffixIcon: VoiceMicButton(voice: _voice, input: _prompt),
            ),
          ),
          if (hasPhoto) ...[
            const SizedBox(height: Gap.md),
            Text(t.psReadyOptions,
                style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w600)),
            const SizedBox(height: Gap.sm),
            Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
              for (final id in PsOptions.ready)
                if (!(id == 'beauty_retouch' && _c.childInPhoto))
                  FilterChip(
                    key: Key('psOpt_$id'),
                    label: Text(_optLabel(t, id)),
                    selected: _c.options.contains(id),
                    onSelected: (_) => _c.toggleOption(id),
                  ),
            ]),
            if (_c.options.contains('beauty_retouch')) ...[
              const SizedBox(height: Gap.md),
              Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
                for (final b in PsOptions.beautyAllowed)
                  FilterChip(
                    label: Text(_beautyLabel(t, b)),
                    selected: _c.beauty.contains(b),
                    onSelected: (_) => _c.toggleBeauty(b),
                  ),
              ]),
              const SizedBox(height: Gap.sm),
              _infoLine(Icons.face_retouching_natural_rounded, t.psBeautyRule),
            ],
            const SizedBox(height: Gap.sm),
            _switch(t.psHasPeople, _c.hasPeople, _c.setHasPeople,
                const Key('psHasPeople')),
            _switch(t.psOthers, _c.othersInPhoto, _c.setOthers,
                const Key('psOthers')),
            if (_c.othersInPhoto)
              _switch(t.d1psConsent, _c.consentOthers, _c.setConsent,
                  const Key('psConsent')),
            _switch(
                t.psChild, _c.childInPhoto, _c.setChild, const Key('psChild')),
            if (_c.othersInPhoto)
              _statusBox(Icons.handshake_rounded, t.psConsent, scheme.primary),
            if (_c.childInPhoto) ...[
              const SizedBox(height: Gap.sm),
              _statusBox(Icons.child_care_rounded, t.psChildCaution,
                  Brand.warnInk(context)),
            ],
          ],
          const SizedBox(height: Gap.md),
          _costLine(t, q),
          if (_c.free && _c.config.trialsLeft != null) ...[
            const SizedBox(height: Gap.xs),
            Text(t.psTrialsLeft(fmtInt(context, _c.config.trialsLeft!)),
                style:
                    AType.bodySmall.copyWith(color: scheme.ds.muted)),
          ],
          const SizedBox(height: Gap.md),
          SizedBox(
            width: double.infinity,
            child: FilledButton.tonalIcon(
              key: const Key('psRunPrompt'),
              onPressed: _c.busy
                  ? null
                  : () async {
                      // aifinal PART 7a: chat-style turns on the last result
                      final said = _prompt.text.trim();
                      final opts = _c.options.map((o) => _optLabel(t, o)).join(', ');
                      final before = _c.session?.versions.length ?? 0;
                      await _c.runPrompt(
                          _prompt.text,
                          SheetGateUi(context,
                              forRun: true,
                              onPremium: _c.free ? _openPlans : null));
                      if (!mounted) return;
                      if ((_c.session?.versions.length ?? 0) > before) {
                        setState(() {
                          _turns.add(said.isNotEmpty ? said : opts);
                          _prompt.clear();
                        });
                      }
                    },
              icon: const Icon(Icons.auto_awesome_rounded),
              label: Text(hasPhoto ? t.psRunEdit : t.psRunGenerate),
            ),
          ),
        ]);
  }

  Widget _switch(String label, bool value, ValueChanged<bool> on, Key key) =>
      SwitchListTile(
        key: key,
        contentPadding: EdgeInsets.zero,
        dense: true,
        title: Text(label),
        value: value,
        onChanged: on,
      );

  Widget _refusalCard(AppLocalizations t) {
    final r = _c.refusal!;
    return Container(
      key: const Key('psRefusal'),
      padding: const EdgeInsets.all(Gap.lg),
      decoration: BoxDecoration(
        color: Theme.of(context).colorScheme.error.withValues(alpha: 0.10),
        borderRadius: BorderRadius.circular(Radii.lg),
        border: Border.all(color: Theme.of(context).colorScheme.error.withValues(alpha: 0.45)),
      ),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(Icons.shield_rounded, color: Theme.of(context).colorScheme.error),
        const SizedBox(width: Gap.md),
        Expanded(
          child:
              Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(t.psRefusedTitle,
                style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w800)),
            const SizedBox(height: Gap.xs),
            Text(r.message.isNotEmpty ? r.message : t.psSafetyNote,
                style: AType.bodyMedium.copyWith(height: 1.35)),
          ]),
        ),
      ]),
    );
  }

  Widget _exportCard(AppLocalizations t) {
    final enabled = _c.canExport && !_c.busy;
    Widget tile(ExportKind k, IconData icon, String label) => _ExportTile(
          key: Key('psExport_${k.wire}'),
          icon: icon,
          label: label,
          enabled: enabled,
          available: _c.deps.sink.available(k),
          onTap: () => _c.export(
              k, SheetGateUi(context, onPremium: _c.free ? _openPlans : null)),
        );
    return _card(
        icon: Icons.ios_share_rounded,
        title: t.psExportTitle,
        children: [
          LayoutBuilder(builder: (context, c) {
            final cols = c.maxWidth >= 420 ? 5 : 3;
            final w = (c.maxWidth - Gap.sm * (cols - 1)) / cols;
            return Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
              // photobar: only exits this build really has (Wallpaper /
              // Copy were dead buttons: "not in this version")
              for (final e in [
                (ExportKind.save, Icons.download_rounded, t.psSave),
                (ExportKind.share, Icons.share_rounded, t.psShare),
                (ExportKind.wallpaper, Icons.wallpaper_rounded, t.psWallpaper),
                (ExportKind.copy, Icons.copy_rounded, t.psCopy),
                (ExportKind.openIn, Icons.open_in_new_rounded, t.psOpenIn),
              ])
                if (_c.deps.sink.available(e.$1))
                  SizedBox(width: w, child: tile(e.$1, e.$2, e.$3)),
              // aileft: in-app exits (same gate + full quality as Share)
              SizedBox(
                  width: w,
                  child: _ExportTile(
                      key: const Key('psExport_circle'),
                      icon: Icons.forum_rounded,
                      label: t.aileftSendCircle,
                      enabled: enabled,
                      available: true,
                      onTap: () => psSendToCircle(context, _c,
                          SheetGateUi(context, onPremium: _c.free ? _openPlans : null)))),
              if (_hasCatalog)
                SizedBox(
                    width: w,
                    child: _ExportTile(
                        key: const Key('psExport_catalog'),
                        icon: Icons.storefront_rounded,
                        label: t.aileftAddCatalog,
                        enabled: enabled,
                        available: true,
                        onTap: () => psAddToCatalog(context, _c,
                            SheetGateUi(context, onPremium: _c.free ? _openPlans : null)))),
            ]);
          }),
          if (_c.currentId case final id?)
            _infoLine(
                Icons.description_rounded,
                _c.session?.current.feature == 'id_sheet'
                    ? t.psbIdFileSheet(fmtInt(context, id.dpi))
                    : id.jpg
                        ? t.psbIdFileJpg(fmtInt(context, id.pxW), fmtInt(context, id.pxH),
                            fmtInt(context, id.maxKb))
                        : t.psbIdFilePng(fmtInt(context, id.pxW), fmtInt(context, id.pxH),
                            fmtInt(context, id.dpi))),
          if (_c.deps.sink.available(ExportKind.save))
            _infoLine(Icons.photo_library_outlined, t.psbSaveWhere),
          if (_c.free) ...[
            const SizedBox(height: Gap.sm),
            _costLine(t, _c.config.quote(PsFeature.enhanceHd)),
            _infoLine(Icons.branding_watermark_rounded,
                _c.currentId != null ? t.psbIdNoMark : t.psCornerNote),
          ],
        ]);
  }

  // ------------------------------------------------------------------ photobar
  Future<void> _openCrop() async {
    final step = await Navigator.of(context).push<GeoStep>(
        MaterialPageRoute(builder: (_) => PsCropScreen(bytes: _c.currentShown)));
    if (step != null && !step.isIdentity) await _c.applyEdit([step]);
  }

  Future<void> _openFilters() async {
    final step = await Navigator.of(context).push<FilterStep>(
        MaterialPageRoute(builder: (_) => PsFilterScreen(bytes: _c.currentShown)));
    if (step != null) await _c.applyEdit([step]);
  }

  Future<void> _openText({bool stickers = false}) async {
    final step = await Navigator.of(context).push<OverlayStep>(MaterialPageRoute(
        builder: (_) => PsTextScreen(bytes: _c.currentShown, stickers: stickers)));
    if (step != null && step.items.isNotEmpty) await _c.applyEdit([step]);
  }

  Widget _editCard(AppLocalizations t) {
    final scheme = Theme.of(context).colorScheme;
    final busy = _c.busy;
    Widget b(String key, IconData icon, String label, VoidCallback on) => OutlinedButton.icon(
          key: Key(key),
          onPressed: busy ? null : on,
          icon: Icon(icon, size: 20),
          label: Text(label),
        );
    return _card(icon: Icons.tune_rounded, title: t.psbEditTitle, children: [
      Text(t.psbEditBody, style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
      const SizedBox(height: Gap.md),
      Wrap(spacing: Gap.sm, runSpacing: Gap.sm, children: [
        b('psbOpenCrop', Icons.crop_rotate_rounded, t.psbCrop, _openCrop),
        b('psbOpenFilters', Icons.filter_vintage_rounded, t.psbFilters, _openFilters),
        b('psbOpenText', Icons.text_fields_rounded, t.psbText, _openText),
        b('psbOpenStickers', Icons.emoji_emotions_rounded, t.psbStickers,
            () => _openText(stickers: true)),
      ]),
    ]);
  }

  /// 1 = white, 2 = light blue, 0 = keep the background as it is.
  int _idBg = 1;

  String _idName(AppLocalizations t, String id) => switch (id) {
        'passport_bd' => t.psbIdPassport,
        'nid_bd' => t.aileftIdNid, // aileft
        'visa_bd' => t.psbIdVisaBd,
        'visa_india' => t.psbIdVisaIndia,
        'job_bd' => t.psbIdJob,
        'stamp_bd' => t.psbIdStamp,
        _ => id,
      };

  String _idLine(AppLocalizations t, PsIdPreset p) {
    final parts = <String>[
      if (p.printable) t.psbIdMm(fmtInt(context, p.wMm!.round()), fmtInt(context, p.hMm!.round())),
      t.psbIdPx(fmtInt(context, p.pxW), fmtInt(context, p.pxH)),
      if (p.jpg && p.maxKb > 0) t.psbIdKb(fmtInt(context, p.maxKb)),
      switch (p.verified) {
        'official_mission' => t.psbIdSrcMission,
        'official_portal' => t.psbIdSrcPortal,
        _ => t.psbIdSrcCommon,
      },
    ];
    return parts.join(' · ');
  }

  Future<void> _openId(PsIdPreset p) async {
    final t = AppLocalizations.of(context);
    FaceBox? face;
    try {
      if (_c.deps.faces.available) {
        final f = await _c.deps.faces.detect(_c.currentShown);
        if (f.length == 1) face = f.first;
      }
    } catch (_) {} // best-effort: no face found = the framer starts centred
    if (!mounted) return;
    final step = await Navigator.of(context).push<GeoStep>(MaterialPageRoute(
        builder: (_) => PsCropScreen(
            bytes: _c.currentShown,
            fixedAspect: p.aspect,
            title: _idName(t, p.id),
            face: face,
            idHint: t.psbIdHint)));
    if (step == null) return;
    await _c.makeIdPhoto(p, step,
        background: _c.tools.bgBlur && _idBg != 0 ? (_idBg == 2 ? PsBg.blue : PsBg.white) : null);
  }

  Widget _idCard(AppLocalizations t) {
    final scheme = Theme.of(context).colorScheme;
    final cur = _c.currentId;
    final sheetDone = _c.session?.current.feature == 'id_sheet';
    return _card(icon: Icons.badge_rounded, title: t.psbIdTitle, children: [
      Text(t.psbIdBody, style: AType.bodyMedium.copyWith(color: scheme.ds.muted)),
      const SizedBox(height: Gap.md),
      if (_c.tools.bgBlur) ...[
        Text(t.psbIdBgLabel, style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w600)),
        const SizedBox(height: Gap.xs),
        SizedBox(
          width: double.infinity,
          child: SegmentedButton<int>(
            key: const Key('psbIdBg'),
            showSelectedIcon: false,
            segments: [
              ButtonSegment(value: 1, label: Text(t.psbIdBgWhite)),
              ButtonSegment(value: 2, label: Text(t.psbIdBgBlue)),
              ButtonSegment(value: 0, label: Text(t.psbIdBgKeep)),
            ],
            selected: {_idBg},
            onSelectionChanged: (v) => setState(() => _idBg = v.first),
          ),
        ),
      ] else
        _infoLine(Icons.wb_sunny_outlined, t.psbIdNoMask),
      const SizedBox(height: Gap.sm),
      for (final p in _c.idPresets)
        ListTile(
          key: Key('psbId_${p.id}'),
          contentPadding: EdgeInsets.zero,
          minTileHeight: 56,
          leading: Icon(p.jpg && !p.printable ? Icons.upload_file_rounded : Icons.portrait_rounded,
              color: scheme.primary),
          title: Text(_idName(t, p.id), style: AType.titleMedium.copyWith(fontWeight: FontWeight.w600)),
          subtitle: Text(_idLine(t, p)),
          trailing: const Icon(Icons.chevron_right_rounded),
          onTap: _c.busy ? null : () => _openId(p),
        ),
      if (cur != null && cur.printable && !sheetDone) ...[
        const SizedBox(height: Gap.sm),
        SizedBox(
          width: double.infinity,
          child: FilledButton.tonalIcon(
            key: const Key('psbIdSheet'),
            onPressed: _c.busy
                ? null
                : () => _c.applyEdit([const SheetStep()], id: cur, feature: 'id_sheet'),
            icon: const Icon(Icons.grid_view_rounded),
            label: Text(t.psbIdSheet(
                fmtInt(context, const SheetStep().copies(cur.pxW, cur.pxH)))),
          ),
        ),
      ],
      _infoLine(Icons.info_outline_rounded, t.psbIdEpassport),
      _infoLine(Icons.badge_outlined, t.aileftIdNidNote), // aileft
      _infoLine(Icons.fact_check_outlined, t.psbIdCheck),
    ]);
  }

  Widget _footNotes(AppLocalizations t) => Column(children: [
        _infoLine(Icons.shield_moon_rounded, t.psSafetyNote),
        _infoLine(Icons.info_outline_rounded, t.psAiMetaNote),
      ]);

  Future<void> _history() async {
    final t = AppLocalizations.of(context);
    final s = _c.session;
    if (s == null) return;
    await showAppSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (ctx) => SafeArea(
        child: ListView(shrinkWrap: true, children: [
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: Gap.lg),
            child: Text(t.psHistory,
                style:
                    AType.titleMedium.copyWith(fontWeight: FontWeight.w800)),
          ),
          for (var i = 0; i < s.versions.length; i++)
            ListTile(
              leading: ClipRRect(
                borderRadius: BorderRadius.circular(Radii.xs),
                child: SizedBox(
                    width: 44,
                    height: 44,
                    child: Image(
                        image: _provider(_c.shownBytes(i), 96), fit: BoxFit.cover)),
              ),
              title: Text(i == 0
                  ? t.psVersionOriginal
                  : t.psVersionEdit(fmtInt(context, i))),
              trailing: i == s.index
                  ? Icon(Icons.check_circle_rounded, color: AssistoTokens.of(context).success)
                  : null,
              onTap: () {
                _c.selectVersion(i);
                Navigator.of(ctx).pop();
              },
            ),
        ]),
      ),
    );
  }
}

class _ExportTile extends StatelessWidget {
  const _ExportTile(
      {super.key,
      required this.icon,
      required this.label,
      required this.enabled,
      required this.available,
      required this.onTap});
  final IconData icon;
  final String label;
  final bool enabled;
  final bool available;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final on = enabled;
    return Material(
      color: scheme.ds.cardHighest.withValues(alpha: on ? 1 : 0.5),
      borderRadius: BorderRadius.circular(Radii.md),
      child: InkWell(
        borderRadius: BorderRadius.circular(Radii.md),
        onTap: on ? onTap : null,
        child: Padding(
          padding:
              const EdgeInsets.symmetric(vertical: Gap.md, horizontal: Gap.xs),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Icon(icon,
                color: on
                    ? (available ? scheme.primary : scheme.ds.muted)
                    : scheme.ds.muted),
            const SizedBox(height: Gap.xs),
            Text(label,
                textAlign: TextAlign.center,
                maxLines: 2,
                style: AType.bodySmall.copyWith(color: on ? scheme.ds.text : scheme.ds.muted)),
          ]),
        ),
      ),
    );
  }
}

/// Visible diagonal watermark over the FREE preview (pixels-level the preview
/// is also reduced-size; full quality only through the export gate).
class _Watermark extends StatelessWidget {
  const _Watermark();
  @override
  Widget build(BuildContext context) => ClipRRect(
        borderRadius: BorderRadius.circular(Radii.md),
        child: CustomPaint(
            painter: _WatermarkPainter(DefaultTextStyle.of(context).style.fontFamily)),
      );
}

class _WatermarkPainter extends CustomPainter {
  _WatermarkPainter(this.fontFamily);
  final String? fontFamily;
  @override
  void paint(Canvas canvas, Size size) {
    final tp = TextPainter(
      text: TextSpan(
          text: 'Assisto preview',
          style: AType.titleMedium.copyWith(fontFamily: fontFamily,
              color: const Color(0x66FFFFFF),
              fontWeight: FontWeight.w700,
              shadows: const [Shadow(blurRadius: 2, color: Color(0x55000000))])),
      textDirection: TextDirection.ltr,
    )..layout();
    canvas.save();
    canvas.translate(size.width / 2, size.height / 2);
    canvas.rotate(-math.pi / 7);
    final stepX = tp.width + 36, stepY = tp.height + 44;
    final r = math.max(size.width, size.height);
    for (var y = -r; y < r; y += stepY) {
      for (var x = -r; x < r; x += stepX) {
        tp.paint(canvas,
            Offset(x + ((y / stepY).round().isEven ? 0 : stepX / 2), y));
      }
    }
    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

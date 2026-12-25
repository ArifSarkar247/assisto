import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../l10n/app_localizations.dart';
import '../services/startup_guard.dart';
import '../theme.dart' show Brand;

/// design-1-6-55 (row 55): what the app shows while the saved sign-in is read
/// (main.dart `_Root`, `app.loading`). It continues the native splash (the
/// same brand blue and the same white logo), so opening
/// Assisto is one calm screen instead of splash → blank page with a spinner →
/// first screen.
///
/// Crash recovery made visible: when the previous start never reached the
/// home screen, [StartupGuard] opens this start in SAFE MODE (optional native
/// set-up is skipped). The user now sees one honest line about it instead of
/// a slower start with no explanation.
///
/// Launch path: no network, no plugin call, one indeterminate bar, and one
/// SMALL logo (assets/branding/splash_logo_small.png, 384 px, 8 KB — the
/// 1152 px splash logo cost a full decode on every warm start; startspeed
/// 2 GB warm_offline +58 ms) — never slower than the old spinner.
class AppLoadingScreen extends StatefulWidget {
  const AppLoadingScreen({
    super.key,
    this.safeMode,
    this.barAfter = const Duration(milliseconds: 700),
  });

  /// null = ask [StartupGuard] (the app); true/false = fixed (gallery/tests).
  final bool? safeMode;

  /// The progress bar shows only when opening takes longer than this
  /// (Duration.zero = at once; the gallery).
  final Duration barAfter;

  @override
  State<AppLoadingScreen> createState() => _AppLoadingScreenState();
}

class _AppLoadingScreenState extends State<AppLoadingScreen> {
  late bool _safe = widget.safeMode ?? false;
  late bool _bar = widget.barAfter == Duration.zero;
  Timer? _barTimer;

  /// perf (startspeed 2 GB, cold): the FIRST frame is the flat colour only —
  /// the same as main's old first frame cost (no font load, no text, no image
  /// decode before the first picture). Logo + name follow on the next frame
  /// (the logo was never in the first frame anyway: images decode async).
  /// When start-up finishes before that, the next screen replaces this one
  /// and the fonts load there, exactly as on main.
  bool _content = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) setState(() => _content = true);
    });
    if (!_bar) {
      _barTimer = Timer(widget.barAfter, () {
        if (mounted) setState(() => _bar = true);
      });
    }
    if (widget.safeMode == null) {
      StartupGuard.isSafeMode().then((v) {
        if (mounted && v != _safe) setState(() => _safe = v);
      }, onError: (_) {});
    }
  }

  @override
  void dispose() {
    _barTimer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final tx = Theme.of(context).textTheme;
    return AnnotatedRegion<SystemUiOverlayStyle>(
      value: SystemUiOverlayStyle.light,
      child: Scaffold(
        key: const ValueKey('app_loading'),
        backgroundColor: Brand.splashMid,
        // perf (startspeed 2 GB): ONE flat colour — the Android 12+ native
        // splash is flat too. A full-screen gradient made this first frame
        // ~230 ms slower to draw on a 2 GB phone (dart_main -> first_frame
        // 510 vs 280 ms on main), i.e. a slower start.
        body: ColoredBox(
          color: Brand.splashMid,
          child: SizedBox.expand(
            child: !_content
                ? const SizedBox.shrink()
                : SafeArea(
                    child: Column(
                      children: [
                        const Spacer(flex: 5),
                        Semantics(
                          label: 'Assisto',
                          image: true,
                          child: Image.asset(
                            'assets/branding/splash_logo_small.png',
                            width: 112,
                            height: 112,
                            excludeFromSemantics: true,
                          ),
                        ),
                        const SizedBox(height: 20),
                        Text(
                          'Assisto',
                          style: tx.headlineMedium?.copyWith(
                            color: Colors.white,
                            fontWeight: FontWeight.w800,
                            letterSpacing: 0.4,
                          ),
                        ),
                        const SizedBox(height: 28),
                        // perf (startspeed 2 GB): the bar appears only if opening
                        // takes longer than [AppLoadingScreen.barAfter]; a normal
                        // start paints this screen once instead of re-drawing the
                        // full-screen gradient every frame for an animation. Own
                        // layer, no clip.
                        SizedBox(
                          width: 132,
                          height: 4,
                          child: _bar
                              ? Semantics(
                                  label: t.startOpeningLabel,
                                  child: const RepaintBoundary(
                                    child: LinearProgressIndicator(
                                      minHeight: 4,
                                      color: Colors.white,
                                      backgroundColor: Brand.splashTrack,
                                      borderRadius: BorderRadius.all(
                                        Radius.circular(4),
                                      ),
                                    ),
                                  ),
                                )
                              : Semantics(label: t.startOpeningLabel),
                        ),
                        const Spacer(flex: 6),
                        if (_safe)
                          Padding(
                            padding: const EdgeInsets.fromLTRB(24, 0, 24, 28),
                            child: Semantics(
                              liveRegion: true,
                              child: Container(
                                key: const ValueKey('app_loading_safe_note'),
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 16,
                                  vertical: 12,
                                ),
                                decoration: BoxDecoration(
                                  color: Brand.splashScrim,
                                  borderRadius: BorderRadius.circular(16),
                                ),
                                child: Row(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    const Icon(
                                      Icons.health_and_safety_rounded,
                                      color: Colors.white,
                                      size: 22,
                                    ),
                                    const SizedBox(width: 12),
                                    Expanded(
                                      child: Text(
                                        t.startSafeModeNote,
                                        style: tx.bodyMedium?.copyWith(
                                          color: Colors.white,
                                          height: 1.4,
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          ),
                      ],
                    ),
                  ),
          ),
        ),
      ),
    );
  }
}

import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n/app_localizations.dart';
import '../screens/plans_screen.dart';
import '../state.dart';
import '../theme.dart';
import '../widgets/home_hero.dart' show CompactAdFrame;
import 'ad_placements.dart';
import 'ad_rules.dart';
import 'admob_banner_bridge.dart';
import 'admob_platform.dart';
import 'ads_service.dart';
import 'hero_ad.dart';
import 'hero_binding.dart';
import '../safety/ad_block_context.dart' show AdBlockGate;

/// One loaded banner. [view] renders AdMob's own banner view.
abstract class BannerAdHandle {
  double get height;
  Widget view();
  void dispose();
}

abstract class BannerBridge {
  bool get linked;

  /// Load one anchored adaptive banner [width] dp wide. null on no fill /
  /// error / timeout (the slot then takes no space). Never throws.
  Future<BannerAdHandle?> load(String unitId,
      {required double width, required String placement});
}

class NoopBannerBridge implements BannerBridge {
  const NoopBannerBridge();
  @override
  bool get linked => false;
  @override
  Future<BannerAdHandle?> load(String unitId,
          {required double width, required String placement}) async =>
      null;
}

BannerBridge createBannerBridge() =>
    admobSupported() ? AdmobBannerBridge() : const NoopBannerBridge();

/// ONE adaptive anchored banner at the bottom of a normal feature screen
/// (banners-everywhere, owner 26 Oct; first version admob 25 Oct).
///
/// Use as `Scaffold.bottomNavigationBar` (or stack it ABOVE an existing
/// bottom bar in a `Column(mainAxisSize: min)`). Scaffold lays the body and
/// any FAB out above it, so it can never cover content, a button or an input.
///
/// Shows only when [AdPlacements.banner] allows [screen] (central allowlist
/// + token fence + server switch + Free user), while its route is the
/// visible one, the app is in the foreground and no keyboard is open.
/// Before / without a fill — and for Premium / Business — it takes NO space.
/// With a fill: an 8 dp gap, a row with the "Ad" label and a separate
/// "Remove ads" text link (own TalkBack label, 48 dp target, opens the
/// Premium plans), another 8 dp gap, then the banner. Caps: one banner per
/// route ([BannerPacer.claim]); refreshed no faster than every 60 s
/// ([AdConfig.bannerRefresh], floor [AdRules.minBannerRefresh]).
class AdBannerSlot extends StatefulWidget {
  const AdBannerSlot({
    super.key,
    required this.screen,
    this.enabled = true,
    this.bridge,
    this.loadConfig,
  });

  /// The page's ad screen key — must be in [AdPlacements.bannerScreens].
  final String screen;

  /// false hides the banner (and stops refreshing) without unmounting the
  /// slot, e.g. on a non-list tab of a tabbed screen.
  final bool enabled;

  /// Test seams.
  final BannerBridge? bridge;
  final Future<AdConfig> Function()? loadConfig;

  @visibleForTesting
  static BannerBridge? debugBridge;

  /// adcontrol: the native-card seam (the owner picked "native" here).
  @visibleForTesting
  static HeroAdBridge? debugNativeBridge;
  @visibleForTesting
  static Future<AdConfig> Function()? debugLoadConfig;

  /// Test / gallery seam for the page the "Remove ads" link opens.
  @visibleForTesting
  static WidgetBuilder? debugPlansBuilder;

  @override
  State<AdBannerSlot> createState() => _AdBannerSlotState();
}

class _AdBannerSlotState extends State<AdBannerSlot> {
  late final BannerBridge _bridge =
      widget.bridge ?? AdBannerSlot.debugBridge ?? createBannerBridge();
  BannerAdHandle? _ad;
  HeroAdHandle? _native; // adcontrol: owner picked type "native"
  Timer? _timer;
  Object? _route;
  bool _loading = false;
  bool _blocked = false; // refused once: never retried on this mount

  @override
  void initState() {
    super.initState();
    // lazy: nothing ad-related before the page's first frame
    WidgetsBinding.instance.addPostFrameCallback((_) => _tick());
  }

  @override
  void didUpdateWidget(AdBannerSlot old) {
    super.didUpdateWidget(old);
    if (widget.enabled && !old.enabled) {
      WidgetsBinding.instance.addPostFrameCallback((_) => _tick());
    }
  }

  @override
  void dispose() {
    _timer?.cancel();
    final r = _route;
    if (r != null) BannerPacer.release(r, this);
    _drop();
    super.dispose();
  }

  void _drop() {
    try {
      _ad?.dispose();
    } catch (_) {}
    try {
      _native?.dispose();
    } catch (_) {}
    _ad = null;
    _native = null;
  }

  Future<AdConfig> _config() async {
    final f = widget.loadConfig ?? AdBannerSlot.debugLoadConfig;
    if (f != null) return f();
    final app = context.read<AppState>();
    return AdsService.instance.configFor(app);
  }

  bool _loggedIn() {
    try {
      return context.read<AppState>().loggedIn;
    } catch (_) {
      // tests / gallery inject the config
      return widget.loadConfig != null || AdBannerSlot.debugLoadConfig != null;
    }
  }

  /// Visible route, app in the foreground, no keyboard, slot enabled.
  bool _showable() {
    if (!mounted || !widget.enabled) return false;
    try {
      final life = WidgetsBinding.instance.lifecycleState;
      if (life != null && life != AppLifecycleState.resumed) return false;
      if (MediaQuery.viewInsetsOf(context).bottom > 0) return false;
      return ModalRoute.of(context)?.isCurrent ?? true;
    } catch (_) {
      return false;
    }
  }

  /// [paced]: the timer itself already waited out the refresh gap.
  void _schedule(Duration d, {bool paced = false}) {
    _timer?.cancel();
    if (!mounted || _blocked) return;
    _timer = Timer(d, () => _tick(paced: paced));
  }

  /// Load (first time) or refresh (every >= 60 s). Never throws.
  Future<void> _tick({bool paced = false}) async {
    if (!mounted || _loading || _blocked || !widget.enabled) return;
    _loading = true;
    try {
      if (!_bridge.linked && !_nativeBridge.linked) {
        _blocked = true;
        return;
      }
      // re-read every tick: an upgrade to Premium removes the banner at
      // the next refresh at the latest (AdsService caches the config)
      final cfg = await _config();
      if (!mounted) return;
      // adcontrol: banner or native card — whatever the owner picked here
      final kind = AdPlacements.inline(widget.screen, cfg, loggedIn: _loggedIn());
      final linked = kind == AdKind.native ? _nativeBridge.linked : _bridge.linked;
      if (kind == null || !linked) {
        _blocked = true;
        if (_ad != null || _native != null) setState(_drop);
        return;
      }
      // one banner per route: a second slot on the same page stays empty
      final Object route = ModalRoute.of(context) ??
          context.findRootAncestorStateOfType<NavigatorState>() ??
          this;
      if (!BannerPacer.claim(route, this)) {
        assert(() {
          debugPrint('AdBannerSlot: a second banner on one screen was refused');
          return true;
        }());
        _blocked = true;
        return;
      }
      _route = route;
      final s = widget.screen.trim().toLowerCase();
      if (!_showable()) {
        _schedule(const Duration(seconds: 5));
        return;
      }
      if (!paced) {
        // e.g. the screen was re-opened: still keep its 60 s gap
        final wait = BannerPacer.wait(s, DateTime.now(), cfg.bannerRefresh);
        if (wait > Duration.zero) {
          _schedule(wait, paced: true);
          return;
        }
      }
      if (kind == AdKind.native) {
        await _loadNative(cfg, s);
        return;
      }
      final unit = cfg.unitFor(AdKind.banner, builtAppId: AdsService.builtAppId);
      if (unit == null) return;
      final width = MediaQuery.sizeOf(context).width;
      BannerPacer.markLoaded(s, DateTime.now());
      final ad = await _bridge
          .load(unit, width: width, placement: 'banner_$s')
          .timeout(const Duration(seconds: 12), onTimeout: () => null);
      if (!mounted) {
        try {
          ad?.dispose();
        } catch (_) {}
        return;
      }
      if (ad != null) {
        final old = _ad;
        setState(() => _ad = ad);
        // the old AdWidget leaves the tree in this frame: dispose after it
        if (old != null) {
          WidgetsBinding.instance.addPostFrameCallback((_) {
            try {
              old.dispose();
            } catch (_) {}
          });
        }
      }
      _schedule(
          cfg.bannerRefresh < AdRules.minBannerRefresh
              ? AdRules.minBannerRefresh
              : cfg.bannerRefresh,
          paced: true);
    } catch (_) {
      // an ad problem never reaches the page
    } finally {
      _loading = false;
    }
  }

  late final HeroAdBridge _nativeBridge = AdBannerSlot.debugNativeBridge ??
      createHeroAdBridge(placement: 'native_${widget.screen.trim().toLowerCase()}');

  /// adcontrol: one compact native card in the slot, refreshed like a banner.
  Future<void> _loadNative(AdConfig cfg, String s) async {
    final unit = cfg.unitFor(AdKind.native, builtAppId: AdsService.builtAppId);
    if (unit == null) return;
    BannerPacer.markLoaded(s, DateTime.now());
    final ad = await _nativeBridge
        .load(unit, startMuted: true)
        .timeout(const Duration(seconds: 12), onTimeout: () => null);
    if (!mounted) {
      try {
        ad?.dispose();
      } catch (_) {}
      return;
    }
    if (ad != null) {
      final old = _native;
      setState(() => _native = ad);
      if (old != null) {
        WidgetsBinding.instance.addPostFrameCallback((_) {
          try {
            old.dispose();
          } catch (_) {}
        });
      }
    }
    _schedule(
        cfg.bannerRefresh < AdRules.minBannerRefresh
            ? AdRules.minBannerRefresh
            : cfg.bannerRefresh,
        paced: true);
  }

  void _openPlans() {
    final b = AdBannerSlot.debugPlansBuilder ?? (_) => const PlansScreen();
    Navigator.of(context).push(MaterialPageRoute(builder: b));
  }

  // ads-guard: the whole slot (frame + "Remove ads") disappears at once on
  // a call / safety screen / plan change
  @override
  Widget build(BuildContext context) =>
      AdBlockGate(child: Builder(builder: _buildSlot));

  Widget _buildSlot(BuildContext context) {
    final ad = _ad;
    // never next to an open keyboard; hidden tab = no banner
    if (MediaQuery.viewInsetsOf(context).bottom > 0) {
      return const SizedBox.shrink();
    }
    final native = _native;
    if (native != null && widget.enabled) {
      return SafeArea(
        top: false,
        child: Material(
          color: Theme.of(context).colorScheme.surface,
          child: Padding(
            key: const ValueKey('ad-native-slot'),
            padding: const EdgeInsets.fromLTRB(Gap.sm, Gap.sm, Gap.sm, Gap.sm),
            child: CompactAdFrame(onRemoveAds: _openPlans, child: native.view()),
          ),
        ),
      );
    }
    if (ad == null || !widget.enabled) {
      // lifebar: no banner (Premium / no fill) must still keep the system
      // nav bar's space — a Scaffold with a bottomNavigationBar strips that
      // inset from its body, so a 0-height slot let the last row sit under
      // the 3-button bar.
      return SizedBox(height: MediaQuery.paddingOf(context).bottom);
    }
    final t = AppLocalizations.of(context);
    final scheme = Theme.of(context).colorScheme;
    return SafeArea(
      top: false,
      child: Material(
        color: scheme.surface,
        child: Column(
          key: const ValueKey('ad-banner-slot'),
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // >= 8 dp from the page's content / FAB above
            Divider(height: Gap.sm, thickness: 1, color: scheme.outlineVariant),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: Gap.sm),
              child: Row(children: [
                Semantics(
                  label: t.h1HeroAdSemantics,
                  excludeSemantics: true,
                  child: Container(
                    padding:
                        const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: 2),
                    // design-1-batch-e: a neutral "Ad" tag in the DS text
                    // style (it was a fixed 12 px on the accent container)
                    decoration: BoxDecoration(
                      color: scheme.ds.cardHighest,
                      borderRadius: BorderRadius.circular(Radii.sm),
                      border: Border.all(color: scheme.ds.border),
                    ),
                    child: Text(t.h1AdLabel,
                        style: Theme.of(context).textTheme.labelMedium?.copyWith(
                            fontWeight: FontWeight.w700, color: scheme.ds.text)),
                  ),
                ),
                const SizedBox(width: Gap.sm),
                // the Remove-ads link is OUTSIDE the AdWidget, with its own
                // TalkBack label and a 48 dp target
                Expanded(
                  child: Align(
                    alignment: AlignmentDirectional.centerEnd,
                    child: Semantics(
                    button: true,
                    label: t.adBannerRemoveAdsHint,
                    excludeSemantics: true,
                    child: TextButton(
                      key: const ValueKey('ad-banner-remove'),
                      onPressed: _openPlans,
                      style: TextButton.styleFrom(
                        minimumSize: const Size(48, 48),
                        tapTargetSize: MaterialTapTargetSize.padded,
                        padding: const EdgeInsets.symmetric(horizontal: Gap.sm),
                        foregroundColor: scheme.ds.primaryInk,
                      ),
                      // wraps at large text instead of being cut with "…"
                      child: Row(mainAxisSize: MainAxisSize.min, children: [
                        const Icon(Icons.block_rounded, size: 16),
                        const SizedBox(width: Gap.xs),
                        Flexible(
                          child: Text(t.adBannerRemoveAds,
                              textAlign: TextAlign.end,
                              style: Theme.of(context).textTheme.labelLarge?.copyWith(
                                  color: scheme.ds.primaryInk,
                                  decoration: TextDecoration.underline)),
                        ),
                      ]),
                    ),
                  ),
                  ),
                ),
              ]),
            ),
            // >= 8 dp between the link and the ad itself
            const SizedBox(height: Gap.sm),
            Semantics(
              container: true,
              label: t.h1HeroAdSemantics,
              child: SizedBox(
                  key: const ValueKey('ad-banner-view'),
                  height: ad.height,
                  width: double.infinity,
                  child: ad.view()),
            ),
            // >= 8 dp from a tab bar / system controls below
            const SizedBox(height: Gap.sm),
          ],
        ),
      ),
    );
  }
}

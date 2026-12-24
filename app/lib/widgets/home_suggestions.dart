import 'dart:async';
import 'dart:convert';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:package_info_plus/package_info_plus.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';
import '../ads/ads_service.dart' show AdsService;
import '../ads/ad_control.dart' show AdControl; // adwire
import '../ads/ad_rules.dart' show AdKind; // adwire
import '../ads/hero_ad.dart'
    show HeroAdBridge, HeroAdConfig, HeroAdHandle, HeroAdLook, HeroAdSize, HomeAdGuard;
import '../ads/hero_binding.dart' show createHeroAdBridge; // discms
import '../discover_api.dart';
import '../feature_flags.dart';
import '../home_api.dart';
import '../l10n/app_localizations.dart';
import '../state.dart';
import '../theme.dart';
import 'package:flutter/scheduler.dart' show SchedulerBinding, SchedulerPhase; // svcclean
import 'chatnav.dart';
import '../safety/ad_block_context.dart' show AdBlockGate;
import 'home_quick_buttons.dart' show HomeQuickButtons; // svcclean
import '../perf/disk_image.dart'; // faststart
import '../offline/refresh_gate.dart'; // rel-05
import '../services/action_feedback.dart'; // db1
import '../screens/home_v2/home_v2_tokens.dart'; // home_v2

/// HOME "Discover" spotlight — an auto-rotating, swipeable PageView of
/// spotlight cards.
///
/// SERVER-DRIVEN (d1-discover): cards come from `GET /discover/cards`, managed
/// by the owner in Settings -> Discover manager. The server decides who sees
/// what (plan, audience, dates, min build; sponsored cards reach every plan,
/// AdMob cards only Free users). The app:
///   * shows the LAST server set from cache first (works offline),
///   * refreshes from the server in the background and re-caches,
///   * uses the built-in list below ONLY on first run (no cache, no network),
///   * labels "Our products" / "Sponsored" by card type (not editable),
///   * picks the bn/en copy by the user's UI language,
///   * opens in-app routes via [ChatNav] or https links externally,
///   * records impressions + taps fire-and-forget (never blocks the UI),
///   * discms (owner 10 Nov): the ADMOB slot (Free users only — the server
///     never sends it to Premium / Plus / Business) shows one AdMob NATIVE ad
///     in the same card size, placement `discover_native` (owner's Ad
///     control switch). No fill / offline / switch off -> the slot is simply
///     left out, never an empty card.
///
/// Personalisation stays client-side: feature cards the user already opened
/// move behind unopened ones, inside the feature slots only (sponsored and
/// product cards keep the position the owner gave them).
///
/// Only used on the home screen (never on SOS / family-alert / safety
/// screens). Fully crash-guarded: if anything throws, nothing renders and the
/// home still shows the chat.
///
/// The constructor keeps the previous signature ([onRun], [onReady]) so the
/// host (home_screen) needs no change. [onRun] is unused.
class HomeSuggestions extends StatefulWidget {
  final void Function(HomeSuggestion s)? onRun;
  final void Function(Future<void> Function() refresh)? onReady;

  /// home_v2: the owner's restyle (slim gradient cards, glass icon box,
  /// white round arrow, next card peeking, dots beside the title). Data,
  /// cache, rotation, swipe, labels and impression/click tracking are the
  /// SAME code path as the old home.
  final bool v2;

  const HomeSuggestions({super.key, this.onRun, this.onReady, this.v2 = false});

  /// SharedPreferences key holding the last server card set (JSON list).
  static const cacheKey = 'discover_cards_cache_v1';

  /// discms: the owner's Ad control placement of the Discover native slot.
  static const adPlacement = 'discover_native';

  /// Tests / gallery: a fake native-ad bridge and /ads/config.
  @visibleForTesting
  static HeroAdBridge? debugAdBridge;
  @visibleForTesting
  static Future<Map<String, dynamic>> Function()? debugAdConfig;

  @override
  State<HomeSuggestions> createState() => _HomeSuggestionsState();
}

/// homeorder (owner 2 Nov 17:40): the route the SOS Discover card opens. ONE
/// constant: when the Emergency hub (agent/emhub) lands, switch it to
/// 'emergency_hub' here + `SOS_ROUTE` in backend core/logic/discover.py.
const String kDiscoverSosRoute = 'emergency_hub';

/// Cards a Sponsored / ad card may never sit right next to (SOS — old screen
/// and new hub — and Blood donor). Mirror of PROTECTED_ROUTES on the server.
const Set<String> kDiscoverProtectedRoutes = {
  'emergency',
  'emergency_hub',
  'voice_sos',
  'blood_panel',
  'blood_donor', // ownerfix: old-link alias of the same panel
  // discms (lead 10 Nov): no ad next to a child, Quran or family-safety card
  'quran',
  'quran_learn',
  'kids_watch',
  'school_mode',
  'kid_audio',
  'missing_alert',
  'carecall',
  'elder_watch',
  'family_alerts',
};

/// ownerfix (owner 3 Nov): the owner's lead cards after SOS — Train tracker,
/// Live Location, Destination Alarm — keep the owner's order on every phone
/// (the "opened cards move back" personalisation never moves them).
const Set<String> kDiscoverLeadRoutes = {'train_tracker', 'journey', 'dest_alarm'};

bool _isAd(DiscoverItem c) => c.isSponsored || c.isAdmob;
bool discoverProtected(DiscoverItem c) =>
    !_isAd(c) && kDiscoverProtectedRoutes.contains(c.route);

/// May the "opened cards move back" personalisation move this card? Never
/// SOS / Blood donor (homeorder) nor the owner's lead cards (ownerfix).
bool discoverMovable(DiscoverItem c) =>
    c.type == DiscoverItem.feature &&
    !discoverProtected(c) &&
    !kDiscoverLeadRoutes.contains(c.route);

/// Owner rule (2 Nov): no Sponsored / ad card directly next to SOS or Blood
/// donor — the same algorithm as the server's `separate_ads`, re-applied
/// here because the app filters (routes, flags) and personalises AFTER the
/// server ordered the list. Non-ad cards keep their order; an ad keeps its
/// gap when allowed, else the nearest allowed gap (later first), else it is
/// dropped.
List<DiscoverItem> separateDiscoverAds(List<DiscoverItem> cards) {
  final plain = [for (final c in cards) if (!_isAd(c)) c];
  if (plain.length == cards.length) return List.of(cards);
  final n = plain.length;
  final slots = <int, List<DiscoverItem>>{};
  // discms: one ad per gap -> a Sponsored card and the AdMob slot are never
  // side by side (at least one owner card between them)
  bool ok(int g) =>
      !slots.containsKey(g) &&
      !((g > 0 && discoverProtected(plain[g - 1])) ||
          (g < n && discoverProtected(plain[g])));
  var seen = 0;
  for (final c in cards) {
    if (!_isAd(c)) {
      seen++;
      continue;
    }
    for (var d = 0; d <= n; d++) {
      final pick = [seen + d, seen - d]
          .where((x) => x >= 0 && x <= n && ok(x))
          .firstOrNull;
      if (pick != null) {
        (slots[pick] ??= []).add(c);
        break;
      }
    }
  }
  return [
    for (var g = 0; g <= n; g++) ...[
      ...?slots[g],
      if (g < n) plain[g],
    ],
  ];
}

/// FIRST-RUN fallback only (no cache and no network yet). Mirrors the server
/// seed (migrations 0049 + 0056 + homeorder: SOS first, Train tracker second;
/// 0140_ownerfix: then Live Location, Destination Alarm, Blood donor)
/// so the first launch looks the same either way.
const List<DiscoverItem> kDiscoverFallback = [
  DiscoverItem(
      key: 'sos',
      type: DiscoverItem.feature,
      icon: 'emergency',
      route: kDiscoverSosRoute,
      tTitle: _tSosTitle,
      tDesc: _tSosBenefit),
  DiscoverItem(
      key: 'train_tracker',
      type: DiscoverItem.feature,
      icon: 'train',
      route: 'train_tracker',
      tTitle: _tTrainTitle,
      tDesc: _tTrainBenefit),
  // ownerfix (owner 2 + 3 Nov, Safe Journey final): Live Location (the Safe
  // Journey hub) and Destination Alarm right after Train, then Blood donor
  // (flag-gated cards drop out by themselves while their flag is off).
  DiscoverItem(
      key: 'journey',
      type: DiscoverItem.feature,
      icon: 'near_me',
      route: 'journey',
      tTitle: _tLiveTitle,
      tDesc: _tLiveBenefit),
  DiscoverItem(
      key: 'dest_alarm',
      type: DiscoverItem.feature,
      icon: 'alarm',
      route: 'dest_alarm',
      tTitle: _tDestTitle,
      tDesc: _tDestBenefit),
  DiscoverItem(
      key: 'blood_donor',
      type: DiscoverItem.feature,
      icon: 'bloodtype',
      route: 'blood_panel',
      tTitle: _tBloodTitle,
      tDesc: _tBloodBenefit),
  DiscoverItem(
      key: 'photo_enhance',
      type: DiscoverItem.feature,
      icon: 'auto_fix_high',
      route: 'photo_enhance',
      tTitle: _tEnhanceTitle,
      tDesc: _tEnhanceBenefit),
  DiscoverItem(
      key: 'phone_safety',
      type: DiscoverItem.feature,
      icon: 'phonelink_lock',
      route: 'phone_safety',
      tTitle: _tAntiTheftTitle,
      tDesc: _tAntiTheftBenefit),
  DiscoverItem(
      key: 'messages',
      type: DiscoverItem.feature,
      icon: 'diversity_3',
      route: 'messages',
      tTitle: _tCircleTitle,
      tDesc: _tCircleBenefit),
  DiscoverItem(
      key: 'used_phone_check',
      type: DiscoverItem.feature,
      icon: 'verified',
      route: 'used_phone_check',
      tTitle: _tUsedPhoneTitle,
      tDesc: _tUsedPhoneBenefit),
  DiscoverItem(
      key: 'vehicles',
      type: DiscoverItem.feature,
      icon: 'directions_car',
      route: 'vehicles',
      tTitle: _tVehiclesTitle,
      tDesc: _tVehiclesBenefit),
  DiscoverItem(
      key: 'security',
      type: DiscoverItem.feature,
      icon: 'security',
      route: 'security',
      tTitle: _tSecurityTitle,
      tDesc: _tSecurityBenefit),
  DiscoverItem(
      key: 'plans',
      type: DiscoverItem.feature,
      icon: 'workspace_premium',
      route: 'plans',
      tTitle: _tPlansTitle,
      tDesc: _tPlansBenefit),
  DiscoverItem(
      key: 'asalify',
      type: DiscoverItem.ourProduct,
      icon: 'storefront',
      url: 'https://asalify.com',
      tTitle: _tAsalifyTitle,
      tDesc: _tAsalifyBenefit),
  DiscoverItem(
      key: 'axon',
      type: DiscoverItem.ourProduct,
      icon: 'account_tree',
      url: 'https://axonerpsoftware.com',
      tTitle: _tAxonTitle,
      tDesc: _tAxonBenefit),
];

// Top-level tear-offs so the fallback entries can stay `const`.
String _tSosTitle(AppLocalizations t) => t.emergencySosBigButton;
String _tSosBenefit(AppLocalizations t) => t.svcSosCardDesc; // svcclean: fits
String _tTrainTitle(AppLocalizations t) => t.sjlNameTrain;
String _tTrainBenefit(AppLocalizations t) => t.discoverTrainBenefit;
// b2-badges: the card opens Photo Studio, so it is named Photo Studio
// (server seed renamed by migration 0056).
String _tEnhanceTitle(AppLocalizations t) => t.b2PhotoStudioTitle;
String _tEnhanceBenefit(AppLocalizations t) => t.discoverEnhanceBenefit;
String _tAntiTheftTitle(AppLocalizations t) => t.discoverAntiTheftTitle;
String _tAntiTheftBenefit(AppLocalizations t) => t.discoverAntiTheftBenefit;
String _tLiveTitle(AppLocalizations t) => t.discoverLiveTitle;
String _tLiveBenefit(AppLocalizations t) => t.discoverLiveBenefit;
String _tDestTitle(AppLocalizations t) => t.discoverDestTitle;
String _tDestBenefit(AppLocalizations t) => t.discoverDestBenefit;
String _tBloodTitle(AppLocalizations t) => t.hv2TileBloodDonor;
String _tBloodBenefit(AppLocalizations t) => t.discoverBloodBenefit;
String _tCircleTitle(AppLocalizations t) => t.discoverCircleTitle;
String _tCircleBenefit(AppLocalizations t) => t.discoverCircleBenefit;
String _tUsedPhoneTitle(AppLocalizations t) => t.discoverUsedPhoneTitle;
String _tUsedPhoneBenefit(AppLocalizations t) => t.discoverUsedPhoneBenefit;
String _tVehiclesTitle(AppLocalizations t) => t.discoverVehiclesTitle;
String _tVehiclesBenefit(AppLocalizations t) => t.discoverVehiclesBenefit;
String _tSecurityTitle(AppLocalizations t) => t.discoverSecurityTitle;
String _tSecurityBenefit(AppLocalizations t) => t.discoverSecurityBenefit;
String _tPlansTitle(AppLocalizations t) => t.discoverPlansTitle;
String _tPlansBenefit(AppLocalizations t) => t.discoverPlansBenefit;
String _tAsalifyTitle(AppLocalizations t) => t.discoverAsalifyTitle;
String _tAsalifyBenefit(AppLocalizations t) => t.discoverAsalifyBenefit;
String _tAxonTitle(AppLocalizations t) => t.discoverAxonTitle;
String _tAxonBenefit(AppLocalizations t) => t.discoverAxonBenefit;

/// Parse a cached / server card list. Unknown shapes are skipped.
List<DiscoverItem> parseDiscoverItems(Object? raw) {
  if (raw is! List) return const [];
  final out = <DiscoverItem>[];
  for (final e in raw) {
    if (e is Map) {
      try {
        out.add(DiscoverItem.fromJson(e.cast<String, dynamic>()));
      } catch (_) {}
    }
  }
  return out;
}

/// Cards this app build can actually render: ADMOB renders nothing (AdMob is
/// not linked in the app yet), in-app routes must exist in [ChatNav.routes],
/// external links must be https.
///
/// h1-home: when AdMob is linked, an ADMOB card may only render while the home
/// hero is NOT showing a native ad ([HomeAdGuard.heroShowing]) — one AdMob ad
/// on home at a time. Today it never renders either way.
///
/// homeorder: a feature the owner / testers see only as a PREVIEW counts as
/// off here (same rule as the home tiles), and the ad-placement rule
/// ([separateDiscoverAds]) is re-applied on what is left.
/// svcclean (owner 10 Nov, one job = one place on Home): the routes the v2
/// home already shows as shortcut tiles or bottom-bar tabs (canonical, see
/// [HomeQuickButtons.canon]). Set by the home's shortcut grid; empty when no
/// home is on screen.
final ValueNotifier<Set<String>> homeTilesShown = ValueNotifier(const <String>{});

/// svcclean: Discover never repeats something already on the home (e.g. the
/// SOS card next to the Emergency tile). Link / ad cards are untouched.
List<DiscoverItem> withoutHomeTiles(List<DiscoverItem> cards, Set<String> shown) =>
    shown.isEmpty
        ? cards
        : [
            for (final c in cards)
              if (c.route.isEmpty || !shown.contains(HomeQuickButtons.canon(c.route))) c
          ];

/// discms: [admobReady] = a native ad is loaded for the Discover slot; the
/// ADMOB card renders only then (no empty / placeholder card).
List<DiscoverItem> renderableDiscover(List<DiscoverItem> items,
        {bool admobReady = false}) =>
    separateDiscoverAds(items.where((c) {
      if (c.isAdmob) return admobReady;
      if (c.route.isNotEmpty) {
        return ChatNav.routes.containsKey(c.route) &&
            !FeatureFlags.instance.isPreviewRoute(c.route);
      }
      return c.url.startsWith('https://');
    }).toList());

class _HomeSuggestionsState extends State<HomeSuggestions> {
  static const _openedKey = 'discover_opened_features';
  static int? _buildNumber; // resolved once per process
  static bool _buildResolved = false;

  late final _page = PageController(
      viewportFraction: widget.v2
          ? (HV2.discoverMainW + HV2.discoverPeekGap) /
              (HV2.skylineW - 2 * HV2.pagePad)
          : 0.92);
  final _rotate = ValueNotifier<int>(0);
  Timer? _autoRotate;

  /// Source list (server / cache / fallback) before personalisation; null
  /// until the first load decided which source to use.
  List<DiscoverItem>? _source;
  List<DiscoverItem> _cards = const [];
  Set<String> _opened = {};
  final Set<int> _impressed = {};
  int _index = 0;

  // discms: the Discover AdMob native slot (Free users only; v2 home only)
  HeroAdHandle? _ad;
  bool _adLoading = false;

  AppLocalizations get t => AppLocalizations.of(context);

  @override
  void initState() {
    super.initState();
    widget.onReady?.call(_refresh);
    WidgetsBinding.instance.addPostFrameCallback((_) => _refresh());
    _startAutoRotate();
    if (widget.v2) homeTilesShown.addListener(_onTiles); // svcclean
  }

  void _onTiles() {
    if (!mounted) return;
    if (SchedulerBinding.instance.schedulerPhase == SchedulerPhase.persistentCallbacks) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _rebuild();
      });
    } else {
      _rebuild();
    }
  }

  @override
  void dispose() {
    homeTilesShown.removeListener(_onTiles); // svcclean
    _gate.close(); // rel-05
    _disposeAd(); // discms
    _autoRotate?.cancel(); // never leave a timer firing after unmount
    _page.dispose();
    _rotate.dispose();
    super.dispose();
  }

  // Auto-rotate every ~6s via a CANCELABLE periodic timer (cancelled in dispose
  // so it can never fire / setState after the widget is gone — and no timer is
  // left pending in widget tests).
  void _startAutoRotate() {
    _autoRotate = Timer.periodic(const Duration(seconds: 6), (_) {
      if (!mounted || _cards.isEmpty) return;
      try {
        final next = (_index + 1) % _cards.length;
        if (_page.hasClients) {
          _page.animateToPage(next,
              duration: Motion.base, curve: Curves.easeInOut);
        }
      } catch (_) {}
    });
  }

  Future<int?> _appBuild() async {
    if (_buildResolved) return _buildNumber;
    try {
      final info = await PackageInfo.fromPlatform();
      _buildNumber = int.tryParse(info.buildNumber);
    } catch (_) {
      _buildNumber = null; // unknown -> the server hides min-build cards
    }
    _buildResolved = true;
    return _buildNumber;
  }

  // rel-05 (row 5): resume + "back online" + a pull often fire together:
  // one /discover/cards request for the burst, and an older (slow) answer
  // never paints over a newer one.
  late final _gate = RefreshGate(_refreshOnce);

  Future<void> _refresh() => _gate();

  /// rel-05: a server card is one with an id or a key. An answer whose list
  /// has entries but not one such card (a broken proxy / half-built reply)
  /// keeps the cards already shown and the phone's copy — before, it
  /// blanked Discover and wiped the cache.
  static bool _isCard(DiscoverItem c) => c.id != null || c.key.isNotEmpty;

  Future<bool> _refreshOnce(bool Function() isLatest) async {
    if (!mounted) return true;
    // 1) opened-set (best-effort).
    try {
      final raw = await Settings.getString(_openedKey);
      _opened = (raw == null || raw.isEmpty)
          ? <String>{}
          : raw.split(',').where((e) => e.isNotEmpty).toSet();
    } catch (_) {
      _opened = {};
    }
    // 2) first load: the last server set from cache, else the fallback.
    if (_source == null) {
      List<DiscoverItem>? cached;
      try {
        final raw = await Settings.getString(HomeSuggestions.cacheKey);
        if (raw != null) cached = parseDiscoverItems(jsonDecode(raw));
      } catch (_) {
        cached = null;
      }
      // rel-05: a server answer may already be on screen (a newer round)
      _source ??= cached ?? kDiscoverFallback;
      _rebuild();
    }
    // 3) server (best-effort; offline keeps what is already shown).
    if (!mounted) return true;
    try {
      final app = context.read<AppState>();
      if (!app.loggedIn) return true;
      final build = await _appBuild();
      final j = await app.api.discoverCards(
          build: build, heroAd: HomeAdGuard.heroShowing.value);
      // rel-05: an older answer that lands after a newer one is dropped
      if (!isLatest() || !mounted) return true;
      final raw = j['cards'];
      if (raw is! List) return false;
      final items = parseDiscoverItems(raw);
      if (raw.isNotEmpty && !items.any(_isCard)) return false;
      _source = items;
      try {
        await Settings.setString(HomeSuggestions.cacheKey,
            jsonEncode([for (final c in items) c.toJson()]));
      } catch (_) {}
      _rebuild();
      // discms: the server sent the AdMob slot (Free user, switch on) ->
      // load one native ad AFTER the cards are on screen; none -> drop any
      // old ad (e.g. the user just bought Premium).
      if (items.any((c) => c.isAdmob)) {
        unawaited(_loadAd());
      } else if (_ad != null) {
        _disposeAd();
        _rebuild();
      }
      return true;
    } catch (_) {/* offline / server down — keep cache or fallback */}
    return false;
  }

  void _disposeAd() {
    try {
      _ad?.dispose();
    } catch (_) {}
    _ad = null;
  }

  /// discms: one AdMob native ad for the Discover slot. Never blocks the
  /// home, never throws; every "no" (paid plan, switch off, not linked, no
  /// fill, timeout) leaves the slot out.
  Future<void> _loadAd() async {
    if (!widget.v2 || _adLoading || _ad != null || !mounted) return;
    _adLoading = true;
    try {
      Map<String, dynamic>? raw;
      final load = HomeSuggestions.debugAdConfig;
      if (load != null) {
        raw = await load();
      } else {
        raw = await context.read<AppState>().api.getJson('/ads/config');
      }
      final cfg = HeroAdConfig.fromJson(raw);
      if (cfg.paid || !discoverAdSwitchOn(raw)) return;
      final bridge = HomeSuggestions.debugAdBridge ??
          createHeroAdBridge(placement: HomeSuggestions.adPlacement);
      if (!bridge.linked) return;
      final unit = cfg.unit(builtAppId: AdsService.builtAppId);
      if (unit == null || !mounted) return;
      final scheme = Theme.of(context).colorScheme;
      final look = HeroAdLook(
        background: scheme.surfaceContainerLow,
        headline: scheme.onSurface,
        body: scheme.onSurfaceVariant,
        ctaBackground: scheme.primary,
        ctaText: scheme.onPrimary,
        textScale: MediaQuery.textScalerOf(context).scale(1),
      );
      final ad = await bridge
          .load(unit, startMuted: true, look: look, size: HeroAdSize.compact)
          .timeout(const Duration(seconds: 45), onTimeout: () => null);
      if (ad == null) return;
      if (!mounted) {
        try {
          ad.dispose();
        } catch (_) {}
        return;
      }
      _ad = ad;
      _rebuild();
    } catch (_) {
      // never let an ad problem reach the home
    } finally {
      _adLoading = false;
    }
  }

  void _rebuild() {
    final list = renderableDiscover(
        widget.v2
            ? withoutHomeTiles(_source ?? const [], homeTilesShown.value) // svcclean
            : (_source ?? const []),
        admobReady: widget.v2 && _ad != null); // discms
    // Feature slots get unopened-first ordering; other slots stay put.
    // homeorder: SOS / Blood donor keep the owner's position (SOS first).
    bool movable(DiscoverItem c) => discoverMovable(c);
    final features = list.where(movable).toList();
    final reordered = [
      ...features.where((c) => !_opened.contains(c.key)),
      ...features.where((c) => _opened.contains(c.key)),
    ];
    var fi = 0;
    final out = separateDiscoverAds([
      for (final c in list)
        if (movable(c)) reordered[fi++] else c,
    ]);
    if (!mounted) return;
    setState(() {
      _cards = out;
      _index = _index.clamp(0, out.isEmpty ? 0 : out.length - 1);
    });
    WidgetsBinding.instance.addPostFrameCallback((_) => _impression(_index));
  }

  void _track(DiscoverItem c, String event) {
    final id = c.id;
    if (id == null || !mounted) return;
    try {
      final api = context.read<AppState>().api;
      // fire-and-forget: never awaited, never surfaces an error
      unawaited(api.discoverTrack(id, event).then((_) {}, onError: (_) {}));
    } catch (_) {}
  }

  void _impression(int i) {
    if (!mounted || i < 0 || i >= _cards.length) return;
    final c = _cards[i];
    final id = c.id;
    if (id == null || _impressed.contains(id)) return;
    _impressed.add(id);
    _track(c, 'impression');
  }

  Future<void> _markOpened(String key) async {
    if (_opened.contains(key)) return;
    _opened = {..._opened, key};
    try {
      await Settings.setString(_openedKey, _opened.join(','));
    } catch (_) {}
  }

  Future<void> _tap(DiscoverItem c) async {
    _track(c, 'click');
    if (c.route.isNotEmpty) {
      if (c.type == DiscoverItem.feature) await _markOpened(c.key);
      if (mounted) ChatNav.push(context, c.route);
      return;
    }
    if (c.url.startsWith('https://')) {
      try {
        await launchUrl(Uri.parse(c.url), mode: LaunchMode.externalApplication);
      } catch (e) {
        showActionFailed(context, 'discover.openUrl', e, open: true); // db1
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    // Crash guard: any failure → render nothing, chat stays.
    try {
      return _buildBody();
    } catch (_) {
      return const SizedBox.shrink();
    }
  }

  Widget _buildBody() {
    final scheme = Theme.of(context).colorScheme;
    if (_cards.isEmpty) return const SizedBox.shrink();
    if (widget.v2) return _buildV2();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(Gap.xs, 0, 0, Gap.sm),
          child: Text(
            t.discoverTitle,
            style: TextStyle(
              color: scheme.onSurfaceVariant,
              fontWeight: FontWeight.w700,
              fontSize: 13,
            ),
          ),
        ),
        SizedBox(
          // grows with the user's font size (large-font QA: no clipping)
          height: math.max(
              112.0, 40 + 70 * MediaQuery.textScalerOf(context).scale(1)),
          child: PageView(
            controller: _page,
            onPageChanged: (i) {
              _index = i;
              _rotate.value = i;
              _impression(i);
            },
            children: [
              for (final c in _cards)
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: Gap.xs),
                  child: DiscoverCardTile(item: c, onTap: () => _tap(c)),
                ),
            ],
          ),
        ),
        const SizedBox(height: Gap.sm),
        _dots(_cards.length, scheme),
      ],
    );
  }

  // home_v2 layout: title + dots on one row, then the slim peeking cards.
  Widget _buildV2() {
    final p = HomeV2Palette.of(context);
    final scale = MediaQuery.textScalerOf(context).scale(1);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(children: [
          Expanded(
            child: Semantics(
              header: true,
              child: Text(t.discoverTitle,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                      fontSize: HV2.sectionTitleSize,
                      fontWeight: FontWeight.w700,
                      color: p.sectionTitle)),
            ),
          ),
          ExcludeSemantics(child: _dotsV2(_cards.length, p)),
        ]),
        const SizedBox(height: HV2.sectionGap),
        LayoutBuilder(builder: (context, box) => SizedBox(
          height: _v2Height(box.maxWidth, scale),
          child: PageView(
            controller: _page,
            padEnds: false,
            clipBehavior: Clip.none,
            onPageChanged: (i) {
              _index = i;
              _rotate.value = i;
              _impression(i);
            },
            children: [
              for (final c in _cards)
                Padding(
                  padding: const EdgeInsetsDirectional.only(
                      end: HV2.discoverPeekGap),
                  child: c.isAdmob && _ad != null
                      ? DiscoverAdCardV2(ad: _ad!) // discms
                      : DiscoverCardV2(item: c, onTap: () => _tap(c)),
                ),
            ],
          ),
        )),
      ],
    );
  }

  /// Card height for this width + font: the reference 98 dp, or taller when
  /// the longest card's title + description need more room (large font) —
  /// measured, so no card ever cuts its text off.
  double _v2Height(double width, double scale) {
    final base = HV2.discoverHeight(1);
    if (scale <= 1.0) return base;
    try {
      final cardW = width * _page.viewportFraction - HV2.discoverPeekGap;
      final textW = cardW -
          2 * HV2.discoverPadH -
          HV2.glassBox -
          2 * HV2.discoverInnerGap -
          HV2.goBtn;
      if (textW <= 40) return HV2.discoverHeight(scale);
      final lang =
          Localizations.localeOf(context).languageCode == 'bn' ? 'bn' : 'en';
      final scaler = MediaQuery.textScalerOf(context);
      final dts = DefaultTextStyle.of(context).style;
      double h(String s, TextStyle st) {
        final tp = TextPainter(
            text: TextSpan(text: s, style: dts.merge(st)),
            textDirection: Directionality.of(context),
            textScaler: scaler)
          ..layout(maxWidth: textW);
        final v = tp.height;
        tp.dispose();
        return v;
      }
      var need = 0.0;
      for (final c in _cards) {
        final badge = c.hasBadge ? 10 * 1.5 * scale + 4 : 0; // discms
        final v = badge +
            h(c.title(t, lang), DiscoverCardV2.titleStyle) +
            h(c.description(t, lang), DiscoverCardV2.descStyle);
        if (v > need) need = v;
      }
      final full = need + 2 * HV2.discoverPadV + 6;
      return full > base ? full : base;
    } catch (_) {
      return HV2.discoverHeight(scale);
    }
  }

  Widget _dotsV2(int count, HomeV2Palette p) {
    return ValueListenableBuilder<int>(
      valueListenable: _rotate,
      builder: (_, active, __) => Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          for (var i = 0; i < count; i++)
            AnimatedContainer(
              duration: Motion.fast,
              margin: EdgeInsetsDirectional.only(
                  start: i == 0 ? 0 : HV2.dotGap),
              width: i == active ? HV2.dotOn : HV2.dot,
              height: HV2.dot,
              decoration: BoxDecoration(
                color: i == active ? p.dotOn : p.dotOff,
                borderRadius: BorderRadius.circular(Radii.pill),
              ),
            ),
        ],
      ),
    );
  }

  Widget _dots(int count, ColorScheme scheme) {
    return ValueListenableBuilder<int>(
      valueListenable: _rotate,
      builder: (_, active, __) => Row(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          for (var i = 0; i < count; i++)
            AnimatedContainer(
              duration: Motion.fast,
              margin: const EdgeInsets.symmetric(horizontal: 3),
              width: i == active ? 18 : 6,
              height: 6,
              decoration: BoxDecoration(
                color: i == active
                    ? scheme.primary
                    : scheme.onSurfaceVariant.withValues(alpha: 0.3),
                borderRadius: BorderRadius.circular(Radii.pill),
              ),
            ),
        ],
      ),
    );
  }
}

/// One Discover spotlight card. Public so the owner's Discover manager can
/// preview a card exactly as users will see it.
class DiscoverCardTile extends StatelessWidget {
  final DiscoverItem item;
  final VoidCallback? onTap;

  const DiscoverCardTile({super.key, required this.item, this.onTap});

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final lang =
        Localizations.localeOf(context).languageCode == 'bn' ? 'bn' : 'en';
    final scheme = Theme.of(context).colorScheme;
    final plain = item.isProduct || item.isSponsored;
    final img = item.absoluteImageUrl;
    final iconBox = Container(
      width: 46,
      height: 46,
      decoration: BoxDecoration(
        color: scheme.primary.withValues(alpha: 0.14),
        borderRadius: BorderRadius.circular(Radii.sm),
      ),
      child: Icon(item.iconData, color: scheme.primary, size: 24),
    );
    return Material(
      borderRadius: BorderRadius.circular(Radii.md),
      clipBehavior: Clip.antiAlias,
      color: scheme.surfaceContainerHighest,
      child: InkWell(
        onTap: onTap,
        child: Container(
          decoration: BoxDecoration(
            gradient: plain
                ? null
                : LinearGradient(
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                    colors: [
                      scheme.primary.withValues(alpha: 0.14),
                      scheme.tertiary.withValues(alpha: 0.10),
                    ],
                  ),
          ),
          padding: const EdgeInsets.all(Gap.lg),
          child: Row(children: [
            if (img != null)
              ClipRRect(
                borderRadius: BorderRadius.circular(Radii.sm),
                child: Image(
                  image: DiskCachedImage(img), // faststart: saved on the phone
                  width: 46,
                  height: 46,
                  fit: BoxFit.cover,
                  errorBuilder: (_, __, ___) => iconBox,
                ),
              )
            else
              iconBox,
            const SizedBox(width: Gap.md),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  if (item.isProduct) ...[
                    _badge(t.discoverOurProducts, scheme.tertiary),
                    const SizedBox(height: Gap.xs),
                  ] else if (item.hasBadge) ...[
                    _badge(item.badge(t)!, scheme.secondary), // discms: Ad
                    const SizedBox(height: Gap.xs),
                  ],
                  Text(
                    item.title(t, lang),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                        fontWeight: FontWeight.w800, fontSize: 15),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    item.description(t, lang),
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                        color: scheme.onSurfaceVariant,
                        fontSize: 12,
                        height: 1.3),
                  ),
                ],
              ),
            ),
            Icon(item.isExternal ? Icons.open_in_new_rounded : Icons.north_east_rounded,
                size: 16, color: scheme.onSurfaceVariant),
          ]),
        ),
      ),
    );
  }

  Widget _badge(String label, Color color) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.16),
        borderRadius: BorderRadius.circular(Radii.xs),
      ),
      child: Text(
        label,
        style: TextStyle(
            color: color, fontSize: 10, fontWeight: FontWeight.w800),
      ),
    );
  }
}

/// home_v2 Discover card (owner reference .card): ~98 dp tall (grows with the
/// font), its own premium gradient, a glass icon box, title + 2-line
/// description and a white round arrow button. "Our products" / "Sponsored"
/// keep their labels (glass pill above the title).
class DiscoverCardV2 extends StatelessWidget {
  final DiscoverItem item;
  final VoidCallback? onTap;
  const DiscoverCardV2({super.key, required this.item, this.onTap});

  static const titleStyle = TextStyle(
      color: HomeV2Palette.onColor,
      fontSize: HV2.discoverTitle,
      height: 1.3,
      fontWeight: FontWeight.w700);
  static const descStyle = TextStyle(
      color: HomeV2Palette.discoverSub,
      fontSize: HV2.discoverDesc,
      height: 1.4);

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final lang =
        Localizations.localeOf(context).languageCode == 'bn' ? 'bn' : 'en';
    final p = HomeV2Palette.of(context);
    final colors = HomeV2Palette.discoverGradient(item.key);
    final (begin, end) = HV2.cssAngle(HV2.discoverAngleDeg);
    final radius = BorderRadius.circular(HV2.discoverRadius);
    final img = item.absoluteImageUrl;
    final title = item.title(t, lang);
    final desc = item.description(t, lang);
    final badge = item.badge(t); // discms: Ad / What's new / Offer
    final icon = Icon(item.iconData,
        color: HomeV2Palette.onColor, size: HV2.glassIcon);
    // normal font: the reference's 1 + 2 lines; large font: the card is
    // measured tall enough for the whole text (home_suggestions _v2Height)
    final big = MediaQuery.textScalerOf(context).scale(1) > 1.0;
    return Semantics(
      button: true,
      label: [if (badge != null) badge, title, desc].join('. '),
      excludeSemantics: true,
      child: Container(
        decoration: BoxDecoration(
          borderRadius: radius,
          gradient: LinearGradient(
              begin: begin, end: end, colors: colors, stops: const [0, 0.6, 1]),
          boxShadow: [
            BoxShadow(
                color: p.discoverShadow,
                blurRadius: 22,
                offset: const Offset(0, 10)),
          ],
        ),
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            key: ValueKey('discover_v2_${item.key}'),
            borderRadius: radius,
            onTap: onTap,
            child: ClipRRect(
              borderRadius: radius,
              child: Stack(children: [
                const Positioned(
                  right: -40,
                  top: -60,
                  child: _Blob(size: HV2.blobDiscover),
                ),
                Padding(
                  padding: const EdgeInsets.symmetric(
                      horizontal: HV2.discoverPadH, vertical: HV2.discoverPadV),
                  child: Row(children: [
                    Container(
                      width: HV2.glassBox,
                      height: HV2.glassBox,
                      decoration: BoxDecoration(
                        color: HomeV2Palette.glass,
                        borderRadius: BorderRadius.circular(HV2.glassRadius),
                        border: Border.all(color: HomeV2Palette.glassBorder),
                      ),
                      clipBehavior: Clip.antiAlias,
                      child: img != null
                          ? Image(
                              image: DiskCachedImage(img), // faststart
                              fit: BoxFit.cover,
                              errorBuilder: (_, __, ___) => Center(child: icon))
                          : Center(child: icon),
                    ),
                    const SizedBox(width: HV2.discoverInnerGap),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          if (badge != null)
                            Container(
                              margin: const EdgeInsets.only(bottom: 2),
                              padding: const EdgeInsets.symmetric(
                                  horizontal: 6, vertical: 1),
                              decoration: BoxDecoration(
                                color: HomeV2Palette.glass,
                                borderRadius: BorderRadius.circular(Radii.xs),
                              ),
                              child: Text(badge,
                                  maxLines: 1,
                                  style: const TextStyle(
                                      color: HomeV2Palette.onColor,
                                      fontSize: 10,
                                      fontWeight: FontWeight.w800)),
                            ),
                          Text(title,
                              maxLines: big ? 4 : 1,
                              overflow: TextOverflow.ellipsis,
                              style: titleStyle),
                          Text(desc,
                              maxLines: big ? 8 : (badge == null ? 2 : 1),
                              overflow: TextOverflow.ellipsis,
                              style: descStyle),
                        ],
                      ),
                    ),
                    const SizedBox(width: HV2.discoverInnerGap),
                    Container(
                      width: HV2.goBtn,
                      height: HV2.goBtn,
                      decoration: const BoxDecoration(
                          color: HomeV2Palette.onColor, shape: BoxShape.circle),
                      child: Icon(
                          item.isExternal
                              ? Icons.open_in_new_rounded
                              : Icons.chevron_right_rounded,
                          size: HV2.goIcon,
                          color: colors.first),
                    ),
                  ]),
                ),
              ]),
            ),
          ),
        ),
      ),
    );
  }
}

/// adwire (owner ads order 10 Nov, part D): the Discover AdMob slot reads
/// the placement REGISTRY key `discover_native` ([AdControl]) from
/// `/ads/config` -> `control`, with the registry's own rules:
///  * no `control` at all (an old server, registry not deployed) = the
///    registry default for the key (ON, native — the owner's default);
///  * a `control` WITHOUT a row for the key = OFF (default deny, the same as
///    [AdControl.kindFor]);
///  * a row = the owner's switch, and its type must be native (an owner type
///    this slot cannot draw = no ad).
/// Free users only — the caller checks the plan first (Premium / Plus never).
bool discoverAdSwitchOn(Map<String, dynamic>? cfg) {
  final spot = AdControl.spot(HomeSuggestions.adPlacement);
  if (spot == null) return false;
  try {
    final control = cfg?['control'];
    if (control is! Map) return spot.defaultOn && spot.defaultType == AdKind.native;
    final pl = control['placements'];
    final p = pl is Map ? pl[HomeSuggestions.adPlacement] : null;
    if (p is! Map) return false;
    if (p['on'] != true) return false;
    final kind = AdControl.kindOf('${p['type'] ?? spot.defaultTypeId}');
    return kind == AdKind.native && spot.allowed.contains(kind);
  } catch (_) {
    return false;
  }
}

/// discms: the Discover AdMob slot — AdMob's own SMALL native template
/// (it draws Google's "Ad" badge + AdChoices) inside the SAME card box as the
/// owner's cards, so the carousel keeps its size and place on Home.
class DiscoverAdCardV2 extends StatelessWidget {
  final HeroAdHandle ad;
  const DiscoverAdCardV2({super.key, required this.ad});

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return Semantics(
      container: true,
      label: t.discoverAdBadge,
      child: ClipRRect(
        key: const ValueKey('discover_v2_admob'),
        borderRadius: BorderRadius.circular(HV2.discoverRadius),
        // ads-guard: nothing while a call / safety screen / paid plan
        child: AdBlockGate(child: ad.view()),
      ),
    );
  }
}

class _Blob extends StatelessWidget {
  final double size;
  const _Blob({required this.size});
  @override
  Widget build(BuildContext context) => Container(
        width: size,
        height: size,
        decoration: const BoxDecoration(
            color: HomeV2Palette.blob, shape: BoxShape.circle),
      );
}

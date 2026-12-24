import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:geolocator/geolocator.dart';
import 'package:provider/provider.dart';
import 'package:share_plus/share_plus.dart';
import 'package:url_launcher/url_launcher.dart';
import '../ads/ad_placements.dart' show AdExit, AdExitPlacement;
import '../state.dart';
import '../theme.dart';
import '../ds/ds.dart';
import '../l10n/app_localizations.dart';
import '../widgets/skeleton.dart';
import '../widgets/permission_reason.dart';
import '../widgets/unseen_data.dart';
import '../widgets/unseen_card.dart';
import '../widgets/unseen_filters.dart';
import '../widgets/unseen_l10n.dart'; // lifebar
import '../widgets/local_digits.dart'; // lifebar
import '../widgets/app_sheet.dart' show withNavBarInset; // lifebar

/// Unseen World — ADVANCED travel companion (launch gap F / Appendix #41).
///
/// Surfaces lesser-known Bangladesh destinations (hidden gems) by division and
/// category, with destination cards (best time, how to get there, APPROX cost
/// + source, nearby, tip), search + filters, save/wishlist, "near me" (local
/// distance when GPS is granted), seasonal suggestions, trip ideas, share, and
/// an OFFLINE cache of saved destinations.
///
/// HONESTY: destinations come from the owner's own unseenbangladesh.com plus
/// open data (each card is source-noted). Cost ranges are stable, widely-
/// published APPROXIMATIONS — always labelled "approx" with their source, never
/// live prices and never invented. A top banner names the data sources. The
/// `/unseen` endpoint's attribution is shown when it loads; everything else
/// runs on the curated bundled dataset so the full UX works offline too.
class UnseenWorldScreen extends StatefulWidget {
  const UnseenWorldScreen({super.key});
  @override
  State<UnseenWorldScreen> createState() => _UnseenWorldScreenState();
}

class _UnseenWorldScreenState extends State<UnseenWorldScreen> {
  final DateTime _openedAt = DateTime.now();
  static const _savedKey = 'unseen_wishlist';
  static const _cacheKey = 'unseen_saved_cache'; // offline cache of saved
  final _searchCtrl = TextEditingController();
  static const _allDivisions = '_all';

  TravelCat? _cat;
  Division? _division;
  bool _showWishlist = false;
  String _query = '';
  Set<String> _saved = {};

  Position? _pos;
  bool _permNeeded = false;
  bool _loading = true;

  String? _attribution; // from /unseen when online; null otherwise

  @override
  void initState() {
    super.initState();
    _init();
  }

  @override
  void dispose() {
    // read for >= 30 s (or shared / saved) = an article was read
    if (DateTime.now().difference(_openedAt) >= const Duration(seconds: 30)) {
      AdExit.taskDone(AdExitPlacement.articleAfterRead);
    }
    // OWNER ADS FINAL: leaving after a finished task -> exit placement
    AdExit.maybeShow(AdExitPlacement.articleAfterRead);
    _searchCtrl.dispose();
    super.dispose();
  }

  /// e2e-27-34: the curated list is bundled, so it shows as soon as the
  /// wishlist is read. Before, the screen waited for the server AND a GPS fix
  /// (no network / no GPS fix = a long skeleton) and asked for the location
  /// permission on every open. Now the source line and "near me" fill in
  /// afterwards, and the permission is asked only from the banner's Enable.
  Future<void> _init() async {
    await _loadSaved();
    if (mounted) setState(() => _loading = false);
    _loadAttribution().then((_) {
      if (mounted) setState(() {});
    });
    _locate(ask: false).then((_) {
      if (mounted) setState(() {});
    });
  }

  Future<void> _loadSaved() async {
    final raw = await Settings.getString(_savedKey);
    if (raw != null && raw.isNotEmpty) {
      _saved = raw.split(',').where((e) => e.isNotEmpty).toSet();
    }
  }

  Future<void> _loadAttribution() async {
    try {
      final data = await context.read<AppState>().api.unseenCompanion();
      _attribution = data['attribution'] as String?;
    } catch (_) {
      // Offline / endpoint down — curated dataset + saved cache still work.
      _attribution = null;
    }
  }

  Future<void> _locate({bool ask = true}) async {
    try {
      if (!await Geolocator.isLocationServiceEnabled()) throw 'off';
      var perm = await Geolocator.checkPermission();
      if (perm == LocationPermission.denied && ask) {
        if (mounted && !await showPermissionReason(context, PermKind.location)) {
          throw 'perm';
        }
        perm = await Geolocator.requestPermission();
      }
      if (perm == LocationPermission.denied ||
          perm == LocationPermission.deniedForever) {
        throw 'perm';
      }
      // a recent fix first (instant), then a fresh one with a time limit
      _pos = await Geolocator.getLastKnownPosition() ??
          await Geolocator.getCurrentPosition().timeout(const Duration(seconds: 15));
      _permNeeded = false;
    } catch (_) {
      _permNeeded = true; // honest: curated list still works without location
    }
  }

  Future<void> _toggleSave(Destination d) async {
    setState(() {
      _saved.contains(d.id) ? _saved.remove(d.id) : _saved.add(d.id);
    });
    await Settings.setString(_savedKey, _saved.join(','));
    await _writeCache();
  }

  // Offline cache of saved: a compact snapshot so wishlist details survive with
  // no network. Only stable, non-invented fields are cached.
  Future<void> _writeCache() async {
    final list = kDestinations
        .where((d) => _saved.contains(d.id))
        .map((d) => {
              'id': d.id,
              'name': d.name,
              'bestTime': d.bestTime,
              'howToGet': d.howToGet,
              'low': d.approxCostLow,
              'high': d.approxCostHigh,
              'source': d.source.label,
            })
        .toList();
    await Settings.setString(_cacheKey, jsonEncode(list));
  }

  double? _distOf(Destination d) {
    if (_pos == null) return null;
    return haversineMeters(_pos!.latitude, _pos!.longitude, d.lat, d.lon);
  }

  static final List<AppLocalizations> _searchLocales = [
    lookupAppLocalizations(const Locale('bn')),
    lookupAppLocalizations(const Locale('en')),
  ];

  String _catLabel(AppLocalizations t, TravelCat c) => switch (c) {
        TravelCat.nature => t.unseenCatNature,
        TravelCat.historical => t.unseenCatHistorical,
        TravelCat.beach => t.unseenCatBeach,
        TravelCat.hill => t.unseenCatHill,
        TravelCat.religious => t.unseenCatReligious,
        TravelCat.island => t.unseenCatIsland,
        TravelCat.waterfall => t.unseenCatWaterfall,
      };

  String _divLabel(AppLocalizations t, Division d) => switch (d) {
        Division.dhaka => t.unseenDivDhaka,
        Division.chattogram => t.unseenDivChattogram,
        Division.sylhet => t.unseenDivSylhet,
        Division.khulna => t.unseenDivKhulna,
        Division.rajshahi => t.unseenDivRajshahi,
        Division.barishal => t.unseenDivBarishal,
        Division.rangpur => t.unseenDivRangpur,
        Division.mymensingh => t.unseenDivMymensingh,
      };

  String _seasonLabel(AppLocalizations t, Season s) {
    // A short localized window summary from the stable month list.
    const seasonOf = {
      12: 0, 1: 0, 2: 0, // winter
      3: 1, 4: 1, 5: 1, // summer
      6: 2, 7: 2, 8: 2, 9: 2, // monsoon
      10: 3, 11: 3, // autumn
    };
    final tags = <int>{for (final m in s.months) seasonOf[m] ?? 0};
    final labels = [
      t.unseenSeasonWinter,
      t.unseenSeasonSummer,
      t.unseenSeasonMonsoon,
      t.unseenSeasonAutumn,
    ];
    final parts = tags.toList()..sort();
    return parts.map((i) => labels[i]).join(' / ');
  }

  List<Destination> _results() => searchDestinations(
        division: _division,
        cat: _showWishlist ? null : _cat,
        query: _query,
        savedOnly: _showWishlist ? _saved.contains : null,
        // small-features: search both languages whatever the app language
        // (Bangla typed in the English app found nothing), plus the
        // division + category names ("Rajshahi", "beach" found nothing)
        extraHay: (d) => [
          for (final t in _searchLocales) ...[
            () {
              final x = uwText(t, d, true);
              return '${x.name} ${x.how} ${x.near}';
            }(),
            _divLabel(t, d.division),
            _catLabel(t, d.cat),
          ],
        ].join(' '),
      )..sort((a, b) {
          if (_pos == null) return 0;
          return (_distOf(a) ?? 1e12).compareTo(_distOf(b) ?? 1e12);
        });

  Future<void> _shareDest(Destination d) async {
    final t = AppLocalizations.of(context);
    final bn = Localizations.localeOf(context).languageCode == 'bn';
    final tx = uwText(t, d, bn); // lifebar
    final text = [
      tx.name,
      '${t.unseenBestSeason}: ${tx.best}',
      '${t.unseenHowToGet}: ${tx.how}',
      '${t.unseenApproxCost}: ${t.unseenCostRange(uwMoney(d.approxCostLow, bn), uwMoney(d.approxCostHigh, bn))}',
      '${t.unseenSource}: ${d.source.label}',
      d.mapsUrl,
      '— Assisto',
    ].join('\n');
    AdExit.taskDone(AdExitPlacement.articleAfterRead);
    try {
      await Share.share(text);
    } catch (_) {
      await Clipboard.setData(ClipboardData(text: text));
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(t.copied)));
      }
    }
  }

  /// e2e-27-34: "Directions" opens the map app at the place (before, it only
  /// copied a link and said "Copied"). No map app -> the link is copied and
  /// the user is told so.
  Future<void> _openDirections(Destination d) async {
    final t = AppLocalizations.of(context);
    var ok = false;
    try {
      ok = await launchUrl(Uri.parse(d.directionsUrl), mode: LaunchMode.externalApplication);
    } catch (_) {
      ok = false; // reported below: the link is copied and the user is told
    }
    if (ok) return;
    await Clipboard.setData(ClipboardData(text: d.directionsUrl));
    if (mounted) {
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(t.uw34DirectionsCopied)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return Scaffold(
      appBar: AppBar(
        title: Text(t.unseenTitle),
        actions: [
          // e2e-27-34: "All divisions" had the value null, and a popup menu
          // treats a null pick as "cancelled" -> once a division was picked
          // the user could never go back to all of them. String keys now;
          // the icon shows when a division filter is on.
          PopupMenuButton<String>(
            icon: Badge(
                isLabelVisible: _division != null,
                smallSize: 8,
                child: const Icon(Icons.filter_alt_rounded)),
            tooltip: t.unseenDivision,
            onSelected: (k) => setState(() =>
                _division = k == _allDivisions ? null : Division.values.firstWhere((d) => d.name == k)),
            itemBuilder: (_) => [
              CheckedPopupMenuItem(
                  value: _allDivisions,
                  checked: _division == null,
                  child: Text(t.unseenAllDivisions)),
              for (final d in Division.values)
                CheckedPopupMenuItem(
                    value: d.name,
                    checked: _division == d,
                    child: Text(_divLabel(t, d))),
            ],
          ),
        ],
      ),
      body: _loading ? const SkeletonList() : _content(t),
    );
  }

  Widget _content(AppLocalizations t) {
    final results = _results();
    return Column(children: [
      _infoPanel(t),
      Padding(
        padding: const EdgeInsets.fromLTRB(Gap.md, Gap.sm, Gap.md, Gap.sm),
        child: TextField(
          controller: _searchCtrl,
          onChanged: (v) => setState(() => _query = v.trim()),
          textInputAction: TextInputAction.search,
          decoration: InputDecoration(
            isDense: true,
            hintText: t.unseenSearchHint,
            prefixIcon: const Icon(Icons.search_rounded),
            suffixIcon: _query.isEmpty
                ? null
                : IconButton(
                    tooltip: AppLocalizations.of(context).f2ClearSearch,
                    icon: const Icon(Icons.close_rounded),
                    onPressed: () {
                      _searchCtrl.clear();
                      setState(() => _query = '');
                    }),
            border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(Radii.md)),
          ),
        ),
      ),
      UnseenCategoryBar(
        selected: _cat,
        showWishlist: _showWishlist,
        onSelect: (c) => setState(() {
          _cat = c;
          _showWishlist = false;
        }),
        onToggleWishlist: () => setState(() => _showWishlist = !_showWishlist),
        catLabel: (c) => _catLabel(t, c),
      ),
      const SizedBox(height: Gap.sm),
      Expanded(child: _list(t, results)),
    ]);
  }

  /// design-1-batch-c: the source line and the "no location" note were two
  /// full-width coloured bands (about a quarter of the screen before the
  /// search box); now one small rounded panel, both lines kept.
  Widget _infoPanel(AppLocalizations t) {
    final ds = Theme.of(context).colorScheme.ds;
    final tx = Theme.of(context).textTheme;
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.fromLTRB(Gap.md, Gap.sm, Gap.md, 0),
      padding: const EdgeInsets.fromLTRB(Gap.md, Gap.sm, Gap.xs, Gap.sm),
      decoration: BoxDecoration(
        color: ds.cardAlt,
        borderRadius: BorderRadius.circular(DsRadius.card),
        border: Border.all(color: ds.border),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Padding(
            padding: const EdgeInsets.only(top: 2),
            child: Icon(Icons.travel_explore_rounded, size: 16, color: ds.primaryInk),
          ),
          const SizedBox(width: Gap.sm),
          Expanded(
            child: Text(_attribution ?? t.unseenAttribution,
                style: tx.bodySmall?.copyWith(color: ds.text)),
          ),
        ]),
        if (_permNeeded)
          Row(children: [
            Icon(Icons.location_off_rounded, size: 16, color: Brand.warnInk(context)),
            const SizedBox(width: Gap.sm),
            Expanded(
              child: Text(t.unseenLocationBanner,
                  style: tx.bodySmall?.copyWith(color: ds.text)),
            ),
            TextButton(
                onPressed: () async {
                  await _locate();
                  if (mounted) setState(() {});
                },
                child: Text(t.unseenEnable)),
          ]),
      ]),
    );
  }

  Widget _list(AppLocalizations t, List<Destination> results) {
    final month = DateTime.now().month;
    final seasonal = seasonalFor(month)
        .where((d) => !_saved.contains(d.id))
        .take(3)
        .toList();

    if (results.isEmpty) {
      return ListView(shrinkWrap: true, padding: const EdgeInsets.all(Gap.lg), children: [DsEmptyState(icon: _showWishlist ? Icons.bookmark_border_rounded : Icons.search_off_rounded, title: _showWishlist ? t.unseenNoWishlist : t.nothingFound, benefit: _showWishlist ? t.unseenNoWishlistHint : t.lifebarUwNoMatchHint, actionLabel: _showWishlist ? t.lifebarUwBrowseAll : t.lifebarClearFilters, onAction: () {
            _searchCtrl.clear();
            setState(() {
              _query = '';
              _cat = null;
              _division = null;
              _showWishlist = false;
            });
          })]);
    }

    // e2e-27-34: with a division picked, "in season now" listed places from
    // OTHER divisions above the filtered list -> extras only when unfiltered
    final showExtras = !_showWishlist && _query.isEmpty && _cat == null && _division == null;
    return ListView(
      padding: withNavBarInset(context, const EdgeInsets.fromLTRB(Gap.md, 0, Gap.md, Gap.lg)),
      children: [
        if (showExtras && seasonal.isNotEmpty) ...[
          _sectionHeader(Icons.wb_sunny_rounded, t.unseenSeasonalNow),
          for (final d in seasonal) _card(t, d),
          const SizedBox(height: Gap.sm),
        ],
        if (showExtras) ...[
          _sectionHeader(Icons.map_rounded, t.unseenTripIdeas),
          for (final trip in kTripIdeas) _tripCard(t, trip),
          const SizedBox(height: Gap.sm),
          _sectionHeader(Icons.explore_rounded, t.unseenDestinations),
        ],
        for (final d in results)
          if (!(showExtras && seasonal.any((s) => s.id == d.id))) _card(t, d),
      ],
    );
  }

  Widget _sectionHeader(IconData icon, String label) {
    final scheme = Theme.of(context).colorScheme;
    return Padding(
      padding: const EdgeInsets.fromLTRB(Gap.xxs, Gap.md, 0, Gap.sm),
      child: Row(children: [
        Icon(icon, size: 18, color: scheme.primary),
        const SizedBox(width: Gap.sm),
        Expanded(
          child: Text(label,
              style: AType.titleMedium.copyWith(fontWeight: FontWeight.w700)),
        ),
      ]),
    );
  }

  Widget _card(AppLocalizations t, Destination d) => UnseenCard(
        dest: d,
        divisionLabel: _divLabel(t, d.division),
        catLabel: _catLabel(t, d.cat),
        seasonLabel: _seasonLabel(t, d.season),
        distanceMeters: _distOf(d),
        saved: _saved.contains(d.id),
        onToggleSave: () => _toggleSave(d),
        onDirections: () => _openDirections(d),
        onShare: () => _shareDest(d),
      );

  Widget _tripCard(AppLocalizations t, TripIdea trip) {
    final scheme = Theme.of(context).colorScheme;
    final meta = catMeta(trip.cat);
    final stops = trip.stops();
    final bnUi = Localizations.localeOf(context).languageCode == 'bn'; // lifebar
    final (lo, hi) = trip.approxCost();
    return Padding(padding: const EdgeInsets.only(bottom: Gap.sm), child: DsCard(padding: EdgeInsets.zero, child: ExpansionTile(
        leading: CircleAvatar(
          backgroundColor: meta.tint.withValues(alpha: 0.16),
          child: Icon(meta.icon, color: meta.tint, size: 20),
        ),
        title: Text(stops.map((s) => uwText(t, s, bnUi).name).join(' → '),
            maxLines: 2,
            overflow: TextOverflow.ellipsis,
            style: AType.bodyMedium.copyWith(fontWeight: FontWeight.w600)),
        subtitle: Text(
            '${t.unseenTripDays(toLocalDigits('${trip.days}', bnUi))}  •  ${t.unseenApproxCost}: ${t.unseenCostRange(uwMoney(lo, bnUi), uwMoney(hi, bnUi))}',
            style: AType.bodySmall.copyWith(color: scheme.ds.muted)),
        childrenPadding: const EdgeInsets.fromLTRB(Gap.lg, 0, Gap.md, Gap.sm),
        children: [
          for (final s in stops)
            ListTile(
              dense: true,
              contentPadding: EdgeInsets.zero,
              leading: Icon(catMeta(s.cat).icon,
                  size: 18, color: catMeta(s.cat).tint),
              title: Text(uwText(t, s, bnUi).name, style: AType.bodyMedium),
              subtitle: Text('${uwText(t, s, bnUi).best}  •  ${s.source.label}',
                  style:
                      AType.labelSmall.copyWith(color: scheme.ds.muted)),
            ),
          Align(
            alignment: Alignment.centerLeft,
            child: Text(t.unseenApproxNote,
                style: AType.labelSmall.copyWith(color: scheme.ds.muted)),
          ),
        ],
      )));
  }
}

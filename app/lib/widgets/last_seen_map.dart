import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:provider/provider.dart';

import '../ds/ds.dart';
import '../l10n/app_localizations.dart';
import '../state.dart';
import '../theme.dart';
import '../vehicle/route_canvas.dart';
import '../vehicle/veh_map.dart';

/// design2-1215 — a SMALL map of a lost phone's last known location (and its
/// recent trail), right on the lost-phone card. It reuses the app's map
/// approach (VehMapConfig from the server: real street tiles when a provider
/// is configured, else the tile-free RouteCanvas — never a map key in the
/// app). Tapping it opens [LastSeenMapScreen]: the same map full screen,
/// movable, with "Open in Maps" for turn-by-turn. Never a fake pin: it is
/// only built when the server sent a real lat/lng.
class LastSeenMap extends StatefulWidget {
  final double lat, lng;
  final List<GeoPt> trail;

  /// The screen title and the "last seen ..." line under the full map.
  final String title;
  final String whenText;

  /// Hands the point to the phone's own maps app.
  final VoidCallback onOpenMaps;

  /// Tests / gallery: skip the server lookup.
  final VehMapConfig? config;
  final double height;

  const LastSeenMap({
    super.key,
    required this.lat,
    required this.lng,
    this.trail = const [],
    required this.title,
    this.whenText = '',
    required this.onOpenMaps,
    this.config,
    this.height = 160,
  });

  /// Tests / gallery seams: a tile config and offline tiles. Never set in
  /// the shipped app.
  static VehMapConfig? debugConfig;
  static TileProvider? debugTileProvider;

  @override
  State<LastSeenMap> createState() => _LastSeenMapState();
}

class _LastSeenMapState extends State<LastSeenMap> {
  VehMapConfig _cfg = const VehMapConfig();

  @override
  void initState() {
    super.initState();
    final fixed = widget.config ?? LastSeenMap.debugConfig;
    if (fixed != null) {
      _cfg = fixed;
    } else {
      _loadCfg();
    }
  }

  Future<void> _loadCfg() async {
    try {
      final c = await VehMapConfig.load(context.read<AppState>().api); // never throws
      if (mounted) setState(() => _cfg = c);
    } catch (_) {
      // best-effort: no AppState (a preview) -> the tile-free canvas stays
    }
  }

  void _open() {
    Navigator.of(context).push(MaterialPageRoute(
        builder: (_) => LastSeenMapScreen(
              lat: widget.lat,
              lng: widget.lng,
              trail: widget.trail,
              title: widget.title,
              whenText: widget.whenText,
              onOpenMaps: widget.onOpenMaps,
              config: _cfg,
            )));
  }

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final tk = DsTokens.of(context);
    return Semantics(
      button: true,
      label: '${t.lsmMapLabel}. ${t.lsmTapHint}',
      child: ExcludeSemantics(
        child: InkWell(
          key: const ValueKey('lsm-preview'),
          borderRadius: BorderRadius.circular(Radii.md),
          onTap: _open,
          child: SizedBox(
            // large text: a taller box so the hint chip never hides the map
            height: widget.height *
                (MediaQuery.textScalerOf(context).scale(10) / 10).clamp(1.0, 1.6),
            child: Stack(fit: StackFit.expand, children: [
              // the preview never pans or zooms: the whole box is one tap
              IgnorePointer(
                child: LastSeenMapView(
                    lat: widget.lat, lng: widget.lng, trail: widget.trail, config: _cfg),
              ),
              PositionedDirectional(
                start: Gap.sm,
                bottom: Gap.sm,
                end: Gap.xxl * 2,
                child: Align(
                  alignment: AlignmentDirectional.bottomStart,
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: Gap.sm, vertical: Gap.xs),
                    decoration: BoxDecoration(
                      color: tk.card,
                      borderRadius: BorderRadius.circular(Radii.pill),
                      border: Border.all(color: tk.border),
                    ),
                    child: Row(mainAxisSize: MainAxisSize.min, children: [
                      Icon(Icons.open_in_full_rounded, size: 16, color: tk.primaryInk),
                      const SizedBox(width: Gap.xs),
                      Flexible(
                        child: Text(t.lsmTapHint,
                            style: Theme.of(context)
                                .textTheme
                                .labelMedium
                                ?.copyWith(color: tk.text)),
                      ),
                    ]),
                  ),
                ),
              ),
            ]),
          ),
        ),
      ),
    );
  }
}

/// The map itself (preview and full screen share it).
class LastSeenMapView extends StatelessWidget {
  final double lat, lng;
  final List<GeoPt> trail;
  final VehMapConfig config;
  final bool interactive;
  const LastSeenMapView({
    super.key,
    required this.lat,
    required this.lng,
    this.trail = const [],
    required this.config,
    this.interactive = false,
  });

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final tk = DsTokens.of(context);
    final here = GeoPt(lat, lng);
    if (!config.hasTiles) {
      return RouteCanvas(
          key: const ValueKey('lsm-canvas'),
          route: trail,
          live: here,
          semanticsLabel: t.lsmMapLabel);
    }
    final pts = [for (final p in trail) LatLng(p.lat, p.lng)];
    final all = <LatLng>[...pts, LatLng(lat, lng)];
    return ClipRRect(
      key: const ValueKey('lsm-tiles'),
      borderRadius: BorderRadius.circular(Radii.md),
      child: FlutterMap(
        options: MapOptions(
          initialCenter: LatLng(lat, lng),
          initialZoom: 15,
          initialCameraFit: all.length >= 2
              ? CameraFit.coordinates(
                  coordinates: all, padding: const EdgeInsets.all(36), maxZoom: 16)
              : null,
          maxZoom: config.maxZoom.toDouble(),
          minZoom: 3,
          backgroundColor: tk.cardHighest,
          interactionOptions: InteractionOptions(
              flags: interactive
                  ? InteractiveFlag.all & ~InteractiveFlag.rotate
                  : InteractiveFlag.none),
        ),
        children: [
          TileLayer(
            urlTemplate: config.tileUrl,
            maxZoom: config.maxZoom.toDouble(),
            userAgentPackageName: config.userAgentPackage,
            tileProvider: LastSeenMap.debugTileProvider ?? VehMap.debugTileProvider,
          ),
          if (pts.length >= 2)
            PolylineLayer(polylines: [
              Polyline(points: all, color: tk.primary, strokeWidth: 4),
            ]),
          MarkerLayer(markers: [
            for (final p in pts)
              Marker(
                point: p,
                width: 12,
                height: 12,
                child: DecoratedBox(
                    decoration: BoxDecoration(
                        color: tk.primary,
                        shape: BoxShape.circle,
                        border: Border.all(color: tk.card, width: 2))),
              ),
            Marker(
              key: const ValueKey('lsm-pin'),
              point: LatLng(lat, lng),
              width: 44,
              height: 44,
              child: DecoratedBox(
                decoration: BoxDecoration(
                  color: tk.dangerFill,
                  shape: BoxShape.circle,
                  border: Border.all(color: tk.card, width: 3),
                ),
                child: Icon(Icons.smartphone_rounded, size: 22, color: tk.onDangerFill),
              ),
            ),
          ]),
          // OSM / provider credit, always visible (ODbL)
          Align(
            alignment: AlignmentDirectional.topEnd,
            child: Container(
              margin: const EdgeInsets.all(Gap.xs),
              padding: const EdgeInsets.symmetric(horizontal: Gap.xs, vertical: 2),
              decoration: BoxDecoration(
                  color: tk.card, borderRadius: BorderRadius.circular(Radii.xs)),
              child: Text(config.attribution,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: Theme.of(context).textTheme.labelSmall?.copyWith(color: tk.text)),
            ),
          ),
        ],
      ),
    );
  }
}

/// Full-screen map of the last known location: movable map, when it was
/// seen, and ONE button to hand the point to the phone's maps app.
class LastSeenMapScreen extends StatelessWidget {
  final double lat, lng;
  final List<GeoPt> trail;
  final String title;
  final String whenText;
  final VoidCallback onOpenMaps;
  final VehMapConfig config;
  const LastSeenMapScreen({
    super.key,
    required this.lat,
    required this.lng,
    this.trail = const [],
    required this.title,
    this.whenText = '',
    required this.onOpenMaps,
    required this.config,
  });

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return Scaffold(
      key: const ValueKey('lsm-full'),
      appBar: AppBar(title: Text(title)),
      body: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Expanded(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(Gap.md, Gap.sm, Gap.md, 0),
            child: LastSeenMapView(
                lat: lat, lng: lng, trail: trail, config: config, interactive: true),
          ),
        ),
        SafeArea(
          top: false,
          child: Padding(
            padding: const EdgeInsets.all(Gap.md),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              if (whenText.isNotEmpty)
                Padding(
                  padding: const EdgeInsets.only(bottom: Gap.sm),
                  child: Text(whenText, style: Theme.of(context).textTheme.bodyMedium),
                ),
              if (trail.length >= 2)
                Padding(
                  padding: const EdgeInsets.only(bottom: Gap.sm),
                  child: Text(t.lsmTrailNote, style: Theme.of(context).textTheme.bodySmall),
                ),
              DsButton(
                key: const ValueKey('lsm-open-maps'),
                expand: true,
                icon: Icons.map_rounded,
                label: t.lsmOpenMapsApp,
                onPressed: onOpenMaps,
              ),
            ]),
          ),
        ),
      ]),
    );
  }
}

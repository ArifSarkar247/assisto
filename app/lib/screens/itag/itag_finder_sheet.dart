// theft-tag (14 Dec): "Find nearby" sheet — a warmer/colder meter for an
// out-of-reach tag (the Tile/AirTag "getting closer" idea on a ৳327 iTag).
// Short scans spaced 6.5 s apart (Android allows only 5 scan starts in
// 30 s); stops by itself after 3 minutes to save battery. Nothing leaves
// the phone.
import 'dart:async';

import 'package:flutter/material.dart';

import '../../ds/ds.dart';
import '../../itag/itag_controller.dart';
import '../../itag/itag_finder.dart';
import '../../itag/itag_store.dart';
import '../../l10n/app_localizations.dart';

class ItagFinderSheet extends StatefulWidget {
  const ItagFinderSheet({
    super.key,
    required this.controller,
    required this.tag,
    this.scanFor = const Duration(seconds: 4),
    this.restFor = const Duration(milliseconds: 2500),
    this.maxFor = const Duration(minutes: 3),
  });

  final ItagController controller;
  final ItagTag tag;
  final Duration scanFor;
  final Duration restFor;
  final Duration maxFor;

  @override
  State<ItagFinderSheet> createState() => _ItagFinderSheetState();
}

class _ItagFinderSheetState extends State<ItagFinderSheet> {
  final ItagFinderState _s = ItagFinderState();
  bool _running = false;
  bool _paused = false;
  bool _alive = true;
  int _gen = 0;

  @override
  void initState() {
    super.initState();
    _start();
  }

  @override
  void dispose() {
    _alive = false;
    super.dispose();
  }

  Future<void> _start() async {
    final gen = ++_gen;
    // rounds, not wall-clock time: one round = one scan + one rest
    final per = (widget.scanFor + widget.restFor).inMilliseconds;
    final rounds = per <= 0 ? 1 : (widget.maxFor.inMilliseconds / per).ceil().clamp(1, 1000);
    var round = 0;
    setState(() {
      _running = true;
      _paused = false;
    });
    while (_alive && gen == _gen) {
      int? rssi;
      try {
        final l = await widget.controller.platform.scan(duration: widget.scanFor);
        for (final f in l) {
          if (f.address == widget.tag.address) rssi = f.rssi;
        }
      } catch (_) {
        rssi = null; // a failed scan counts as "not seen" — never a crash
      }
      if (!_alive || gen != _gen) return;
      setState(() => _s.add(rssi));
      if (++round >= rounds) break;
      await Future<void>.delayed(widget.restFor);
    }
    if (_alive && gen == _gen) {
      setState(() {
        _running = false;
        _paused = true;
      });
    }
  }

  String _label(AppLocalizations t) => switch (_s.near) {
        ItagNear.notFound => _s.readings == 0 ? t.itgScanning : t.itgFinderNotFound,
        ItagNear.far => t.itgFinderFar,
        ItagNear.near => t.itgFinderNear,
        ItagNear.close => t.itgFinderClose,
        ItagNear.veryClose => t.itgFinderVeryClose,
      };

  String? _trend(AppLocalizations t) => switch (_s.trend) {
        ItagTrend.closer => t.itgFinderCloser,
        ItagTrend.farther => t.itgFinderFarther,
        ItagTrend.steady => t.itgFinderSteady,
        ItagTrend.none => null,
      };

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final d = DsTokens.of(context);
    final text = Theme.of(context).textTheme;
    final off = widget.controller.radioOff;
    final bars = _s.bars;
    final hot = bars >= 3;
    final trend = _trend(t);
    return SafeArea(
      child: Padding(
        padding: const EdgeInsets.all(Gap.lg),
        child: SingleChildScrollView(
          child: Column(
            key: const Key('itag-finder'),
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              DsSheetHeader(t.itgFinderTitle(widget.tag.name), subtitle: t.itgFinderTip),
              const SizedBox(height: Gap.lg),
              if (off)
                Text(t.itgBtOff, key: const Key('itag-finder-off'), style: text.bodyLarge)
              else ...[
                Semantics(
                  label: _label(t),
                  child: Row(
                    key: const Key('itag-finder-meter'),
                    mainAxisAlignment: MainAxisAlignment.center,
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      for (var i = 0; i < 4; i++)
                        Container(
                          width: 28,
                          height: 18.0 + i * 14,
                          margin: const EdgeInsets.symmetric(horizontal: 5),
                          decoration: BoxDecoration(
                            color: i < bars
                                ? (hot ? d.successInk : d.primary)
                                : d.border,
                            borderRadius: BorderRadius.circular(6),
                          ),
                        ),
                    ],
                  ),
                ),
                const SizedBox(height: Gap.md),
                Text(_label(t),
                    key: const Key('itag-finder-level'),
                    textAlign: TextAlign.center,
                    style: text.titleMedium),
                if (trend != null) ...[
                  const SizedBox(height: Gap.xs),
                  Text(trend,
                      key: const Key('itag-finder-trend'),
                      textAlign: TextAlign.center,
                      style: text.bodyMedium?.copyWith(
                          color: _s.trend == ItagTrend.closer ? d.successInk : d.muted)),
                ],
                if (_running) ...[
                  const SizedBox(height: Gap.md),
                  const LinearProgressIndicator(minHeight: 3),
                ],
                if (_paused) ...[
                  const SizedBox(height: Gap.md),
                  Text(t.itgFinderPaused,
                      key: const Key('itag-finder-paused'),
                      textAlign: TextAlign.center,
                      style: text.bodyMedium?.copyWith(color: d.muted)),
                ],
              ],
              const SizedBox(height: Gap.lg),
              if (_s.near != ItagNear.notFound && !off)
                DsButton(
                  buttonKey: const Key('itag-finder-ring'),
                  label: t.itgFinderRing,
                  icon: Icons.volume_up_rounded,
                  expand: true,
                  onPressed: () => Navigator.pop(context, true),
                ),
              if (_paused && !off) ...[
                const SizedBox(height: Gap.sm),
                DsButton.secondary(
                  buttonKey: const Key('itag-finder-again'),
                  label: t.itgScanAgain,
                  icon: Icons.refresh_rounded,
                  expand: true,
                  onPressed: () => unawaited(_start()),
                ),
              ],
              const SizedBox(height: Gap.md),
              Text(t.itgFinderHonest,
                  style: text.bodySmall?.copyWith(color: d.muted)),
            ],
          ),
        ),
      ),
    );
  }
}

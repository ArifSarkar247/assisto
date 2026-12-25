/// quranshikhi — LETTER TRACING (the teaching engine declares `write: trace`
/// for new scripts; this is the widget). The letter is drawn large and faint
/// in the Amiri Quran font; the learner traces it with a finger. The phone
/// measures how much of the letter the finger covered (coverage) and how much
/// of the finger's path stayed on the letter (precision) on a small grid made
/// from the same glyph, and sends {trace: 0-100, strokes: n} to the server,
/// which records it (pass = 70). Honest scope: this measures tracing on the
/// screen, not stroke order or handwriting.
library;

import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';

import '../../../../ds/ds.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme.dart';

const String kQsArabicFont = 'AmiriQuran';

/// Grid side used to measure tracing (cells).
const int kQsTraceGrid = 72;

/// Tests replace the glyph mask (a [kQsTraceGrid]² list of "letter here").
@visibleForTesting
Future<List<bool>> Function(String glyph)? debugQsTraceMask;

class QsTraceResult {
  final int pct;
  final int strokes;
  final double coverage;
  final double precision;
  const QsTraceResult(this.pct, this.strokes, this.coverage, this.precision);
  Map<String, dynamic> toJson() => {'trace': pct, 'strokes': strokes};
}

/// Lays [glyph] out centred in a [box]×[box] square — the SAME layout is used
/// for the faint guide on screen and for the measuring grid.
(TextPainter, Offset) qsGlyphLayout(String glyph, double box, Color color) {
  TextPainter make(double size) => TextPainter(
    text: TextSpan(
      text: glyph,
      style: AType.bodyLarge.copyWith(fontFamily: kQsArabicFont, fontSize: size, color: color, height: 1.0),
    ),
    textDirection: TextDirection.rtl,
    textAlign: TextAlign.center,
  )..layout();
  var size = box * 0.62;
  var tp = make(size);
  final fit = math.min((box * 0.88) / math.max(tp.width, 1), (box * 0.92) / math.max(tp.height, 1));
  if (fit < 1) {
    size *= fit;
    tp = make(size);
  }
  return (tp, Offset((box - tp.width) / 2, (box - tp.height) / 2));
}

Future<List<bool>> qsGlyphMask(String glyph) async {
  final f = debugQsTraceMask;
  if (f != null) return f(glyph);
  const n = kQsTraceGrid;
  final rec = ui.PictureRecorder();
  final canvas = Canvas(rec);
  final (tp, off) = qsGlyphLayout(glyph, n.toDouble(), Colors.black);
  tp.paint(canvas, off);
  final img = await rec.endRecording().toImage(n, n);
  final data = await img.toByteData(format: ui.ImageByteFormat.rawRgba);
  img.dispose();
  final out = List<bool>.filled(n * n, false);
  if (data == null) return out;
  for (var i = 0; i < n * n; i++) {
    out[i] = data.getUint8(i * 4 + 3) > 60;
  }
  return out;
}

/// Pure scoring (unit-tested): [mask] = glyph cells, [points] = finger points
/// already in grid units. A point "covers" glyph cells within [radius] cells;
/// precision allows the same tolerance around the glyph.
QsTraceResult qsScoreTrace(List<bool> mask, List<List<Offset>> strokes, {int n = kQsTraceGrid, int radius = 3}) {
  final glyph = mask.where((x) => x).length;
  final pts = [for (final s in strokes) ...s];
  if (glyph == 0 || pts.isEmpty) return QsTraceResult(0, strokes.where((s) => s.isNotEmpty).length, 0, 0);
  final touched = List<bool>.filled(n * n, false);
  for (final p in pts) {
    final cx = p.dx.round(), cy = p.dy.round();
    for (var dy = -radius; dy <= radius; dy++) {
      for (var dx = -radius; dx <= radius; dx++) {
        if (dx * dx + dy * dy > radius * radius) continue;
        final x = cx + dx, y = cy + dy;
        if (x < 0 || y < 0 || x >= n || y >= n) continue;
        touched[y * n + x] = true;
      }
    }
  }
  var covered = 0;
  for (var i = 0; i < n * n; i++) {
    if (mask[i] && touched[i]) covered++;
  }
  bool nearGlyph(Offset p) {
    final cx = p.dx.round(), cy = p.dy.round();
    for (var dy = -radius; dy <= radius; dy++) {
      for (var dx = -radius; dx <= radius; dx++) {
        final x = cx + dx, y = cy + dy;
        if (x < 0 || y < 0 || x >= n || y >= n) continue;
        if (mask[y * n + x]) return true;
      }
    }
    return false;
  }

  final onGlyph = pts.where(nearGlyph).length;
  final coverage = covered / glyph;
  final precision = onGlyph / pts.length;
  // 85 % of the letter covered = full marks; scribbling off the letter costs.
  final c = math.min(1.0, coverage / 0.85);
  final pfac = precision >= 0.75 ? 1.0 : precision / 0.75;
  final pct = (100 * c * pfac).round().clamp(0, 100);
  return QsTraceResult(pct, strokes.where((s) => s.isNotEmpty).length, coverage, precision);
}

/// The tracing pad. [onResult] gets the measured result when the learner taps
/// Check; the caller sends it to the server.
class QsTracePad extends StatefulWidget {
  final String glyph;
  final ValueChanged<QsTraceResult> onResult;
  final bool busy;
  final int passPct;
  const QsTracePad({super.key, required this.glyph, required this.onResult, this.busy = false, this.passPct = 70});

  @override
  State<QsTracePad> createState() => QsTracePadState();
}

class QsTracePadState extends State<QsTracePad> {
  final List<List<Offset>> _strokes = [];
  double _side = 0;
  QsTraceResult? _last;
  bool _measuring = false;

  /// Test hook: draw a stroke in pad coordinates.
  @visibleForTesting
  void debugAddStroke(List<Offset> pts) => setState(() => _strokes.add(List.of(pts)));

  void _clear() => setState(() {
    _strokes.clear();
    _last = null;
  });

  Future<void> _check() async {
    if (_side <= 0) return;
    setState(() => _measuring = true);
    final mask = await qsGlyphMask(widget.glyph);
    final k = kQsTraceGrid / _side;
    final grid = [
      for (final s in _strokes) [for (final p in s) Offset(p.dx * k, p.dy * k)],
    ];
    final r = qsScoreTrace(mask, grid);
    if (!mounted) return;
    setState(() {
      _last = r;
      _measuring = false;
    });
    widget.onResult(r);
  }

  @override
  Widget build(BuildContext context) {
    final tr = AppLocalizations.of(context);
    final t = Theme.of(context).colorScheme.ds;
    final last = _last;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(tr.qsTraceHint, style: AType.bodyMedium.copyWith(color: t.text)),
        const SizedBox(height: Gap.sm),
        LayoutBuilder(
          builder: (context, c) {
            final side = math.min(c.maxWidth, 280.0);
            _side = side;
            return Center(
              child: Semantics(
                label: tr.qsTracePadLabel(widget.glyph),
                child: Container(
                  key: const Key('qs-trace-pad'),
                  width: side,
                  height: side,
                  decoration: BoxDecoration(
                    color: t.cardAlt,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: t.border),
                  ),
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(16),
                    // the pad wins the finger at once — tracing never scrolls the card
                    child: RawGestureDetector(
                      behavior: HitTestBehavior.opaque,
                      gestures: {
                        _EagerPan: GestureRecognizerFactoryWithHandlers<_EagerPan>(_EagerPan.new, (r) {
                          r.onStart = (d) {
                            setState(() => _strokes.add([d.localPosition]));
                          };
                          r.onUpdate = (d) {
                            setState(() {
                              if (_strokes.isEmpty) _strokes.add([]);
                              _strokes.last.add(d.localPosition);
                            });
                          };
                        }),
                      },
                      child: CustomPaint(
                        size: Size(side, side),
                        painter: _TracePainter(
                          glyph: widget.glyph,
                          strokes: _strokes,
                          guide: t.muted.withValues(alpha: 0.28),
                          ink: t.primary,
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            );
          },
        ),
        const SizedBox(height: Gap.sm),
        Row(
          children: [
            Expanded(
              child: DsButton.secondary(
                key: const Key('qs-trace-clear'),
                label: tr.qsTraceClear,
                icon: Icons.refresh_rounded,
                onPressed: _strokes.isEmpty ? null : _clear,
              ),
            ),
            const SizedBox(width: Gap.sm),
            Expanded(
              child: DsButton(
                key: const Key('qs-trace-check'),
                label: tr.ltCheck,
                icon: Icons.check_rounded,
                busy: widget.busy || _measuring,
                onPressed: _strokes.isEmpty ? null : _check,
              ),
            ),
          ],
        ),
        if (last != null) ...[
          const SizedBox(height: Gap.sm),
          Row(
            children: [
              Icon(
                last.pct >= widget.passPct ? Icons.check_circle_rounded : Icons.gesture_rounded,
                color: Brand.onTint(context, last.pct >= widget.passPct ? Brand.success : Brand.warning),
              ),
              const SizedBox(width: Gap.xs),
              Expanded(
                child: Text(
                  last.pct >= widget.passPct ? tr.qsTraceGood('${last.pct}') : tr.qsTraceAgain('${last.pct}'),
                  key: const Key('qs-trace-result'),
                  style: AType.bodyMedium.copyWith(color: t.text),
                ),
              ),
            ],
          ),
        ],
        const SizedBox(height: Gap.xs),
        Text(tr.qsTraceScope, style: AType.bodySmall.copyWith(color: t.muted)),
      ],
    );
  }
}

/// A pan that claims the pointer as soon as it touches the pad, so the
/// surrounding list never steals a tracing stroke.
class _EagerPan extends PanGestureRecognizer {
  @override
  void addAllowedPointer(PointerDownEvent event) {
    super.addAllowedPointer(event);
    resolve(GestureDisposition.accepted);
  }
}

class _TracePainter extends CustomPainter {
  final String glyph;
  final List<List<Offset>> strokes;
  final Color guide;
  final Color ink;
  _TracePainter({required this.glyph, required this.strokes, required this.guide, required this.ink});

  @override
  void paint(Canvas canvas, Size size) {
    final (tp, off) = qsGlyphLayout(glyph, size.width, guide);
    tp.paint(canvas, off);
    final paint = Paint()
      ..color = ink
      ..strokeWidth = size.width / 22
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round
      ..style = PaintingStyle.stroke;
    for (final s in strokes) {
      if (s.isEmpty) continue;
      if (s.length == 1) {
        canvas.drawCircle(s.first, paint.strokeWidth / 2, paint..style = PaintingStyle.fill);
        paint.style = PaintingStyle.stroke;
        continue;
      }
      final path = Path()..moveTo(s.first.dx, s.first.dy);
      for (final p in s.skip(1)) {
        path.lineTo(p.dx, p.dy);
      }
      canvas.drawPath(path, paint);
    }
  }

  @override
  bool shouldRepaint(covariant _TracePainter old) => true;
}

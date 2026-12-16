// Assisto Share — a tiny line chart from the server's price points (no chart
// package: one CustomPainter). Optional entry / stop / target guide lines.
import 'package:flutter/material.dart';

import '../theme.dart';

class ShareSparkline extends StatelessWidget {
  final List<double> points;
  final double? entry;
  final double? stop;
  final double? target;
  final Color line;
  final String semanticLabel;
  const ShareSparkline({
    super.key,
    required this.points,
    required this.line,
    required this.semanticLabel,
    this.entry,
    this.stop,
    this.target,
  });

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Semantics(
      label: semanticLabel,
      image: true,
      child: SizedBox(
        height: 96,
        width: double.infinity,
        child: CustomPaint(
          painter: ShareSparkPainter(
            points: points,
            line: line,
            grid: scheme.outlineVariant,
            entry: entry,
            stop: stop,
            target: target,
            stopColor: scheme.error,
            targetColor: Brand.success,
          ),
        ),
      ),
    );
  }
}

class ShareSparkPainter extends CustomPainter {
  final List<double> points;
  final Color line;
  final Color grid;
  final double? entry;
  final double? stop;
  final double? target;
  final Color stopColor;
  final Color targetColor;
  final Color entryColor;
  ShareSparkPainter({
    this.entryColor = Brand.blue,
    required this.points,
    required this.line,
    required this.grid,
    required this.stopColor,
    required this.targetColor,
    this.entry,
    this.stop,
    this.target,
  });

  @override
  void paint(Canvas canvas, Size size) {
    if (points.length < 2 || size.width <= 0 || size.height <= 0) return;
    var lo = points.reduce((a, b) => a < b ? a : b);
    var hi = points.reduce((a, b) => a > b ? a : b);
    for (final g in [entry, stop, target]) {
      if (g == null) continue;
      if (g < lo) lo = g;
      if (g > hi) hi = g;
    }
    if (hi - lo < 1e-9) {
      hi += 1;
      lo -= 1;
    }
    const pad = 6.0;
    final h = size.height - pad * 2;
    double y(double v) => pad + h - (v - lo) / (hi - lo) * h;
    final dx = size.width / (points.length - 1);

    void guide(double? v, Color c) {
      if (v == null) return;
      final p = Paint()
        ..color = c.withValues(alpha: 0.7)
        ..strokeWidth = 1;
      final yy = y(v);
      for (var x = 0.0; x < size.width; x += 8) {
        canvas.drawLine(Offset(x, yy), Offset((x + 4).clamp(0, size.width), yy), p);
      }
    }

    guide(target, targetColor);
    guide(entry, entryColor);
    guide(stop, stopColor);

    final path = Path()..moveTo(0, y(points.first));
    for (var i = 1; i < points.length; i++) {
      path.lineTo(dx * i, y(points[i]));
    }
    final fill = Path.from(path)
      ..lineTo(size.width, size.height)
      ..lineTo(0, size.height)
      ..close();
    canvas.drawPath(
        fill,
        Paint()
          ..shader = LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [line.withValues(alpha: 0.22), line.withValues(alpha: 0.0)],
          ).createShader(Offset.zero & size));
    canvas.drawPath(
        path,
        Paint()
          ..color = line
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2
          ..strokeJoin = StrokeJoin.round
          ..strokeCap = StrokeCap.round);
    canvas.drawCircle(Offset(size.width, y(points.last)), 3, Paint()..color = line);
  }

  @override
  bool shouldRepaint(ShareSparkPainter old) =>
      old.points != points || old.line != line || old.entry != entry ||
      old.stop != stop || old.target != target;
}

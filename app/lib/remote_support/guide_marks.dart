import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../theme.dart' show Brand;
import 'remote_call_bridge.dart' show GuideMark;

/// remote support (mockup 04): the helper's marks — a red ARROW pointing at
/// (x, y) from the lower right, a red CIRCLE around it, or a TAP ring — drawn
/// over her screen picture (helper) and over her own call screen / PiP
/// window (her). x, y are fractions of HER screen, so any phone size works.
/// Pure drawing: nothing here can touch or tap anything.
class GuideMarksLayer extends StatelessWidget {
  const GuideMarksLayer({super.key, required this.marks, this.color});
  final List<GuideMark> marks;
  final Color? color;

  static const Color red = Brand.danger;

  @override
  Widget build(BuildContext context) => IgnorePointer(
    child: CustomPaint(
      key: const Key('rs-marks'),
      painter: _MarksPainter(List.of(marks), color ?? red),
      size: Size.infinite,
    ),
  );
}

class _MarksPainter extends CustomPainter {
  _MarksPainter(this.marks, this.color);
  final List<GuideMark> marks;
  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    final stroke = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round
      ..strokeWidth = math.max(3.0, size.shortestSide / 90);
    for (final m in marks) {
      final p = Offset(m.x * size.width, m.y * size.height);
      final r = size.shortestSide * 0.07;
      switch (m.kind) {
        case 'circle':
          canvas.drawOval(
            Rect.fromCenter(center: p, width: r * 4.2, height: r * 1.5),
            stroke,
          );
          break;
        case 'tap':
          canvas.drawCircle(p, r * 0.6, stroke);
          canvas.drawCircle(p, r * 0.15, Paint()..color = color);
          break;
        default: // arrow: from the lower right towards the point
          final len = r * 1.8;
          final tail = p + Offset(len, len);
          final tip = p + Offset(r * 0.25, r * 0.25);
          canvas.drawLine(tail, tip, stroke);
          final ang = math.atan2(tip.dy - tail.dy, tip.dx - tail.dx);
          final h = r * 0.6;
          for (final s in const [-0.5, 0.5]) {
            canvas.drawLine(
              tip,
              tip - Offset(math.cos(ang + s) * h, math.sin(ang + s) * h),
              stroke,
            );
          }
      }
    }
  }

  @override
  bool shouldRepaint(_MarksPainter old) =>
      old.color != color ||
      old.marks.length != marks.length ||
      !_same(old.marks, marks);

  static bool _same(List<GuideMark> a, List<GuideMark> b) {
    for (var i = 0; i < a.length; i++) {
      if (a[i].kind != b[i].kind || a[i].x != b[i].x || a[i].y != b[i].y) {
        return false;
      }
    }
    return true;
  }
}

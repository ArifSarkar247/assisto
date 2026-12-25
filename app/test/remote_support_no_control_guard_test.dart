// PERMANENT OWNER RULE (24 Dec, mockup 04 yes): remote support is ONLY
// "see screen + draw arrows + talk". NO phone control, NO input injection,
// NO Accessibility service — ever. This guard FAILS the build when any of
// them appears in the app code, the Android overlay (Kotlin / manifest
// edits), pubspec (an accessibility / input plugin) or the workflow's
// manifest edits (except the Play lists that FORBID / REMOVE them).
// The backend has its own guard (core.tests_remote_support.NoControlGuardTests).
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

const _bad = <String>[
  'AccessibilityService',
  'BIND_ACCESSIBILITY_SERVICE',
  'accessibilityservice',
  'accessibility_service',
  'flutter_accessibility_service',
  'dispatchGesture',
  'GestureDescription',
  'injectInputEvent',
  'INJECT_EVENTS',
  'performGlobalAction',
  'AccessibilityNodeInfo',
  'sendPointerSync',
  'sendKeyDownUpSync',
  'input tap',
  'input swipe',
  'input keyevent',
];

List<File> _files(String dir, List<String> exts) {
  final d = Directory(dir);
  if (!d.existsSync()) return const [];
  return d
      .listSync(recursive: true)
      .whereType<File>()
      .where((f) => exts.any((e) => f.path.endsWith(e)))
      .toList();
}

List<String> _scan(Iterable<File> files, {bool Function(String line)? allow}) {
  final hits = <String>[];
  for (final f in files) {
    final lines = f.readAsLinesSync();
    for (var i = 0; i < lines.length; i++) {
      final low = lines[i].toLowerCase();
      for (final b in _bad) {
        if (low.contains(b.toLowerCase()) &&
            !(allow?.call(lines[i]) ?? false)) {
          hits.add('${f.path}:${i + 1}: $b');
        }
      }
    }
  }
  return hits;
}

void main() {
  test('no Accessibility service / input injection in app code', () {
    final hits = _scan([
      ..._files('lib', ['.dart']),
      ..._files('android_overlay', [
        '.kt',
        '.java',
        '.xml',
        '.gradle',
        '.kts',
        '.pro',
      ]),
      File('pubspec.yaml'),
    ]);
    expect(hits, isEmpty, reason: hits.join('\n'));
  });

  test('the workflow never ADDS an Accessibility service to the manifest', () {
    final wf = File('../.github/workflows/android.yml');
    if (!wf.existsSync()) return; // app-only checkout
    final hits = _scan(
      [wf],
      allow: (line) {
        final t = line.trim();
        // the Play "forbidden permission" lists only FORBID / REMOVE it
        return t.startsWith('#') ||
            t.startsWith('for P in') ||
            t.contains('SYSTEM_ALERT_WINDOW BIND_ACCESSIBILITY_SERVICE') ||
            t.contains('tools:node="remove"');
      },
    );
    expect(hits, isEmpty, reason: hits.join('\n'));
  });

  test('remote support pages offer no control of any kind', () {
    final src = _files('lib/remote_support', [
      '.dart',
    ]).map((f) => f.readAsStringSync()).join('\n');
    expect(src, isNot(contains('/control')));
    expect(src, isNot(contains('control_allowed')));
    for (final f in ['lib/l10n/app_en.arb', 'lib/l10n/app_bn.arb']) {
      final arb = File(f).readAsStringSync();
      final rs = RegExp(r'"rs[A-Z][A-Za-z]*":\s*"([^"]*)"')
          .allMatches(arb)
          .map((m) => m.group(1)!.toLowerCase());
      for (final v in rs) {
        expect(
          v.contains('control your phone') || v.contains('take over'),
          isFalse,
          reason: v,
        );
      }
    }
  });

  test('foreground-app check uses Usage access, not Accessibility', () {
    final kt = File(
      'android_overlay/app/src/main/kotlin/com/assisto/assisto/calls/ForegroundAppChannel.kt',
    );
    expect(kt.existsSync(), isTrue);
    final s = kt.readAsStringSync();
    expect(s, contains('UsageStatsManager'));
    expect(s, isNot(contains('AccessibilityService')));
  });
}

// e2e-22-37: honest Photo Studio lines the emulator E2E needed.
import 'dart:async';
import 'dart:io' show SocketException;

import 'package:assisto/api.dart';
import 'package:assisto/photo_studio/ps_controller.dart';
import 'package:assisto/photo_studio/ps_models.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

void main() {
  test('only a request with no answer counts as offline', () {
    expect(psIsOffline(const SocketException('reset')), isTrue);
    expect(psIsOffline(TimeoutException('t')), isTrue);
    expect(psIsOffline(http.ClientException('closed')), isTrue);
    expect(psIsOffline(ApiException('no answer')), isTrue);
    expect(psIsOffline(ApiException('server', 500)), isFalse);
    expect(psIsOffline(ApiException('limit', 402)), isFalse);
    expect(psIsOffline(StateError('decode')), isFalse);
    expect(psIsOffline(Exception('x')), isFalse);
  });

  test('a job carries the server line (never the raw status word)', () {
    final j = PsJob.fromJson({
      'id': 7, 'feature': 'prompt_edit', 'status': 'failed',
      'message': 'The edit couldn\'t be done right now — no credits were used. Please try again.',
    });
    expect(j.message, contains('no credits were used'));
    expect(PsJob.fromJson({'id': 1, 'status': 'done'}).message, isEmpty);
  });
}

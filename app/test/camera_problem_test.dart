// cctv-d (owner order 029): a camera that cannot be shown says WHY and what
// to do (power / Wi-Fi, relink, the maker's cloud down, data cap …) from the
// server's existing codes — never the raw "Something went wrong (502)".
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/api.dart';
import 'package:assisto/cctv/camera_problem.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/watchman/cctv_playback_screen.dart' show PbProblem, pbProblemOf;
import 'package:assisto/screens/watchman/watchman_source.dart' show wmError;

ApiException _e(int status, Map<String, dynamic> body, {String msg = 'detail', String? reason}) =>
    ApiException(msg, status, null, reason, body);

void main() {
  final en = lookupAppLocalizations(const Locale('en'));
  final bn = lookupAppLocalizations(const Locale('bn'));

  test('the code is read from "error" (shop_views._err) when "reason" is empty', () {
    expect(cameraErrorCode(_e(402, {'error': 'relay_cap'})), 'relay_cap');
    expect(cameraErrorCode(_e(402, {'error': 'x'}, reason: 'credits')), 'credits');
    expect(cameraErrorCode(Exception('boom')), '');
  });

  test('each server code maps to one clear cause', () {
    final cases = <Object, CamProblem>{
      _e(409, {'error': 'device_offline', 'last_seen': 1}): CamProblem.offline,
      _e(502, {'error': 'vendor_offline'}): CamProblem.offline,
      _e(502, {'error': 'vendor_error', 'hint': 'offline'}): CamProblem.offline,
      _e(502, {'error': 'vendor_reauth'}): CamProblem.relink,
      _e(502, {'error': 'vendor_error', 'hint': 'reauth'}): CamProblem.relink,
      _e(502, {'error': 'vendor_network'}): CamProblem.cloudDown,
      _e(502, {'error': 'vendor_error'}): CamProblem.cloudDown,
      _e(402, {'error': 'relay_cap', 'pct': 100}): CamProblem.dataCap,
      _e(503, {'error': 'vendor_not_configured'}): CamProblem.notSetUp,
      _e(409, {'error': 'not_configured'}): CamProblem.notSetUp,
      _e(429, {'error': 'live_limit'}): CamProblem.liveLimit,
      _e(409, {'error': 'camera_disabled'}): CamProblem.disabled,
      _e(500, {}): CamProblem.server,
      TimeoutException('t'): CamProblem.network,
      _e(400, {'error': 'something_else'}): CamProblem.unknown,
    };
    cases.forEach((e, want) => expect(camProblemOf(e), want, reason: '$e'));
  });

  test('every cause has a bn + en line with a next step', () {
    for (final p in CamProblem.values.where((p) => p != CamProblem.unknown)) {
      for (final t in [en, bn]) {
        final s = camProblemText(t, p)!;
        expect(s.length, greaterThan(30), reason: '$p');
        expect(s.contains('Something went wrong'), isFalse);
      }
    }
    expect(camProblemText(en, CamProblem.unknown), isNull);
  });

  test('the raw client fallback never reaches the screen', () {
    final raw = ApiException('Something went wrong (502)', 400, null, null, null);
    expect(cameraFailText(en, raw, otherwise: 'fallback'), 'fallback');
    expect(wmError(raw), isNull);
    // a real server sentence for an unknown code is kept
    expect(cameraFailText(en, _e(400, {'error': 'odd'}, msg: 'Server says so'), otherwise: 'f'),
        'Server says so');
    expect(cameraFailText(en, _e(409, {'error': 'device_offline'}), otherwise: 'f'), en.cprOffline);
  });

  test('past recordings: offline / relink are named, not "check the internet"', () {
    expect(pbProblemOf(_e(502, {'error': 'vendor_offline'})), PbProblem.offline);
    expect(pbProblemOf(_e(502, {'error': 'vendor_reauth'})), PbProblem.revoked);
    expect(pbProblemOf(_e(402, {'error': 'relay_cap'})), PbProblem.cap);
  });
}

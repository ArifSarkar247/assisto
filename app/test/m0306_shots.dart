// merge-03-06 gallery states for test/screenshots_test.dart — the pages the
// owner approved on 24 Dec, to compare with owner_actions/mockups:
//   03_cctv_direct_scan / _channels / _result  -> cdr_scan / cdr_channels / cdr_result
//   06_legacy_inactivity / 06_legacy_nominee_view -> lgc_inactivity / lgc_nominee_view
// (+ lgc_inactivity_running: the "I'm here" banner while the ladder runs).
import 'package:flutter/material.dart';

import 'package:assisto/cctvdirect/direct_screens.dart';
import 'package:assisto/cctvdirect/direct_vault.dart';
import 'package:assisto/ipcam/lan_grid_logic.dart' show LanCam;
import 'package:assisto/legacy/legacy_screens.dart';

import 'm0306_fakes.dart';

DirectDeps _deps() => DirectDeps(
      scan: fakeScan,
      vault: DirectVault(box: MemBox()),
      localIps: () async => ['192.168.0.12'],
      connect: (h, u, p, b) async => FakeDirectSession(),
      // the gallery never dials a camera: a visible echo instead
      openGrid: (ctx, cams) =>
          ScaffoldMessenger.of(ctx).showSnackBar(SnackBar(content: Text('${cams.length}'))),
    );

Widget _scan(String l) => DirectScanScreen(
    source: RecordingWatchman(), site: fakeSite(), limits: watchLimits, deps: _deps());

Widget _channels(String l) => DirectChannelsScreen(
      source: RecordingWatchman(),
      site: fakeSite(),
      limits: watchLimits,
      host: '192.168.0.64',
      brand: 'hikvision',
      model: 'DS-7208HQHI-K1',
      deps: _deps(),
      initialSession: FakeDirectSession(chs: sixChannels(l)),
      initialChannels: sixChannels(l),
    );

Widget _result(String l) => DirectResultScreen(
      deps: _deps(),
      report: const DirectReport(
        title: 'Hikvision DVR',
        host: '192.168.0.64',
        total: 4,
        pictures: 4,
        lightAll: true,
        alerts: true,
        outside: false,
        cams: [LanCam('1', 'rtsp://x/102', 'rtsp://x/101')],
      ),
    );

Widget _rule(String l) => LegacyRuleScreen(source: FakeLegacy(lang: l));
Widget _running(String l) => LegacyRuleScreen(source: FakeLegacy(lang: l, state: 'trusted'));
Widget _grant(String l) => LegacyGrantScreen(source: FakeLegacy(lang: l), grant: fakeGrant(l));

/// name -> builder(lang). Wired into screenshots_test.dart `specs`.
final Map<String, Widget Function(String)> m0306Shots = {
  'cdr_scan': _scan,
  'cdr_channels': _channels,
  'cdr_result': _result,
  'lgc_inactivity': _rule,
  'lgc_inactivity_running': _running,
  'lgc_nominee_view': _grant,
};

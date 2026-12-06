// imou-rt: gallery states of the SD-recordings screen (synthetic times).
import 'package:flutter/material.dart';

import 'package:assisto/cctvconnect/recordings_screen.dart';

import 'imourec_fakes.dart';

final Map<String, Widget Function(String)> imourecShots = {
  'irc_list': (l) => CctvRecordingsScreen(cameraId: 7, cameraName: 'Gate', source: FakeRecordings()),
  'irc_none': (l) => CctvRecordingsScreen(cameraId: 7, source: FakeRecordings(state: 'none')),
  'irc_offline': (l) => CctvRecordingsScreen(cameraId: 7, source: FakeRecordings(state: 'offline')),
  'irc_relink': (l) => CctvRecordingsScreen(cameraId: 7, source: FakeRecordings(state: 'relink')),
  'irc_sdk_only': (l) => CctvRecordingPlayerScreen(
      source: FakeRecordings(proto: 'sdk_only'),
      cameraId: 7,
      start: FakeRecordings.t0,
      end: FakeRecordings.t0 + 600),
};

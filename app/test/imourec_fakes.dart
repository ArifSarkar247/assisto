// imou-rt: a fake SD-recordings source (synthetic times only) for widget
// tests and the gallery.
import 'package:assisto/cctvconnect/recordings_screen.dart';
import 'package:assisto/screens/watchman/cctv_clips_screen.dart';

class FakeRecordings implements CctvRecordingsSource {
  String state;
  String proto;
  int expiresS;
  bool failList;
  final List<String> calls = [];
  FakeRecordings(
      {this.state = 'ok', this.proto = 'hls', this.expiresS = 600, this.failList = false});

  // 09:00-09:30 and 10:00-10:45 Dhaka on 1 Dec 2026 (synthetic)
  static const double t0 = 1796094000; // 2026-12-01 03:00 UTC = 09:00 Dhaka

  @override
  Future<Map<String, dynamic>> recordings(int cameraId, String day) async {
    calls.add('list:$cameraId:$day');
    if (failList) throw Exception('network');
    return {
      'camera_id': cameraId,
      'day': day,
      'state': state,
      'kbps': 512,
      'more': false,
      'segments': state == 'ok'
          ? [
              {'start': t0 + 3600, 'end': t0 + 3600 + 45 * 60, 'minutes': 45},
              {'start': t0, 'end': t0 + 30 * 60, 'minutes': 30},
            ]
          : [],
    };
  }

  @override
  Future<Map<String, dynamic>> playback(int cameraId, double start, double end) async {
    calls.add('play:$cameraId:${start.toInt()}');
    return {
      'url': proto == 'hls' ? 'https://cmgw.example.test/r/x.m3u8' : '',
      'proto': proto,
      'expires_s': expiresS,
    };
  }
}

class FakeClipsWithSd implements CctvClipsSource {
  @override
  Future<Map<String, dynamic>> clips(int siteId, {int? cameraId}) async => {
        'site': siteId,
        'role': 'owner',
        'clips': [],
        'cameras': [
          {'id': 7, 'name': 'Gate', 'keep_days': 1}
        ],
        'sd_cameras': [
          {'id': 7, 'name': 'Gate'}
        ],
        'default_hours': 24,
        'premium_days': 30,
        'upsell': false,
      };
}

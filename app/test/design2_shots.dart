// design2-1215: gallery states for test/screenshots_test.dart — CCTV alert
// cards with photo thumbnails (new vs checked, one pinned 999) and the
// lost-phone mini map (tile-free canvas + street tiles), full map, and the
// intruder-photo empty state. Fake photo / tiles are tiny generated PNGs.
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import 'package:assisto/api.dart' show ApiException;
import 'package:assisto/screens/my_lost_phone_screen.dart';
import 'package:assisto/screens/watched_phones_screen.dart';
import 'package:assisto/screens/watchman/alert_snapshot.dart';
import 'package:assisto/screens/watchman/watchman_alerts.dart';
import 'package:assisto/state.dart';
import 'package:assisto/vehicle/route_canvas.dart' show GeoPt;
import 'package:assisto/vehicle/veh_map.dart';
import 'package:assisto/widgets/last_seen_map.dart';

import 'at100_fakes.dart';
import 'cashguard_fakes.dart';
import 'cctv1_fakes.dart';
import 'fake_api.dart';

final Uint8List d2SnapPng = base64Decode(
    'iVBORw0KGgoAAAANSUhEUgAAAMAAAABsCAIAAACzYCrFAAADpklEQVR42u3Wu24TQRSAYT8EdRqalBRIaRAll1wcJ7ET3xLnzqWg5kmoqalTU/MkvAaMZLBWZ2dnPDO7nuPd3/qbsZyj2T2fEL1nrfu82e/TxuoBiAAEIE2Afv//rLMthT9+e3BMG6vXGjerD0vdKKDWuAFQ5n+Btt3N6vPucEAbq4X/iWapAALQ9gB6f3RCFB2AKA3Qfv+UKDoAEYAoI6CD4zOi6ABEAKKMgA4HQ6LoAFRbi8FrnTUL6OhkRLWkFlCjTw2gmgF9fezrCUAAUg+of3pOtaQWUKNPDSAAAQhAGQEdn11QLakF1OhTAwhAaYAGwzHVklpAjT41gAAEIABlBHQymkT37ceTzsQ9//zcrSvH21ALKGXF3roCqJaXBSAAAahuQKfn0+jUAhL3NItPecw156gFVMuzVwWgf/16+g4gAAUDMm7KASgA0NnFLDq1gMQ9zeKt97fqWWb9fdWcZWoBpazYW3cBOfRUGQKQBdBwPI9OLSBxT7P48uW9gMp/Yp2zSi2glBV7AxCAABQOyKvHaghAFkCjyWV0agGJe5rFly/v1VP+E+ucVWoBpazYG4AABCAAZQR0Pr2KTi0gcU+zeOv9HXqsv6+as0wtoJQVe+s0oCpDVT8GkAXQxWwRnVpA4p5m8cXj7qsv6+eYI1ILKGXF3gAEIAABKCOg8fw6OrWAxD3N4ovHIECOOSK1gFJW7A1AAAIQgDICmlzeRKcWkLinWXzxGATIMUekFlDKir0BCEBpgKZXt9GpBSTuaRZfPAYBcswRqQWUsmJvAAIQgACUEdBscRedWkDinmbxxWMQIMcckVpAKSv2BiAAAQhAGQHNr++jUwtI3NMsvngMAuSYI1ILKGXF3nqNTlcSgAAEIK2ALm8eWp9ZfPEYBMgxR6QWUKPvFkAASgN0dfvY+szii8cgQI45IrWAGn23AAIQgACUEdDi7kPrM4svHoMAOebItAJq9N0CCEAAAlBGQNf3H1ufWXzxGATIMUekFlCj7xZAAEoDdPPwqfWZxRePQYAcc0RqATX6brsLaGfneTHrNwACUOXiBRfrN+vM6Tqg28fPrc8svvyl4GL9Zp05q9QCavTdAqhmQAoDEIAUA9p7+aL1mcWXvxRcrN+sM6fjAQhAAAIQgAAEIAABCEAAAhCAAAQgAAEIQAACEIAABCAAAUghoIxzALR9gOoKMV0ERAAiABGAiABEACIAEYCIAEQAIgARgAhARAAiANH29BcqzO2NF1J1SQAAAABJRU5ErkJggg==');
final Uint8List d2TilePng = base64Decode(
    'iVBORw0KGgoAAAANSUhEUgAAAQAAAAEACAIAAADTED8xAAAFU0lEQVR42u3bTYoTURSG4do/rsRFOO5xD3QHgiPFsRADgoia6krV/TnnnufjHTYh6cszSd1s379+Cd6n15fbW7v/TfwPskCPziLv/38DQAAAIAAAEAAACAAABAAAAgAAAQCAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAN17+fxhWDsARr4NAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAC2+1uXyrbdzAoPAAPADAAzAMwAMAPArAQA3wSr9HMAT4I9CXYVAgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAjbj4/vAACgNIAeBgAAIBOA5gYAACAZgLYGAAAgH4CGBgAAICWAVgYAACArgCYGAAAgMYDrBgAAIDeAiwYAACDNk+AeBgAAINNViOYGAAAg2V2gtgYAACDfZbiGBgAAIOVt0FYGAAAg63XoTt8LjT+LvNfRAWAAAAAYAAAABgAAgAEAAGAAAAAYAAAABgAAgAEAAGAAAACqGwAAgNIGAACgtAEAAChtAAAAShsAAIDSBgAAoLQBAAAobQAAAEobAACA0gYAAKC0AQAAKG0AAABKGwAAgNIGAACgtAEAAChtAAAAShsAAIDSBgAAoLQBAAAobQAAAEobAACA0gYWBHB/61q1HQOnX/MRgKRtN1t6OwZOvNoOgKT/HwAYAMAYAMAYAMAYAMAYAMAYAMAYAMAYAMAYAMCqGwDAShsAwEobWBCAK5N66t7oIwBZb4P6PYCO/37AD2IAKG0AAABKGwAAgNIGAACgugEAAGAAAAAYAAAABgAAgAEAAKhtAAAAShsAAIDqzwcAAMBdCQAAWLr9e6MAALA+gP3fDwAAwPoAVjIAgE6exRoGAND5s1jAAAC6dBbZDQCgq2eR2gAAanAWeQ0AoAZnkff5AABqAyDpc2IA1AxARgMAqCWAdAYAUGMAuQwAoPYAEhkAQF0AZDEAgHoBSGEAAHUEEN8AAOoLILgBANQdQGQDAGgEgLAGANAgADENAKBxAAIaAEBDAUQzAIBGAwhlAABNABDHAACaAyCIAQA0DUAEAwBoJoDpBgDQZABzDQCg+QAmGgBAIQDMMgCAogCYYgAABQIw3gAAigVgsAEAFA7ASAMAKCKAYQYAUFAAYwwAoLgABhgAQKEB9DawvX/9FryDAOJ/EAACGgAAgAQA+hkAAIAcADoZAACANAB6GAAAgEwAmhsAAIBkANoaAACAfAAaGgAAgJQAWhkAAICsAJoYAACAxACuGwAAgNwALhoAAID0AK4YAACAFQCcNgAAAIsAOGcAAADWAXDCAAAALAXgWQMAALAagKcMAADAggCOGwAAgDUBHDQAAADLAjhiAAAAVgbwpgEAAFgcwL4BAABYH8COAQAAKAHgkQEAAKgC4L8GAACgEIB/DQAAQC0AfxkAAIByAP40AAAAFQH8NgAAAEUB/DIAAAB1AXgSDAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAECUfgJ/JYOZ+iA92gAAAABJRU5ErkJggg==');

class D2Tiles extends TileProvider {
  @override
  ImageProvider getImage(TileCoordinates coordinates, TileLayer options) => MemoryImage(d2TilePng);
}

const d2TileCfg = VehMapConfig(
    tileUrl: 'https://tiles.test/{z}/{x}/{y}.png',
    attribution: '© MapTiler © OpenStreetMap contributors');

/// Called from galleryPrime for every shot: hooks on only for d2p_ shots.
void design2Prime(String name) {
  final on = name.startsWith('d2p_');
  AlertSnapshot.debugImageFor =
      on ? (u) => u.startsWith('https://snap.test/') ? MemoryImage(d2SnapPng) : null : null;
  LastSeenMap.debugConfig = !on ? null : (name.contains('tiles') || name.contains('full') || name.contains('watch'))
      ? d2TileCfg
      : const VehMapConfig();
  LastSeenMap.debugTileProvider = on ? D2Tiles() : null;
}

class D2Watchman extends FakeWatchman {
  D2Watchman([super.mode = 'data']);
  @override
  Future<Map<String, dynamic>> events(int siteId) async {
    if (mode == 'fail') throw ApiException('No internet connection.', 0);
    return {
        'role': mode == 'viewer' ? 'viewer' : 'owner',
        'held_today': 0,
        'events': [
          {'id': 201, 'type': 'person_detected', 'confidence': 0.81, 'count': 2, 'status': 'open',
           'verdict': null, 'camera': 11, 'camera_name': 'Front door',
           'snapshot_url': 'https://snap.test/201.jpg', 'live_path': 'webrtc',
           'label': 'suspicious_please_check', 'last_at': '2026-12-14T02:14:00+06:00'},
          {'id': 202, 'type': 'person_detected', 'confidence': 0.7, 'count': 1, 'status': 'open',
           'verdict': null, 'camera': 12, 'camera_name': 'Cash counter', 'cash': true, 'away': true,
           'snapshot_url': 'https://snap.test/202.jpg',
           'label': 'suspicious_please_check', 'last_at': '2026-12-14T01:50:00+06:00'},
          {'id': 203, 'type': 'zone_intrusion', 'confidence': 0.75, 'count': 1, 'status': 'false_alarm',
           'verdict': 'wrong', 'camera': 11, 'camera_name': 'Front door',
           'snapshot_url': 'https://snap.test/203.jpg',
           'label': 'suspicious_please_check', 'last_at': '2026-12-13T23:40:00+06:00'},
          {'id': 204, 'type': 'person_detected', 'confidence': 0.66, 'count': 1, 'status': 'checked',
           'verdict': 'correct', 'camera': 13, 'camera_name': 'Back gate', 'snapshot_url': '',
           'label': 'suspicious_please_check', 'last_at': '2026-12-13T21:05:00+06:00'},
        ],
      };
  }
}

/// The lost-phone answer (the gallery FakeApi has none): a real last fix +
/// a short trail, no intruder photos (the empty state).
class D2LostApi extends FakeApi {
  D2LostApi({super.lang});
  @override
  Future<Map<String, dynamic>> getJson(String path) async {
    if (path == '/security/lost-phone') {
      final now = DateTime.now();
      String iso(int m) => now.subtract(Duration(minutes: m)).toIso8601String();
      return {
        'imei1': '356938035643809', 'imei2': '', 'model': 'Realme 9i',
        'armed': true, 'lost_mode': false, 'frozen': false, 'went_dark_at': null,
        'last_location': {'lat': 23.7806, 'lng': 90.4070, 'at': iso(6)},
        'trail': [
          {'lat': 23.7806, 'lng': 90.4070, 'at': iso(6)},
          {'lat': 23.7790, 'lng': 90.4031, 'at': iso(25)},
          {'lat': 23.7761, 'lng': 90.3998, 'at': iso(48)},
        ],
        'events': <dynamic>[], 'sim_change': null, 'status': 'active', 'viewer': 'owner',
      };
    }
    return super.getJson(path);
  }
}

Widget _lostPhone(String l) => Builder(builder: (ctx) {
      final s = ctx.read<AppState>();
      if (s.api is! D2LostApi) s.api = D2LostApi(lang: l);
      return const MyLostPhoneScreen();
    });

final Map<String, Widget Function(String)> design2Shots = {
  'd2p_wm_alerts': (_) => WatchmanAlertsScreen(
      source: D2Watchman(), siteId: 1, owner: true, cash: FakeCashGuard()),
  'd2p_wm_alerts_bottom': (_) => WatchmanAlertsScreen(
      source: D2Watchman(), siteId: 1, owner: true, cash: FakeCashGuard()),
  'd2p_wm_alerts_viewer': (_) => WatchmanAlertsScreen(source: D2Watchman('viewer'), siteId: 1, owner: false),
  'd2p_mlp': _lostPhone,
  'd2p_mlp_tiles': _lostPhone,
  'd2p_mlp_bottom': _lostPhone,
  'd2p_mlp_map_full': (l) => LastSeenMapScreen(
      lat: 23.7806, lng: 90.4070,
      trail: const [GeoPt(23.7761, 90.3998), GeoPt(23.7790, 90.4031), GeoPt(23.7806, 90.4070)],
      title: l == 'bn' ? 'সর্বশেষ জানা অবস্থান' : 'Last known location',
      whenText: l == 'bn' ? 'শেষ দেখা: আজ সকাল ৯:১২' : 'Last seen: today 9:12 AM',
      onOpenMaps: () => launchUrl(Uri.parse('geo:23.7806,90.4070')),
      config: d2TileCfg),
  'd2p_watch_phone': (l) => WatchedPhoneScreen(phone: at100FakeWatching(l == 'bn').first),
};

// remote support gallery states for test/screenshots_test.dart (mockup 04,
// owner yes 24 Dec): 04_remote_ask (Mum's consent page: can / cannot, the
// green covered line, the code, No / Yes, show), the same page without
// Usage access (the honest card), and 04_remote_helper (Sakib's page: her
// Settings screen, a red circle + arrow, the view-and-draw-only line, Draw /
// Talk / Clear / End) plus its covered state (a bank app is in front).
import 'package:flutter/material.dart';

import 'package:assisto/remote_support/remote_ask_screen.dart';
import 'package:assisto/remote_support/remote_call_bridge.dart' show GuideMark;
import 'package:assisto/remote_support/remote_helper_screen.dart';
import 'package:assisto/remote_support/remote_support_api.dart';
import 'package:assisto/remote_support/screen_guard.dart';

import 'fake_api.dart';

class _Src implements ForegroundSource {
  const _Src(this.access);
  final bool access;
  @override
  Future<bool> hasAccess() async => access;
  @override
  Future<bool> openAccessSettings() async => false; // shows the manual path
  @override
  Future<String?> foreground() async => access ? 'com.android.settings' : null;
}

class _Api extends RemoteSupportApi {
  _Api(this.snap) : super(FakeApi());
  final Map<String, dynamic> snap;
  @override
  Future<Map<String, dynamic>> get(int id) async => snap;
}

String _n(String l, String en, String bn) => l == 'bn' ? bn : en;

Map<String, dynamic> remoteAskSnap(String l) => {
  'session_id': 7,
  'state': 'consent',
  'my_side': 'helped',
  'asked_by': 'helper',
  'via': 'circle',
  'my_step': 'accept',
  'view_only': true,
  'can_control': false,
  'other': {
    'user_id': 2,
    'name': _n(l, 'Sakib', 'সাকিব'),
    'relation': _n(l, 'son', 'ছেলে'),
    'in_circle': true,
    'member_id': 71,
  },
  // exactly what core/logic/remote_support.consent_sheet sends
  'consent': {
    'title': _n(
      l,
      'Show Sakib your phone screen?',
      'সাকিব আপনার ফোনের স্ক্রিন দেখতে চান — দেখাবেন?',
    ),
    'from': _n(l, 'From your Circle', 'আপনার সার্কেল থেকে'),
    'can': l == 'bn'
        ? [
            'আপনার স্ক্রিন দেখতে পারবেন',
            'কোথায় চাপতে হবে, তীর দিয়ে দেখাতে পারবেন',
            'আপনার সাথে কথা বলতে পারবেন',
          ]
        : [
            'Can see your screen',
            'Can draw arrows to show where to tap',
            'Can talk to you',
          ],
    'cannot': [
      _n(l, 'Cannot tap anything for you', 'আপনার হয়ে কিছু চাপতে পারবেন না'),
    ],
    'covered': _n(
      l,
      'bKash, Nagad, bank or password screens are covered automatically. '
          'Tap the red bar on top to stop at once.',
      'bKash, Nagad, ব্যাংক বা পাসওয়ার্ডের পাতা নিজে থেকেই ঢাকা থাকবে। '
          'উপরের লাল দাগে চাপ দিলেই সাথে সাথে বন্ধ।',
    ),
    'warn': false,
    'code': '482 917',
    'code_hint': _n(
      l,
      'Or read this code to Sakib on the phone:',
      'অথবা এই কোডটি সাকিব-কে ফোনে পড়ে শোনান:',
    ),
  },
};

/// Her Settings page as Sakib sees it (the mockup's picture of her phone).
Widget _herSettings(String l) {
  final rows = <(IconData, String)>[
    (Icons.wifi_rounded, _n(l, 'Wi-Fi', 'ওয়াই-ফাই')),
    (Icons.bluetooth_rounded, 'Bluetooth'),
    (Icons.volume_up_rounded, _n(l, 'Sound & ringtone', 'শব্দ ও রিংটোন')),
    (Icons.text_fields_rounded, _n(l, 'Font size', 'লেখার আকার')),
    (Icons.battery_full_rounded, _n(l, 'Battery', 'ব্যাটারি')),
    (Icons.apps_rounded, _n(l, 'Apps', 'অ্যাপ')),
    (Icons.brightness_6_rounded, _n(l, 'Display', 'স্ক্রিনের আলো')),
    (Icons.location_on_rounded, _n(l, 'Location', 'লোকেশন')),
    (Icons.lock_rounded, _n(l, 'Security', 'নিরাপত্তা')),
    (Icons.notifications_rounded, _n(l, 'Notifications', 'নোটিফিকেশন')),
    (Icons.info_outline_rounded, _n(l, 'About phone', 'ফোন সম্পর্কে')),
  ];
  const ink = Color(0xFF1F2937);
  return ColoredBox(
    color: Colors.white,
    child: ListView(
      physics: const NeverScrollableScrollPhysics(),
      padding: EdgeInsets.zero,
      children: [
        Container(
          color: const Color(0xFFC62839),
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
          child: Text(
            _n(
              l,
              'Sakib is viewing · tap to stop',
              'সাকিব দেখছেন · বন্ধ করতে চাপুন',
            ),
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 13,
              fontWeight: FontWeight.w700,
            ),
          ),
        ),
        Container(
          color: const Color(0xFFE8EEF9),
          padding: const EdgeInsets.fromLTRB(16, 14, 16, 14),
          child: Text(
            _n(l, 'Settings', 'সেটিংস'),
            style: const TextStyle(
              color: ink,
              fontSize: 18,
              fontWeight: FontWeight.w700,
            ),
          ),
        ),
        for (final r in rows)
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 9, 16, 9),
            child: Row(
              children: [
                Icon(r.$1, color: ink, size: 20),
                const SizedBox(width: 14),
                Expanded(
                  child: Text(
                    r.$2,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(color: ink, fontSize: 15),
                  ),
                ),
              ],
            ),
          ),
      ],
    ),
  );
}

Widget _helper(String l, {bool covered = false}) => RemoteHelperScreen(
  sessionId: 7,
  api: _Api(const {}),
  previewLive: true,
  screenView: () => _herSettings(l),
  initial: {
    'session_id': 7,
    'state': 'live',
    'my_side': 'helper',
    'covered': covered,
    'accepted_at': DateTime.now()
        .subtract(const Duration(minutes: 4, seconds: 12))
        .toIso8601String(),
    'other': {'user_id': 1, 'name': _n(l, 'Mum', 'মা'), 'member_id': 9},
  },
  previewMarks: const [
    // her "Sound & ringtone" row, like mockup 04_remote_helper
    GuideMark('circle', 0.36, 0.36),
    GuideMark('arrow', 0.70, 0.43),
  ],
);

final Map<String, Widget Function(String)> remoteSupportShots = {
  'remote_ask': (l) => RemoteAskScreen(
    sessionId: 7,
    api: _Api(remoteAskSnap(l)),
    source: const _Src(true),
    initial: remoteAskSnap(l),
  ),
  'remote_ask_usage': (l) => RemoteAskScreen(
    sessionId: 7,
    api: _Api(remoteAskSnap(l)),
    source: const _Src(false),
    initial: remoteAskSnap(l),
  ),
  'remote_helper': (l) => _helper(l),
  'remote_helper_covered': (l) => _helper(l, covered: true),
};

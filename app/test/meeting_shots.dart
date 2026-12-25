// meet05 gallery states for test/screenshots_test.dart (mockup 05, owner
// yes 24 Dec): the Team meetings lobby (cap line from the server, AI notes
// price before use), a meeting in progress (8 people: green speaking
// border, mic off, "+2 more", AI notes on) and the meeting summary.
import 'package:flutter/material.dart';

import 'package:assisto/calls/group_call_controller.dart';
import 'package:assisto/calls/media_ext.dart';
import 'package:assisto/calls/screen_share.dart';
import 'package:assisto/team_meetings/meeting_call_screen.dart';
import 'package:assisto/team_meetings/meeting_minutes_screen.dart';
import 'package:assisto/team_meetings/team_meetings_screen.dart';

import 'fake_team_meetings.dart';
import 'group_call_fakes.dart';

/// Fake media that can share the screen (the Screen button shows).
class _ShotMedia extends FakeGroupMedia implements ScreenShareMedia {
  _ShotMedia(super.hub, super.uid);
  @override
  bool get screenSharing => false;
  @override
  Future<bool> startScreenShare({
    required Future<bool> Function() beforeCapture,
  }) async => false;
  @override
  Future<void> stopScreenShare() async {}
}

class ShotScreenService implements ScreenShareService {
  @override
  Future<bool> available() async => true;
  @override
  Future<bool> start({
    required String title,
    required String body,
    required String stop,
  }) async => true;
  @override
  Future<void> stop() async {}
  @override
  Stream<String> get stopRequests => const Stream.empty();
}

Map<String, dynamic> _room(String l) {
  final names = l == 'bn' ? tmNamesBn : tmNamesEn;
  return {
    'room_id': 5,
    'kind': 'video',
    'live': true,
    'group_name': '',
    'max': 8,
    'seats_taken': 8,
    'free': 0,
    'members': [
      for (var i = 0; i < 8; i++)
        {
          'user_id': i + 1,
          'name': names[i],
          'state': 'joined',
          'is_me': i == 0,
          'muted': i == 2,
          'camera': false,
        },
    ],
    'legs': const [],
  };
}

GroupCallController meetingShotController(String l) {
  final hub = Hub(kind: 'video');
  final c = GroupCallController(
    media: _ShotMedia(hub, 1),
    signaling: FakeGroupSignaling(hub, 1),
    roomId: 5,
    myId: 1,
    video: true,
  );
  c.preview(_room(l));
  for (final t in c.tiles) {
    if (t.userId == 2) t.speaking = true;
    if (!t.isMe) t.connected = true;
  }
  return c;
}

Widget _lobby(String l) => TeamMeetingsScreen(
  api: FakeTeamMeetingApi(lang: l),
  now: meetClock,
  initial: meetList(l),
);

Widget _call(String l) => MeetingCallScreen(
  api: FakeTeamMeetingApi(lang: l),
  snapshot: meetSnap(l),
  controller: meetingShotController(l),
  screenService: ShotScreenService(),
  now: meetClock,
);

Widget _minutes(String l) => MeetingMinutesScreen(
  api: FakeTeamMeetingApi(lang: l),
  meetingId: 11,
  initial: meetMinutes(l),
  meeting: meetEnded(l),
);

// the host before the summary is written: the price BEFORE use
Widget _minutesPrice(String l) => MeetingMinutesScreen(
  api: FakeTeamMeetingApi(lang: l),
  meetingId: 11,
  initial: {
    'meeting_id': 11,
    'title': l == 'bn' ? 'সাপ্তাহিক বিক্রির মিটিং' : 'Weekly sales meeting',
    'minutes': null,
    'langs': const [],
    'minutes_price': meetPrice(),
  },
  meeting: meetEnded(l),
);

/// name -> builder(lang). Wired into screenshots_test.dart `specs`.
final Map<String, Widget Function(String)> meetingShots = {
  'meeting_lobby': _lobby,
  'meeting_call': _call,
  'meeting_minutes': _minutes,
  'meeting_minutes_price': _minutesPrice,
};

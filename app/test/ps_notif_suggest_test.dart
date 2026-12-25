// ps-suggest (REMAINING_WORK new-4): the on-phone engine that turns one
// allowed chat notification into one reminder suggestion. Pure Dart, no
// screen, no network.
import 'package:assisto/ps/ps_extract.dart';
import 'package:assisto/ps/ps_notif_suggest.dart';
import 'package:flutter_test/flutter_test.dart';

const _own = 'com.assisto.assisto';
const _wa = 'com.whatsapp';

void main() {
  final now = DateTime(2026, 12, 26, 10); // a Saturday morning

  PsNotifSuggester eng({Set<String> on = const {'whatsapp', 'mycircle'}, int cap = 5}) =>
      PsNotifSuggester(ownPackage: _own, enabledSlugs: {...on}, maxPerDay: cap);

  test('off by default: no app picked = no suggestion', () {
    final e = PsNotifSuggester(ownPackage: _own);
    final r = e.consider(package: _wa, sender: 'Rashed', text: 'meeting tomorrow 3pm', now: now);
    expect(r.suggestion, isNull);
    expect(r.skip, PsSkip.appOff);
  });

  test('allowed chat with a future time gives one meeting suggestion', () {
    final r = eng().consider(package: _wa, sender: 'Rashed', text: 'meeting tomorrow 3pm', now: now);
    expect(r.skip, isNull);
    final s = r.suggestion!;
    expect(s.slug, 'whatsapp');
    expect(s.sender, 'Rashed');
    expect(s.pickup.kind, PsKind.meeting);
    expect(s.pickup.when, DateTime(2026, 12, 27, 15));
  });

  test('Bangla message works too', () {
    final r = eng().consider(package: _wa, sender: 'Karim', text: 'পরশু মিটিং', now: now);
    expect(r.suggestion?.pickup.when?.day, 28);
  });

  test('My Circle only on its chat channels; other apps and banks never', () {
    expect(eng().consider(package: _own, channelId: 'chat_msg_v2', text: 'call mom tomorrow 5pm', now: now).suggestion,
        isNotNull);
    expect(eng().consider(package: _own, channelId: 'sos_alerts', text: 'call mom tomorrow 5pm', now: now).skip,
        PsSkip.notChatApp);
    expect(eng().consider(package: 'com.bKash.customerapp', text: 'meeting tomorrow 3pm', now: now).skip,
        PsSkip.notChatApp);
    expect(eng().consider(package: 'com.google.android.apps.messaging', text: 'meeting tomorrow 3pm', now: now).skip,
        PsSkip.notChatApp);
    expect(eng(on: {'whatsapp'}).consider(package: 'org.telegram.messenger', text: 'meeting tomorrow 3pm', now: now).skip,
        PsSkip.appOff);
  });

  test('OTP, money, SOS and call notifications are never read for suggestions', () {
    final e = eng();
    for (final t in [
      'Your OTP is 4821, use it before 5pm tomorrow',
      'send 500 taka by bkash tomorrow',
      'SOS help me tomorrow',
      'Missed voice call',
      'জরুরি! কাল দুর্ঘটনা',
    ]) {
      expect(e.consider(package: _wa, sender: 'X', text: t, now: now).skip, PsSkip.blocked, reason: t);
    }
  });

  test('no date or a past date gives nothing', () {
    expect(eng().consider(package: _wa, text: 'how are you?', now: now).skip, PsSkip.noDate);
    expect(eng().consider(package: _wa, text: 'the meeting was yesterday at 3pm', now: now).skip, PsSkip.past);
  });

  test('the same message never suggests twice; daily cap', () {
    final e = eng(cap: 2);
    expect(e.consider(package: _wa, sender: 'A', text: 'meeting tomorrow 3pm', now: now).suggestion, isNotNull);
    expect(e.consider(package: _wa, sender: 'A', text: 'meeting tomorrow 3pm', now: now).skip, PsSkip.duplicate);
    expect(e.consider(package: _wa, sender: 'B', text: 'interview tomorrow 11am', now: now).suggestion, isNotNull);
    expect(e.consider(package: _wa, sender: 'C', text: 'call mom tomorrow 5pm', now: now).skip, PsSkip.dailyCap);
    // a new day resets the cap
    final next = now.add(const Duration(days: 1));
    expect(e.consider(package: _wa, sender: 'C', text: 'call mom tomorrow 5pm', now: next).suggestion, isNotNull);
  });
}

// Board rows 19/20 (voice actions): real-failure table found 22 Dec by
// running the on-device parser over everyday Bangla / Banglish / English
// sentences. Each case below did the WRONG thing before the fix:
//  * "don't call Karim" / "কল করো না" -> a call card for Karim
//  * "Karim ke 500 taka dao" / "pay 1000 taka to Karim" -> logged an expense
//    (the user wanted to SEND money; Assisto never moves money by voice)
//  * "turn off the alarm" -> opened "set a new alarm";
//    "cancel reminder" -> created a reminder titled "cancel"
//  * "my phone is lost" / "phone er battery koto" / "call history" -> a call
//    card for a contact called "is lost" / "battery koto" / "history"
//  * "emergency number ki" (a question) -> SOS card
//  * a hesitant "hmm" counted as YES on the call / SOS confirm card
// Bangla is allowed here: the language gate only scans lib/.
import 'package:flutter_test/flutter_test.dart';
import 'package:assisto/voice/voice_intents.dart';
import 'package:assisto/widgets/chatnav.dart';

VaIntent p(String s) =>
    VoiceIntentParser.parse(s, detectRoute: ChatNav.detectRoute);

void main() {
  group('negated commands never become the action', () {
    for (final s in [
      "don't call karim",
      'do not call karim',
      'dont call karim',
      'don’t call karim',
      'never call karim',
      'no need to call karim',
      'karim ke call korbo na',
      'karim ke call dio na',
      'call koro na',
      'karim ke call korte hobe na',
      'কল করো না',
      'করিমকে কল দিও না',
      'করিমকে ফোন করবেন না',
      "don't text karim",
      'karim ke message dio na',
      "don't whatsapp karim hi",
      "don't remind me",
      'alarm dio na',
      'এলার্ম দিও না',
      "don't start safe journey",
    ]) {
      test(s, () {
        final r = p(s);
        expect(r.action, VaAction.unknown, reason: '"$s" -> $r');
      });
    }

    // still positive: "na" that is not about the action
    test('"bhule jeo na" (do not forget) keeps the reminder', () {
      final r = p('kal sokal 7 tay ammu ke call korte mone koriye dio bhule jeo na');
      expect(r.action, VaAction.reminder, reason: '$r');
    });
    test("\"don't forget\" inside a reminder keeps the reminder", () {
      expect(p("remind me at 8 don't forget the keys").action, VaAction.reminder);
    });
    test('SOS is never cancelled by a word (the SOS card has Cancel)', () {
      expect(p('na na bachao').action, VaAction.sos);
    });
    test('plain call still works', () {
      expect(p('karim ke call dao').action, VaAction.call);
      expect(p('call karim').target, 'karim');
    });
  });

  group('sending money is never logged as an expense', () {
    for (final s in [
      'karim ke 500 taka dao',
      'karim ke 500 taka diyo',
      'pay 1000 taka to karim',
      'send 500 taka to karim',
      'give karim 500 taka',
      'bkash 500 taka 01712345678',
      'bkash e karim ke 500 taka pathao',
      'nagad e 2000 taka transfer koro',
      'করিমকে ৫০০ টাকা দাও',
      'বিকাশে রহিমকে ২০০০ টাকা পাঠাও',
      'transfer 300 tk to rahim',
    ]) {
      test(s, () {
        final r = p(s);
        expect(r.action, isNot(VaAction.expense), reason: '"$s" -> $r');
        expect(r.action, isNot(VaAction.call), reason: '"$s" -> $r');
        expect(r.action, isNot(VaAction.sms), reason: '"$s" -> $r');
      });
    }
    test('real expenses still log', () {
      expect(p('bazar e 500 taka khoroch').action, VaAction.expense);
      expect(p('i bought rice for 500 taka').action, VaAction.expense);
      expect(p('500 taka khoroch likhe dao').action, VaAction.expense);
      expect(p('rickshaw 60 taka').action, VaAction.expense);
      expect(p('বাজারে ৫০০ টাকা খরচ').action, VaAction.expense);
    });
  });

  group('turning things off never creates a new one', () {
    for (final s in [
      'turn off the alarm',
      'cancel my alarm',
      'alarm bondho koro',
      'এলার্ম বন্ধ করো',
      'delete my 7 am alarm',
      'stop timer',
      'timer bondho',
      'cancel the timer',
    ]) {
      test(s, () {
        final r = p(s);
        expect(r.action, isNot(VaAction.alarm), reason: '"$s" -> $r');
        expect(r.action, isNot(VaAction.timer), reason: '"$s" -> $r');
      });
    }
    for (final s in [
      'cancel reminder',
      'delete reminder',
      'delete my reminder',
      'reminder bad dao',
      'রিমাইন্ডার মুছে দাও',
      'রিমাইন্ডার বাতিল করো',
    ]) {
      test(s, () {
        final r = p(s);
        expect(r.action, VaAction.openScreen, reason: '"$s" -> $r');
        expect(r.route, 'reminders');
      });
    }
    test('setting still works', () {
      expect(p('alarm dao sokal 7 tay').action, VaAction.alarm);
      expect(p('set a timer for 5 minutes').seconds, 300);
      expect(p('remind me to call mom at 5').action, VaAction.reminder);
    });
  });

  group('"phone" as a thing is not a call', () {
    for (final s in [
      'my phone is lost',
      'amar phone hariye geche',
      'আমার ফোন হারিয়ে গেছে',
      'phone er battery koto',
      'ফোনের ব্যাটারি কত',
      'phone ta kothay',
      'phone silent koro',
      'who did i call last',
      'missed call dekhao',
      'call history',
      'last call',
      'phone number of karim',
      'my phone was stolen',
      'ফোন চুরি হয়ে গেছে',
    ]) {
      test(s, () {
        final r = p(s);
        expect(r.action, isNot(VaAction.call), reason: '"$s" -> $r');
      });
    }
    test('real calls still work', () {
      for (final s in [
        'phone abbu',
        'call ammu',
        'আম্মুকে ফোন করো',
        'call 01712345678',
        'rahim bhai ke phone dao',
        'call 999',
      ]) {
        expect(p(s).action, VaAction.call, reason: s);
      }
    });
  });

  group('SOS', () {
    test('a question about emergency numbers is not an SOS', () {
      expect(p('emergency number ki').action, isNot(VaAction.sos));
      expect(p('জরুরি নম্বর কত').action, isNot(VaAction.sos));
    });
    test('real SOS stays SOS', () {
      for (final s in ['help', 'emergency', 'help me', 'বাঁচাও', 'sos', 'আমি বিপদে আছি']) {
        expect(p(s).action, VaAction.sos, reason: s);
      }
    });
  });

  group('confirm card: spoken yes / no', () {
    test('a hesitant "hmm" is not a yes', () {
      expect(VaYesNo.classify('hmm'), isNot(true));
      expect(VaYesNo.classify('hmm let me think'), isNot(true));
    });
    test('clear answers', () {
      expect(VaYesNo.classify('yes'), true);
      expect(VaYesNo.classify('হ্যাঁ'), true);
      expect(VaYesNo.classify('হুম'), true); // Bangla "hum" = yes
      expect(VaYesNo.classify('ha call dao'), true);
      expect(VaYesNo.classify("no don't call"), false);
      expect(VaYesNo.classify('না'), false);
      expect(VaYesNo.classify('call koro na'), false);
      expect(VaYesNo.classify('wait'), false);
    });
  });

  group('never handed to the AI router (it only answers with an action)', () {
    for (final s in [
      "don't call karim",
      'করিমকে কল দিও না',
      'karim ke 500 taka dao',
      'bkash e rahim ke pathao',
      'turn off the 7 am alarm',
      'reminder bondho koro',
    ]) {
      test(s, () => expect(VoiceIntentParser.routerSafe(s), isFalse));
    }
    for (final s in [
      'ammu re ekta call lagao',
      'kal sokale amake uthiye dio',
      'nanu ke protidin khoj nite bolo',
    ]) {
      test(s, () => expect(VoiceIntentParser.routerSafe(s), isTrue));
    }
  });
}

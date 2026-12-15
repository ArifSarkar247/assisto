// e2e-16-20 (board row 20: voice & text actions) — emulator E2E proof. Run
// by e2e.yml with group=start+agentvoice. The REAL Assisto Voice screen
// (typed commands, the same path as spoken ones after speech-to-text), the
// REAL parser, confirm cards and actions against the REAL server. Only the
// phone's OWN platform edges are fakes behind their channels (like the itag
// proof): the phonebook + "place the call" + TTS (com.assisto/voice), the
// runtime-permission answers, and "open this link in WhatsApp"
// (url_launcher) — so nothing really dials or leaves the emulator, and every
// hand-off is recorded exactly.
//
//   va1  Call: "call karim" -> phonebook match -> confirm card; Cancel ->
//        nothing dialled; again -> Call now -> the exact number is dialled
//   va2  WhatsApp prefill: confirm card shows the text; Cancel -> nothing
//        opened; yes -> wa.me/8801...?text=<the words> (prefilled, the user
//        still sends it in WhatsApp)
//   va3  My Circle: "message karim on my circle ..." -> confirm card; Cancel
//        -> B gets nothing; yes -> the chat sends it end-to-end encrypted ->
//        B decrypts exactly those words; backend down -> honest offline line,
//        no card, nothing sent; an alarm runs directly (no outgoing action)
import 'dart:convert';
import 'dart:io';

import 'package:assisto/config.dart';
import 'package:assisto/crypto/e2e.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/voice_assistant_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import '../support/harness.dart';

final _tag = DateTime.now().millisecondsSinceEpoch % 100000;
final AppLocalizations _en = lookupAppLocalizations(const Locale('en'));

const _voiceCh = MethodChannel('com.assisto/voice');
const _permCh = MethodChannel('flutter.baseflow.com/permissions/methods');
const _urlCh = 'dev.flutter.pigeon.url_launcher_android.UrlLauncherApi.launchUrl';

const _karimPhone = '01700000002';

/// The phone's own edges, faked behind their platform channels.
class _Phone {
  final WidgetTester tester;
  _Phone(this.tester);
  final dialled = <String>[];
  final alarms = <String>[];
  final links = <String>[];

  void install() {
    final m = tester.binding.defaultBinaryMessenger;
    m.setMockMethodCallHandler(_voiceCh, (call) async {
      final a = call.arguments is Map ? call.arguments as Map : const {};
      switch (call.method) {
        case 'ping':
          return true;
        case 'isLocked':
          return false;
        case 'speak':
          return 'ok';
        case 'contacts':
          return [
            {'name': 'Reality Karim', 'phone': _karimPhone},
            {'name': 'Selim Uncle', 'phone': '01811111111'},
          ];
        case 'callNow':
          dialled.add('${a['number']}');
          return 'ok';
        case 'setAlarm':
          alarms.add('${a['hour']}:${a['minute']}');
          return 'ok';
      }
      return null;
    });
    // every runtime permission answers "granted" (READ_CONTACTS / CALL_PHONE)
    m.setMockMethodCallHandler(_permCh, (call) async {
      switch (call.method) {
        case 'checkPermissionStatus':
          return 1;
        case 'requestPermissions':
          return {for (final p in (call.arguments as List)) p: 1};
        case 'checkServiceStatus':
          return 1;
        case 'shouldShowRequestPermissionRationale':
          return false;
      }
      return null;
    });
    m.setMockMessageHandler(_urlCh, (ByteData? msg) async {
      final args = const StandardMessageCodec().decodeMessage(msg) as List;
      links.add('${args.first}');
      return const StandardMessageCodec().encodeMessage(<Object?>[true]);
    });
  }

  void remove() {
    final m = tester.binding.defaultBinaryMessenger;
    m.setMockMethodCallHandler(_voiceCh, null);
    m.setMockMethodCallHandler(_permCh, null);
    m.setMockMessageHandler(_urlCh, null);
  }
}

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)));

List<Map<String, dynamic>> _rows(Map<String, dynamic> r) =>
    ((r['results'] ?? r['members'] ?? const []) as List)
        .whereType<Map>()
        .map((e) => e.cast<String, dynamic>())
        .toList();

Future<void> _openVoice(RFlow f) async {
  await f.backToHome();
  await f.pushScreen(const VoiceAssistantScreen(autoListen: false), settleSeconds: 3);
  await f.tapTooltip(f.t.vaTypeInstead, settleSeconds: 1);
}

/// Type [cmd] in Assisto Voice and send it (same path as a spoken command).
Future<void> _say(RFlow f, String cmd) async {
  final box = find.byType(TextField);
  if (box.evaluate().isEmpty) {
    await f.tapTooltip(f.t.vaTypeInstead, settleSeconds: 1);
  }
  await f.waitFor(find.byType(TextField), what: 'type box');
  await f.tester.enterText(find.byType(TextField).last, cmd);
  await f.pumpFor(const Duration(milliseconds: 400));
  await f.tapTooltip(f.t.vaSend, settleSeconds: 3);
}

Future<void> _net(RFlow f, String arg) async {
  final file = 'va_netspeed_${arg}_$_tag';
  final d = await f.tester.runAsync(() => f.h.outDir());
  final ack = File('${d!.path}/acks/$file');
  // ignore: avoid_print
  print('REALITY_NETSPEED $arg $file');
  final end = DateTime.now().add(const Duration(seconds: 40));
  while (DateTime.now().isBefore(end)) {
    await f.tester.pump(const Duration(milliseconds: 250));
    if (await f.tester.runAsync(() => ack.exists()) == true) break;
  }
  final off = arg == 'block';
  await f.eventually(off ? 'the backend is UNREACHABLE' : 'the backend answers again',
      () async => (await _reachable()) != off,
      seconds: off ? 30 : 60);
}

Future<bool> _reachable() async {
  final hc = HttpClient()..connectionTimeout = const Duration(seconds: 3);
  try {
    final req = await hc.getUrl(Uri.parse('${AppConfig.apiBase}/api/v1/features?fv=2'))
        .timeout(const Duration(seconds: 4));
    final res = await req.close().timeout(const Duration(seconds: 4));
    await res.drain<void>().timeout(const Duration(seconds: 4));
    return true;
  } catch (_) {
    return false;
  } finally {
    hc.close(force: true);
  }
}

final _yes = find.byKey(const ValueKey('va_confirm_yes'));

/// The confirm card also listens for a spoken "yes / no". On the first listen
/// of the session the app explains the microphone first (a dialog over the
/// card, run 49486413360: the Cancel tap closed that dialog instead). Answer
/// it like a user ("Continue"), then use the card.
Future<void> _card(RFlow f) async {
  await f.waitFor(_yes, seconds: 15, what: 'confirm card');
  final reason = find.byKey(const Key('perm-reason-mic'));
  if (await f.appears(reason, seconds: 5)) {
    await f.shot('mic-reason-over-card');
    await f.tap(find.byKey(const Key('perm-reason-yes')), settleSeconds: 2);
    f.note('the microphone reason showed over the confirm card once');
  }
  await f.pumpFor(const Duration(seconds: 2));
  await f.waitFor(_yes, what: 'confirm card after the mic step');
}
final _cancel = find.byKey(const ValueKey('va_confirm_cancel'));

void registerVoiceActionFlows() {
  realityFlow('va1_call_confirm', 'Voice actions proof',
      'Call: phonebook match -> confirm card; Cancel -> nothing dialled; Call now -> the exact number',
      (f) async {
    await f.home();
    final phone = _Phone(f.tester)..install();
    try {
      await _openVoice(f);
      await f.step('"call karim" -> confirm card with the match; Cancel -> nothing', () async {
        await _say(f, 'call karim');
        await _card(f);
        f.expectVisible(_sees(_en.vaConfirmCallTitle('Reality Karim')), 'card title "Call Reality Karim?"');
        f.expectVisible(_sees(_karimPhone), 'the number on the card');
        await f.shot('va1-call-card');
        await f.tap(_cancel, settleSeconds: 2);
        await f.waitFor(_sees(_en.vaCancelled), what: '"cancelled" reply');
        if (phone.dialled.isNotEmpty) throw TestFailure('dialled after Cancel: ${phone.dialled}');
        await f.shot('va1-cancelled');
      });
      await f.step('again -> Call now -> exactly that number, once', () async {
        await _say(f, 'call karim');
        await _card(f);
        await f.tap(_yes, settleSeconds: 3);
        await f.waitFor(_sees(_en.vaCalling('Reality Karim')), what: '"Calling Reality Karim…"');
        if (phone.dialled.length != 1 || phone.dialled.first != _karimPhone) {
          throw TestFailure('dialled ${phone.dialled}, expected [$_karimPhone]');
        }
        await f.shot('va1-calling');
      });
      await f.step('an alarm is not outgoing: it runs directly, no card', () async {
        await _say(f, 'set an alarm for 6:30 am');
        await f.eventually('the alarm was set', () async => phone.alarms.isNotEmpty, seconds: 15);
        if (_yes.evaluate().isNotEmpty) throw TestFailure('an alarm asked for a confirm card');
        if (phone.alarms.first != '6:30') throw TestFailure('alarm set for ${phone.alarms}');
        await f.shot('va1-alarm');
      });
    } finally {
      phone.remove();
    }
  }, timeout: const Duration(minutes: 4));

  realityFlow('va2_whatsapp_prefill', 'Voice actions proof',
      'WhatsApp: confirm card shows the words; Cancel -> nothing opened; yes -> wa.me/880... prefilled',
      (f) async {
    await f.home();
    final phone = _Phone(f.tester)..install();
    const words = 'i am coming home';
    try {
      await _openVoice(f);
      await f.step('confirm card shows who + the words; Cancel -> nothing opened', () async {
        await _say(f, 'whatsapp karim $words');
        await _card(f);
        f.expectVisible(_sees(_en.vaConfirmWaTitle('Reality Karim')), '"WhatsApp Reality Karim?"');
        f.expectVisible(_sees(words), 'the message on the card');
        await f.shot('va2-wa-card');
        await f.tap(_cancel, settleSeconds: 2);
        await f.waitFor(_sees(_en.vaCancelled), what: '"cancelled" reply');
        if (phone.links.isNotEmpty) throw TestFailure('opened after Cancel: ${phone.links}');
      });
      await f.step('yes -> WhatsApp opens with the number + the words prefilled', () async {
        await _say(f, 'whatsapp karim $words');
        await _card(f);
        await f.tap(_yes, settleSeconds: 3);
        await f.eventually('a link was opened', () async => phone.links.isNotEmpty);
        final want = 'https://wa.me/8801700000002?text=${Uri.encodeComponent(words)}';
        if (phone.links.single != want) throw TestFailure('opened ${phone.links}, expected $want');
        await f.shot('va2-wa-opened');
      });
    } finally {
      phone.remove();
    }
  }, timeout: const Duration(minutes: 4));

  realityFlow('va3_circle_message', 'Voice actions proof',
      'My Circle: confirm; Cancel -> B gets nothing; yes -> sent E2E, B decrypts the words; offline -> honest line, nothing sent',
      (f) async {
    await f.home();
    final phone = _Phone(f.tester)..install();
    final e2e = SoftwareE2E();
    final idB = e2e.generateIdentity();
    final apiB = await f.h.backend(userB: true);
    late Map<String, dynamic> edgeB;
    final words = 'reaching at eight v$_tag';
    Future<List<String>> bReads() async {
      final rows = _rows(await apiB.getJson('/circle/${edgeB['id']}/messages'));
      final peer = base64Decode('${edgeB['public_key']}');
      final out = <String>[];
      for (final m in rows.where((m) => m['mine'] != true)) {
        try {
          out.add(e2e.decrypt(self: idB, senderPublicKey: peer,
              ct: Ciphertext(ciphertextB64: '${m['ciphertext']}', nonceB64: '${m['nonce']}',
                  senderKeyId: '${m['sender_key_id'] ?? ''}',
                  scheme: '${m['scheme'] ?? e2e.scheme}')) ?? '<undecryptable>');
        } catch (_) {
          out.add('<undecryptable>');
        }
      }
      return out;
    }

    try {
      await f.step('B (the other phone) publishes its key', () async {
        await f.net(() async {
          await apiB.postJson('/circle/keys',
              {'public_key': idB.publicKeyB64, 'key_id': idB.keyId, 'scheme': e2e.scheme});
          edgeB = _rows(await apiB.getJson('/circle/members'))
              .firstWhere((m) => '${m['name']}'.contains('Rahim'));
        });
      });
      final before = (await f.net(bReads)).length;
      await _openVoice(f);
      await f.step('confirm card (who + words); Cancel -> B gets nothing', () async {
        final mark = f.httpMark;
        await _say(f, 'message karim on my circle $words');
        await _card(f);
        f.expectVisible(_sees(_en.vaConfirmCircleTitle(Seed.nameB)), '"Write to Reality Karim in My Circle?"');
        f.expectVisible(_sees(words), 'the words on the card');
        await f.shot('va3-circle-card');
        await f.tap(_cancel, settleSeconds: 3);
        await f.waitFor(_sees(_en.vaCancelled), what: '"cancelled" reply');
        if (f.h.recorder.hits.skip(mark).any((h) =>
            h.method == 'POST' && RegExp(r'^/circle/\d+/messages').hasMatch(h.path))) {
          throw TestFailure('a message was POSTed after Cancel');
        }
        await f.pumpFor(const Duration(seconds: 2));
        if ((await f.net(bReads)).length != before) throw TestFailure('B got a message after Cancel');
      });
      await f.step('yes -> sent end-to-end encrypted; B decrypts exactly the words', () async {
        await _say(f, 'message karim on my circle $words');
        await _card(f);
        await f.tap(_yes, settleSeconds: 4);
        await f.eventually('B decrypts "$words"', () async => (await bReads()).contains(words),
            seconds: 30);
        final got = (await f.net(bReads)).where((x) => x == words).length;
        if (got != 1) throw TestFailure('B got the words $got times (expected once)');
        await f.shot('va3-circle-sent');
        await f.back(); // the chat the action opened
      });
      await f.step('backend down: honest offline line, no card, nothing sent', () async {
        final n = (await f.net(bReads)).length;
        await _openVoice(f);
        await _net(f, 'block');
        try {
          await _say(f, 'message karim on my circle offline v$_tag');
          await f.waitFor(_sees(_en.vaErrOffline), seconds: 40, what: 'offline line');
          if (_yes.evaluate().isNotEmpty) throw TestFailure('a confirm card while offline');
          await f.shot('va3-offline');
        } finally {
          await _net(f, 'unblock');
        }
        await f.pumpFor(const Duration(seconds: 3));
        if ((await f.net(bReads)).length != n) throw TestFailure('B got something while offline');
      });
    } finally {
      phone.remove();
    }
  }, timeout: const Duration(minutes: 5));
}

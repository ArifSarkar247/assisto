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
//   va4  rows-16-20: Bangla UI at 200% text (romanized "karim ke call koro"
//        -> Bangla confirm card, Cancel = nothing dialled, no layout error);
//        a permission is ALWAYS asked: contacts refused -> the reason step,
//        the Android ask, an honest line, nothing dialled; CALL_PHONE refused
//        -> asked, then only the dialer opens with the number (no call)
//   va5  rows-16-20: Undo where promised: a voice reminder is on the server,
//        Undo -> "Undone" and it is gone from the server; offline -> honest
//        line + Try again -> back online the same words reach the card
//   va6  voice-actions (22 Dec): wrong-action guards on the real screen —
//        "don't call karim" / Bangla "don't call" / "karim ke 500 taka dao" /
//        "my phone is lost" / "turn off the alarm" -> no confirm card, nothing
//        dialled, no alarm, no expense or reminder saved, the AI router is
//        never asked (only the agent answers); "cancel reminder" -> the
//        reminders list, no reminder titled "cancel"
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
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));
// a letters-only tag (digits in a spoken reminder are read as a time)
final _word = String.fromCharCodes(
    '$_tag'.codeUnits.map((c) => 'a'.codeUnitAt(0) + c - '0'.codeUnitAt(0)));

const _voiceCh = MethodChannel('com.assisto/voice');
const _permCh = MethodChannel('flutter.baseflow.com/permissions/methods');
const _urlCh = 'dev.flutter.pigeon.url_launcher_android.UrlLauncherApi.launchUrl';

const _karimPhone = '01700000002';

/// The phone's own edges, faked behind their platform channels.
class _Phone {
  final WidgetTester tester;

  /// rows-16-20: runtime permissions the user REFUSES (permission_handler
  /// values: 2 = contacts, 8 = phone / CALL_PHONE); every ask is recorded.
  final Set<int> denied;
  _Phone(this.tester, {this.denied = const {}});
  final dialled = <String>[];
  final alarms = <String>[];
  final links = <String>[];
  final asked = <int>[];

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
          return denied.contains(call.arguments) ? 0 : 1;
        case 'requestPermissions':
          final ps = (call.arguments as List).cast<int>();
          asked.addAll(ps);
          return {for (final p in ps) p: denied.contains(p) ? 0 : 1};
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

Future<void> _openVoice(RFlow f, [AppLocalizations? l]) async {
  await f.backToHome();
  await f.pushScreen(const VoiceAssistantScreen(autoListen: false), settleSeconds: 3);
  await f.tapTooltip((l ?? f.t).vaTypeInstead, settleSeconds: 1);
}

/// Type [cmd] in Assisto Voice and send it (same path as a spoken command).
Future<void> _say(RFlow f, String cmd, [AppLocalizations? l]) async {
  final t = l ?? f.t;
  final box = find.byType(TextField);
  if (box.evaluate().isEmpty) {
    await f.tapTooltip(t.vaTypeInstead, settleSeconds: 1);
  }
  await f.waitFor(find.byType(TextField), what: 'type box');
  await f.tester.enterText(find.byType(TextField).last, cmd);
  await f.pumpFor(const Duration(milliseconds: 400));
  await f.tapTooltip(t.vaSend, settleSeconds: 3);
}

void _noLayoutError(RFlow f, String where) {
  final e = f.tester.takeException();
  if (e != null) throw TestFailure('layout error at 200% ($where): ${'$e'.split('\n').first}');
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

/// The confirm card also listens for a spoken "yes / no". fix-1215: that
/// listen NEVER opens the microphone reason dialog over the card (run
/// 49486413360: it did, and the Cancel tap closed the dialog instead) — the
/// card is used straight away, like a user would.
Future<void> _card(RFlow f) async {
  await f.waitFor(_yes, seconds: 15, what: 'confirm card');
  final reason = find.byKey(const Key('perm-reason-mic'));
  if (await f.appears(reason, seconds: 4)) {
    await f.shot('mic-reason-over-card');
    throw TestFailure('the microphone reason dialog opened over the confirm card');
  }
  f.expectVisible(_yes, 'confirm card (nothing on top of it)');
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

  realityFlow('va4_bangla_200_permission_asks', 'Voice actions proof',
      'Bangla at 200%: romanized call -> Bangla card, Cancel = nothing; contacts / CALL_PHONE refused -> always asked, nothing dialled',
      (f) async {
    await f.home();
    var phone = _Phone(f.tester)..install();
    try {
      await f.step('Bangla UI at 200%: "karim ke call koro" -> Bangla card; Cancel -> nothing', () async {
        await f.net(() => f.app.setLocale(const Locale('bn'), syncServer: false));
        f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
        try {
          await f.pumpFor(const Duration(seconds: 2));
          await _openVoice(f, _bn);
          _noLayoutError(f, 'voice screen');
          await _say(f, 'karim ke call koro', _bn);
          await _card(f);
          f.expectVisible(_sees(_bn.vaConfirmCallTitle('Reality Karim')), 'Bangla card title');
          f.expectVisible(find.text(_bn.vaCallNow), 'Bangla "call now" button');
          _noLayoutError(f, 'confirm card');
          await f.shot('va4-bangla-200-card');
          await f.tap(_cancel, settleSeconds: 2);
          await f.waitFor(_sees(_bn.vaCancelled), what: 'Bangla "cancelled" reply');
          if (phone.dialled.isNotEmpty) throw TestFailure('dialled after Cancel: ${phone.dialled}');
          _noLayoutError(f, 'cancelled');
        } finally {
          f.tester.platformDispatcher.clearTextScaleFactorTestValue();
          await f.backToHome();
          await _english(f);
        }
      });
      await f.step('contacts refused -> reason step + Android ask -> honest line, nothing dialled', () async {
        phone.remove();
        phone = _Phone(f.tester, denied: {2})..install();
        await _openVoice(f);
        await _say(f, 'call karim');
        await f.waitFor(find.text(_en.vaContactsReason), seconds: 15, what: 'why-contacts step');
        await f.shot('va4-contacts-reason');
        await f.tap(find.text(_en.vaContinue), settleSeconds: 2);
        await f.waitFor(_sees(_en.vaContactsDenied), seconds: 15, what: 'honest contacts line');
        if (!phone.asked.contains(2)) throw TestFailure('Android was never asked for contacts');
        if (phone.dialled.isNotEmpty || phone.links.isNotEmpty) {
          throw TestFailure('something ran without contacts: ${phone.dialled} ${phone.links}');
        }
        if (_yes.evaluate().isNotEmpty) throw TestFailure('a call card without a number');
      });
      await f.step('CALL_PHONE refused -> asked; only the dialer opens with the number', () async {
        phone.remove();
        phone = _Phone(f.tester, denied: {8})..install();
        await _openVoice(f);
        await _say(f, 'call karim');
        await _card(f);
        await f.tap(_yes, settleSeconds: 3);
        await f.waitFor(_sees(_en.vaDialerReady('Reality Karim')), seconds: 15,
            what: '"number is ready in the dialer"');
        if (!phone.asked.contains(8)) throw TestFailure('Android was never asked for CALL_PHONE');
        if (phone.dialled.isNotEmpty) throw TestFailure('called directly without the permission');
        if (phone.links.length != 1 || phone.links.single != 'tel:$_karimPhone') {
          throw TestFailure('opened ${phone.links}, expected [tel:$_karimPhone]');
        }
        await f.shot('va4-dialer-only');
      });
    } finally {
      phone.remove();
    }
  }, timeout: const Duration(minutes: 5));

  realityFlow('va5_undo_offline_retry', 'Voice actions proof',
      'Voice reminder on the server -> Undo -> "Undone", gone from the server; offline -> honest line + Try again -> card',
      (f) async {
    await f.home();
    await _english(f);
    final phone = _Phone(f.tester)..install();
    final api = await f.h.backend();
    final title = 'water plants $_word';
    Future<int> onServer() async => [
          for (final r in await api.listItems('reminders'))
            if ('${r['title']}'.contains(_word)) r
        ].length;
    try {
      await f.step('a voice reminder is made on the server', () async {
        await _openVoice(f);
        await _say(f, 'remind me tomorrow at 9 am to $title');
        await f.waitFor(find.byKey(const ValueKey('va_undo')), seconds: 20, what: 'Undo button');
        await f.eventually('server: the reminder exists', () async => await onServer() == 1,
            seconds: 30);
        await f.shot('va5-reminder');
      });
      await f.step('Undo -> "Undone" and the reminder is gone from the server', () async {
        await f.tap(find.byKey(const ValueKey('va_undo')), settleSeconds: 3);
        await f.waitFor(find.byKey(const ValueKey('va_undone')), seconds: 20, what: '"Undone" line');
        await f.eventually('server: the reminder is gone', () async => await onServer() == 0,
            seconds: 30);
        await f.shot('va5-undone');
      });
      await f.step('offline -> honest line + Try again -> online -> the card', () async {
        await _openVoice(f);
        await _net(f, 'block');
        try {
          await _say(f, 'message karim on my circle retry $_word');
          await f.waitFor(_sees(_en.vaErrOffline), seconds: 40, what: 'offline line');
          f.expectVisible(find.byKey(const ValueKey('va_retry')), 'Try again');
          if (_yes.evaluate().isNotEmpty) throw TestFailure('a confirm card while offline');
          await f.shot('va5-offline-retry');
        } finally {
          await _net(f, 'unblock');
        }
        await f.tap(find.byKey(const ValueKey('va_retry')), settleSeconds: 3);
        await _card(f);
        f.expectVisible(_sees('retry $_word'), 'the same words on the card');
        await f.tap(_cancel, settleSeconds: 2);
        await f.waitFor(_sees(_en.vaCancelled), what: '"cancelled" reply');
        await f.shot('va5-retried');
      });
    } finally {
      phone.remove();
    }
  }, timeout: const Duration(minutes: 5));
}

/// Like [_say], but puts the words straight into the box (run 50980662716:
/// a Bangla-script phrase typed through the emulator keyboard never reached
/// the box) and checks they show as the user's turn — exactly what speech-to-
/// text hands the screen.
Future<void> _sayExact(RFlow f, String cmd, {bool staysOnScreen = true}) async {
  final box = find.byType(TextField);
  if (box.evaluate().isEmpty) {
    await f.tapTooltip(f.t.vaTypeInstead, settleSeconds: 1);
  }
  await f.waitFor(find.byType(TextField), what: 'type box');
  final field = f.tester.widget<TextField>(find.byType(TextField).last);
  field.controller!.text = cmd;
  await f.pumpFor(const Duration(milliseconds: 400));
  await f.tapTooltip(f.t.vaSend, settleSeconds: 3);
  if (staysOnScreen) {
    await f.waitFor(_sees(cmd), seconds: 10, what: 'the words as the user turn');
  }
}

/// va6 (voice-actions 22 Dec): what was said must never turn into the wrong
/// action. Each phrase reaches the Assisto agent only — never a confirm card,
/// a dial, an alarm, a saved expense / reminder, or the AI action router.
void registerVoiceGuardFlows() {
  realityFlow('va6_wrong_action_guards', 'Voice actions proof',
      'Negated / money / phone-as-thing / alarm-off -> agent only: no card, no dial, no alarm, nothing saved, router never asked',
      (f) async {
    await f.home();
    await _english(f);
    final phone = _Phone(f.tester)..install();
    bool saved(HttpHit h) =>
        h.method == 'POST' &&
        (h.path.contains('transaction') || h.path.contains('reminder'));
    try {
      await _openVoice(f);
      final phrases = <String, String>{
        "don't call karim": 'va6-negated-en',
        '\u0995\u09b0\u09bf\u09ae\u0995\u09c7 \u0995\u09b2 \u09a6\u09bf\u0993 \u09a8\u09be': 'va6-negated-bn',
        'karim ke call korbo na': 'va6-negated-banglish',
        'karim ke 500 taka dao': 'va6-money',
        'bkash e karim ke 500 taka pathao': 'va6-bkash',
        'my phone is lost': 'va6-phone-thing',
        'turn off the alarm': 'va6-alarm-off',
      };
      for (final e in phrases.entries) {
        await f.step('"${e.key}" -> the agent answers; no card, nothing done', () async {
          final mark = f.httpMark;
          await _sayExact(f, e.key);
          await f.eventually('the agent was asked', () async =>
              f.h.recorder.hits.skip(mark).any((h) => h.method == 'POST' && h.path.startsWith('/agent')),
              seconds: 40);
          await f.pumpFor(const Duration(seconds: 3));
          if (_yes.evaluate().isNotEmpty) {
            await f.shot('${e.value}-CARD');
            throw TestFailure('a confirm card for "${e.key}"');
          }
          final hits = f.h.recorder.hits.skip(mark).toList();
          // "my phone is lost" may ask the router (it can only say none or a
          // fixed action, still behind a card); the rest must never reach it
          if (e.value != 'va6-phone-thing' &&
              hits.any((h) => h.path.startsWith('/voice/route'))) {
            throw TestFailure('"${e.key}" was sent to the AI action router');
          }
          if (hits.any(saved)) {
            throw TestFailure('"${e.key}" saved something: ${hits.where(saved).map((h) => h.path).toList()}');
          }
          if (phone.dialled.isNotEmpty) throw TestFailure('dialled ${phone.dialled}');
          if (phone.alarms.isNotEmpty) throw TestFailure('alarm set ${phone.alarms}');
          await f.shot(e.value);
        });
      }
      await f.step('"cancel reminder" -> no reminder titled "cancel" is created', () async {
        final mark = f.httpMark;
        // opens the reminders list straight away (Voice leaves the screen)
        await _sayExact(f, 'cancel reminder', staysOnScreen: false);
        await f.pumpFor(const Duration(seconds: 6));
        final hits = f.h.recorder.hits.skip(mark).toList();
        if (hits.any(saved)) {
          throw TestFailure('"cancel reminder" saved something: ${hits.where(saved).map((h) => h.path).toList()}');
        }
        if (_yes.evaluate().isNotEmpty) throw TestFailure('a confirm card for "cancel reminder"');
        await f.shot('va6-cancel-reminder');
      });
      await f.step('a plain call still reaches its confirm card (Cancel = nothing)', () async {
        await f.backToHome();
        await _openVoice(f);
        await _say(f, 'call karim');
        await _card(f);
        await f.tap(_cancel, settleSeconds: 2);
        if (phone.dialled.isNotEmpty) throw TestFailure('dialled after Cancel: ${phone.dialled}');
        await f.shot('va6-plain-call-still-works');
      });
    } finally {
      phone.remove();
    }
  }, timeout: const Duration(minutes: 6));
}

/// English again, on the phone AND the server profile (a later /me refresh
/// must not bring Bangla back — va5 run 49741012024 opened in Bangla).
Future<void> _english(RFlow f) async {
  f.tester.platformDispatcher.clearTextScaleFactorTestValue();
  await f.net(() => f.app.setLocale(const Locale('en')));
  await f.pumpFor(const Duration(seconds: 2));
}

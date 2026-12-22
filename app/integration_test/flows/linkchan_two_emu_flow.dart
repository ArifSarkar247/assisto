// linkchan — board rows 50 (linked devices) + 48 (channels) on TWO
// emulators, each running the REAL app driven through its own UI
// (.github/workflows/linkchan2emu.yml, tools/linkchan2emu/run.sh):
//
//   emulator-5554  A = Reality Rahim, this file's lk2_* flows (Bangla)
//   emulator-5556  B = a FRESH install of the same app, this file's
//                      lk2_peer flow (English): first it becomes Rahim's
//                      LINKED second phone (sign-in page -> "Link to my main
//                      phone" -> types A's code), later it signs in as
//                      Reality Karim (a channel follower)
//
// A tells B what to do through the runner's test-only control channel
// (tools/calls2emu/control.py, 10.0.2.2:8710); B drives its own screens and
// posts the result back. Both talk to the throw-away Django (10.0.2.2:8700,
// settings_e2eproof: push recorded in the CI outbox). The third party
// "Karim" in the link flows is an API client on A (real E2E encryption).
//
//   lk2_link     A shows the code (UI) -> B types it on ITS sign-in page ->
//                the SAME 6 digits on both screens -> A allows -> B is signed
//                in as Rahim with A's key; Karim's sealed (E2E) message opens
//                in B's chat screen AND in A's; B's message (typed in B's
//                chat) shows on A and opens for Karim
//   lk2_unlink   B sits in the open chat -> A taps "Log out" for B (UI) ->
//                B's app goes to the sign-in page by itself within seconds,
//                the decrypted text is gone from B's screen and B's local
//                decrypted cache is empty; B's old session gets 401
//   lk2_channels B signs in as Karim (UI) -> A creates a channel + posts
//                (UI) -> B finds it in the directory (search), follows, reads
//                -> A's next post: pushed to Karim (outbox), B sees it after a
//                pull-to-refresh -> B opens the channel 3x = ONE view on A's
//                admin screen -> B reacts, double-taps, un-reacts (counts
//                right, my reaction highlighted) -> PRIVATE channel: B without
//                the invite gets "not found" and no post; with the invite link
//                B sees + follows it
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/config.dart';
import 'package:assisto/crypto/e2e.dart';
import 'package:assisto/crypto/identity_vault.dart';
import 'package:assisto/crypto/plain_cache.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/circle_chat_screen.dart';
import 'package:assisto/screens/link_phone_screen.dart';
import 'package:assisto/screens/messenger/channel_admin_screen.dart';
import 'package:assisto/screens/messenger/channel_detail_screen.dart';
import 'package:assisto/screens/messenger/linked_devices_screen.dart';
import 'package:assisto/security/secret_store.dart';
import 'package:assisto/widgets/msgr_channel_common.dart' show msgrLocalizeDigits;

import '../support/harness.dart';

const _ctl = String.fromEnvironment('CALLS2EMU_CTL', defaultValue: 'http://10.0.2.2:8710');
final _http = HttpClient()..connectionTimeout = const Duration(seconds: 10);
final _tag = DateTime.now().millisecondsSinceEpoch % 100000;
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

Future<Map<String, dynamic>> _req(String method, String path, [Map<String, dynamic>? body]) async {
  final rq = await _http.openUrl(method, Uri.parse('$_ctl$path')).timeout(const Duration(seconds: 15));
  if (body != null) {
    final bytes = utf8.encode(jsonEncode(body));
    rq.headers.contentType = ContentType.json;
    rq.contentLength = bytes.length; // chunked bodies were never read (run 44173136049)
    rq.add(bytes);
  }
  final rs = await rq.close().timeout(const Duration(seconds: 30));
  final txt = await rs.transform(utf8.decoder).join();
  final j = jsonDecode(txt.isEmpty ? '{}' : txt);
  return j is Map<String, dynamic> ? j : <String, dynamic>{};
}

List<Map<String, dynamic>> _rows(Map<String, dynamic> r) =>
    ((r['results'] ?? r['members'] ?? r['devices'] ?? r['rows'] ?? const []) as List)
        .whereType<Map>()
        .map((e) => e.cast<String, dynamic>())
        .toList();

String _latin(String s) => s.split('').map((ch) {
      final i = '০১২৩৪৫৬৭৮৯'.indexOf(ch);
      return i < 0 ? ch : '$i';
    }).join();

String? _open(SoftwareE2E e2e, IdentityKeyPair me, Uint8List peer, Map<String, dynamic> m) =>
    e2e.decrypt(
        self: me,
        senderPublicKey: peer,
        ct: Ciphertext(
            ciphertextB64: '${m['ciphertext']}',
            nonceB64: '${m['nonce']}',
            senderKeyId: '${m['sender_key_id'] ?? ''}',
            scheme: '${m['scheme'] ?? e2e.scheme}'));

// ======================================================= A: the commander
class _Peer {
  _Peer(this.f);
  final RFlow f;

  Future<int> send(String cmd, [Map<String, dynamic> args = const {}]) async {
    final r = await f.net(() => _req('POST', '/cmd', {'cmd': cmd, 'args': args}));
    return (r['id'] as num).toInt();
  }

  /// B's answer to [id]; a failure on B fails A's step with B's own words.
  Future<Map<String, dynamic>> result(int id, String what, {int seconds = 90}) async {
    final end = DateTime.now().add(Duration(seconds: seconds));
    Object? last;
    while (DateTime.now().isBefore(end)) {
      try {
        final r = await f.net(() => _req('GET', '/result?id=$id&wait=1'));
        if (r['pending'] != true) {
          if (r['ok'] != true) throw TestFailure('phone B failed "$what": ${r['error']}');
          return (r['result'] as Map?)?.cast<String, dynamic>() ?? <String, dynamic>{};
        }
      } on TestFailure {
        rethrow;
      } catch (e) {
        last = e;
      }
      await f.tester.pump(const Duration(milliseconds: 400));
    }
    throw TestFailure('phone B did not finish "$what" in $seconds s'
        '${last != null ? ' ($last)' : ''} — see linkchan2emu/peer_B.log + shots/B_*');
  }

  Future<Map<String, dynamic>> b(String cmd, [Map<String, dynamic> args = const {}, int seconds = 90]) async =>
      result(await send(cmd, args), cmd, seconds: seconds);

  Future<void> ready() async {
    final end = DateTime.now().add(const Duration(seconds: 120));
    while (DateTime.now().isBefore(end)) {
      final st = await f.net(() => _req('GET', '/state'));
      if ((st['hello'] as Map?)?['side'] == 'B') return;
      await f.pumpFor(const Duration(seconds: 2));
    }
    throw TestFailure('phone B never said hello on the control channel — see peer_B drive log');
  }
}

Future<void> _bangla(RFlow f) async {
  if (f.app.locale?.languageCode != 'bn') {
    await f.net(() => f.app.setLocale(const Locale('bn'), syncServer: false));
    await f.pumpFor(const Duration(seconds: 2));
  }
}

Future<void> _english(RFlow f) async {
  f.tester.platformDispatcher.clearTextScaleFactorTestValue();
  await f.backToHome();
  await f.net(() => f.app.setLocale(const Locale('en'), syncServer: false));
  await f.pumpFor(const Duration(seconds: 2));
}

Future<void> _laterBubbles(RFlow f) async {
  if (await f.appears(find.byKey(const Key('bbl2-later')), seconds: 4)) {
    await f.tap(find.byKey(const Key('bbl2-later')), settleSeconds: 2);
  }
}

Future<void> _openChat(RFlow f, String name) async {
  await f.openRoute('circle', settleSeconds: 4);
  await _laterBubbles(f);
  await f.waitFor(find.text(name), seconds: 20, what: '$name in the chat list');
  await f.tap(find.text(name).first, settleSeconds: 4);
  await f.waitFor(find.byType(CircleChatScreen), what: 'chat');
}

// shared between the A flows (one app process, flows run in order)
String? _linkedDevice;
final _e2e = SoftwareE2E();
final _idKarim = _e2e.generateIdentity();
final _textP2 = 'লিংকড ফোন থেকে $_tag';
final _textK = 'করিম থেকে দুই ফোনেই $_tag';

void registerLinkChanTwoEmuFlows() {
  // ------------------------------------------------------------ lk2_link
  realityFlow('lk2_link', 'My Circle',
      'Two phones: link phone B to A by code (both UIs, same 6 digits), sealed messages open on both, B\'s message reaches A + Karim',
      (f) async {
    final peer = _Peer(f);
    await f.home();
    await _bangla(f);
    final apiB = await f.h.backend(userB: true); // Karim (API, real E2E)
    late String code;
    await f.step('phone B is up (fresh install, signed out)', () async {
      await peer.ready();
      final st = await peer.b('status');
      if (st['logged_in'] == true) throw TestFailure('phone B is already signed in: $st');
    });
    await f.step('A: Linked devices -> Link a phone -> QR + 8-character code', () async {
      await f.pushScreen(const LinkedDevicesScreen(), settleSeconds: 3);
      await f.tap(find.byKey(const Key('dlk-start')), settleSeconds: 3);
      await f.waitFor(find.byKey(const Key('dlk-qr')), what: 'QR');
      code = f.tester.widget<SelectableText>(find.byKey(const Key('dlk-code'))).data ?? '';
      if (code.replaceAll('-', '').length != 8) throw TestFailure('bad code "$code"');
      await f.shot('a-link-code');
    });
    await f.step('B types the code on its sign-in page; BOTH screens show the same 6 digits; A allows',
        () async {
      final r = await peer.b('link_claim', {'code': code});
      final onB = '${r['digits']}';
      await f.waitFor(find.byKey(const Key('dlk-allow')), seconds: 20, what: 'confirm on A');
      final onA = f.tester.widget<Text>(find.byKey(const Key('dlk-confirm-digits'))).data ?? '';
      if (_latin(onA).replaceAll(' ', '') != onB.replaceAll(' ', '') || onB.length < 6) {
        throw TestFailure('digits differ: A "$onA" vs B "$onB"');
      }
      f.note('6 digits on both phones: $onB');
      await f.shot('a-confirm-digits');
      await f.tap(find.byKey(const Key('dlk-allow')), settleSeconds: 3);
    });
    await f.step('B is signed in as Rahim with A\'s key; A lists B', () async {
      final r = await peer.b('link_wait', const {}, 120);
      final mine = await f.net(() => IdentityVault.instance.get());
      if ('${r['name']}' != '${f.app.user?.name}') {
        throw TestFailure('B signed in as "${r['name']}", A is "${f.app.user?.name}"');
      }
      if (r['key_id'] != mine.keyId) {
        throw TestFailure('B holds key ${r['key_id']}, A ${mine.keyId}');
      }
      _linkedDevice = '${r['device_id']}';
      await f.waitFor(find.byKey(ValueKey('dlk-row-$_linkedDevice')), seconds: 20,
          what: 'phone B in A\'s Linked devices list');
      await f.shot('a-linked-list');
    });
    await f.step('Karim\'s sealed (E2E) message opens in B\'s chat AND in A\'s chat', () async {
      await f.net(() async {
        await apiB.postJson('/circle/keys', {
          'public_key': _idKarim.publicKeyB64,
          'key_id': _idKarim.keyId,
          'scheme': _e2e.scheme
        });
        final edge = _rows(await apiB.getJson('/circle/members'))
            .firstWhere((m) => '${m['name']}'.contains('Rahim'));
        final ct = _e2e.encrypt(
            self: _idKarim,
            recipientPublicKey: base64Decode('${edge['public_key']}'),
            plaintext: _textK);
        await apiB.postJson('/circle/${edge['id']}/messages',
            {...ct.toEnvelopeFields(), 'content_type': 'text', 'client_msg_id': 'lc2k-$_tag'});
      });
      await peer.b('chat_expect', {'name': Seed.nameB, 'text': _textK}, 90);
      await f.back();
      await _openChat(f, Seed.nameB);
      await f.waitFor(find.text(_textK), seconds: 30, what: 'Karim\'s message on A');
      await f.shot('a-sees-karim');
    });
    await f.step('B types a message in its chat -> it shows on A and opens for Karim', () async {
      await peer.b('chat_send', {'text': _textP2}, 60);
      await f.back();
      await _openChat(f, Seed.nameB);
      await f.waitFor(find.text(_textP2), seconds: 30, what: 'phone B\'s message on A');
      await f.shot('a-sees-b-message');
      final opened = await f.net(() async {
        final edge = _rows(await apiB.getJson('/circle/members'))
            .firstWhere((m) => '${m['name']}'.contains('Rahim'));
        final pub = base64Decode('${edge['public_key']}');
        final rows = _rows(await apiB.getJson('/circle/${edge['id']}/messages'));
        return rows.any((m) => _open(_e2e, _idKarim, pub, m) == _textP2);
      });
      if (!opened) throw TestFailure('Karim could not open phone B\'s message');
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 12));

  // ---------------------------------------------------------- lk2_unlink
  realityFlow('lk2_unlink', 'My Circle',
      'Two phones: A logs B out while B has the chat open -> B is signed out by itself within seconds, nothing decrypted left',
      (f) async {
    final peer = _Peer(f);
    await f.home();
    await _bangla(f);
    final dev = _linkedDevice;
    if (dev == null) throw TestFailure('lk2_link did not link phone B');
    late int watch;
    await f.step('B has the chat open with the decrypted messages', () async {
      await peer.b('chat_expect', {'name': Seed.nameB, 'text': _textP2}, 60);
      watch = await peer.send('watch_signout', {'texts': [_textK, _textP2], 'seconds': 90});
    });
    await f.step('A: Linked devices -> Log out phone B', () async {
      await f.pushScreen(const LinkedDevicesScreen(), settleSeconds: 4);
      await f.waitFor(find.byKey(ValueKey('dlk-unlink-$dev')), seconds: 20, what: 'B in the list');
      await f.tap(find.byKey(ValueKey('dlk-unlink-$dev')), settleSeconds: 2);
      await f.shot('a-unlink-confirm');
      await f.tap(find.descendant(of: find.byType(AlertDialog),
          matching: find.text(_bn.msgrLinkedLogout)), settleSeconds: 3);
      await f.eventually('B gone from A\'s list',
          () async => find.byKey(ValueKey('dlk-row-$dev')).evaluate().isEmpty, seconds: 20);
      await f.shot('a-unlinked');
    });
    await f.step('B: back on the sign-in page by itself, no decrypted text left', () async {
      final r = await peer.result(watch, 'signed out after the unlink', seconds: 120);
      f.note('phone B signed out ${r['seconds']} s after the unlink (no app restart); '
          'token cleared: ${r['token_cleared']}; decrypted cache entries: ${r['plain_cache']}');
      if (r['signed_out'] != true) throw TestFailure('phone B stayed signed in: $r');
      if ((r['seconds'] as num) > 45) throw TestFailure('phone B took ${r['seconds']} s');
      if (r['login_visible'] != true) throw TestFailure('no sign-in page on B: $r');
      if (r['text_visible'] == true) throw TestFailure('the chat text is still on B\'s screen');
      if (r['plain_cache'] != 0 || r['token_cleared'] != true) {
        throw TestFailure('B kept data: $r');
      }
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 8));

  // -------------------------------------------------------- lk2_channels
  realityFlow('lk2_channels', 'My Circle',
      'Two phones: channel post fan-out to a follower phone, push, ONE view per person, one reaction per person, private channel gate',
      (f) async {
    final peer = _Peer(f);
    await f.home();
    await _bangla(f);
    final apiA = await f.h.backend();
    final apiK = await f.h.backend(userB: true);
    final karimId = await f.net(() async => ((await apiK.getJson('/me'))['id'] as num).toInt());
    final name = 'LK2 বাজারদর $_tag';
    final post1 = 'আজ আলু ৪০ টাকা $_tag';
    final post2 = 'পেঁয়াজ ৯৫ টাকা $_tag';
    late int ch;
    await f.step('B signs in as Karim on its sign-in page', () async {
      final r = await peer.b('sign_in', {'phone': Seed.phoneB}, 120);
      if (!'${r['name']}'.contains('Karim')) throw TestFailure('B signed in as ${r['name']}');
    });
    await f.step('A creates a channel and posts (UI, Bangla)', () async {
      await f.openRoute('channels', settleSeconds: 4);
      await _laterBubbles(f);
      await f.tap(find.byKey(const Key('chx-create-fab')), settleSeconds: 2);
      await f.tester.enterText(find.byKey(const Key('chx-create-name')), name);
      await f.pumpFor(const Duration(milliseconds: 500));
      await f.tap(find.byKey(const Key('chx-create-submit')), settleSeconds: 4);
      await f.tap(find.byKey(const Key('chx-post-first')), settleSeconds: 2);
      await f.tester.enterText(find.byKey(const Key('chx-compose-text')), post1);
      await f.pumpFor(const Duration(milliseconds: 400));
      await f.tap(find.byKey(const Key('chx-compose-send')), settleSeconds: 4);
      await f.waitFor(find.text(post1), seconds: 15, what: 'the post on A');
      ch = await f.net(() async {
        final j = await apiA.getJson('/channels');
        final owned = ((j['owned'] ?? const []) as List).cast<Map>();
        return (owned.firstWhere((c) => c['name'] == name)['id'] as num).toInt();
      });
      await f.shot('a-channel-posted');
    });
    await f.step('B finds it in the directory (search), follows, reads the post', () async {
      await peer.b('chan_find_follow', {'name': name, 'text': post1}, 120);
      await f.eventually('server: Karim follows', () async {
        final j = await apiK.getJson('/channels/$ch');
        return ((j['channel'] as Map?) ?? j)['my_following'] == true;
      });
    });
    await f.step('A posts again (UI) -> pushed to Karim -> B sees it on pull-to-refresh', () async {
      final since = await f.net(() async =>
          ((await apiA.getJson('/ci-e2e/outbox?kind=none'))['now'] as num).toDouble());
      await f.tap(find.byKey(const Key('chx-post-fab')), settleSeconds: 2);
      await f.tester.enterText(find.byKey(const Key('chx-compose-text')), post2);
      await f.pumpFor(const Duration(milliseconds: 400));
      await f.tap(find.byKey(const Key('chx-compose-send')), settleSeconds: 4);
      await f.waitFor(find.text(post2), seconds: 15, what: 'post 2 on A');
      await f.eventually('outbox: a channel_post push to Karim (and only Karim)', () async {
        final rows = _rows(await apiA.getJson('/ci-e2e/outbox?since=$since&kind=push'))
            .where((r) => r['push_kind'] == 'channel_post')
            .toList();
        return rows.length == 1 && (rows.first['user_id'] as num?)?.toInt() == karimId;
      }, seconds: 20);
      await peer.b('chan_expect', {'text': post2}, 60);
    });
    await f.step('B opens the channel 3 times -> ONE view on A\'s admin screen', () async {
      for (var i = 0; i < 2; i++) {
        await peer.b('chan_reopen', {'id': ch, 'text': post2}, 60);
      }
      final views = await f.net(() async {
        final posts = _rows(await apiA.getJson('/channels/$ch/posts'));
        return {for (final p in posts) '${p['text']}': (p['views'] as num).toInt()};
      });
      if (views[post2] != 1 || views[post1] != 1) {
        throw TestFailure('views after 3 opens by one person (+ the admin\'s own): $views (want 1 each)');
      }
      await f.backToHome();
      await f.pushScreen(ChannelAdminScreen(channelId: ch), settleSeconds: 4);
      final want = msgrLocalizeDigits(_bn.channelViews('1'), true);
      await f.scrollToBuilt(find.text(want), what: '"$want" on A\'s post');
      await f.shot('a-admin-one-view');
    });
    await f.step('B reacts, double-taps, switches, un-reacts: counts stay right', () async {
      final r = await peer.b('chan_react', {'id': ch, 'text': post2}, 90);
      f.note('B\'s reaction steps: ${r['steps']}');
      final p = await f.net(() async => _rows(await apiA.getJson('/channels/$ch/posts'))
          .firstWhere((x) => x['text'] == post2));
      if ((p['reactions'] as Map).isNotEmpty) {
        throw TestFailure('after un-react the post still has ${p['reactions']}');
      }
    });
    late int priv;
    late String inviteCode;
    final privName = 'LK2 পরিবার $_tag';
    final privPost = 'শুধু পরিবারের জন্য $_tag';
    await f.step('A creates a PRIVATE channel + posts (UI)', () async {
      await f.openRoute('channels', settleSeconds: 4);
      await f.tap(find.byKey(const Key('chx-create-fab')), settleSeconds: 2);
      await f.tester.enterText(find.byKey(const Key('chx-create-name')), privName);
      await f.pumpFor(const Duration(milliseconds: 400));
      await f.tap(find.byKey(const Key('chx-create-private')), settleSeconds: 1);
      await f.shot('a-private-create');
      await f.tap(find.byKey(const Key('chx-create-submit')), settleSeconds: 4);
      await f.tap(find.byKey(const Key('chx-post-first')), settleSeconds: 2);
      await f.tester.enterText(find.byKey(const Key('chx-compose-text')), privPost);
      await f.pumpFor(const Duration(milliseconds: 400));
      await f.tap(find.byKey(const Key('chx-compose-send')), settleSeconds: 4);
      await f.waitFor(find.text(privPost), seconds: 15, what: 'the private post on A');
      (priv, inviteCode) = await f.net(() async {
        final j = await apiA.getJson('/channels');
        final c = ((j['owned'] ?? const []) as List).cast<Map>().firstWhere((c) => c['name'] == privName);
        final id = (c['id'] as num).toInt();
        final l = await apiA.getJson('/channels/$id/share-link');
        final k = Uri.parse('${l['url']}').queryParameters['k'] ?? '';
        return (id, k);
      });
      final d = await f.net(() async => (await apiA.getJson('/channels/$priv'))['channel'] as Map?);
      if (d?['is_public'] == true) throw TestFailure('the channel was created public');
      if (inviteCode.isEmpty) throw TestFailure('no invite code in the share link');
    });
    await f.step('B without the invite: "not found", no post; not in the directory', () async {
      final r = await peer.b('chan_gate', {'id': priv, 'text': privPost, 'name': privName}, 90);
      if (r['not_found'] != true || r['post_visible'] == true || r['in_directory'] == true) {
        throw TestFailure('private channel leaked to phone B: $r');
      }
    });
    await f.step('B opens the invite link: sees the post, follows; it stays open for B', () async {
      await peer.b('chan_invite', {'id': priv, 'code': inviteCode, 'text': privPost}, 90);
      await f.eventually('server: Karim follows the private channel', () async {
        final j = await apiK.getJson('/channels/$priv');
        return ((j['channel'] as Map?) ?? j)['my_following'] == true;
      });
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 15));
}

// ======================================================= B: the peer phone
class _B {
  _B(this.f);
  final RFlow f;

  Future<Map<String, dynamic>> run(String cmd, Map<String, dynamic> a) async {
    switch (cmd) {
      case 'status':
        return {'logged_in': f.app.loggedIn, 'locale': f.app.locale?.languageCode};
      case 'link_claim':
        return _linkClaim('${a['code']}');
      case 'link_wait':
        return _linkWait();
      case 'chat_expect':
        await _openChat(f, '${a['name']}');
        await f.waitFor(find.text('${a['text']}'), seconds: 60, what: 'the message on B');
        await f.shot('b-chat-${a['text'].hashCode & 0xffff}');
        return {'ok': true};
      case 'chat_send':
        await f.enter('${a['text']}', label: f.t.circleMessageHint);
        await f.tapSend(settleSeconds: 3);
        await f.waitFor(find.text('${a['text']}'), seconds: 20, what: 'the sent message on B');
        await f.shot('b-sent');
        return {'ok': true};
      case 'watch_signout':
        return _watchSignout(((a['texts'] as List?) ?? const []).map((e) => '$e').toList(),
            (a['seconds'] as num?)?.toInt() ?? 90);
      case 'sign_in':
        return _signIn('${a['phone']}');
      case 'chan_find_follow':
        return _findFollow('${a['name']}', '${a['text']}');
      case 'chan_expect':
        return _expectAfterRefresh('${a['text']}');
      case 'chan_reopen':
        await f.back();
        await f.pushScreen(ChannelDetailScreen(channelId: (a['id'] as num).toInt()), settleSeconds: 4);
        await f.waitFor(find.text('${a['text']}'), seconds: 20, what: 'the post');
        return {'ok': true};
      case 'chan_react':
        return _react('${a['text']}');
      case 'chan_gate':
        return _gate((a['id'] as num).toInt(), '${a['text']}', '${a['name']}');
      case 'chan_invite':
        await f.backToHome();
        await f.pushScreen(
            ChannelDetailScreen(channelId: (a['id'] as num).toInt(), inviteCode: '${a['code']}'),
            settleSeconds: 4);
        await f.waitFor(find.text('${a['text']}'), seconds: 20, what: 'the private post with the invite');
        await f.tap(find.byKey(const Key('chx-follow')), settleSeconds: 3);
        await f.shot('b-private-followed');
        await f.back();
        // a follower now: the plain page (no code) opens too
        await f.pushScreen(ChannelDetailScreen(channelId: (a['id'] as num).toInt()), settleSeconds: 4);
        await f.waitFor(find.text('${a['text']}'), seconds: 20, what: 'the private post as a follower');
        return {'ok': true};
    }
    throw StateError('unknown command $cmd');
  }

  Future<void> _toLogin() async {
    // a fresh install opens on the language picker (Bangla preselected, its
    // button says "চালিয়ে যান"; after tapping English it says "Continue")
    if (find.text('English').evaluate().isNotEmpty &&
        find.byKey(const Key('login-link-phone')).evaluate().isEmpty) {
      await f.tapText('English');
      await f.tapText('Continue', settleSeconds: 3);
    }
    await f.waitFor(find.byKey(const Key('login-link-phone')), seconds: 30, what: 'sign-in page');
  }

  Future<Map<String, dynamic>> _linkClaim(String code) async {
    await _toLogin();
    await f.shot('b-signin-page');
    await f.tap(find.byKey(const Key('login-link-phone')), settleSeconds: 3);
    await f.waitFor(find.byType(LinkPhoneScreen), what: 'link screen');
    await f.tester.enterText(find.byKey(const Key('dlk-code-field')), code);
    await f.pumpFor(const Duration(milliseconds: 500));
    await f.tap(find.byKey(const Key('dlk-continue')), settleSeconds: 3);
    await f.waitFor(find.byKey(const Key('dlk-verify')), seconds: 30, what: '6 digits on B');
    final digits = f.tester.widget<Text>(find.byKey(const Key('dlk-verify'))).data ?? '';
    await f.shot('b-verify-digits');
    return {'digits': _latin(digits).replaceAll(' ', '')};
  }

  Future<void> _pastOnboarding() async {
    for (var i = 0; i < 40 && !f.app.onboarded; i++) {
      final skip = find.text(f.t.skip);
      if (skip.evaluate().isNotEmpty) {
        await f.tap(skip.first, settleSeconds: 3);
      } else {
        await f.pumpFor(const Duration(seconds: 1));
      }
    }
    await f.home();
  }

  Future<Map<String, dynamic>> _linkWait() async {
    await f.eventually('B signed in by the link', () async => f.app.loggedIn, seconds: 90);
    await _pastOnboarding();
    await f.shot('b-linked-home');
    final k = await f.net(() => IdentityVault.instance.get());
    return {
      'name': f.app.user?.name,
      'key_id': k.keyId,
      'device_id': AppConfig.deviceId,
    };
  }

  Future<Map<String, dynamic>> _watchSignout(List<String> texts, int seconds) async {
    final sw = Stopwatch()..start();
    while (f.app.loggedIn && sw.elapsed.inSeconds < seconds) {
      await f.tester.pump(const Duration(milliseconds: 500));
    }
    final secs = sw.elapsedMilliseconds / 1000;
    final out = <String, dynamic>{'signed_out': !f.app.loggedIn, 'seconds': secs};
    if (f.app.loggedIn) return out;
    await f.pumpFor(const Duration(seconds: 3));
    out['login_visible'] =
        await f.appears(find.byKey(const Key('login-link-phone')), seconds: 15);
    out['text_visible'] = texts.any((t) => find.text(t).evaluate().isNotEmpty);
    await f.shot('b-after-unlink');
    out['plain_cache'] = PlainCache.instance.length;
    out['token_cleared'] = await f.net(() => SecretStore.instance.read('token')) == null;
    return out;
  }

  Future<Map<String, dynamic>> _signIn(String phone) async {
    await _toLogin();
    await f.enter(phone, label: f.t.phoneOrEmail);
    await f.enter(Seed.password, index: 1);
    await f.tap(find.widgetWithText(FilledButton, f.t.login), settleSeconds: 5);
    await f.eventually('B signed in', () async => f.app.loggedIn, seconds: 60);
    await _pastOnboarding();
    await f.shot('b-signed-in');
    return {'name': f.app.user?.name};
  }

  Future<Map<String, dynamic>> _findFollow(String name, String text) async {
    await f.openRoute('channels', settleSeconds: 4);
    await _laterBubbles(f);
    await f.tap(find.byKey(const Key('chx-search-entry')), settleSeconds: 3);
    await f.tester.enterText(find.byType(TextField).first, name);
    await f.tester.testTextInput.receiveAction(TextInputAction.search);
    await f.pumpFor(const Duration(seconds: 3));
    final hit = find.descendant(of: find.byType(Scrollable), matching: find.text(name));
    await f.waitFor(hit, seconds: 20, what: 'the channel in the directory');
    await f.shot('b-directory');
    await f.tap(hit.first, settleSeconds: 4);
    await f.waitFor(find.text(text), seconds: 20, what: 'the post on B');
    await f.tap(find.byKey(const Key('chx-follow')), settleSeconds: 3);
    await f.shot('b-following');
    return {'ok': true};
  }

  Future<Map<String, dynamic>> _expectAfterRefresh(String text) async {
    final end = DateTime.now().add(const Duration(seconds: 45));
    while (DateTime.now().isBefore(end)) {
      if (find.text(text).evaluate().isNotEmpty) break;
      await f.tester.fling(find.byType(Scrollable).first, const Offset(0, 500), 1500);
      await f.pumpFor(const Duration(seconds: 3));
    }
    await f.waitFor(find.text(text), seconds: 5, what: 'the new post on B');
    await f.shot('b-new-post');
    return {'ok': true};
  }

  Future<Map<String, dynamic>> _react(String text) async {
    final steps = <String>[];
    final card = find.ancestor(of: find.text(text), matching: find.byType(Card)).first;
    Finder chip(String e) => find.descendant(of: card, matching: find.text(e));
    String countOf(String e) {
      final row = find.ancestor(of: chip(e), matching: find.byType(Row)).first;
      final nums = find.descendant(of: row, matching: find.byType(Text)).evaluate()
          .map((el) => (el.widget as Text).data ?? '')
          .where((s) => s != e)
          .toList();
      return nums.isEmpty ? '0' : nums.first;
    }

    Future<void> tapChip(String e, String what, String wantCount) async {
      await f.scrollToBuilt(chip(e), what: 'reaction $e');
      await f.tester.ensureVisible(chip(e).first);
      await f.pumpFor(const Duration(milliseconds: 400));
      await f.tap(chip(e).first, settleSeconds: 3);
      final got = countOf(e);
      steps.add('$what -> $e count $got');
      if (got != wantCount) throw TestFailure('$what: $e shows "$got", want "$wantCount" ($steps)');
    }

    await tapChip('👍', 'react', '1');
    await f.shot('b-reacted');
    await tapChip('👍', 'tap again = take back', '0');
    await tapChip('❤️', 'react', '1');
    await tapChip('🙏', 'switch', '1');
    if (countOf('❤️') != '0') throw TestFailure('switching kept ❤️ (${countOf('❤️')})');
    await tapChip('🙏', 'tap again = take back', '0');
    await f.shot('b-unreacted');
    return {'steps': steps};
  }

  Future<Map<String, dynamic>> _gate(int id, String text, String name) async {
    await f.backToHome();
    await f.pushScreen(ChannelDetailScreen(channelId: id), settleSeconds: 5);
    final notFound = await f.appears(find.text(f.t.chxNotFoundTitle), seconds: 10);
    final postVisible = find.text(text).evaluate().isNotEmpty;
    await f.shot('b-private-not-found');
    await f.back();
    // the directory never lists it
    await f.openRoute('channels', settleSeconds: 4);
    await f.tap(find.byKey(const Key('chx-search-entry')), settleSeconds: 3);
    await f.tester.enterText(find.byType(TextField).first, name);
    await f.tester.testTextInput.receiveAction(TextInputAction.search);
    await f.pumpFor(const Duration(seconds: 4));
    final inDir = find
        .descendant(of: find.byType(Scrollable), matching: find.text(name))
        .evaluate()
        .isNotEmpty;
    await f.shot('b-private-not-in-directory');
    return {'not_found': notFound, 'post_visible': postVisible, 'in_directory': inDir};
  }
}

void registerLinkChanPeerFlow() {
  realityFlow('lk2_peer', 'My Circle', 'Phone B of the two-phone link/channel proof (commanded by A)',
      (f) async {
    final b = _B(f);
    await f.pumpFor(const Duration(seconds: 3));
    var after = 0;
    for (var i = 0; i < 60; i++) {
      try {
        final h = await f.net(() => _req('POST', '/hello', {'side': 'B', 'status': 'ready'}));
        after = (h['last_id'] as num?)?.toInt() ?? 0;
        break;
      } catch (_) {
        await f.pumpFor(const Duration(seconds: 2));
      }
    }
    final idle = Stopwatch()..start();
    while (idle.elapsed < const Duration(minutes: 12)) {
      Map<String, dynamic> c;
      try {
        c = await f.net(() => _req('GET', '/next?after=$after&wait=2'));
      } catch (_) {
        await f.pumpFor(const Duration(seconds: 1));
        continue;
      }
      if (c['id'] == null) {
        await f.tester.pump(const Duration(milliseconds: 300));
        continue;
      }
      idle.reset();
      final id = (c['id'] as num).toInt();
      after = id;
      final cmd = '${c['cmd']}';
      if (cmd == 'quit') break;
      final args = (c['args'] as Map?)?.cast<String, dynamic>() ?? <String, dynamic>{};
      // ignore: avoid_print
      print('LK2_PEER #$id $cmd ${jsonEncode(args)}');
      Map<String, dynamic> body;
      try {
        body = {'id': id, 'ok': true, 'result': await b.run(cmd, args)};
      } catch (e) {
        await f.shot('b-failed-$cmd');
        body = {'id': id, 'ok': false, 'error': '$e'.split('\n').take(6).join(' ')};
      }
      f.note('#$id $cmd -> ${body['ok']}');
      for (var i = 0; i < 5; i++) {
        try {
          await f.net(() => _req('POST', '/done', body));
          break;
        } catch (_) {
          await f.pumpFor(const Duration(seconds: 1));
        }
      }
    }
  }, timeout: const Duration(minutes: 55));
}

/// A's last flow: let phone B's drive finish.
void registerLinkChanQuitFlow() {
  realityFlow('lk2_zz_quit', 'My Circle', 'Two-phone proof: tell phone B to finish', (f) async {
    try {
      await f.net(() => _req('POST', '/cmd', {'cmd': 'quit', 'args': {}}));
    } catch (_) {}
  }, boot: false, timeout: const Duration(minutes: 1));
}

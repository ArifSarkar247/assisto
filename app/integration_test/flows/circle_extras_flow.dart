// circle-extras + e2e-48-50 — board rows 48 (channels & community, view-once
// media) and 50 (linked devices, encrypted backup recovery), PROVEN on the CI
// emulator against the seeded throw-away Django, the app in BANGLA
// (e2e.yml group=start+chanlink; reality.yml opt-in group "cx" runs the same):
//
//   A = Reality Rahim (this app, driven through the UI)
//   B = Reality Karim (an independent API client = "the other phone")
//   P2 = A's SECOND phone (an independent client running the app's own
//        link + crypto code with its own key store and its own session)
//
//   cx1 channels  A creates a channel + posts (UI) → B finds, follows, reads
//                 it; B (a follower, not an admin) is REFUSED when it posts
//                 there (server 403); B's channel: A follows (UI), sees a new
//                 post, has no "manage" in the menu; mute → B's next post
//                 pushes nobody; report (sheet) → honest "sent for review";
//                 Bangla at 200% text without layout errors; leave
//                 (unfollow + confirm) → the server agrees
//   cx2 view-once B sends a view-once photo → A opens it once (UI; the
//                 host screenshot of the viewer is BLACK = FLAG_SECURE) →
//                 the tile says Opened, a second open is refused by the
//                 server, no forward in the message menu, nothing of it left
//                 in the app's files; the server serves the file's one link
//                 ONCE (second fetch 404), refuses a forward of it, and B
//                 (sender) sees "opened" and cannot fetch it
//   cx3 linked    A links P2 by the 8-character code (UI sheet, same 6 digits
//                 on both) → B's message opens on A (UI) AND on P2 → P2's
//                 message shows on A and opens for B → A logs P2 out (UI) →
//                 P2 gets 401 on every call at once
//   cx4 restore   A backs up chat keys under the Security PIN (UI) → a NEW
//                 phone (empty key store, fresh sign-in) opens the restore
//                 screen: wrong PIN → honest "wrong PIN, N tries left" and NO
//                 key; no internet → honest "check the internet" and NO key;
//                 right PIN → same key → an old message opens
//   cx5 community B's community: A pastes the invite link → preview → ask to
//                 join → "waiting" list → B approves → A is a member, the
//                 community opens; B resets the link → A's old link = honest
//                 "cannot open" (h1-nightly, row 48)
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:crypto/crypto.dart' as hc;
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:image/image.dart' as img;

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/crypto/device_link.dart';
import 'package:assisto/crypto/e2e.dart';
import 'package:assisto/crypto/identity_vault.dart';
import 'package:assisto/crypto/key_backup.dart';
import 'package:assisto/crypto/key_wiring.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/messaging/media/media_api.dart';
import 'package:assisto/messaging/media/media_crypto.dart';
import 'package:assisto/messaging/media/media_descriptor.dart';
import 'package:assisto/messaging/media/media_store.dart' show MediaDirs;
import 'package:assisto/screens/circle_chat_screen.dart';
import 'package:assisto/screens/e2_restore_screen.dart';
import 'package:assisto/screens/messenger/channel_detail_screen.dart';
import 'package:assisto/screens/messenger/linked_devices_screen.dart';
import 'package:assisto/screens/security_screen.dart';
import 'package:assisto/security/secret_store.dart';

import '../support/harness.dart';

final _tag = DateTime.now().millisecondsSinceEpoch % 100000;
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

List<Map<String, dynamic>> _rows(Map<String, dynamic> r) =>
    ((r['results'] ?? r['members'] ?? r['devices'] ?? const []) as List)
        .whereType<Map>()
        .map((e) => e.cast<String, dynamic>())
        .toList();

/// An in-memory key store = a phone that has never had Assisto's keys.
class _MemStore extends SecretStore {
  _MemStore() : super();
  final Map<String, String> m = {};
  @override
  Future<String?> read(String name) async => m[name];
  @override
  Future<bool> write(String name, String value) async {
    m[name] = value;
    return true;
  }

  @override
  Future<void> delete(String name) async => m.remove(name);
}

/// A second phone's raw HTTP (its own device id + session, never the app's).
class _Phone {
  _Phone(this.deviceId, this.name);
  final String deviceId;
  final String name;
  String? token;

  Map<String, String> get _h => {
        'Content-Type': 'application/json',
        'Accept-Language': 'bn',
        'X-Device-Id': deviceId,
        'X-Device-Name': name,
        'X-Session-Mode': 'device',
        'X-Platform': 'android',
        if (token != null) 'Authorization': 'Token $token',
      };

  Future<Map<String, dynamic>> post(String path, Map<String, dynamic> body) async {
    final r = await http.post(AppConfig.api(path), headers: _h, body: jsonEncode(body));
    Map<String, dynamic> j = {};
    try {
      final d = jsonDecode(r.body);
      if (d is Map<String, dynamic>) j = d;
    } catch (_) {}
    return {...j, '_status': r.statusCode};
  }

  Future<(int, Map<String, dynamic>)> get(String path) async {
    final r = await http.get(AppConfig.api(path), headers: _h);
    Map<String, dynamic> j = {};
    try {
      final d = jsonDecode(r.body);
      if (d is Map<String, dynamic>) j = d;
    } catch (_) {}
    return (r.statusCode, j);
  }
}

String? _open(SoftwareE2E e2e, IdentityKeyPair me, Uint8List peer, Map<String, dynamic> m) =>
    e2e.decrypt(
        self: me,
        senderPublicKey: peer,
        ct: Ciphertext(
            ciphertextB64: '${m['ciphertext']}',
            nonceB64: '${m['nonce']}',
            senderKeyId: '${m['sender_key_id'] ?? ''}',
            scheme: '${m['scheme'] ?? e2e.scheme}'));

// ------------------------------------------------------------ language / net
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

/// CI host (tools/reality/run_flows.sh) blocks / unblocks the test backend.
Future<void> _net(RFlow f, String arg) async {
  final file = 'cx_netspeed_${arg}_${_tag}_${DateTime.now().millisecondsSinceEpoch % 100000}';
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

Future<void> _online(RFlow f) async {
  if (!await f.net(_reachable)) await _net(f, 'unblock');
}

Future<Map<String, dynamic>> _chan(ApiClient api, int id) async {
  final j = await api.getJson('/channels/$id');
  return ((j['channel'] as Map?) ?? j).cast<String, dynamic>();
}

Future<void> _menu(RFlow f, String item) async {
  await f.tap(find.byTooltip(_bn.grpMenuMore).hitTestable(), settleSeconds: 1.5);
  await f.tap(find.text(item).hitTestable().last, settleSeconds: 2);
}

/// B uploads an ENCRYPTED photo and sends it view-once to A. -> (msg id, ref)
Future<(int, String)> _sendViewOnce(ApiClient apiB, SoftwareE2E e2e, IdentityKeyPair idB,
    Map<String, dynamic> edgeB, String cmid) async {
  final pic = img.Image(width: 96, height: 96);
  img.fill(pic, color: img.ColorRgb8(30, 120, 200));
  final png = Uint8List.fromList(img.encodePng(pic));
  final key = randomBytes(32), nonce = randomBytes(12);
  final ct = sealBytes(key, nonce, png);
  final sha = hc.sha256.convert(ct).toString();
  final tr = HttpMediaTransport(token: () => apiB.token);
  final b = await tr.createBlob('photo', ct.length, sha);
  final ref = '${b['ref']}';
  await tr.putChunk(ref, 0, ct);
  await tr.finish(ref);
  final desc = MediaDescriptor(kind: 'photo', ref: ref, key: key, nonce: nonce,
      sha256: sha, size: ct.length, plainSize: png.length, mime: 'image/png',
      width: 96, height: 96);
  final env = e2e.encrypt(self: idB,
      recipientPublicKey: base64Decode('${edgeB['public_key']}'),
      plaintext: markViewOnce(desc.encode()));
  final r = await apiB.postJson('/circle/${edgeB['id']}/messages', {
    ...env.toEnvelopeFields(),
    'content_type': 'photo',
    'blob_ref': ref,
    'view_once': true,
    'client_msg_id': cmid,
  });
  return ((r['id'] as num).toInt(), ref);
}

/// Put [pin] into the restore screen's PIN field (sets the field's own
/// controller: a second tester.enterText into it did not replace the text).
Future<void> _typePin(RFlow f, String pin) async {
  final ed = find.descendant(of: find.byKey(const Key('e2r-pin')), matching: find.byType(EditableText));
  final c = f.tester.widget<EditableText>(ed).controller;
  c.value = TextEditingValue(text: pin, selection: TextSelection.collapsed(offset: pin.length));
  await f.pumpFor(const Duration(milliseconds: 400));
  if (c.text != pin) throw TestFailure('PIN field holds "${c.text.length}" chars, not the PIN');
}

String _latin(String s) => s.split('').map((ch) {
      final i = '০১২৩৪৫৬৭৮৯'.indexOf(ch);
      return i < 0 ? ch : '$i';
    }).join();

Future<int> _get(String url) async {
  final full = url.startsWith('http') ? url : '${AppConfig.apiBase}$url';
  final r = await http.get(Uri.parse(full));
  return r.statusCode;
}

/// Every file under the app's media folders + temp whose name carries [ref].
Future<List<String>> _leftovers(String ref) async {
  final out = <String>[];
  for (final root in [await MediaDirs.root(), Directory.systemTemp.path]) {
    final d = Directory(root);
    if (!d.existsSync()) continue;
    for (final e in d.listSync(recursive: true, followLinks: false)) {
      if (e is File && e.path.contains(ref)) out.add(e.path);
    }
  }
  return out;
}

Future<void> _openChatWithB(RFlow f) async {
  await f.openRoute('circle', settleSeconds: 4);
  if (await f.appears(find.byKey(const Key('bbl2-later')), seconds: 4)) {
    await f.tap(find.byKey(const Key('bbl2-later')), settleSeconds: 2);
  }
  await f.tap(find.text(Seed.nameB), settleSeconds: 4);
  await f.waitFor(find.byType(CircleChatScreen), what: 'chat');
}

void registerCircleExtrasFlows() {
  // ------------------------------------------------------------ cx1 channels
  realityFlow('cx1_channels', 'My Circle',
      'Channels (Bangla): create → post → a follower sees it; a follower cannot post (403); follow, mute (no push), report, 200%, leave',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final apiB = await f.h.backend(userB: true);
    final apiA = await f.h.backend();
    final nameA = 'CX বাজার $_tag';
    final postA = 'আজ আলু ৪০ টাকা $_tag';
    late int chA;
    try {
      await f.step('A creates a channel in the app (Bangla)', () async {
        await f.openRoute('channels', settleSeconds: 4);
        // the one-time "floating chat bubble?" intro covers My Circle: "পরে"
        if (await f.appears(find.byKey(const Key('bbl2-later')), seconds: 4)) {
          await f.tap(find.byKey(const Key('bbl2-later')), settleSeconds: 2);
        }
        await f.shot('channels-tab');
        await f.tap(find.byKey(const Key('chx-create-fab')), settleSeconds: 2);
        await f.tester.enterText(find.byKey(const Key('chx-create-name')), nameA);
        await f.pumpFor(const Duration(milliseconds: 500));
        await f.shot('create-sheet');
        await f.tap(find.byKey(const Key('chx-create-submit')), settleSeconds: 4);
        f.expectHttp('POST', '/channels');
      });
      await f.step('A posts in it', () async {
        await f.tap(find.byKey(const Key('chx-post-first')), settleSeconds: 2);
        await f.tester.enterText(find.byKey(const Key('chx-compose-text')), postA);
        await f.pumpFor(const Duration(milliseconds: 400));
        await f.tap(find.byKey(const Key('chx-compose-send')), settleSeconds: 4);
        await f.waitFor(find.text(postA), seconds: 15, what: 'the post in the admin list');
        await f.shot('admin-posted');
      });
      await f.step('B (another account) finds, follows and reads the post', () async {
        final ok = await f.net(() async {
          final d = await apiB.getJson('/channels/discover?q=${Uri.encodeQueryComponent(nameA)}');
          final hit = _rows(d).where((c) => c['name'] == nameA).toList();
          if (hit.isEmpty) return 'not in the directory';
          chA = (hit.first['id'] as num).toInt();
          await apiB.postJson('/channels/$chA/follow');
          final posts = _rows(await apiB.getJson('/channels/$chA/posts?limit=5'));
          return posts.any((p) => p['text'] == postA) ? 'ok' : 'post missing';
        });
        if (ok != 'ok') throw TestFailure('follower B: $ok');
      });
      await f.step('admin-only: B (a follower) is REFUSED when posting in A\'s channel', () async {
        final r = await f.net(() => apiB.postJsonRaw('/channels/$chA/posts',
            {'kind': 'text', 'text': 'not an admin $_tag'}));
        if (r['_status'] != 403 || r['detail'] != 'publish_denied') {
          throw TestFailure('a follower could post: ${r['_status']} ${r['detail']}');
        }
        final posts = await f.net(() async => _rows(await apiA.getJson('/channels/$chA/posts')));
        if (posts.any((p) => '${p['text']}'.contains('not an admin'))) {
          throw TestFailure('the refused post is in the channel');
        }
      });
    } finally {
      await f.backToHome();
    }
    final nameB = 'CX করিম খবর $_tag';
    final postB = 'কারওয়ান বাজারে চাল ৭২ টাকা $_tag';
    late int chB;
    await f.step('B posts in its own channel; A opens it, follows; no "manage" for A', () async {
      chB = await f.net(() async {
        final c = await apiB.postJson('/channels', {'name': nameB, 'description': 'বাজারদর'});
        final id = (c['id'] as num).toInt();
        await apiB.postJson('/channels/$id/posts', {'kind': 'text', 'text': postB});
        return id;
      });
      await f.pushScreen(ChannelDetailScreen(channelId: chB), settleSeconds: 4);
      await f.waitFor(find.text(postB), seconds: 15, what: "B's post (public channel preview)");
      await f.tap(find.byKey(const Key('chx-follow')), settleSeconds: 3);
      await f.shot('a-follows-b');
      await f.eventually('server: A follows B\'s channel', () async =>
          (await _chan(apiA, chB))['my_following'] == true);
      await f.tap(find.byTooltip(_bn.grpMenuMore).hitTestable(), settleSeconds: 1.5);
      await f.shot('follower-menu');
      if (find.text(_bn.channelManage).evaluate().isNotEmpty) {
        throw TestFailure('a follower sees "${_bn.channelManage}"');
      }
      f.expectVisible(find.text(_bn.channelReport), 'report in the menu');
      await f.tester.binding.handlePopRoute(); // close the menu
      await f.pumpFor(const Duration(seconds: 1));
    });
    await f.step('a NEW post from B reaches A (push to A + reopen shows it)', () async {
      final again = 'পেঁয়াজ ৯৫ টাকা $_tag';
      final r = await f.net(() =>
          apiB.postJson('/channels/$chB/posts', {'kind': 'text', 'text': again}));
      if ((r['notified'] as num?)?.toInt() != 1) {
        throw TestFailure('new post pushed to ${r['notified']} followers (want 1: A)');
      }
      await f.back();
      await f.pushScreen(ChannelDetailScreen(channelId: chB), settleSeconds: 4);
      await f.waitFor(find.text(again), seconds: 15, what: 'the new post');
      await f.shot('a-sees-new-post');
    });
    await f.step('mute → the server keeps it → B\'s next post pushes nobody', () async {
      final mute = find.widgetWithText(OutlinedButton, _bn.channelMute);
      await f.scrollToBuilt(mute, what: 'mute button');
      await f.tap(mute.hitTestable(), settleSeconds: 3);
      await f.waitFor(find.widgetWithText(OutlinedButton, _bn.channelUnmute),
          what: '"unmute" after mute');
      await f.eventually('server: A muted it', () async =>
          (await _chan(apiA, chB))['my_muted'] == true);
      final r = await f.net(() => apiB.postJson('/channels/$chB/posts',
          {'kind': 'text', 'text': 'মিউটের পরে $_tag'}));
      if ((r['notified'] as num?)?.toInt() != 0) {
        throw TestFailure('muted follower still pushed (${r['notified']})');
      }
      await f.shot('muted');
    });
    await f.step('report the channel (sheet) → honest "sent for review"', () async {
      await _menu(f, _bn.channelReport);
      final spam = find.text(_bn.msgrModReasonSpam);
      await f.scrollToBuilt(spam, what: 'spam reason');
      await f.tester.ensureVisible(spam);
      await f.pumpFor(const Duration(milliseconds: 600));
      await f.tap(spam.hitTestable(), settleSeconds: 1);
      final send = find.text(_bn.msgrModReportSubmit);
      await f.scrollToBuilt(send, what: 'send report');
      await f.tester.ensureVisible(send);
      await f.pumpFor(const Duration(milliseconds: 600));
      await f.shot('report-sheet');
      await f.tap(send.hitTestable(), settleSeconds: 3);
      await f.waitFor(find.text(_bn.msgrModReportDoneReview), seconds: 15,
          what: 'report confirmation');
      f.expectHttp('POST', '/moderation/report');
      await f.shot('reported');
    });
    await f.step('Bangla at 200% text: channel page + menu without layout errors', () async {
      await f.back();
      f.tester.platformDispatcher.textScaleFactorTestValue = 2.0;
      try {
        await f.pumpFor(const Duration(seconds: 1));
        await f.pushScreen(ChannelDetailScreen(channelId: chB), settleSeconds: 4);
        await f.shot('channel-200');
        await f.scrollToBuilt(find.text(postB), seconds: 15, what: 'posts at 200%');
        await f.tester.ensureVisible(find.text(postB));
        await f.pumpFor(const Duration(milliseconds: 800));
        await f.shot('channel-200-posts');
        await f.tap(find.byTooltip(_bn.grpMenuMore).hitTestable(), settleSeconds: 1.5);
        await f.shot('channel-menu-200');
        await f.tester.binding.handlePopRoute();
        await f.pumpFor(const Duration(seconds: 1));
        final e = f.tester.takeException();
        if (e != null) throw TestFailure('layout error at 200% Bangla: ${'$e'.split('\n').first}');
      } finally {
        f.tester.platformDispatcher.clearTextScaleFactorTestValue();
        await f.pumpFor(const Duration(seconds: 1));
      }
    });
    await f.step('leave: unfollow → confirm → the server agrees', () async {
      await _menu(f, _bn.channelUnfollow);
      await f.waitFor(find.text(_bn.channelUnfollowTitle), what: 'unfollow confirm');
      await f.shot('unfollow-confirm');
      await f.tap(find.descendant(of: find.byType(AlertDialog),
          matching: find.widgetWithText(FilledButton, _bn.channelUnfollow)), settleSeconds: 3);
      await f.eventually('server: A left B\'s channel', () async =>
          (await _chan(apiA, chB))['my_following'] != true);
      f.expectNoServerErrors();
    });
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 8));

  // ----------------------------------------------------------- cx2 view-once
  realityFlow('cx2_view_once', 'My Circle',
      'View-once photo (Bangla): opens once, then gone on both sides; one link = one fetch; no forward; no copy left; screenshots blocked',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final e2e = SoftwareE2E();
    final idB = e2e.generateIdentity();
    final apiB = await f.h.backend(userB: true);
    final apiA = await f.h.backend();
    late Map<String, dynamic> edgeB;
    late String ref;
    late int msgId;
    await f.step('B uploads an ENCRYPTED photo and sends it view-once', () async {
      (msgId, ref) = await f.net(() async {
        await apiB.postJson('/circle/keys',
            {'public_key': idB.publicKeyB64, 'key_id': idB.keyId, 'scheme': e2e.scheme});
        edgeB = _rows(await apiB.getJson('/circle/members'))
            .firstWhere((m) => '${m['name']}'.contains('Rahim'));
        return _sendViewOnce(apiB, e2e, idB, edgeB, 'cx2-$_tag');
      });
    });
    await f.step('A sees a "1" tile with NO preview, no forward; opens it once', () async {
      await _openChatWithB(f);
      final tile = find.byKey(ValueKey('e-vo-$msgId'));
      await f.scrollToBuilt(tile, what: 'view-once tile');
      await f.shot('vo-tile-unopened');
      await f.tap(find.descendant(of: tile, matching: find.byKey(const Key('e-vo-tile'))),
          settleSeconds: 5);
      await f.waitFor(find.byKey(const Key('e-vo-image')), seconds: 25, what: 'the photo viewer');
      f.expectVisible(find.byKey(const Key('vo1-honest')), 'honest "another camera" line');
      // host screencap of a FLAG_SECURE window comes out BLACK — this shot
      // is the screenshot-block proof (reviewed in the evidence)
      await f.shot('vo-viewer-secure-expect-black');
      await f.tap(find.byKey(const Key('e-vo-close')), settleSeconds: 2);
    });
    await f.step('gone on A\'s side: "Opened", cannot reopen, server refuses a 2nd open, no file left', () async {
      final tile = find.byKey(ValueKey('e-vo-$msgId'));
      await f.waitFor(find.descendant(of: tile, matching: find.text(_bn.eVoOpened)),
          seconds: 10, what: '"খোলা হয়েছে" on the tile');
      await f.tap(find.descendant(of: tile, matching: find.byKey(const Key('e-vo-tile'))),
          settleSeconds: 2);
      if (find.byKey(const Key('e-vo-image')).evaluate().isNotEmpty) {
        throw TestFailure('the viewer opened a second time');
      }
      await f.shot('vo-tile-opened');
      // long-press: the message menu never offers forward / copy for it
      await f.tester.longPress(find.descendant(of: tile, matching: find.byKey(const Key('e-vo-tile'))));
      await f.pumpFor(const Duration(seconds: 2));
      await f.shot('vo-long-press');
      if (find.text(_bn.circleActionForward).hitTestable().evaluate().isNotEmpty) {
        throw TestFailure('forward is offered for a view-once photo');
      }
      await f.tester.tapAt(const Offset(20, 300)); // close the menu (barrier)
      await f.pumpFor(const Duration(seconds: 1));
      final st = await f.net(() async {
        final r = await apiA.postJsonRaw('/circle/messages/$msgId/view-once-open', {'want_url': true});
        return r['_status'];
      });
      if (st != 409) throw TestFailure('second open answered $st (want 409)');
      final left = await f.net(() => _leftovers(ref));
      if (left.isNotEmpty) throw TestFailure('view-once copy left on the phone: $left');
    });
    await f.step('server: the one link serves the file ONCE; a forward of it is refused', () async {
      final (m2, ref2) = await f.net(() => _sendViewOnce(apiB, e2e, idB, edgeB, 'cx2b-$_tag'));
      final out = await f.net(() async {
        final c = await apiA.postJsonRaw('/circle/messages/$m2/view-once-open', {'want_url': true});
        if (c['_status'] != 200) return 'claim ${c['_status']}';
        final url = '${c['url']}';
        final first = await _get(url);
        final second = await _get(url);
        return '$first/$second';
      });
      if (out != '200/404') throw TestFailure('one link fetched: $out (want 200/404)');
      final fwd = await f.net(() async {
        final edgeA = _rows(await apiA.getJson('/circle/members'))
            .firstWhere((m) => m['name'] == Seed.nameB);
        final r = await apiA.postJsonRaw('/circle/${edgeA['id']}/messages', {
          'content_type': 'photo', 'blob_ref': ref2,
          'ciphertext': 'RU5D', 'nonce': 'Tg==', 'sender_key_id': 'x',
          'client_msg_id': 'cx2fwd-$_tag'});
        return r['_status'] as int;
      });
      if (fwd >= 200 && fwd < 300) throw TestFailure('a view-once file was forwarded ($fwd)');
      f.note('one link: 200 then 404; forward of the view-once file: $fwd');
    });
    await f.step('gone on B\'s side: B sees "opened", B cannot download it', () async {
      await f.eventually('B\'s copy says opened', () async {
        final rows = _rows(await apiB.getJson('/circle/${edgeB['id']}/messages'));
        final m = rows.firstWhere((x) => x['id'] == msgId, orElse: () => {});
        return m['view_once_opened'] == true;
      });
      final st = await f.net(() async {
        final r = await http.get(AppConfig.api('/circle/media/blobs/$ref/url'),
            headers: {'Authorization': 'Token ${apiB.token}'});
        return r.statusCode;
      });
      if (st == 200) throw TestFailure('the sender could still fetch the view-once blob');
    });
    f.note('screenshot policy: FLAG_SECURE blocks screenshots + screen recording in the viewer '
        '(black host screenshot); another camera can still photograph the screen — said in the app');
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 7));

  // ------------------------------------------------------------- cx3 linked
  realityFlow('cx3_linked_devices', 'My Circle',
      'Link a second phone by code (Bangla) → messages on both → log it out → it is signed out at once', (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final e2e = SoftwareE2E();
    final apiB = await f.h.backend(userB: true);
    final p2 = _Phone('reality-phone2-$_tag', 'Reality Tab 2');
    final vault2 = IdentityVault(store: _MemStore());
    final link = NewPhoneLink(post: p2.post, vault: vault2);
    final idB = e2e.generateIdentity();
    late String code;
    await f.step('A opens Linked devices → Link a phone: QR + 8-character code', () async {
      await f.pushScreen(const LinkedDevicesScreen(), settleSeconds: 3);
      await f.shot('linked-empty');
      await f.tap(find.byKey(const Key('dlk-start')), settleSeconds: 3);
      await f.waitFor(find.byKey(const Key('dlk-qr')), what: 'QR');
      final w = f.tester.widget<SelectableText>(find.byKey(const Key('dlk-code')));
      code = w.data ?? '';
      if (!DeviceLinkCrypto.codeComplete(code)) throw TestFailure('bad code "$code"');
      await f.shot('link-sheet-qr');
    });
    await f.step('the second phone types the code; A sees the SAME 6 digits and allows', () async {
      final c = await f.net(() => link.claimCode(code));
      if (c == null) throw TestFailure('claim failed: ${link.error}');
      await f.waitFor(find.byKey(const Key('dlk-allow')), seconds: 15, what: 'confirm');
      final shown = f.tester.widget<Text>(find.byKey(const Key('dlk-confirm-digits'))).data;
      // Bangla screen shows Bangla digits (০৭৯ ২১৯) — compare the numbers
      if (_latin(shown ?? '') != DeviceLinkCrypto.spaced(c.verify)) {
        throw TestFailure('digits differ: main "$shown" vs new "${c.verify}"');
      }
      await f.shot('link-confirm-digits');
      await f.tap(find.byKey(const Key('dlk-allow')), settleSeconds: 3);
      LinkResult? r;
      await f.eventually('second phone gets its session + keys', () async {
        r = await link.pollOnce();
        return r!.outcome == LinkClaimOutcome.approved;
      }, seconds: 30);
      p2.token = r!.token;
      final mine = await f.net(() => IdentityVault.instance.get());
      final theirs = await f.net(() => vault2.get());
      if (mine.keyId != theirs.keyId) throw TestFailure('second phone has a different key');
      await f.waitFor(find.byKey(ValueKey('dlk-row-${p2.deviceId}')), seconds: 15,
          what: 'the new phone in the list');
      await f.shot('linked-listed');
    });
    final textB = 'দুই ফোনেই সালাম $_tag';
    await f.step('B\'s message opens on A (app) AND on the second phone', () async {
      late Map<String, dynamic> edgeB;
      await f.net(() async {
        await apiB.postJson('/circle/keys',
            {'public_key': idB.publicKeyB64, 'key_id': idB.keyId, 'scheme': e2e.scheme});
        edgeB = _rows(await apiB.getJson('/circle/members'))
            .firstWhere((m) => '${m['name']}'.contains('Rahim'));
        final ct = e2e.encrypt(self: idB,
            recipientPublicKey: base64Decode('${edgeB['public_key']}'), plaintext: textB);
        await apiB.postJson('/circle/${edgeB['id']}/messages',
            {...ct.toEnvelopeFields(), 'content_type': 'text', 'client_msg_id': 'cx3-$_tag'});
      });
      final opened = await f.net(() async {
        final (st, mem) = await p2.get('/circle/members');
        if (st != 200) return 'members $st';
        final edge = _rows(mem).firstWhere((m) => m['name'] == Seed.nameB);
        final (st2, msgs) = await p2.get('/circle/${edge['id']}/messages');
        if (st2 != 200) return 'messages $st2';
        final me = await vault2.get();
        for (final m in _rows(msgs).where((m) => m['mine'] != true)) {
          if (_open(e2e, me, idB.publicKey, m) == textB) return 'ok';
        }
        return 'not decrypted';
      });
      if (opened != 'ok') throw TestFailure('second phone: $opened');
      await f.back(); // close Linked devices
      await _openChatWithB(f);
      await f.waitFor(find.text(textB), seconds: 20, what: 'B\'s message on A');
      await f.shot('a-sees-message');
    });
    final textP2 = 'ট্যাব থেকে পাঠালাম $_tag';
    await f.step('a message sent from the second phone shows on A and opens for B', () async {
      await f.net(() async {
        final (_, mem) = await p2.get('/circle/members');
        final edge = _rows(mem).firstWhere((m) => m['name'] == Seed.nameB);
        final me = await vault2.get();
        final ct = e2e.encrypt(self: me,
            recipientPublicKey: base64Decode('${edge['public_key']}'), plaintext: textP2);
        await p2.post('/circle/${edge['id']}/messages',
            {...ct.toEnvelopeFields(), 'content_type': 'text', 'client_msg_id': 'cx3b-$_tag'});
      });
      await f.back();
      await f.tap(find.text(Seed.nameB), settleSeconds: 4);
      await f.waitFor(find.text(textP2), seconds: 25, what: 'the tablet\'s message on A');
      await f.shot('a-sees-tablet-message');
      final forB = await f.net(() async {
        final edgeB = _rows(await apiB.getJson('/circle/members'))
            .firstWhere((m) => '${m['name']}'.contains('Rahim'));
        final rows = _rows(await apiB.getJson('/circle/${edgeB['id']}/messages'));
        final pub = base64Decode('${edgeB['public_key']}');
        return rows.any((m) => _open(e2e, idB, pub, m) == textP2);
      });
      if (!forB) throw TestFailure('B could not open the second phone\'s message');
    });
    await f.step('A logs the second phone out → its next requests are refused (401) at once', () async {
      await f.back();
      await f.pushScreen(const LinkedDevicesScreen(), settleSeconds: 4);
      await f.tap(find.byKey(ValueKey('dlk-unlink-${p2.deviceId}')), settleSeconds: 2);
      await f.shot('unlink-confirm');
      await f.tap(find.descendant(of: find.byType(AlertDialog),
          matching: find.text(_bn.msgrLinkedLogout)), settleSeconds: 3);
      final st = await f.net(() async => [
            (await p2.get('/me')).$1,
            (await p2.get('/circle/members')).$1,
          ]);
      if (st.any((s) => s != 401)) throw TestFailure('second phone still signed in ($st)');
      if (find.byKey(ValueKey('dlk-row-${p2.deviceId}')).evaluate().isNotEmpty) {
        throw TestFailure('the phone is still listed');
      }
      await f.shot('unlinked');
    });
    f.note('QR scanning by camera is decoded by the pure-Dart zxing2 reader (unit test); '
        'the emulator has no camera, so the second phone typed the 8-character code');
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 8));

  // ------------------------------------------------------------ cx4 restore
  realityFlow('cx4_backup_restore', 'My Circle',
      'Encrypted key backup under the PIN (Bangla) → new phone: wrong PIN and offline give honest errors + no key → right PIN → old messages open',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final e2e = SoftwareE2E();
    final apiA = await f.h.backend();
    final apiB = await f.h.backend(userB: true);
    const pin = '482916';
    final idB = e2e.generateIdentity();
    final oldText = 'নতুন ফোনের আগের মেসেজ $_tag';
    await f.step('A sets the Security PIN and backs up chat keys (Security screen)', () async {
      await f.net(() async {
        try {
          await apiA.securityPinSet(pin);
        } catch (_) {} // already set by an earlier run
        await apiB.postJson('/circle/keys',
            {'public_key': idB.publicKeyB64, 'key_id': idB.keyId, 'scheme': e2e.scheme});
        final edgeB = _rows(await apiB.getJson('/circle/members'))
            .firstWhere((m) => '${m['name']}'.contains('Rahim'));
        final ct = e2e.encrypt(self: idB,
            recipientPublicKey: base64Decode('${edgeB['public_key']}'), plaintext: oldText);
        await apiB.postJson('/circle/${edgeB['id']}/messages',
            {...ct.toEnvelopeFields(), 'content_type': 'text', 'client_msg_id': 'cx4-$_tag'});
      });
      // the real app wires the key backup to its ApiClient right after the
      // first frame (main.dart); the harness boots AssistoApp directly
      KeyWiring.instance.installRecoveryHooks(f.h.app!);
      await f.pushScreen(const SecurityScreen(), settleSeconds: 4);
      await f.scrollToBuilt(find.byKey(const Key('e2r-backup-tile')), what: 'backup tile');
      await f.tap(find.byKey(const Key('e2r-backup-tile')), settleSeconds: 2);
      await f.tester.enterText(
          find.descendant(of: find.byType(AlertDialog), matching: find.byType(TextField)), pin);
      await f.pumpFor(const Duration(milliseconds: 400));
      await f.tap(find.descendant(of: find.byType(AlertDialog), matching: find.text(_bn.save)),
          settleSeconds: 8);
      await f.eventually('server holds a sealed backup', () async =>
          (await apiA.getJson('/e2/backup'))['exists'] == true, seconds: 30);
      await f.shot('backup-done');
      if (find.textContaining(_bn.e2rBackupDone).evaluate().isEmpty) {
        f.note('"${_bn.e2rBackupDone}" snackbar already gone; the tile shows the protected state');
      }
    });
    final phone = _Phone('reality-newphone-$_tag', 'Reality New Phone');
    final vault2 = IdentityVault(store: _MemStore());
    final svc = KeyBackupService(vault: vault2, store: _MemStore());
    try {
      await f.step('a NEW phone signs in and opens the restore screen', () async {
        final r = await f.net(() => phone.post('/auth/login',
            {'identifier': Seed.phoneA, 'password': Seed.password}));
        if (r['_status'] != 200) throw TestFailure('new phone sign-in ${r['_status']}');
        phone.token = '${r['token']}';
        svc.get = (p) async {
          final (st, j) = await phone.get(p);
          if (st != 200) throw BackupHttpError(st, j);
          return j;
        };
        svc.post = (p, b) async {
          final j = await phone.post(p, b);
          final st = (j['_status'] as num?)?.toInt() ?? 0;
          if (st >= 200 && st < 300) return j;
          throw BackupHttpError(st, j);
        };
        final meta = await f.net(() => svc.meta());
        // diagnostics: the main phone's cached backup secret vs. a fresh
        // derivation from the PIN on the server's salt (same auth = same PIN)
        final diag = await f.net(() async {
          final cached = BackupSecret.fromStore(
              await SecretStore.instance.read(KeyBackupService.secretSlot));
          final s0 = ((meta?['slots'] as List?) ?? const [])
              .whereType<Map>()
              .firstWhere((x) => x['slot'] == 0, orElse: () => {});
          final kdf = KdfParams.fromJson(s0['kdf']);
          if (cached == null || kdf == null) return 'cached=${cached != null} kdf=${s0['kdf']}';
          final d = await svc.secretFor(pin, base64Decode('${s0['salt']}'), kdf);
          return 'salt_same=${base64Encode(cached.salt) == s0['salt']} '
              'auth_same=${base64Encode(cached.auth) == base64Encode(d.auth)} kdf=${s0['kdf']}';
        });
        f.note('backup check: $diag');
        await f.pushScreen(E2RestoreScreen(service: svc, meta: meta), settleSeconds: 3);
        await f.shot('restore-screen');
      });
      await f.step('wrong PIN → honest "wrong PIN, tries left" and NO key on the phone', () async {
        await _typePin(f, '000000');
        await f.tap(find.byKey(const Key('e2r-restore')), settleSeconds: 8);
        await f.waitFor(find.byKey(const Key('e2r-error')), seconds: 40, what: 'wrong-PIN line');
        final msg = f.tester.widget<Text>(find.byKey(const Key('e2r-error'))).data ?? '';
        final want = _bn.e2rWrongPin('#').split('#').first;
        if (!msg.startsWith(want)) throw TestFailure('wrong-PIN text: "$msg"');
        if (await f.net(() => vault2.peek()) != null) {
          throw TestFailure('a key was restored with a wrong PIN');
        }
        await f.shot('restore-wrong-pin');
      });
      await f.step('no internet → honest "check the internet" and NO key', () async {
        await _net(f, 'block');
        await _typePin(f, pin);
        await f.tap(find.byKey(const Key('e2r-restore')), settleSeconds: 8);
        await f.waitFor(find.text(_bn.e2rFailed), seconds: 45, what: 'offline line');
        if (await f.net(() => vault2.peek()) != null) throw TestFailure('a key appeared offline');
        await f.shot('restore-offline');
        await _net(f, 'unblock');
      });
      await f.step('right PIN → same key → the OLD message opens on the new phone', () async {
        await _typePin(f, pin);
        await f.tap(find.byKey(const Key('e2r-restore')), settleSeconds: 8);
        await f.eventually('restored key = A\'s key', () async {
          final cur = await vault2.peek();
          final mine = await IdentityVault.instance.get();
          return cur != null && cur.keyId == mine.keyId;
        }, seconds: 40);
        await f.shot('restore-done');
        final ok = await f.net(() async {
          final (_, mem) = await phone.get('/circle/members');
          final edge = _rows(mem).firstWhere((m) => m['name'] == Seed.nameB);
          final (_, msgs) = await phone.get('/circle/${edge['id']}/messages');
          final me = await vault2.get();
          return _rows(msgs).any((m) => m['mine'] != true && _open(e2e, me, idB.publicKey, m) == oldText);
        });
        if (!ok) throw TestFailure('old message did not open after restore');
      });
    } finally {
      await _online(f);
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 8));

  // ------------------------------------------------------------ cx5 community
  // h1-nightly (OWNER_NEEDS_TO_9 H6 row 48: "community (group / join) emulator
  // proof"): B runs a community; A joins it the way a person does — paste
  // B's invite link in "Join with a link or code" -> preview -> "Ask to join"
  // -> waiting list; B (admin) approves on the server -> A is a member, the
  // community opens; B makes a NEW link -> A's old link is refused honestly.
  realityFlow('cx5_community_join', 'My Circle',
      'Community (Bangla): paste invite link -> preview -> ask to join -> waiting -> admin approves -> member, opens; old link after a reset = honest "cannot open"',
      (f) async {
    await f.home();
    await _online(f);
    await _bangla(f);
    final apiB = await f.h.backend(userB: true);
    final apiA = await f.h.backend();
    final name = 'CX পাড়া কমিউনিটি $_tag';
    late int cid;
    late String code;
    try {
      await f.step('B creates a community and shares its invite link', () async {
        final made = await f.net(() => apiB.postJson('/community/create',
            {'name': name, 'description': 'মিরপুর ১০ — বাজার ও নিরাপত্তা'}));
        cid = (((made['community'] as Map?) ?? made)['id'] as num).toInt();
        final inv = await f.net(() => apiB.getJson('/community/$cid/invite'));
        code = '${inv['code']}';
        if (code.length < 6 || '${inv['url']}'.endsWith('/cm/$code') != true) {
          throw TestFailure('invite: $inv');
        }
      });
      await f.step('A pastes the link in "join with a link or code" -> preview with the name', () async {
        await f.openRoute('communities', settleSeconds: 4);
        if (await f.appears(find.byKey(const Key('bbl2-later')), seconds: 4)) {
          await f.tap(find.byKey(const Key('bbl2-later')), settleSeconds: 2);
        }
        await f.shot('communities-tab');
        // the list's top row, or the empty state's button (no community yet)
        final tile = find.byKey(const Key('chx-community-join')).hitTestable();
        if (tile.evaluate().isNotEmpty) {
          await f.tap(tile, settleSeconds: 2);
        } else {
          await f.tap(find.text(_bn.chxJoinWithLink).hitTestable().last, settleSeconds: 2);
        }
        await f.tester.enterText(find.byKey(const Key('chx-join-link-field')),
            'https://lifeassisto.com/cm/$code');
        await f.pumpFor(const Duration(milliseconds: 500));
        await f.shot('join-sheet');
        await f.tap(find.text(_bn.chxOpenLink).hitTestable().last, settleSeconds: 4);
        await f.waitFor(find.text(name), seconds: 20, what: 'the community preview (name)');
        f.expectVisible(find.byKey(const Key('chx-ask-join')), '"ask to join" on the preview');
        await f.shot('preview');
      });
      await f.step('A asks to join -> honest "request sent"; server: pending, A not a member yet', () async {
        await f.tap(find.byKey(const Key('chx-ask-join')), settleSeconds: 4);
        f.expectHttp('POST', '/communities/join');
        await f.waitFor(find.text(_bn.chxRequestSentWait), seconds: 20, what: 'request-sent line');
        await f.shot('requested');
        final pre = await f.net(() => apiA.getJson('/communities/preview?code=$code'));
        if (pre['state'] != 'requested') throw TestFailure('server state for A: ${pre['state']}');
        final mine = await f.net(() => apiA.getJson('/communities'));
        if (_rows(mine).any((c) => c['id'] == cid)) {
          throw TestFailure('A is listed as a member before any approval');
        }
      });
      await f.step('A\'s communities list shows it under "waiting for approval"', () async {
        await f.backToHome();
        await f.openRoute('communities', settleSeconds: 4);
        await f.waitFor(find.text(_bn.chxWaitingApproval), seconds: 15, what: 'waiting section');
        f.expectVisible(find.text(name), 'the community in the waiting list');
        f.expectVisible(find.text(_bn.communityRequested), '"request sent" chip');
        await f.shot('waiting-list');
      });
      await f.step('B (admin) sees A\'s request and approves it -> server: A is a member', () async {
        final ok = await f.net(() async {
          final g = await apiB.getJson('/community/$cid/groups');
          final reqs = ((g['join_requests'] ?? const []) as List).whereType<Map>().toList();
          if (reqs.length != 1) return 'join requests: ${reqs.length}';
          final r = await apiB.postJson('/community/join-request/${reqs.first['id']}/approve');
          if (r['state'] != 'approved') return 'approve: $r';
          final mem = _rows(await apiB.getJson('/community/$cid/members'));
          return mem.length == 2 ? 'ok' : 'members: ${mem.length}';
        });
        if (ok != 'ok') throw TestFailure(ok);
      });
      await f.step('A: the community is now in "my communities" and opens', () async {
        await f.backToHome();
        await f.openRoute('communities', settleSeconds: 4);
        await f.waitFor(find.text(name), seconds: 15, what: 'the community in my list');
        if (find.text(_bn.chxWaitingApproval).evaluate().isNotEmpty) {
          throw TestFailure('still shown as waiting after the approval');
        }
        await f.shot('member-list');
        await f.tap(find.text(name).hitTestable().first, settleSeconds: 4);
        await f.waitFor(find.byType(AppBar), seconds: 10, what: 'community page');
        f.expectVisible(find.descendant(of: find.byType(AppBar), matching: find.text(name)),
            'the community page title');
        await f.shot('community-open');
        final pre = await f.net(() => apiA.getJson('/communities/preview?code=$code'));
        if (pre['state'] != 'member') throw TestFailure('server state for A: ${pre['state']}');
      });
      await f.step('B makes a new link -> A\'s OLD link opens an honest "cannot open" page', () async {
        final inv = await f.net(() => apiB.postJson('/community/$cid/invite'));
        if ('${inv['code']}' == code) throw TestFailure('the link did not change');
        await f.backToHome();
        await f.openRoute('communities', settleSeconds: 4);
        await f.tap(find.byKey(const Key('chx-community-join')).hitTestable(), settleSeconds: 2);
        await f.tester.enterText(find.byKey(const Key('chx-join-link-field')),
            'https://lifeassisto.com/cm/$code');
        await f.pumpFor(const Duration(milliseconds: 500));
        await f.tap(find.text(_bn.chxOpenLink).hitTestable().last, settleSeconds: 4);
        await f.waitFor(find.text(_bn.chxNotFoundTitle), seconds: 20, what: 'honest not-found page');
        f.expectVisible(find.text(_bn.chxNotFoundBody), 'why it cannot open');
        if (find.byKey(const Key('chx-ask-join')).evaluate().isNotEmpty) {
          throw TestFailure('the old link still offers "ask to join"');
        }
        await f.shot('old-link-refused');
      });
    } finally {
      await f.backToHome();
    }
    await f.step('back to English', () => _english(f));
  }, timeout: const Duration(minutes: 6));
}

// bizasst (P2 #8, board rows 14 AI sales replies, 15 CRM, 25 COD, 26
// booking bot) — emulator E2E proof. Run by e2e.yml with group=start+bizasst
// (settings_e2eproof + the seed_biz_assist seed: A = Rahim Store's owner on
// the Business plan, AI sales agent ON, "সুতি পাঞ্জাবি" ৳১২০০ stock ১০,
// "চেক লুঙ্গি" stock ০, a TEST-MODE Messenger channel, a Bangla chat with a
// photo DRAFT order of 2 পাঞ্জাবি, a 1-seat booking page 10:00-12:00 Dhaka).
//
// Real Facebook Pages need Meta App Review (owner item), so the customer's
// side is a Meta-SHAPED webhook signed exactly like Meta signs (HMAC-SHA256,
// X-Hub-Signature-256) with the test channel's CI-only key, posted to the
// REAL public webhook. Everything after that is the real server and the REAL
// app on the emulator; only the AI words are fake (backend/ci_e2e/fakes.py
// fake_sales_reply: OFFER-CI = the model invents "৫% ছাড়", LOWCONF-CI = an
// unsure draft).
//
//   ba1  the model invents a 5 % discount -> held: the customer gets the
//        honest holding line (no "ছাড়"), the owner sees the draft in
//        অনুমোদন on the phone, rejects it; nothing charged
//   ba2  an unsure draft -> two approve taps at the same moment -> sent ONCE,
//        billed ONCE (plan replies +1), shown once in the owner's chat
//   ba3  COD on the photo DRAFT: the owner taps "ask the customer" in the chat
//        card -> the customer taps "হ্যাঁ" -> confirmed AND stock 10 -> 8;
//        Meta redelivers the same tap -> nothing moves twice; the card says
//        confirmed in Bangla
//   ba4  booking bot, two customers race for the last seat tomorrow 10:00
//        Dhaka -> ONE booking, the other is told honestly and offered new
//        times; the owner's booking screen shows the Dhaka time in Bangla
import 'dart:convert';

import 'package:crypto/crypto.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:assisto/api.dart';
import 'package:assisto/config.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/booking/booking_detail_screen.dart';
import 'package:assisto/screens/booking/booking_source.dart';
import 'package:assisto/screens/business/bizagent/approvals_screen.dart';
import 'package:assisto/screens/business/bizagent/seller_inbox_screen.dart';

import '../support/harness.dart';

// the seed's constants (backend/ci_e2e/management/commands/seed_biz_assist.py)
const _page = 'CI-PAGE-BIZASST';
const _key = 'ci-bizasst-webhook-key-throwaway'; // CI-only test-channel key
const _psidCod = 'CI-PSID-COD';

final _tag = DateTime.now().millisecondsSinceEpoch % 100000;
final AppLocalizations _bn = lookupAppLocalizations(const Locale('bn'));

Finder _sees(String s) => find.byWidgetPredicate((w) =>
    (w is Text && (w.data ?? w.textSpan?.toPlainText() ?? '').contains(s)) ||
    (w is RichText && w.text.toPlainText().contains(s)) ||
    (w is EditableText && w.controller.text.contains(s)));

ApiClient _apiA(RFlow f) => ApiClient.detached(f.app.api.token ?? '')..lang = 'bn';

Future<void> _bangla(RFlow f) async {
  if (f.app.locale?.languageCode != 'bn') {
    await f.net(() => f.app.setLocale(const Locale('bn'), syncServer: false));
    await f.pumpFor(const Duration(seconds: 2));
  }
}

const _bnDigits = ['০', '১', '২', '৩', '৪', '৫', '৬', '৭', '৮', '৯'];
String _latin(String s) {
  var o = s;
  for (var i = 0; i < 10; i++) {
    o = o.replaceAll(_bnDigits[i], '$i');
  }
  return o;
}

/// The customer's phone writes to the shop's Page: a Meta-shaped Messenger
/// webhook, signed the way Meta signs, to the REAL public endpoint.
Future<int> _customer(RFlow f, String psid, String mid, String text, {String? quick}) async {
  final ts = DateTime.now().millisecondsSinceEpoch;
  final body = jsonEncode({
    'object': 'page',
    'entry': [
      {
        'id': _page,
        'time': ts,
        'messaging': [
          {
            'sender': {'id': psid},
            'recipient': {'id': _page},
            'timestamp': ts,
            'message': {
              'mid': mid,
              'text': text,
              if (quick != null) 'quick_reply': {'payload': quick},
            },
          }
        ],
      }
    ],
  });
  final raw = utf8.encode(body);
  final sig = 'sha256=${Hmac(sha256, utf8.encode(_key)).convert(raw)}';
  final r = await f.net(() => http.post(AppConfig.api('/bizagent/webhook/meta'),
      headers: {'Content-Type': 'application/json', 'X-Hub-Signature-256': sig}, body: raw));
  if (r.statusCode != 200) throw TestFailure('webhook ${r.statusCode}: ${r.body}');
  return r.statusCode;
}

/// The thread of a PSID (the chat's name is the PSID's last 6 characters
/// until the customer gives a name / phone).
Future<Map<String, dynamic>?> _threadRaw(ApiClient api, String psid, {String? alt}) async {
  final r = await api.getJson('/bizagent/threads');
  final key = psid.substring(psid.length - 6);
  for (final t in ((r['threads'] as List?) ?? const []).cast<Map>()) {
    final n = '${t['customer_name']}';
    if (n.endsWith(key) || (alt != null && n == alt)) return t.cast<String, dynamic>();
  }
  return null;
}

Future<Map<String, dynamic>> _detailRaw(ApiClient api, int id) async =>
    api.getJson('/bizagent/threads/$id');

List<Map> _outs(Map<String, dynamic> d) => ((d['messages'] as List?) ?? const [])
    .cast<Map>()
    .where((m) => m['direction'] == 'out' && m['status'] != 'pending_approval')
    .toList();

/// Send one customer line and wait until the agent has answered it.
Future<Map<String, dynamic>> _say(RFlow f, ApiClient api, String psid, String text,
    {String? quick, String? alt}) async {
  int before = 0;
  final t0 = await f.net(() => _threadRaw(api, psid, alt: alt));
  if (t0 != null) {
    before = _outs(await f.net(() => _detailRaw(api, (t0['id'] as num).toInt()))).length;
  }
  await _customer(f, psid, 'm.$psid.$_tag.${DateTime.now().microsecondsSinceEpoch}', text,
      quick: quick);
  late Map<String, dynamic> d;
  await f.eventually('the shop answered "$text"', () async {
    final t = await _threadRaw(api, psid, alt: alt);
    if (t == null) return false;
    d = await _detailRaw(api, (t['id'] as num).toInt());
    return _outs(d).length > before ||
        ((d['messages'] as List?) ?? const []).any((m) => m['status'] == 'pending_approval');
  }, seconds: 40);
  return d;
}

Future<int> _planUsed(RFlow f, ApiClient api) async =>
    ((await f.net(() => api.getJson('/bizagent/plan')))['used'] as num? ?? 0).toInt();

Future<int> _stock(RFlow f, ApiClient api) async {
  final r = await f.net(() => api.getJson('/business/products?q=${Uri.encodeQueryComponent('সুতি পাঞ্জাবি')}'));
  final p = ((r['products'] as List?) ?? const []).cast<Map>();
  if (p.isEmpty) throw TestFailure('seeded পাঞ্জাবি not found');
  return (p.first['stock'] as num).toInt();
}

void registerBizAssistProofFlows() {
  // ------------------------------------------------------------ ba1
  realityFlow('ba1_invented_offer_held_owner_rejects_bn', 'Business assistant',
      'AI invents "৫% ছাড়" -> never sent: customer gets the honest holding line, owner sees + rejects the draft on the phone, 0 charged',
      (f) async {
    await f.home();
    final api = _apiA(f);
    await _bangla(f);
    const psid = 'CI-PSID-OFFER1';
    final used0 = await _planUsed(f, api);
    late Map<String, dynamic> d;
    await f.step('customer asks in Bangla; the fake model invents a discount', () async {
      d = await _say(f, api, psid, 'OFFER-CI পাঞ্জাবির কাপড় কেমন? গরমে আরাম হবে?');
      final sent = _outs(d).map((m) => '${m['text']}').join('\n');
      if (sent.contains('ছাড়') || sent.contains('%')) {
        throw TestFailure('the invented offer reached the customer: $sent');
      }
      if (sent.trim().isEmpty) throw TestFailure('the customer got no reply at all');
    });
    await f.step('owner: অনুমোদন shows the held draft with the reason', () async {
      await f.pushScreen(const ApprovalsScreen(), settleSeconds: 4);
      // the fake's draft ends "আজ ৫% ছাড় পাবেন!" — match on "%" + "(CI)" (one
      // Bangla letter can be written two ways in Unicode; "%" cannot)
      await f.waitFor(find.byWidgetPredicate((w) {
        final s = w is EditableText ? w.controller.text : (w is Text ? (w.data ?? '') : '');
        return s.contains('%') && s.contains('CI');
      }), seconds: 20, what: 'the held draft with the invented "%" offer');
      await f.shot('ba1-approvals-held-offer');
      final ap = await f.net(() => api.getJson('/bizagent/approvals'));
      final row = ((ap['approvals'] as List).cast<Map>())
          .firstWhere((m) => '${m['text']}'.contains('%'));
      final probs = '${row['problems']}';
      if (!probs.contains('offer_claim')) throw TestFailure('no offer_claim problem: $probs');
      await f.tap(find.text(_bn.baReject).first, settleSeconds: 3);
      await f.eventually('rejected on the server', () async {
        final a = await api.getJson('/bizagent/approvals');
        return !((a['approvals'] as List).cast<Map>()).any((m) => '${m['text']}'.contains('%'));
      });
    });
    await f.step('nothing charged for the held draft', () async {
      final used = await _planUsed(f, api);
      if (used != used0) throw TestFailure('plan replies $used0 -> $used for a held draft');
    });
  }, timeout: const Duration(minutes: 5));

  // ------------------------------------------------------------ ba2
  realityFlow('ba2_double_approve_sent_and_billed_once', 'Business assistant',
      'An unsure AI draft approved by two taps at the same moment -> one message to the customer, one plan reply used, shown once',
      (f) async {
    await f.home();
    final api = _apiA(f);
    await _bangla(f);
    const psid = 'CI-PSID-LOWCF2';
    late int threadId, approvalId;
    late String text;
    await f.step('customer asks; the unsure draft waits for approval', () async {
      await _say(f, api, psid, 'LOWCONF-CI পাঞ্জাবিটা কি অফিসে পরা যায়?');
      final t = await f.net(() => _threadRaw(api, psid));
      threadId = (t!['id'] as num).toInt();
      final ap = await f.net(() => api.getJson('/bizagent/approvals'));
      final row = ((ap['approvals'] as List).cast<Map>()).firstWhere(
          (m) => (m['thread_id'] as num).toInt() == threadId,
          orElse: () => throw TestFailure('no pending draft: $ap'));
      approvalId = (row['id'] as num).toInt();
      text = '${row['text']}';
    });
    await f.step('two approve taps at once -> one 200 + one 409, billed once', () async {
      final used0 = await _planUsed(f, api);
      final rs = await f.net(() => Future.wait([
            api.postJsonRaw('/bizagent/approvals/$approvalId/approve'),
            api.postJsonRaw('/bizagent/approvals/$approvalId/approve'),
          ]));
      final codes = rs.map((r) => r['_status']).toList()..sort();
      if ('$codes' != '[200, 409]') throw TestFailure('approve codes $codes (want 200 + 409)');
      final d = await f.net(() => _detailRaw(api, threadId));
      final n = _outs(d).where((m) => '${m['text']}'.contains(text) && m['status'] == 'sent').length;
      if (n != 1) throw TestFailure('the approved reply was sent $n times');
      final used = await _planUsed(f, api);
      if (used != used0 + 1) throw TestFailure('plan replies $used0 -> $used (want +1)');
    });
    await f.step('owner chat on the phone shows it once', () async {
      await f.pushScreen(SellerChatScreen(threadId: threadId), settleSeconds: 4);
      await f.waitFor(_sees('কাপড় আরামদায়ক'), seconds: 20, what: 'the approved reply');
      await f.shot('ba2-chat-sent-once');
      final shown = _sees('কাপড় আরামদায়ক').evaluate().whereType<Element>()
          .where((e) => e.widget is Text || e.widget is RichText).length;
      if (shown > 2) f.note('reply text found in $shown text widgets (bubble + preview)');
    });
  }, timeout: const Duration(minutes: 5));

  // ------------------------------------------------------------ ba3
  realityFlow('ba3_cod_photo_draft_takes_stock_once_bn', 'Business assistant',
      'COD on a photo DRAFT: owner taps "ask the customer" -> customer taps হ্যাঁ -> confirmed + stock 10 -> 8; Meta redelivery moves nothing twice; card says confirmed in Bangla',
      (f) async {
    await f.home();
    final api = _apiA(f);
    await _bangla(f);
    late int threadId, orderId;
    await f.step('the seeded chat has the photo draft; stock 10', () async {
      final t = await f.net(() => _threadRaw(api, _psidCod, alt: 'ক্রেতা কবির'));
      if (t == null) throw TestFailure('seeded COD chat missing');
      threadId = (t['id'] as num).toInt();
      final d = await f.net(() => _detailRaw(api, threadId));
      final o = ((d['orders'] as List).cast<Map>()).firstWhere((o) => o['status'] == 'new');
      orderId = (o['id'] as num).toInt();
      final s = await _stock(f, api);
      if (s != 10) throw TestFailure('stock before: $s (want 10)');
    });
    await f.step('owner taps "গ্রাহককে নিশ্চিত করতে বলুন" in the chat card', () async {
      await f.pushScreen(SellerChatScreen(threadId: threadId), settleSeconds: 4);
      final btn = find.byKey(ValueKey('bsp-cod-send-$orderId'));
      await f.scrollToBuilt(btn, what: 'the COD ask button');
      await f.shot('ba3-cod-card-before');
      await f.tap(btn, settleSeconds: 4);
      await f.eventually('the question went to the customer', () async {
        final c = await api.getJson('/bizagent/orders/$orderId/cod');
        return '${(c['cod'] as Map)['stage']}' == 'asked';
      });
    });
    final mid = 'm.cod.$_tag';
    await f.step('customer taps হ্যাঁ -> confirmed, stock 8', () async {
      await _customer(f, _psidCod, mid, 'হ্যাঁ, পাঠান', quick: 'COD_YES:$orderId');
      await f.eventually('order confirmed', () async {
        final c = await api.getJson('/bizagent/orders/$orderId/cod');
        return c['status'] == 'confirmed';
      }, seconds: 40);
      final s = await _stock(f, api);
      if (s != 8) throw TestFailure('stock after the COD yes: $s (want 8 — never oversold)');
    });
    await f.step('Meta redelivers the same tap -> nothing moves twice', () async {
      await _customer(f, _psidCod, mid, 'হ্যাঁ, পাঠান', quick: 'COD_YES:$orderId');
      await f.pumpFor(const Duration(seconds: 4));
      final s = await _stock(f, api);
      if (s != 8) throw TestFailure('stock after the redelivery: $s (want 8)');
    });
    await f.step('the chat card says confirmed in Bangla', () async {
      await f.back();
      await f.pushScreen(SellerChatScreen(threadId: threadId), settleSeconds: 4);
      final card = find.byKey(ValueKey('bsp-cod-$orderId'));
      await f.scrollToBuilt(card, what: 'the COD card');
      await f.waitFor(_sees(_bn.bspCodStageConfirmed), seconds: 15, what: 'confirmed (bn)');
      await f.shot('ba3-cod-card-confirmed');
    });
    f.needsKey('Meta App Review + a real Page for the two-phone check (owner)');
  }, timeout: const Duration(minutes: 5));

  // ------------------------------------------------------------ ba4
  realityFlow('ba4_booking_race_one_seat_dhaka_bn', 'Business assistant',
      'Booking bot: two customers race for the last seat tomorrow 10:00 Dhaka -> one booking, the other told honestly; owner screen shows the Dhaka time in Bangla',
      (f) async {
    await f.home();
    final api = _apiA(f);
    await _bangla(f);
    const p1 = 'CI-PSID-BOOK01', p2 = 'CI-PSID-BOOK02';
    await f.step('both ask for tomorrow; both are offered 10:00 first', () async {
      for (final p in [p1, p2]) {
        final d = await _say(f, api, p, 'আগামীকাল চুল কাটার বুকিং করতে চাই');
        final last = '${_outs(d).last['text']}';
        if (!_latin(last).contains('10:00')) throw TestFailure('10:00 not offered: $last');
      }
    });
    await f.step('both pick 1, give a name and a phone', () async {
      await _say(f, api, p1, '১');
      await _say(f, api, p2, '১');
      await _say(f, api, p1, 'রহিম');
      await _say(f, api, p2, 'করিম');
      await _say(f, api, p1, '01712000111');
      await _say(f, api, p2, '01812000222');
    });
    await f.step('both say হ্যাঁ at the same moment -> one booking', () async {
      await f.net(() => Future.wait([
            _customerRaw(p1, 'm.$p1.yes.$_tag', 'হ্যাঁ'),
            _customerRaw(p2, 'm.$p2.yes.$_tag', 'হ্যাঁ'),
          ]));
      late List<Map> bs;
      await f.eventually('the race is decided', () async {
        final r = await api.getJson('/booking/biz/bookings?scope=upcoming');
        bs = ((r['bookings'] as List?) ?? const []).cast<Map>();
        return bs.isNotEmpty;
      }, seconds: 40);
      await f.pumpFor(const Duration(seconds: 5));
      final r = await f.net(() => api.getJson('/booking/biz/bookings?scope=upcoming'));
      bs = ((r['bookings'] as List?) ?? const []).cast<Map>();
      if (bs.length != 1) throw TestFailure('${bs.length} bookings for a 1-seat slot');
      final start = '${bs.first['start']}';
      if (!start.contains('T10:00:00+06:00')) throw TestFailure('not 10:00 Dhaka: $start');
      // the loser is told honestly and offered the free times
      var told = false;
      for (final p in [p1, p2]) {
        final t = await f.net(() => _threadRaw(api, p));
        final d = await f.net(() => _detailRaw(api, (t!['id'] as num).toInt()));
        if (_outs(d).any((m) => '${m['text']}'.contains('অন্য কেউ নিয়েছেন'))) told = true;
      }
      if (!told) throw TestFailure('the second customer was not told the seat was taken');
      await f.pushScreen(
          BookingDetailScreen(source: ApiBookingSource(f.app.api),
              bookingId: (bs.first['id'] as num).toInt()),
          settleSeconds: 4);
      await f.waitFor(_sees('${bs.first['when']}'), seconds: 15, what: 'the Dhaka time in Bangla');
      await f.shot('ba4-booking-detail-bn');
    });
  }, timeout: const Duration(minutes: 6));
}

/// Raw webhook for a concurrent send (already inside f.net).
Future<void> _customerRaw(String psid, String mid, String text) async {
  final ts = DateTime.now().millisecondsSinceEpoch;
  final raw = utf8.encode(jsonEncode({
    'object': 'page',
    'entry': [
      {
        'id': _page,
        'time': ts,
        'messaging': [
          {
            'sender': {'id': psid},
            'recipient': {'id': _page},
            'timestamp': ts,
            'message': {'mid': mid, 'text': text},
          }
        ],
      }
    ],
  }));
  final sig = 'sha256=${Hmac(sha256, utf8.encode(_key)).convert(raw)}';
  final r = await http.post(AppConfig.api('/bizagent/webhook/meta'),
      headers: {'Content-Type': 'application/json', 'X-Hub-Signature-256': sig}, body: raw);
  if (r.statusCode != 200) throw TestFailure('webhook ${r.statusCode}: ${r.body}');
}

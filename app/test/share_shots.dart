// Assisto Share gallery states for test/screenshots_test.dart: every card
// kind as the server would send it (signal with levels + chart, outcome,
// daily brief, admin review undecided / decided, VIP offer with price not set
// and active VIP) and the admin Edit sheet. Server texts are faked in both
// languages here (the real ones come from the server).
import 'package:flutter/material.dart';

import 'package:assisto/api.dart';
import 'package:assisto/assisto_share/share_api.dart';
import 'package:assisto/assisto_share/share_card.dart';
import 'package:assisto/assisto_share/share_card_view.dart';
import 'package:assisto/assisto_share/share_edit_sheet.dart';

class _ShotShareApi extends ShareApi {
  _ShotShareApi(this.vipJson) : super(ApiClient());
  final Map<String, dynamic> vipJson;
  @override
  Future<ShareResult> state(String url) async =>
      shareApiPath(url) == '/share/vip' ? ShareResult(200, vipJson) : const ShareResult(0, {});
  @override
  Future<ShareResult> post(String url, Map<String, dynamic> body) async =>
      const ShareResult(0, {});
}

String _n(String l, String en, String bn) => l == 'bn' ? bn : en;

String _disc(String l) => _n(l, 'Not investment advice. Prices can fall as well as rise.',
    'বিনিয়োগ পরামর্শ নয়। দাম কমতেও পারে, বাড়তেও পারে।');

List<Map<String, dynamic>> _points() => [
      for (final v in [301.2, 303.0, 299.8, 304.5, 306.1, 305.0, 308.7, 310.2, 309.4, 312.0])
        {'v': v}
    ];

Map<String, dynamic> _signal(String l) => {
      'id': 1,
      'kind': 'signal',
      'title': _n(l, 'GP · Buy setup', 'জিপি · কেনার সেটআপ'),
      'subtitle': _n(l, '16 Dec 2026 · VIP', '১৬ ডিসে ২০২৬ · VIP'),
      'badge': {'text': 'VIP', 'tone': 'vip'},
      'lines': [
        {'text': _n(l, 'Confidence 78% · R:R 2.2 · 5 days', 'আস্থা ৭৮% · R:R ২.২ · ৫ দিন')},
      ],
      'levels': {'side': 'buy', 'entry': 312.5, 'stop_loss': 300, 'target': 340, 'currency': '৳'},
      'chart': {'points': _points(), 'marks': {'entry': 312.5, 'stop_loss': 300, 'target': 340}},
      'disclaimer': _disc(l),
    };

Map<String, dynamic> _outcome(String l) => {
      'id': 2,
      'kind': 'outcome',
      'title': _n(l, 'GP · Target hit', 'জিপি · টার্গেট ছুঁয়েছে'),
      'badge': {'text': _n(l, 'RESULT', 'ফলাফল'), 'tone': 'good'},
      'lines': [
        {'text': _n(l, 'Net +8.8% after costs', 'খরচ বাদে নিট +৮.৮%'), 'style': 'good'},
        {'text': _n(l, 'Held 4 days', '৪ দিন রাখা হয়েছে'), 'style': 'muted'},
      ],
      'disclaimer': _disc(l),
    };

Map<String, dynamic> _brief(String l) => {
      'id': 3,
      'kind': 'brief',
      'title': _n(l, 'Daily brief · DSE', 'দৈনিক সারসংক্ষেপ · ডিএসই'),
      'badge': {'text': _n(l, 'PUBLIC', 'সবার জন্য'), 'tone': 'public'},
      'text': _n(l, 'DSEX closed 0.4% higher.\nBanks led; pharma flat.\nWatch: GP, BEXIMCO.',
          'ডিএসইএক্স ০.৪% বেড়ে বন্ধ হয়েছে।\nব্যাংক এগিয়ে; ওষুধ খাত স্থির।\nনজরে: জিপি, বেক্সিমকো।'),
      'chart': {'points': _points()},
      'disclaimer': _disc(l),
    };

Map<String, dynamic> review(String l, {bool decided = false}) => {
      'id': 4,
      'kind': 'admin_review',
      'title': _n(l, 'Review · GP buy setup', 'রিভিউ · জিপি কেনার সেটআপ'),
      'badge': {'text': _n(l, 'ADMIN', 'অ্যাডমিন'), 'tone': 'admin'},
      'levels': {'side': 'buy', 'entry': 312.5, 'stop_loss': 300, 'target': 340, 'currency': '৳'},
      'disclaimer': _disc(l),
      'decided': decided
          ? {'decision': 'approve', 'by_name': 'Assisto Share Team', 'at': '2026-12-16T10:02:11+00:00'}
          : null,
      'actions': decided
          ? []
          : [
              {'id': 'approve', 'type': 'post', 'style': 'primary', 'label_en': 'Approve', 'label_bn': 'অনুমোদন'},
              {'id': 'edit', 'type': 'edit_sheet', 'style': 'secondary', 'label_en': 'Edit', 'label_bn': 'সম্পাদনা'},
              {'id': 'reject', 'type': 'post', 'style': 'danger', 'label_en': 'Reject', 'label_bn': 'বাতিল'},
            ],
      'form': {
        'title_bn': 'লেভেল ঠিক করুন',
        'title_en': 'Edit levels',
        'rule': 'buy_levels',
        'fields': [
          {'key': 'entry', 'label_bn': 'এন্ট্রি', 'label_en': 'Entry', 'type': 'number', 'value': 312.5, 'required': true},
          {'key': 'stop_loss', 'label_bn': 'স্টপ লস', 'label_en': 'Stop loss', 'type': 'number', 'value': 300.0, 'required': true},
          {'key': 'target', 'label_bn': 'টার্গেট', 'label_en': 'Target', 'type': 'number', 'value': 340.0, 'required': true},
          {'key': 'note', 'label_bn': 'নোট', 'label_en': 'Note', 'type': 'text', 'value': '', 'max_length': 500},
        ],
        'submit': [
          {'id': 'save_approve', 'label_bn': 'সেভ করে অনুমোদন', 'label_en': 'Save and approve', 'style': 'primary'},
          {'id': 'save', 'label_bn': 'শুধু সেভ', 'label_en': 'Save only', 'style': 'secondary'},
        ],
      },
    };

Map<String, dynamic> _vipOffer(String l, {required bool priceSet}) => {
      'id': 5,
      'kind': 'vip_offer',
      'title': 'Assisto Share VIP',
      'badge': {'text': 'VIP', 'tone': 'vip'},
      'lines': [
        {'text': _n(l, 'Every signal with entry, stop loss and target', 'প্রতিটি সিগন্যাল — এন্ট্রি, স্টপ লস ও টার্গেটসহ')},
        {'text': _n(l, 'Daily brief before the market opens', 'বাজার খোলার আগে দৈনিক সারসংক্ষেপ')},
      ],
      'disclaimer': _disc(l),
      'actions': [
        {
          'id': 'buy_vip',
          'type': 'buy',
          'style': 'primary',
          'disabled': !priceSet,
          'label_en': priceSet ? 'Extend VIP · 500 credits' : 'Buy VIP',
          'label_bn': priceSet ? 'VIP বাড়ান · ৫০০ ক্রেডিট' : 'VIP কিনুন',
        }
      ],
    };

Widget _list(String l, Map<String, dynamic> vip, List<Map<String, dynamic>> cards) {
  ShareCardView.refreshAll();
  final api = _ShotShareApi(vip);
  return Scaffold(
    appBar: AppBar(title: const Text('Assisto Share Market Analysis')),
    body: ListView(padding: const EdgeInsets.symmetric(vertical: 8), children: [
      for (final c in cards) ShareCardView(card: ShareCard.fromJson(c), api: api),
    ]),
  );
}

final Map<String, Widget Function(String)> shareShots = {
  'share_cards_signal': (l) => _list(l, const {}, [_signal(l), _outcome(l)]),
  'share_cards_brief': (l) => _list(l, const {}, [_brief(l)]),
  'share_cards_review': (l) => _list(l, const {}, [review(l), review(l, decided: true)]),
  'share_cards_vip': (l) => _list(l, {
        'active': true,
        'expires_at': '2027-01-15T09:30:00+00:00',
        'can_buy': true,
        'price': {'credits': 500, 'days': 30, 'text_en': '500 credits / 30 days', 'text_bn': '৫০০ ক্রেডিট / ৩০ দিন'},
      }, [
        _vipOffer(l, priceSet: true),
      ]),
  'share_cards_vip_noprice': (l) => _list(l, {
        'active': false,
        'can_buy': false,
        'price': {'credits': null, 'days': 30},
      }, [
        _vipOffer(l, priceSet: false),
      ]),
  'share_edit_sheet': (l) => Scaffold(
        body: Align(
          alignment: Alignment.bottomCenter,
          child: Material(
            elevation: 8,
            borderRadius: const BorderRadius.vertical(top: Radius.circular(20)),
            child: ShareEditSheet(
              form: ShareCard.fromJson(review(l)).form!,
              send: (_, __) async => const ShareResult(0, {}),
            ),
          ),
        ),
      ),
};

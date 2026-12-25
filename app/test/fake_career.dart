// p2career: fake /career/* answers for the gallery + widget tests. Shapes
// mirror backend core/views_career.py + core/career_service.py.
// mock07 / mock20: job alerts (core/career_alerts.py), the apply-with-CV
// page and ReliefWeb results with a closing date. Made-up data only.
import 'package:assisto/widgets/jobs_apply_email.dart';
import 'package:flutter/widgets.dart';

/// mock07: GET /career/alerts (the owner mockup's three searches).
Map<String, dynamic> fakeCareerAlerts({required bool bn, required bool empty}) {
  final now = DateTime.now().toUtc();
  final today9 = DateTime.utc(now.year, now.month, now.day, 3).toIso8601String(); // 09:00 Dhaka
  return {
    'searches': empty
        ? <Map<String, dynamic>>[]
        : [
            {'id': 1, 'q': bn ? 'অ্যাকাউন্ট্যান্ট' : 'Accountant', 'loc': bn ? 'ঢাকা' : 'Dhaka', 'alert': true,
             'freq': 'daily', 'last_checked': today9, 'last_ok': true, 'last_new': 3, 'last_new_at': today9,
             'new_today': 3},
            {'id': 2, 'q': bn ? 'ব্যাংক অফিসার' : 'Bank officer', 'loc': '', 'alert': true, 'freq': 'weekly',
             'last_checked': '', 'last_ok': true, 'last_new': 0, 'last_new_at': '', 'new_today': 0},
            {'id': 3, 'q': bn ? 'ডেটা এন্ট্রি' : 'Data entry', 'loc': bn ? 'চট্টগ্রাম' : 'Chattogram',
             'alert': false, 'freq': 'daily', 'last_checked': '', 'last_ok': true, 'last_new': 0,
             'last_new_at': '', 'new_today': 0},
          ],
    'prefs': {'deadline_remind': true, 'quiet': true},
    'limits': {'active': 5, 'searches': 20, 'pushes_per_day': 3},
    'schedule': {'hour': 9, 'weekly_day': 4, 'quiet_from': 22, 'quiet_to': 8},
  };
}

/// mock20: ReliefWeb results ("officer") with organisation, city, closing date.
Map<String, dynamic> fakeReliefWebSearch({required bool bn}) {
  final now = DateTime.now();
  String day(int d) {
    final x = now.add(Duration(days: d));
    return '${x.year.toString().padLeft(4, '0')}-${x.month.toString().padLeft(2, '0')}-${x.day.toString().padLeft(2, '0')}';
  }
  return {
    'jobs': [
      {'title': 'Protection Officer', 'company': 'UNHCR', 'url': 'https://reliefweb.int/job/9001/protection-officer',
       'location': bn ? 'কক্সবাজার' : "Cox's Bazar", 'posted': day(-2), 'deadline': day(17),
       'source': 'ReliefWeb', 'source_kind': 'reliefweb'},
      {'title': 'Field Officer', 'company': 'BRAC', 'url': 'https://reliefweb.int/job/9002/field-officer',
       'location': bn ? 'ঢাকা' : 'Dhaka', 'posted': day(-1), 'deadline': day(22),
       'source': 'ReliefWeb', 'source_kind': 'reliefweb'},
    ],
    'sources': [
      {'id': 'careerjet', 'label': 'Careerjet', 'kind': 'careerjet', 'ok': false, 'count': 0, 'error': 'not_connected'},
      {'id': 'reliefweb', 'label': 'ReliefWeb', 'kind': 'reliefweb', 'ok': true, 'count': 2, 'error': ''},
    ],
  };
}

/// A made-up 184 KB "PDF" (only the header matters to the page).
List<int> fakeCvPdfBytes() => [0x25, 0x50, 0x44, 0x46, 0x2D, 0x31, 0x2E, 0x34, ...List.filled(188408, 0x20)];

/// mock07: the apply-by-email page with the CV attached (Gmail installed).
Widget fakeApplyCvPage({required bool bn}) => JobsApplyPage(
      jobTitle: bn ? 'জুনিয়র অ্যাকাউন্ট্যান্ট' : 'Junior Accountant',
      company: 'Acme Foods Ltd',
      deadline: '${DateTime.now().year}-12-24',
      jobId: 1,
      to: 'hr@acmefoods.com.bd',
      subject: bn ? 'জুনিয়র অ্যাকাউন্ট্যান্ট পদের জন্য আবেদন' : 'Application for the Junior Accountant position',
      body: bn
          ? 'জনাব,\nআমি রহিম উদ্দিন, বিকম (হিসাববিজ্ঞান)। ট্যালি ও এক্সেলে ২ বছরের অভিজ্ঞতা নিয়ে আপনার প্রতিষ্ঠানের জুনিয়র অ্যাকাউন্ট্যান্ট পদে আবেদন করছি।'
          : 'Dear Hiring Manager,\nI am Rahim Uddin, BCom (Accounting), with 2 years of Tally and Excel work, applying for the Junior Accountant position.',
      attachSupported: true,
      gmailOverride: true,
      cvSource: () async => (name: 'Rahim Uddin', bytes: fakeCvPdfBytes()),
    );

Map<String, dynamic> fakeCareerStatus({required bool bn}) => {
      'enabled': true,
      'ai_ready': false,
      'careerjet_ready': false,
      'formats': ['fresher', 'experienced', 'govt'],
      'cv_langs': ['en', 'bn'],
      'roles': fakeCareerRoles(bn: bn),
      'portals': [
        {
          'id': 'bpsc', 'cat': 'govt', 'url': 'https://bpsc.gov.bd', 'feed': false,
          'name': bn ? 'বাংলাদেশ সরকারি কর্ম কমিশন (BPSC)' : 'Bangladesh Public Service Commission (BPSC)',
          'desc': bn ? 'বিসিএস ও নন-ক্যাডার নিয়োগ বিজ্ঞপ্তি, পরীক্ষার সূচি ও ফল।' : 'BCS and non-cadre circulars, exam schedules and results.',
        },
        {
          'id': 'bdjobs', 'cat': 'private', 'url': 'https://www.bdjobs.com', 'feed': false,
          'name': bn ? 'বিডিজবস' : 'Bdjobs.com',
          'desc': bn ? 'দেশের বড় বেসরকারি চাকরির পোর্টাল; সিভি তৈরি ও আবেদন সেখানেই।' : "The country's large private-sector job portal; build your CV and apply there.",
        },
      ],
      'safety': bn
          ? 'চাকরির জন্য কাউকে আগাম টাকা দেবেন না। সরকারি চাকরির আবেদন ফি শুধু অফিশিয়াল পোর্টালে দিন।'
          : 'Never pay anyone upfront for a job. Pay government application fees only on the official portal.',
      'feeds_note': bn
          ? 'শুধু ক্যারিয়ারজেটের অফিশিয়াল পার্টনার API থেকে চাকরি আসে। বাকি সাইটগুলো শুধু লিংক — আমরা কোনো সাইট স্ক্র্যাপ করি না।'
          : "Jobs come only from Careerjet's official partner API. The other sites are links only — we never scrape any site.",
      'ai_caps': {'interview': 20, 'polish': 10},
    };

List<Map<String, dynamic>> fakeCareerRoles({required bool bn}) => [
      {'id': 'fresher', 'name': bn ? 'ফ্রেশার (প্রথম চাকরি)' : 'Fresher (first job)', 'count': 6},
      {'id': 'bank', 'name': bn ? 'ব্যাংক অফিসার' : 'Bank officer', 'count': 6},
      {'id': 'it', 'name': bn ? 'আইটি / সফটওয়্যার' : 'IT / software', 'count': 6},
      {'id': 'govt_viva', 'name': bn ? 'সরকারি চাকরির ভাইভা (BCS-ধাঁচ)' : 'Government job viva (BCS style)', 'count': 6},
    ];

Map<String, dynamic> fakeCareerRole({required bool bn}) => {
      'id': 'bank',
      'name': bn ? 'ব্যাংক অফিসার' : 'Bank officer',
      'questions': [
        {
          'id': 'bk3',
          'text': bn ? 'একজন রাগী গ্রাহককে কীভাবে সামলাবেন?' : 'How would you handle an angry customer?',
          'outline': bn
              ? 'মন দিয়ে শোনা → সহানুভূতি → সমাধান/সময়সীমা → পরে খোঁজ নেওয়া'
              : 'Listen → empathise → solution with a timeline → follow up',
        },
        {
          'id': 'bk1',
          'text': bn ? 'ব্যাংকে কেন চাকরি করতে চান?' : 'Why do you want to work in a bank?',
          'outline': bn ? 'বর্তমান অবস্থা → পড়াশোনা → একটা অর্জন → কেন এই পদ' : 'Present → study → one achievement → why this role',
        },
      ],
    };

Map<String, dynamic> fakeCareerFeedback({required bool ai}) => {
      'rubric': {
        'score': 75, 'words': 52, 'has_example': true, 'fillers': 0,
        'hits': [{'bn': 'শুন', 'en': 'listen'}, {'bn': 'শান্ত', 'en': 'calm'}, {'bn': 'সমাধান', 'en': 'solution'}],
        'missing': [{'bn': 'দুঃখ', 'en': 'apolog'}, {'bn': 'ফলো', 'en': 'follow'}],
        'tips': ['cover_topics'], 'outline': {'bn': '', 'en': ''}, 'rubric': 'career-rubric-1',
      },
      'ai': ai ? {'ai_used': false, 'reason': 'no_key', 'message': 'AI'} : null,
    };

Map<String, dynamic>? fakeCareerGet(String path, {required bool bn, required bool empty}) {
  final p = path.split('?').first;
  if (p == '/career/status') return fakeCareerStatus(bn: bn);
  if (p == '/career/cv/ats') {
    return {
      'score': empty ? 22 : 78,
      'checks': [
        {'id': 'name', 'ok': true}, {'id': 'phone', 'ok': true}, {'id': 'email', 'ok': !empty},
        {'id': 'summary', 'ok': false}, {'id': 'education', 'ok': true}, {'id': 'skills', 'ok': !empty},
        {'id': 'experience', 'ok': true}, {'id': 'numbers', 'ok': false}, {'id': 'length', 'ok': true},
      ],
    };
  }
  if (p == '/career/cv/prefill') return {'name': 'Rahim Uddin', 'phone': '01711000000', 'email': 'rahim@example.com'};
  if (p == '/career/interview/roles') return {'roles': empty ? <Map<String, dynamic>>[] : fakeCareerRoles(bn: bn)};
  if (p.startsWith('/career/interview/roles/')) return fakeCareerRole(bn: bn);
  if (p == '/career/alerts') return fakeCareerAlerts(bn: bn, empty: empty); // mock07
  if (p == '/career/jobs/search' && path.contains('q=officer') && !empty) return fakeReliefWebSearch(bn: bn); // mock20
  if (p == '/career/jobs/search') {
    return {
      'jobs': empty
          ? <Map<String, dynamic>>[]
          : [
              {'title': 'Accounts Officer', 'company': 'Acme Foods', 'url': 'https://boards.greenhouse.io/acme/jobs/1',
               'location': bn ? 'ঢাকা' : 'Dhaka', 'posted': '', 'source': 'Acme Foods', 'source_kind': 'greenhouse'},
            ],
      'sources': [
        {'id': 'careerjet', 'label': 'Careerjet', 'kind': 'careerjet', 'ok': false, 'count': 0, 'error': 'not_connected'},
        {'id': 3, 'label': 'Acme Foods', 'kind': 'greenhouse', 'ok': true, 'count': empty ? 0 : 1, 'error': ''},
      ],
    };
  }
  return null;
}

List<Map<String, dynamic>>? fakeCareerList(String path, {required bool bn}) {
  if (path == 'career/searches') {
    return [
      {'id': 1, 'q': bn ? 'হিসাবরক্ষক' : 'accountant', 'loc': bn ? 'ঢাকা' : 'Dhaka', 'saved_at': '2026-11-03'},
    ];
  }
  if (path == 'career/sources') {
    return [
      {'id': 3, 'kind': 'greenhouse', 'value': 'acme', 'label': 'Acme Foods'},
      {'id': 4, 'kind': 'link', 'value': 'https://example.com/careers', 'label': 'Example Ltd'},
    ];
  }
  return null;
}

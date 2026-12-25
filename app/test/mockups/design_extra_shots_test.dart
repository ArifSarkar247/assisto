// design-1-batch-c (owner rule: a visible UI change needs a mockup + the
// owner's "yes" BEFORE it reaches main). Extra STATES of gallery screens that
// test/screenshots_test.dart cannot reach by building a widget alone: a task
// list / wedding plan / class routine WITH made-up data (the gallery's fake
// server has none for these), a tapped-open task list, the vault with no
// papers in all four language/theme variants, and the student corner with
// no internet.
//
// This file must compile on main too: .github/workflows/design-shots.yml
// copies it into the main checkout and runs it there ("before") and on the
// design branch ("after"), so both halves of a mockup are real screenshots of
// real app code with the SAME made-up data. It only uses APIs that exist on
// both.
//
// Without ASSISTO_DESIGN_SIDE (normal checks) every test is skipped.
import 'dart:convert';
import 'dart:io';
import 'dart:ui' as ui;

import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/student_corner_screen.dart';
import 'package:assisto/screens/task_manager_screen.dart';
import 'package:assisto/screens/vault_screen.dart';
import 'package:assisto/screens/wedding_events_screen.dart';
import 'package:assisto/state.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../fake_api.dart' show FakeApi, FakeMode;
import '../screenshots_test.dart' show galleryPump, gallerySetUpAll;

final _out = Platform.environment['ASSISTO_SHOT_DIR'];
final _only = Platform.environment['ASSISTO_SHOT_ONLY'];
final _side = Platform.environment['ASSISTO_DESIGN_SIDE']; // before | after

typedef _Act = Future<void> Function(WidgetTester tester, AppLocalizations t, bool bn);

class _Extra {
  const _Extra(this.build, {this.mode = FakeMode.data, this.act, this.prefs});
  final Widget Function() build;
  final FakeMode mode;
  final _Act? act;
  // phone storage before the screen opens (bn) -> key/value
  final Map<String, Object> Function(bool bn)? prefs;
}

Future<void> _settle(WidgetTester tester) async {
  await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 400)));
  for (var i = 0; i < 6; i++) {
    await tester.pump(const Duration(milliseconds: 80));
  }
}

String _day(int offset) {
  final d = DateTime.now().add(Duration(days: offset));
  return '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';
}

const _weekKeys = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'];
String _weekday(int offset) => _weekKeys[(DateTime.now().add(Duration(days: offset)).weekday - 1) % 7];

/// Made-up rows for the collections the gallery's fake server leaves empty.
Map<String, List<Map<String, dynamic>>> _rows(bool bn) => {
      // row 36: two task lists, one task with three steps
      'tasks_projects': [
        {'id': 1, 'name': bn ? 'ঈদের বাজার' : 'Eid shopping', 'description': bn ? 'চাঁদরাতের আগে সব কেনা' : 'Everything bought before Chand Raat'},
        {'id': 2, 'name': bn ? 'বাসা বদল' : 'Moving house', 'description': ''},
      ],
      'tasks_items': [
        {'id': 11, 'project_id': 1, 'title': bn ? 'জামাকাপড় কেনা' : 'Buy clothes', 'status': 'doing', 'priority': 'high', 'due': _day(2), 'progress': 40, 'assignee': bn ? 'রিনা' : 'Rina', 'est_min': 120},
        {'id': 12, 'project_id': 1, 'parent_id': 11, 'title': bn ? 'আব্বুর পাঞ্জাবি' : 'Panjabi for Abbu', 'status': 'done'},
        {'id': 13, 'project_id': 1, 'parent_id': 11, 'title': bn ? 'বাচ্চাদের জুতা' : 'Shoes for the kids', 'status': 'todo'},
        {'id': 14, 'project_id': 1, 'parent_id': 11, 'title': bn ? 'আম্মুর শাড়ি' : 'Sari for Ammu', 'status': 'todo'},
        {'id': 15, 'project_id': 1, 'title': bn ? 'সেমাই ও চিনি' : 'Semai and sugar', 'status': 'todo', 'due': _day(-1)},
        {'id': 16, 'project_id': 1, 'title': bn ? 'সালামির নতুন টাকা তোলা' : 'Withdraw new notes for Salami', 'status': 'done'},
        {'id': 21, 'project_id': 2, 'title': bn ? 'ট্রাক ঠিক করা' : 'Book a truck', 'status': 'todo', 'due': _day(6)},
        {'id': 22, 'project_id': 2, 'title': bn ? 'নতুন বাসার চাবি' : 'Keys for the new flat', 'status': 'done'},
      ],
      // row 42: one wedding with guests, budget and vendor tasks
      'wedding/event': [
        {'id': 1, 'title': bn ? 'রিয়া ও তানভীরের বিয়ে' : 'Riya and Tanvir\'s wedding', 'event_date': _day(38), 'venue': bn ? 'সেনাকুঞ্জ, ঢাকা' : 'Senakunja, Dhaka'},
      ],
      'wedding/guests': [
        {'id': 1, 'name': bn ? 'করিম চাচা' : 'Karim Chacha', 'rsvp': 'yes', 'plus_ones': 2},
        {'id': 2, 'name': bn ? 'নাসরিন খালা' : 'Nasrin Khala', 'rsvp': 'yes', 'plus_ones': 1},
        {'id': 3, 'name': bn ? 'সুমন' : 'Sumon', 'rsvp': 'maybe', 'plus_ones': 0},
        {'id': 4, 'name': bn ? 'ফারহানা' : 'Farhana', 'rsvp': 'invited', 'plus_ones': 1},
        {'id': 5, 'name': bn ? 'জামিল ভাই' : 'Jamil Bhai', 'rsvp': 'no', 'plus_ones': 0},
        {'id': 6, 'name': bn ? 'রুবি আপা' : 'Ruby Apa', 'rsvp': 'yes', 'plus_ones': 3},
      ],
      'wedding/budget': [
        {'id': 1, 'category': 'venue', 'estimated': 20000000, 'actual': 18000000},
        {'id': 2, 'category': 'food', 'estimated': 30000000, 'actual': 12000000},
        {'id': 3, 'category': 'decor', 'estimated': 5000000, 'actual': 0},
      ],
      'wedding/tasks': [
        {'id': 1, 'title': bn ? 'কাজির সাথে কথা' : 'Talk to the Kazi', 'vendor': '', 'due_date': _day(-2), 'done': false},
        {'id': 2, 'title': bn ? 'ডেকোরেটরকে অগ্রিম' : 'Advance to the decorator', 'vendor': bn ? 'রঙধনু ডেকোর' : 'Rongdhonu Decor', 'due_date': _day(5), 'done': false},
        {'id': 3, 'title': bn ? 'কার্ড ছাপানো' : 'Print the cards', 'vendor': '', 'due_date': _day(9), 'done': false},
        {'id': 4, 'title': bn ? 'হলুদের শাড়ি' : 'Holud saris', 'vendor': '', 'due_date': _day(-10), 'done': true},
      ],
      // row 40: a class routine for today and tomorrow
      'student/routine': [
        {'id': 1, 'day': _weekday(0), 'subject': bn ? 'পদার্থবিজ্ঞান' : 'Physics', 'start': '08:00', 'end': '09:00', 'room': '204'},
        {'id': 2, 'day': _weekday(0), 'subject': bn ? 'গণিত' : 'Mathematics', 'start': '09:15', 'end': '10:15', 'room': '201'},
        {'id': 3, 'day': _weekday(0), 'subject': bn ? 'ইংরেজি' : 'English', 'start': '11:00', 'end': '12:00', 'room': ''},
        {'id': 4, 'day': _weekday(1), 'subject': bn ? 'রসায়ন' : 'Chemistry', 'start': '08:00', 'end': '09:30', 'room': bn ? 'ল্যাব ২' : 'Lab 2'},
      ],
      'student/assignments': [
        {'id': 1, 'title': bn ? 'গণিত অ্যাসাইনমেন্ট ৩' : 'Maths assignment 3', 'kind': 'assignment', 'due_date': _day(2), 'done': false},
        {'id': 2, 'title': bn ? 'পদার্থবিজ্ঞান মিডটার্ম' : 'Physics midterm', 'kind': 'exam', 'due_date': _day(9), 'done': false},
      ],
      'student/courses': [],
      'student/goals': [
        {'id': 1, 'title': bn ? 'প্রতিদিন ২ ঘণ্টা পড়া' : 'Study 2 hours a day', 'done': false},
      ],
    };

/// The gallery's fake server plus the made-up rows above. [offline]: every
/// one of those collections fails like a phone with no internet.
class _SeededApi extends FakeApi {
  _SeededApi({required super.mode, required super.lang, this.offline = false});
  final bool offline;

  @override
  Future<List<Map<String, dynamic>>> listItems(String path) async {
    final rows = _rows(lang == 'bn');
    if (rows.containsKey(path)) {
      if (offline) throw const SocketException('no internet (design shot)');
      return [for (final r in rows[path]!) Map<String, dynamic>.from(r)];
    }
    return super.listItems(path);
  }
}

/// Swaps the gallery's fake server for [_SeededApi] before [child] loads.
class _Seed extends StatefulWidget {
  const _Seed({required this.child, this.offline = false});
  final Widget child;
  final bool offline;
  @override
  State<_Seed> createState() => _SeedState();
}

class _SeedState extends State<_Seed> {
  @override
  void initState() {
    super.initState();
    final s = context.read<AppState>();
    final f = s.api as FakeApi;
    s.api = _SeededApi(mode: f.mode, lang: f.lang, offline: widget.offline);
  }

  @override
  Widget build(BuildContext context) => widget.child;
}

final _extras = <String, _Extra>{
  // row 36: my task lists with made-up tasks (one overdue, one with steps)
  'tm_lists': _Extra(() => const _Seed(child: TaskManagerScreen())),
  // row 36: the first list opened (its tasks and steps)
  'tm_board': _Extra(
    () => const _Seed(child: TaskManagerScreen()),
    act: (tester, t, bn) async {
      await _settle(tester);
      await tester.tap(find.text(bn ? 'ঈদের বাজার' : 'Eid shopping').first);
      await _settle(tester);
      await _settle(tester);
    },
  ),
  // row 39: no papers yet (the gallery shoots this in two variants only)
  'vault_empty': _Extra(() => const VaultScreen(previewUnlocked: true), mode: FakeMode.empty),
  // row 40: a class routine for today
  'student_week': _Extra(() => const _Seed(child: StudentCornerScreen())),
  // row 40: no internet, after the routine was opened once on this phone
  'student_offline': _Extra(
    () => const _Seed(offline: true, child: StudentCornerScreen()),
    prefs: (bn) {
      final r = _rows(bn);
      return {
        'student_corner_cache_v1': jsonEncode({
          'routine': r['student/routine'],
          'assignments': r['student/assignments'],
          'courses': r['student/courses'],
          'goals': r['student/goals'],
        }),
      };
    },
  ),
  // row 42: a wedding with guests, budget and tasks
  'wedding_plan': _Extra(() => const _Seed(child: WeddingEventsScreen())),
};

void main() {
  final skip = _out == null || _side == null;
  final o = _only;
  final only = (o == null || o.isEmpty) ? null : o.split(',').toSet();

  setUpAll(() async {
    if (skip) return;
    await gallerySetUpAll();
    Directory(_out!).createSync(recursive: true);
  });

  _extras.forEach((name, x) {
    if (only != null && !only.contains(name)) return;
    for (final lang in ['bn', 'en']) {
      for (final br in [Brightness.light, Brightness.dark]) {
        testWidgets('extra shot $name $lang ${br.name}', skip: skip, (tester) async {
          debugDisableShadows = false;
          final bn = lang == 'bn';
          SharedPreferences.setMockInitialValues(x.prefs?.call(bn) ?? <String, Object>{});
          final key = GlobalKey();
          await galleryPump(tester, name, lang, br, x.build(), x.mode, key: key);
          await _settle(tester);
          if (x.act != null) {
            FocusManager.instance.highlightStrategy = FocusHighlightStrategy.alwaysTouch;
            addTearDown(() => FocusManager.instance.highlightStrategy = FocusHighlightStrategy.automatic);
            await x.act!(tester, lookupAppLocalizations(Locale(lang)), bn);
            FocusManager.instance.primaryFocus?.unfocus();
            await tester.pump(const Duration(milliseconds: 400));
          }
          final boundary = key.currentContext!.findRenderObject() as RenderRepaintBoundary;
          final image = await tester.runAsync(() => boundary.toImage(pixelRatio: 2.0)) as ui.Image;
          final bytes = await tester.runAsync(() => image.toByteData(format: ui.ImageByteFormat.png));
          File('$_out/${name}_${lang}_${br == Brightness.light ? 'light' : 'dark'}.png')
              .writeAsBytesSync(bytes!.buffer.asUint8List());
          image.dispose();
          debugDisableShadows = true;
        });
      }
    }
  });
}

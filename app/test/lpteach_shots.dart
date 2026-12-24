// lpteach gallery states for test/screenshots_test.dart (approved design,
// owner inbox 006): the course path and the lesson card — bn / en, light /
// dark (full: true). Fake teaching-engine server (fake_lpteach.dart).
import 'package:flutter/material.dart';

import 'package:assisto/screens/lp2/teach/teach_lesson_screen.dart';
import 'package:assisto/screens/lp2/teach/teach_path_screen.dart';
import 'package:assisto/screens/lp2/teach/teach_test_screen.dart';

final Map<String, Widget Function(String)> lpteachShots = {
  'lt_path': (l) => const TeachPathScreen(),
  'lt_card': (l) =>
      TeachLessonScreen(lessonId: 'de-a1-u01-l04', title: l == 'bn' ? 'শব্দ: সালাম ও বিদায়' : 'Words: greetings'),
  'lt_grammar': (l) => TeachLessonScreen(lessonId: 'de-a1-u01-l08', title: l == 'bn' ? 'ব্যাকরণ' : 'Grammar'),
  'lt_unit_test': (l) => TeachTestScreen(unitId: 'de-a1-u01', title: l == 'bn' ? 'হ্যালো!' : 'Hello!'),
};

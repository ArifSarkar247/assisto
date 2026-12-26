// lpteach gallery states for test/screenshots_test.dart (approved design,
// owner inbox 006): the course path and the lesson card — bn / en, light /
// dark (full: true). Fake teaching-engine server (fake_lpteach.dart).
import 'package:flutter/material.dart';

import 'package:assisto/screens/lp2/teach/teach_exam_screen.dart';
import 'package:assisto/screens/lp2/teach/teach_goal_screen.dart';
import 'package:assisto/screens/lp2/teach/teach_lesson_screen.dart';
import 'package:assisto/screens/lp2/teach/teach_path_screen.dart';
import 'package:assisto/screens/lp2/teach/teach_review_screen.dart';
import 'package:assisto/screens/lp2/teach/teach_test_screen.dart';

import 'fake_lpteach.dart';

final Map<String, Widget Function(String)> lpteachShots = {
  'lt_path': (l) => const TeachPathScreen(),
  'lt_card': (l) =>
      TeachLessonScreen(lessonId: 'de-a1-u01-l04', title: l == 'bn' ? 'শব্দ: সালাম ও বিদায়' : 'Words: greetings'),
  'lt_grammar': (l) => TeachLessonScreen(lessonId: 'de-a1-u01-l08', title: l == 'bn' ? 'ব্যাকরণ' : 'Grammar'),
  'lt_unit_test': (l) => TeachTestScreen(unitId: 'de-a1-u01', title: l == 'bn' ? 'হ্যালো!' : 'Hello!'),
  // mockups 60-63 (waiting for the yes): review, mistakes, practice exam, goal
  'lt_review': (l) => const TeachReviewScreen(),
  'lt_mistakes': (l) => const TeachMistakesScreen(),
  'lt_exam': (l) => const TeachExamScreen(examId: 'de-a1-exam-1'),
  'lt_exam_module': (l) => TeachExamModuleScreen(run: fakeLpTeachExamRun),
  'lt_goal': (l) => const TeachGoalScreen(),
  // mockup 78: an English lesson card with the Write box and the "phone cannot hear" choice open
  'lt_card_en': (l) => TeachLessonScreen(
    lessonId: 'en-a1-u01-l04',
    title: l == 'bn' ? 'শব্দ: সম্ভাষণ ও ভদ্রতা' : 'Words: greetings and polite words',
    debugCardOpen: true,
  ),
  // mockup 85 (waiting for the owner's yes): an IELTS-style task — before without, after with the AI feedback link
  'lt_task_iel': (l) => TeachLessonScreen(
    lessonId: 'iel-p1-u07-l09',
    title: l == 'bn' ? 'লেখা: টাস্ক ২ রচনা' : 'Writing: a Task 2 essay',
    debugAtTask: true,
    showAiFeedback: false,
  ),
  'lt_task_iel_ai': (l) => TeachLessonScreen(
    lessonId: 'iel-p1-u07-l09',
    title: l == 'bn' ? 'লেখা: টাস্ক ২ রচনা' : 'Writing: a Task 2 essay',
    debugAtTask: true,
    showAiFeedback: true,
  ),
};

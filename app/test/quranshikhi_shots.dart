// quranshikhi gallery states for test/screenshots_test.dart and the owner
// mockups 70-76 (qs-design-shots.yml): the Quran Shikhi course path, the
// letter card (pronunciation shown / tracing open), the ayah card (meaning +
// recitation / build-the-ayah open), the tajweed rule intro, review and the
// mistakes notebook — bn / en, light / dark. Fake server
// (fake_quranshikhi.dart); the Arabic is the Tanzil text from the course and
// the only meaning text is the existing verbatim QuranEnc fixture (1:1).
import 'package:flutter/material.dart';

import 'package:assisto/screens/lp2/teach/quran/qs_review_screen.dart';
import 'package:assisto/screens/lp2/teach/teach_lesson_screen.dart';
import 'package:assisto/screens/lp2/teach/teach_path_screen.dart';

import 'fake_quranshikhi.dart';

Widget _card(String l, String id, {bool reveal = false, bool write = false}) => Scaffold(
  appBar: AppBar(title: Text(l == 'bn' ? 'কুরআন শিখি' : 'Quran Shikhi')),
  body: SafeArea(
    child: QuranTeachCard(
      lessonId: 'qur-shot',
      item: qsItems[id]!,
      speakNote: qsSpeakNote,
      index: 0,
      count: 7,
      onProgress: (_) {},
      onNext: () {},
      startRevealed: reveal,
      startWriting: write,
    ),
  ),
);

final Map<String, Widget Function(String)> quranShikhiShots = {
  'qs_path': (l) => const TeachPathScreen(lang: 'qur', level: 'Q1', levels: ['Q1', 'Q2', 'Q3', 'Q4']),
  'qs_card_letter': (l) => _card(l, 'qur-q1-u01-ba', reveal: true),
  'qs_card_trace': (l) => _card(l, 'qur-q1-u01-ba', write: true),
  'qs_card_ayah': (l) => _card(l, 'qur-q4-u01-s1a1', reveal: true),
  'qs_card_build': (l) => _card(l, 'qur-q4-u01-s1a1', write: true),
  'qs_rule': (l) => TeachLessonScreen(lessonId: 'qur-q3-u01-l04', title: l == 'bn' ? 'ইকলাব' : 'Iqlab'),
  'qs_review': (l) => const QsReviewScreen(lang: 'qur'),
  'qs_mistakes': (l) => const QsMistakesScreen(lang: 'qur'),
};

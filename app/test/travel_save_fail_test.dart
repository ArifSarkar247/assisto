// train-real (row 41, travel planner): a trip, day, budget line or packing
// item that could not be saved always said the generic "Couldn't save" —
// with no internet (a hill station, a launch) the user did not learn WHY or
// that the change is NOT kept. The honest line names the cause; existing texts.
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:assisto/api.dart';
import 'package:assisto/l10n/app_localizations.dart';
import 'package:assisto/screens/life/life_common.dart' show lifeSaveFailText;

void main() {
  for (final lang in ['en', 'bn']) {
    final t = lookupAppLocalizations(Locale(lang));
    test('$lang: no internet -> "not saved, try again online"', () {
      expect(lifeSaveFailText(t, ApiException('network down')), t.p3lOfflineNoSave);
    });
    test('$lang: our server broke -> the server line, never the user\'s internet', () {
      expect(lifeSaveFailText(t, ApiException('boom', 502)), t.m3ErrServer);
    });
    test('$lang: refused (4xx) -> the plain save line; offline copy -> not saved', () {
      expect(lifeSaveFailText(t, ApiException('bad', 400)), t.saveFailed);
      expect(lifeSaveFailText(t, ApiException('bad', 400), offline: true), t.p3lOfflineNoSave);
    });
  }
}

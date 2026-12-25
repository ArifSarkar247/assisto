// safeplans: gallery states for test/screenshots_test.dart — Safety plans
// (free guardian, Safe Family active, not on sale). inbox 020: the old ad
// unlock page is removed — never an ad on a safety screen.
import 'package:flutter/material.dart';

import 'package:assisto/safe_plans/safe_plans_screen.dart';

import 'safeplans_fakes.dart';

final Map<String, Widget Function(String)> safeplansShots = {
  'spl_free_guardian': (_) => SafePlansScreen(api: FakeSafeApi(safeStatus())),
  'spl_family_active': (_) =>
      SafePlansScreen(api: FakeSafeApi(safeStatus(plan: 'family', total: 112))),
  'spl_not_on_sale': (_) => SafePlansScreen(api: FakeSafeApi(safeStatus(onSale: false))),
};

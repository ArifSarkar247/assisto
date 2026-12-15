// e2e-17-43: on a fresh phone RideStore read back `const []`, so the first
// recent trip / saved place / craving threw "Cannot remove from an
// unmodifiable list" and was never saved (emulator run 49554789753).
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:assisto/state.dart';
import 'package:assisto/widgets/ride_store.dart';

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    Settings.resetForTest();
  });

  test('fresh phone: first trip, place and craving are saved', () async {
    final s = RideStore();
    expect(await s.pushTrip('Gulshan 2'), ['Gulshan 2']);
    expect(await s.recentTrips(), ['Gulshan 2']);
    final places = await s.savePlace(
        const SavedPlace(kind: SavedPlace.home, label: 'Home', address: 'Gulshan 2'));
    expect(places.single.address, 'Gulshan 2');
    expect((await s.places()).single.kind, SavedPlace.home);
    expect((await s.saveCraving('kacchi')).single.query, 'kacchi');
    expect((await s.removeCraving(const SavedCraving('kacchi'))), isEmpty);
    expect(await s.removePlace(places.single), isEmpty);
  });
}

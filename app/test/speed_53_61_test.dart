// speed-53-61: the Nearby offline cache keeps exactly the same data when a big
// area is encoded / decoded on a background isolate, and the small index
// gives the token the screen sends while the big file is still being read.
import 'package:assisto/nearby/area_cache.dart';
import 'package:flutter_test/flutter_test.dart';

EmergencyArea _big(int n, {String version = 'BD:7'}) => EmergencyArea(
      key: '23:90',
      lat0: 22,
      lat1: 25,
      lon0: 89,
      lon1: 92,
      version: version,
      country: 'BD',
      attribution: '© OpenStreetMap contributors (ODbL)',
      places: [
        for (var i = 0; i < n; i++)
          AreaPlace(i + 1, i.isEven ? 'pharmacy' : 'hospital', 'নমুনা $i', 'Sample $i', 23.70 + i * 0.0001,
              90.38 + i * 0.0001, i % 4 == 0 ? '0171100${i.toString().padLeft(4, '0')}' : '', 'osm',
              i % 4 == 0 ? (i % 8 == 0 ? 'admin' : 'osm') : ''),
      ],
    );

void main() {
  test('a big area round-trips through the cache unchanged (off the UI thread)', () async {
    final store = MemoryAreaStore();
    final c = AreaCache(store, clock: () => DateTime(2026, 12, 24, 10));
    final a = _big(3000);
    await c.put(a);
    expect(store.files['area_23:90']!.length, greaterThan(kAreaOffThreadChars));
    final b = (await c.lookup(23.7577, 90.3897))!;
    expect(b.version, 'BD:7');
    expect(b.places.length, 3000);
    expect(b.toServerShape()['rows'], a.toServerShape()['rows']);
    expect(nearestFirst(b.places, 23.7577, 90.3897).map((x) => x.$1.id).take(20).toList(),
        nearestFirst(a.places, 23.7577, 90.3897).map((x) => x.$1.id).take(20).toList());
  });

  test('the token comes from the small index (same area lookup reads)', () async {
    final c = AreaCache(MemoryAreaStore(), clock: () => DateTime(2026, 12, 24, 10));
    expect(await c.savedVersion(23.75, 90.39), '');
    await c.put(_big(5, version: 'BD:3'));
    expect(await c.savedVersion(23.75, 90.39), 'BD:3');
    expect((await c.lookup(23.75, 90.39))!.version, 'BD:3');
    expect(await c.savedVersion(40, -100), '');
  });
}

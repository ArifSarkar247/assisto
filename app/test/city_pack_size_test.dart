// city-blood-best (board row 61, offline Dhaka): the size shown before the
// offline map download counts every file the phone fetches — tiles plus the
// Bangla fonts and icons (server `total_bytes`); an older manifest (tiles
// only) still shows the tile sum, never less than the tiles.
import 'package:assisto/city/map/city_map_style.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  const mb = 1024 * 1024;
  Map<String, dynamic> m({int? total}) => {
        'version': '20261224.1',
        'files': [
          {'name': 'dhaka_base.pmtiles', 'bytes': 21 * mb},
          {'name': 'dhaka_buildings.pmtiles', 'bytes': 15 * mb},
        ],
        if (total != null) 'total_bytes': total,
      };

  test('new manifest: tiles + fonts + icons', () {
    expect(CityMapStyle.packBytes(m(total: 38 * mb)), 36 * mb); // download progress: tiles
    expect(CityMapStyle.packBytesShown(m(total: 38 * mb)), 38 * mb);
  });

  test('old manifest without total_bytes: the tile sum', () {
    expect(CityMapStyle.packBytesShown(m()), 36 * mb);
  });

  test('a broken total never shows less than the tiles', () {
    expect(CityMapStyle.packBytesShown(m(total: 1)), 36 * mb);
    expect(CityMapStyle.packBytesShown({...m(), 'total_bytes': 'x'}), 36 * mb);
  });
}

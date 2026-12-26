// city-blood-gaps (board row 61, CITY_BENCH gap 8; mockup 86): before the
// offline Dhaka download the phone's free space is checked. The pack must fit
// AND 200 MB must stay free. Unknown free space (older build, other OS, the
// platform call failed) never blocks. The check stays OFF until the owner's
// yes on mockup 86.
import 'package:assisto/city/map/city_map_style.dart';
import 'package:assisto/screens/city/city_map_screen.dart' show kCityPackSpaceCheck;
import 'package:flutter_test/flutter_test.dart';

void main() {
  const mb = 1024 * 1024;
  const pack = 42 * mb;

  test('fits only when the pack + the 200 MB reserve are free', () {
    expect(CityMapStyle.packSpaceReserveBytes, 200 * mb);
    expect(CityMapStyle.packFits(242 * mb, pack), isTrue);
    expect(CityMapStyle.packFits(242 * mb - 1, pack), isFalse);
    expect(CityMapStyle.packFits(20 * mb, pack), isFalse);
    expect(CityMapStyle.packFits(8 * 1024 * mb, pack), isTrue);
  });

  test('unknown free space never blocks', () {
    expect(CityMapStyle.packFits(null, pack), isNull);
    expect(CityMapStyle.packFits(-1, pack), isNull);
  });

  test('MB shown: need rounds up, free rounds down (never over-promise)', () {
    expect(CityMapStyle.mbUp(pack), 42);
    expect(CityMapStyle.mbUp(pack + 1), 43);
    expect(CityMapStyle.mbUp(0), 0);
    expect(CityMapStyle.mbDown(20 * mb - 1), 19);
    expect(CityMapStyle.mbDown(20 * mb), 20);
    expect(CityMapStyle.mbDown(-5), 0);
  });

  test('on after the owner said yes on mockup 86 (inbox 037)', () {
    expect(kCityPackSpaceCheck, isTrue);
  });
}

// rel-33: the Probashi corner's money parsing, out of the private _PMath so
// it is unit-tested. Mirrors backend/core/logic/probashi.py to_minor (integer
// minor units, half-up on the 3rd decimal). A Bangla keyboard's digits and
// grouping commas (1,234.50 typed in Bangla digits) are understood — they used to parse as 0, so
// a Bangla amount was refused as "amount required".
import '../money_common.dart' show moneyAscii;

/// [v] (String / int / double) -> integer minor units (poisha / cents).
int probashiToMinor(dynamic v) {
  if (v == null || v == '') return 0;
  if (v is bool) return 0;
  if (v is int) return v;
  if (v is double) return (v * 100).round();
  var s = moneyAscii(v.toString());
  final neg = s.startsWith('-');
  if (neg) s = s.substring(1);
  String whole, frac;
  if (s.contains('.')) {
    final parts = s.split('.');
    whole = parts[0];
    frac = parts.length > 1 ? parts[1] : '';
  } else {
    whole = s;
    frac = '';
  }
  whole = whole.isEmpty ? '0' : whole;
  frac = ('${frac}000').substring(0, 3); // remmeter: was '00' -> RangeError on whole amounts
  final major = int.tryParse(whole);
  final milli = int.tryParse(frac);
  if (major == null || milli == null) return 0;
  var minor = major * 100 + milli ~/ 10;
  if (milli % 10 >= 5) minor += 1;
  return neg ? -minor : minor;
}

/// An exchange rate the user typed (32.5 in Bangla or Latin digits); junk / negative -> 0.
double probashiParseRate(dynamic v) {
  if (v == null || v == '') return 0.0;
  final r = double.tryParse(moneyAscii(v.toString()));
  if (r == null || !r.isFinite) return 0.0;
  return r >= 0 ? r : 0.0;
}

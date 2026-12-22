"""train-real — other names people type for a railway station.

The official timetable uses the new official spellings (Bogura, Chattogram,
Cumilla, Jashore ...) and the Bangla data calls Kamalapur just "ঢাকা". People
still type the old English names, the city instead of the station
("Gazipur" for Joydebpur), the landmark ("Airport", "কমলাপুর") or Bangla
without the dot (বগুরা). Each alias belongs to exactly one station code in
data/train/br_stations.json (a test checks it). The phone gets the same list
in the offline pack ("al"), so search works the same with no internet.

Only names in everyday use are listed; nothing here is fetched from anywhere.
"""
import re
import unicodedata

STATION_ALIASES = {
    "dhaka-kamalapur": ("dhaka", "kamalapur", "kamlapur", "কমলাপুর"),
    "dhaka-airport": ("airport", "biman bandar", "bimanbandar", "biman bondor", "bimanbondor",
                      "বিমানবন্দর", "এয়ারপোর্ট"),
    "dhaka-cantonment": ("cantonment", "ক্যান্টনমেন্ট"),
    "joydebpur": ("joydevpur", "jaydebpur", "gazipur", "গাজীপুর"),
    "bogura": ("bogra", "বগুরা"),
    "chattogram": ("chittagong", "ctg", "chottogram", "চিটাগাং"),
    "cumilla": ("comilla",),
    "jashore": ("jessore", "যশোহর"),
    "ishwardi": ("ishurdi", "iswardi", "isurdi", "ইশ্বরদী"),
    "sreemangal": ("srimangal", "shrimangal"),
    "saidpur": ("syedpur", "sayedpur"),
    "cox-s-bazar": ("coxs bazar", "cox bazar", "coxsbazar", "coxbazar"),
    "chapainawabganj": ("chapai nawabganj", "chapai", "nawabganj"),
    "brahmanbaria": ("b baria", "bbaria"),
    "mymensingh": ("mymensing", "moymonsingh"),
    "biral": ("birol",),
    "joypurhat": ("jaipurhat",),
    "netrokona": ("netrakona",),
    "santahar": ("shantahar",),
    "parbatipur": ("parbotipur",),
    "lalmonirhat": ("lalmonirhut",),
    "kishoreganj": ("kishorganj",),
    "narayanganj": ("narayangonj",),
    "panchagarh": ("panchagar", "ponchogor"),
    "bhairab-bazar": ("bhairab",),
    "thakurgaon-road": ("thakurgaon",),
    "jamalpur-town": ("jamalpur",),
}

_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_DROP = re.compile(r"['’`.]")


def canon(s):
    """One form for a typed name: NFC (a keyboard's ড + ় == the data's ড়),
    lower case, ASCII digits, no apostrophes or dots, single spaces."""
    s = unicodedata.normalize("NFC", str(s or "")).lower().translate(_BN_DIGITS)
    s = _DROP.sub("", s).replace("-", " ").replace("‌", "").replace("‍", "")
    return re.sub(r"\s+", " ", s).strip()


def core_name(s):
    """"dhaka (kamalapur)" -> "dhaka": the name without the bracketed part."""
    return re.sub(r"\s*\(.*?\)\s*", " ", canon(s)).strip()

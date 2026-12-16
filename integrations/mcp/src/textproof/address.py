"""Indian address parsing.

Indian addresses are famously unstructured: "Flat 4B, Sunrise Apts, Near
Andheri Station, Andheri West, Mumbai 400058" has no field delimiters, and the
same address can be written a dozen ways. This is a heuristic parser, not a
geocoder: it extracts what it can and reports what it could not place, rather
than inventing structure.

Works on Latin and Devanagari input.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from .numbers import to_ascii_digits

STATES = {
    "andhra pradesh": "Andhra Pradesh", "arunachal pradesh": "Arunachal Pradesh",
    "assam": "Assam", "bihar": "Bihar", "chhattisgarh": "Chhattisgarh",
    "goa": "Goa", "gujarat": "Gujarat", "haryana": "Haryana",
    "himachal pradesh": "Himachal Pradesh", "jharkhand": "Jharkhand",
    "karnataka": "Karnataka", "kerala": "Kerala", "madhya pradesh": "Madhya Pradesh",
    "maharashtra": "Maharashtra", "manipur": "Manipur", "meghalaya": "Meghalaya",
    "mizoram": "Mizoram", "nagaland": "Nagaland", "odisha": "Odisha",
    "punjab": "Punjab", "rajasthan": "Rajasthan", "sikkim": "Sikkim",
    "tamil nadu": "Tamil Nadu", "telangana": "Telangana", "tripura": "Tripura",
    "uttar pradesh": "Uttar Pradesh", "uttarakhand": "Uttarakhand",
    "west bengal": "West Bengal", "delhi": "Delhi", "jammu and kashmir": "Jammu and Kashmir",
    "ladakh": "Ladakh", "puducherry": "Puducherry", "chandigarh": "Chandigarh",
}

# Major cities, mapped to their state. Not exhaustive; covers the top metros
# and state capitals, which is where most address volume sits.
CITIES = {
    "mumbai": "Maharashtra", "pune": "Maharashtra", "nagpur": "Maharashtra",
    "nashik": "Maharashtra", "thane": "Maharashtra", "navi mumbai": "Maharashtra",
    "delhi": "Delhi", "new delhi": "Delhi", "gurugram": "Haryana",
    "gurgaon": "Haryana", "noida": "Uttar Pradesh", "ghaziabad": "Uttar Pradesh",
    "bengaluru": "Karnataka", "bangalore": "Karnataka", "mysuru": "Karnataka",
    "mysore": "Karnataka", "mangaluru": "Karnataka", "hubballi": "Karnataka",
    "hyderabad": "Telangana", "warangal": "Telangana", "secunderabad": "Telangana",
    "chennai": "Tamil Nadu", "coimbatore": "Tamil Nadu", "madurai": "Tamil Nadu",
    "tiruchirappalli": "Tamil Nadu", "salem": "Tamil Nadu", "tirunelveli": "Tamil Nadu",
    "kolkata": "West Bengal", "howrah": "West Bengal", "siliguri": "West Bengal",
    "durgapur": "West Bengal", "asansol": "West Bengal",
    "ahmedabad": "Gujarat", "surat": "Gujarat", "vadodara": "Gujarat",
    "rajkot": "Gujarat", "bhavnagar": "Gujarat", "jamnagar": "Gujarat",
    "jaipur": "Rajasthan", "jodhpur": "Rajasthan", "udaipur": "Rajasthan",
    "kota": "Rajasthan", "ajmer": "Rajasthan",
    "lucknow": "Uttar Pradesh", "kanpur": "Uttar Pradesh", "varanasi": "Uttar Pradesh",
    "agra": "Uttar Pradesh", "prayagraj": "Uttar Pradesh", "meerut": "Uttar Pradesh",
    "patna": "Bihar", "gaya": "Bihar", "muzaffarpur": "Bihar",
    "bhopal": "Madhya Pradesh", "indore": "Madhya Pradesh", "jabalpur": "Madhya Pradesh",
    "gwalior": "Madhya Pradesh",
    "chandigarh": "Chandigarh", "ludhiana": "Punjab", "amritsar": "Punjab",
    "jalandhar": "Punjab",
    "kochi": "Kerala", "cochin": "Kerala", "thiruvananthapuram": "Kerala",
    "trivandrum": "Kerala", "kozhikode": "Kerala", "thrissur": "Kerala",
    "bhubaneswar": "Odisha", "cuttack": "Odisha",
    "guwahati": "Assam", "dispur": "Assam",
    "raipur": "Chhattisgarh", "ranchi": "Jharkhand", "jamshedpur": "Jharkhand",
    "dehradun": "Uttarakhand", "shimla": "Himachal Pradesh",
    "panaji": "Goa", "margao": "Goa",
    "visakhapatnam": "Andhra Pradesh", "vijayawada": "Andhra Pradesh",
    "guntur": "Andhra Pradesh", "tirupati": "Andhra Pradesh",
    "puducherry": "Puducherry", "pondicherry": "Puducherry",
    "srinagar": "Jammu and Kashmir", "jammu": "Jammu and Kashmir",
}

# Devanagari names for the highest-volume cities and states.
DEVANAGARI = {
    "मुंबई": "Mumbai", "दिल्ली": "Delhi", "बेंगलुरु": "Bengaluru",
    "बंगलौर": "Bengaluru", "हैदराबाद": "Hyderabad", "चेन्नई": "Chennai",
    "कोलकाता": "Kolkata", "पुणे": "Pune", "अहमदाबाद": "Ahmedabad",
    "जयपुर": "Jaipur", "लखनऊ": "Lucknow", "कानपुर": "Kanpur",
    "नागपुर": "Nagpur", "इंदौर": "Indore", "भोपाल": "Bhopal",
    "पटना": "Patna", "सूरत": "Surat", "वाराणसी": "Varanasi",
    "आगरा": "Agra", "नोएडा": "Noida", "गुरुग्राम": "Gurugram",
    "महाराष्ट्र": "Maharashtra", "उत्तर प्रदेश": "Uttar Pradesh",
    "कर्नाटक": "Karnataka", "तमिलनाडु": "Tamil Nadu", "तेलंगाना": "Telangana",
    "गुजरात": "Gujarat", "राजस्थान": "Rajasthan", "बिहार": "Bihar",
    "पश्चिम बंगाल": "West Bengal", "केरल": "Kerala", "मध्य प्रदेश": "Madhya Pradesh",
}

LANDMARK_RE = re.compile(
    r"\b(?:near|opposite|opp\.?|behind|beside|next to|adjacent to|across from)\s+([^,;]+)",
    re.I,
)
BUILDING_RE = re.compile(
    r"\b((?:flat|apt|apartment|house|plot|door|unit|shop|office|villa|block|tower|floor)"
    r"[\s.#-]*[A-Za-z0-9/-]+(?:\s*,?\s*[A-Za-z0-9 .-]{0,40})?)",
    re.I,
)
PINCODE_RE = re.compile(r"(?<!\d)([1-9]\d{5})(?!\d)")


@dataclass
class Address:
    pincode: str | None = None
    state: str | None = None
    city: str | None = None
    landmark: str | None = None
    building: str | None = None
    area: str | None = None
    unparsed: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    @property
    def confidence(self) -> str:
        have = sum(1 for v in (self.pincode, self.state, self.city) if v)
        return {3: "high", 2: "medium", 1: "low"}.get(have, "none")


def parse(text: str) -> Address:
    """Parse an Indian address into fields. Heuristic; reports what it missed."""
    addr = Address()
    work = to_ascii_digits(text)

    m = PINCODE_RE.search(work)
    if m:
        addr.pincode = m.group(1)
        work = work[:m.start()] + " " + work[m.end():]

    # Longest city name first so "navi mumbai" beats "mumbai".
    for name in sorted(CITIES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(name)}\b", work, re.I):
            addr.city = name.title()
            addr.state = CITIES[name]
            work = re.sub(rf"\b{re.escape(name)}\b", " ", work, flags=re.I)
            break

    for name in sorted(STATES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(name)}\b", work, re.I):
            addr.state = STATES[name]
            work = re.sub(rf"\b{re.escape(name)}\b", " ", work, flags=re.I)
            break

    for dev, latin in sorted(DEVANAGARI.items(), key=lambda kv: len(kv[0]), reverse=True):
        if dev in work:
            if latin.lower() in CITIES and not addr.city:
                addr.city = latin
                addr.state = CITIES[latin.lower()]
            elif latin in STATES.values() and not addr.state:
                addr.state = latin
            work = work.replace(dev, " ")

    m = LANDMARK_RE.search(work)
    if m:
        addr.landmark = m.group(1).strip(" ,.")
        work = work[:m.start()] + " " + work[m.end():]

    m = BUILDING_RE.search(work)
    if m:
        addr.building = m.group(1).strip(" ,.")
        work = work[:m.start()] + " " + work[m.end():]

    leftovers = [p.strip(" ,.") for p in re.split(r"[,;\n]", work) if p.strip(" ,.")]
    if leftovers:
        addr.area = leftovers[0]
        addr.unparsed = leftovers[1:]

    return addr


def summarize(addr: Address) -> dict:
    return {
        "confidence": addr.confidence,
        "filled": [k for k, v in addr.to_dict().items() if v and k != "unparsed"],
        "missing": [k for k in ("pincode", "state", "city") if not getattr(addr, k)],
    }

"""Realistic locale test data.

Most i18n test suites use "John Doe" translated into the target script, which
tests nothing: it has the wrong length, the wrong phonology, and the wrong
name distribution. This module ships curated, plausible data per locale so
layout and truncation bugs surface before users see them.
"""
from __future__ import annotations

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class LocaleData:
    code: str
    name: str
    first_male: tuple[str, ...]
    first_female: tuple[str, ...]
    last: tuple[str, ...]
    cities: tuple[str, ...]
    phone_template: str
    currency: str
    date_order: str


DATA: dict[str, LocaleData] = {
    "hi": LocaleData(
        "hi", "Hindi",
        ("आरव", "विक्रम", "रोहन", "आदित्य", "कबीर", "सिद्धार्थ"),
        ("प्रिया", "अनन्या", "मीरा", "काव्या", "ईशा", "रिया"),
        ("शर्मा", "वर्मा", "गुप्ता", "सिंह", "पटेल", "मिश्रा"),
        ("मुंबई", "दिल्ली", "बेंगलुरु", "पुणे", "जयपुर", "लखनऊ"),
        "+91 98XXX XXXXX", "₹", "DD/MM/YYYY",
    ),
    "bn": LocaleData(
        "bn", "Bengali",
        ("অর্ণব", "সুব্রত", "রাহুল", "দেবজিৎ", "অমিত", "সৌরভ"),
        ("রিয়া", "অনন্যা", "মৌমিতা", "পূজা", "শ্রেয়া", "তনুশ্রী"),
        ("ব্যানার্জী", "চ্যাটার্জী", "দাস", "সেন", "মুখার্জী", "ঘোষ"),
        ("কলকাতা", "হাওড়া", "শিলিগুড়ি", "দুর্গাপুর", "আসানসোল", "কাঁথি"),
        "+91 98XXX XXXXX", "₹", "DD/MM/YYYY",
    ),
    "ta": LocaleData(
        "ta", "Tamil",
        ("அர்ஜுன்", "கார்த்திக்", "சூர்யா", "விஜய்", "அஜித்", "பிரகாஷ்"),
        ("பிரியா", "கவிதா", "லக்ஷ்மி", "தீபா", "மீனா", "அனிதா"),
        ("சுப்ரமணியன்", "ஐயர்", "ராமன்", "கிருஷ்ணன்", "நடராஜன்", "மூர்த்தி"),
        ("சென்னை", "கோயம்புத்தூர்", "மதுரை", "திருச்சி", "சேலம்", "திருநெல்வேலி"),
        "+91 98XXX XXXXX", "₹", "DD/MM/YYYY",
    ),
    "te": LocaleData(
        "te", "Telugu",
        ("రవి", "శ్రీనివాస్", "కార్తీక్", "వెంకట్", "సాయి", "ప్రవీణ్"),
        ("లక్ష్మి", "ప్రియా", "స్వాతి", "దీప్తి", "అనిత", "కావ్య"),
        ("రెడ్డి", "రావు", "నాయుడు", "శర్మ", "చౌదరి", "వర్మ"),
        ("హైదరాబాద్", "విజయవాడ", "విశాఖపట్నం", "గుంటూరు", "వరంగల్", "తిరుపతి"),
        "+91 98XXX XXXXX", "₹", "DD/MM/YYYY",
    ),
    "kn": LocaleData(
        "kn", "Kannada",
        ("ಮಂಜುನಾಥ", "ರಾಕೇಶ್", "ಸಂತೋಷ್", "ವಿನೋದ್", "ಪ್ರಕಾಶ್", "ಗಿರೀಶ್"),
        ("ದೀಪಾ", "ಅನಿತಾ", "ಕವಿತಾ", "ಶ್ವೇತಾ", "ಲಕ್ಷ್ಮಿ", "ರೇಖಾ"),
        ("ಗೌಡ", "ಹೆಗ್ಡೆ", "ಶೆಟ್ಟಿ", "ರಾವ್", "ನಾಯಕ್", "ಪಾಟೀಲ"),
        ("ಬೆಂಗಳೂರು", "ಮೈಸೂರು", "ಹುಬ್ಬಳ್ಳಿ", "ಮಂಗಳೂರು", "ಬೆಳಗಾವಿ", "ಶಿವಮೊಗ್ಗ"),
        "+91 98XXX XXXXX", "₹", "DD/MM/YYYY",
    ),
    "ml": LocaleData(
        "ml", "Malayalam",
        ("അനൂപ്", "രാഹുൽ", "വിനീത്", "സജിൻ", "അരുൺ", "മനോജ്"),
        ("അഞ്ജലി", "ദീപ്തി", "ലക്ഷ്മി", "നിത്യ", "ശ്രുതി", "രേഖ"),
        ("നായർ", "മേനോൻ", "പിള്ള", "വർമ്മ", "കുറുപ്പ്", "ജോർജ്"),
        ("തിരുവനന്തപുരം", "കൊച്ചി", "കോഴിക്കോട്", "തൃശൂർ", "കൊല്ലം", "കണ്ണൂർ"),
        "+91 98XXX XXXXX", "₹", "DD/MM/YYYY",
    ),
    "mr": LocaleData(
        "mr", "Marathi",
        ("ओंकार", "सचिन", "प्रसाद", "अमोल", "निखिल", "गणेश"),
        ("स्नेहा", "प्रिया", "अदिती", "माधुरी", "स्वराली", "केतकी"),
        ("देशमुख", "जोशी", "पाटील", "कुलकर्णी", "शिंदे", "गायकवाड"),
        ("मुंबई", "पुणे", "नागपूर", "नाशिक", "कोल्हापूर", "औरंगाबाद"),
        "+91 98XXX XXXXX", "₹", "DD/MM/YYYY",
    ),
    "gu": LocaleData(
        "gu", "Gujarati",
        ("જયેશ", "હિરેન", "મનીષ", "કિરણ", "પરેશ", "ભાવેશ"),
        ("હેતલ", "પ્રિયા", "નીતા", "કિન્નરી", "ફાલ્ગુની", "રીટા"),
        ("પટેલ", "શાહ", "દેસાઈ", "મહેતા", "જોશી", "ત્રિવેદી"),
        ("અમદાવાદ", "સુરત", "વડોદરા", "રાજકોટ", "ભાવનગર", "જામનગર"),
        "+91 98XXX XXXXX", "₹", "DD/MM/YYYY",
    ),
    "en": LocaleData(
        "en", "English",
        ("Aarav", "Vikram", "Rohan", "Aditya", "Kabir", "Siddharth"),
        ("Priya", "Ananya", "Meera", "Kavya", "Isha", "Riya"),
        ("Sharma", "Verma", "Gupta", "Singh", "Patel", "Mishra"),
        ("Mumbai", "Delhi", "Bengaluru", "Pune", "Jaipur", "Lucknow"),
        "+91 98XXX XXXXX", "₹", "DD/MM/YYYY",
    ),
}

KINDS = ("name", "full_name", "address", "phone", "currency", "date", "sentence")


def _rng(seed: int | None) -> random.Random:
    return random.Random(seed)


def generate(locale: str, kind: str = "full_name", count: int = 5, seed: int | None = None) -> list[str]:
    """Generate plausible test values for a locale."""
    if locale not in DATA:
        raise ValueError(f"unsupported locale {locale!r}; choose from {sorted(DATA)}")
    if kind not in KINDS:
        raise ValueError(f"unsupported kind {kind!r}; choose from {list(KINDS)}")
    d = DATA[locale]
    r = _rng(seed)
    out: list[str] = []

    for _ in range(count):
        if kind == "name":
            pool = d.first_male if r.random() < 0.5 else d.first_female
            out.append(r.choice(pool))
        elif kind == "full_name":
            pool = d.first_male if r.random() < 0.5 else d.first_female
            out.append(f"{r.choice(pool)} {r.choice(d.last)}")
        elif kind == "address":
            out.append(f"{r.randint(1, 240)}, {r.choice(d.cities)} {r.randint(110001, 700099)}")
        elif kind == "phone":
            out.append(d.phone_template.replace("XXX", f"{r.randint(100, 999)}"))
        elif kind == "currency":
            out.append(f"{d.currency}{r.randint(99, 99999):,}")
        elif kind == "date":
            day, month, year = r.randint(1, 28), r.randint(1, 12), r.randint(2024, 2027)
            out.append(f"{day:02d}/{month:02d}/{year}")
        elif kind == "sentence":
            out.append(f"{r.choice(d.first_male)} {r.choice(d.cities)} से हैं।")
    return out


def locales() -> list[dict]:
    return [{"code": d.code, "name": d.name, "currency": d.currency, "date_order": d.date_order} for d in DATA.values()]

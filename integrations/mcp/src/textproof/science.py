"""Scientific text primitives.

An agent can write a methods section. It cannot reliably tell you that
"5 mg/kg" and "5000 μg/kg" are the same quantity, that a DOI is malformed, or
that a reported p-value is impossible. These are deterministic checks, and
they are exactly the kind of thing a research workflow needs to be
trustworthy.

Covers: physical quantities and SI conversion, scientific notation, citation
identifiers, statistical notation, and chemical formulas.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict, field

# ---------------------------------------------------------------------------
# Units
# ---------------------------------------------------------------------------

# symbol -> (dimension, factor to the SI base unit)
UNITS: dict[str, tuple[str, float]] = {
    # length
    "m": ("length", 1.0), "km": ("length", 1e3), "cm": ("length", 1e-2),
    "mm": ("length", 1e-3), "um": ("length", 1e-6), "µm": ("length", 1e-6),
    "μm": ("length", 1e-6), "nm": ("length", 1e-9), "pm": ("length", 1e-12),
    "in": ("length", 0.0254), "ft": ("length", 0.3048), "yd": ("length", 0.9144),
    "mi": ("length", 1609.344), "Å": ("length", 1e-10),
    # mass
    "kg": ("mass", 1.0), "g": ("mass", 1e-3), "mg": ("mass", 1e-6),
    "ug": ("mass", 1e-9), "µg": ("mass", 1e-9), "μg": ("mass", 1e-9),
    "ng": ("mass", 1e-12), "pg": ("mass", 1e-15), "t": ("mass", 1e3),
    "lb": ("mass", 0.45359237), "oz": ("mass", 0.028349523),
    # time
    "s": ("time", 1.0), "ms": ("time", 1e-3), "us": ("time", 1e-6),
    "µs": ("time", 1e-6), "μs": ("time", 1e-6), "ns": ("time", 1e-9),
    "min": ("time", 60.0), "h": ("time", 3600.0), "hr": ("time", 3600.0),
    "day": ("time", 86400.0), "d": ("time", 86400.0), "yr": ("time", 31557600.0),
    # volume
    "L": ("volume", 1e-3), "l": ("volume", 1e-3), "mL": ("volume", 1e-6),
    "ml": ("volume", 1e-6), "uL": ("volume", 1e-9), "µL": ("volume", 1e-9),
    "μL": ("volume", 1e-9), "dL": ("volume", 1e-4), "m3": ("volume", 1.0),
    # amount of substance
    "mol": ("amount", 1.0), "mmol": ("amount", 1e-3), "umol": ("amount", 1e-6),
    "µmol": ("amount", 1e-6), "μmol": ("amount", 1e-6), "nmol": ("amount", 1e-9),
    # concentration
    "M": ("concentration", 1e3), "mM": ("concentration", 1.0),
    "uM": ("concentration", 1e-3), "µM": ("concentration", 1e-3),
    "μM": ("concentration", 1e-3), "nM": ("concentration", 1e-6),
    "pM": ("concentration", 1e-9),
    # pressure
    "Pa": ("pressure", 1.0), "kPa": ("pressure", 1e3), "MPa": ("pressure", 1e6),
    "GPa": ("pressure", 1e9), "bar": ("pressure", 1e5), "mbar": ("pressure", 100.0),
    "atm": ("pressure", 101325.0), "mmHg": ("pressure", 133.322387415),
    "psi": ("pressure", 6894.757293),
    # energy
    "J": ("energy", 1.0), "kJ": ("energy", 1e3), "MJ": ("energy", 1e6),
    "cal": ("energy", 4.184), "kcal": ("energy", 4184.0),
    "eV": ("energy", 1.602176634e-19), "keV": ("energy", 1.602176634e-16),
    "MeV": ("energy", 1.602176634e-13), "Wh": ("energy", 3600.0),
    "kWh": ("energy", 3.6e6),
    # power
    "W": ("power", 1.0), "kW": ("power", 1e3), "MW": ("power", 1e6),
    "mW": ("power", 1e-3), "uW": ("power", 1e-6), "µW": ("power", 1e-6),
    # frequency
    "Hz": ("frequency", 1.0), "kHz": ("frequency", 1e3), "MHz": ("frequency", 1e6),
    "GHz": ("frequency", 1e9), "THz": ("frequency", 1e12),
    # radioactivity and dose
    "Bq": ("activity", 1.0), "kBq": ("activity", 1e3), "MBq": ("activity", 1e6),
    "GBq": ("activity", 1e9), "Ci": ("activity", 3.7e10),
    "Gy": ("dose", 1.0), "mGy": ("dose", 1e-3), "Sv": ("dose", 1.0),
    "mSv": ("dose", 1e-3), "µSv": ("dose", 1e-6), "rad": ("dose", 1e-2),
    "rem": ("dose", 1e-2),
    # dimensionless
    "%": ("ratio", 0.01), "ppm": ("ratio", 1e-6), "ppb": ("ratio", 1e-9),
}

TEMPERATURE = {"K", "°C", "C", "°F", "F"}

QUANTITY_RE = re.compile(
    r"(?<![\w.])([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)\s*"
    r"([A-Za-zµμÅ°%][A-Za-z0-9µμÅ°%/^·\-\s]*)?"
)


@dataclass
class Quantity:
    value: float | None = None
    unit: str | None = None
    dimension: str | None = None
    si_value: float | None = None
    si_unit: str | None = None
    matched: str | None = None
    note: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


SI_BASE = {
    "length": "m", "mass": "kg", "time": "s", "volume": "m3",
    "amount": "mol", "concentration": "mol/m3", "pressure": "Pa",
    "energy": "J", "power": "W", "frequency": "Hz", "activity": "Bq",
    "dose": "Gy", "ratio": "1", "temperature": "K",
}


def _to_kelvin(value: float, unit: str) -> float:
    if unit in ("K",):
        return value
    if unit in ("°C", "C"):
        return value + 273.15
    if unit in ("°F", "F"):
        return (value - 32) * 5 / 9 + 273.15
    raise ValueError(unit)


def _from_kelvin(value: float, unit: str) -> float:
    if unit == "K":
        return value
    if unit in ("°C", "C"):
        return value - 273.15
    if unit in ("°F", "F"):
        return (value - 273.15) * 9 / 5 + 32
    raise ValueError(unit)


def parse_quantity(text: str) -> Quantity:
    """Parse the first physical quantity in a string.

    "5 mg/kg" -> value 5, unit mg/kg, dimension mass/mass.
    "37 °C"   -> value 37, SI 310.15 K.
    "3.2 × 10^5 Pa" -> value 320000, unit Pa.
    """
    # Collapse scientific notation first, or "10^5 Pa" matches as "5 Pa".
    text = SCI_RE.sub(lambda m: f"{m.group(1)}e{m.group(2) or m.group(3)}", text)

    for m in QUANTITY_RE.finditer(text):
        raw_value, raw_unit = m.group(1), (m.group(2) or "").strip()
        if not raw_unit:
            continue
        unit = raw_unit.replace(" ", "")
        try:
            value = float(raw_value)
        except ValueError:
            continue

        if unit in TEMPERATURE:
            return Quantity(value, unit, "temperature", _to_kelvin(value, unit), "K",
                            m.group(0).strip())

        # Compound units like mg/kg: report the dimension, convert only if simple.
        if "/" in unit:
            num, _, den = unit.partition("/")
            n_dim = UNITS.get(num, (None, None))[0]
            d_dim = UNITS.get(den, (None, None))[0]
            if n_dim and d_dim:
                return Quantity(value, unit, f"{n_dim}/{d_dim}", None, None,
                                m.group(0).strip())
            return Quantity(value, unit, None, None, None, m.group(0).strip(),
                            "compound unit not convertible")

        if unit in UNITS:
            dim, factor = UNITS[unit]
            return Quantity(value, unit, dim, value * factor, SI_BASE.get(dim),
                            m.group(0).strip())

        return Quantity(value, unit, None, None, None, m.group(0).strip(),
                        f"unknown unit {unit!r}")

    return Quantity(note="no quantity found")


def convert(value: float, from_unit: str, to_unit: str) -> dict:
    """Convert between two units of the same dimension."""
    if from_unit in TEMPERATURE and to_unit in TEMPERATURE:
        kelvin = _to_kelvin(value, from_unit)
        return {"value": round(_from_kelvin(kelvin, to_unit), 6), "unit": to_unit,
                "dimension": "temperature"}

    if from_unit not in UNITS:
        return {"error": f"unknown unit {from_unit!r}"}
    if to_unit not in UNITS:
        return {"error": f"unknown unit {to_unit!r}"}

    f_dim, f_factor = UNITS[from_unit]
    t_dim, t_factor = UNITS[to_unit]
    if f_dim != t_dim:
        return {"error": f"cannot convert {f_dim} to {t_dim}"}

    return {"value": round(value * f_factor / t_factor, 12), "unit": to_unit,
            "dimension": f_dim}


# ---------------------------------------------------------------------------
# Scientific notation
# ---------------------------------------------------------------------------

SCI_RE = re.compile(
    r"(?<![\w.])([-+]?\d+(?:\.\d+)?)\s*(?:[×x*]\s*10\s*\^?\s*([-+]?\d+)|[eE]([-+]?\d+))"
)


def parse_scientific(text: str) -> dict:
    """Parse scientific notation in any common form.

    "3.2 × 10^5", "3.2e5", "3.2E+05", "3.2 x 10^5" all give 320000.
    """
    m = SCI_RE.search(text)
    if not m:
        return {"error": "no scientific notation found"}
    mantissa = float(m.group(1))
    exponent = int(m.group(2) or m.group(3))
    return {
        "value": mantissa * (10 ** exponent),
        "mantissa": mantissa,
        "exponent": exponent,
        "matched": m.group(0).strip(),
    }


# ---------------------------------------------------------------------------
# Citations
# ---------------------------------------------------------------------------

CITATION_PATTERNS = [
    ("doi", re.compile(r"\b(10\.\d{4,9}/[-._;()/:A-Za-z0-9]+)\b")),
    ("arxiv", re.compile(r"\barXiv:\s*(\d{4}\.\d{4,5}(?:v\d+)?)\b", re.I)),
    ("pmid", re.compile(r"\bPMID:?\s*(\d{7,8})\b", re.I)),
    ("isbn", re.compile(r"\bISBN(?:-1[03])?:?\s*((?:97[89][-\s]?)?[\d][\d\-\s]{8,16}[\dXx])\b", re.I)),
]


def parse_citation(text: str) -> dict:
    """Extract citation identifiers from a reference string."""
    found: list[dict] = []
    for kind, pattern in CITATION_PATTERNS:
        for m in pattern.finditer(text):
            found.append({"type": kind, "id": m.group(1).strip(), "matched": m.group(0).strip()})
    return {"identifiers": found, "count": len(found)}


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------

P_VALUE_RE = re.compile(r"\bp\s*([<>=≤≥])\s*(0?\.\d+|\d*\.?\d+(?:[eE][-+]?\d+)?)", re.I)
CI_RE = re.compile(r"\b(\d{2}(?:\.\d+)?)\s*%\s*(?:CI|confidence interval)\s*[:=]?\s*[\[(]\s*([-+]?\d+(?:\.\d+)?)\s*[,;]\s*([-+]?\d+(?:\.\d+)?)\s*[\])]", re.I)
N_RE = re.compile(r"\bn\s*=\s*(\d+)", re.I)


def parse_statistic(text: str) -> dict:
    """Extract statistical notation: p-values, confidence intervals, sample size."""
    out: dict = {"p_values": [], "confidence_intervals": [], "sample_sizes": []}

    for m in P_VALUE_RE.finditer(text):
        out["p_values"].append({"operator": m.group(1), "value": float(m.group(2)),
                                "matched": m.group(0).strip()})

    for m in CI_RE.finditer(text):
        out["confidence_intervals"].append({
            "level": float(m.group(1)),
            "lower": float(m.group(2)),
            "upper": float(m.group(3)),
            "matched": m.group(0).strip(),
        })

    for m in N_RE.finditer(text):
        out["sample_sizes"].append(int(m.group(1)))

    out["count"] = sum(len(v) for k, v in out.items() if isinstance(v, list))
    return out


# ---------------------------------------------------------------------------
# Chemical formulas
# ---------------------------------------------------------------------------

ELEMENTS = {
    "H": 1.008, "He": 4.0026, "Li": 6.94, "Be": 9.0122, "B": 10.81, "C": 12.011,
    "N": 14.007, "O": 15.999, "F": 18.998, "Ne": 20.180, "Na": 22.990,
    "Mg": 24.305, "Al": 26.982, "Si": 28.085, "P": 30.974, "S": 32.06,
    "Cl": 35.45, "Ar": 39.948, "K": 39.098, "Ca": 40.078, "Sc": 44.956,
    "Ti": 47.867, "V": 50.942, "Cr": 51.996, "Mn": 54.938, "Fe": 55.845,
    "Co": 58.933, "Ni": 58.693, "Cu": 63.546, "Zn": 65.38, "Ga": 69.723,
    "Ge": 72.630, "As": 74.922, "Se": 78.971, "Br": 79.904, "Kr": 83.798,
    "Rb": 85.468, "Sr": 87.62, "Y": 88.906, "Zr": 91.224, "Nb": 92.906,
    "Mo": 95.95, "Ag": 107.87, "Cd": 112.41, "In": 114.82, "Sn": 118.71,
    "Sb": 121.76, "Te": 127.60, "I": 126.90, "Xe": 131.29, "Cs": 132.91,
    "Ba": 137.33, "La": 138.91, "Ce": 140.12, "Pt": 195.08, "Au": 196.97,
    "Hg": 200.59, "Pb": 207.2, "Bi": 208.98, "U": 238.03,
}

FORMULA_RE = re.compile(r"(?<![\w])((?:[A-Z][a-z]?\d*){2,})(?![\w])")


def parse_chemical(text: str) -> dict:
    """Parse a chemical formula into its composition and molecular weight.

    "C6H12O6" -> C 6, H 12, O 6, 180.16 g/mol.
    """
    for m in FORMULA_RE.finditer(text):
        formula = m.group(1)
        tokens = re.findall(r"([A-Z][a-z]?)(\d*)", formula)
        if not tokens:
            continue
        composition: dict[str, int] = {}
        weight = 0.0
        unknown: list[str] = []
        for sym, count in tokens:
            n = int(count) if count else 1
            if sym not in ELEMENTS:
                unknown.append(sym)
                continue
            composition[sym] = composition.get(sym, 0) + n
            weight += ELEMENTS[sym] * n
        if unknown:
            continue
        return {
            "formula": formula,
            "composition": composition,
            "molecular_weight": round(weight, 3),
            "matched": m.group(0),
        }
    return {"error": "no chemical formula found"}

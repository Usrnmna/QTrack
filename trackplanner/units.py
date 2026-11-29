"""Display and parse lengths. Layout geometry and version 3 exchange always use meters."""
import math
import re
from fractions import Fraction

# International inch and foot are defined exactly as 25.4 mm and 12 inches.
FACTORS = {"mm": .001, "cm": .01, "m": 1., "in": .0254, "ft": .3048}
UNIT_NAMES = {"mm": "Millimeters", "cm": "Centimeters", "m": "Meters",
              "in": "Inches", "ft": "Feet"}
NUMBER = r"(?:\d+\s+\d+/\d+|\d+/\d+|(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)"
LENGTH = re.compile(rf"({NUMBER})\s*(mm|cm|m|in|ft|\"|')?", re.I)
FEET_INCHES = re.compile(rf"({NUMBER})\s*(?:ft|')\s*({NUMBER})\s*(?:in|\")?", re.I)


def _number(token):
    """Decode one unsigned decimal, fraction or mixed number. Reject a zero denominator."""
    if "/" not in token:
        return float(token)
    whole, _, fraction = token.rpartition(" ")
    numerator, denominator = fraction.split("/")
    if int(denominator) == 0:
        raise ValueError("A length fraction requires a nonzero denominator.")
    return int(whole or 0) + int(numerator) / int(denominator)


def parse_length(text, unit):
    """Return meters from a bare display value or a unit-labelled number, including compound feet."""
    token = text.strip().casefold().replace("′", "'").replace("″", '"').replace("−", "-")
    sign = -1 if token.startswith("-") else 1
    if token.startswith(("-", "+")):
        token = token[1:].strip()
    pair = FEET_INCHES.fullmatch(token)
    if pair:
        meters = _number(pair[1])*FACTORS["ft"] + _number(pair[2])*FACTORS["in"]
    else:
        match = LENGTH.fullmatch(token)
        if not match:
            raise ValueError(f"Invalid length {text!r}. Enter a number in {unit} or include its unit.")
        suffix = {"'": "ft", '"': "in"}.get(match[2], match[2]) or unit
        meters = _number(match[1])*FACTORS[suffix]
    if not math.isfinite(meters):
        raise ValueError("Enter a finite length.")
    return sign*meters


def _ruler_mark(ticks):
    """Write a signed count of 1/64-inch ticks as a reduced mixed number."""
    whole, remainder = divmod(abs(ticks), 64)
    sign = "-" if ticks < 0 else ""
    if not remainder:
        return f"{sign}{whole}"
    prefix = f"{whole} " if whole else ""
    return f"{sign}{prefix}{Fraction(remainder, 64)}"


def length_text(meters, unit, precision=7):
    """Format a readout. Rounded inch measurements carry an approximation sign."""
    value = meters / FACTORS[unit]
    if unit == "in" and math.isfinite(value):
        # Halfway values round away from zero, including across a whole-inch boundary.
        whole, remainder = divmod(abs(value) * 64, 1)
        ticks = int(whole) + (remainder >= 0.5)
        exact = abs(abs(value) - ticks / 64) <= math.ulp(value) and (ticks != 0 or value == 0)
        return ("" if exact else "≈") + _ruler_mark(-ticks if value < 0 else ticks)
    return format(value, f".{precision}g") if value else "0"


def editable_length_text(meters, unit, precision=16):
    """Keep editable values parseable at full inch precision, even between ruler marks."""
    if unit != "in":
        return length_text(meters, unit, precision)
    inches = meters / FACTORS["in"]
    ticks = round(inches * 64)
    if (ticks / 64) * FACTORS["in"] == meters:
        return _ruler_mark(ticks)
    if inches * FACTORS["in"] == meters:
        return repr(inches)
    # Some binary meter values have no inch float that converts back to the original.
    return f"{meters!r} m"

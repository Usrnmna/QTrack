"""Display and parse lengths. Layout geometry and version 3 exchange always use meters."""
import math
import re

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


def length_text(meters, unit, precision=7):
    """Format compact display numbers from canonical meters; precision is significant digits."""
    value = meters / FACTORS[unit]
    return format(value, f".{precision}g") if value else "0"

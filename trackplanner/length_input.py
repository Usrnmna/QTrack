"""Qt length input with meter-valued storage and selectable display units."""
from PySide6.QtGui import QValidator
from PySide6.QtWidgets import QDoubleSpinBox
from .units import FACTORS, length_text, parse_length


class AngleInput(QDoubleSpinBox):
    """Keep rotation input precision while omitting insignificant fractional zeros."""
    def textFromValue(self, value):
        """Return compact display text while preserving the underlying numeric value."""
        text = f"{value:.{self.decimals()}f}".rstrip("0").rstrip(".") if self.decimals() else f"{value:.0f}"
        return text if text != "-0" else "0"


class LengthInput(QDoubleSpinBox):
    """Expose canonical meters through value(); users may type metric, decimal or fractional imperial."""
    def __init__(self):
        """Initialize a meter-valued input with explicit commit and millimeter display."""
        self.unit = "mm"
        super().__init__()
        self.setDecimals(12)
        self.setRange(-1e9, 1e9)
        self.setKeyboardTracking(False)
        self.setToolTip("Enter a length in the selected unit, or include units such as 5 cm or 1 ft 6 in.")
        self.set_unit(self.unit)

    def set_unit(self, unit):
        """Redisplay the existing meter value. Each arrow step is one convenient displayed increment."""
        if self.lineEdit().isModified():
            self.interpretText()
        self.unit = unit
        increment = {"mm": 1, "cm": .1, "m": .01, "in": .125, "ft": 1/12}[unit]
        self.setSingleStep(increment * FACTORS[unit])
        self.lineEdit().setText(self.textFromValue(self.value()))

    def textFromValue(self, meters):
        """Return compact display text while preserving the underlying numeric value."""
        return length_text(meters, self.unit, 13)

    def valueFromText(self, text):
        """Convert a complete length to meters. Incomplete or invalid input retains the current value."""
        try:
            return parse_length(text, self.unit)
        except (ValueError, OverflowError):
            return self.value()

    def validate(self, text, pos):
        """Allow partial typed fractions and unit suffixes while committing only finite in-range values."""
        try:
            meters = parse_length(text, self.unit)
            valid = self.minimum() <= meters <= self.maximum()
        except (ValueError, OverflowError):
            valid = False
        state = QValidator.State.Acceptable if valid else QValidator.State.Intermediate
        return state, text, pos

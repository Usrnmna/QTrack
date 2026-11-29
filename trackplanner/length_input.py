"""Qt length input with meter-valued storage and selectable display units."""
from PySide6.QtGui import QValidator
from PySide6.QtWidgets import QDoubleSpinBox
from .units import FACTORS, editable_length_text, parse_length


class AngleInput(QDoubleSpinBox):
    """Keep rotation input precision while omitting insignificant fractional zeros."""
    def textFromValue(self, value):
        """Return compact display text while preserving the underlying numeric value."""
        text = f"{value:.{self.decimals()}f}".rstrip("0").rstrip(".") if self.decimals() else f"{value:.0f}"
        return text if text != "-0" else "0"


class LengthInput(QDoubleSpinBox):
    """Present a length in the display unit while keeping value() in the caller's storage unit."""
    def __init__(self, *, storage_unit="m"):
        """Use meters for geometry. Grid preferences retain their existing native inch values."""
        self.storage_factor = FACTORS[storage_unit]
        self.unit = "mm"
        super().__init__()
        self.setDecimals(12)
        self.setRange(-1e9, 1e9)
        self.setKeyboardTracking(False)
        self.setToolTip("Enter a length in the selected unit, or include units such as 5 cm or 1 ft 6 in.")
        self.set_unit(self.unit)

    def set_unit(self, unit):
        """Redisplay the stored length. Each arrow step is one convenient displayed increment."""
        if self.lineEdit().isModified():
            self.interpretText()
        self.unit = unit
        increment = {"mm": 1, "cm": .1, "m": .01, "in": .125, "ft": 1/12}[unit]
        self.setSingleStep(increment * FACTORS[unit] / self.storage_factor)
        self.lineEdit().setText(self.textFromValue(self.value()))

    def textFromValue(self, value):
        """Return compact display text while preserving the underlying numeric value."""
        return editable_length_text(value * self.storage_factor, self.unit, 13)

    def valueFromText(self, text):
        """Convert a complete length to the storage unit. Incomplete or invalid input retains the current value."""
        try:
            return parse_length(text, self.unit) / self.storage_factor
        except (ValueError, OverflowError):
            return self.value()

    def validate(self, text, pos):
        """Allow partial typed fractions and unit suffixes while committing only finite in-range values."""
        try:
            value = parse_length(text, self.unit) / self.storage_factor
            valid = self.minimum() <= value <= self.maximum()
        except (ValueError, OverflowError):
            valid = False
        state = QValidator.State.Acceptable if valid else QValidator.State.Intermediate
        return state, text, pos

"""Small offline Qt action glyphs. Track silhouettes come from the actual catalog rail geometry."""

from functools import partial

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QIcon, QIconEngine, QPainter, QPalette, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QStyle


STANDARD = {
    "open": "SP_DirOpenIcon",
    "save": "SP_DialogSaveButton",
    "library": "SP_DirIcon",
    "undo": "SP_ArrowBack",
    "redo": "SP_ArrowForward",
    "clear": "SP_DialogResetButton",
    "apply": "SP_DialogApplyButton",
    "remove": "SP_TrashIcon",
}


class PaletteIcon(QIconEngine):
    """Share a palette-aware icon across item views without rebuilding rows or changing focus."""

    def __init__(self, render):
        super().__init__()
        self.render = render
        self.palette_key = None
        self.icon = None

    def clone(self):
        return PaletteIcon(self.render)

    def current(self):
        """Render once per effective palette, including after a live desktop change."""
        key = QApplication.palette().cacheKey()
        if self.palette_key != key:
            self.icon = self.render()
            self.palette_key = key
        return self.icon

    def paint(self, painter, rect, mode, state):
        self.current().paint(painter, rect, Qt.AlignmentFlag.AlignCenter, mode, state)

    def scaledPixmap(self, size, mode, state, scale):
        return self.current().pixmap(size, scale, mode, state)

    def pixmap(self, size, mode, state):
        return self.current().pixmap(size, mode, state)


def action_icon(name):
    return QIcon(PaletteIcon(partial(_action_icon, name)))


def _action_icon(name):
    """Return a native style icon or draw a symbolic 24-pixel action at high DPI in palette ink."""
    if name in STANDARD:
        return QApplication.style().standardIcon(getattr(QStyle.StandardPixmap, STANDARD[name]))
    image = QPixmap(72, 72)
    image.setDevicePixelRatio(3)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QApplication.palette().color(QPalette.ColorRole.WindowText), 1.8)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)

    def line(x, y, u, v):
        painter.drawLine(QPointF(x, y), QPointF(u, v))

    if name == "grid":
        for x in (3, 13):
            for y in (3, 13):
                painter.drawRoundedRect(QRectF(x, y, 7, 7), 1, 1)
    elif name == "list":
        for y in (5, 12, 19):
            line(4, y, 5, y)
            line(9, y, 21, y)
    elif name in ("zoom-in", "zoom-out"):
        painter.drawEllipse(QRectF(3, 3, 13, 13))
        line(15, 15, 21, 21)
        line(6, 9.5, 13, 9.5)
        if name == "zoom-in":
            line(9.5, 6, 9.5, 13)
    elif name == "fit":
        for x, d in ((3, 1), (21, -1)):
            for y, e in ((3, 1), (21, -1)):
                line(x, y, x + 5 * d, y)
                line(x, y, x, y + 5 * e)
    elif name == "place":
        painter.drawEllipse(QRectF(6, 6, 12, 12))
        line(12, 2, 12, 8)
        line(12, 16, 12, 22)
        line(2, 12, 8, 12)
        line(16, 12, 22, 12)
    elif name == "join":
        painter.translate(12, 12)
        painter.rotate(-35)
        for x in (-10, 0):
            painter.drawRoundedRect(QRectF(x, -3, 10, 6), 3, 3)
        line(-3, 0, 3, 0)
    elif name == "elevation":
        line(3, 19, 21, 19)
        line(3, 16, 9, 14)
        line(9, 14, 15, 6)
        line(15, 6, 21, 6)
        line(17, 10, 17, 15)
    elif name == "structure":
        line(2, 11, 22, 11)
        for x in (5, 19):
            line(x, 11, x, 20)
        line(3, 8, 9, 4)
        line(9, 4, 15, 8)
        line(15, 8, 21, 4)
    elif name == "add":
        line(4, 12, 20, 12)
        line(12, 4, 12, 20)
    elif name == "edit":
        line(4, 16, 16, 4)
        line(8, 20, 20, 8)
        line(16, 4, 20, 8)
        line(4, 16, 3, 21)
        line(3, 21, 8, 20)
    elif name == "import":
        line(12, 2, 12, 14)
        line(7, 9, 12, 14)
        line(12, 14, 17, 9)
        line(3, 15, 3, 20)
        line(3, 20, 21, 20)
        line(21, 20, 21, 15)
    else:
        painter.end()
        raise ValueError(f"Unknown workshop icon {name!r}")
    painter.end()
    return QIcon(image)

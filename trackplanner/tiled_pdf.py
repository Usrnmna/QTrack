"""Full-size A4 templates drawn from model geometry in physical page coordinates."""
from dataclasses import dataclass
from math import ceil
from pathlib import Path

from PySide6.QtCore import QIODevice, QMarginsF, QPointF, QRectF, QSaveFile, Qt
from PySide6.QtGui import QColor, QFont, QPageLayout, QPageSize, QPainter, QPdfWriter, QPen, QPolygonF
from PySide6.QtWidgets import QApplication, QFileDialog, QProgressDialog

from .library import LibraryFailure

# Millimetres on an upright A4 sheet. Four millimetres of repeated geometry on
# either side of each crosshair leave an 8 mm overlap between neighbouring tiles.
TILE_WIDTH = 180
TILE_HEIGHT = 260
LEFT = 15
TOP = 17
OVERLAP = 4
PADDING = 5
DPI = 254  # Ten writer units per millimetre; independent of the screen's DPI.


@dataclass(frozen=True)
class _Contour:
    polygon: QPolygonF
    bounds: QRectF
    kind: str


def _paper_geometry(plan):
    """Build reusable millimetre contours and the row/column counts covering their extents."""
    contours = []

    def add(vertices, kind):
        polygon = QPolygonF([QPointF(1000 * x, -1000 * y) for x, y in vertices])
        if not polygon.isEmpty():
            contours.append(_Contour(polygon, polygon.boundingRect(), kind))

    add(plan.boundary, "board")
    for opening in plan.openings:
        add(opening, "opening")
    for part in plan.parts:
        for bed in part.beds:
            add(bed, "bed")
        for rail in part.rails:
            add(rail, "rail")

    x1 = min(shape.bounds.left() for shape in contours) - PADDING
    y1 = min(shape.bounds.top() for shape in contours) - PADDING
    x2 = max(shape.bounds.right() for shape in contours) + PADDING
    y2 = max(shape.bounds.bottom() for shape in contours) + PADDING
    return contours, x1, y1, ceil((x2 - x1) / TILE_WIDTH), ceil((y2 - y1) / TILE_HEIGHT)


def _draw_tile(painter, contours, x, y, row, col, rows, cols):
    """Clip a vector drawing to the sheet overlap and print marks in millimetres."""
    painter.save()
    painter.scale(DPI / 25.4, DPI / 25.4)
    painter.save()
    clip = QRectF(LEFT - OVERLAP, TOP - OVERLAP,
                  TILE_WIDTH + 2 * OVERLAP, TILE_HEIGHT + 2 * OVERLAP)
    painter.setClipRect(clip)
    visible = clip.translated(x - LEFT, y - TOP)
    # A rail can have a zero-height/zero-width bounding box. Include its stroke.
    pens = {"board": QPen(QColor("#1e2426"), .4), "opening": QPen(QColor("#783e21"), .35),
            "rail": QPen(QColor("#20292d"), .30), "bed": QPen(QColor("#728087"), .17)}
    for shape in contours:
        if not visible.intersects(shape.bounds.adjusted(-.25, -.25, .25, .25)):
            continue
        painter.setPen(pens[shape.kind])
        painter.setBrush(Qt.BrushStyle.NoBrush)
        # Keep PDF coordinates local even for a board drawn far from the model origin.
        on_page = shape.polygon.translated(LEFT - x, TOP - y)
        if shape.kind == "rail":
            painter.drawPolyline(on_page)
        else:
            painter.drawPolygon(on_page)
    painter.restore()

    painter.setPen(QPen(QColor("#444444"), .2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
    for cx in (LEFT, LEFT + TILE_WIDTH):
        for cy in (TOP, TOP + TILE_HEIGHT):
            painter.drawLine(QPointF(cx - 3, cy), QPointF(cx + 3, cy))
            painter.drawLine(QPointF(cx, cy - 3), QPointF(cx, cy + 3))
    # Measure between tick centres. The same reference appears on every sheet.
    painter.drawLine(QPointF(15, 287), QPointF(115, 287))
    for at in (15, 115):
        painter.drawLine(QPointF(at, 285), QPointF(at, 289))
    painter.restore()

    # Pixel-size type uses the PDF writer's resolution, including on high-DPI screens.
    font = QFont("Sans Serif")
    font.setPixelSize(29)
    painter.setPen(QColor("#20292d"))
    painter.setFont(font)
    painter.drawText(QPointF(150, 102), f"Tile {row * cols + col + 1} of {rows * cols}")
    painter.drawText(QPointF(780, 102), f"Row {row + 1} of {rows}    Column {col + 1} of {cols}")
    painter.drawText(QPointF(1530, 102), "Align matching crosses")
    painter.drawText(QPointF(1200, 2880), "100 mm  |  Print at 100%")


def _render_pdf(plan, destination, cancel):
    """Finish the vector writer before its caller commits the QSaveFile."""
    contours, left, top, cols, rows = _paper_geometry(plan)
    total = cols * rows
    writer = QPdfWriter(destination)
    writer.setTitle("QTrack full-size track template")
    writer.setCreator("QTrack")
    writer.setResolution(DPI)
    layout = QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Portrait,
                         QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Millimeter)
    if not writer.setPageLayout(layout):
        raise OSError("Could not configure A4 paper.")
    painter = QPainter()
    if not painter.begin(writer):
        raise OSError("Could not start the PDF writer.")
    try:
        for row in range(rows):
            for col in range(cols):
                index = row * cols + col
                if cancel and cancel(index, total):
                    return 0
                if index and not writer.newPage():
                    raise OSError("Could not add an A4 sheet.")
                _draw_tile(painter, contours, left + col * TILE_WIDTH, top + row * TILE_HEIGHT,
                           row, col, rows, cols)
    finally:
        finished = painter.end()
    if not finished:
        raise OSError("Could not finish the PDF.")
    if cancel and cancel(total, total):
        return 0
    return total


def write_tiled_pdf(plan, path, *, cancel=None):
    """Replace a destination after all pages succeed. Return the page count, or zero on cancel.

    The optional callback receives completed and total sheets and can stop before commit.
    Only the immutable board, openings, trackbeds and rails contribute to the template.
    """
    destination = QSaveFile(str(path))
    if not destination.open(QIODevice.OpenModeFlag.WriteOnly):
        raise OSError(destination.errorString())
    try:
        pages = _render_pdf(plan, destination, cancel)
        if pages and not destination.commit():
            raise OSError(destination.errorString())
        return pages
    finally:
        if destination.isOpen():
            destination.cancelWriting()


def choose_tiled_pdf(window):
    """Open the local Save As dialog for the current layout and guard existing source paths."""
    plan = window.canvas.plan
    if plan is None:
        return
    picker = QFileDialog(window, "Export full-size tiled PDF")
    picker.setObjectName("tiledPdfDestination")
    picker.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    picker.setOption(QFileDialog.Option.DontUseNativeDialog)
    picker.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
    picker.setDefaultSuffix("pdf")
    picker.setNameFilter("PDF templates (*.pdf)")
    picker.setSupportedSchemes(["file"])
    picker.selectFile(f"{Path(window.plan_name).stem or 'plan'}-template.pdf")

    def export(filename):
        path = Path(filename)
        progress = QProgressDialog("Preparing A4 sheets…", "Cancel", 0, 100, window)
        progress.setWindowTitle("Export full-size tiled PDF")
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        progress.setAutoClose(False)
        progress.setAutoReset(False)

        def cancelled(completed, total):
            progress.setLabelText(f"Writing full-size A4 template · {completed} of {total} sheets")
            progress.setValue(completed * 100 // total)
            QApplication.processEvents()
            return progress.wasCanceled()

        try:
            if path.resolve() in window.seen_sources:
                raise OSError("Choose another destination to preserve the original source.")
            window.library.protect_destination(path)
            count = write_tiled_pdf(plan, path, cancel=cancelled)
            message = f"Wrote {path.name} · {count} A4 sheets" if count else "PDF export canceled."
        except (OSError, LibraryFailure) as exc:
            message = f"Cannot export — {exc}"
        finally:
            progress.close()
            progress.deleteLater()
        window.statusBar().showMessage(message)

    picker.fileSelected.connect(export)
    picker.open()

"""Qt controls and painting for connector labels, route pins and local tracing images."""
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QImage, QImageReader, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QListWidget, QPushButton, QVBoxLayout, QWidget,
)

from .appearance import drawing_colors
from . import annotations
from .length_input import AngleInput, LengthInput


class AnnotationDialog(QDialog):
    """Add a connector-relative label or remove an existing label or route pin."""
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.setWindowTitle("Track labels and pins")
        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)
        self.anchor = QComboBox()
        for part in window.editor.plan.parts:
            for index in range(len(part.connectors)):
                self.anchor.addItem(f"{part.id} · {part.definition_id} · Connector {index}", (part.id, index))
        current = (window.canvas.selected, window.canvas.selected_connector or 0)
        selected = next((i for i in range(self.anchor.count()) if self.anchor.itemData(i) == current), -1)
        if selected >= 0:
            self.anchor.setCurrentIndex(selected)
        form.addRow("Anchor", self.anchor)
        self.text = QLineEdit()
        self.text.setMaxLength(120)
        form.addRow("Label", self.text)
        self.add = QPushButton("Add label")
        self.add.clicked.connect(self.add_label)
        self.text.textChanged.connect(self.update_buttons)
        layout.addWidget(self.add)
        self.records = QListWidget()
        self.records.setAccessibleName("Placed labels and pinned measurements")
        layout.addWidget(self.records)
        self.remove = QPushButton("Remove selected")
        self.records.currentRowChanged.connect(self.update_buttons)
        self.remove.clicked.connect(self.remove_selected)
        layout.addWidget(self.remove)
        hint = QLabel("Use View → Measure track… to pin a distance.")
        layout.addWidget(hint)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.accept)
        layout.addWidget(buttons)
        self.refresh()

    def update_buttons(self, *_):
        self.add.setEnabled(self.anchor.count() > 0 and bool(self.text.text().strip()))
        self.remove.setEnabled(self.records.currentRow() >= 0)

    def refresh(self):
        """List saved connector identities and the selected branch alongside each current reading."""
        self.records.clear()
        plan = self.window.editor.plan
        for label in plan.labels:
            self.records.addItem(f"{label.text} · {label.anchor[0]}[{label.anchor[1]}]")
        marks = annotations.markings(plan, self.window.canvas.unit)
        for pin, mark in zip(plan.pins, marks[len(plan.labels):], strict=True):
            legs = ", ".join(f"{key}[{a} → {b}]" for key, a, b in pin.legs)
            self.records.addItem(f"{mark.text} · {legs}")
        self.update_buttons()

    def add_label(self):
        """Attach the text to the chosen indexed connector in a single edit."""
        ed = self.window.editor
        label = annotations.Label(tuple(self.anchor.currentData()), self.text.text().strip())
        self.window.command(ed.set_annotations, (*ed.plan.labels, label), ed.plan.pins)
        self.text.clear()
        self.refresh()

    def remove_selected(self):
        """Remove precisely the visible row and keep all other anchors and pins."""
        ed = self.window.editor
        labels, pins = list(ed.plan.labels), list(ed.plan.pins)
        row = self.records.currentRow()
        if row < len(labels):
            del labels[row]
        else:
            del pins[row - len(labels)]
        self.window.command(ed.set_annotations, labels, pins)
        self.refresh()


class TracePreview(QWidget):
    """Fit the local raster and collect two calibration points in original image pixels."""
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.setMinimumSize(360, 160)
        self.image, self.points = QImage(), []
        self.setAccessibleName("Tracing calibration points")

    def image_rect(self):
        """Return the letterboxed image extent in widget pixels."""
        frame = QRectF(self.rect()).adjusted(5, 5, -5, -5)
        scale = min(frame.width() / self.image.width(), frame.height() / self.image.height())
        rect = QRectF(0, 0, self.image.width() * scale, self.image.height() * scale)
        rect.moveCenter(frame.center())
        return rect

    def image_to_view(self, point):
        rect = self.image_rect()
        return rect.topLeft() + point * (rect.width() / self.image.width())

    def mousePressEvent(self, event):
        """A third click starts a new calibration pair without committing a project edit."""
        if self.image.isNull() or event.button() != Qt.MouseButton.LeftButton:
            return
        rect = self.image_rect()
        if rect.contains(event.position()):
            pt = (event.position() - rect.topLeft()) * (self.image.width() / rect.width())
            if len(self.points) == 2:
                self.points.clear()
            self.points.append((round(pt.x(), 2), round(pt.y(), 2)))
            self.changed.emit()
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        colors = drawing_colors(self.palette())
        painter.fillRect(self.rect(), QColor(colors.chart))
        painter.setPen(QColor(colors.caption))
        if self.image.isNull():
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Choose a local PNG or JPEG image")
            return
        painter.drawImage(self.image_rect(), self.image)
        pixels = [self.image_to_view(QPointF(*point)) for point in self.points]
        painter.setPen(QPen(QColor("#b63e00"), 2))
        if len(pixels) == 2:
            painter.drawLine(*pixels)
        for index, pt in enumerate(pixels):
            painter.setBrush(QColor("white"))
            painter.drawEllipse(pt, 4, 4)
            painter.drawText(pt + QPointF(6, -5), "AB"[index])


def load_image(path):
    """Read one bounded PNG/JPEG snapshot and normalize it to portable RGBA PNG bytes."""
    with path.open("rb") as stream:
        raw = stream.read(annotations.MAX_IMAGE_BYTES + 1)
    if len(raw) > annotations.MAX_IMAGE_BYTES:
        raise ValueError("Choose an image no larger than 4 MiB.")
    source = QBuffer()
    source.setData(raw)
    source.open(QIODevice.OpenModeFlag.ReadOnly)
    reader = QImageReader(source)
    size = reader.size()
    if (bytes(reader.format()) not in (b"png", b"jpeg") or not size.isValid()
            or not 0 < size.width() * size.height() <= annotations.MAX_PIXELS):
        raise ValueError("Choose a PNG or JPEG with at most four million pixels.")
    image = reader.read().convertToFormat(QImage.Format.Format_RGBA8888)
    if image.isNull():
        raise ValueError("Cannot decode the selected image.")
    # Strip source metadata and orientation hints; the canvas uses these exact preview pixels.
    clean = QImage(image.constBits(), image.width(), image.height(), image.bytesPerLine(), image.format()).copy()
    data = QByteArray()
    output = QBuffer(data)
    output.open(QIODevice.OpenModeFlag.WriteOnly)
    if not clean.save(output, "PNG") or data.size() > annotations.MAX_IMAGE_BYTES:
        raise ValueError("Embedded PNG exceeds the 4 MiB tracing limit.")
    return clean, bytes(data)


class TracingDialog(QDialog):
    """Calibrate two image points and align the raster's upper-left corner in board coordinates."""
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.setWindowTitle("Trace reference image")
        self.resize(520, 530)
        self.name, self.png = "", b""
        layout = QVBoxLayout(self)
        bar = QHBoxLayout()
        self.browse = QPushButton("Choose image…")
        self.browse.clicked.connect(self.choose)
        bar.addWidget(self.browse)
        self.filename = QLabel()
        bar.addWidget(self.filename, 1)
        layout.addLayout(bar)
        self.preview = TracePreview()
        layout.addWidget(self.preview, 1)
        self.status = QLabel("Click the two ends of a known distance in the image.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        form = QFormLayout()
        layout.addLayout(form)
        self.distance, self.x, self.y = LengthInput(), LengthInput(), LengthInput()
        unit = window.canvas.unit
        for caption, field in (("Known distance", self.distance), ("Top-left board X", self.x),
                               ("Top-left board Y", self.y)):
            field.set_unit(unit)
            form.addRow(f"{caption} ({unit})", field)
        self.distance.setMinimum(0)
        self.angle = AngleInput()
        self.angle.setRange(-360, 360)
        self.angle.setDecimals(6)
        form.addRow("Counterclockwise rotation (°)", self.angle)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.apply = buttons.addButton("Apply tracing", QDialogButtonBox.ButtonRole.AcceptRole)
        self.remove = buttons.addButton("Remove tracing", QDialogButtonBox.ButtonRole.DestructiveRole)
        self.remove.clicked.connect(self.remove_tracing)
        self.apply.clicked.connect(self.commit)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        trace = window.editor.plan.tracing
        if trace:
            self.name, self.png = trace.name, trace.png
            self.preview.image, self.preview.points = QImage.fromData(trace.png), [trace.first, trace.second]
            self.distance.setValue(trace.distance)
            self.x.setValue(trace.origin[0])
            self.y.setValue(trace.origin[1])
            self.angle.setValue(trace.degrees)
            self.filename.setText(trace.name)
        else:
            boundary = window.editor.plan.boundary
            self.x.setValue(min(x for x, _ in boundary))
            self.y.setValue(max(y for _, y in boundary))
        self.remove.setEnabled(trace is not None)
        self.preview.changed.connect(self.sync)
        self.distance.valueChanged.connect(self.sync)
        self.sync()

    def sync(self):
        """Expose the source pixel coordinates and enable Apply after both calibration inputs exist."""
        points = self.preview.points
        self.status.setText("Click the two ends of a known distance in the image." if not points else
                            "  ·  ".join(f"{'AB'[i]} ({x:g}, {y:g}) px" for i, (x, y) in enumerate(points)))
        self.apply.setEnabled(len(points) == 2 and points[0] != points[1] and self.distance.value() > 0)

    def choose(self):
        picker = QFileDialog(self, "Choose a tracing image")
        picker.setOption(QFileDialog.Option.DontUseNativeDialog)
        picker.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        picker.setSupportedSchemes(["file"])
        picker.setFileMode(QFileDialog.FileMode.ExistingFile)
        picker.setNameFilter("Tracing images (*.png *.jpg *.jpeg *.PNG *.JPG *.JPEG)")
        picker.fileSelected.connect(self.load)
        picker.open()

    def load(self, filename):
        """Replace the draft only after decoding the bounded file. New images need calibration."""
        path = Path(filename)
        try:
            image, png = load_image(path)
        except (ValueError, OSError) as exc:
            self.status.setText(str(exc))
            return
        self.preview.image, self.png, self.name = image, png, path.name
        self.preview.points = []
        self.filename.setText(path.name)
        self.preview.update()
        self.sync()

    def commit(self):
        """Commit image, scale and placement together once the full draft validates."""
        try:
            image = annotations.Tracing(self.name, self.png, (self.x.value(), self.y.value()),
                                        self.angle.value(), *self.preview.points, self.distance.value())
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        self.window.command(self.window.editor.set_tracing, image)
        self.accept()

    def remove_tracing(self):
        self.window.command(self.window.editor.set_tracing, None)
        self.accept()


def draw_tracing(canvas, painter):
    """Composite the embedded raster beneath the board and rails, in board coordinates."""
    trace = canvas.plan.tracing
    if trace is None:
        canvas.trace_pixels = None
        return
    if canvas.trace_pixels is None or canvas.trace_pixels[0] is not trace.png:
        canvas.trace_pixels = (trace.png, QImage.fromData(trace.png, "PNG"))
    painter.save()
    painter.translate(*trace.origin)
    painter.rotate(trace.degrees)
    painter.scale(trace.meters_per_pixel, -trace.meters_per_pixel)
    painter.setOpacity(.55)
    painter.drawImage(QPointF(), canvas.trace_pixels[1])
    painter.restore()


def draw_markings(canvas, painter, transform):
    """Draw connector leaders and route or chord dimensions using fixed-size text at every zoom."""
    reserved = []
    palette = {"label": canvas.colors.caption, "direct": canvas.colors.opening, "along": canvas.colors.grade}
    for mark in annotations.markings(canvas.plan, canvas.unit):
        points = [transform.map(QPointF(*pt)) for pt in mark.points]
        color = QColor(palette[mark.kind])
        pen = QPen(color, 2)
        if mark.kind == "direct":
            pen.setStyle(Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        if len(points) > 1:
            painter.drawPolyline(QPolygonF(points))
        anchor = transform.map(QPointF(*mark.anchor))
        painter.drawEllipse(points[0], 3, 3)
        painter.drawEllipse(points[-1], 3, 3)
        bounds = painter.fontMetrics().boundingRect(mark.text).adjusted(-5, -2, 5, 2)
        step = bounds.height() + 3
        offset = step if mark.kind == "direct" else -step
        bounds.moveCenter((anchor + QPointF(0, offset)).toPoint())
        bounds.moveLeft(max(1, min(bounds.left(), canvas.width() - bounds.width() - 1)))
        while any(bounds.intersects(other) for other in reserved):
            bounds.translate(0, offset)
        reserved.append(bounds)
        painter.drawLine(anchor, QPointF(bounds.center()))
        painter.fillRect(bounds, QColor(canvas.colors.background))
        painter.drawText(bounds, Qt.AlignmentFlag.AlignCenter, mark.text)

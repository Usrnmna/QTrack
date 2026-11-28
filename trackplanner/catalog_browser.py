"""Scale-first Qt catalog browser and offline symbols drawn from the actual sectional rails."""
from PySide6.QtCore import QPointF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (
    QAbstractItemView, QListView, QListWidget, QListWidgetItem, QStackedWidget, QComboBox, QGridLayout, QTabBar, QToolButton, QSizePolicy, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton,
    QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from .gui_icons import action_icon
from .units import length_text

ROLE = Qt.ItemDataRole.UserRole
SEARCH_TERMS = {"Turnouts": "switch switched curve junction points diverging",
                "Crossings": "diamond crossover", "Curves": "curved bend",
                "Accessory tracks": "accessories"}
CATEGORIES = ("Straights", "Curves", "Turnouts", "Crossings", "Accessory tracks")


TYPE_LABELS = {"Straights": "Straight", "Curves": "Curve", "Turnouts": "Switch / junction",
               "Curved turnouts": "Curved switch", "Crossings": "Crossing", "Accessory tracks": "Accessory"}


def browse_type(track):
    """Group both-curve diverging routes separately from turnouts with a straight through road."""
    if track.shape in ("two_radius_turnout", "curved_turnout"):
        return "Curved turnouts"
    return track.category


def track_icon(track):
    """Draw a high-DPI, aspect-correct plan symbol using the same beds and rails as the canvas."""
    size = QSize(176, 100)
    pixmap = QPixmap(size * 2)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    # Turn a curve's near-vertical local chord across the thumbnail for a larger readable arc.
    sideways = track.category == "Curves" or track.family == "Curved points"
    def oriented(point):
        """Orient local meter coordinates to give the track a readable thumbnail aspect."""
        x, y = point
        return (y, x) if sideways else (x, -y)

    points = [oriented(pt) for bed in track.beds for pt in bed]
    xs, ys = zip(*points)
    width, height = max(xs)-min(xs), max(ys)-min(ys)
    scale = min((size.width()-10)/width, (size.height()-10)/height)
    def polygon(line):
        """Center and scale the transformed route into the icon’s logical pixel rectangle."""
        return QPolygonF([QPointF((x-min(xs)-width/2)*scale + size.width()/2,
                                  (y-min(ys)-height/2)*scale + size.height()/2)
                          for x, y in map(oriented, line)])

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor("#467369"), 1.4))
    painter.setBrush(QColor("#c8ded6"))
    for bed in track.beds:
        painter.drawPolygon(polygon(bed))
    painter.setPen(QPen(QColor("#203e38"), 2.4))
    for rail in track.rails:
        painter.drawPolyline(polygon(rail))
    painter.end()
    return QIcon(pixmap)


class CatalogBrowser(QWidget):
    """Browse by scale, category and product family; a selected layout node narrows the same list."""
    filters_changed = Signal()
    clear_context = Signal()
    use_track = Signal(str)
    attach_track = Signal(str, int)

    def __init__(self, definitions):
        """Index the loaded definitions by stable ID and wire filters, preview and placement controls."""
        super().__init__()
        self.definitions = definitions
        self.unit = "mm"
        self.icons = {key: track_icon(d) for key, d in definitions.items()}
        self.system = None
        self.available = True
        self.editable = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 12)
        title = QLabel("Track catalog")
        font = title.font()
        font.setPointSizeF(font.pointSizeF() + 5)
        font.setWeight(QFont.Weight.DemiBold)
        title.setFont(font)
        layout.addWidget(title)
        filters = QHBoxLayout()
        layout.addLayout(filters)
        self.scale = QComboBox()
        self.scale.addItems(sorted({d.system.scale for d in definitions.values()}))
        self.scale.setCurrentText("N")
        self.circuit = QComboBox()
        self.series = QComboBox()
        for text, box in (("Scale", self.scale), ("Circuit", self.circuit), ("Track system", self.series)):
            label = QLabel(text)
            label.setBuddy(box)
            box.setAccessibleName(text)
            filters.addWidget(label)
            filters.addWidget(box)
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText("Search type, size or part number")
        self.search.setAccessibleName("Search catalog")
        filters.addWidget(self.search, 1)
        context = QHBoxLayout()
        layout.addLayout(context)
        self.context = QLabel()
        self.context.setWordWrap(True)
        context.addWidget(self.context, 1)
        self.clear = QPushButton("Clear track selection")
        self.clear.clicked.connect(self.clear_context)
        context.addWidget(self.clear)
        self.tabs = QTabBar()
        self.tabs.setAccessibleName("Catalog view")
        self.tabs.setExpanding(False)
        self.tabs.addTab(action_icon("list"), "Catalog list")
        self.tabs.addTab(action_icon("grid"), "Type grid")
        layout.addWidget(self.tabs)
        self.type_grid = QWidget()
        self.type_layout = QGridLayout(self.type_grid)
        self.type_layout.setContentsMargins(0, 0, 0, 0)
        self.type_buttons = {}
        self.active_type = None
        for category, label in TYPE_LABELS.items():
            tile = QToolButton()
            tile.setText(label)
            tile.setAccessibleName(label)
            tile.setCheckable(True)
            tile.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            tile.setIconSize(QSize(72,40))
            tile.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
            tile.clicked.connect(lambda checked, kind=category: self._choose_type(kind if checked else None))
            self.type_buttons[category] = tile
            self.type_layout.addWidget(tile)
        layout.addWidget(self.type_grid)
        self.tree = QTreeWidget()
        self.tree.setAccessibleName("Available track")
        self.tree.setHeaderLabels(["Track", "Dimensions", "Product number"])
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tree.header().setStretchLastSection(False)
        for col in (1, 2):
            self.tree.header().setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.setIconSize(QSize(80, 40))
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tree.setAlternatingRowColors(True)
        self.tree.setIndentation(14)
        self.gallery = QListWidget()
        self.gallery.setAccessibleName("Track thumbnails")
        self.gallery.setViewMode(QListView.ViewMode.IconMode)
        self.gallery.setMovement(QListView.Movement.Static)
        self.gallery.setResizeMode(QListView.ResizeMode.Adjust)
        self.gallery.setUniformItemSizes(True)
        self.gallery.setWordWrap(True)
        self.gallery.setIconSize(QSize(105,53))
        self.gallery.setGridSize(QSize(164,99))
        self.results = QStackedWidget()
        self.results.addWidget(self.tree)
        self.results.addWidget(self.gallery)
        layout.addWidget(self.results, 1)
        self.items_by_key = {}
        self.gallery.currentItemChanged.connect(self._gallery_pick)
        info = QHBoxLayout()
        layout.addLayout(info)
        self.preview = QLabel()
        info.addWidget(self.preview)
        self.details = QLabel()
        self.details.setWordWrap(True)
        info.addWidget(self.details, 1)
        row = QHBoxLayout()
        layout.addLayout(row)
        self.place = QPushButton("Place on canvas…")
        self.place.clicked.connect(lambda: self.use_track.emit(self.selected_key()))
        self.end_label = QLabel("New track connector")
        self.end = QComboBox()
        self.end.setAccessibleName("New track connector")
        self.attach = QPushButton("Attach to selected connector")
        self.attach.clicked.connect(lambda: self.attach_track.emit(self.selected_key(), self.end.currentIndex()))
        for widget in (self.place, self.end_label, self.end, self.attach):
            row.addWidget(widget)
        row.addStretch()
        self.tabs.currentChanged.connect(self._view_changed)
        self.clear.setIcon(action_icon("clear"))
        self.place.setIcon(action_icon("place"))
        self.attach.setIcon(action_icon("join"))
        self.scale.currentTextChanged.connect(self._scale_changed)
        self.circuit.currentIndexChanged.connect(self._change_circuit)
        self.series.currentIndexChanged.connect(self._filter_changed)
        self.search.textChanged.connect(self._populate)
        self.tree.currentItemChanged.connect(self._details)
        self.set_context(None, "", True, False)

    def _view_changed(self, index):
        """Switch discovery modes without replacing the project or selected connector."""
        self.results.setCurrentIndex(index)
        self._filter_changed()

    def _choose_type(self, category):
        """Apply a tile, or clear it on a second click, to the shared placement choices."""
        self.active_type = category
        self._filter_changed()

    def _filter_changed(self, *unused):
        """Synchronize the result tree and quick placement after a category or series change."""
        self._populate()
        self.filters_changed.emit()

    def _tiles(self):
        """Draw one representative of each available shape using actual compatible rails."""
        self.type_grid.setVisible(self.tabs.currentIndex() == 1)
        options = {}
        for key, track in self.candidates(by_type=False):
            if self.series.currentIndex()>0 and track.system.series != self.series.currentText():
                continue
            kind = browse_type(track)
            options.setdefault(kind, []).append(key)
        if self.active_type not in options:
            self.active_type = None
        position = 0
        for category,tile in self.type_buttons.items():
            keys = options.get(category, [])
            tile.setVisible(bool(keys))
            tile.setChecked(category == self.active_type)
            if keys:
                # Prefer a long-sweep curve so the tile is legible even in small icon sizes.
                representative = max(keys, key=lambda k: abs(self.definitions[k].headings[0]-270)
                                     if category=="Curves" else 0)
                tile.setIcon(self.icons[representative])
                tile.setToolTip(f"{TYPE_LABELS[category]} · {len(keys)} available. Click again to show all types.")
                self.type_layout.addWidget(tile, position//3, position%3)
                position += 1

    def set_unit(self, unit):
        """Redisplay search results and preview dimensions in the chosen unit."""
        self.unit = unit
        self._populate()

    def _scale_changed(self, scale):
        """Repick a valid circuit when the scale selector changes."""
        self._circuits()

    def _circuits(self):
        """Choose exactly one rail-count/power pair before listing any families or quick picks."""
        old = self.system.electrical_group if self.system else self.circuit.currentText()
        groups = {d.system.electrical_group for d in self.definitions.values()
                  if d.system.scale == self.scale.currentText()}
        self.circuit.blockSignals(True)
        self.circuit.clear()
        self.circuit.addItems(sorted(groups))
        self.circuit.setCurrentIndex(max(0, self.circuit.findText(old)))
        self.circuit.setEnabled(self.system is None and len(groups) > 1)
        self.circuit.blockSignals(False)
        self._change_circuit()

    def _change_circuit(self):
        """Refresh the catalog tree before notifying the quick-placement dock."""
        self._systems()
        self.filters_changed.emit()

    def set_context(self, system, description, available, editable):
        """Constrain browsing to a part's system and free connector, or restore standalone browsing."""
        self.system, self.available, self.editable = system, available, editable
        if system:
            self.scale.setCurrentText(system.scale)
        self.scale.setEnabled(system is None)
        self.context.setText(description)
        self.context.setVisible(bool(description))
        self.clear.setVisible(system is not None)
        self._circuits()

    def candidates(self, *, by_type=True):
        """Yield compatible options independently of the product/search filters for quick placement."""
        if self.available:
            for key, d in self.definitions.items():
                if (d.system.scale == self.scale.currentText() and
                        d.system.electrical_group == self.circuit.currentText() and
                        (self.system is None or self.system.compatible(d.system))):
                    if by_type and self.tabs.currentIndex()==1:
                        if self.active_type and browse_type(d)!=self.active_type:
                            continue
                        if self.series.currentIndex()>0 and d.system.series!=self.series.currentText():
                            continue
                    yield key, d

    def _systems(self):
        """Rebuild the series list from the active circuit, retaining the prior choice when available."""
        old = self.series.currentText()
        self.series.blockSignals(True)
        self.series.clear()
        self.series.addItem("All systems")
        self.series.addItems(sorted({d.system.series for _, d in self.candidates(by_type=False)}))
        self.series.setCurrentIndex(max(0, self.series.findText(old)))
        self.series.blockSignals(False)
        self._populate()

    def _gallery_pick(self, item, previous):
        """Select the same definition in the list, which owns the shared preview and actions."""
        if item is not None:
            self.tree.setCurrentItem(self.items_by_key[item.data(ROLE)][0])

    def selected_key(self):
        """Return the current leaf definition ID, or None for an empty tree or a heading."""
        item = self.tree.currentItem()
        return item.data(0, ROLE) if item else None

    def _populate(self):
        """Group matches by track function and series/curve family; headers cannot be placed."""
        self._tiles()
        old = self.selected_key()
        self.tree.blockSignals(True)
        self.gallery.blockSignals(True)
        self.tree.clear()
        self.gallery.clear()
        self.items_by_key.clear()
        groups, families = {}, {}
        current = first = None
        words = self.search.text().casefold().split()
        rows = sorted(self.candidates(), key=lambda row: (CATEGORIES.index(row[1].category),
                      row[1].system.series, row[1].family, row[1].name, row[1].size_m))
        for key, d in rows:
            if self.series.currentIndex() > 0 and d.system.series != self.series.currentText():
                continue
            terms = " ".join((d.label(self.unit), d.system.series, d.family, d.category, d.number, d.designation,
                              SEARCH_TERMS.get(d.category, ""), key)).casefold()
            if not all(word in terms for word in words):
                continue
            if d.category not in groups:
                groups[d.category] = self._heading(self.tree, d.category)
            family = " · ".join(filter(None, (d.system.series, d.family)))
            if (d.category, family) not in families:
                families[d.category, family] = self._heading(groups[d.category], family)
            item = QTreeWidgetItem(families[d.category, family], [d.name, d.dimensions(self.unit), d.number])
            item.setData(0, ROLE, key)
            item.setIcon(0, self.icons[key])
            # Keep tile captions scannable. The shared preview carries compound route dimensions.
            caption = d.dimensions(self.unit)
            if d.category == "Turnouts":
                caption = " · ".join(filter(None,(d.family,d.number)))
            elif d.category == "Curves":
                radius = length_text(d.size_m,self.unit)
                caption = " · ".join(filter(None,(d.family, f"R {radius} {self.unit}")))
            elif d.category == "Accessory tracks":
                caption = d.number
            tile = QListWidgetItem(self.icons[key], f"{d.name}\n{caption}", self.gallery)
            tile.setData(ROLE, key)
            tile.setToolTip(f"{d.system.series} · {d.number}\n{d.label(self.unit)}")
            tile.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.items_by_key[key] = (item, tile)
            if first is None:
                first = item
            if key == old:
                current = item
        self.tree.expandAll()
        self.tree.setCurrentItem(current or first)
        self.tree.blockSignals(False)
        self.gallery.blockSignals(False)
        self._details()

    @staticmethod
    def _heading(parent, text):
        """Add a nonselectable group spanning the tree columns."""
        item = QTreeWidgetItem(parent, [text])
        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
        item.setFirstColumnSpanned(True)
        return item

    def _details(self):
        """Show the chosen symbol at a readable size and enable only applicable editing actions."""
        key = self.selected_key()
        d = self.definitions.get(key)
        self.preview.clear()
        self.end.clear()
        if d:
            self.gallery.setCurrentItem(self.items_by_key[key][1])
            self.preview.setPixmap(self.icons[key].pixmap(QSize(138, 78)))
            series = " · ".join(filter(None, (d.system.series, d.number, d.designation, d.system.connector_profile)))
            self.details.setText(f"{d.name} · {d.dimensions(self.unit)}\n{series} · "
                                 f"{length_text(d.system.gauge_m, self.unit)} {self.unit} gauge · {d.system.electrical_group} · "
                                 f"{len(set(d.connectors))} connectors")
            self.end.addItems([str(i) for i in range(len(d.connectors))])
        else:
            self.details.setText("No matching tracks" if self.definitions else "Catalog unavailable")
        self.place.setVisible(self.editable)
        self.place.setEnabled(d is not None)
        for widget in (self.end_label, self.end, self.attach):
            widget.setVisible(self.editable and self.system is not None)
            widget.setEnabled(d is not None)

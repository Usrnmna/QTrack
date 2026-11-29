"""Scale-first Qt catalog browser and offline symbols drawn from the actual sectional rails."""
from functools import partial

from PySide6.QtCore import QEvent, QPointF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (
    QApplication, QAbstractItemView, QListView, QListWidget, QListWidgetItem, QStackedWidget, QComboBox, QGridLayout, QTabBar, QToolButton, QSizePolicy, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton,
    QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from .appearance import drawing_colors
from .gui_icons import PaletteIcon, action_icon
from .units import length_text

ROLE = Qt.ItemDataRole.UserRole
SEARCH_TERMS = {"Turnouts": "switch switched curve junction points diverging",
                "Crossings": "diamond crossover", "Curves": "curved bend",
                "Accessory tracks": "accessories"}
CATEGORIES = ("Straights", "Curves", "Turnouts", "Crossings", "Accessory tracks")


TYPE_LABELS = {None: "All tracks", "Straights": "Straight", "Curves": "Curved",
               "Turnouts": "Switches", "Curved turnouts": "Curved switches",
               "Crossings": "Intersections", "Accessory tracks": "Accessories"}
NAV = ROLE + 1


class _CatalogDrag:
    """Keep the implicit Qt mouse grab until a local canvas drag ends or is cancelled."""

    def __init__(self):
        super().__init__()
        self.cancel_drag()

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        item = self.itemAt(event.position().toPoint())
        key = self.article_key(item) if item else None
        if event.button() == Qt.MouseButton.LeftButton and key:
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            self.press = event.position()
            self.drag_key = key
            self.flipped = False

    def mouseMoveEvent(self, event):
        if self.press is not None and self.drag_key:
            if (self.press - event.position()).manhattanLength() >= QApplication.startDragDistance():
                self.press = None
        if self.drag_key and self.press is None:
            self.last_position = event.globalPosition().toPoint()
            self.drag_position.emit(self.drag_key, self.last_position, False, event.modifiers(), self.flipped)
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        key, dragging, flipped = self.drag_key, self.press is None, self.flipped
        self.cancel_drag()
        super().mouseReleaseEvent(event)
        if key and dragging and event.button() == Qt.MouseButton.LeftButton:
            self.drag_position.emit(key, event.globalPosition().toPoint(), True, event.modifiers(), flipped)

    def keyPressEvent(self, event):
        if self.drag_key and event.key() == Qt.Key.Key_Escape:
            self.cancel_drag()
            self.drag_cancelled.emit()
            event.accept()
        elif (self.drag_key and self.last_position is not None and event.key() == Qt.Key.Key_H
              and event.modifiers() in (Qt.KeyboardModifier.NoModifier, Qt.KeyboardModifier.ShiftModifier)):
            if not event.isAutoRepeat():
                self.flipped = not self.flipped
                self.drag_position.emit(self.drag_key, self.last_position, False, event.modifiers(), self.flipped)
            event.accept()
        else:
            super().keyPressEvent(event)

    def cancel_drag(self):
        self.press = self.drag_key = self.last_position = None
        self.flipped = False


class TrackTiles(_CatalogDrag, QListWidget):
    drag_position = Signal(str, object, bool, object, bool)
    drag_cancelled = Signal()

    @staticmethod
    def article_key(item):
        return item.data(ROLE)


class TrackRows(_CatalogDrag, QTreeWidget):
    drag_position = Signal(str, object, bool, object, bool)
    drag_cancelled = Signal()

    @staticmethod
    def article_key(item):
        return item.data(0, ROLE)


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
    colors = drawing_colors(QApplication.palette())
    painter.setPen(QPen(QColor(colors.boundary), 1.4))
    painter.setBrush(QColor(colors.bed))
    for bed in track.beds:
        painter.drawPolygon(polygon(bed))
    painter.setPen(QPen(QColor(colors.rail), 2.4))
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
        self.icons = {key: QIcon(PaletteIcon(partial(track_icon, d))) for key, d in definitions.items()}
        self.system = self.interface = None
        self.excluded_brands = set()
        self.excluded_systems = set()
        self.session_filters = None
        self.path = []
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
        filters = QGridLayout()
        layout.addLayout(filters)
        self.scale = QComboBox()
        self.scale.addItem("Any scale")
        self.scale.addItems(sorted({d.system.scale for d in definitions.values()}))
        self.circuit = QComboBox()
        self.series = QComboBox()
        for col, (text, box) in enumerate((("Scale", self.scale), ("Circuit", self.circuit),
                                           ("Track system", self.series))):
            label = QLabel(text)
            label.setBuddy(box)
            box.setAccessibleName(text)
            box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            box.setMinimumContentsLength((8, 10, 12)[col])
            filters.addWidget(label, 0, col)
            filters.addWidget(box, 1, col)
        filters.setColumnStretch(2, 2)
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText("Search type, size or part number")
        self.search.setAccessibleName("Search catalog")
        layout.addWidget(self.search)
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
        self.type_layout = QVBoxLayout(self.type_grid)
        self.type_layout.setContentsMargins(0, 0, 0, 0)
        self.type_buttons = {}
        self.active_type = None
        for category, label in TYPE_LABELS.items():
            tile = QToolButton()
            tile.setText(label)
            tile.setAccessibleName(label)
            tile.setCheckable(True)
            tile.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            tile.setIconSize(QSize(54,30))
            tile.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
            tile.clicked.connect(lambda checked, kind=category: self._choose_type(kind))
            self.type_buttons[category] = tile
            self.type_layout.addWidget(tile)
        self.type_layout.addStretch()
        self.tree = TrackRows()
        self.tree.setAccessibleName("Available track")
        self.tree.setHeaderLabels(["Track", "Dimensions", "Article"])
        self.tree.header().moveSection(2, 1)
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        self.tree.setColumnWidth(0, 182)
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        self.tree.setColumnWidth(1, 115)
        self.tree.header().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.setIconSize(QSize(60, 32))
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tree.setAlternatingRowColors(True)
        self.tree.setIndentation(14)
        self.gallery = TrackTiles()
        self.gallery.setAccessibleName("Track thumbnails")
        self.gallery.setViewMode(QListView.ViewMode.IconMode)
        self.gallery.setMovement(QListView.Movement.Static)
        self.gallery.setResizeMode(QListView.ResizeMode.Adjust)
        self.gallery.setUniformItemSizes(True)
        self.gallery.setWordWrap(True)
        self.gallery.setIconSize(QSize(105,53))
        self.gallery.setGridSize(QSize(136,136))
        table_page = QWidget()
        table_layout = QHBoxLayout(table_page)
        table_layout.setContentsMargins(0,0,0,0)
        table_layout.addWidget(self.type_grid)
        table_layout.addWidget(self.tree, 1)
        grid_page = QWidget()
        grid_layout = QVBoxLayout(grid_page)
        grid_layout.setContentsMargins(0,0,0,0)
        navigation = QHBoxLayout()
        grid_layout.addLayout(navigation)
        self.back, self.home = QToolButton(), QToolButton()
        for button, text, symbol, callback in ((self.back,"Back","←",self.go_back),
                                                (self.home,"Home","⌂",self.go_home)):
            button.setText(symbol)
            button.setAccessibleName(text)
            button.setToolTip(text + (" one catalog level" if text == "Back" else " to categories"))
            button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            button.clicked.connect(callback)
            navigation.addWidget(button)
        self.breadcrumb = QLabel()
        self.breadcrumb.setWordWrap(True)
        navigation.addWidget(self.breadcrumb, 1)
        grid_layout.addWidget(self.gallery)
        self.results = QStackedWidget()
        self.results.addWidget(table_page)
        self.results.addWidget(grid_page)
        layout.addWidget(self.results, 1)
        self.items_by_key = {}
        self.gallery.currentItemChanged.connect(self._gallery_pick)
        self.gallery.itemClicked.connect(self._enter)
        self.gallery.itemActivated.connect(self._enter)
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
        self._connector_article = None
        self.end.setAccessibleName("New track connector")
        self.attach = QPushButton("Attach to selected connector")
        self.attach.clicked.connect(lambda: self.attach_track.emit(self.selected_key(), self.end.currentData()))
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
        self.search.textChanged.connect(self._filter_changed)
        self.tree.currentItemChanged.connect(self._details)
        self.set_context(None, "", True, False)

    def changeEvent(self, event):
        """Refresh the selected article's pixmap. View items retain their live icons."""
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange and hasattr(self, "displayed_article"):
            self.show_article(self.displayed_article)

    def _view_changed(self, index):
        """Switch discovery modes without replacing the project or selected connector."""
        self.results.setCurrentIndex(index)
        self._filter_changed()

    def _choose_type(self, category):
        """Apply a tile, or clear it on a second click, to the shared placement choices."""
        self.active_type = category
        self.path = [("category", category)]
        self._filter_changed()

    def _filter_changed(self, *unused):
        """Refresh the two views and their shared quick-placement choices."""
        self._populate()
        self.filters_changed.emit()

    def _enter(self, item):
        """Only navigation tiles descend. Product tiles remain selected for repeated use."""
        step = item.data(NAV)
        if step:
            self.path.append(tuple(step))
            if step[0] == "category":
                self.active_type = step[1]
            self._filter_changed()
            self.gallery.setFocus()

    def go_back(self):
        """Restore keyboard focus to the tile that opened the departing page."""
        if self.path:
            step = self.path.pop()
            if not self.path:
                self.active_type = None
            self._filter_changed()
            for i in range(self.gallery.count()):
                item = self.gallery.item(i)
                if item.data(NAV) and tuple(item.data(NAV)) == step:
                    self.gallery.setCurrentItem(item)
                    break
            self.gallery.setFocus()

    def go_home(self):
        """Return to categories while retaining all non-category filters."""
        self.path.clear()
        self.active_type = None
        self._filter_changed()
        self.gallery.setFocus()

    def set_unit(self, unit):
        """Redisplay search results and preview dimensions in the chosen unit."""
        self.unit = unit
        self._filter_changed()

    def _scale_changed(self, scale):
        """Repick a valid circuit when the scale selector changes."""
        self._circuits()

    def _circuits(self):
        """Choose exactly one rail-count/power pair before listing any families or quick picks."""
        old = self.system.electrical_group if self.system else self.circuit.currentText()
        scale = self.scale.currentText()
        groups = {d.system.electrical_group for key, d in self.definitions.items()
                  if self.included(key, d) and scale in ("Any scale", d.system.scale)}
        if self.system:
            groups.add(old)
        self.circuit.blockSignals(True)
        self.circuit.clear()
        if scale == "Any scale":
            self.circuit.addItem("Any circuit")
        self.circuit.addItems(sorted(groups))
        self.circuit.setCurrentIndex(max(0, self.circuit.findText(old)))
        self.circuit.setEnabled(self.system is None and self.circuit.count() > 1)
        self.circuit.blockSignals(False)
        self._change_circuit()

    def _change_circuit(self):
        self._systems()
        self.filters_changed.emit()

    def set_context(self, interface, description, available, editable):
        """Temporarily constrain the session to the selected endpoint's interface."""
        system = interface.system if interface else None
        restore = self.session_filters if self.system and system is None else None
        if system and self.system is None:
            self.session_filters = (self.scale.currentText(), self.circuit.currentText(), self.series.currentData())
        changed = (interface, available, editable) != (self.interface, self.available, self.editable)
        self.interface = interface
        self.system, self.available, self.editable = system, available, editable
        self.scale.setEnabled(system is None)
        self.context.setText(description)
        self.context.setVisible(bool(description))
        self.clear.setVisible(system is not None)
        if not changed and self.circuit.count():
            return
        if system or restore:
            self.scale.blockSignals(True)
            self.scale.setCurrentText(system.scale if system else restore[0])
            self.scale.blockSignals(False)
        self._circuits()
        if restore:
            self.circuit.setCurrentText(restore[1])
            self.series.setCurrentIndex(max(0, self.series.findData(restore[2])))
            self.session_filters = None

    def included(self, key, track):
        return (track.system.brand_id not in self.excluded_brands and
                key.partition(".")[0] not in self.excluded_systems)

    def _eligible(self):
        """Apply persistent exclusions and the current scale, circuit and connector."""
        if self.available:
            for key, d in self.definitions.items():
                if (self.included(key, d) and self.scale.currentText() in ("Any scale", d.system.scale)
                        and self.circuit.currentText() in ("Any circuit", d.system.electrical_group)
                        and (self.interface is None or any(self.interface.compatible(d.interface(i))
                                                           for i in range(len(d.connectors))))):
                    yield key, d

    def candidates(self, *, by_type=True, by_path=True):
        """Apply the same system, search and category eligibility to all placement surfaces."""
        words = self.search.text().casefold().split()
        path = dict(self.path) if by_type and by_path else {}
        for key, d in self._eligible():
            if path.get("system", key.partition(".")[0]) != key.partition(".")[0] or path.get("family", d.family) != d.family:
                continue
            if self.series.currentData() and key.partition(".")[0] != self.series.currentData():
                continue
            if by_type and self.active_type and browse_type(d) != self.active_type:
                continue
            terms = " ".join((d.label(self.unit), d.system.series, d.family, d.category,
                              d.number, d.designation, SEARCH_TERMS.get(d.category, ""), key)).casefold()
            if all(word in terms for word in words):
                yield key, d

    def _systems(self):
        """Use stable IDs even for identically named systems at different scales or circuits."""
        old = self.series.currentData()
        systems = {k.partition(".")[0]: d.system for k, d in self._eligible()}
        names = [s.series for s in systems.values()]
        self.series.blockSignals(True)
        self.series.clear()
        self.series.addItem("All systems")
        for key, system in sorted(systems.items(), key=lambda row: (row[1].series,row[0])):
            label = system.series
            if names.count(label) > 1:
                label += f" · {system.scale} · {system.electrical_group}"
            self.series.addItem(label, key)
        self.series.setCurrentIndex(max(0, self.series.findData(old)))
        self.series.blockSignals(False)
        self._populate()

    def _gallery_pick(self, item, previous):
        """Product tiles and list rows share a selection for preview and placement."""
        if item and item.data(ROLE) in self.items_by_key:
            self.tree.setCurrentItem(self.items_by_key[item.data(ROLE)][0])
        self._details()

    def selected_key(self):
        if self.tabs.currentIndex() == 1:
            tile = self.gallery.currentItem()
            return tile.data(ROLE) if tile else None
        item = self.tree.currentItem()
        return item.data(0, ROLE) if item else None

    def _grid_rows(self, rows):
        """Yield a navigation step or product for this level, skipping unnamed families."""
        groups = {}
        products = []
        systems = {key.partition(".")[0] for key, d in rows}
        steps = dict(self.path)
        for key, d in rows:
            lib = key.partition(".")[0]
            if not self.path:
                groups.setdefault(("category", None), (TYPE_LABELS[None],key))
                kind = browse_type(d)
                groups.setdefault(("category", kind), (TYPE_LABELS[kind],key))
            elif "system" not in steps and len(systems) > 1:
                groups.setdefault(("system",lib), (f"{d.system.series} · {d.system.scale} · {d.system.electrical_group}",key))
            elif steps.get("system", lib) == lib:
                if "family" not in steps and d.family:
                    groups.setdefault(("family", d.family), (d.family,key))
                elif steps.get("family", d.family) == d.family:
                    caption = d.designation or d.name
                    if d.shape == "straight":
                        caption = d.dimensions(self.unit)
                    products.append((None, f"{caption}\n{d.number}",key))
        for step, (label,key) in groups.items():
            yield step,label,key
        yield from products

    def _populate(self):
        """Rebuild filtered product rows and the current grid page without losing its position."""
        old_item = self.tree.currentItem()
        old = old_item.data(0, ROLE) if old_item else None
        old_scroll = self.gallery.verticalScrollBar().value()
        old_nav = self.gallery.currentItem().data(NAV) if self.gallery.currentItem() else None
        self.tree.blockSignals(True)
        self.gallery.blockSignals(True)
        self.tree.clear()
        self.gallery.clear()
        self.items_by_key.clear()
        representatives = {}
        for key, track in self.candidates(by_type=False):
            representatives.setdefault(None, key)
            representatives.setdefault(browse_type(track), key)
        for kind, tile in self.type_buttons.items():
            tile.setChecked(kind == self.active_type)
            tile.setEnabled(kind is None or kind in representatives)
            if kind in representatives:
                tile.setIcon(self.icons[representatives[kind]])
        grid_rows = sorted(self.candidates(by_path=False), key=lambda row: (CATEGORIES.index(row[1].category),
                      row[1].system.series, row[1].family, row[1].name, row[1].size_m, row[0]))
        if grid_rows and len(self.path) > 1:
            for level, (kind, value) in enumerate(self.path[1:], 1):
                matches = ((key.partition(".")[0] if kind == "system" else d.family)
                           for key, d in grid_rows if kind != "family" or
                           dict(self.path).get("system", key.partition(".")[0]) == key.partition(".")[0])
                if value not in matches:
                    del self.path[level:]
                    break
        path = dict(self.path)
        rows = [(key, d) for key, d in grid_rows if path.get("system",key.partition(".")[0]) == key.partition(".")[0]
                and path.get("family",d.family) == d.family]
        groups, families = {}, {}
        for key,d in rows:
            if d.category not in groups:
                groups[d.category] = self._heading(self.tree, d.category)
            family = " · ".join(filter(None, (d.system.series, d.family)))
            if (d.category, family) not in families:
                families[d.category, family] = self._heading(groups[d.category], family)
            item = QTreeWidgetItem(families[d.category, family], [d.name, d.dimensions(self.unit), d.number])
            item.setData(0, ROLE, key)
            item.setIcon(0, self.icons[key])
            self.items_by_key[key] = (item, None)
        selected = None
        for step, label, key in self._grid_rows(grid_rows):
            tile = QListWidgetItem(self.icons[key], label, self.gallery)
            tile.setSizeHint(QSize(132,132))
            tile.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if step:
                tile.setData(NAV,list(step))
                if old_nav and tuple(old_nav) == step:
                    selected = tile
            else:
                tile.setData(ROLE,key)
                tile.setToolTip(self.definitions[key].label(self.unit))
                self.items_by_key[key] = (self.items_by_key[key][0], tile)
                if key == old:
                    selected = tile
        self.tree.expandAll()
        if rows:
            self.tree.setCurrentItem(self.items_by_key.get(old,self.items_by_key[rows[0][0]])[0])
        self.gallery.setCurrentItem(selected or self.gallery.item(0))
        if self.tabs.currentIndex() and self.selected_key():
            self.tree.setCurrentItem(self.items_by_key[self.selected_key()][0])
        self.gallery.verticalScrollBar().setValue(old_scroll)
        self.back.setEnabled(bool(self.path))
        self.home.setEnabled(bool(self.path))
        labels = [TYPE_LABELS[value] if kind == "category" else value for kind,value in self.path]
        self.breadcrumb.setText(" / ".join(["Track types", *labels]))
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
        if d and self.tabs.currentIndex() == 0 and self.items_by_key[key][1]:
            self.gallery.setCurrentItem(self.items_by_key[key][1])
        # Qt may report a column change when the user presses the already selected row.
        selection = (key, self.interface)
        if selection != self._connector_article:
            self._connector_article = selection
            self.end.clear()
            if d:
                for i in range(len(d.connectors)):
                    interface = d.interface(i)
                    if self.interface is None or self.interface.compatible(interface):
                        label = str(i)
                        if d.interfaces:
                            detail = (interface.system.series if interface.mating == "neutral"
                                      else f"{interface.system.series} · {interface.mating}")
                            label += f" · {detail}"
                        self.end.addItem(label, i)
        self.show_article(key)
        self.place.setVisible(self.editable)
        self.place.setEnabled(d is not None)
        for widget in (self.end_label, self.end):
            widget.setVisible(self.editable)
            widget.setEnabled(d is not None)
        self.attach.setVisible(self.editable and self.system is not None)
        self.attach.setEnabled(d is not None)

    def show_article(self, key):
        """Preview the actual dragged article without changing the row or its chosen connector."""
        self.displayed_article = key
        d = self.definitions.get(key)
        if not d:
            self.preview.clear()
            self.details.setText("Choose a category, system or family." if self.gallery.count() and self.tabs.currentIndex() else
                                 "No matching tracks. Check the filters and Edit → Preferences.")
            return
        self.preview.setPixmap(self.icons[key].pixmap(QSize(138, 78)))
        series = " · ".join(filter(None, (d.system.series, d.number, d.designation, d.system.connector_profile)))
        description = (f"{d.name} · {d.dimensions(self.unit)}\n{series} · "
                       f"{length_text(d.system.gauge_m, self.unit)} {self.unit} "
                       f"{'gauge' if d.system.rail_count else 'groove centers'} · {d.system.electrical_group} · "
                       f"{len(set(d.connectors))} connectors")
        if self.editable and d.mirror:
            description += "\n" + self.tr("Press H while dragging to flip hand.")
        self.details.setText(description)

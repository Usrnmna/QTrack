"""The local project library dock and recoverable project operations."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QDockWidget, QHBoxLayout, QHeaderView, QLineEdit, QPushButton,
    QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from .editing import empty_layout
from .gui_icons import action_icon
from .library import LibraryFailure

ROLE = Qt.ItemDataRole.UserRole


class LibraryDock(QDockWidget):
    """Present filtered library metadata and perform project operations by stable ID."""

    def __init__(self, window):
        super().__init__("Library", window)
        self.window = window
        self.toggleViewAction().setIcon(action_icon("library"))
        panel = QWidget()
        layout = QVBoxLayout(panel)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search project names")
        self.search.setAccessibleName("Search project names")
        self.search.setClearButtonEnabled(True)
        layout.addWidget(self.search)
        row = QHBoxLayout()
        layout.addLayout(row)
        self.kind, self.order = QComboBox(), QComboBox()
        for box, label, options in (
            (self.kind, "Project filter", (("All projects","active"), ("Imported","imported"),
                                           ("Created locally","local"), ("Trash","trash"))),
            (self.order, "Sort projects", (("Name (A–Z)","name"), ("Newest first","newest"),
                                           ("Most parts","parts"))),
        ):
            box.setAccessibleName(label)
            box.setToolTip(label)
            for title, key in options:
                box.addItem(title, key)
            row.addWidget(box)

        self.listing = QTreeWidget()
        self.listing.setHeaderLabels(["Plan name", "Parts"])
        self.listing.setRootIsDecorated(False)
        header = self.listing.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.listing.setAccessibleName("Saved plans")
        layout.addWidget(self.listing)
        self.reopen = QPushButton(action_icon("open"), "Reopen")
        self.rename = QPushButton(action_icon("edit"), "Rename…")
        self.duplicate = QPushButton("Duplicate")
        self.move = QPushButton("Move to Trash")
        for actions in (((self.reopen, window.reopen_selected), (self.rename, window.choose_name)),
                        ((self.duplicate, self._duplicate), (self.move, self._change_location))):
            row = QHBoxLayout()
            for button, callback in actions:
                row.addWidget(button)
                button.clicked.connect(callback)
            layout.addLayout(row)
        self.setWidget(panel)
        self.listing.itemActivated.connect(lambda *_: self.reopen.click())
        self.listing.itemSelectionChanged.connect(self._actions)
        for signal in (self.search.textChanged, self.kind.currentIndexChanged,
                       self.order.currentIndexChanged):
            signal.connect(self.refresh)
        self._actions()

    def _actions(self):
        """A trashed project can only be restored. Other actions require an active selection."""
        selected = bool(self.listing.selectedItems())
        trashed = self.kind.currentData() == "trash"
        for button in (self.reopen, self.rename, self.duplicate):
            button.setEnabled(selected and not trashed)
        self.move.setText("Restore" if trashed else "Move to Trash")
        self.move.setEnabled(selected)

    def refresh(self, *_):
        """Requery persisted metadata, preserving the selection if it is still visible."""
        try:
            rows = self.window.library.entries(query=self.search.text(), kind=self.kind.currentData(),
                                               order=self.order.currentData())
        except LibraryFailure as exc:
            self.window.statusBar().showMessage(str(exc))
            return
        self.populate(rows)

    def populate(self, rows):
        """Replace visible rows after a successful query, restoring selection by project ID."""
        previous = self.listing.currentItem()
        wanted = previous.data(0, ROLE) if previous else None
        self.listing.clear()
        for entry in rows:
            item = QTreeWidgetItem(self.listing, [entry.name, str(entry.parts)])
            item.setData(0, ROLE, entry.id)
            item.setToolTip(0, entry.name)
            if entry.id == wanted:
                self.listing.setCurrentItem(item)
        self._actions()

    def reveal(self, entry):
        """Select a committed active entry. Relax incompatible filters after an explicit save/import."""
        self.refresh()
        for attempt in range(2):
            for index in range(self.listing.topLevelItemCount()):
                item = self.listing.topLevelItem(index)
                if item.data(0, ROLE) == entry.id:
                    self.listing.setCurrentItem(item)
                    return item
            if attempt == 0:
                self.kind.setCurrentIndex(0)
                self.search.clear()
        return None

    def _duplicate(self):
        """Leave unsaved canvas edits in place and select the new committed project."""
        try:
            copy = self.window.library.duplicate(self.listing.currentItem().data(0, ROLE))
        except LibraryFailure as exc:
            self.window.statusBar().showMessage(str(exc))
            return
        self.reveal(copy)
        self.window.statusBar().showMessage(f"Duplicated saved project as {copy.name}")

    def _change_location(self):
        """Guard edits on the displayed project before moving it. Restore uses the original ID."""
        key = self.listing.currentItem().data(0, ROLE)
        to_trash = self.kind.currentData() != "trash"
        window = self.window
        close_active = to_trash and key == window.displayed_id
        if close_active and not window.may_leave():
            return
        try:
            window.library.set_trashed(key, to_trash)
        except LibraryFailure as exc:
            window.statusBar().showMessage(str(exc))
            self.refresh()
            return
        if close_active:
            window._display(empty_layout(), "Untitled layout", None)
            window.start_edit(pristine=True)
        self.refresh()
        window.statusBar().showMessage("Project moved to Trash" if to_trash else "Project restored")

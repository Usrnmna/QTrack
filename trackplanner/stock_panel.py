"""Local inventory editor for catalog pieces shared across all library plans."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QSpinBox, QTreeWidget, QTreeWidgetItem, QVBoxLayout)

from .editing import quantities
from .library import LibraryFailure


class StockDialog(QDialog):
    """Show plan demand alongside owned stock, including items absent from this plan."""
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.setWindowTitle("Personal track inventory")
        self.resize(820, 540)
        layout = QVBoxLayout(self)
        search = QLineEdit()
        search.setPlaceholderText("Search article, system or track")
        layout.addWidget(search)
        self.table = QTreeWidget()
        self.table.setRootIsDecorated(False)
        self.table.setHeaderLabels(["Track / article", "Required", "Owned", "Missing"])
        layout.addWidget(self.table)
        self.needed = quantities(window.canvas.plan) if window.canvas.plan else {}
        stock = window.library.stock()
        for key, d in sorted(window.browser.definitions.items(),
                             key=lambda row: (row[0] not in self.needed, row[0] not in stock, row[0])):
            count, owned = self.needed.get(key,0), stock.get(key,0)
            item = QTreeWidgetItem(self.table, [f"{key} · {d.number} · {d.name}", str(count),
                                                 str(owned), str(max(0,count-owned))])
            item.setData(0, Qt.ItemDataRole.UserRole, key)
        self.table.resizeColumnToContents(0)
        row = QHBoxLayout()
        layout.addLayout(row)
        row.addWidget(QLabel("Owned pieces"))
        self.quantity = QSpinBox()
        self.quantity.setRange(0, 2**31-1)
        row.addWidget(self.quantity)
        self.apply = QPushButton("Update stock")
        self.apply.clicked.connect(self.update_stock)
        row.addWidget(self.apply)
        row.addStretch()
        self.status = QLabel()
        layout.addWidget(self.status)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        search.textChanged.connect(self.filter_rows)
        self.table.currentItemChanged.connect(self.select)
        self.filter_rows("")

    def filter_rows(self, text):
        """Keep the current item when possible and never edit an invisible selection."""
        first = None
        for i in range(self.table.topLevelItemCount()):
            item = self.table.topLevelItem(i)
            visible = text.casefold() in item.text(0).casefold()
            item.setHidden(not visible)
            if visible and first is None:
                first = item
        current = self.table.currentItem()
        if current is None or current.isHidden():
            self.table.setCurrentItem(first)
        self.select(self.table.currentItem())

    def select(self, item):
        self.apply.setEnabled(item is not None)
        self.quantity.setEnabled(item is not None)
        if item:
            self.quantity.setValue(int(item.text(2)))

    def update_stock(self):
        """Publish a single stock edit after the local library transaction succeeds."""
        item = self.table.currentItem()
        key = item.data(0, Qt.ItemDataRole.UserRole)
        owned = self.quantity.value()
        try:
            self.window.library.set_stock(key, owned)
        except LibraryFailure as exc:
            self.status.setText(str(exc))
            return
        item.setText(2, str(owned))
        item.setText(3, str(max(0,self.needed.get(key,0)-owned)))
        self.status.setText(f"Saved {owned} owned pieces of {key}.")
        if self.window.canvas.plan:
            self.window._counts(self.window.canvas.plan)

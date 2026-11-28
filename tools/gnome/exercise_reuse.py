"""Create two workshop plans, then verify them in a fresh desktop process and catalog backend.

Run as a module with 'create' or 'reopen' and the same disposable library directory.
"""
import argparse
from pathlib import Path

from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QLineEdit, QListWidget

from tools.gnome.exercise_editor import dialog_text, reopen
from trackplanner.catalog import active_catalog
from trackplanner.desktop import MainWindow

ARTICLE = "n-tomix-finetrack.1047"
SHORT, LONG = "Slab turnout", "Slab yard"


def create(w):
    """Lay slab straights beside a turnout, copy the assembly, and update one shared stock row."""
    assert not w.library.entries(), "Select an empty verification library"
    b, c = w.browser, w.canvas
    b.scale.setCurrentText("N")
    b.series.setCurrentText("Tomix Fine Track")
    dialog_text(w.new_action.trigger, SHORT)
    panel = w.panel
    panel.catalog.setCurrentIndex(panel.catalog.findData("n-tomix-finetrack.1226"))
    panel.place.click()
    QTest.mouseClick(c, Qt.MouseButton.LeftButton, pos=c.rect().center())
    panel.parts.setCurrentIndex(0)
    w.catalog_action.setChecked(True)
    b.type_buttons["Straights"].click()
    b.tabs.setCurrentIndex(1)
    family, = b.gallery.findItems("Slab straights",Qt.MatchFlag.MatchExactly)
    b.gallery.setCurrentItem(family)
    QTest.keyClick(b.gallery, Qt.Key.Key_Return)
    for index in (0,1):
        item = b.items_by_key[ARTICLE][1]
        view = b.gallery.viewport()
        QTest.mousePress(view,Qt.MouseButton.LeftButton,pos=b.gallery.visualItemRect(item).center())
        target = c.plan.parts[0].connectors[index]
        pos = view.mapFromGlobal(c.mapToGlobal(c.world_to_view().map(QPointF(*target)).toPoint()))
        QTest.mouseMove(view,pos,15)
        assert c.drop_preview and c.drop_preview[1][0] == target
        QTest.mouseRelease(view,Qt.MouseButton.LeftButton,pos=pos)
    assert len(c.plan.joints) == 2
    w.save_action.trigger()
    w.group_copy_action.trigger()
    dialog = QApplication.activeModalWidget()
    items = dialog.findChild(QListWidget)
    for i in range(items.count()):
        items.item(i).setCheckState(Qt.CheckState.Checked)
    dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
    dialog_text(w.new_action.trigger,LONG)
    # Add one independent section, then paste two groups alongside it.
    b.tabs.setCurrentIndex(0)
    panel.catalog.setCurrentIndex(panel.catalog.findData(ARTICLE))
    panel.place.click()
    QTest.mouseClick(c,Qt.MouseButton.LeftButton,pos=c.rect().center())
    for x,y in ((-.2,.1),(.2,-.1)):
        w.paste_action.trigger()
        QTest.mouseClick(c,Qt.MouseButton.LeftButton,pos=c.world_to_view().map(QPointF(x,y)).toPoint())
    w.undo_action.trigger()
    assert len(c.plan.parts)==4
    w.redo_action.trigger()
    assert len(c.plan.parts)==7 and len(c.plan.joints)==4
    w.save_action.trigger()
    w.inventory_action.trigger()
    dialog = QApplication.activeModalWidget()
    dialog.findChild(QLineEdit).setText(ARTICLE)
    dialog.quantity.setValue(3)
    dialog.apply.click()
    dialog.accept()


def inspect(w):
    """Read both saved layouts and their independent shortages through the ordinary views."""
    for name, parts, joints, required, missing in ((SHORT,3,2,2,0),(LONG,7,4,5,2)):
        reopen(w,name)
        assert len(w.canvas.plan.parts)==parts and len(w.canvas.plan.joints)==joints
        w.inventory_action.trigger()
        dialog = QApplication.activeModalWidget()
        dialog.findChild(QLineEdit).setText(ARTICLE)
        row = dialog.table.currentItem()
        assert [row.text(i) for i in (1,2,3)] == [str(required),"3",str(missing)]
        dialog.accept()
        print(f"{name}: {parts} sections, {joints} joints, {ARTICLE} required {required}, owned 3, missing {missing}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=("create","reopen"))
    parser.add_argument("library",type=Path)
    args = parser.parse_args()
    app = QApplication([])
    window = MainWindow(args.library)
    window.resize(1160,800)
    window.show()
    assert QTest.qWaitForWindowExposed(window)
    print(app.platformName(),window.devicePixelRatioF(),active_catalog().backend)
    if args.stage == "create":
        create(window)
    inspect(window)
    window.close()

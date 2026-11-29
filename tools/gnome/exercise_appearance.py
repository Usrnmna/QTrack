"""Exercise live GNOME appearance and a fresh QTrack process with a disposable library.

Run as a module on GNOME Wayland. The optional output directory receives actual window
captures. The outer process restores the user's original GNOME setting on exit.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from tests.test_appearance import GARDEN, appearance_page, dark
from tools.gnome.exercise import select_file
from tools.gnome.exercise_editor import reopen
from trackplanner.desktop import MainWindow

SCHEMA = "org.gnome.desktop.interface"
KEY = "color-scheme"


def desktop(value):
    subprocess.run(["gsettings", "set", SCHEMA, KEY, value], check=True)


def expect(window, theme):
    """Allow the compositor notification and the resulting Qt palette update to arrive."""
    for _ in range(80):
        if dark(window) == (theme == "Dark"):
            break
        QTest.qWait(50)
    assert dark(window) == (theme == "Dark"), (
        theme, window.palette().window().color().name(), window.theme)
    QTest.qWait(100)
    assert window.canvas.colors.background == ("#202628" if theme == "Dark" else "#ffffff")
    print(window.theme, theme, window.palette().window().color().name(), flush=True)


def exercise(root, stage, images):
    app = QApplication([])
    assert app.platformName() == "wayland"
    w = MainWindow(root)
    if stage != "fresh":
        expected = "Light" if stage == "restart-light" else "Dark"
        assert w.theme == expected and dark(w) == (expected == "Dark") and not w.isVisible(), (
            w.theme, expected, dark(w), w.palette().window().color().name(), app.palette().window().color().name())
    w.resize(1150, 800)
    monitor = os.environ.get("QTRACK_WALKTHROUGH_SCREEN")
    if monitor:
        target = next(s for s in app.screens() if s.name() == monitor)
        w.setScreen(target)
        w.showFullScreen()
        assert QTest.qWaitForWindowExposed(w)
        QTest.qWait(250)
        w.showNormal()
    else:
        w.show()
    assert QTest.qWaitForWindowExposed(w)
    QTest.qWait(250)
    print("Display", w.screen().name(), "window scale", w.windowHandle().devicePixelRatio(), flush=True)
    if monitor:
        assert w.screen().name() == monitor
    if stage != "fresh":
        entry, = w.library.entries()
        reopen(w, entry.name)
        assert w.canvas.plan.profiles
        p = appearance_page(w)
        assert p.theme.currentText() == expected
        if stage == "restart-light":
            p.accept()
            expect(w, "Light")
            w.close()
            return
        p.theme.setCurrentText("System")
        p.accept()
        expect(w, "Light")
        desktop("prefer-dark")
        expect(w, "Dark")
        p = appearance_page(w)
        p.theme.setCurrentText("Light")
        p.accept()
        expect(w, "Light")
        w.close()
        return
    select_file(w, GARDEN, w.import_action)
    w.edit_action.trigger()
    w.dock.hide()
    w.parts_dock.hide()
    w.grid.setChecked(True)
    w.elevation_action.trigger()
    w.panel.parts.setCurrentIndex(w.panel.parts.findData("1"))
    w.panel.moving.setCurrentIndex(w.panel.moving.findData(1))
    w.canvas.zoom(.9)
    QTest.qWait(100)
    ed = w.editor
    state = (ed.plan, ed.selection, ed._index, w.canvas.scale, w.canvas.offset)
    p = appearance_page(w)
    assert p.theme.currentText() == "System"
    expect(w, "Light")
    desktop("prefer-dark")
    expect(w, "Dark")
    p.theme.setCurrentText("Light")
    expect(w, "Light")
    desktop("prefer-light")
    QTest.qWait(400)
    expect(w, "Light")
    desktop("prefer-dark")
    QTest.qWait(400)
    expect(w, "Light")
    p.accept()
    if images:
        assert w.grab().save(str(images / "appearance-light.png"))
    p = appearance_page(w)
    p.theme.setFocus()
    QTest.keyClick(p.theme, Qt.Key.Key_End)
    expect(w, "Dark")
    desktop("prefer-light")
    QTest.qWait(400)
    expect(w, "Dark")
    if images:
        assert p.grab().save(str(images / "appearance-preferences.png"))
    p.accept()
    QTest.qWait(100)
    if images:
        assert w.grab().save(str(images / "appearance-dark.png"))
    assert (ed.plan, ed.selection, ed._index, w.canvas.scale, w.canvas.offset) == state
    assert not ed.dirty and w.elevation.plot.isVisible()
    w.close()


def main():
    if len(sys.argv) > 2:
        stage, root, images = sys.argv[1:]
        exercise(Path(root), stage, Path(images) if images else None)
        return
    images = sys.argv[1] if len(sys.argv) == 2 else ""
    original = subprocess.check_output(["dconf", "read", "/org/gnome/desktop/interface/color-scheme"],
                                       text=True).strip()
    try:
        desktop("prefer-light")
        with tempfile.TemporaryDirectory() as root:
            for stage in ("fresh", "restart-dark", "restart-light"):
                subprocess.run([sys.executable, "-m", "tools.gnome.exercise_appearance", stage,
                                root, images], check=True, timeout=60)
    finally:
        if original:
            desktop(original)
        else:
            subprocess.run(["gsettings", "reset", SCHEMA, KEY], check=True)
        print("Restored GNOME color-scheme:", original or "default (unset)", flush=True)


if __name__ == "__main__":
    main()

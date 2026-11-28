"""Drive the production Qt window on its real compositor. Launched by verify.sh."""
import hashlib
import json
import os
from pathlib import Path
import platform
import runpy
import sys
import traceback

from PySide6 import __version__ as binding_version
from PySide6.QtCore import QPoint, QPointF, Qt, QTimer, qVersion
from PySide6.QtGui import QColor, QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QFileDialog, QLineEdit

from trackplanner.desktop import MainWindow

HERE = Path(__file__).resolve().parents[2]
SOURCE = HERE / "tests/fixtures/atlas-pair.trackapp"
BOUNDARY = ((-1.219, -.61), (1.219, -.61), (1.219, .61), (-1.219, .61))
CENTER = (-.09028892112384039, -.08931355284777853)
JOINT = (-.0451444605619202, -.0446567764238893)
DIGEST = "81d5a0d8f1c15adf55006d8f1a7a8d593bd0e282cdda27bb50269c3d476f34e4"


def select_file(window, path, action=None):
    """Exercise Open, enter an absolute local path and click the dialog's Open button."""
    (action or window.open_action).trigger()
    dialog = window.findChild(QFileDialog)
    assert QTest.qWaitForWindowExposed(dialog)
    edit = dialog.findChild(QLineEdit, "fileNameEdit")
    dialog.setDirectory(str(path.parent))
    edit.selectAll()
    QTest.keyClicks(edit, path.name)
    buttons = dialog.findChild(QDialogButtonBox)
    button = buttons.button(QDialogButtonBox.StandardButton.Open)
    for _ in range(100):
        if button.isEnabled():
            break
        QTest.qWait(30)
    assert button.isEnabled(), (path, edit.text(), dialog.selectedFiles())
    QTest.mouseClick(button, Qt.MouseButton.LeftButton)
    QTest.qWait(80)
    assert not window.findChildren(QFileDialog)


def check_pixels(canvas, origin, scale, stage):
    """Sample the visible widget raster at independent fixture-derived locations."""
    pixmap = canvas.grab()
    image = pixmap.toImage()
    dpr = pixmap.devicePixelRatio()
    def matches(point, color, radius, tolerance=0):
        x = round((origin.x() + point[0] * scale) * dpr)
        y = round((origin.y() - point[1] * scale) * dpr)
        r = round(radius * dpr)
        rgb = QColor(color).getRgb()[:3]
        return any(max(abs(a-b) for a, b in zip(image.pixelColor(i, j).getRgb(), rgb)) <= tolerance
                   for i in range(max(0, x-r), min(image.width(), x+r+1))
                   for j in range(max(0, y-r), min(image.height(), y+r+1)))

    # After zoom/pan a corner can leave the viewport. The fitted frames check all four.
    if stage in ("open", "resize", "fit"):
        for vertex in BOUNDARY:
            assert matches(vertex, "#53766c", 3), (stage, "boundary", vertex)
    assert matches(JOINT, "#ffab55", 1), (stage, "joint")
    # The hosted centers are one five-inch straight apart. Derive an independent
    # direction from their displacement and probe near both ends of both rails.
    dx, dy = -CENTER[0] / .127, -CENTER[1] / .127
    for x, y in ((0., 0.), CENTER):
        for along in (-.044, .044):
            for across in (-.0045, .0045):
                sample = (x + along*dx - across*dy, y + along*dy + across*dx)
                assert matches(sample, "#263c39", 2, tolerance=40), (stage, "rail", sample)
    for end in (canvas.plan.joints[0].a, canvas.plan.joints[0].b):
        assert max(abs(a-b) for a, b in zip(end.point, JOINT)) < 1e-12
    return pixmap


def exercise(app, output):
    """Compare the real import, navigation and invalid replacements with fixed oracles."""
    window, = [w for w in app.topLevelWidgets() if isinstance(w, MainWindow)]
    assert QTest.qWaitForWindowExposed(window)
    canvas = window.canvas
    select_file(window, SOURCE)
    plan = canvas.plan
    assert plan.boundary == BOUNDARY
    first, second = plan.parts
    assert (first.id, second.id, second.center, second.degrees) == (1, 2, CENTER, 44.68884651157158)
    joint, = plan.joints
    assert (joint.a.part_id, joint.a.index, joint.b.part_id, joint.b.index) == (1, 1, 2, 0)
    assert window.summary.text() == "2 parts · 1 joint"

    def fitted():
        return (QPointF(canvas.width()/2, canvas.height()/2),
                min((canvas.width()-48)/2.438, (canvas.height()-48)/1.22))

    origin, scale = fitted()
    check_pixels(canvas, origin, scale, "open")
    window.resize(860, 600)
    QTest.qWait(180)
    origin, scale = fitted()
    check_pixels(canvas, origin, scale, "resize")
    start, finish = QPoint(265, 215), QPoint(324, 247)
    QTest.mousePress(canvas, Qt.MouseButton.LeftButton, pos=start)
    QTest.mouseMove(canvas, finish)
    QTest.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=finish)
    origin += QPointF(finish - start)
    check_pixels(canvas, origin, scale, "pan")
    anchor = QPointF(canvas.rect().center())
    event = QWheelEvent(anchor, canvas.mapToGlobal(anchor), QPoint(), QPoint(0, 480),
                        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                        Qt.ScrollPhase.ScrollUpdate, False)
    app.sendEvent(canvas, event)
    factor = 1.25**4
    origin = anchor + (origin-anchor)*factor
    check_pixels(canvas, origin, scale*factor, "zoom")
    assert window.grab().save(str(output / "zoom.png"))
    QTest.keyClick(window, Qt.Key.Key_F)
    check_pixels(canvas, *fitted(), "fit")
    assert window.grab().save(str(output / "fit.png"))
    snapshot = canvas.grab().toImage()
    # Real file dialog import failures must preserve both the model and its rendered pixels.
    data = json.loads(SOURCE.read_bytes())
    invalid = [
        ("malformed", None, None, "Invalid JSON"),
        ("version", "version", 4, "version"),
        ("coordinate", "boundary", [[0, 0], [1, "NaN"], [1, 1]], "boundary"),
        ("duplicate", "parts", [data["parts"][0]]*2, "duplicate"),
        ("library", "libraries", ["unknown"], "unknown"),
        ("definition", "parts", [[1, "n-atlas-c80.absent", 0, 0, 0]], "absent"),
        ("part", "connections", [[1, 0, 9, 1]], "part 9"),
        ("connector", "connections", [[1, 5, 2, 0]], "connector 5"),
    ]
    for label, key, value, expected in invalid:
        path = output / f"{label}.trackapp"
        path.write_text(json.dumps({**data, key: value}) if key else "{", encoding="utf-8")
        select_file(window, path)
        assert expected in window.statusBar().currentMessage(), window.statusBar().currentMessage()
        assert canvas.plan is plan and canvas.grab().toImage() == snapshot, label
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == DIGEST
    screen = window.screen()
    report = dict(backend=app.platformName(), desktop=os.getenv("XDG_CURRENT_DESKTOP"),
                  session=os.getenv("XDG_SESSION_TYPE"), screen=screen.name(),
                  screen_dpr=screen.devicePixelRatio(), window_dpr=window.devicePixelRatioF(),
                  python=platform.python_version(), qt=qVersion(), pyside=binding_version,
                  boundary=plan.boundary, parts=len(plan.parts), joints=len(plan.joints),
                  rotated=[second.id, second.center, second.degrees],
                  endpoints=[[end.part_id, end.index, end.point] for end in (joint.a, joint.b)],
                  raster_checks=["open", "resize", "pan", "zoom", "fit"],
                  retained_after_errors=[case[0] for case in invalid], source_sha256=DIGEST)
    assert report["backend"] in ("wayland", "xcb") and "GNOME" in report["desktop"]
    (output / "render.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(report), flush=True)
    window.close()


def main():
    """Schedule verification in the normal event loop and propagate assertion failures."""
    if not __debug__:
        raise RuntimeError("Assertions are required for verification")
    output = Path(sys.argv[1]).resolve()
    app = QApplication(["TrackPlanner"])
    def run():
        try:
            exercise(app, output)
        except BaseException:
            traceback.print_exc()
            app.exit(1)
    QTimer.singleShot(200, run)
    runpy.run_module("trackplanner", run_name="__main__")


if __name__ == "__main__":
    main()

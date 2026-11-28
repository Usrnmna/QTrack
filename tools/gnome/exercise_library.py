"""Two-process GNOME acceptance driver. Each invocation runs the production entry point."""
from contextlib import closing
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import platform
import runpy
import sqlite3
import sys
import traceback

from PySide6 import __version__ as binding_version
from PySide6.QtCore import QPoint, QPointF, Qt, QTimer, qVersion
from PySide6.QtGui import QAction, QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QInputDialog, QLineEdit

from tools.gnome.exercise import HERE, select_file
from trackplanner.desktop import MainWindow

FIXTURES = HERE / "tests/fixtures"
MIXED = FIXTURES / "mixed-junction.trackapp"
PAIR = FIXTURES / "atlas-pair.trackapp"
RENAMED = "Atlas and Kato junction"
LEFT = Qt.MouseButton.LeftButton


def rename(window, name):
    """Type into the production modal rename dialog while its nested event loop runs."""
    def enter():
        dialog = window.findChild(QInputDialog)
        edit = dialog.findChild(QLineEdit)
        edit.selectAll()
        QTest.keyClicks(edit, name)
        QTest.keyClick(edit, Qt.Key.Key_Return)
    QTimer.singleShot(80, enter)
    QTest.mouseClick(window.rename_button, LEFT)


def compare_model(plan, fixture, oracle):
    """Compare independent world positions, saved ID/index pairs and every transform."""
    data = json.loads(fixture.read_bytes())
    assert plan.boundary == tuple(map(tuple, data["boundary"]))
    for part, record in zip(plan.parts, data["parts"], strict=True):
        assert [part.id, part.definition_id, *part.center, part.degrees] == record
        for pt, expected in zip(part.connectors, oracle[part.id]["endpoints"], strict=True):
            assert math.dist(pt, expected) < 1e-12, (part.id, pt, expected)
    for joint, connection in zip(plan.joints, data["connections"], strict=True):
        assert [joint.a.part_id, joint.a.index, joint.b.part_id, joint.b.index] == connection
        for end in (joint.a, joint.b):
            assert math.dist(end.point, oracle[end.part_id]["endpoints"][end.index]) < 1e-12


def rail_samples(segment):
    """Compute both rail positions at three stations from hosted world centerline facts."""
    for t in (.2, .5, .8):
        if "points" in segment:
            (ax, ay), (bx, by) = segment["points"]
            dx, dy = bx-ax, by-ay
            length = math.hypot(dx, dy)
            x, y = ax+t*dx, ay+t*dy
            nx, ny = -dy/length, dx/length
        else:
            angle = segment["start"] + t*(segment["end"]-segment["start"])
            nx, ny = math.cos(angle), math.sin(angle)
            cx, cy = segment["center"]
            x, y = cx+nx*segment["radius"], cy+ny*segment["radius"]
        for offset in (-.0045, .0045):
            yield x+offset*nx, y+offset*ny


def check_frame(canvas, origin, scale, oracle, stage, design=None):
    """Probe boundary, marker and rail pixels using a camera computed outside the viewer."""
    pixmap = canvas.grab()
    image, dpr = pixmap.toImage(), pixmap.devicePixelRatioF()

    def matches(world, color, radius, tolerance):
        x = round((origin.x()+scale*world[0])*dpr)
        y = round((origin.y()-scale*world[1])*dpr)
        rgb = QColor(color).getRgb()[:3]
        return any(max(abs(a-b) for a, b in zip(image.pixelColor(i,j).getRgb(), rgb)) <= tolerance
                   for i in range(max(0,x-radius), min(image.width(),x+radius+1))
                   for j in range(max(0,y-radius), min(image.height(),y+radius+1)))

    if design is None:
        design = json.loads(MIXED.read_bytes())
    if stage in ("reopen", "resize", "fit", "import"):
        for vertex in design["boundary"]:
            assert matches(vertex, "#53766c", 3, 30), (stage, "boundary", vertex)
    for part, index, _, _ in design["connections"]:
        pt = oracle[part]["endpoints"][index]
        assert matches(pt, "#ffab55", 2, 8), (stage, "marker", part)
    for part, record in oracle.items():
        for segment in record["segments"]:
            for pt in rail_samples(segment):
                assert matches(pt, "#263c39", 2, 60), (stage, "rail", part, pt)


def navigate(window, oracle, initial):
    """Exercise resize, pointer pan, zoom shortcut and fit in the exposed window."""
    canvas = window.canvas
    def fitted():
        scale = min((canvas.width()-48)/.76, (canvas.height()-48)/.41)
        return QPointF(canvas.width()/2, canvas.height()/2+.025*scale), scale

    check_frame(canvas, *fitted(), oracle, initial)
    initial_size = canvas.size()
    # Mutter may keep the existing size after a client-side resize request.
    # Wait for an actual compositor configure before sampling the resized canvas.
    window.showMaximized()
    for _ in range(100):
        QTest.qWait(30)
        if canvas.size() != initial_size:
            break
    resized = canvas.size()
    assert resized != initial_size, (initial_size, resized)
    origin, scale = fitted()
    check_frame(canvas, origin, scale, oracle, "resize")
    start, end = QPoint(230, 200), QPoint(246, 212)
    QTest.mousePress(canvas, LEFT, pos=start)
    QTest.mouseMove(canvas, end)
    QTest.mouseRelease(canvas, LEFT, pos=end)
    origin += QPointF(end-start)
    check_frame(canvas, origin, scale, oracle, "pan")
    zoom = next(a for a in window.findChildren(QAction) if a.text() == "Zoom in")
    zoom.trigger()
    anchor = QPointF(canvas.width()/2, canvas.height()/2)
    check_frame(canvas, anchor+(origin-anchor)*1.25, scale*1.25, oracle, "zoom")
    QTest.keyClick(window, Qt.Key.Key_F)
    check_frame(canvas, *fitted(), oracle, "fit")
    return [initial_size.toTuple(), resized.toTuple()]


def check_failures(window, out):
    """Exercise invalid files and commit-time database contention through actual controls."""
    canvas = window.canvas
    plan, frame, title = canvas.plan, canvas.grab().toImage(), window.windowTitle()
    before = window.library.entries()
    data = json.loads(MIXED.read_bytes())
    cases = {"JSON": b"{", "version": dict(data, version=5),
             "duplicate": dict(data, parts=data["parts"]*2),
             "coordinate": dict(data, boundary=[[0,0],[1,0],[0,1e15]]),
             "definition": dict(data, parts=[[1,"n-atlas-c80.absent",0,0,0]]),
             "library": dict(data, libraries=["missing"]),
             "connector": dict(data, connections=[[1,12,2,1]])}

    def preserved(reason):
        assert reason in window.statusBar().currentMessage(), window.statusBar().currentMessage()
        assert canvas.plan is plan and canvas.grab().toImage() == frame
        assert window.windowTitle() == title and window.library.entries() == before
        assert window.listing.topLevelItemCount() == len(before)

    for reason, value in cases.items():
        path = out / f"bad-{reason}.trackapp"
        path.write_bytes(value if isinstance(value, bytes) else json.dumps(value).encode())
        select_file(window, path, window.import_action)
        preserved(reason)
    with closing(sqlite3.connect(window.library.path)) as reader:
        reader.execute("BEGIN")
        reader.execute("SELECT id FROM plans").fetchall()
        rename(window, "Uncommitted name")
        preserved("locked")
        select_file(window, out / MIXED.name, window.import_action)
        preserved("locked")
    return [*cases, "rename commit locked", "import commit locked"]


def exercise(app, out, mode):
    """Drive one launch, save its evidence, and close the production main window."""
    window, = [w for w in app.topLevelWidgets() if isinstance(w, MainWindow)]
    assert QTest.qWaitForWindowExposed(window)
    assert app.platformName() in ("wayland", "xcb") and "GNOME" in os.getenv("XDG_CURRENT_DESKTOP","")
    assert window.library.path.is_relative_to(out.parent / "data")
    oracle = {r["id"]:r for r in json.loads((FIXTURES / "mixed-geometry.json").read_bytes())}
    report = dict(mode=mode, pid=os.getpid(), backend=app.platformName(), monitor=window.screen().name(),
                  session=os.getenv("XDG_SESSION_TYPE"), window_scale=window.devicePixelRatioF(),
                  screen_scale=window.screen().devicePixelRatio(), qt=qVersion(), pyside=binding_version,
                  python=platform.python_version(), sqlite=sqlite3.sqlite_version)
    if mode == "import":
        assert window.listing.topLevelItemCount() == 0
        for fixture in (PAIR, MIXED):
            path = out / fixture.name
            path.write_bytes(fixture.read_bytes())
            select_file(window, path, window.import_action)
            assert path.read_bytes() == fixture.read_bytes()
        rename(window, RENAMED)
    else:
        assert not any((out.parent / "import" / f.name).exists() for f in (PAIR, MIXED))
        assert window.canvas.plan is None and window.listing.topLevelItemCount() == 2
        for name, fixture in ((PAIR.stem, PAIR), (RENAMED, MIXED)):
            item, = window.listing.findItems(name, Qt.MatchFlag.MatchExactly)
            window.listing.setCurrentItem(item)
            QTest.mouseClick(window.reopen_button, LEFT)
            assert window.windowTitle().startswith(name)
            assert item.text(1) == str(len(window.canvas.plan.parts))
            if fixture == PAIR:
                from trackplanner.importer import open_plan
                assert window.canvas.plan == open_plan(PAIR)
    plan = window.canvas.plan
    assert window.summary.text() == "9 parts · 3 joints"
    compare_model(plan, MIXED, oracle)
    report["canvas_sizes"] = navigate(window, oracle, mode)
    assert window.grab().save(str(out / "fit.png"))
    if mode == "import":
        report["preserved_after"] = check_failures(window, out)
    report.update(entries=[(e.name,e.parts) for e in window.library.entries()],
                  fixture_sha256=sha256(MIXED.read_bytes()).hexdigest(), boundary=plan.boundary,
                  transforms=[[p.id,p.definition_id,*p.center,p.degrees] for p in plan.parts],
                  joints=[[[e.part_id,e.index,e.point] for e in (j.a,j.b)] for j in plan.joints],
                  raster_checks=[mode,"resize","pan","zoom","fit"])
    (out/"render.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    window.close()


def main():
    """Enter the real launch path and propagate assertion failures to the systemd unit."""
    if not __debug__:
        raise RuntimeError("Verification requires enabled assertions")
    out, mode = Path(sys.argv[1]).resolve(), sys.argv[2]
    app = QApplication(["TrackPlanner"])
    def run():
        try:
            exercise(app, out, mode)
        except BaseException:
            traceback.print_exc()
            app.exit(1)
    QTimer.singleShot(200, run)
    runpy.run_module("trackplanner", run_name="__main__")


if __name__ == "__main__":
    main()

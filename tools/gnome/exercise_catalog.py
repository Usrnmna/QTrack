"""Exercise the installed scale browser, node menu and unit conversions in the native window."""
from pathlib import Path
import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest

from tools.gnome.exercise_editor import dialog_text, reopen
from tools.gnome.exercise_library import RENAMED


def exercise_catalog(w, out):
    """Use production controls; the second installed process recovers units and the O layout."""
    b = w.browser
    assert w.pages.currentWidget() == b
    if out.name == "catalog-sqlite":
        reopen(w, RENAMED)
        assert len(w.canvas.plan.parts) == 9
        w.catalog_action.setChecked(True)
        w.dock.hide()
        w.resize(1120, 840)
        QTest.qWait(200)
        assert b.tree.topLevelItemCount() == 4
        assert w.grab().save(str(out / "catalog.png"))
        b.scale.setCurrentText("OO")
        b.search.setText("curved point")
        assert b.tree.topLevelItemCount() == 1
        assert b.selected_key() == "ho-hornby.T-C2-L"
        assert w.grab().save(str(out / "curved-points.png"))
        b.search.clear()
        b.scale.setCurrentText("O")
        w.units.setCurrentIndex(w.units.findData("in"))
        b.search.setText("6-12014")
        assert b.tree.currentItem().text(1) == "10 in"
        b.search.clear()
        dialog_text(w.new_action.trigger, "O workshop")
        assert w.panel.scale.currentText() == "O" and w.panel.catalog.count() == 8
        w.panel.catalog.setCurrentIndex(w.panel.catalog.findData("o-lionel-fastrack.S-254"))
        w.panel.place.click()
        c = w.canvas
        QTest.mouseClick(c, Qt.MouseButton.LeftButton, pos=c.world_to_view().map(QPointF()).toPoint())
        first, = c.plan.parts
        QTest.mouseClick(c, Qt.MouseButton.LeftButton,
                         pos=c.world_to_view().map(QPointF(*first.connectors[0])).toPoint())
        w.panel.browse.click()
        assert b.system.scale == "O" and not b.scale.isEnabled()
        b.search.setText("O36 22.5")
        assert b.selected_key() == "o-lionel-fastrack.C-457-23"
        b.end.setCurrentIndex(1)
        b.attach.click()
        assert len(c.plan.parts) == 2 and len(c.plan.joints) == 1
        w.undo_action.trigger()
        assert len(c.plan.parts) == 1
        w.redo_action.trigger()
        w.panel.parts.setCurrentIndex(w.panel.parts.findData("1"))
        p = w.panel
        p.x.setFocus()
        p.x.selectAll()
        QTest.keyClicks(p.x, "1 ft 6 in")
        QTest.keyClick(p.x, Qt.Key.Key_Return)
        p.pose.click()
        for unit, expected in [("mm","457.2"), ("cm","45.72"), ("m","0.4572"),
                               ("in","18"), ("ft","1.5")]:
            w.units.setCurrentIndex(w.units.findData(unit))
            assert p.x.text() == expected
        w.save_action.trigger()
    else:
        assert w.units.currentData() == "ft"
        reopen(w, "O workshop")
    plan = w.canvas.plan
    assert plan.libraries == ("o-lionel-fastrack",)
    assert len(plan.parts) == 2 and math.isclose(plan.parts[0].center[0], .4572)
    j, = plan.joints
    assert (j.a.part_id, j.a.index, j.b.part_id, j.b.index) == (2,1,1,0)
    assert math.dist(j.a.point, j.b.point) < 1e-12
    return dict(scale="O", units=w.units.currentData(), origin_x_m=plan.parts[0].center[0],
                parts=[p.definition_id for p in plan.parts], joint=[2,1,1,0])


def exercise_piko(w, out):
    """Place a right turnout, attach a 7.5° curve and reopen the joint in the fallback process."""
    b, c = w.browser, w.canvas
    if out.name == "piko-sqlite":
        reopen(w, RENAMED)
        assert len(c.plan.parts) == 9
        w.catalog_action.setChecked(True)
        b.scale.setCurrentText("G")
        assert len(list(b.candidates())) == 22 and b.tree.topLevelItemCount() == 5
        w.resize(1220, 820)
        b.search.setText("turnout")
        b.series.setCurrentText("PIKO G-Track")
        w.dock.hide()
        QTest.qWait(200)
        assert w.grab().save(str(out / "turnouts.png"))
        b.search.setText("35229")
        assert b.tree.currentItem().text(1) == "417.69 mm · R 921.54 mm · 22.5°"
        dialog_text(w.new_action.trigger, "PIKO garden")
        p = w.panel
        p.catalog.setCurrentIndex(p.catalog.findData("g-piko.35229"))
        p.place.click()
        QTest.mouseClick(c, Qt.MouseButton.LeftButton, pos=c.world_to_view().map(QPointF()).toPoint())
        first, = c.plan.parts
        QTest.mouseClick(c, Qt.MouseButton.LeftButton,
                         pos=c.world_to_view().map(QPointF(*first.connectors[2])).toPoint())
        p.browse.click()
        assert not b.scale.isEnabled() and len(list(b.candidates())) == p.catalog.count() == 22
        assert all(k.startswith("g-piko.") for k, _ in b.candidates())
        b.search.setText("35214")
        assert b.end.count() == 2
        b.end.setCurrentIndex(1)
        b.attach.click()
        w._pick_node(first.id, 2)
        assert p.catalog.count() == 0
        w.units.setCurrentIndex(w.units.findData("in"))
        w.save_action.trigger()
    else:
        assert w.units.currentData() == "in"
        reopen(w, "PIKO garden")
    assert c.plan.libraries == ("g-piko",)
    assert [p.definition_id for p in c.plan.parts] == ["g-piko.35229", "g-piko.35214"]
    joint, = c.plan.joints
    assert (joint.a.part_id, joint.a.index, joint.b.part_id, joint.b.index) == (2, 1, 1, 2)
    assert math.dist(joint.a.point, joint.b.point) < 1e-12
    return dict(parts=[p.definition_id for p in c.plan.parts], joint=[2, 1, 1, 2],
                gap_m=math.dist(joint.a.point, joint.b.point), units=w.units.currentData())


def exercise_geometry(w, out):
    """Compare O circuit menus and save a mixed G-scale branch, then recover it from JSON."""
    b, c, p = w.browser, w.canvas, w.panel
    if out.name == "geometry-sqlite":
        reopen(w, RENAMED)
        assert len(c.plan.parts) == 9
        w.catalog_action.setChecked(True)
        b.scale.setCurrentText("O")
        w.units.setCurrentIndex(w.units.findData("in"))
        b.search.setText("O72")
        assert b.tree.currentItem().text(1) == "O72 · center radius 36 in"
        for circuit, count in (("3-rail AC",20), ("3-rail DC",10)):
            b.circuit.setCurrentText(circuit)
            assert len(list(b.candidates())) == count
            assert {d.system.electrical_group for _,d in b.candidates()} == {circuit}
            assert p.catalog.count() == count
        w.units.setCurrentIndex(w.units.findData("mm"))
        b.scale.setCurrentText("G")
        b.search.setText("35224")
        assert b.selected_key() == "g-piko.35224"
        dialog_text(w.new_action.trigger, "Garden junction")
        p.catalog.setCurrentIndex(p.catalog.findData("g-piko.35224"))
        p.place.click()
        QTest.mouseClick(c, Qt.MouseButton.LeftButton, pos=c.world_to_view().map(QPointF()).toPoint())
        first, = c.plan.parts
        assert c.fitted
        point = c.world_to_view().map(QPointF(*first.connectors[2])).toPoint()
        QTest.mouseClick(c, Qt.MouseButton.LeftButton, pos=point)
        p.browse.click()
        assert not b.circuit.isEnabled() and b.circuit.currentText() == "2-rail DC"
        assert {k.split(".")[0] for k,_ in b.candidates()} == {"g-piko","g-lgb"}
        assert p.catalog.count() == 49
        b.search.setText("16000")
        assert b.selected_key() == "g-lgb.C-1195-23"
        b.end.setCurrentIndex(1)
        b.attach.click()
        w.grid.click()
        assert w.grid.isChecked() and c.show_grid and c.fitted
        w.resize(1050, 700)
        QTest.qWait(160)
        for part in c.plan.parts:
            for bed in part.beds:
                for pt in bed:
                    pos = c.world_to_view().map(QPointF(*pt))
                    assert min(pos.x(), pos.y(), c.width()-pos.x(), c.height()-pos.y()) >= 23.9
        w.save_action.trigger()
        c.fit_view()
        QTest.qWait(200)
        assert w.grab().save(str(out / "garden-junction.png"))
    else:
        reopen(w, "Garden junction")
        assert w.grid.isChecked() and c.show_grid
    parts = [p.definition_id for p in c.plan.parts]
    assert parts == ["g-piko.35224","g-lgb.C-1195-23"]
    j, = c.plan.joints
    assert (j.a.part_id,j.a.index,j.b.part_id,j.b.index) == (2,1,1,2)
    gap = math.dist(j.a.point,j.b.point)
    assert gap < 1e-12
    return dict(parts=parts, joint=[2,1,1,2], gap_m=gap, grid_m=c.grid_step(), grid=c.show_grid)

"""Drive the elevation workshop controls in two independently launched installed Qt processes."""

import json
from math import isclose

from PySide6.QtCore import QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QMessageBox

from tools.gnome.exercise import select_file
from tools.gnome.exercise_editor import answer, reopen, save_as


NAME = "Garden overpass"


def example():
    """Return a synthetic board with a continuous upper line and independent lower crossing.

    The west approach has two 600 mm sections. The deck is 600 mm and the east
    approach is 1200 mm. Stable connector 1 is the west end of a horizontal straight.
    """
    return dict(
        version=3,
        boundary=[[-1.65, -0.7], [1.65, -0.7], [1.65, 0.7], [-1.65, 0.7]],
        libraries=["g-piko"],
        parts=[
            [1, "g-piko.35208", -1.2, 0, 0],
            [2, "g-piko.35208", -0.6, 0, 0],
            [3, "g-piko.35208", 0, 0, 0],
            [4, "g-piko.35209", 0.9, 0, 0],
            [5, "g-piko.35209", 0, 0, 90],
        ],
        connections=[[1, 0, 2, 1], [2, 0, 3, 1], [3, 0, 4, 1]],
    )


def dialog(trigger, fill):
    """Enter a production modal form and surface validation errors to the test process."""
    errors = []

    def enter():
        form = QApplication.activeModalWidget()
        try:
            fill(form)
            form.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
            if form.result() != QDialog.DialogCode.Accepted:
                raise AssertionError(form.error.text())
        except BaseException as exc:
            errors.append(exc)
            form.reject()

    QTimer.singleShot(60, enter)
    trigger()
    if errors:
        raise errors[0]


def add_profile(panel, name, parts, z0, z1):
    """Select actual catalog routes, then set meter-valued railhead fields through the form."""

    def fill(form):
        form.name.setText(name)
        for key in parts:
            i = next(i for i in range(form.next.count()) if tuple(form.next.itemData(i)) == (key, 1, 0))
            form.next.setCurrentIndex(i)
            form.add.click()
        form.z[0].setValue(z0)
        form.z[1].setValue(z1)

    dialog(panel.new.click, fill)


def asset(panel, kind, values, *, edit=False):
    """Use explicit unit-bearing dimensions in the same add/edit form exposed in the GUI."""

    def fill(form):
        form.kind.setCurrentText(kind)
        for key, text in values.items():
            form.fields[key].setText(text)

    dialog(panel.change.click if edit else panel.add.click, fill)


def exercise_elevation(w, out):
    """Verify signed grades, structural heights, clearance states, exchange and restart."""
    tab = w.elevation
    if out.name == "elevation-sqlite":
        src = out / (NAME + ".trackapp")
        src.write_text(json.dumps(example()))
        select_file(w, src, w.import_action)
        w.edit_action.trigger()
        w.elevation_action.trigger()
        w.dock.hide()
        w.parts_dock.hide()
        w.panel.hide()
        w.resize(1150, 840)
        w.units.setCurrentIndex(w.units.findData("mm"))
        add_profile(tab, "West approach", [1, 2], 0.096, 0.12)
        assert "+2%" in tab.summary.text() and "1200 mm" in tab.summary.text()
        asset(
            tab,
            "Riser",
            dict(station="600 mm", bed="8 mm", base="10 mm", minimum="90 mm", maximum="90 mm"),
        )
        assert "required 90 mm · within range" in tab.assets.item(0).text()

        def verify_support(form):
            for key, text in (("station", "600 mm"), ("bed", "8 mm"), ("base", "10 mm")):
                form.fields[key].setText(text)
            assert form.presets.count() == 2
            form.presets.setCurrentIndex(1)
            form.use_support(1)
            assert form.fields["maximum"].text() == "90"
            form.fields["base"].setText("20 mm")
            assert form.presets.count() == 1
            form.fields["base"].setText("10 mm")

        dialog(tab.add.click, verify_support)
        w.undo_action.trigger()
        assert tab.assets.count() == 1
        add_profile(tab, "Bridge deck", [3], 0.12, 0.12)
        asset(
            tab,
            "Bridge",
            dict(
                station="0",
                span="600 mm",
                width="120 mm",
                bed="5 mm",
                thickness="15 mm",
                envelope="85 mm",
            ),
        )
        assert "clearance unknown" in tab.assets.item(0).text()
        asset(tab, "Pier", dict(station="50 mm", width="60 mm", base="10 mm", maximum="89 mm"))
        assert "required 90 mm · outside range" in tab.assets.item(1).text()
        add_profile(tab, "East approach", [4], 0.12, 0.096)
        assert "-2%" in tab.summary.text()
        add_profile(tab, "Lower line", [5], 0.01, 0.01)
        asset(
            tab,
            "Station platform",
            dict(
                station="100 mm",
                span="300 mm",
                width="60 mm",
                offset="90 mm",
                base="40 mm",
                thickness="10 mm",
                envelope="40 mm",
            ),
        )
        assert "side margin 20 mm" in tab.assets.item(0).text()
        asset(
            tab,
            "Elevated platform",
            dict(station="500 mm", span="200 mm", width="70 mm", bed="2 mm", thickness="4 mm"),
        )
        tab.profiles.setCurrentText("Bridge deck")
        assert "clearance 90 mm · adequate (5 mm)" in tab.assets.item(0).text()
        tab.assets.setCurrentRow(0)
        asset(tab, "Bridge", dict(envelope="95 mm"), edit=True)
        assert "insufficient (-5 mm)" in tab.assets.item(0).text()
        w.undo_action.trigger()
        assert "adequate (5 mm)" in tab.assets.item(0).text()
        w.save_action.trigger()
        assert not w.editor.dirty
        save_as(w, out / "Garden overpass.trackplan", w.native_action)
        answer(QMessageBox.StandardButton.Yes)
        save_as(w, out / "exchange.trackapp", w.export_action)
        assert set(json.loads((out / "exchange.trackapp").read_bytes())) == set(example())
        assert len(json.loads((out / "Garden overpass.trackplan").read_bytes())["profiles"]) == 4
        src.unlink()
        QTest.qWait(160)
        assert w.grab().save(str(out / "workshop.png"))
        # Discover the same part from both surfaces in the already-open elevation project.
        b = w.browser
        w._pick_node(1, 1)
        snapshot = w.canvas.plan
        w.catalog_action.setChecked(True)
        b.tabs.setCurrentIndex(1)
        b.type_buttons["Curved turnouts"].click()
        assert b.gallery.count() == 2 and w.panel.catalog.count() == 2
        b.gallery.setCurrentRow(1)
        selected = b.selected_key()
        assert selected == "g-piko.35225"
        QTest.qWait(120)
        assert w.grab().save(str(out / "type-grid.png"))
        b.tabs.setCurrentIndex(0)
        assert b.selected_key() == selected and len(list(b.candidates())) == 49
        b.tabs.setCurrentIndex(1)
        assert b.selected_key() == selected and w.canvas.plan is snapshot and not w.editor.dirty
        w.catalog_action.setChecked(False)
        assert tab.isVisible()
        w.units.setCurrentIndex(w.units.findData("in"))
    else:
        assert w.browser.tabs.currentIndex() == 1
        reopen(w, NAME)
        assert not (out.parent / "elevation-sqlite" / (NAME + ".trackapp")).exists()
        w.elevation_action.trigger()
        assert w.editor is None and not tab.add.isEnabled()
    assert w.units.currentData() == "in"
    tab.profiles.setCurrentText("West approach")
    assert "+2%" in tab.summary.text()
    # The frozen installed bundles display decimals. Newer editors show equivalent fractions.
    assert any(reading in tab.summary.text() for reading in ("≈15/64 in per ft", "0.24 in per ft"))
    tab.profiles.setCurrentText("Bridge deck")
    assert any(reading in tab.assets.item(0).text() for reading in
               ("clearance ≈3 35/64 in", "clearance 3.543307 in"))
    assert "Approach West approach +2%" in tab.summary.text()
    assert "Departure East approach -2%" in tab.summary.text()
    assert len(w.canvas.plan.joints) == 3
    s, lower, lower_z, gap = tab.analysis[0][1][0]
    assert lower == (5, 0, 1) and isclose(gap, 0.09) and isclose(lower_z, 0.01) and isclose(s, 0.3)
    return dict(
        profiles=[p.name for p in w.canvas.plan.profiles],
        structures=5,
        joints=3,
        grades_percent=[
            p.grade(sum(tab.paths[l][-1][0] for l in p.legs)) for p in w.canvas.plan.profiles
        ],
        gallery_preference=w.browser.tabs.currentIndex() == 1,
        clearance_m=gap,
        station_m=s,
        lower=lower,
        bridge=tab.assets.item(0).text(),
        transitions=tab.summary.text(),
    )

"""Drive actual installed Qt controls after desktop-entry activation in a restricted user service."""
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import sys
import traceback

import PySide6
from PySide6.QtCore import QLibraryInfo, QPointF, qVersion
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from trackplanner import catalog_db
from trackplanner.catalog import active_catalog
from trackplanner.desktop import MainWindow
from trackplanner.editing import quantities
from tools.gnome import exercise as pair
from tools.gnome.exercise_editor import pose, reopen, save_as
from tools.gnome.exercise_library import FIXTURES, MIXED, RENAMED, compare_model, navigate, rename


def snapshot(window):
    """Record persistent IDs, actual model geometry, ordered endpoints, counts and original bytes."""
    plan = window.canvas.plan
    return dict(entries=[asdict(entry) for entry in window.library.entries()],
                id=window.displayed_id, boundary=plan.boundary, quantities=quantities(plan),
                parts=[[p.id, p.definition_id, *p.center, p.degrees, p.connectors] for p in plan.parts],
                joints=[[asdict(j.a), asdict(j.b)] for j in plan.joints],
                original_sha256=sha256(window.library.original(window.displayed_id)).hexdigest())


def exercise():
    """Check the selected release, Qt loader, restriction and workflow before closing its window."""
    app = QApplication.instance()
    try:
        window, = [w for w in app.topLevelWidgets() if isinstance(w, MainWindow)]
        assert QTest.qWaitForWindowExposed(window)
        out = Path(os.environ["TP_VERIFY_OUT"])
        home = out.parent
        mode = out.name
        root = Path(sys.executable).resolve().parents[1]
        release = json.loads((root / "release.json").read_bytes())
        archive_version = os.environ["TP_EXPECT_VERSION"]
        assert release["version"] == root.name == archive_version
        catalog = active_catalog()
        assert catalog.backend == os.environ["TP_EXPECT_CATALOG"]
        assert window.catalog_status.text().endswith(catalog.backend)
        assert not Path(os.environ["TP_MASKED_CHECKOUT"]).joinpath("README.md").exists()
        assert Path(PySide6.__file__).is_relative_to(root) and catalog.path.is_relative_to(root)
        assert Path(os.__file__).is_relative_to(root)
        plugin = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.PluginsPath))
        assert plugin.is_relative_to(root) and (plugin / "platforms/libqwayland.so").is_file()
        assert window.library.path == Path(os.environ["XDG_DATA_HOME"]) / "TrackPlanner/plans.sqlite3"
        desktop = os.environ.get("GIO_LAUNCHED_DESKTOP_FILE")
        if mode == "command":
            assert desktop is None and Path.cwd() == Path("/")
        else:
            assert Path(desktop).name == "org.trackplanner.TrackPlanner.desktop"
            assert str(root.parent / "current/trackplanner") in Path(desktop).read_text()
        assert app.platformName() == "wayland" and "GNOME" in os.environ["XDG_CURRENT_DESKTOP"]
        if catalog.backend == "sqlite":
            assert catalog_db.digest(catalog.path) == release["catalog"]["database_sha256"]
        elif mode in ("missing", "fresh-missing", "again-missing"):
            assert "unable to open" in catalog.diagnostic
        report = dict(pid=os.getpid(), release=archive_version, catalog=catalog.backend,
                      catalog_diagnostic=catalog.diagnostic, catalog_path=str(catalog.path),
                      entry=desktop, python=sys.executable, qt=qVersion(), pyside=PySide6.__version__,
                      plugins=str(plugin), library=str(window.library.path), backend=app.platformName(),
                      screen=window.screen().name(), scale=window.devicePixelRatioF(),
                      proc_restriction=[l for l in Path("/proc/self/status").read_text().splitlines()
                                        if l.startswith(("NoNewPrivs:", "Seccomp:","Seccomp_filters:"))])
        if mode.startswith(("catalog-", "piko-", "geometry-", "elevation-")):
            from tools.gnome.exercise_catalog import exercise_catalog, exercise_geometry, exercise_piko
            from tools.gnome.exercise_elevation import exercise_elevation
            workflow = {"elevation": exercise_elevation, "geometry": exercise_geometry, "piko": exercise_piko,
                        "catalog": exercise_catalog}[mode.partition("-")[0]]
            report["workshop"] = workflow(window, out)
            (out / "result.json").write_text(json.dumps(report, indent=2) + "\n")
            window.close()
            return
        oracle = {r["id"]: r for r in json.loads((FIXTURES / "mixed-geometry.json").read_bytes())}
        if mode == "rc1-save":
            assert not window.library.entries()
            pair.select_file(window, home / "sources" / MIXED.name, window.import_action)
            compare_model(window.canvas.plan, MIXED, oracle)
            rename(window, RENAMED)
            window.units.setCurrentIndex(window.units.findData("m"))
        elif mode in ("first", "fresh-file", "fresh-missing"):
            inputs = home / ("sources" if mode == "first" else mode + "-inputs")
            assert not window.library.entries()
            pair.select_file(window, inputs / pair.SOURCE.name)
            plan = window.canvas.plan
            assert plan.boundary == pair.BOUNDARY and len(plan.parts) == 2
            assert plan.parts[1].degrees == 44.68884651157158 and plan.parts[1].center == pair.CENTER
            c = window.canvas
            pair.check_pixels(c, QPointF(c.width()/2, c.height()/2),
                              min((c.width()-48)/2.438, (c.height()-48)/1.22), "open")
            report["straight_pair"] = [asdict(plan.joints[0]), plan.parts[1].degrees, plan.boundary]
            pair.select_file(window, inputs / MIXED.name, window.import_action)
            compare_model(window.canvas.plan, MIXED, oracle)
            rename(window, RENAMED)
        else:
            assert not (home / "sources").exists()
            reopen(window, RENAMED)
            previous = {"rc2-sqlite":"rc1-save", "rc2-file":"rc1-save",
                        "milestone-1-sqlite":"first", "milestone-1-file":"first",
                        "qtrack-sqlite":"first", "qtrack-file":"first", "failed":"first", "upgrade":"first", "disabled":"upgrade",
                        "missing":"disabled", "restored":"missing", "backup":"restored", "command":"restored",
                        "again-file":"fresh-file", "again-missing":"fresh-missing"}[mode]
            before = json.loads((home / previous / "result.json").read_bytes())["saved"]
            assert json.loads(json.dumps(snapshot(window))) == before
        if mode in ("rc1-save", "first", "upgrade", "disabled", "missing", "fresh-file", "fresh-missing"):
            if mode in ("disabled", "missing"):
                pair.select_file(window, home / "upgrade/exchanged.trackapp")
                assert window.editor is None and len(window.canvas.plan.joints) == 3
                reopen(window, RENAMED)
            window.edit_action.trigger()
            if mode != "rc1-save":
                assert window.panel.catalog.count() == 6
            # Translate the turnout group by an exact, independently checked amount.
            original = window.canvas.plan
            selected = original.parts[2]
            pose(window.panel, 3, round(selected.center[0]+.01, 6), selected.center[1], selected.degrees)
            updated = window.canvas.plan
            for a, b in zip(original.parts, updated.parts, strict=True):
                delta = .01 if a.id in (3, 8) else 0
                assert abs(a.center[0]+delta-b.center[0]) < 1e-12 and abs(a.center[1]-b.center[1]) < 1e-12
            window.undo_action.trigger()
            assert window.canvas.plan == original
            window.redo_action.trigger()
            assert window.canvas.plan == updated
            window.save_action.trigger()
            assert not window.editor.dirty
        if mode.startswith("milestone-1-"):
            # Only the test controls are mounted. The application runs from the installed bundle.
            import unittest
            from tests.test_track_inspection import InspectionDesktopTests
            suite = unittest.defaultTestLoader.loadTestsFromTestCase(InspectionDesktopTests)
            with (out / "milestone-tests.log").open("w") as stream:
                result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
            assert result.testsRun and result.wasSuccessful(), out / "milestone-tests.log"
            report["milestone_ui_tests"] = result.testsRun
            assert json.loads(json.dumps(snapshot(window))) == before
        if mode.startswith(("qtrack-", "milestone-1-", "rc2-")):
            assert app.applicationDisplayName() == "QTrack"
            assert window.windowTitle() == f"{RENAMED} — QTrack"
            report["title"] = window.windowTitle()
        report["saved"] = snapshot(window)
        if mode in ("rc1-save", "rc2-sqlite", "rc2-file"):
            assert window.units.currentData() == "m"
            with sqlite3.connect(f"{window.library.path.as_uri()}?mode=ro", uri=True) as db:
                (revision,) = db.execute("SELECT content FROM revisions WHERE id=?",
                                         (window.displayed_id,)).fetchone()
            report["revision_sha256"] = sha256(revision).hexdigest()
            assert report["revision_sha256"] != report["saved"]["original_sha256"]
            if mode.startswith("rc2-"):
                baseline = json.loads((home / "rc1-save/result.json").read_bytes())
                assert report["revision_sha256"] == baseline["revision_sha256"]
        if mode == "upgrade":
            save_as(window, out / "recovered.trackapp", window.backup_action)
            assert sha256((out / "recovered.trackapp").read_bytes()).hexdigest() == report["saved"]["original_sha256"]
            save_as(window, out / "exchanged.trackapp", window.export_action)
            saved = window.canvas.plan
            pair.select_file(window, out / "exchanged.trackapp")
            assert window.editor is None and window.canvas.plan == saved
            # The turnout and its attached straight have each moved twice by +0.01 m.
            for key in (3, 8):
                item = oracle[key]
                points = list(item["endpoints"])
                for segment in item["segments"]:
                    points.extend(segment.get("points", []))
                    if "center" in segment:
                        points.append(segment["center"])
                for point in points:
                    point[0] += .02
            report["raster_sizes"] = navigate(window, oracle, "reopen")
            assert window.grab().save(str(out / "fit.png"))
        (out / "result.json").write_text(json.dumps(report, indent=2) + "\n")
        window.close()
    except BaseException:
        traceback.print_exc()
        app.exit(1)

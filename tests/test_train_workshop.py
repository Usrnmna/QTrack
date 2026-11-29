"""Independent switching-yard expectations. Dimensions and stations are in model metres."""

import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from PySide6.QtWidgets import QApplication

from trackplanner import elevation
from trackplanner.desktop import MainWindow
from trackplanner.editing import EditFailure, Editor, empty_layout, serialize
from trackplanner.importer import ImportFailure, open_plan, parse_plan

EXAMPLES = Path(__file__).resolve().parents[1] / "docs/examples"
YARD = EXAMPLES / "switching-yard.trackplan"
THROUGH = ((4, 1, 0), (3, 1, 0), (2, 1, 0), (1, 0, 1), (5, 1, 0), (6, 1, 0), (7, 1, 0))
BRANCH = ((4, 1, 0), (3, 1, 0), (2, 1, 0), (1, 0, 2), (8, 1, 0), (9, 1, 0))
SIDING = BRANCH[-2:]


class RosterTests(unittest.TestCase):
    def test_native_fixture_lengths_and_legacy_default(self):
        from trackplanner.trains import default_train

        plan = open_plan(YARD)
        short, long = plan.trains
        self.assertEqual([short.length, long.length], [0.2, 0.3])
        self.assertEqual([short.height, long.height], [0.085, 0.095])
        self.assertAlmostEqual(
            elevation.route_distances(plan, SIDING, elevation.directed_paths(plan))[0],
            0.254,
        )
        self.assertEqual(parse_plan(serialize(plan)), plan)
        with self.assertRaisesRegex(EditFailure, "native"):
            serialize(plan, flat=True)
        legacy = parse_plan(serialize(empty_layout()))
        self.assertFalse(legacy.trains)
        self.assertGreater(default_train(0.009).length, 0)
        self.assertGreater(default_train(0.045).length, default_train(0.009).length)

    def test_invalid_rosters_fail_import(self):
        record = json.loads(YARD.read_text())
        for key, value in [
            ("vehicles", []),
            ("width", -1),
            ("height", True),
            ("name", ""),
        ]:
            with self.subTest(key=key), self.assertRaises(ImportFailure):
                parse_plan(
                    json.dumps(
                        dict(record, trains=[dict(record["trains"][0], **{key: value})])
                    ).encode()
                )


class RouteTests(unittest.TestCase):
    def test_points_select_one_route_in_both_directions(self):
        from trackplanner.train_routes import Railway, reverse

        railway = Railway(open_plan(YARD))
        for choice, expected in enumerate((THROUGH, BRANCH)):
            railway.set_points(1, choice)
            self.assertEqual(railway.walk(expected[0]), expected)
            backward = tuple(reverse(leg) for leg in reversed(expected))
            self.assertEqual(railway.walk(backward[0]), backward)
            inactive = (5, 0, 1) if choice else (8, 0, 1)
            self.assertIsNone(railway.next(inactive))
        self.assertEqual(len(railway.plan.joints), 8)

    def test_diamond_only_continues_across_its_own_road(self):
        from trackplanner.train_routes import Railway

        ed = Editor(empty_layout())
        ed.place("n-atlas-c80.S-127", (0, 0))
        ed.attach("n-atlas-c80.X-90", 2, (1, 0))
        railway = Railway(ed.plan)
        self.assertFalse(railway.turnouts)
        self.assertEqual(railway.walk((1, 1, 0)), ((1, 1, 0), (2, 2, 3)))


class FitTests(unittest.TestCase):
    def test_full_precision_fit_and_radius_limits(self):
        from trackplanner.train_checks import check_train
        from trackplanner.train_routes import Railway

        ed = Editor(open_plan(YARD))
        ed.place("n-atlas-c80.C-248-30", (0, 0.22))
        rail = Railway(ed.plan)
        short, long = ed.plan.trains
        for train, margin in [
            (short, 0.054),
            (long, -0.046),
            (replace(short, vehicles=(0.254,)), 0),
            (replace(short, vehicles=(0.25400001,)), -0.00000001),
        ]:
            results = check_train(rail, SIDING, train, ed.definitions)
            fit = results[0]
            self.assertAlmostEqual(fit.margin, margin)
            self.assertEqual(fit.parts, (8, 9))
            self.assertEqual(fit.failed, margin < 0)
        for radius, expected in [
            (0.2, 0.04765),
            (0.24765, 0),
            (0.3, -0.05235),
            (None, None),
        ]:
            results = check_train(
                rail, SIDING, replace(short, radius=radius), ed.definitions
            )
            curve = next(r for r in results if r.parts == (10,))
            if expected is None:
                self.assertIsNone(curve.margin)
                self.assertIn("minimum radius", curve.missing)
            else:
                self.assertAlmostEqual(curve.margin, expected)




class TrainDesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.w = MainWindow(Path(tmp.name))
        self.addCleanup(self.w.deleteLater)
        self.addCleanup(self.w.hide)
        self.w.show()
        self.w.open_file(str(YARD))
        self.w.copy_action.trigger()
        self.w.units.setCurrentIndex(self.w.units.findData("mm"))
        self.app.processEvents()

    def open_siding(self):
        dock = self.w.trains
        dock.action.trigger()
        dock.start.setCurrentText("Track 8 · 1 → 0")
        return dock

    def test_check_switch_locate_and_turnout_controls(self):
        dock = self.open_siding()
        editor = self.w.editor
        snapshot, history = editor.plan, (editor.can_undo, editor.can_redo)
        self.assertIn("54 mm spare", dock.results.item(0).text())
        dock.train.setCurrentIndex(1)
        self.assertIn("46 mm shortfall", dock.results.item(0).text())
        dock.locate.click()
        self.assertEqual(self.w.canvas.selected, 8)
        dock.branch.setCurrentIndex(1)
        self.assertEqual(dock.rail.walk(THROUGH[0]), BRANCH)
        self.assertIs(editor.plan, snapshot)
        self.assertEqual(history, (editor.can_undo, editor.can_redo))

    def test_preview_cancel_apply_undo_redo(self):
        from PySide6.QtWidgets import QDialogButtonBox

        from trackplanner.train_panel import ExtensionDialog

        dock = self.open_siding()
        dock.train.setCurrentIndex(1)
        snapshot = self.w.editor.plan
        for accept in (False, True):
            dock.end.setCurrentText("Track 9 · 1 → 0")
            dock.repair.click()
            dialog = next(
                d for d in self.w.findChildren(ExtensionDialog) if d.isVisible()
            )
            self.assertIn("81 mm spare", dialog.summary.text())
            self.assertIn("9[0]", dialog.summary.text())
            button = (
                QDialogButtonBox.StandardButton.Ok
                if accept
                else QDialogButtonBox.StandardButton.Cancel
            )
            dialog.buttons.button(button).click()
            self.app.processEvents()
            if not accept:
                self.assertIs(self.w.editor.plan, snapshot)
                self.assertFalse(self.w.editor.can_undo)
        repaired = self.w.editor.plan
        self.assertEqual(len(repaired.parts), 10)
        self.assertEqual(repaired.joints[-1].b.part_id, 9)
        self.assertAlmostEqual(dock.rows[0].available, 0.381)
        self.assertIn("81 mm spare", dock.results.item(0).text())
        self.w.undo_action.trigger()
        self.assertIs(self.w.editor.plan, snapshot)
        self.assertIn("46 mm shortfall", dock.results.item(0).text())
        self.w.redo_action.trigger()
        self.assertIs(self.w.editor.plan, repaired)


class ExtensionTests(unittest.TestCase):
    def test_blocked_board_and_obstruction_and_known_grade(self):
        from trackplanner.train_checks import extend_siding

        ed = Editor(open_plan(YARD))
        ed.set_board(((-0.5, -0.3), (0.335, -0.3), (0.335, 0.3), (-0.5, 0.3)), ())
        with self.assertRaisesRegex(EditFailure, "board"):
            extend_siding(ed, SIDING)
        ed.undo()
        draft = extend_siding(ed, SIDING)
        ed.place("n-atlas-c80.S-127", draft.parts[-1].center, draft.parts[-1].degrees)
        with self.assertRaisesRegex(EditFailure, "trackbed"):
            extend_siding(ed, SIDING)
        ed.undo()
        ed.set_profiles([elevation.Profile("Grade", SIDING, 0, 0.00508)])
        draft = extend_siding(ed, SIDING)
        self.assertAlmostEqual(draft.profiles[-1].start_z, 0.00508)
        self.assertAlmostEqual(draft.profiles[-1].end_z, 0.00762)


class ClearanceTests(unittest.TestCase):
    def test_freehand_limit_and_actual_overpass_heights(self):
        from trackplanner.flex import Flex
        from trackplanner.train_checks import check_train
        from trackplanner.train_routes import Railway

        ed = Editor(open_plan(EXAMPLES / "garden-overpass.trackplan"))
        key = ed.place_flex(
            "g-piko.35208",
            (1.0, 0.4),
            0,
            Flex("freehand", (0.1, 0, 0.2, 0.05, 0.3, 0.15)),
        )
        short, long = open_plan(YARD).trains
        for train, flex_spare, gap in [
            (short, 0.05, 0.005),
            (long, -0.05, -0.005),
            (replace(short, radius=0.3, height=0.09), 0, 0),
            (replace(short, radius=None, height=None), None, None),
        ]:
            rows = check_train(Railway(ed.plan), (), train, ed.definitions)
            flex = next(r for r in rows if r.parts == (key,))
            self.assertEqual(flex.point, (1.0, 0.4))
            bridge = next(r for r in rows if r.kind == "Under bridge")
            for row, expected in ((flex, flex_spare), (bridge, gap)):
                if expected is None:
                    self.assertIsNone(row.margin)
                    self.assertTrue(row.missing)
                else:
                    self.assertAlmostEqual(row.margin, expected)
                    self.assertEqual(row.failed, expected < 0)
        plan = replace(ed.plan, profiles=ed.plan.profiles[:-1])
        unknown = next(
            r
            for r in check_train(Railway(plan), (), short, ed.definitions)
            if r.kind == "Under bridge"
        )
        self.assertIn("lower railhead", unknown.missing)
        deck = plan.profiles[1]
        deck = replace(deck, structures=(replace(deck.structures[0], thickness=None),))
        missing = replace(
            ed.plan, profiles=(plan.profiles[0], deck, *ed.plan.profiles[2:])
        )
        row = next(
            r
            for r in check_train(Railway(missing), (), short, ed.definitions)
            if r.kind == "Under bridge"
        )
        self.assertIn("thickness", row.missing)

    def test_curved_platform_uses_inside_and_outside_vehicle_sweep(self):
        from trackplanner.flex import Flex
        from trackplanner.train_checks import check_train
        from trackplanner.train_routes import Railway

        ed = Editor(empty_layout())
        ed.place_flex("n-atlas-c80.S-127", (0, 0), 0, Flex("arc", (0.3, 90)))
        train = replace(
            open_plan(YARD).trains[0], vehicles=(0.15,), wheelbase=0.12, width=0.02
        )
        # 13 mm rail-center to edge would clear half-width (10 mm) on tangent.
        for offset, want in [(0.023, -0.003061230866), (-0.023, -0.000055)]:
            platform = elevation.Structure("Station platform", 0.01, 0.1, 0.02, offset)
            ed.set_profiles(
                (elevation.Profile("Platform", ((1, 0, 1),), 0, 0, (platform,)),)
            )
            rows = check_train(Railway(ed.plan), (), train, ed.definitions)
            row = next(r for r in rows if r.kind == "Platform side")
            if offset > 0:
                self.assertAlmostEqual(row.margin, want, places=9)
            else:
                import math

                outer = math.hypot(math.sqrt(0.3**2 - 0.06**2) + 0.01, 0.075) - 0.3
                self.assertAlmostEqual(row.margin, 0.013 - outer)
            self.assertTrue(row.failed)
        rows = check_train(
            Railway(ed.plan), (), replace(train, wheelbase=None), ed.definitions
        )
        self.assertIn(
            "pivot spacing", next(r for r in rows if r.kind == "Platform side").missing
        )


class RosterControlTests(unittest.TestCase):
    def test_default_to_saved_measured_profile(self):
        from trackplanner.train_panel import TrainDialog

        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as directory:
            w = MainWindow(Path(directory))
            self.addCleanup(w.deleteLater)
            w.show()
            self.addCleanup(w.hide)
            w.open_file(str(EXAMPLES / "garden-overpass.trackplan"))
            w.copy_action.trigger()
            dock = w.trains
            dock.action.trigger()
            self.assertIn("Estimated", dock.train.currentText())
            snapshot = w.editor.plan
            dock.edit_train.click()
            dialog = next(d for d in w.findChildren(TrainDialog) if d.isVisible())
            dialog.name.setText("Clearance car")
            dialog.height.setText("95 mm")
            dialog.source.setText("Synthetic acceptance dimensions")
            dialog.save.click()
            app.processEvents()
            self.assertEqual(w.editor.plan.trains[0].height, 0.095)
            self.assertTrue(w.editor.dirty)
            bridge = next(r for r in dock.rows if r.kind == "Under bridge")
            self.assertAlmostEqual(bridge.margin, -0.005)
            self.assertEqual(parse_plan(serialize(w.editor.plan)), w.editor.plan)
            w.undo_action.trigger()
            self.assertIs(w.editor.plan, snapshot)


class ShuntingTests(unittest.TestCase):
    def test_points_locked_until_tail_clears_and_parked_car_stays(self):
        from trackplanner.shunting import Session
        from trackplanner.train_routes import Railway

        plan = open_plan(YARD)
        s = Session(Railway(plan), plan.trains[0], (7, 0, 1))
        s.move(0.27)
        self.assertIn(1, s.occupied())
        with self.assertRaisesRegex(ValueError, "occupied"):
            s.throw(1, 1)
        self.assertLess(s.move(2), 2)
        self.assertEqual(s.occupied(), {3, 4})
        s.throw(1, 1)
        s.move(-2)
        self.assertEqual(s.occupied(), {8, 9})
        s.uncouple()
        parked = dict(s.parked)
        self.assertEqual(s.sections(parked[1]), {9})
        s.move(2)
        self.assertEqual(s.occupied(), {4, 9})
        self.assertEqual(parked, s.parked)
        with self.assertRaisesRegex(ValueError, "coupler"):
            s.couple()
        s.move(-2)
        s.couple()
        self.assertEqual(s.occupied(), {8, 9})
        self.assertFalse(s.parked)
        s.move(2)
        self.assertEqual(s.occupied(), {3, 4})

    def test_insufficient_start_and_three_vehicle_lengths(self):
        from trackplanner.shunting import Session
        from trackplanner.train_routes import Railway

        plan = open_plan(YARD)
        train = replace(plan.trains[0], vehicles=(0.08, 0.075, 0.045))
        with self.assertRaisesRegex(ValueError, "room"):
            Session(Railway(plan), train, (9, 1, 0))
        s = Session(Railway(plan), train, (7, 0, 1))
        s.uncouple()
        s.uncouple()
        self.assertEqual(set(s.parked), {1, 2})
        self.assertAlmostEqual(sum(hi - lo for _, lo, hi in s.parked[2]), 0.045)
        s.couple()
        s.couple()
        self.assertFalse(s.parked)


class DriveControlTests(unittest.TestCase):
    def test_complete_switching_move(self):
        from PySide6.QtTest import QTest

        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as directory:
            w = MainWindow(Path(directory))
            self.addCleanup(w.deleteLater)
            self.addCleanup(w.hide)
            w.show()
            w.open_file(str(YARD))
            w.trains.action.trigger()
            dock = w.trains
            dock.tabs.setCurrentIndex(1)
            drive = dock.drive
            drive.start.setCurrentText("Track 7 · 0 → 1")
            drive.place.click()
            session = drive.session
            self.assertEqual(session.occupied(), {6, 7})
            drive.run.click()
            QTest.qWait(150)
            drive.stop.click()
            self.assertFalse(drive.timer.isActive())
            self.assertGreater(session.body[0][1], 0)
            for _ in range(8):
                drive.step.click()
            self.assertEqual(session.occupied(), {3, 4})
            dock.branch.setCurrentIndex(1)
            drive.direction.setCurrentIndex(1)
            for _ in range(8):
                drive.step.click()
            self.assertEqual(session.occupied(), {8, 9})
            drive.detach.click()
            parked = dict(session.parked)
            drive.direction.setCurrentIndex(0)
            for _ in range(8):
                drive.step.click()
            self.assertEqual(session.occupied(), {4, 9})
            self.assertEqual(session.parked, parked)
            self.assertIn("Car 1 · parked", drive.status.text())
            self.assertEqual(len(w.canvas.vehicle_traces), 2)
            drive.direction.setCurrentIndex(1)
            for _ in range(8):
                drive.step.click()
            drive.attach.click()
            self.assertFalse(session.parked)
            w.open_file(str(EXAMPLES / "garden-overpass.trackplan"))
            app.processEvents()
            self.assertIsNone(drive.session)
            self.assertFalse(w.canvas.vehicle_traces)

    def test_hidden_dock_session_invalidated_by_geometry_edit(self):
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as directory:
            w = MainWindow(Path(directory))
            self.addCleanup(w.deleteLater)
            self.addCleanup(w.hide)
            w.show()
            w.open_file(str(YARD))
            w.copy_action.trigger()
            w.trains.action.trigger()
            drive = w.trains.drive
            drive.start.setCurrentText("Track 7 · 0 → 1")
            drive.place.click()
            w.trains.hide()
            w.command(w.editor.place, "n-atlas-c80.S-127", (0.2, 0.2))
            app.processEvents()
            self.assertFalse(w.canvas.vehicle_traces)
            self.assertIsNone(drive.session)

"""Run native pointer and Shift gestures in a disposable GNOME Wayland session.

Invoke with the project interpreter as a module. The host needs gnome-shell,
dbus-run-session and Ubuntu's Python GObject bindings. No input targets the
logged-in user's desktop. QtTest is used only to wait for native events.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from time import monotonic, sleep


def walkthrough(directory, compositor_pid):
    """Drive the private compositor's virtual devices and inspect the resulting editor state."""
    from PySide6.QtCore import QPoint, QPointF
    from PySide6.QtGui import QCursor
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    from trackplanner.desktop import MainWindow
    from trackplanner.editing import empty_layout

    # Gio supplies typed D-Bus arguments for the compositor's unsigned keyboard symbols.
    sys.path.append("/usr/lib/python3/dist-packages")
    from gi.repository import Gio, GLib
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    service = "org.gnome.Mutter.RemoteDesktop"

    def call(path, interface, method, signature=None, values=()):
        args = GLib.Variant(signature, values) if signature else None
        return bus.call_sync(service, path, interface, method, args, None,
                             Gio.DBusCallFlags.NONE, 5000, None).unpack()

    app = QApplication([])
    window = MainWindow(directory / "plans")
    window.showFullScreen()
    assert QTest.qWaitForWindowExposed(window)
    QTest.qWait(1200)
    owner_pid, = bus.call_sync(
        "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
        "GetConnectionUnixProcessID", GLib.Variant("(s)", (service,)), None,
        Gio.DBusCallFlags.NONE, 5000, None).unpack()
    if owner_pid != compositor_pid:
        raise RuntimeError("The input service belongs to a different compositor.")
    canvas, browser = window.canvas, window.browser
    path, = call("/org/gnome/Mutter/RemoteDesktop", service, "CreateSession")

    def send(method, signature=None, *values):
        call(path, service + ".Session", method, signature, values)
        QTest.qWait(100)

    def motion(destination):
        delta = destination - QCursor.pos()
        send("NotifyPointerMotionRelative", "(dd)", float(delta.x()), float(delta.y()))
        assert (QCursor.pos() - destination).manhattanLength() <= 2

    def button(pressed):
        send("NotifyPointerButton", "(ib)", 272, pressed)

    def shift(pressed):
        send("NotifyKeyboardKeysym", "(ub)", 0xffe1, pressed)

    def key(symbol, *, control=False):
        """Send one keysym with an optional held Control through the private Wayland seat."""
        if control:
            send("NotifyKeyboardKeysym", "(ub)", 0xffe3, True)
        send("NotifyKeyboardKeysym", "(ub)", symbol, True)
        send("NotifyKeyboardKeysym", "(ub)", symbol, False)
        if control:
            send("NotifyKeyboardKeysym", "(ub)", 0xffe3, False)

    def click(widget):
        motion(widget.mapToGlobal(widget.rect().center()))
        button(True)
        button(False)

    def screen(point):
        return canvas.mapToGlobal(canvas.world_to_view().map(QPointF(*point)).toPoint())

    def begin(destination):
        source = browser.gallery if browser.tabs.currentIndex() else browser.tree
        item = source.currentItem()
        source.scrollToItem(item)
        QTest.qWait(80)
        visible = source.visualItemRect(item).intersected(source.viewport().rect())
        motion(source.viewport().mapToGlobal(visible.center()))
        button(True)
        motion(destination)
        assert canvas.drop_preview

    def counts(parts, joints):
        assert (len(canvas.plan.parts), len(canvas.plan.joints)) == (parts, joints)

    def bypass():
        """Press/release Shift without moving the pointer; hold it through the final drop."""
        assert canvas.proposed_joints
        shift(True)
        assert canvas.drop_preview and not canvas.proposed_joints
        shift(False)
        assert canvas.proposed_joints
        shift(True)
        assert canvas.drop_preview and not canvas.proposed_joints
        button(False)
        shift(False)
        assert window.snap.isChecked() and canvas.drop_preview is None

    send("Start")
    try:
        # Hotplug a keyboard and pointer on the headless seat before measuring user gestures.
        shift(True)
        shift(False)
        send("NotifyPointerMotionRelative", "(dd)", -5000., -5000.)
        send("NotifyPointerMotionRelative", "(dd)", 200., 250.)
        begin(canvas.mapToGlobal(canvas.rect().center()))
        button(False)
        counts(1, 0)
        begin(screen(canvas.plan.parts[0].connectors[1]))
        button(False)
        counts(2, 1)
        window.undo_action.trigger()
        counts(1, 0)
        print("PASS first-launch list drops and Undo", flush=True)

        begin(screen(canvas.plan.parts[0].connectors[1]) + QPoint(-3, 0))
        bypass()
        counts(2, 0)
        window.undo_action.trigger()
        print("PASS list Shift transitions and unjoined drop", flush=True)

        article = browser.selected_key()
        browser.search.setText(browser.definitions[article].number)
        browser.tabs.setCurrentIndex(1)
        for _ in range(3):
            if browser.selected_key():
                break
            browser._enter(browser.gallery.item(0))
        assert browser.selected_key() == article
        QTest.qWait(100)
        begin(screen(canvas.plan.parts[0].connectors[1]) + QPoint(-3, 0))
        bypass()
        counts(2, 0)
        window.undo_action.trigger()
        print("PASS Type grid Shift transitions and unjoined drop", flush=True)

        window.command(window.editor.place, article, (.3, .12))
        window.command(window.editor.attach, article, 0, (2, 1))
        window.clear_track_selection()
        QTest.qWait(100)
        motion(screen(canvas.plan.parts[2].connectors[1]))
        button(True)
        motion(screen(canvas.plan.parts[0].connectors[1]) + QPoint(-3, 0))
        bypass()
        counts(3, 1)
        print("PASS placed group Shift transitions, internal joint preserved", flush=True)

        # A second fresh plan uses the four indexed Hornby curved-turnout connectors.
        window._display(empty_layout(), "Hornby branch", None)
        window.start_edit(pristine=True)
        window.catalog_action.setChecked(True)
        browser.tabs.setCurrentIndex(0)
        browser.go_home()
        browser.search.setText("R600")
        QTest.qWait(200)
        canvas.zoom(1.5)
        # Leave enough space to the left of connector 1 to show the complete curved article.
        begin(canvas.mapToGlobal(QPoint(canvas.width() * 4 // 5, canvas.height() // 2)))
        button(False)
        key(ord("s"), control=True)
        base = canvas.plan
        counts(1, 0)
        assert not window.editor.dirty
        browser.search.setText("R8074")
        assert browser.selected_key() == "ho-hornby.T-C2-L"
        click(browser.end)
        key(0xff57)  # End chooses the numbered branch exit, index 3.
        key(0xff0d)  # Return
        assert browser.end.currentIndex() == 3
        target = screen(base.parts[0].connectors[1])
        for cancel in (True, False):
            begin(target)
            left = canvas.drop_preview[0]
            assert left.definition_id == "ho-hornby.T-C2-L"
            key(ord("h"))
            right = canvas.drop_preview[0]
            assert right.definition_id == "ho-hornby.T-C2-R" and right.beds != left.beds
            assert browser.displayed_article == right.definition_id and "R8075" in browser.details.text()
            joint, = canvas.proposed_joints
            assert (joint.a.part_id, joint.a.index, joint.b.part_id, joint.b.index) == (2, 3, 1, 1)
            key(ord("h"))
            assert canvas.drop_preview[0] == left
            key(ord("h"))
            motion(target + QPoint(1, 0))
            assert canvas.drop_preview[0] == right
            if cancel:
                key(0xff1b)  # Escape
            elif filename := os.environ.get("QTRACK_HANDED_SCREENSHOT"):
                assert window.grab().save(filename)
            button(False)
            if cancel:
                assert canvas.plan is base and not window.editor.dirty
                key(ord("z"), control=True)
                counts(0, 0)
                window.redo_action.trigger()
                assert canvas.plan is base and not window.editor.dirty
        counts(2, 1)
        assert canvas.plan.parts[-1] == right and canvas.plan.joints == (joint,)
        key(ord("z"), control=True)
        assert canvas.plan is base and not window.editor.dirty
        window.redo_action.trigger()
        key(ord("s"), control=True)
        assert not window.editor.dirty
        window.dock.show()
        QTest.qWait(200)
        click(window.reopen_button)
        assert window.editor is None
        assert canvas.plan.parts[-1].definition_id == "ho-hornby.T-C2-R"
        assert canvas.plan.joints == (joint,)
        print("PASS R8074 ↔ R8075, indexed branch 3 → 1, cancel, one Ctrl+Z, Redo, Save and reopen", flush=True)
    finally:
        send("Stop")
        window.hide()
        app.processEvents()


def private_session():
    """Run only on the private bus and display created by the outer invocation."""
    directory = Path(os.environ["XDG_RUNTIME_DIR"])
    socket = directory / "qtrack-input-test"
    with (directory / "compositor.log").open("w+") as log:
        compositor = subprocess.Popen([
            "gnome-shell", "--wayland", "--headless", "--no-x11", "--virtual-monitor", "1440x1080",
            "--wayland-display", socket.name,
        ], stdout=log, stderr=log)
        try:
            deadline = monotonic() + 20
            while not socket.exists():
                if compositor.poll() is not None or monotonic() >= deadline:
                    log.seek(0)
                    raise RuntimeError(log.read())
                sleep(.1)
            os.environ.update(WAYLAND_DISPLAY=socket.name, QT_QPA_PLATFORM="wayland")
            walkthrough(directory, compositor.pid)
        finally:
            compositor.terminate()
            compositor.wait(timeout=10)


def main():
    """Launch private services with disposable settings, library, D-Bus bus and Wayland socket."""
    with tempfile.TemporaryDirectory(prefix="qtrack-input-") as directory:
        env = os.environ.copy()
        for key in ("DISPLAY", "WAYLAND_DISPLAY", "DBUS_SESSION_BUS_ADDRESS", "AT_SPI_BUS_ADDRESS"):
            env.pop(key, None)
        for key in ("CONFIG", "DATA", "CACHE", "STATE"):
            env["XDG_" + key + "_HOME"] = str(Path(directory) / key.lower())
        env["XDG_RUNTIME_DIR"] = directory
        subprocess.run(["dbus-run-session", "--", sys.executable, "-c",
                        "from tools.gnome.exercise_magnetic import private_session; private_session()"],
                       check=True, env=env, timeout=60)


if __name__ == "__main__":
    main()

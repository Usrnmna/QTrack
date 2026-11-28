"""Verification-only replacement for distro sitecustomize in the test unit's mount namespace."""
import os
import sys


def arm(frame, event, arg):
    """Attach the test timer after production QApplication initialization; leave its executable and arguments intact."""
    if event == "call" and frame.f_globals.get("__name__") == "trackplanner.desktop" and frame.f_code.co_qualname == "MainWindow.__init__":
        sys.setprofile(None)
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QApplication
        assert QApplication.instance() is not None
        sys.path.append(os.environ["TP_VERIFY_DRIVERS"])
        from tools.gnome.exercise_installed import exercise
        QTimer.singleShot(300, exercise)


sys.setprofile(arm)

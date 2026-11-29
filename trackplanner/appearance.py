"""Apply the desktop color scheme and supply legible colors for plan drawings."""
from dataclasses import dataclass

from PySide6.QtCore import QObject, Qt, QTimer, Slot, SLOT
from PySide6.QtDBus import QDBus, QDBusConnection, QDBusMessage, QDBusVariant
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

THEMES = ("System", "Light", "Dark")


def is_dark(palette):
    """Use the actual widget palette, including platforms without a Qt scheme hint."""
    return palette.window().color().lightness() < palette.windowText().color().lightness()


SCHEME = Qt.ColorScheme
PORTAL = ("org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop",
          "org.freedesktop.portal.Settings")
APPEARANCE = "org.freedesktop.appearance"


class Appearance(QObject):
    """One color-scheme listener per application, independent of the active project."""

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.choice = None
        self.desktop_scheme = SCHEME.Unknown
        self.fallback = False
        # Qt announces a scheme change before its platform palette has finished updating.
        self.refresh = QTimer(self, singleShot=True, interval=0)
        self.refresh.timeout.connect(self.sync_palette)
        app.styleHints().colorSchemeChanged.connect(lambda _scheme: self.refresh.start())
        if app.platformName() == "wayland":
            bus = QDBusConnection.sessionBus()
            bus.connect(*PORTAL, "SettingChanged", self,
                        SLOT("desktop_changed(QString,QString,QDBusVariant)"))
            # GNOME's explicit preference can differ from the legacy GTK theme Qt
            # picks at startup. Subscribe first so a concurrent change is also delivered.
            read = QDBusMessage.createMethodCall(*PORTAL, "ReadOne")
            read.setArguments([APPEARANCE, "color-scheme"])
            reply = bus.call(read, QDBus.CallMode.Block, 300)
            if reply.type() == QDBusMessage.MessageType.ReplyMessage and reply.arguments():
                self.desktop_changed(APPEARANCE, "color-scheme", reply.arguments()[0])

    @Slot(str, str, QDBusVariant)
    def desktop_changed(self, namespace, key, value):
        """Follow GNOME's local appearance portal, retaining native Qt behavior if unspecified."""
        if (namespace, key) == (APPEARANCE, "color-scheme"):
            self.desktop_scheme = {1: SCHEME.Dark, 2: SCHEME.Light}.get(value.variant(), SCHEME.Unknown)
            if self.choice == "System":
                self.refresh.start()

    def choose(self, choice):
        if choice == self.choice:
            return
        self.choice = choice
        if choice == "System":
            self.app.styleHints().unsetColorScheme()
        else:
            self.app.styleHints().setColorScheme(SCHEME.Dark if choice == "Dark" else SCHEME.Light)
        self.sync_palette()

    def sync_palette(self):
        """Release previous overrides and use native widget colors whenever they match."""
        if self.fallback:
            self.app.setPalette(QPalette())
            self.fallback = False
        hints = self.app.styleHints()
        if self.choice == "System":
            scheme = self.desktop_scheme
            if scheme == SCHEME.Unknown:
                scheme = hints.colorScheme()
        else:
            scheme = SCHEME.Dark if self.choice == "Dark" else SCHEME.Light
        dark = scheme == SCHEME.Dark
        if scheme == SCHEME.Unknown or is_dark(self.app.palette()) == dark:
            return
        palette = QPalette(QColor("#36393d" if dark else "#efefef"))
        role = QPalette.ColorRole
        palette.setColor(role.Base, QColor("#232529" if dark else "#ffffff"))
        palette.setColor(role.AlternateBase, QColor("#303337" if dark else "#f5f5f5"))
        palette.setColor(role.Highlight, QColor("#365e83" if dark else "#205584"))
        palette.setColor(role.HighlightedText, QColor("white"))
        self.app.setPalette(palette)
        self.fallback = True


def apply_theme(choice):
    app = QApplication.instance()
    if not hasattr(app, "qtrack_appearance"):
        app.qtrack_appearance = Appearance(app)
    app.qtrack_appearance.choose(choice)


@dataclass(frozen=True)
class DrawingColors:
    """Semantic colors for rail geometry shared by on-screen drawings and catalog symbols."""
    background: str
    grid: str
    caption: str
    boundary: str
    opening: str
    opening_fill: str
    bed: str
    rail: str
    structure: str
    structure_fill: str
    selection: str
    preview: str
    joint: str
    joint_fill: str
    marker_a: str
    marker_b: str
    chart: str
    baseline: str
    grade: str
    crossing: str


LIGHT = DrawingColors(
    background="#ffffff", grid="#e3e9e7", caption="#49645a", boundary="#53766c",
    opening="#995c34", opening_fill="#f3e9db", bed="#c6d1cf", rail="#263c39",
    structure="#92733d", structure_fill="#f2e3bf", selection="#236a95", preview="#007780",
    joint="#91451a", joint_fill="#ffab55", marker_a="#86205a", marker_b="#124b89",
    chart="#f5f8f6", baseline="#c3cdc7", grade="#235d4e", crossing="#5265a0",
)
DARK = DrawingColors(
    background="#202628", grid="#394246", caption="#ccdbd5", boundary="#8cb4a4",
    opening="#e6b389", opening_fill="#584c3f", bed="#576765", rail="#e3eee9",
    structure="#dfbd82", structure_fill="#574d3b", selection="#74caff", preview="#6ce1de",
    joint="#562b16", joint_fill="#ffb777", marker_a="#ff9ed0", marker_b="#8acaff",
    chart="#242c2a", baseline="#667771", grade="#9ce2c7", crossing="#b3bdff",
)


def drawing_colors(palette):
    return DARK if is_dark(palette) else LIGHT

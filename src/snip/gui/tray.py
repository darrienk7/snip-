import sys

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from snip.gui.icon import app_icon

BACKGROUND_PLACE = "menu bar" if sys.platform == "darwin" else "system tray"


class Tray(QSystemTrayIcon):
    """System tray icon on Windows, menu bar icon on macOS."""

    open_requested = Signal()
    quit_requested = Signal()

    def __init__(self):
        super().__init__(app_icon())
        self.setToolTip("snip++")

        self._menu = QMenu()
        self._menu.addAction("Open snip++").triggered.connect(self.open_requested)
        self._menu.addSeparator()
        self._menu.addAction("Quit").triggered.connect(self.quit_requested)
        self.setContextMenu(self._menu)

        self.activated.connect(self._on_activated)

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason):
        # Windows: left-click opens the window (right-click shows the menu).
        # macOS: any click shows the menu, like other menu bar apps.
        if sys.platform != "darwin" and reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.open_requested.emit()

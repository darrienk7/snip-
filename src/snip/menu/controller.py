from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication

from snip.core import hotkeys
from snip.gui.menu_window import MenuWindow
from snip.gui.tray import BACKGROUND_PLACE, Tray
from snip.menu import hotkey


class MenuController(QObject):
    """Menu screen logic: recording the hotkey, closing to the tray / menu bar, quitting."""

    # The recorder reports from pynput's thread; this signal moves it onto the Qt thread.
    _recorded = Signal(object)

    def __init__(self, app: QApplication):
        super().__init__()
        self.app = app
        # Closing the window never ends the app; it keeps running in the tray / menu bar.
        app.setQuitOnLastWindowClosed(False)

        self.window = MenuWindow()
        self.tray = Tray()
        self.recorder = hotkeys.Recorder(self._recorded.emit)
        self._background_notice_shown = False

        self.window.set_hotkey(hotkeys.display(hotkey.load()))
        self.window.change_hotkey_requested.connect(self.start_recording)
        self.window.reset_hotkey_requested.connect(lambda: self.change_hotkey(hotkey.DEFAULT))
        self.window.close_requested.connect(self.hide_window)
        self._recorded.connect(self._finish_recording)
        self.tray.open_requested.connect(self.show_window)
        self.tray.quit_requested.connect(self.quit)

        self.tray.show()

    def show_window(self):
        self.window.showNormal()
        self.window.raise_()
        self.window.activateWindow()

    def hide_window(self):
        self.recorder.stop()
        self.window.set_recording(False)
        self.window.hide()
        if not self._background_notice_shown:
            self._background_notice_shown = True
            self.tray.showMessage("snip++", f"Still running in the {BACKGROUND_PLACE}.", self.tray.icon(), 3000)

    def start_recording(self):
        self.window.set_recording(True)
        self.window.show_status("Press 1-3 keys together, then let go.")
        self.recorder.start()

    def _finish_recording(self, keys: list[str]):
        self.window.set_recording(False)
        self.change_hotkey(keys)

    def change_hotkey(self, keys: list[str]):
        error = hotkey.problem(keys)
        if error:
            self.window.show_status(error, error=True)
            return
        hotkey.save(keys)
        self.window.set_hotkey(hotkeys.display(keys))
        self.window.show_status(f"Hotkey set to {hotkeys.display(keys)}.")

    def quit(self):
        self.recorder.stop()
        self.tray.hide()
        self.app.quit()

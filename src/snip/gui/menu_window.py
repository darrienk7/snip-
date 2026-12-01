from PySide6.QtCore import Signal
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from snip.gui.icon import app_icon


class MenuWindow(QWidget):
    """The snip++ menu screen. Only shows and reports; the menu controller decides what happens."""

    change_hotkey_requested = Signal()
    reset_hotkey_requested = Signal()
    close_requested = Signal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("snip++")
        self.setWindowIcon(app_icon())
        self.setMinimumWidth(380)

        title = QLabel("Snip hotkey (press 1-3 keys)")

        self.hotkey_label = QLabel()
        self.hotkey_label.setStyleSheet("border: 1px solid gray; border-radius: 4px; padding: 4px 8px;")

        self.change_button = QPushButton("Change")
        self.change_button.clicked.connect(self.change_hotkey_requested)

        self.reset_button = QPushButton("Reset")
        self.reset_button.clicked.connect(self.reset_hotkey_requested)

        hotkey_row = QHBoxLayout()
        hotkey_row.addWidget(self.hotkey_label, 1)
        hotkey_row.addWidget(self.change_button)
        hotkey_row.addWidget(self.reset_button)

        self.status = QLabel()
        self.status.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addLayout(hotkey_row)
        layout.addWidget(self.status)
        layout.addStretch()

    def set_hotkey(self, text: str):
        self.hotkey_label.setText(text)

    def set_recording(self, recording: bool):
        self.change_button.setText("Press 1-3 keys…" if recording else "Change")
        self.change_button.setEnabled(not recording)
        self.reset_button.setEnabled(not recording)

    def show_status(self, text: str, error: bool = False):
        self.status.setStyleSheet("color: #d33;" if error else "")
        self.status.setText(text)

    def closeEvent(self, event: QCloseEvent):
        event.ignore()
        self.close_requested.emit()

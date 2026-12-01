import sys

from PySide6.QtWidgets import QApplication

from snip.menu.controller import MenuController


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("snip++")
    controller = MenuController(app)
    controller.show_window()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

"""Entry point: python -m moving_minesweeper"""

import sys

from PySide6.QtWidgets import QApplication

from moving_minesweeper.ui.main_window import MainWindow


def main() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

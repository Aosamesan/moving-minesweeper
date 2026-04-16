"""Cell button widget."""

from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import QPushButton
from PySide6.QtGui import QMouseEvent


class CellButton(QPushButton):
    left_clicked = Signal(tuple)
    right_clicked = Signal(tuple)

    CELL_SIZE = 32

    STYLE_UNREVEALED = """
        QPushButton {
            background-color: #c0c0c0;
            border: 2px outset #ffffff;
            font-weight: bold;
            font-size: 14px;
        }
        QPushButton:hover { background-color: #d0d0d0; }
    """

    STYLE_REVEALED = """
        QPushButton {{
            background-color: #e0e0e0;
            border: 1px solid #b0b0b0;
            font-weight: bold;
            font-size: 14px;
            color: {color};
        }}
    """

    STYLE_MINE = """
        QPushButton {
            background-color: #ff4444;
            border: 1px solid #b0b0b0;
            font-size: 14px;
        }
    """

    NUMBER_COLORS = {
        1: "#0000ff",
        2: "#008000",
        3: "#ff0000",
        4: "#000080",
        5: "#800000",
        6: "#008080",
        7: "#000000",
        8: "#808080",
    }

    def __init__(self, row: int, col: int, parent=None) -> None:
        super().__init__(parent)
        self.row = row
        self.col = col
        self.setFixedSize(self.CELL_SIZE, self.CELL_SIZE)
        self.setStyleSheet(self.STYLE_UNREVEALED)

    @property
    def pos(self) -> tuple[int, int]:
        return (self.row, self.col)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.left_clicked.emit(self.pos)
        elif event.button() == Qt.MouseButton.RightButton:
            self.right_clicked.emit(self.pos)

    def update_display(
        self,
        *,
        is_revealed: bool,
        is_mine: bool,
        is_flagged: bool,
        adjacent: int,
        game_lost: bool,
    ) -> None:
        if is_flagged:
            self.setStyleSheet(self.STYLE_UNREVEALED)
            self.setText("\U0001f6a9")
            self.setEnabled(True)
            return

        if is_revealed:
            if is_mine:
                self.setStyleSheet(self.STYLE_MINE)
                self.setText("\U0001f4a3")
                self.setEnabled(False)
            else:
                color = self.NUMBER_COLORS.get(adjacent, "#000000")
                self.setStyleSheet(self.STYLE_REVEALED.format(color=color))
                self.setText(str(adjacent) if adjacent > 0 else "")
                self.setEnabled(False)
            return

        if game_lost and is_mine:
            self.setStyleSheet(self.STYLE_MINE)
            self.setText("\U0001f4a3")
            self.setEnabled(False)
            return

        self.setStyleSheet(self.STYLE_UNREVEALED)
        self.setText("")
        self.setEnabled(True)

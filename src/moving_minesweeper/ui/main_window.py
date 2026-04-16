"""Main window for Moving Minesweeper."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QGridLayout,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QDialog,
    QSpinBox,
    QFormLayout,
    QDialogButtonBox,
    QComboBox,
    QMessageBox,
)

from moving_minesweeper.game import Game, GameStatus, BEGINNER, INTERMEDIATE, EXPERT, PRESETS
from moving_minesweeper.ui.cell_button import CellButton


class DifficultyDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("난이도 선택")
        self.setModal(True)

        layout = QVBoxLayout(self)

        self.preset_combo = QComboBox()
        for p in PRESETS:
            self.preset_combo.addItem(f"{p.name} ({p.cols}×{p.rows}, 지뢰 {p.mines})")
        self.preset_combo.addItem("사용자 지정")
        self.preset_combo.currentIndexChanged.connect(self._on_preset_changed)
        layout.addWidget(self.preset_combo)

        form = QFormLayout()
        self.rows_spin = QSpinBox()
        self.rows_spin.setRange(5, 50)
        self.rows_spin.setValue(BEGINNER.rows)
        form.addRow("행:", self.rows_spin)

        self.cols_spin = QSpinBox()
        self.cols_spin.setRange(5, 50)
        self.cols_spin.setValue(BEGINNER.cols)
        form.addRow("열:", self.cols_spin)

        self.mines_spin = QSpinBox()
        self.mines_spin.setRange(1, 500)
        self.mines_spin.setValue(BEGINNER.mines)
        form.addRow("지뢰:", self.mines_spin)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self._on_preset_changed(0)

    def _on_preset_changed(self, index: int) -> None:
        is_custom = index == len(PRESETS)
        self.rows_spin.setEnabled(is_custom)
        self.cols_spin.setEnabled(is_custom)
        self.mines_spin.setEnabled(is_custom)
        if not is_custom:
            p = PRESETS[index]
            self.rows_spin.setValue(p.rows)
            self.cols_spin.setValue(p.cols)
            self.mines_spin.setValue(p.mines)

    def _validate_and_accept(self) -> None:
        rows = self.rows_spin.value()
        cols = self.cols_spin.value()
        mines = self.mines_spin.value()
        max_mines = rows * cols - 9
        if mines > max_mines:
            QMessageBox.warning(
                self,
                "지뢰 수 초과",
                f"이 크기의 그리드에는 최대 {max_mines}개의 지뢰만 배치할 수 있어요.",
            )
            return
        self.accept()

    def get_params(self) -> tuple[int, int, int]:
        return self.rows_spin.value(), self.cols_spin.value(), self.mines_spin.value()


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Moving Minesweeper 💣")
        self._game: Game | None = None
        self._buttons: list[list[CellButton]] = []

        central = QWidget()
        self.setCentralWidget(central)
        self._main_layout = QVBoxLayout(central)

        top_bar = QHBoxLayout()
        self._status_label = QLabel()
        self._status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._status_label.setStyleSheet("font-size: 16px; font-weight: bold; padding: 8px;")
        top_bar.addWidget(self._status_label)

        new_game_btn = QPushButton("새 게임")
        new_game_btn.clicked.connect(self._new_game_dialog)
        top_bar.addWidget(new_game_btn)

        self._main_layout.addLayout(top_bar)

        self._grid_widget = QWidget()
        self._grid_layout = QGridLayout(self._grid_widget)
        self._grid_layout.setSpacing(0)
        self._grid_layout.setContentsMargins(0, 0, 0, 0)
        self._main_layout.addWidget(self._grid_widget)

        self._start_game(BEGINNER.rows, BEGINNER.cols, BEGINNER.mines)

    def _new_game_dialog(self) -> None:
        dialog = DifficultyDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            rows, cols, mines = dialog.get_params()
            self._start_game(rows, cols, mines)

    def _start_game(self, rows: int, cols: int, mines: int) -> None:
        self._game = Game(rows, cols, mines)
        self._rebuild_grid(rows, cols)
        self._refresh()

    def _rebuild_grid(self, rows: int, cols: int) -> None:
        for btn_row in self._buttons:
            for btn in btn_row:
                self._grid_layout.removeWidget(btn)
                btn.deleteLater()
        self._buttons.clear()

        for r in range(rows):
            row_btns: list[CellButton] = []
            for c in range(cols):
                btn = CellButton(r, c)
                btn.left_clicked.connect(self._on_left_click)
                btn.right_clicked.connect(self._on_right_click)
                self._grid_layout.addWidget(btn, r, c)
                row_btns.append(btn)
            self._buttons.append(row_btns)

        self.adjustSize()

    def _on_left_click(self, pos: tuple[int, int]) -> None:
        if self._game is None:
            return
        self._game.left_click(pos)
        self._refresh()

    def _on_right_click(self, pos: tuple[int, int]) -> None:
        if self._game is None:
            return
        self._game.right_click(pos)
        self._refresh()

    def _refresh(self) -> None:
        if self._game is None:
            return
        b = self._game.board
        game_lost = self._game.status == GameStatus.LOST

        for r in range(b.rows):
            for c in range(b.cols):
                pos = (r, c)
                btn = self._buttons[r][c]
                is_mine = pos in b.mines
                is_revealed = pos in b.revealed
                is_flagged = pos in b.player_flagged or pos in b.auto_flagged
                adjacent = b.adjacent_count(pos)
                btn.update_display(
                    is_revealed=is_revealed,
                    is_mine=is_mine,
                    is_flagged=is_flagged,
                    adjacent=adjacent,
                    game_lost=game_lost,
                )

        total_flagged = len(b.player_flagged) + len(b.auto_flagged)
        status_text = {
            GameStatus.IN_PROGRESS: "진행 중",
            GameStatus.WON: "🎉 승리!",
            GameStatus.LOST: "💥 패배!",
        }[self._game.status]
        self._status_label.setText(
            f"지뢰: {b.num_mines} | 플래그: {total_flagged} | "
            f"턴: {self._game.turn} | {status_text}"
        )

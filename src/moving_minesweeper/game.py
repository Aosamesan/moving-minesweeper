"""Game state machine wrapping Board + turn counter + win/lose."""

from __future__ import annotations

from enum import Enum, auto
from typing import NamedTuple

from moving_minesweeper.board import Board, RevealResult
from moving_minesweeper.rng import make_rng


class GameStatus(Enum):
    IN_PROGRESS = auto()
    WON = auto()
    LOST = auto()


class Difficulty(NamedTuple):
    name: str
    rows: int
    cols: int
    mines: int


BEGINNER = Difficulty("초급", 9, 9, 10)
INTERMEDIATE = Difficulty("중급", 16, 16, 40)
EXPERT = Difficulty("고급", 30, 16, 99)

PRESETS = [BEGINNER, INTERMEDIATE, EXPERT]


class Game:
    __slots__ = ("board", "_rng", "_status", "_turn", "_first_click_done")

    def __init__(self, rows: int, cols: int, num_mines: int, *, rng=None) -> None:
        self.board = Board(rows, cols, num_mines)
        self._rng = rng if rng is not None else make_rng()
        self._status = GameStatus.IN_PROGRESS
        self._turn = 0
        self._first_click_done = False

    @classmethod
    def from_difficulty(cls, difficulty: Difficulty, *, rng=None) -> Game:
        return cls(difficulty.rows, difficulty.cols, difficulty.mines, rng=rng)

    @property
    def status(self) -> GameStatus:
        return self._status

    @property
    def turn(self) -> int:
        return self._turn

    def left_click(self, pos: tuple[int, int]) -> None:
        if self._status != GameStatus.IN_PROGRESS:
            return

        if not self._first_click_done:
            self.board.place_mines(pos, self._rng)
            self._first_click_done = True

        result, _ = self.board.reveal(pos)

        if result == RevealResult.NO_OP:
            return

        if result == RevealResult.HIT_MINE:
            self._status = GameStatus.LOST
            self._turn += 1
            return

        self._turn += 1
        self.board.move_mines(self._rng)
        self._check_win()

    def right_click(self, pos: tuple[int, int]) -> None:
        if self._status != GameStatus.IN_PROGRESS:
            return

        toggled = self.board.toggle_flag(pos)
        if toggled is None:
            return

        self._turn += 1
        self.board.move_mines(self._rng)
        self._check_win()

    def _check_win(self) -> None:
        if self.board.is_won():
            self._status = GameStatus.WON

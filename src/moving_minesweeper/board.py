"""Pure board model — no UI, no Qt imports.

Owns: grid dimensions, mine positions, revealed positions, flagged positions,
adjacency computation, mine movement.
"""

from __future__ import annotations

from enum import Enum, auto
from typing import NamedTuple


class RevealResult(Enum):
    HIT_MINE = auto()
    REVEALED = auto()
    NO_OP = auto()


class Direction(NamedTuple):
    dr: int
    dc: int


UP = Direction(-1, 0)
DOWN = Direction(1, 0)
LEFT = Direction(0, -1)
RIGHT = Direction(0, 1)
STAY = Direction(0, 0)

DIRECTIONS = [UP, DOWN, LEFT, RIGHT, STAY]


class Board:
    __slots__ = (
        "rows",
        "cols",
        "num_mines",
        "mines",
        "revealed",
        "player_flagged",
        "auto_flagged",
        "_mines_placed",
    )

    def __init__(self, rows: int, cols: int, num_mines: int) -> None:
        if num_mines > rows * cols - 9:
            raise ValueError("Too many mines for this grid size")
        self.rows = rows
        self.cols = cols
        self.num_mines = num_mines
        self.mines: set[tuple[int, int]] = set()
        self.revealed: set[tuple[int, int]] = set()
        self.player_flagged: set[tuple[int, int]] = set()
        self.auto_flagged: set[tuple[int, int]] = set()
        self._mines_placed = False

    @property
    def flagged(self) -> set[tuple[int, int]]:
        return self.player_flagged | self.auto_flagged

    def _in_bounds(self, r: int, c: int) -> bool:
        return 0 <= r < self.rows and 0 <= c < self.cols

    def _neighbors(self, r: int, c: int) -> list[tuple[int, int]]:
        result = []
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = r + dr, c + dc
                if self._in_bounds(nr, nc):
                    result.append((nr, nc))
        return result

    def place_mines(self, first_click: tuple[int, int], rng) -> None:
        """Place mines avoiding the first-click 3×3 neighborhood (I6)."""
        if self._mines_placed:
            return
        fr, fc = first_click
        excluded = {first_click} | set(self._neighbors(fr, fc))
        candidates = [
            (r, c)
            for r in range(self.rows)
            for c in range(self.cols)
            if (r, c) not in excluded
        ]
        chosen = rng.sample(candidates, self.num_mines)
        self.mines = set(chosen)
        self._mines_placed = True

    def adjacent_count(self, pos: tuple[int, int]) -> int:
        """Count mines in the 8-neighborhood of pos."""
        r, c = pos
        count = 0
        for nr, nc in self._neighbors(r, c):
            if (nr, nc) in self.mines:
                count += 1
        return count

    def reveal(self, pos: tuple[int, int]) -> tuple[RevealResult, set[tuple[int, int]]]:
        """Reveal a cell. Returns (result, set_of_newly_revealed_cells).

        Does NOT move mines — that is the caller's job.
        """
        if pos in self.revealed or pos in self.player_flagged:
            return RevealResult.NO_OP, set()

        if pos in self.mines:
            return RevealResult.HIT_MINE, set()

        newly_revealed: set[tuple[int, int]] = set()
        stack = [pos]
        while stack:
            cell = stack.pop()
            if cell in newly_revealed or cell in self.revealed:
                continue
            if cell in self.mines:
                continue
            if cell in self.player_flagged:
                continue
            newly_revealed.add(cell)
            self.revealed.add(cell)
            if self.adjacent_count(cell) == 0:
                r, c = cell
                for neighbor in self._neighbors(r, c):
                    if neighbor not in self.revealed and neighbor not in newly_revealed:
                        stack.append(neighbor)

        return RevealResult.REVEALED, newly_revealed

    def toggle_flag(self, pos: tuple[int, int]) -> bool | None:
        """Toggle player flag on a covered cell.

        Returns True if flag was set, False if removed, None if no-op (revealed cell).
        """
        if pos in self.revealed:
            return None
        if pos in self.auto_flagged:
            return None
        if pos in self.player_flagged:
            self.player_flagged.discard(pos)
            return False
        else:
            self.player_flagged.add(pos)
            return True

    def move_mines(self, rng) -> None:
        """Apply one round of mine shuffling per rules 2–4."""
        if not self._mines_placed:
            return
        flagged = self.flagged
        movable = [m for m in self.mines if m not in flagged]
        rng.shuffle(movable)

        for m in movable:
            direction = rng.choice(DIRECTIONS)
            if direction is STAY:
                continue
            tr, tc = m[0] + direction.dr, m[1] + direction.dc
            target = (tr, tc)
            if not self._in_bounds(tr, tc):
                continue
            if target in self.mines:
                continue
            self.mines.discard(m)
            self.mines.add(target)
            if target in self.revealed:
                self.auto_flagged.add(target)

        self._assert_invariants()

    def _assert_invariants(self) -> None:
        """Check I1, I2, I3, I4 after movement."""
        assert len(self.mines) == self.num_mines, f"I1: expected {self.num_mines} mines, got {len(self.mines)}"
        for m in self.mines:
            assert self._in_bounds(m[0], m[1]), f"I4: mine {m} out of bounds"
        for m in self.mines:
            if m in self.revealed:
                assert m in self.auto_flagged, f"I3: mine {m} in revealed cell but not auto-flagged"

    def is_won(self) -> bool:
        """Win: all non-mine cells revealed AND all mines flagged."""
        total_cells = self.rows * self.cols
        non_mine_count = total_cells - self.num_mines
        if len(self.revealed) < non_mine_count:
            return False
        all_mines_flagged = self.mines <= self.flagged
        return all_mines_flagged

    @property
    def mines_placed(self) -> bool:
        return self._mines_placed

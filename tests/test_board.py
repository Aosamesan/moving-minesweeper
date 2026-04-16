"""Unit tests for board mechanics."""

import random

from moving_minesweeper.board import Board, RevealResult


def make_board(rows=9, cols=9, mines=10, seed=42):
    b = Board(rows, cols, mines)
    rng = random.Random(seed)
    b.place_mines((4, 4), rng)
    return b, rng


class TestMinePlacement:
    def test_correct_mine_count(self):
        b, _ = make_board()
        assert len(b.mines) == 10

    def test_avoids_first_click_neighborhood(self):
        for seed in range(50):
            b = Board(9, 9, 10)
            rng = random.Random(seed)
            click = (4, 4)
            b.place_mines(click, rng)
            excluded = {click}
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0:
                        continue
                    excluded.add((click[0] + dr, click[1] + dc))
            assert b.mines.isdisjoint(excluded), f"seed={seed}: mine in first-click neighborhood"

    def test_place_mines_idempotent(self):
        b, rng = make_board()
        mines_before = set(b.mines)
        b.place_mines((0, 0), rng)
        assert b.mines == mines_before

    def test_all_mines_in_bounds(self):
        b, _ = make_board()
        for r, c in b.mines:
            assert 0 <= r < 9
            assert 0 <= c < 9


class TestReveal:
    def test_reveal_safe_cell(self):
        b, _ = make_board()
        result, cells = b.reveal((4, 4))
        assert result == RevealResult.REVEALED
        assert (4, 4) in cells
        assert (4, 4) in b.revealed

    def test_reveal_mine_cell(self):
        b, _ = make_board()
        mine_pos = next(iter(b.mines))
        result, cells = b.reveal(mine_pos)
        assert result == RevealResult.HIT_MINE
        assert len(cells) == 0

    def test_flood_fill_on_zero(self):
        b = Board(5, 5, 1)
        rng = random.Random(0)
        b.place_mines((0, 0), rng)
        result, cells = b.reveal((0, 0))
        assert result == RevealResult.REVEALED
        assert len(cells) > 1

    def test_reveal_already_revealed_is_noop(self):
        b, _ = make_board()
        b.reveal((4, 4))
        result, cells = b.reveal((4, 4))
        assert result == RevealResult.NO_OP

    def test_reveal_flagged_cell_is_noop(self):
        b, _ = make_board()
        safe = None
        for r in range(9):
            for c in range(9):
                if (r, c) not in b.mines and (r, c) not in b.revealed:
                    safe = (r, c)
                    break
            if safe:
                break
        b.toggle_flag(safe)
        result, cells = b.reveal(safe)
        assert result == RevealResult.NO_OP


class TestToggleFlag:
    def test_flag_on_covered_cell(self):
        b, _ = make_board()
        safe = (0, 0) if (0, 0) not in b.mines else (0, 1)
        result = b.toggle_flag(safe)
        assert result is True
        assert safe in b.player_flagged

    def test_unflag(self):
        b, _ = make_board()
        safe = (0, 0) if (0, 0) not in b.mines else (0, 1)
        b.toggle_flag(safe)
        result = b.toggle_flag(safe)
        assert result is False
        assert safe not in b.player_flagged

    def test_flag_on_revealed_cell_is_noop(self):
        b, _ = make_board()
        b.reveal((4, 4))
        result = b.toggle_flag((4, 4))
        assert result is None


class TestAdjacencyCount:
    def test_count_matches_neighbors(self):
        b, _ = make_board()
        for r in range(9):
            for c in range(9):
                expected = sum(
                    1
                    for dr in (-1, 0, 1)
                    for dc in (-1, 0, 1)
                    if not (dr == 0 and dc == 0)
                    and 0 <= r + dr < 9
                    and 0 <= c + dc < 9
                    and (r + dr, c + dc) in b.mines
                )
                assert b.adjacent_count((r, c)) == expected

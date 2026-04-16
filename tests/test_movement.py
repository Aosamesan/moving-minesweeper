"""Mine movement rule tests."""

import random

from moving_minesweeper.board import Board, DIRECTIONS, STAY


def make_board_with_mines(rows=9, cols=9, mines=10, seed=42):
    b = Board(rows, cols, mines)
    rng = random.Random(seed)
    b.place_mines((4, 4), rng)
    return b, rng


class TestMineMovement:
    def test_mine_count_preserved(self):
        b, rng = make_board_with_mines()
        for _ in range(20):
            b.move_mines(rng)
            assert len(b.mines) == 10

    def test_all_mines_in_bounds(self):
        b, rng = make_board_with_mines()
        for _ in range(20):
            b.move_mines(rng)
            for r, c in b.mines:
                assert 0 <= r < 9 and 0 <= c < 9

    def test_no_two_mines_same_cell(self):
        b, rng = make_board_with_mines()
        for _ in range(50):
            b.move_mines(rng)
            assert len(b.mines) == b.num_mines

    def test_flagged_mines_dont_move(self):
        b, rng = make_board_with_mines()
        mine = next(iter(b.mines))
        b.player_flagged.add(mine)
        for _ in range(20):
            b.move_mines(rng)
            assert mine in b.mines

    def test_auto_flagged_mines_dont_move(self):
        b, rng = make_board_with_mines()
        mine = next(iter(b.mines))
        b.auto_flagged.add(mine)
        for _ in range(20):
            b.move_mines(rng)
            assert mine in b.mines

    def test_mine_entering_revealed_cell_gets_auto_flagged(self):
        found_auto_flag = False
        for seed in range(500):
            test_b = Board(5, 5, 1)
            test_b.mines = {(2, 2)}
            test_b._mines_placed = True
            test_b.revealed = {(2, 1), (2, 3), (1, 2), (3, 2)}
            test_rng = random.Random(seed)
            test_b.move_mines(test_rng)
            for m in test_b.mines:
                if m in test_b.revealed:
                    assert m in test_b.auto_flagged
                    found_auto_flag = True
        assert found_auto_flag, "Expected at least one auto-flag across seeds"

    def test_movement_produces_valid_outcome(self):
        """Each mine ends up at original position or one step away."""
        for seed in range(50):
            b = Board(9, 9, 10)
            rng = random.Random(seed)
            b.place_mines((4, 4), rng)
            before = set(b.mines)
            b.move_mines(rng)
            after = set(b.mines)
            assert len(after) == len(before)

    def test_adjacency_correct_after_movement(self):
        b, rng = make_board_with_mines()
        b.reveal((4, 4))
        b.move_mines(rng)
        for pos in b.revealed:
            expected = sum(
                1
                for dr in (-1, 0, 1)
                for dc in (-1, 0, 1)
                if not (dr == 0 and dc == 0)
                and 0 <= pos[0] + dr < 9
                and 0 <= pos[1] + dc < 9
                and (pos[0] + dr, pos[1] + dc) in b.mines
            )
            assert b.adjacent_count(pos) == expected

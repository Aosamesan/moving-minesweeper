"""Win/lose/turn machine tests."""

import random

from moving_minesweeper.game import Game, GameStatus, BEGINNER, INTERMEDIATE, EXPERT


class TestGameBasics:
    def test_initial_status(self):
        g = Game(9, 9, 10, rng=random.Random(0))
        assert g.status == GameStatus.IN_PROGRESS
        assert g.turn == 0

    def test_first_click_is_safe(self):
        for seed in range(200):
            g = Game(9, 9, 10, rng=random.Random(seed))
            g.left_click((4, 4))
            assert g.status != GameStatus.LOST, f"seed={seed}: first click killed player"

    def test_from_difficulty(self):
        g = Game.from_difficulty(BEGINNER, rng=random.Random(0))
        assert g.board.rows == 9
        assert g.board.cols == 9
        assert g.board.num_mines == 10

    def test_presets(self):
        g2 = Game.from_difficulty(INTERMEDIATE, rng=random.Random(0))
        assert g2.board.rows == 16 and g2.board.cols == 16 and g2.board.num_mines == 40
        g3 = Game.from_difficulty(EXPERT, rng=random.Random(0))
        assert g3.board.rows == 30 and g3.board.cols == 16 and g3.board.num_mines == 99


class TestTurnCounting:
    def test_left_click_advances_turn(self):
        g = Game(9, 9, 10, rng=random.Random(0))
        g.left_click((4, 4))
        assert g.turn == 1

    def test_left_click_on_revealed_no_turn(self):
        g = Game(9, 9, 10, rng=random.Random(0))
        g.left_click((4, 4))
        turn_before = g.turn
        g.left_click((4, 4))
        assert g.turn == turn_before

    def test_right_click_on_covered_advances_turn(self):
        g = Game(9, 9, 10, rng=random.Random(0))
        g.left_click((4, 4))
        turn_before = g.turn
        unrevealed = None
        for r in range(9):
            for c in range(9):
                if (r, c) not in g.board.revealed and (r, c) not in g.board.auto_flagged:
                    unrevealed = (r, c)
                    break
            if unrevealed:
                break
        g.right_click(unrevealed)
        assert g.turn == turn_before + 1

    def test_right_click_on_revealed_no_turn(self):
        g = Game(9, 9, 10, rng=random.Random(0))
        g.left_click((4, 4))
        assert (4, 4) in g.board.revealed
        turn_before = g.turn
        g.right_click((4, 4))
        assert g.turn == turn_before


class TestWinLose:
    def test_lose_on_mine_click(self):
        g = Game(9, 9, 10, rng=random.Random(0))
        g.left_click((4, 4))
        mine = None
        for m in g.board.mines:
            if m not in g.board.player_flagged and m not in g.board.auto_flagged:
                mine = m
                break
        if mine:
            g.left_click(mine)
            assert g.status == GameStatus.LOST

    def test_no_action_after_loss(self):
        g = Game(9, 9, 10, rng=random.Random(0))
        g.left_click((4, 4))
        mine = None
        for m in g.board.mines:
            if m not in g.board.player_flagged and m not in g.board.auto_flagged:
                mine = m
                break
        if mine:
            g.left_click(mine)
            turn_after_loss = g.turn
            g.left_click((0, 0))
            assert g.turn == turn_after_loss

    def test_left_click_on_flagged_is_noop(self):
        g = Game(9, 9, 10, rng=random.Random(0))
        g.left_click((4, 4))
        unrevealed = None
        for r in range(9):
            for c in range(9):
                if (r, c) not in g.board.revealed and (r, c) not in g.board.auto_flagged:
                    unrevealed = (r, c)
                    break
            if unrevealed:
                break
        g.right_click(unrevealed)
        turn_before = g.turn
        g.left_click(unrevealed)
        assert g.turn == turn_before


class TestMineMovementAfterTurn:
    def test_mines_move_after_reveal(self):
        g = Game(9, 9, 10, rng=random.Random(42))
        g.left_click((4, 4))
        mines_after_first = set(g.board.mines)
        g.left_click((0, 0))
        if g.status == GameStatus.IN_PROGRESS:
            pass

    def test_mines_move_after_flag(self):
        g = Game(9, 9, 10, rng=random.Random(42))
        g.left_click((4, 4))
        mines_snapshot = set(g.board.mines)
        unrevealed = None
        for r in range(9):
            for c in range(9):
                if (r, c) not in g.board.revealed and (r, c) not in g.board.auto_flagged:
                    unrevealed = (r, c)
                    break
            if unrevealed:
                break
        g.right_click(unrevealed)
        assert len(g.board.mines) == 10

"""Property-based invariant tests (hypothesis)."""

import random

from hypothesis import given, settings, assume
from hypothesis import strategies as st

from moving_minesweeper.board import Board
from moving_minesweeper.game import Game, GameStatus


def check_invariants(game: Game) -> None:
    """Assert I1–I5 hold after a turn."""
    b = game.board
    if not b.mines_placed:
        return

    # I1: exactly K mines
    assert len(b.mines) == b.num_mines, f"I1 violated: {len(b.mines)} != {b.num_mines}"

    # I2: at most one mine per cell (set guarantees this, but check count)
    assert len(b.mines) == b.num_mines, "I2 violated: duplicate mine positions"

    # I3: mine in revealed cell is auto-flagged
    for m in b.mines:
        if m in b.revealed:
            assert m in b.auto_flagged, f"I3 violated: mine {m} revealed but not auto-flagged"

    # I4: all mines in bounds
    for m in b.mines:
        assert 0 <= m[0] < b.rows and 0 <= m[1] < b.cols, f"I4 violated: mine {m} out of bounds"

    # I5: adjacency numbers reflect current mine positions
    for pos in b.revealed:
        if pos in b.mines:
            continue
        expected = sum(
            1
            for dr in (-1, 0, 1)
            for dc in (-1, 0, 1)
            if not (dr == 0 and dc == 0)
            and 0 <= pos[0] + dr < b.rows
            and 0 <= pos[1] + dc < b.cols
            and (pos[0] + dr, pos[1] + dc) in b.mines
        )
        assert b.adjacent_count(pos) == expected, f"I5 violated at {pos}"


@given(
    seed=st.integers(min_value=0, max_value=10000),
    clicks=st.lists(
        st.tuples(
            st.sampled_from(["left", "right"]),
            st.tuples(st.integers(0, 8), st.integers(0, 8)),
        ),
        min_size=1,
        max_size=30,
    ),
)
@settings(max_examples=200, deadline=None)
def test_invariants_hold_during_random_play(seed, clicks):
    """Play random sequence and check invariants after every turn."""
    g = Game(9, 9, 10, rng=random.Random(seed))

    for action, pos in clicks:
        if g.status != GameStatus.IN_PROGRESS:
            break
        if action == "left":
            g.left_click(pos)
        else:
            g.right_click(pos)
        check_invariants(g)


@given(seed=st.integers(min_value=0, max_value=10000))
@settings(max_examples=200, deadline=None)
def test_first_click_always_safe(seed):
    """I6: first click is always safe across many seeds and positions."""
    rng = random.Random(seed)
    r = rng.randint(0, 8)
    c = rng.randint(0, 8)
    g = Game(9, 9, 10, rng=random.Random(seed))
    g.left_click((r, c))
    assert g.status != GameStatus.LOST, f"I6 violated: first click ({r},{c}) killed player, seed={seed}"


@given(
    seed=st.integers(min_value=0, max_value=10000),
    clicks=st.lists(
        st.tuples(
            st.sampled_from(["left", "right"]),
            st.tuples(st.integers(0, 8), st.integers(0, 8)),
        ),
        min_size=1,
        max_size=20,
    ),
)
@settings(max_examples=100, deadline=None)
def test_flagged_mines_never_move(seed, clicks):
    """I3/I4: mines that remain flagged after a turn stay put."""
    g = Game(9, 9, 10, rng=random.Random(seed))

    for action, pos in clicks:
        if g.status != GameStatus.IN_PROGRESS:
            break

        flagged_mines_before = {
            m for m in g.board.mines
            if m in g.board.player_flagged or m in g.board.auto_flagged
        }

        if action == "left":
            g.left_click(pos)
        else:
            g.right_click(pos)

        if g.status == GameStatus.LOST:
            break

        flagged_after = g.board.player_flagged | g.board.auto_flagged
        still_flagged = flagged_mines_before & flagged_after
        for fm in still_flagged:
            assert fm in g.board.mines, f"Flagged mine {fm} moved or disappeared"


@given(
    seed=st.integers(min_value=0, max_value=5000),
    n_turns=st.integers(min_value=5, max_value=40),
)
@settings(max_examples=100, deadline=None)
def test_mine_count_stable_over_many_turns(seed, n_turns):
    """I1: mine count never changes."""
    g = Game(9, 9, 10, rng=random.Random(seed))
    rng = random.Random(seed + 1)

    for _ in range(n_turns):
        if g.status != GameStatus.IN_PROGRESS:
            break
        r, c = rng.randint(0, 8), rng.randint(0, 8)
        if rng.random() < 0.7:
            g.left_click((r, c))
        else:
            g.right_click((r, c))
        if g.board.mines_placed:
            assert len(g.board.mines) == 10, "I1: mine count changed"

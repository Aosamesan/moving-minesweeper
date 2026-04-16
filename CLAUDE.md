# CLAUDE.md — Moving Minesweeper (PySide6)

A harness for implementing and modifying this project: a PySide6 GUI game that is classic Minesweeper **except mines shuffle one step after every player turn**. This file gates your execution through pre-flight checks, an ordered procedure, and mechanical verification. Read it fully before touching code.

---

## Scope

**In scope:**
- Implementing the game core (board model, mine placement, movement, reveal, flag, win/lose).
- Implementing the PySide6 UI (grid of cells, click/right-click handlers, status display).
- Modifying existing game logic while preserving the rule invariants below.
- Adding tests for game logic.

**Out of scope (do NOT apply this harness):**
- Network/multiplayer features.
- Persistence (save/load), statistics, achievements.
- Difficulty-tuning knobs that change the rule set itself (e.g. "mines move 2 steps").
- Packaging/distribution (PyInstaller, etc.).

If the user's request falls outside scope, say so and ask before proceeding.

---

## Game rules (authoritative)

These four rules override any assumption you have about "normal" Minesweeper. If your implementation conflicts with any of them, it is wrong.

1. **Classic Minesweeper base.** NxM grid, K mines, left-click reveals, right-click toggles flag, numbers show adjacent mine count, flood-fill on 0, click a mine = game over, reveal all non-mines = win.
2. **Mines shift after each player turn.** Every left-click or right-click that changes board state counts as one turn. After the turn's effect resolves (reveal cascade, flag toggle), each *movable* mine independently picks one of `{UP, DOWN, LEFT, RIGHT, STAY}` uniformly at random and attempts to move one cell.
3. **A mine that enters a revealed cell becomes auto-flagged.** It stops being movable from that point on. The revealed cell now shows a flag (auto-flag visually distinct from player flag is OK but not required).
4. **Flagged mines are frozen.** Auto-flagged (rule 3) AND player-flagged (right-click) mines do not move. They also block other mines from moving into their cell.

### Derived invariants (these MUST hold after every turn)

- **I1.** Exactly K mines exist on the board at all times. Mines never vanish or duplicate.
- **I2.** At most one mine per cell.
- **I3.** A mine in a revealed cell is flagged (auto-flag). A flagged mine does not move.
- **I4.** A mine cannot move into a cell currently occupied by another mine, nor out of bounds.
- **I5.** Adjacency numbers on revealed non-mine cells reflect the *current* mine positions after movement (they update each turn).
- **I6.** The first click is safe (standard Minesweeper guarantee) — neither the clicked cell nor its 8 neighbors contain a mine on the first reveal. Mines are placed *after* the first click.
- **I7.** Win condition: all non-mine cells revealed AND all mines flagged (equivalently: all mines either player-flagged or auto-flagged).
- **I8.** Lose condition: player left-clicks a non-flagged mine.

Every code review and verification pass MUST check all eight invariants. Missing one is a harness failure.

---

## Project layout (required)

```
.
├── CLAUDE.md                # this file
├── pyproject.toml           # uv / pip project metadata, deps: PySide6, pytest, hypothesis
├── src/
│   └── moving_minesweeper/
│       ├── __init__.py
│       ├── board.py         # pure model: Board, Cell, move_mines, reveal, toggle_flag
│       ├── rng.py           # injectable RNG (see "Determinism" below)
│       ├── game.py          # Game state machine wrapping Board + turn counter + win/lose
│       ├── ui/
│       │   ├── __init__.py
│       │   ├── main_window.py
│       │   └── cell_button.py
│       └── __main__.py      # entry point: `python -m moving_minesweeper`
├── tests/
│   ├── test_board.py        # unit tests for board mechanics
│   ├── test_movement.py     # mine movement rules
│   ├── test_invariants.py   # property-based invariant tests (hypothesis)
│   └── test_game.py         # win/lose/turn machine
└── scripts/
    └── verify.sh            # verification runner (see Verification section)
```

**Hard rule:** `src/moving_minesweeper/ui/` may import from `board.py`/`game.py`, but `board.py`/`game.py` MUST NOT import anything from `ui/` or from PySide6. Game logic is headless and testable without Qt.

---

## Determinism (critical for testing)

Randomness MUST go through an injectable RNG object, not module-level `random.*`. The `Game` constructor takes a `random.Random` instance (default `random.Random()`). Tests pass `random.Random(seed)` for reproducibility.

Forbidden in `board.py` / `game.py`:
- `import random` followed by `random.choice`, `random.randint`, etc. at module scope.
- `numpy.random` without a seeded generator passed in.

Allowed:
- `self._rng.choice(...)`, `self._rng.randint(...)` where `self._rng` was injected.

The verification script greps for this.

---

## Pre-flight

Before writing or modifying any code, run these checks from the repo root. If any fails, stop and surface the failure. Do not attempt to fix pre-flight issues by editing code — ask the user.

```bash
# 1. Python version
python3 -c 'import sys; assert sys.version_info >= (3,11), sys.version' \
  || { echo "Need Python 3.11+"; exit 1; }

# 2. Working tree clean (for modification tasks)
git status --porcelain | grep -q . \
  && { echo "Uncommitted changes — commit or stash first"; exit 1; }

# 3. Dependencies installed
python3 -c 'import PySide6, pytest, hypothesis' 2>/dev/null \
  || { echo "Missing deps. Run: uv pip install PySide6 pytest hypothesis"; exit 1; }

# 4. Existing tests pass (if any tests exist)
[ -d tests ] && pytest -q tests/ \
  || [ ! -d tests ] || { echo "Existing tests broken — fix before proceeding"; exit 1; }
```

Check 2 is waived only when the task is "bootstrap the project from empty" — i.e. there is no git history yet. In that case, initialize the repo and make an initial empty commit before starting execution.

---

## Execution procedure

Strictly ordered. Do not parallelize. Do not skip steps, even if they seem redundant. If the project already exists partially, start at the earliest step that has un-met post-conditions and walk forward from there.

### Step 1 — Confirm parameters with the user

Before writing code, confirm: grid dimensions (default 9x9), mine count (default 10), whether auto-flagged mines visually differ from player-flagged mines (default: same icon, acceptable). Do not guess — ask if unstated.

Post-condition: you have written the three values back to the user and they agreed.

### Step 2 — Scaffold project layout

Create the directory tree from "Project layout". Every file in the tree exists, even if only as a stub with a module docstring. `pyproject.toml` lists `PySide6`, `pytest`, `hypothesis` as deps.

Post-condition: `find src tests -name '*.py' | wc -l` ≥ 8, and `pytest --collect-only` runs without import errors (even if zero tests are collected yet).

### Step 3 — Implement `board.py` (pure model)

The `Board` class owns: grid dimensions, set of mine positions, set of revealed positions, set of flagged positions (distinguishing player-flagged vs auto-flagged), and adjacency computation.

Required methods:
- `place_mines(first_click: (int,int), rng)` — places K mines avoiding the first-click 3x3 neighborhood (I6).
- `reveal(pos) -> RevealResult` — returns one of `HIT_MINE`, `REVEALED(set_of_cells)` (flood-fill). Does NOT move mines — that is the caller's job.
- `toggle_flag(pos) -> bool` — toggles player flag. No-op on revealed cells. Returns new flag state.
- `move_mines(rng)` — applies one round of mine shuffling per rules 2–4. See algorithm below.
- `adjacent_count(pos) -> int` — counts mines in the 8-neighborhood of `pos`.
- `is_won() -> bool`, `is_lost() -> bool` (the latter is only true if `reveal` returned `HIT_MINE` on the last call; the board itself doesn't track that — store it in `game.py`).

**Mine movement algorithm (rule 2–4):**

```
1. Collect MOVABLE = { pos in mines | pos not in flagged_positions }
   (player_flagged + auto_flagged both count as flagged here)
2. Shuffle MOVABLE order using rng (so no positional bias).
3. For each m in MOVABLE:
     direction = rng.choice([UP, DOWN, LEFT, RIGHT, STAY])
     if direction == STAY: continue
     target = m + direction
     if target out of bounds: continue     # mine stays
     if target in mines: continue           # blocked by another mine (flagged or not)
     if target in flagged_positions: continue  # defensive; already covered by above
     # valid move
     mines.remove(m); mines.add(target)
     if target in revealed_positions:
         auto_flagged.add(target)
4. After all moves, assert invariants I1, I2, I3, I4 hold.
```

Note: step 3 checks `target in mines` against the *live* set that other iterations have already mutated. That's intentional — two mines can't swap or collide within the same turn.

Post-condition: `pytest tests/test_board.py` passes with at least:
- mine placement avoids first-click neighborhood,
- `reveal` flood-fills on zero,
- `toggle_flag` no-ops on revealed cells,
- `move_mines` produces exactly one of the valid outcomes per mine,
- adjacency count is correct after movement.

### Step 4 — Implement `game.py` (state machine)

Wraps `Board`. Owns turn counter, game status (`IN_PROGRESS`/`WON`/`LOST`), the injected RNG, and the first-click flag.

Required methods:
- `left_click(pos)` — if first click, place mines then reveal; else reveal. If `HIT_MINE`, set status=LOST and return. Otherwise, call `board.move_mines(rng)`, then check win.
- `right_click(pos)` — toggle flag. If it actually toggled (wasn't a no-op), call `board.move_mines(rng)` and check win. A no-op right-click (on a revealed cell) does NOT advance the turn.
- `status` property.

**Clarification on rule 2's "turn":** a right-click on a revealed cell does nothing and is NOT a turn. A right-click on a covered cell (flag on/off) IS a turn. A left-click on an already-revealed or already-flagged cell is NOT a turn. First-click-that-loses still counts (but then the game ends and movement doesn't run).

Post-condition: `pytest tests/test_game.py` passes.

### Step 5 — Implement invariant tests (`test_invariants.py`)

Use `hypothesis` to property-test: start from a random seed, play a random sequence of up to N clicks, after every turn assert I1, I2, I3, I4 hold. Also run a targeted test for I6 (first click is always safe — try 200 seeds).

Post-condition: `pytest tests/test_invariants.py` passes with no falsifying examples across at least 100 hypothesis examples.

### Step 6 — Implement UI (`ui/main_window.py`, `ui/cell_button.py`)

- `QMainWindow` holds a `QGridLayout` of `CellButton`s.
- `CellButton` is a `QPushButton` subclass that emits `left_clicked(pos)` and `right_clicked(pos)` signals (override `mousePressEvent`).
- Main window owns a `Game` instance and re-renders cells after every turn.
- Status bar shows: `Mines: X | Flagged: Y | Turns: Z | Status: ...`.
- No game logic in UI layer. UI only calls `game.left_click`/`game.right_click` and reads state.

Post-condition: `python -m moving_minesweeper` opens a window; clicks work; `grep -rE "import random|from random import" src/moving_minesweeper/ui/` returns nothing.

### Step 7 — Run full verification

```bash
./scripts/verify.sh
```

If this exits non-zero, go to "Handling verification failures" below.

---

## Verification

Create `scripts/verify.sh` with the content below (or update it if it already exists). This script is part of the harness, not optional.

```bash
#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")/.."

failed=()
run() {
  local name="$1"; shift
  if "$@" >/tmp/vcheck.out 2>&1; then
    echo "  ✓ $name"
  else
    echo "  ✗ $name" >&2
    sed 's/^/      /' /tmp/vcheck.out >&2
    failed+=("$name")
  fi
}

# V1 — layout
run "layout-exists" bash -c '
  test -f src/moving_minesweeper/board.py &&
  test -f src/moving_minesweeper/game.py &&
  test -f src/moving_minesweeper/rng.py &&
  test -f src/moving_minesweeper/ui/main_window.py &&
  test -f src/moving_minesweeper/ui/cell_button.py &&
  test -f src/moving_minesweeper/__main__.py'

# V2 — logic layer has no Qt imports
run "logic-has-no-qt" bash -c '
  ! grep -rE "from PySide6|import PySide6|from PyQt|import PyQt" \
    src/moving_minesweeper/board.py \
    src/moving_minesweeper/game.py \
    src/moving_minesweeper/rng.py'

# V3 — no module-level random in logic layer
run "deterministic-rng" bash -c '
  ! grep -nE "^[[:space:]]*(import random|from random import)" \
    src/moving_minesweeper/board.py \
    src/moving_minesweeper/game.py |
  grep -v "^[[:space:]]*#"'

# V4 — unit tests pass
run "unit-tests" pytest -q tests/test_board.py tests/test_movement.py tests/test_game.py

# V5 — invariant property tests pass
run "invariant-tests" pytest -q tests/test_invariants.py

# V6 — no TODO/FIXME/pass-only stubs left in src
run "no-stubs" bash -c '
  ! grep -rnE "(TODO|FIXME|XXX|raise NotImplementedError)" src/ &&
  ! grep -rnE "^[[:space:]]*pass[[:space:]]*$" src/moving_minesweeper/board.py src/moving_minesweeper/game.py'

# V7 — no debug prints
run "no-debug-prints" bash -c '
  ! grep -rnE "^[[:space:]]*print\(" src/moving_minesweeper/'

# V8 — entry point works (smoke test, headless)
run "entrypoint-imports" bash -c '
  QT_QPA_PLATFORM=offscreen timeout 5 python -c "
import moving_minesweeper.__main__ as m
from moving_minesweeper.game import Game
import random
g = Game(9, 9, 10, rng=random.Random(0))
g.left_click((4,4))
assert g.status.name == \"IN_PROGRESS\"
print(\"smoke ok\")
"'

# V9 — pyproject has required deps
run "pyproject-deps" python3 -c '
import tomllib, sys
cfg = tomllib.load(open("pyproject.toml","rb"))
deps_txt = str(cfg)
for d in ["PySide6","pytest","hypothesis"]:
    assert d.lower() in deps_txt.lower(), f"missing dep: {d}"
'

if [ ${#failed[@]} -gt 0 ]; then
  echo ""
  echo "FAILED: ${failed[*]}" >&2
  exit 1
fi
echo ""
echo "All verification checks passed."
```

### Handling verification failures

1. Read the exact output — it tells you which check failed and why.
2. Attempt at most **2 fix cycles**. One cycle = diagnose root cause → minimal targeted fix → re-run `verify.sh`.
3. If still failing after 2 cycles, stop and report to the user:
   - which checks are still red,
   - what you tried in each cycle,
   - your current hypothesis for why it's not converging.

Do NOT keep making speculative edits beyond 2 cycles — that's how invariants silently break.

---

## Completion criteria

Done when ALL of these are true:

- [ ] Pre-flight passed
- [ ] All 7 execution steps completed
- [ ] `./scripts/verify.sh` exits 0
- [ ] User has seen the summary below

Print on completion:

```
HARNESS: moving-minesweeper
Status: COMPLETE
Pre-flight: OK
Execution: 7/7 steps
Verification: 9/9 checks passed
Changes: <one-line summary of what was built or modified>
```

---

## Known failure modes this harness catches

| Failure mode | Caught by |
|---|---|
| Mines move BEFORE the click resolves (wrong order) | test_game.py ordering asserts + invariant tests (Step 5) |
| A mine moves into an already-revealed cell but isn't auto-flagged | I3 assertion inside `move_mines` + `test_invariants.py` |
| Two mines end up on the same cell after movement | I2 hypothesis check |
| Mine count changes over time (mine "escapes" via bad indexing) | I1 hypothesis check |
| First click kills the player | I6 dedicated test (Step 5) |
| Player-flagged mine moves anyway | I3/I4 in invariant tests |
| Right-click on revealed cell advances the turn | `test_game.py` turn-counter asserts (Step 4) |
| Game logic imports PySide6, can't be tested headless | V2 |
| Non-deterministic tests (random module used directly) | V3 |
| UI re-renders but adjacency numbers reflect pre-movement state | I5 in invariant tests |
| Debug `print` left in final code | V7 |
| Stub methods (`pass`, `NotImplementedError`) shipped to main | V6 |
| Win condition fires when mines revealed but not flagged | I7 in `test_game.py` |

If a failure mode occurs that isn't in this table, add it here along with the new check that catches it. Do not just fix the symptom.

---

## Quick reference for common tasks

**"Add a difficulty level."** This changes grid/mine count only — stays in scope. Run the full harness. New difficulties must come with a test that runs invariant checks at that size.

**"Change the mine movement rules."** Out of scope for this harness as-is. Ask the user whether to update the rules section above (rule 2) and adjust all invariants and tests accordingly — that is itself a full harness run, not a patch.

**"Fix a bug in movement."** In scope. Start at Step 3. Add a regression test that fails before the fix and passes after, in `test_movement.py` or `test_invariants.py`. Full `verify.sh` must pass.

**"Make the UI prettier."** In scope but touches `ui/` only. V2 and V3 still apply — do not let styling bleed into `board.py`/`game.py`. Run `verify.sh` even for UI-only changes.
# Moving Minesweeper

Classic Minesweeper with a twist: **mines shuffle one step after every player turn**.

## Rules

1. Standard Minesweeper base — left-click to reveal, right-click to flag, numbers show adjacent mine count, flood-fill on zero.
2. After each turn (reveal or flag toggle), every unflagged mine randomly moves one cell (up/down/left/right) or stays.
3. A mine that moves into a revealed cell becomes **auto-flagged** and stops moving permanently.
4. Flagged mines (both player-flagged and auto-flagged) are frozen — they don't move and block other mines.

## Difficulty Presets

| Preset | Grid | Mines |
|---|---|---|
| Beginner | 9×9 | 10 |
| Intermediate | 16×16 | 40 |
| Expert | 30×16 | 99 |
| Custom | Free input | Free input |

## Getting Started

### Requirements

- Python 3.12+
- PySide6, pytest, hypothesis

### Install

```bash
uv pip install PySide6 pytest hypothesis
```

### Run

```bash
PYTHONPATH=src python -m moving_minesweeper
```

### Test

```bash
pytest tests/
```

### Verify

```bash
bash scripts/verify.sh
```

## Project Structure

```
src/moving_minesweeper/
├── board.py          # Pure model: grid, mines, reveal, movement
├── game.py           # State machine: turns, win/lose, difficulty presets
├── rng.py            # Injectable RNG for deterministic testing
├── ui/
│   ├── main_window.py   # PySide6 main window + difficulty dialog
│   └── cell_button.py   # Cell widget with left/right click signals
└── __main__.py       # Entry point
```

Game logic (`board.py`, `game.py`) has zero UI dependencies and is fully testable headless.

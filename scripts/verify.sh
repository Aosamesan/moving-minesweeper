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
  PYTHONPATH=src QT_QPA_PLATFORM=offscreen timeout 5 python -c "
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

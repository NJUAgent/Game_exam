#!/usr/bin/env bash
# Run in the matching pinned image (game_first_exam/tests/envs). Missing dependencies are failures, never skips.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$root"
case "${1:-common}" in
  common)
    for module in test_game_registry test_game_exams test_game_startup_readiness test_game_submissions; do
      python3 -m unittest discover -s game_first_exam/tests -p "$module.py"
    done
    python3 -m unittest discover -s game_first_exam/tests -p 'test_layout.py'
    python3 -m unittest discover -s game_first_exam/tests -p 'test_game_service.py'
    python3 -m unittest discover -s game_first_exam/tests -p 'test_game_configuration.py'
    python3 -m unittest discover -s game_first_exam/tests -p 'test_games_runner.py'
    python3 -m unittest discover -s game_first_exam/tests -p 'test_game_runtime.py'
    python3 -m unittest discover -s game_first_exam/tests -p 'test_game_connection.py'
    python3 -m unittest discover -s game_first_exam/tests -p 'test_game_modes.py'
    ;;
  tetris|game2048|coinrun)
    python3 game_first_exam/tests/test_${1}_contract.py
    python3 game_first_exam/tests/test_${1}_native.py
    if [ "$1" = tetris ] || [ "$1" = game2048 ]; then python3 game_first_exam/tests/compare_frozen_tasks.py "$1"; fi
    if [ "$1" = coinrun ] && [ -d game_first_exam/benchmarks/procgen ]; then python3 game_first_exam/tests/compare_frozen_procgen.py; fi
    ;;
  overcooked|microrts|football)
    python3 game_first_exam/tests/test_${1}_native.py
    ;;
  minihack)
    export GAME_TEST_BENCHMARK=minihack
    python3 game_first_exam/tests/test_game_adapters.py
    python3 game_first_exam/tests/test_minihack.py
    python3 game_first_exam/tests/test_game_modes_native.py
    ;;
  minigrid|crafter|textworld|babaisai)
    export GAME_TEST_BENCHMARK="$1"
    python3 game_first_exam/tests/test_game_adapters.py
    python3 game_first_exam/tests/test_game_native_settings.py
    if [ "$1" = crafter ]; then python3 game_first_exam/tests/test_game_modes_native.py; fi
    if [ "$1" = babaisai ]; then python3 game_first_exam/tests/test_babaisai.py; fi
    ;;
  *) echo "unknown game test environment: $1" >&2; exit 2 ;;
esac

# Sliding 15-Puzzle Blitz: Fastest Solver

[![make.fun · u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/duborui117-jpg/sliding-15-puzzle-blitz/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/duborui117-jpg/sliding-15-puzzle-blitz/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

Exact Python 3.13 solver for the [make.fun](https://make.fun) Sliding 15-Puzzle Blitz bounty.

## Method
- **Heuristic**: Dual 5-5-5 additive pattern databases plus diagonal reflections (taking the max of 4 admissible disjoint partitions), stored as raw-deflated base64 in `table.txt` with O(1) incremental base-16 index updates.
- **Search**: Exact bucketed A* with pathmax clamping, reopening on shorter paths, and highest-`g`-first tie-breaking within each `f`-round to prove the exact optimal move count for every board.

## Run
```bash
python3 -P -s main.py
```
Reads `/input/<id>.in` (or `$MAKEFUN_INPUT_DIR`) and writes exact optimal move counts to `/output/<id>.out` (or `$MAKEFUN_OUTPUT_DIR`).

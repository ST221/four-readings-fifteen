# Four Readings: least moves for the 15-puzzle

[![make.fun · u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/ST221/four-readings-fifteen/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/ST221/four-readings-fifteen/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

`python3 -P -s main.py` reads `/input/<id>.in` (boards of four lines) and writes the fewest moves of each to `/output/<id>.out`.

- Exact A* in rounds of growing bound. A round ends only when every board within the bound is opened, so each answer is proven.
- The bound comes from additive pattern tables: two divisions of the tiles into 5 + 5 + 5, each read directly and mirrored. A reading never overshoots.
- `tables.txt` holds the six tables (moves over the Manhattan distance, halved, at most 3; two bits an entry), deflated, as base64. They were worked out beforehand by a breadth-first search over each group's cells and the blank.
- Standard library only.

MIT license.

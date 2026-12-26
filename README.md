# Four Readings: least moves for the 15-puzzle

[![make.fun · u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/ST221/four-readings-fifteen/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/ST221/four-readings-fifteen/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

`python3 -P -s main.py` reads `/input/<id>.in` (boards of four lines) and writes the fewest moves of each to `/output/<id>.out`.

- Exact A* in rounds of growing bound. A round ends only when every board within the bound is opened, so each answer is proven.
- The bound comes from additive pattern tables: two divisions of the tiles into 5 + 5 + 5, each read directly and mirrored. A reading never overshoots.
- Each entry holds two numbers, for the blank in the left and in the right half of the board. That opens about a quarter fewer boards than one number does.
- A move over the round's bound is only noted; it is worked out when a later round takes it up. Most are never needed.
- `tables.txt` holds the six tables (moves over the Manhattan distance, halved, at most 3), deflated together and written as base64. They were worked out beforehand by a breadth-first search over a group's cells and the blank. Entries that 20,500 random boards never asked for may hold a lower number, which packs smaller and still never overshoots.
- An opened board carries the places of its twelve groups in the tables, so a move adds a small constant to four of them.
- The program ends with `os._exit(0)` once the answers are written and the file is closed, and runs without the garbage collector: only the small table of steps refers to itself, and it is needed to the end.
- The search loop is written for Python 3.13's merged instructions: its most used names are the first sixteen of the function, and the steps of one reading share a line.
- Standard library only.

MIT license.

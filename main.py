"""Fewest moves for 15-puzzle boards: an exact A* in rounds of growing bound.

Bound: additive pattern tables. The fifteen tiles are divided into three groups of five; a table gives,
for the cells of one group, the moves its tiles need beyond their Manhattan distance. Two divisions,
each read directly and in the mirror (rows for columns), make four readings, and each of them never
overshoots. A round opens every board whose moves made plus largest reading are within the round's
bound. It ends when none is left, and only then the bound grows by two, so the first solution met has
the fewest moves.

A state is one long integer: the board (four bits a cell), then for each reading the cells of the
tiles (four bits a tile, a group's five tiles side by side), then the Manhattan distance on top. A move
adds one constant to it.
"""
import os
from binascii import a2b_base64
from zlib import decompress

GROUPS = (((1, 5, 6, 9, 13), (2, 3, 4, 7, 8), (10, 11, 12, 14, 15)),
          ((1, 2, 5, 9, 10), (3, 4, 6, 7, 8), (11, 12, 13, 14, 15)))
LOW = (1 << 20) - 1
TOP = 64 + 4 * 60


def load():
    """The six tables, one byte an entry: moves over the Manhattan distance, halved."""
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, 'tables.txt'), 'rb') as f:
        planes = decompress(a2b_base64(f.read()), -15, 1 << 21)
    pick = [bytes([v >> s & 3 for v in range(256)]) for s in (0, 2, 4)]
    return [[planes[d << 20:d + 1 << 20].translate(p) for p in pick] for d in (0, 1)]


def layout(tables):
    """For each tile and reading: the group's table, the group's place in the state, the tile's in it."""
    where = [None] * 16
    for tile in range(1, 16):
        row, col = divmod(tile - 1, 4)
        spots = []
        for d in (0, 1):
            for mirror, name in ((0, tile), (1, col * 4 + row + 1)):
                for j, group in enumerate(GROUPS[d]):
                    if name in group:
                        start = 64 + 60 * (2 * d + mirror) + 20 * j
                        spots.append((tables[d][j], start, 4 * group.index(name), mirror))
        where[tile] = spots
    return where


def turn(cell):
    return cell % 4 * 4 + cell // 4


def moves(where):
    """steps[node]: for each way on, the shift to the cell the tile leaves and one row a tile.

    A node is the blank's cell and the cell it came from (16 for none), so no move is taken back."""
    near = [[c for c in (b - 4, b - 1, b + 1, b + 4)
             if 0 <= c < 16 and (c // 4 == b // 4 or c % 4 == b % 4)] for b in range(16)]
    rows = {}
    for b in range(16):
        for q in near[b]:
            line = [None]
            for tile in range(1, 16):
                row, col = divmod(tile - 1, 4)
                far = (abs(b // 4 - row) + abs(b % 4 - col)) > (abs(q // 4 - row) + abs(q % 4 - col))
                add = tile * ((1 << 4 * b) - (1 << 4 * q)) + ((1 if far else -1) << TOP)
                entry = []
                for table, start, place, mirror in where[tile]:
                    step = ((turn(b) - turn(q)) if mirror else (b - q)) << place
                    add += step << start
                    entry += table, start, step
                line.append((add, int(far), *entry))
            rows[b, q] = line
    return [[(4 * q, rows[b, q], q * 17 + b) for q in near[b] if q != p] if b < 16 else []
            for b in range(16) for p in range(17)]


def solve(cells, where, steps, goal):
    state = 0
    base = 0
    for cell, tile in enumerate(cells):
        if tile:
            state += tile << 4 * cell
            row, col = divmod(tile - 1, 4)
            base += abs(cell // 4 - row) + abs(cell % 4 - col)
            for _, start, place, mirror in where[tile]:
                state += (turn(cell) if mirror else cell) << start + place
    state += base << TOP
    if state == goal:
        return 0
    readings = [[(where[t][r][0], where[t][r][1]) for t in range(1, 16)] for r in range(4)]
    readings = [list({start: (table, start) for table, start in r}.values()) for r in readings]
    (ta, a), (tb, b), (tc, c) = readings[0]
    (td, d), (te, e), (tf, f) = readings[1]
    (tg, g), (th, h), (ti, i) = readings[2]
    (tj, j), (tk, k), (tl, l) = readings[3]
    low = LOW
    best = {}
    seen = best.get
    # later[g]: boards g moves from the start whose bound is over the round's, as (state, node)
    later = [[] for _ in range(81)]
    later[0].append((state, cells.index(0) * 17 + 16))
    bound = base
    while True:
        # Take up what waited: every reading is made anew, as a board waits on the first one over.
        stack = []
        waiting = later
        later = [[] for _ in range(81)]
        for made, boards in enumerate(waiting):
            for item in boards:
                s, node = item
                room = bound - made - (s >> TOP) >> 1
                w = room - ta[s >> a & low] - tb[s >> b & low] - tc[s >> c & low]
                x = room - td[s >> d & low] - te[s >> e & low] - tf[s >> f & low]
                y = room - tg[s >> g & low] - th[s >> h & low] - ti[s >> i & low]
                z = room - tj[s >> j & low] - tk[s >> k & low] - tl[s >> l & low]
                if w < 0 or x < 0 or y < 0 or z < 0:
                    later[made].append(item)
                elif seen(s, 99) > made:
                    best[s] = made
                    stack.append((s, node, made, w, x, y, z))
        while stack:
            s, node, made, w, x, y, z = stack.pop()
            if best[s] < made:
                continue
            made += 1
            for shift, row, after in steps[node]:
                add, far, t1, s1, d1, t2, s2, d2, t3, s3, d3, t4, s4, d4 = row[s >> shift & 15]
                n = s >> s1 & low
                w2 = w - far + t1[n] - t1[n + d1]
                if w2 >= 0:
                    n = s >> s2 & low
                    x2 = x - far + t2[n] - t2[n + d2]
                    if x2 >= 0:
                        n = s >> s3 & low
                        y2 = y - far + t3[n] - t3[n + d3]
                        if y2 >= 0:
                            n = s >> s4 & low
                            z2 = z - far + t4[n] - t4[n + d4]
                            if z2 >= 0:
                                n = s + add
                                if n == goal:
                                    return made
                                if seen(n, 99) > made:
                                    best[n] = made
                                    stack.append((n, after, made, w2, x2, y2, z2))
                                continue
                later[made].append((s + add, after))
        bound += 2


def main():
    source = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    target = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    where = layout(load())
    steps = moves(where)
    goal = 0
    for tile in range(1, 16):
        goal += tile << 4 * (tile - 1)
        for _, start, place, mirror in where[tile]:
            goal += (turn(tile - 1) if mirror else tile - 1) << start + place
    for name in os.listdir(source):
        if name.endswith('.in'):
            with open(os.path.join(source, name), 'rb') as f:
                numbers = list(map(int, f.read().split()))
            answers = [solve(numbers[at:at + 16], where, steps, goal) for at in range(0, len(numbers), 16)]
            with open(os.path.join(target, name[:-3] + '.out'), 'w') as f:
                f.write('\n'.join(map(str, answers)) + '\n')


main()

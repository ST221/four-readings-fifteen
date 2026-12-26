"""Fewest moves for 15-puzzle boards: an exact A* in rounds of growing bound.

Bound: additive pattern tables. The fifteen tiles are divided into three groups of five; a table gives,
for the cells of one group, the moves its tiles need beyond their Manhattan distance. Two divisions,
each read directly and in the mirror (rows for columns), make four readings, and each of them never
overshoots. A round opens every board whose moves made plus largest reading are within the round's
bound. It ends when none is left, and only then the bound grows by two, so the first solution met has
the fewest moves.

A table keeps two numbers an entry, for the blank in the left and in the right half of the board: the
fewest moves of the group with the blank anywhere in that half. A mirrored reading takes the half of
the mirrored blank, which is the upper or lower half of the board.

A state is one long integer: for each reading the cells of the tiles (four bits a tile, a group's five
tiles side by side), then the board (four bits a cell). A move adds one constant to it.
"""
import os
from binascii import a2b_base64
from zlib import decompress

GROUPS = (((13, 1, 6, 5, 9), (2, 4, 7, 8, 3), (10, 12, 15, 11, 14)),
          ((1, 9, 10, 2, 5), (6, 4, 3, 8, 7), (13, 12, 15, 11, 14)))
LOW = (1 << 20) - 1
BOARD = 240  # the board stands above the readings
HALF = bytes(v & 15 for v in range(256)), bytes(v >> 4 for v in range(256))


def load():
    """The six tables, one byte an entry: moves over the Manhattan distance, halved, at most 3.

    The low four bits are for a blank in the left half of the board, the high four for the right half.
    A sum of three entries stays under 16 in each half, so one small integer carries both sums."""
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, 'tables.txt'), 'rb') as f:
        tables = [decompress(a2b_base64(line), -15, 1 << 20) for line in f]
    return tables[:3], tables[3:]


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
                        start = 180 - 60 * (2 * d + mirror) + 20 * j
                        spots.append((tables[d][j], start, 4 * group.index(name), mirror))
        where[tile] = spots
    return where


def turn(cell):
    return cell % 4 * 4 + cell // 4


def moves(where):
    """steps[node]: for each way on, the shift to the cell the tile leaves, one row a tile, the node after
    it, and what picks the blank's half out of a direct and out of a mirrored sum.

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
                add = tile * ((1 << 4 * b) - (1 << 4 * q)) << BOARD
                entry = []
                for table, start, place, mirror in where[tile]:
                    step = ((turn(b) - turn(q)) if mirror else (b - q)) << place
                    add += step << start
                    entry += table, start, step
                line.append((add, int(far), *entry))
            rows[b, q] = line
    return [[(BOARD + 4 * q, rows[b, q], q * 17 + b, HALF[q % 4 > 1], HALF[q > 7]) for q in near[b] if q != p]
            for b in range(16) for p in range(17)]


def solve(cells, where, steps, goal):
    state = 0
    for cell, tile in enumerate(cells):
        if tile:
            state += tile << BOARD + 4 * cell
            for _, start, place, mirror in where[tile]:
                state += (turn(cell) if mirror else cell) << start + place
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
    w = ta[state >> a & low] + tb[state >> b & low] + tc[state >> c & low]
    x = td[state >> d & low] + te[state >> e & low] + tf[state >> f & low]
    y = tg[state >> g & low] + th[state >> h & low] + ti[state >> i & low]
    z = tj[state >> j & low] + tk[state >> k & low] + tl[state >> l & low]
    # An item: state, node, moves made, room = (bound - made - Manhattan distance) / 2, four readings
    # (each with both halves' sums).
    # A board is within the round's bound while no reading is over the room. The first round's bound is
    # the start's own; one that is over waits for the next round. Most that wait are never needed, so only
    # the move is put down, in later[moves made by the board it leaves]: that board's item, the move, the
    # way (a row of steps) and the room in the next round. The first wait is a move of nothing.
    blank = cells.index(0)
    half, tall = HALF[blank % 4 > 1], HALF[blank > 7]
    room = max(half[w], tall[x], half[y], tall[z])
    start = 0, None, blank * 17 + 16, half, tall
    still = (0, 0, ta, a, 0, td, d, 0, tg, g, 0, tj, j, 0)
    later = [[((state, 0, -1, room, w, x, y, z), still, start, room)]]
    while True:
        waiting = later
        later = [[] for _ in range(82)]
        while waiting:
            boards = waiting.pop()
            while boards:
                # Take up what waited, most moves made first.
                item, move, way, left = boards.pop()
                _, _, after, half, tall = way
                s, node, made, room, w, x, y, z = item
                add, far, t1, s1, d1, t2, s2, d2, t3, s3, d3, t4, s4, d4 = move
                n = s >> s1 & low
                w += t1[n + d1] - t1[n]
                n = s >> s2 & low
                x += t2[n + d2] - t2[n]
                n = s >> s3 & low
                y += t3[n + d3] - t3[n]
                n = s >> s4 & low
                z += t4[n + d4] - t4[n]
                if half[w] > left or tall[x] > left or half[y] > left or tall[z] > left:
                    later[made].append((item, move, way, left + 1))
                    continue
                s += add
                made += 1
                if s == goal:
                    return made
                stack = [(s, after, made, left, w, x, y, z)]
                while stack:
                    item = stack.pop()
                    s, node, made, room, w, x, y, z = item
                    if seen(s, 99) <= made:
                        continue
                    best[s] = made
                    wait = later[made].append
                    made += 1
                    for way in steps[node]:
                        shift, row, after, half, tall = way
                        move = row[s >> shift & 15]
                        add, far, t1, s1, d1, t2, s2, d2, t3, s3, d3, t4, s4, d4 = move
                        left = room - far
                        n = s >> s1 & low
                        w2 = w - t1[n] + t1[n + d1]
                        if half[w2] <= left:
                            n = s >> s2 & low
                            x2 = x - t2[n] + t2[n + d2]
                            if tall[x2] <= left:
                                n = s >> s3 & low
                                y2 = y - t3[n] + t3[n + d3]
                                if half[y2] <= left:
                                    n = s >> s4 & low
                                    z2 = z - t4[n] + t4[n + d4]
                                    if tall[z2] <= left:
                                        n = s + add
                                        if n == goal:
                                            return made
                                        stack.append((n, after, made, left, w2, x2, y2, z2))
                                        continue
                        wait((item, move, way, left + 1))


def main():
    source = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    target = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    where = layout(load())
    steps = moves(where)
    goal = 0
    for tile in range(1, 16):
        goal += tile << BOARD + 4 * (tile - 1)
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

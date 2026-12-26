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
import gc
import os
from binascii import a2b_base64
from zlib import decompress


def encode(cells):
    """The state of a board given as its sixteen numbers."""
    state = 0
    for cell, tile in enumerate(cells):
        state += tile << 240 + 4 * cell
        for r, (_, start, place) in enumerate(spots[tile]):
            state += (cell % 4 * 4 + cell // 4 if r & 1 else cell) << start + place
    return state


def solve(state, blank, steps, goal, low):
    if state == goal:
        return 0
    # Four readings, each with the sums for both halves: the low four bits and the high four.
    w, x, y, z = [sum(tables[r // 2 * 3 + j][state >> 180 - 60 * r + 20 * j & low] for j in (0, 1, 2))
                  for r in (0, 1, 2, 3)]
    half, tall = HALF[blank % 4 > 1], HALF[blank > 7]
    # All in units of two moves over the start's Manhattan distance: the round's bound, and an item's
    # cost, which grows by one with every move that takes a tile away from its place.
    bound = max(half[w], tall[x], half[y], tall[z])
    best = {}
    seen = best.get
    # An item: state, node, moves made, cost, readings. The boards still to open in this round are first
    # those in stack, then the ones that waited for it, most moves made first. A move over the bound is
    # put down in later[moves made] as (item, way) and worked out only when its round takes it up.
    stack = [(state, blank * 17 + 16, 0, 0, w, x, y, z)]
    boards = []
    waiting = []
    later = [[] for _ in range(82)]
    while True:
        if stack:
            item = stack.pop()
            s, node, made, cost, w, x, y, z = item
            if seen(s, 99) <= made:
                continue
            best[s] = made
            ways = steps[node]
        elif boards:
            item, way = boards.pop()
            s, node, made, cost, w, x, y, z = item
            ways = way,
        elif waiting:
            boards = waiting.pop()
            continue
        else:
            # Every board within the bound is opened and none is the solved one.
            bound += 1
            waiting = later
            later = [[] for _ in waiting]
            continue
        wait = later[made].append
        made += 1
        room = bound - cost
        for way in ways:
            shift, row, after, half, tall = way
            add, far, t1, s1, d1, t2, s2, d2, t3, s3, d3, t4, s4, d4 = row[s >> shift & 15]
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
                            stack.append((n, after, made, cost + far, w2, x2, y2, z2))
                            continue
            wait((item, way))


gc.disable()
# Six tables, one byte an entry: moves over the Manhattan distance, halved, at most 3; the low four bits
# for a blank in the left half, the high four for the right. A sum of three entries stays under 16 in
# each, so one small integer carries both sums.
with open(os.path.dirname(os.path.abspath(__file__)) + '/tables.txt', 'rb') as f:
    tables = [decompress(a2b_base64(line), -15, 1 << 20) for line in f]
HALF = bytes([v & 15 for v in range(256)]), bytes([v >> 4 for v in range(256)])

# spots[tile]: for each reading the group's table, the group's place in the state, the tile's place in it.
spots = [[] for _ in range(16)]
for r in (0, 1, 2, 3):
    for i, tile in enumerate(((13, 1, 6, 5, 9, 2, 4, 7, 8, 3, 10, 12, 15, 11, 14),
                              (1, 9, 10, 2, 5, 6, 4, 3, 8, 7, 13, 12, 15, 11, 14))[r // 2]):
        if r & 1:
            tile = (tile - 1) % 4 * 4 + (tile - 1) // 4 + 1
        spots[tile].append((tables[r // 2 * 3 + i // 5], 180 - 60 * r + i // 5 * 20, i % 5 * 4))

# steps[node]: for each way on, the shift to the cell the tile leaves, one row a tile (what the move adds
# to the state, whether the tile goes away from its place, and three numbers a reading), the node after
# it, and what picks the blank's half out of a direct and out of a mirrored sum. A node is the blank's
# cell and the cell it came from (16 for none), so no move is taken back.
steps = [[] for _ in range(272)]
for d in (-4, -1, 1, 4):
    tails = []
    for spot in spots:
        add = 0
        tail = []
        for r, (table, start, place) in enumerate(spot):
            step = (4 // d if r & 1 else d) << place
            add += step << start
            tail += table, start, step
        tails.append((add, tail))
    for q in range(16):
        b = q + d
        if 0 <= b < 16 and (d & 3 == 0 or b // 4 == q // 4):
            row = []
            for tile, (add, tail) in enumerate(tails, -1):
                far = b // 4 > tile // 4 if d == 4 else b // 4 < tile // 4 if d == -4 else (
                    b % 4 > tile % 4 if d == 1 else b % 4 < tile % 4)
                row.append((add + (tile + 1 << 240 + 4 * b) - (tile + 1 << 240 + 4 * q), int(far), *tail))
            way = 240 + 4 * q, row, q * 17 + b, HALF[q % 4 > 1], HALF[q > 7]
            for p in range(17):
                if p != q:
                    steps[b * 17 + p].append(way)

goal = encode([*range(1, 16), 0])
source = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
for name in os.listdir(source):
    if name.endswith('.in'):
        with open(source + '/' + name, 'rb') as f:
            numbers = list(map(int, f.read().split()))
        answers = ''
        while numbers:
            cells = numbers[:16]
            del numbers[:16]
            answers += f'{solve(encode(cells), cells.index(0), steps, goal, (1 << 20) - 1)}\n'
        with open(os.environ.get('MAKEFUN_OUTPUT_DIR', '/output') + '/' + name[:-3] + '.out', 'w') as f:
            f.write(answers)
# Everything is written and closed: skip the interpreter's clearing up.
os._exit(0)

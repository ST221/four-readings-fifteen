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

Entries that no board has, or that 20,500 random boards never asked for, may hold less than the true
number, so that the tables pack smaller. A lower number never overshoots either.

An opened board carries the places of its twelve groups in the table, so a move adds one small constant
to four of them and nothing has to be cut out of a long integer.
"""
import gc
import os
from binascii import a2b_base64
from zlib import decompress


def solve(table, index):
    # Python 3.13 merges two loads or stores into one step when both names are among the first sixteen of
    # the function and stand on one source line: hence this line, and the long lines in the loop below.
    n = moved = tile = w = x = z = g1 = d1 = g2 = d2 = g3 = d3 = g4 = d4 = 0
    cells = index
    # The board as one integer, four bits a cell, and the list of its places: twelve in the table (three
    # groups for each of the four readings), then the tile of every cell.
    board = 0
    index = [j << 20 for j in (0, 1, 2, 0, 1, 2, 3, 4, 5, 3, 4, 5)] + cells
    for cell, tile in enumerate(cells):
        board += tile << 4 * cell
        for r, (group, place) in enumerate(spots[tile]):
            index[group] += (cell % 4 * 4 + cell // 4 if r & 1 else cell) << place
    if board == GOAL:
        return 0
    blank = cells.index(0)
    # Four readings, each with the sums for both halves: the low four bits and the high four.
    w, x, y, z = [table[index[r]] + table[index[r + 1]] + table[index[r + 2]] for r in (0, 3, 6, 9)]
    half, tall = HALF[blank % 4 > 1], HALF[blank > 7]
    # All in units of two moves over the start's Manhattan distance: the round's bound, and an item's
    # cost, which grows by one with every move that takes a tile away from its place.
    bound = max(half[w], tall[x], half[y], tall[z])
    # Fewest moves made to each board opened. The solved one is in it from the start, so it is noticed by
    # the look-up every board gets.
    best = {GOAL: -1}
    # An item: board, ways on, moves made, cost, readings, places. The boards still to open in this round
    # are first those in stack, then the ones that waited for it, most moves made first. A move over the
    # bound is put down in later[moves made], the item and then the way (in a list of its own), and worked
    # out only when its round takes it up.
    stack = [(board, steps[blank * 17 + 16], 0, 0, w, x, y, z, index)]
    boards = []
    waiting = []
    later = [[] for _ in range(82)]
    while True:
        if stack:
            item = stack.pop()
            s, ways, made, cost, w, x, y, z, index = item
            if s in best and best[s] <= made:
                if s == GOAL:
                    return made
                continue
            best[s] = made
        elif boards:
            ways = boards.pop()
            item = boards.pop()
            s, _, made, cost, w, x, y, z, index = item
        elif waiting:
            boards = waiting.pop()
            continue
        else:
            # Every board within the bound is opened and none is the solved one.
            bound += 1
            waiting = later
            later = [[] for _ in waiting]
            continue
        put_off = later[made]
        made += 1
        room = bound - cost
        for way in ways:
            single, here, n, moved, after, half, tall = way; tile = index[n]
            add, far, g1, d1, g2, d2, g3, d3, g4, d4 = moved[tile]; left = room - far
            n = index[g1]; d1 += n; w2 = w - table[n] + table[d1]
            if half[w2] <= left:
                n = index[g2]; d2 += n; x2 = x - table[n] + table[d2]
                if tall[x2] <= left:
                    n = index[g3]; d3 += n; y2 = y - table[n] + table[d3]
                    if half[y2] <= left:
                        n = index[g4]; d4 += n; z2 = z - table[n] + table[d4]
                        if tall[z2] <= left:
                            moved = index.copy()
                            moved[g1] = d1; moved[g2] = d2; moved[g3] = d3; moved[g4] = d4; moved[here] = tile
                            stack.append((s + add, after, made, cost + far, w2, x2, y2, z2, moved))
                            continue
            put_off.append(item); put_off.append(single)


gc.disable()
# Six tables side by side, one byte an entry: moves over the Manhattan distance, halved, at most 3; the
# low four bits for a blank in the left half, the high four for the right. A sum of three entries stays
# under 16 in each, so one small integer carries both sums.
with open(os.path.dirname(os.path.abspath(__file__)) + '/tables.txt', 'rb') as f:
    table = decompress(a2b_base64(f.read()), -15, 6 << 20)
HALF = tuple([v & 15 for v in range(256)]), tuple([v >> 4 for v in range(256)])

# spots[tile]: for each reading the group's number in a board's list, and the tile's place in the group.
spots = [[] for _ in range(16)]
for r in (0, 1, 2, 3):
    for i, tile in enumerate(((13, 1, 6, 5, 9, 2, 4, 7, 8, 3, 10, 12, 15, 11, 14),
                              (1, 9, 10, 2, 5, 6, 4, 3, 8, 7, 13, 12, 15, 11, 14))[r // 2]):
        if r & 1:
            tile = (tile - 1) % 4 * 4 + (tile - 1) // 4 + 1
        spots[tile].append((r * 3 + i // 5, i % 5 * 4))

# steps[node]: for each way on, a list with this way alone, where the board's list keeps the cell the tile goes to and the cell it leaves, one
# row a tile (what the move adds to the board, whether the tile goes away from its place, and for each
# reading the group and what is added to its place in the table), the ways on after it, and what picks the
# blank's half out of a direct and out of a mirrored sum. A node is the blank's cell and the cell it came
# from (16 for none), so no move is taken back.
steps = [[] for _ in range(272)]
for d in (-4, -1, 1, 4):
    # For each tile the row or column of its home, and what its step adds in the four readings.
    tiles = [(tile, (tile - 1) % 4 if d & 1 else (tile - 1) // 4,
              g1, d << p1, g2, 4 // d << p2, g3, d << p3, g4, 4 // d << p4)
             for tile, ((g1, p1), (g2, p2), (g3, p3), (g4, p4)) in enumerate(spots[1:], 1)]
    for q in range(16):
        b = q + d
        if 0 <= b < 16 and (d & 3 == 0 or b // 4 == q // 4):
            at = b % 4 if d & 1 else b // 4
            unit = (1 << 4 * b) - (1 << 4 * q)
            row = [None] + [(tile * unit, 1 if (at - home) * d > 0 else 0, *tail) for tile, home, *tail in tiles]
            way = [], 12 + b, 12 + q, row, steps[q * 17 + b], HALF[q % 4 > 1], HALF[q > 7]
            way[0].append(way)
            for p in range(17):
                if p != q:
                    steps[b * 17 + p].append(way)

# The solved board.
GOAL = 0x0fedcba987654321
source = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
for name in os.listdir(source):
    if name.endswith('.in'):
        with open(source + '/' + name, 'rb') as f:
            numbers = list(map(int, f.read().split()))
        answers = ''
        while numbers:
            cells = numbers[:16]
            del numbers[:16]
            answers += f'{solve(table, cells)}\n'
        with open(os.environ.get('MAKEFUN_OUTPUT_DIR', '/output') + '/' + name[:-3] + '.out', 'w') as f:
            f.write(answers)
# Everything is written and closed: skip the interpreter's clearing up.
os._exit(0)

"""The complete 256-point radix-2^4 flow graph, with sixteen of its lines under a magnifying glass."""
from models.flowgraph import bitrev, rotation_map

from .fig_flow16 import GROUP, WORD, lens, note, row_y, small_mark
from .parts import MICRO, SMALL, TXT, comb, new, rotation_key, rotation_mark

SPANS = (128, 64, 32, 16, 8, 4, 2, 1)
PITCH = {128: 1.2, 64: 1.22, 32: 1.42, 16: 1.9, 8: 2.5, 4: 3.2, 2: 4.4, 1: 0}
LEVELS = ("I", "II", "III", "IV")


def draw(T):
    N, top = 256, 112
    maps = rotation_map(N, 4)
    bottom = row_y(255, top)
    c = new(T, round(bottom + 24), "The 256-point radix-2^4 flow graph",
            "The same 256 lines as in the radix-16 flow graph. Eight levels of 128 radix-2 butterflies with legs 128, 64, 32, 16, 8, 4, 2 "
            "and 1 lines apart; -j after level I, powers of W16 after level II, -j after level III, the full twiddle after level IV, then "
            "the same pattern on neighbouring lines. A magnified part shows the lines 32 to 47.")
    xl = 86
    x, columns, marks = xl + 11, [], []
    for s, d in enumerate(SPANS, start=1):
        w = PITCH[d] * (d - 1)
        columns.append((x, w, d))
        x += w
        if s < 8:
            gap = 9.3 if s != 4 else 13
            marks.append(x + gap)
            x += 2 * gap
    xr = x + 10
    for first, last, title in ((0, 3, "Group 1 = radix-16 stage 1"), (4, 7, "Group 2 = stage 2")):
        a, b = columns[first][0] - 7, columns[last][0] + columns[last][1] + 7
        c.rect(a, 48, b - a, bottom - 48 + 12, T.panel, None, 0, 10)
        c.ctext((a + b) / 2 - (0 if first == 0 else -2), 26, title, 15.5, T.ink, 600)
    c.text(xl - 6, 70, "level", SMALL, T.ink3, "end")
    c.text(xl - 6, 86, "distance", SMALL, T.ink3, "end")
    for p in range(N):
        c.line(xl, row_y(p, top), xr, row_y(p, top), T.ink if p == WORD else T.row, 1.3 if p == WORD else 0.6)
    for g in range(16):
        ym = (row_y(16 * g, top) + row_y(16 * g + 15, top)) / 2
        c.text(xl - 6, ym - 2, "lines", MICRO, T.ink3, "end")
        c.text(xl - 6, ym + 10, f"{16 * g} – {16 * g + 15}", MICRO, T.ink, "end")
    for s, (x0, w, d) in enumerate(columns):
        shift = {4: -1, 5: 0, 6: 1, 7: 3}.get(s, 0)
        c.ctext(x0 + w / 2 + shift, 66, LEVELS[s % 4], TXT if s < 4 else SMALL, T.ink, 600)
        c.ctext(x0 + w / 2 + shift, 82, str(d), SMALL, T.ink2)
        for p in range(N):
            if p & d:
                continue
            b = p % 16 if s < 4 else bitrev(p // 16, 4)
            comb(c, x0 + (p % d) * PITCH[d], [row_y(p, top), row_y(p + d, top)], T.data[b], 1.05 if d > 16 else 1.4, 0.95 if d > 16 else 1.4)
    for s, xm in enumerate(marks):
        for p in range(N):
            small_mark(c, T, xm, row_y(p, top), int(maps[s][p]), N, w=11 if s != 3 else 13)
    # the magnified lines
    lx, ly, lw, lp = 622, 84, 324, 21
    lh = 16 * lp + 72
    y0, y1 = row_y(16 * GROUP, top) - 3, row_y(16 * GROUP + 15, top) + 3
    lens(c, T, lx, ly, lw, lh, xr + 2, y0, y1)
    c.rect(xl - 3, y0, xr - xl + 5, y1 - y0, None, T.ink, 1.5, 4)
    c.text(lx + 14, ly + 23, "Lines 32 to 47, from the twiddles on", TXT, T.ink, weight=600)
    yy = lambda a0: ly + 64 + a0 * lp
    left, right = lx + 48, lx + lw - 50
    for a0 in range(16):
        y, p = yy(a0), 16 * GROUP + a0
        me = p == WORD
        c.line(left + 2, y, right, y, T.ink if me else T.row, 1.8 if me else 1)
        c.text(left - 4, y + 3.8, f"line {p}", 10.5, T.ink, "end", 600 if me else 400)
        c.text(right + 6, y + 3.8, f"$X$[{bitrev(p, 8)}]", 10.5, T.ink, weight=600 if me else 400)
    k0 = bitrev(GROUP, 4)
    x = left + 17
    for a0 in range(16):
        rotation_mark(c, T, x, yy(a0), int(maps[3][16 * GROUP + a0]), N, h=14, size=10.5, w=23)
    x += 21
    for s, (d, step) in enumerate(((8, 4.9), (4, 5.8), (2, 7.6), (1, 0))):
        w = step * (d - 1)
        c.ctext(x + w / 2, ly + 44, LEVELS[s], SMALL, T.ink, 600)
        for a0 in range(16):
            if not a0 & d:
                comb(c, x + (a0 % d) * step, [yy(a0), yy(a0 + d)], T.data[k0], 2, 2.9)
        x += w
        if s < 3:
            x += 18.4
            for a0 in range(16):
                e = int(maps[4 + s][16 * GROUP + a0]) // 16
                rotation_mark(c, T, x, yy(a0), e, 16, h=14, size=9.6, w=25, label={1: "$W_{16}$", 4: "$-j$"}.get(e, f"$W_{{16}}^{e}$"))
            x += 18.4
    # guide
    x, y = lx + 2, ly + lh + 40
    note(c, T, x, y, "The same 256 lines", ["Every comb of the radix-16 graph is now 32", "two-legged combs of the same colour: eight in",
                                            "every level."])
    note(c, T, x, y + 92, "After level I: only $-j$", ["on 64 lines, where $p_2=1$ and $q_1=1$."])
    note(c, T, x, y + 150, "After level II: $W_{16}^{\\,(2p_3+p_4)(q_1+2q_2)}$", ["on 144 lines. The fixed rotations stand only", "here and at the same place in group 2."])
    note(c, T, x, y + 225, "After level III: $-j$ again", ["on 64 lines, where $p_4=1$ and $q_3=1$."])
    note(c, T, x, y + 283, "After level IV: $W_{256}^{n_0k_0}$", ["the radix-16 twiddles. Only the rows come in", "another order: $k_0=0,8,4,12,2,10,6,14,$",
                                                                   "$1,9,5,13,3,11,7,15$."])
    note(c, T, x, y + 375, "Leg distances", ["128, 64, 32, 16, 8, 4, 2, 1. Their sum is 255.", "These are the delays of the pipeline."])
    note(c, T, x, y + 450, "Output order", ["Line $a$ holds $X$[$a$ with its eight bits reversed].", "Line 42 = (00101010)$_2$ holds $X$[84], and",
                                            "84 = (01010100)$_2$."])
    rotation_key(c, T, x, y + 548, ("general",))
    rotation_key(c, T, x, y + 572, ("fixed",))
    rotation_key(c, T, x, y + 596, ("mj",))
    return c

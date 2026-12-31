"""Film: the radix-16 butterfly first as a closed block, then opened into the four levels of radix 2^4.

A card is one word. Its sixteen fields stand for the sixteen inputs of the butterfly; a hand shows
that the input is part of the word, and the angle with which it enters.
"""
import cmath
import math

import numpy as np

from models.flowgraph import INSIDE, bitrev, twiddle

from .film import Film, Soft, W, smooth
from .svgkit import num
from .theme import mix

LANE, TOP = 26.5, 146
Y = [TOP + LANE * m for m in range(16)]
CW, CH, F = 97, 23.6, 11.6                # card and field
X = (77, 268, 455, 640, 821)             # centres of the cards: input, after level I, II, III, IV
PAIR = (8, 4, 2, 1)
NAMES = ("I", "II", "III", "IV")
GROUP = 10                               # the butterfly n0 = 10 lends its colour
# time in steps
IN, OUT = 0.6, 3.2                       # closed: the words enter and leave the block
OPEN = 5.0                               # the block opens, the words are back at the input
GO = (7.0, 9.5, 12.0, 14.5)              # the words start for level I, II, III, IV
END = 18.5


def contents():
    """How the sixteen inputs enter each word: 16 x 16 matrices before level I and after every level."""
    M = np.eye(16, dtype=complex)
    out = [M.copy()]
    for level, d in enumerate(PAIR):
        for m in range(16):
            if not m & d:
                a, b = M[m].copy(), M[m + d].copy()
                M[m], M[m + d] = a + b, a - b
        if level < 3:
            M *= twiddle(INSIDE[level], 16)[:, None]
        out.append(M.copy())
    return out


def look(S, level, m):
    """Fill and outline: the colour of the butterfly, deeper after every level; the results have the colour of their k0."""
    if level == 4:
        return S.full[bitrev(m, 4)], S.line[bitrev(m, 4)]
    return mix(S.pale[GROUP], S.full[GROUP], (0, 0.25, 0.5, 0.75)[level]), S.line[GROUP]


def card(f, S, T, row, fill, line):
    """One word with its sixteen fields, inputs 0 to 7 above and 8 to 15 below."""
    c = f.c
    key = ("card", fill, tuple((round(cmath.phase(v) / (math.pi / 8)) % 16 if abs(v) > 1e-9 else None) for v in row))

    def draw():
        c.rect(-CW / 2, -CH / 2, CW, CH, fill, line, 1.1, 5)
        dots, discs, hands = "", "", ""
        for i, v in enumerate(row):
            x, y = (i % 8 - 3.5) * F, (i // 8 - 0.5) * 11.2
            if abs(v) < 1e-9:
                dots += f"M{num(x)} {num(y)}h0"
                continue
            a = cmath.phase(v)
            discs += f"M{num(x)} {num(y)}h0"
            hands += f"M{x - 1.2 * math.cos(a):.1f} {y + 1.2 * math.sin(a):.1f}L{x + 4.4 * math.cos(a):.1f} {y - 4.4 * math.sin(a):.1f}"
        if dots:
            c.path(dots, None, mix(T.ink3, fill, 0.35), 2.2, cap="round")
        c.path(discs, None, mix(fill, "#ffffff", 0.78), 10.4, cap="round")
        c.path(hands, None, T.ink, 1.6, cap="round")
    f.symbol(key, draw)


def draw(T):
    S = Soft(T)
    f = Film(T, 648, "Opening the radix-16 butterfly",
             "Film. Sixteen words enter a closed radix-16 butterfly and leave it as sixteen results. Then the block opens: four levels of "
             "radix-2 butterflies. After level I every word contains two inputs, then four, then eight, after level IV all sixteen.",
             END, 1.75, start=END - 0.3, unit="step", still=16.7)
    c = f.c
    M = contents()
    c.text(28, 40, "From radix 16 to radix 2⁴: the butterfly opens", 18, T.ink, weight=600)
    c.text(28, 62, "A card is one word. Its sixteen fields are the sixteen inputs; a hand means that this input is in the word, the angle is its factor.", 13.5, T.ink2)
    lines = [(END - 0.45, IN, "Sixteen words wait at the input. Each contains one sample."),
             (IN, OUT + 1.2, "Radix 16: the block is closed. Sixteen words go in, sixteen finished results come out, and nothing is seen in between."),
             (OUT + 1.2, GO[0], "Radix 2⁴ opens the block. Inside are four levels of small butterflies, each with one addition and one subtraction."),
             (GO[0], GO[1], "Level I joins words 8 lines apart. These are the first new interim results: two samples in every word."),
             (GO[1], GO[2], "Level II joins words 4 lines apart: four samples. Behind it stand all multiples of 22.5°."),
             (GO[2], GO[3], "Level III joins words 2 lines apart. The third new interim results contain eight samples."),
             (GO[3], END - 0.45, "Level IV joins neighbours. Now all sixteen samples are in every word: the same results as before.")]
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.06, off - 0.06, soft=0.06, own=0)), 'opacity="0"')
        c.text(28, 92, text, 13.5, T.ink)
        f.close()
    inside(f, T, S)
    for level in range(4):               # every column keeps a copy of its words
        gone = (GO[0] + 0.02, END - 0.36) if level == 0 else (GO[level - 1] + 1.5, END - 0.36)
        f.open(f.cls(f.show(*gone, soft=0.06, own=0)), 'opacity="0"')
        for m in range(16):
            c.open(f'transform="translate({X[level]} {num(Y[m])})"')
            card(f, S, T, M[level][m], *look(S, level, m))
            c.close()
        f.close()
    for m in range(16):
        words(f, T, S, M, m)
    for level in range(4):               # the small butterflies light up on top of the cards
        t = GO[level]
        f.open(f.cls(f.show(t + 0.50, t + 1.02, soft=0.10, own=0)), 'opacity="0"')
        pairs(c, level, S.busy, 2.6, 3.4)
        f.close()
    lid(f, T, S)
    yb = Y[15] + 36
    c.line(28, yb, W - 28, yb, T.hair, 1)
    shown = f.fade([(0, 0), (OPEN + 0.2, 0), (OPEN + 0.8, 1), (END - 0.6, 1), (END - 0.3, 0)], own=0)
    f.open(f.cls(shown), 'opacity="0"')
    for x, l1, l2 in zip(X, ("input", "after level I", "after level II", "after level III", "after level IV"),
                         ("1 sample per word", "2 samples", "4 samples", "8 samples", "all 16 samples")):
        c.ctext(x, yb + 20, l1, 14, T.ink, 600)
        c.ctext(x, yb + 39, l2, 13, T.ink2)
    f.close()
    f.open(f.cls(f.fade([(0, 1), (OPEN + 0.1, 1), (OPEN + 0.3, 0), (END - 0.3, 0), (END - 0.1, 1)], own=0)))
    for x, l1, l2 in ((X[0], "input", "1 sample per word"), (X[4], "results", "all 16 samples")):
        c.ctext(x, yb + 20, l1, 14, T.ink, 600)
        c.ctext(x, yb + 39, l2, 13, T.ink2)
    f.close()
    return f


def comb(level):
    """Middle of the small butterflies of a level."""
    return X[level] + CW / 2 + (30, 25, 22, 34)[level]


def pairs(c, level, color, wd, r):
    d = PAIR[level]
    gap = (6.2, 8.5, 10, 0)[level]
    lines, ends = "", ""
    for m in range(16):
        if not m & d:
            xx = comb(level) + (m % d - (d - 1) / 2) * gap
            lines += f"M{num(xx)} {num(Y[m])}V{num(Y[m + d])}"
            ends += f"M{num(xx)} {num(Y[m])}h0M{num(xx)} {num(Y[m + d])}h0"
    c.path(lines, None, color, wd, cap="round")
    c.path(ends, None, color, 2 * r, cap="round")


def inside(f, T, S):
    """What the closed block hides: the pairs of the four levels and the rotations between them."""
    c = f.c
    right = X[4] + CW / 2
    c.path("".join(f"M28 {num(y)}H{num(right + 10)}" for y in Y), None, S.track, 1.4)
    for m, y in enumerate(Y):
        c.text(right + 15, y + 4.7, f"$k_0={bitrev(m, 4)}$", 13.5, T.ink)
    for level in range(4):
        c.ctext(comb(level) + (0, 0, 0, 0)[level], TOP - 29, "level " + NAMES[level], 14, T.ink, 600)
        pairs(c, level, "#c4cedf", 1.7, 2.6)
        if level < 3:
            for m in range(16):
                e = int(INSIDE[level][m])
                if e:
                    xx = X[level + 1] - CW / 2 - 17
                    lab = {4: "$-j$", 1: "$W_{16}$"}.get(e, f"$W_{{16}}^{e}$")
                    c.rect(xx - 13, Y[m] - 8.5, 26, 17, T.bg if e == 4 else mix(T.fix, "#ffffff", 0.2), T.mj if e == 4 else None, 1.2, 7.5)
                    c.ctext(xx, Y[m], lab, 10.8, T.ink, 600)


def lid(f, T, S):
    """The closed block; it lights up once and then becomes transparent."""
    c = f.c
    x0, x1 = X[0] + CW / 2 + 7, X[4] - CW / 2 - 7
    y, h = TOP - 42, 15 * LANE + 66
    f.open(f.cls(f.fade([(0, 1), (OPEN - 0.2, 1), (OPEN + 0.7, 0), (END - 0.6, 0), (END - 0.2, 1)], own=0)))
    c.rect(x0, y, x1 - x0, h, "#e9edf6", "#cfd8e6", 1.4, 16)
    c.ctext((x0 + x1) / 2, TOP + 7.5 * LANE, "radix-16 butterfly", 22, S.unit_ink, 600)
    f.open(f.cls(f.show(IN + 0.9, OUT + 0.25, soft=0.2, own=0)), 'opacity="0"')
    c.rect(x0, y, x1 - x0, h, "#7685a6", None, 0, 16)
    c.ctext((x0 + x1) / 2, TOP + 7.5 * LANE, "radix-16 butterfly", 22, "#ffffff", 600)
    f.close()
    f.close()


def words(f, T, S, M, m):
    """The word on line m in both rounds: through the closed block, then level by level."""
    c = f.c
    y = Y[m]
    hide, back = X[0] + CW / 2 + 90, X[4] - CW / 2 - 90

    def slide(t0, t1, a, b):
        return [(t0 + (t1 - t0) * i / 6, a + (b - a) * smooth(i / 6), y) for i in range(7)]
    pts = [(0, X[0], y)] + slide(IN, IN + 1.1, X[0], hide) + slide(OUT - 0.4, OUT + 0.6, back, X[4]) + [(OPEN + 0.25, X[4], y), (OPEN + 0.3, X[0], y)]
    for level, t in enumerate(GO):
        mid = comb(level)
        pts += slide(t, t + 0.55, X[level], mid) + [(t + 0.95, mid, y)] + slide(t + 0.95, t + 1.5, mid, X[level + 1])
    pts += [(END - 0.35, X[4], y), (END - 0.3, X[0], y)]
    seen = f.fade([(0, 1), (IN + 0.9, 1), (IN + 1.1, 0), (OUT - 0.4, 0), (OUT - 0.2, 1), (OPEN - 0.1, 1), (OPEN + 0.2, 0), (OPEN + 0.35, 0), (OPEN + 0.7, 1),
                   (END - 0.65, 1), (END - 0.4, 0), (END - 0.28, 0), (END - 0.02, 1)], own=0)
    c.open(f'class="{f.cls(f.move(pts, own=0, tol=0.3), seen)}" transform="translate({num(X[0])} {num(y)})"')
    card(f, S, T, M[0][m], *look(S, 0, m))
    for level in (1, 2, 3, 4):
        on = GO[level - 1] + 0.75
        keys = [(0, 0), (on - 0.12, 0), (on + 0.12, 1), (END - 0.36, 1), (END - 0.32, 0)]
        if level == 4:                   # also the result of the closed block
            keys = [(0, 0), (OUT - 0.5, 0), (OUT - 0.45, 1), (OPEN + 0.22, 1), (OPEN + 0.27, 0)] + keys[1:]
        f.open(f.cls(f.fade(keys, own=0)), 'opacity="0"')
        card(f, S, T, M[level][m], *look(S, level, m))
        f.close()
    c.close()

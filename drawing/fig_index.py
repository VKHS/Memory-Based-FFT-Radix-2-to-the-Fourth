"""The 16 x 16 index map of the radix-16 FFT and what it does to a single tone."""
import numpy as np

from models.flowgraph import classify, hexrev, radix16_twiddles, run_radix16

from .parts import H1, SMALL, TXT, new, rotation_key

CELL = 24.2
X0 = (50, 534)
Y0 = (100, 624)
TONE = 27
B1, B2 = 10, 2                          # the two butterflies that share word 42


def axes(c, T, x, y, cell, down, across, size=SMALL):
    for i in range(16):
        c.ctext(x + (i + 0.5) * cell, y - 9, str(i), size, T.ink2)
        c.ctext(x - 12, y + (i + 0.5) * cell, str(i), size, T.ink2)
    c.text(x + 16 * cell + 5, y - 5, f"${across}$", TXT, T.ink)
    c.ctext(x - 13, y + 16 * cell + 11, f"${down}$", TXT, T.ink)


def grid(c, T, x, y, cell, label, fill, color=None, size=10.5, weight=500, gap=0.7, r=3):
    for a1 in range(16):
        for a0 in range(16):
            c.rect(x + a0 * cell + gap, y + a1 * cell + gap, cell - 2 * gap, cell - 2 * gap, fill(a1, a0), None, 0, r)
            s = label(a1, a0)
            if s:
                c.ctext(x + (a0 + 0.5) * cell, y + (a1 + 0.5) * cell, s, size, color(a1, a0) if color else T.ink, weight)


def draw(T):
    c = new(T, 1068, "The 16 by 16 index map",
            "Three 16 by 16 tables: the input index n = 16 n1 + n0, the twiddle exponents n0 k0 and the output index k = k0 + 16 k1. "
            "The fourth panel shows the magnitudes of a tone at k = 27 in the same three tables.")
    e = radix16_twiddles(256)[0]
    heads = [
        (X0[0], Y0[0], "a", "Input", "$n = 16n_1+n_0$"),
        (X0[1], Y0[0], "b", "After stage 1", "every word is multiplied by $W_{256}^{e}$; the table shows $e=n_0k_0$"),
        (X0[1], Y0[1], "c", "After stage 2", "$k = k_0+16k_1$"),
        (X0[0], Y0[1], "d", "The same tables for one tone", "$x[n]=e^{j2\\pi\\cdot 27n/256}$: the size of every word"),
    ]
    for x, y, letter, t, sub in heads:
        c.text(x, y - 68, letter, H1, T.ink3, weight=600)
        c.text(x + 20, y - 68, t, H1, T.ink, weight=600)
        c.text(x + 20, y - 46, sub, TXT, T.ink2)
    size = 16 * CELL
    # a: input index, one butterfly of stage 1 per column
    axes(c, T, X0[0], Y0[0], CELL, "n_1", "n_0")
    grid(c, T, X0[0], Y0[0], CELL, lambda a, b: str(16 * a + b), lambda a, b: T.tint[b])
    # b: twiddle exponents
    axes(c, T, X0[1], Y0[0], CELL, "k_0", "n_0")
    kind = lambda a, b: classify(int(e[16 * a + b]), 256)
    fill = {"one": T.panel, "mj": T.panel, "fixed": T.fix, "general": T.gen}
    ink = {"one": T.ink3, "mj": T.ink, "fixed": T.on_fix, "general": T.on_gen}
    grid(c, T, X0[1], Y0[0], CELL, lambda a, b: str(int(e[16 * a + b])), lambda a, b: fill[kind(a, b)], lambda a, b: ink[kind(a, b)])
    c.rect(X0[1] + 8 * CELL + 1.4, Y0[0] + 8 * CELL + 1.4, CELL - 2.8, CELL - 2.8, None, T.mj, 1.4, 3)
    # c: output index, one butterfly of stage 2 per row
    axes(c, T, X0[1], Y0[1], CELL, "k_0", "k_1")
    grid(c, T, X0[1], Y0[1], CELL, lambda a, b: str(hexrev(16 * a + b, 2)), lambda a, b: T.tint[a])
    # butterfly 10 of stage 1 and butterfly 2 of stage 2
    for x in X0:
        c.rect(x + B1 * CELL - 1, Y0[0] - 1, CELL + 2, size + 2, None, T.ink, 1.9, 5)
    for y in Y0:
        c.rect(X0[1] - 1, y + B2 * CELL - 1, size + 2, CELL + 2, None, T.ink, 1.9, 5, dash="5 3")
    xa = X0[0] + size
    c.wire([(xa + 12, Y0[0] + size / 2), (xa + 58, Y0[0] + size / 2)], T.ink, 2, head=T.ink, size=9)
    xm = X0[1] + size / 2 + 60
    c.wire([(xm, Y0[0] + size + 10), (xm, Y0[1] - 28)], T.ink, 2, head=T.ink, size=9)
    # notes
    c.text(X0[0] + 20, Y0[0] + size + 26, "Stage 1 works down the columns: one 16-point DFT for each $n_0$", TXT, T.ink2)
    c.text(X0[1] + 20, Y0[1] + size + 26, "Stage 2 works along the rows: one 16-point DFT for each $k_0$", TXT, T.ink2)
    rotation_key(c, T, X0[0] - 4, 1046, gap=15)
    # the tone
    _, shots = run_radix16(np.exp(2j * np.pi * TONE * np.arange(256) / 256), snapshots=True)
    s, yt = 8.2, Y0[1] - 14
    notes = [("256 words of size 1", ["Nothing is known about $k$ yet."]),
             ("16 words of size 16", ["All of them are in row 11:", "the low digit of $k$ is 11."]),
             ("1 word of size 256", ["Row 11, column 1: the high digit is 1.", "$k = 11+16\\cdot 1 = 27$"])]
    c.line(X0[0] - 24, Y0[0] + size + 45, X0[0] + size + 8, Y0[0] + size + 45, T.hair, 1)
    for i, (shot, (title, lines)) in enumerate(zip(shots, notes)):
        mag = np.abs(shot).round(6)
        level = {0: T.panel, 1: T.tint[8], 16: T.data[8], 256: T.bf}
        y = yt + i * (16 * s + 13)
        c.rect(X0[0] + 19, y - 1, 16 * s + 2, 16 * s + 2, T.card, T.hair, 1, 3)
        grid(c, T, X0[0] + 20, y, s, lambda a, b: "", lambda a, b: level[int(round(mag[16 * a + b]))], gap=0.4, r=1.2)
        tx = X0[0] + 20 + 16 * s + 20
        c.text(tx, y + 46, title, TXT, T.ink, weight=600)
        for k, ln in enumerate(lines):
            c.text(tx, y + 66 + 18 * k, ln, TXT, T.ink if "=" in ln else T.ink2)
        if i:
            a1, a0 = (11, 0) if i == 1 else (11, 1)
            c.text(X0[0] + 14, y + (a1 + 0.5) * s + 4, str(a1), SMALL, T.ink, "end", 600)
    return c

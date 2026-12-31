"""The memory-based radix-2^4 processor, and the passes it needs for any power of two."""
import numpy as np

from models.flowgraph import INSIDE, bitrev
from models.memory_based import pass_radices, run_memory_fft

from .fig_memory16 import B, loop
from .machine import CW, LANE, banks, exponents, rotator, states
from .parts import H1, MICRO, SMALL, TXT, W, comb, new, rotation_mark

LEVELS = ("I", "II", "III", "IV")


def element(c, T, x, top, lane=LANE, w=300, titles=True):
    """The opened butterfly: four levels of eight radix-2 butterflies. Returns the right end."""
    c.rect(x, top - 13, w, 15 * lane + 26, T.bf2, T.bf, 2, 8)
    Y = [top + m * lane for m in range(16)]
    for y in Y:
        c.line(x, y, x + w, y, T.edge, 1.2)
    xx = x + 14
    for s, (d, step) in enumerate(((8, 8.6), (4, 10), (2, 13), (1, 0))):
        width = step * (d - 1)
        for p in range(16):
            if not p & d:
                comb(c, xx + (p % d) * step, [Y[p], Y[p + d]], T.bf, 2.2, 3.1)
        if titles:
            c.ctext(xx + width / 2, top - 25, LEVELS[s], TXT, T.ink, 600)
        xx += width
        if s < 3:
            gap = (w - 28 - 7 * 8.6 - 3 * 10 - 13) / 6
            xx += gap
            for p in range(16):
                e = int(INSIDE[s][p])
                rotation_mark(c, T, xx, Y[p], e, 16, h=15.5, size=10.4, w=30, label={1: "$W_{16}$", 4: "$-j$"}.get(e, f"$W_{{16}}^{e}$"))
            xx += gap
    return x + w


def draw(T):
    done, row = states(256, "radix2^4")[B]
    rd = row["read"]
    c = new(T, 834, "The memory-based radix-2^4 processor",
            "The same banks, rotators and multipliers as in radix 16. The butterfly is opened into four levels of eight radix-2 "
            "butterflies with -j and powers of W16 between them. Below, the passes for N = 256 to 16384.")
    c.text(24, 34, "a", H1, T.ink3, weight=600)
    c.text(44, 34, f"The same machine with an open butterfly, $N=256$, clock {B}: stage 1, group $b={B}$", H1, T.ink, weight=600)
    top = 108
    Y = [top + m * LANE for m in range(16)]
    bottom = Y[-1] + 42
    xb, xr, xp, xm, xw, xe = 70, 372, 452, 786, 822, 916
    loop(c, T, top, bottom, xb, xe, Y, "write-back to the same sixteen addresses")
    banks(c, T, xb, top, done, rd["addr"], element="radix2^4")
    c.ctext(xb + 8 * CW, top - 25, "sixteen banks, as before", TXT, T.ink)
    rotator(c, T, xr, 60, top, [(m + B) % 16 for m in range(16)], [T.data[B]] * 16, "read rotator")
    element(c, T, xp, top)
    k = [bitrev(p, 4) for p in range(16)]
    wr = row["write"]
    assert wr["exp"] == [B * v for v in k] and wr["bank"] == [(m + B) % 16 for m in range(16)]
    exponents(c, T, xm, top, wr["exp"])
    c.ctext(xm - 3, top - 25, "$\\times W_{256}^{bk_0}$", TXT, T.gen_d)
    rotator(c, T, xw, 60, top, [(j - B) % 16 for j in range(16)], [T.data[k[(j - B) % 16]] for j in range(16)], "write rotator")
    y = bottom + 52
    for x, t, lines in (
        (24, "Unchanged", ["memory, addresses, rotators,", "multipliers, clocks"]),
        (316, "Opened", ["the butterfly: every level can be", "switched off, registered or shared"]),
        (620, "Different order", ["slot $m$ now holds $k_0$ = $m$ with its four bits", "reversed: 0, 8, 4, 12, 2, 10, 6, 14, 1, 9, …"]),
    ):
        c.text(x, y, t, TXT, T.ink, weight=600)
        for i, ln in enumerate(lines):
            c.text(x, y + 18 + 17 * i, ln, TXT, T.ink2)

    # b: passes
    yb = y + 70
    c.line(24, yb - 16, W - 24, yb - 16, T.hair, 1)
    c.text(24, yb + 12, "b", H1, T.ink3, weight=600)
    c.text(44, yb + 12, "Any power of two: the last pass stops after level I, II or III", H1, T.ink, weight=600)
    y0 = yb + 40
    x_n, x_p, x_c, x_16 = 44, 130, 700, 860
    for xh, hd in ((x_n, "$N$"), (x_p, "passes"), (x_c, "clocks, 16 words each"), (x_16, "radix 16 alone")):
        c.text(xh, y0, hd, SMALL, T.ink3)
    for i, n in enumerate(range(8, 15)):
        N = 1 << n
        y = y0 + 20 + 25 * i
        c.text(x_n, y + 4.5, str(N), TXT, T.ink, weight=600)
        radices = pass_radices(n)
        _, _, info = run_memory_fft(np.ones(N), 16)
        for q, R in enumerate(radices):
            xq = x_p + 138 * q
            c.rect(xq, y - 10, 128, 20, T.bf2, None, 0, 5)
            for lv in range(4):
                on = R >= 2 << lv
                xl = xq + 2.5 + 31 * lv
                c.rect(xl, y - 7.5, 29.8, 15, T.bf if on else T.bg, None if on else T.row, 1.1, 3.5)
                c.ctext(xl + 15, y, LEVELS[lv], MICRO + 1, T.on_bf if on else T.ink3, 600 if on else 400)
        c.text(x_c, y + 4.5, f"{N // 16} × {len(radices)} = {info['clocks']}", TXT, T.ink)
        assert info["clocks"] == N // 16 * len(radices)
        ok = n % 4 == 0
        c.text(x_16, y + 4.5, "possible" if ok else "–", TXT, T.ink if ok else T.ink3)
    return c

"""The radix-2^4 delay-feedback pipeline, drawn on the same scale as the radix-16 one."""
import numpy as np

from models.flowgraph import classify
from models.pipelines import run_r24sdf

from .fig_r16sdf import legend
from .parts import H1, SMALL, TXT, W, new, times
from .registers import CELL, CELL2, H, S1, S2, X_IN, X_IN2, X_MUL, X_OUT1, X_OUT2, X_S1, X_S2, cells_r2, stage_r2

NAMES = ("I", "II", "III", "IV")
SPANS = (128, 64, 32, 16, 8, 4, 2, 1)


def trace(count=2):
    return run_r24sdf(np.ones(256 * count), 256)[1]


def factor(e):
    """Name of W256^e, a multiple of 22.5 degrees."""
    return {0: "1", 16: "$W_{16}$", 64: "$-j$"}.get(e, f"$W_{{16}}^{{{e // 16}}}$")


def snapshot(c, T, y, row, title, sub, letter, now=1):
    c.text(24, y, letter, H1, T.ink3, weight=600)
    c.text(44, y, title, H1, T.ink, weight=600)
    c.text(44, y + 20, sub, TXT, T.ink2)
    yr = y + 66
    ym = yr + H / 2
    groups = (cells_r2(SPANS[:4], X_S1, S1, CELL), cells_r2(SPANS[4:], X_S2, S2, CELL2))
    for g, (boxes, cell, x_in, x_out) in enumerate(((groups[0], CELL, X_IN, X_OUT1), (groups[1], CELL2, X_IN2, X_OUT2))):
        ends = [b[-1] + cell for b in boxes]
        off = 6 if g == 0 else 3.4
        x_ins = [x_in] + [b[0] - off for b in boxes[1:]]
        x_outs = [e + off for e in ends[:3]] + [x_out]
        for i in range(3):
            xm = (ends[i] + boxes[i + 1][0]) / 2
            c.line(x_outs[i], ym, x_ins[i + 1], ym, T.ink, 1.8)
            e = row["exp"][4 * g + i]
            times(c, T, xm, ym, "fixed" if i == 1 else "mj", 7.5 if g == 0 else 6.4)
            on = classify(e, 256) != "one"
            c.ctext(xm, yr - 9, factor(e), SMALL if g == 0 else 10, T.ink if on else T.ink3, 600 if on else 400)
        for i in range(4):
            s = 4 * g + i
            yb = stage_r2(c, T, boxes[i], yr, row["before"][s], row["mode"][s], x_ins[i], x_outs[i], NAMES[i], now, cell)
            L = SPANS[s]
            c.ctext((boxes[i][0] + ends[i]) / 2, yb + 44, f"{L} words" if L > 16 else str(L), SMALL, T.ink2)
    c.line(X_IN - 6, ym, X_IN, ym, T.ink, 1.8)
    c.line(X_OUT1, ym, X_IN2, ym, T.ink, 1.8)
    c.line(X_OUT2, ym, X_OUT2 + 8, ym, T.ink, 1.8)
    times(c, T, X_MUL, ym, "general", 11)
    c.ctext(X_MUL, yr - 9, f"$\\times W_{{256}}^{{{row['exp'][3]}}}$", SMALL, T.gen_d)
    c.text(X_IN - 9, ym + 4.5, f"$x[{row['in'][2]}]$", TXT, T.ink, "end", 600)
    c.text(X_OUT2 + 10, ym + 4.5, f"$X[{row['X'][1]}]$", TXT, T.ink, weight=600)
    return yr, yb


def draw(T):
    tr = trace(3)
    c = new(T, 498, "The radix-2^4 single-path delay-feedback pipeline",
            "Eight radix-2 levels with delays of 128, 64, 32, 16, 8, 4, 2 and 1 words, -j and fixed rotations by powers of W16 inside each "
            "group of four and one full multiplier between the groups, at two clocks of a running stream.")
    snapshot(c, T, 34, tr[256 + 250], "Clock 250 of a running stream",
             "$250=(1111\\,1010)_2$. One bit controls one level: 1 = the butterfly computes, 0 = the delay fills.", "a")
    y2 = 258
    c.line(24, y2 - 24, W - 24, y2 - 24, T.hair, 1)
    snapshot(c, T, y2 + 4, tr[256 + 138], "Clock 138 of a running stream",
             "$138=(1000\\,1010)_2$. Level I already computes; the radix-16 pipeline is idle at this clock.", "b")
    legend(c, T, 476, [
        ((0, 0, 8), "input"), ((0, 1, 8), "after I"), ((0, 2, 8), "after II"), ((0, 3, 8), "after III"),
        ((0, 4, 16), "after group 1"), ((0, 5, 16), "after I"), ((0, 6, 16), "after II"), ((0, 7, 16), "after III"), ((0, 8, 0), "finished"),
    ], 2)
    return c

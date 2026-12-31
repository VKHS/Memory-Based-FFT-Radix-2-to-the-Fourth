"""The radix-16 delay-feedback pipeline with the content of all its registers."""
import numpy as np

from models.flowgraph import hexrev
from models.pipelines import run_r16sdf

from .parts import H1, SMALL, TXT, W, new, times
from .registers import (CELL, CELL2, H, S1, S2, X_IN, X_IN2, X_MUL, X_OUT1, X_OUT2, X_S1, X_S2, cells_r16, register, stage_r16,
                        word_style)

BOX = 2                                  # the box under the magnifying glass


def trace(count=2):
    return run_r16sdf(np.ones(256 * count), 256)[1]


def name(tag, now=0):
    """Text of a word: x[n], A[k0,n0] or X[k]; a prime marks the next transform."""
    tr, s, j = tag
    p = "'" if tr > now else ""
    if s == 0:
        return f"$x{p}[{j}]$"
    if s == 1:
        return f"$A{p}[{j // 16},{j % 16}]$"
    return f"$X{p}[{hexrev(j, 2)}]$"


def magnified(c, T, x, y, w, tags, to, mark, now=0):
    """The words of one box, newest at the left, with their names; to = (x0, x1, y) of the box itself."""
    cw = w / len(tags)
    c.poly([(x, y + 26), (x + w, y + 26), (to[1], to[2]), (to[0], to[2])], T.hair, None, opacity=0.6)
    for i, tag in enumerate(reversed(tags)):
        fill, cap = word_style(T, tag, 16, now)
        col = tag[2] // 16 if tag[1] else tag[2] % 16
        ink = T.on_data[col] if tag[1] and not cap else T.ink
        me = tag[1:] == mark
        c.rect(x + i * cw + 0.8, y, cw - 1.6, 26, fill, T.ink if me else None, 2, 3)
        c.ctext(x + (i + 0.5) * cw, y + 13, name(tag, now), 9.8, ink, 600)


def snapshot(c, T, y, row, title, sub, letter):
    c.text(24, y, letter, H1, T.ink3, weight=600)
    c.text(44, y, title, H1, T.ink, weight=600)
    c.text(44, y + 20, sub, TXT, T.ink2)
    yr = y + 112
    ym = yr + H / 2
    m1, m2 = row["mode"]
    boxes = cells_r16(16, X_S1, S1, CELL)
    box = boxes[15 - BOX]
    magnified(c, T, X_S1, y + 38, S1, row["before"][0][BOX - 1], (box[0], box[-1] + CELL, yr - 2), (1, 42))
    c.line(X_IN - 6, ym, X_IN, ym, T.ink, 1.8)
    c.line(X_OUT1, ym, X_IN2, ym, T.ink, 1.8)
    c.line(X_OUT2, ym, X_OUT2 + 8, ym, T.ink if "X" in row else T.row, 1.8)
    yb = stage_r16(c, T, X_S1, yr, S1, 16, row["before"][0], m1, X_IN, X_OUT1,
                   ("radix-16 butterfly 1 computes", "radix-16 butterfly 1 is idle"))
    stage_r16(c, T, X_S2, yr, S2, 1, row["before"][1], m2, X_IN2, X_OUT2, ("butterfly 2 computes", "butterfly 2 is idle"), cell=CELL2)
    c.text(X_IN - 9, ym + 4.5, name(row["in"]), TXT, T.ink, "end", 600)
    for i, (bx, tg) in enumerate(zip(boxes, reversed(row["before"][0]))):
        c.text(bx[-1] + CELL, yr - 7, name(tg[0]), 9.8 if tg[0][1] == 0 else 8.7, T.ink, "end")
    times(c, T, X_MUL, ym, "general", 11)
    c.ctext(X_MUL, yr - 25, name(row["out"][0]), SMALL, T.ink)
    c.ctext(X_MUL, yr - 7, f"$\\times W_{{256}}^{{{row['exp'][0]}}}$", SMALL, T.gen_d)
    if "X" in row:
        c.text(X_OUT2 + 10, ym + 4.5, f"$X[{row['X'][1]}]$", TXT, T.ink, weight=600)
    return yr, yb


def legend(c, T, y, items, radix):
    x = 44
    for tag, text in items:
        for i in range(3):
            register(c, T, x + 4.4 * i, y - 11, tag, radix, h=22, w=4.4)
        x += 13.2 + 7
        x += c.text(x, y + 4, text, SMALL, T.ink2) + 20


def draw(T):
    tr = trace()
    c = new(T, 600, "The radix-16 single-path delay-feedback pipeline",
            "All 255 registers of the N = 256 pipeline at two clocks. At clock 250 the first butterfly takes the oldest word of fifteen "
            "16-word delays and the new sample; at clock 266 all words move one place to the right. One delay is magnified: word 42, the "
            "interim result A[2,10], enters it at clock 250 and leaves it at clock 266.")
    _, yb = snapshot(c, T, 34, tr[250], "Clock 250: stage 1 computes",
                     "$250=(\\text{FA})_{16}$. The first hexadecimal digit is F, so butterfly 10 takes the oldest word of every box and the new sample.",
                     "a")
    c.text(X_S1, yb + 50, "Results $k_0=1\\dots15$ go back into the fifteen places that become free; result $k_0=0$ leaves at once.", TXT, T.ink2)
    y2 = 308
    c.line(24, y2 - 22, W - 24, y2 - 22, T.hair, 1)
    snapshot(c, T, y2 + 4, tr[266], "Clock 266: stage 1 fills",
             "$266-256=(\\text{0A})_{16}$. The first digit is not F: every word moves one place, a result leaves, a sample of the next transform enters.",
             "b")
    legend(c, T, 572, [
        ((0, 0, 8), "input word, waits for stage-1 butterfly $n_0$"),
        ((0, 1, 128), "stage-1 result, waits for stage-2 butterfly $k_0$"),
        ((0, 2, 0), "finished"),
        ((1, 0, 8), "next transform"),
        (None, "empty"),
    ], 16)
    return c

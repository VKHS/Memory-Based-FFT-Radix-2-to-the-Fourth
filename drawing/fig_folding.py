"""The same 32 butterflies on 32, 2 and 1 hardware units."""
import numpy as np

from models.memory_based import run_memory_fft
from models.pipelines import run_r16mdc, run_r16sdf

from .parts import H1, MICRO, SMALL, TXT, new

CELL, STEP = 24.6, 50                    # size of a cell, distance of the two rows


def clocks():
    """Clock at which butterfly b of each stage runs, read from the simulated machines."""
    x = np.ones(256)
    sdf = [[], []]
    for row in run_r16sdf(x)[1]:
        for s in (0, 1):
            if row["mode"][s] == "compute" and row["out"][s] is not None and len(sdf[s]) < 16:
                sdf[s].append(row["clock"])
    mdc = [[], []]
    for row in run_r16mdc(x)[1]:
        for s in (0, 1):
            if row["bf"][s] is not None:
                mdc[s].append(row["clock"])
    mem = [[], []]
    for row in run_memory_fft(x, 16, "radix16")[1]:
        mem[row["read"]["pass"]].append(row["clock"])
    return sdf, mdc, mem


def draw(T):
    sdf, mdc, mem = clocks()
    c = new(T, 556, "Folding the flow graph",
            "A 2 by 16 table of the 32 radix-16 butterflies, four times: with 32 units, with one unit per stage at one word per clock, "
            "with one unit per stage at sixteen words per clock, and with one unit for all. Every cell shows the clock of its butterfly.")
    c.text(24, 30, "Rows: stage 1 and stage 2. Columns: butterfly $b$. The number in a cell is the clock at which this butterfly runs. "
                   "A dark frame is one butterfly unit.", TXT, T.ink2)
    panels = [
        ("a", "Flow graph", "every butterfly is a unit", [[0] * 16, [0] * 16], "all", ("32", "every clock", "1 clock", "on a line")),
        ("b", "Pipeline, 1 word per clock", "one unit per stage (R16SDF)", sdf, "row", ("2", "1 of 16 clocks", "256 clocks", "in a delay")),
        ("c", "Pipeline, 16 words per clock", "one unit per stage (R16MDC)", mdc, "row", ("2", "every clock", "16 clocks", "in a delay")),
        ("d", "Memory-based", "one unit for both stages", mem, "one", ("1", "every clock", "32 clocks", "at an address")),
    ]
    names = ("units", "each one works in", "a transform every", "a word waits")
    w, pad = 16 * CELL, 5
    for i, (letter, title, sub, table, unit, facts) in enumerate(panels):
        x, top = (62, 536)[i % 2], (66, 316)[i // 2]
        c.text(x - 26, top + 14, letter, H1, T.ink3, weight=600)
        t = c.text(x - 6, top + 14, title, H1, T.ink, weight=600)
        c.text(x - 6 + t + 14, top + 14, sub, TXT, T.ink2)
        y0 = top + 60
        for b in range(16):
            c.ctext(x + (b + 0.5) * CELL, y0 - 19, str(b), SMALL, T.ink3)
        for s in (0, 1):
            y = y0 + s * STEP
            c.ctext(x - 20, y + CELL / 2, str(s + 1), TXT, T.ink2, 600)
            if unit == "row":
                c.rect(x - pad, y - pad, w + 2 * pad, CELL + 2 * pad, T.bf, None, 0, 8)
        if unit == "one":
            c.rect(x - pad, y0 - pad, w + 2 * pad, STEP + CELL + 2 * pad, T.bf, None, 0, 8)
            ya = y0 + CELL                                   # the path through the table
            c.wire([(x + 15.5 * CELL, ya + 1), (x + 15.5 * CELL, ya + 13), (x + 0.5 * CELL, ya + 13), (x + 0.5 * CELL, ya + 25)],
                   T.on_bf, 1.5, r=5, head=T.on_bf, size=6)
        for s in (0, 1):
            y = y0 + s * STEP
            for b in range(16):
                cx = x + b * CELL
                if unit == "all":
                    c.rect(cx - 0.2, y - 1.5, CELL - 1.6, CELL + 3, T.bf, None, 0, 5)
                    c.rect(cx + 2.3, y + 1, CELL - 6.6, CELL - 2, T.data[b], None, 0, 3)
                    c.ctext(cx + CELL / 2 - 1, y + CELL / 2, str(table[s][b]), SMALL, T.on_data[b], 600)
                else:
                    c.rect(cx + 1, y + 1, CELL - 2, CELL - 2, T.data[b], None, 0, 3)
                    c.ctext(cx + CELL / 2, y + CELL / 2, str(table[s][b]), MICRO + (1 if table[s][b] < 100 else 0.4), T.on_data[b], 600)
        yf = y0 + STEP + CELL + 26
        c.line(x - 6, yf - 6, x + w + 6, yf - 6, T.hair, 1)
        for name, fact, xf in zip(names, facts, (x - 6, x + 62, x + 178, x + 296)):
            c.text(xf, yf + 12, name, SMALL, T.ink3)
            c.text(xf, yf + 32, fact, 14, T.ink, weight=600)
    return c

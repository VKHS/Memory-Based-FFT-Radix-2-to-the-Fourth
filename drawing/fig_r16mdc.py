"""The radix-16 multi-path delay commutator and how it transposes a 16 x 16 block."""
import numpy as np

from models.flowgraph import HEX
from models.pipelines import run_r16mdc

from .fig_r16sdf import name
from .parts import H1, MICRO, SMALL, TXT, W, new

NOW = 17                                  # clock of the snapshot: butterfly 2 uses word 42
LANE = 21


def draw(T):
    _, tr, _ = run_r16mdc(np.ones(256 * 3), 256)
    row = tr[NOW]
    c = new(T, 1062, "The radix-16 multi-path delay commutator",
            "Two radix-16 butterflies, fifteen multipliers and a commutator made of 120 registers, a 16 by 16 rotating switch and 120 "
            "registers. Below, the position of the 256 words at four points of the commutator.")
    c.text(24, 34, "a", H1, T.ink3, weight=600)
    c.text(44, 34, f"Hardware for $N=256$, sixteen words per clock, at clock {NOW} of a running stream", H1, T.ink, weight=600)
    Y = [94 + LANE * m for m in range(16)]
    now = row["bf"][1][0]                 # transform whose stage-2 butterflies run now
    for y in Y:
        c.line(76, y, 640, y, T.edge, 1.2)
    for m, tag in enumerate(row["in"]):
        c.text(70, Y[m] + 4.2, name(tag, now), 12, T.ink, "end")

    def unit(x, label, sub):
        c.rect(x, Y[0] - 13, 40, Y[-1] - Y[0] + 26, T.bf, None, 0, 7)
        c.ctext(x + 20, (Y[0] + Y[-1]) / 2, label, TXT, T.on_bf, 600, rotate=-90)
        c.ctext(x + 20, Y[0] - 25, sub, TXT, T.ink)
    unit(86, "radix-16 butterfly 1", f"$n_0={row['bf'][0][1]}$")
    unit(590, "radix-16 butterfly 2", f"$k_0={row['bf'][1][1]}$")
    n0 = row["bf"][0][1]
    for k in range(1, 16):
        c.rect(144, Y[k] - 7.5, 26, 15, T.gen, None, 0, 7.5)
        c.ctext(157, Y[k], str(n0 * k), MICRO + 0.5, T.on_gen, 600)
    c.ctext(157, Y[0] - 25, "$\\times W_{256}^{e}$", TXT, T.gen_d)
    cw, ch = 9.4, 15

    def cell(x, y, tag):
        k0 = tag[2] // 16
        if tag[0] == now:
            me = tag[2] == 42
            c.rect(x + 0.5, y - ch / 2, cw - 1, ch, T.data[k0], T.ink if me else None, 1.8, 2)
        else:
            c.rect(x + 1, y - ch / 2 + 0.5, cw - 2, ch - 1, T.bg, T.data[k0], 1.2, 2)
    pre, post = row["state"][0]
    xp, xq = 184, 438
    for m in range(16):
        for i, tag in enumerate(reversed(pre[m])):      # newest word on the left
            cell(xp + i * cw, Y[m], tag)
        for i, tag in enumerate(reversed(post[m])):
            cell(xq + i * cw, Y[m], tag)
    c.ctext(xp + 60, Y[0] - 25, "delays $k_0$", TXT, T.ink)
    c.ctext(xq + 60, Y[0] - 25, "delays $15-n_0$", TXT, T.ink)
    # the switch at this clock
    xs, xe = 338, 426
    c.rect(xs, Y[0] - 12, xe - xs, Y[-1] - Y[0] + 24, T.panel, T.edge, 1.2, 7)
    a, b = row["comm"][0][1], row["comm"][0][2]
    for m in range(16):
        src = a.index(b[m])
        k0 = b[m][2] // 16
        c.path(f"M{xs + 6} {Y[src]}C{(xs + xe) / 2} {Y[src]} {(xs + xe) / 2} {Y[m]} {xe - 6} {Y[m]}", None, T.data[k0], 2, cap="round")
    c.ctext((xs + xe) / 2, Y[0] - 25, "switch", TXT, T.ink)
    for m, (_, k) in enumerate(row["X"]):
        c.text(645, Y[m] + 4.2, f"$X[{k}]$", 12, T.ink, weight=600 if m == 10 else 400)
    x = 724
    notes = [
        ("Both butterflies work at every clock", ["A transform enters every 16 clocks."]),
        ("120 + 120 = 240 registers", ["$N-16$ for any $N=16^{\\nu}$."]),
        ("Fifteen full multipliers", ["One for each lane $k_0=1\\dots15$."]),
        ("Word 42 arrives", ["$A[2,10]$ left butterfly 1 at clock 10.", "It waited 2 clocks before the switch",
                             "and 5 clocks behind it. Now, at clock", "17, lane 10 brings it to butterfly 2."]),
    ]
    y = 98
    for t, lines in notes:
        c.text(x, y, t, TXT, T.ink, weight=600)
        for i, ln in enumerate(lines):
            c.text(x, y + 19 + 17 * i, ln, TXT, T.ink2)
        y += 52 + 17 * (len(lines) - 1)
    y += 4
    for txt, solid in (("word for stage-2 butterfly $k_0$", True), ("same, next transform", False)):
        if solid:
            c.rect(x, y - 13, 10, 16, T.data[8], None, 0, 2)
        else:
            c.rect(x + 0.6, y - 12.4, 8.8, 14.8, T.bg, T.data[8], 1.3, 2)
        c.text(x + 17, y, txt, SMALL, T.ink2)
        y += 24

    # the four pictures
    yb = 468
    c.line(24, yb - 24, W - 24, yb - 24, T.hair, 1)
    c.text(24, yb + 6, "b", H1, T.ink3, weight=600)
    c.text(44, yb + 6, "The commutator turns rows into columns. Lanes run downwards, clocks to the right", H1, T.ink, weight=600)
    s = 13.2
    names = ["leaving butterfly 1", "after the delays $k_0$", "after the switch", "entering butterfly 2"]
    for p, nm in enumerate(names):
        x0, top = (44, 520)[p % 2], yb + 62 + (p // 2) * 274
        c.text(x0, top - 28, f"{p + 1}", TXT, T.ink3, weight=600)
        c.text(x0 + 13, top - 28, nm, TXT, T.ink, weight=600)
        c.rect(x0, top - 2, 31 * s, 16 * s + 4, T.panel, None, 0, 4)
        for t in (0, 5, 10, 15, 20, 25, 30):
            c.ctext(x0 + (t + 0.5) * s, top - 10, str(t), MICRO, T.ink3)
        for t in range(31):
            for lane, tag in enumerate(tr[t]["comm"][0][p]):
                if tag and tag[0] == 0:
                    k0, n = tag[2] // 16, tag[2] % 16
                    me = tag[2] == 42
                    c.rect(x0 + t * s + 0.5, top + lane * s + 0.5, s - 1, s - 1, T.data[k0], T.ink if me else None, 1.8, 2)
                    c.ctext(x0 + (t + 0.5) * s, top + (lane + 0.5) * s, HEX[n], 9, T.on_data[k0], 600)
        if p % 2 == 0:
            xa = x0 + 31 * s + 6
            c.wire([(xa, top + 8 * s), (xa + 48, top + 8 * s)], T.ink, 1.8, head=T.ink, size=8)
        if p == 1:
            ya = top + 16 * s + 6
            c.wire([(x0 + 7 * s, ya), (x0 + 7 * s, ya + 9), (x0 - 12 * s, ya + 9), (x0 - 12 * s, ya + 38)], T.ink, 1.8, r=5, head=T.ink, size=8)
    c.text(44, 1044, "Colour = $k_0$, number = $n_0$ in hexadecimal. In 1 every lane holds one $k_0$; in 4 every clock holds one $k_0$: the sixteen words "
                     "of one stage-2 butterfly.", 12.5, T.ink2)
    return c

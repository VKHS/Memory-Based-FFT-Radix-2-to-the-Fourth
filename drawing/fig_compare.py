"""Adders and multipliers against throughput for every design at N = 4096."""
from math import log2

import numpy as np

from models.costs import designs
from models.pipelines import run_r24mdc

from .parts import H1, SMALL, TXT, W, new
from .svgkit import text_width

N = 4096


def draw(T):
    ds = designs(N)
    m16 = run_r24mdc(np.ones(N), 16)[1]
    ds.append(dict(name="R2^4MDC", kind="pipeline", radix="2^4", P=16, adders=m16["adders"], full=m16["multipliers"],
                   clocks=m16["clocks"]))
    for d in ds:
        nominal = d["clocks"] if d["kind"] == "pipeline" else 3 * N // d["P"]
        d["rate"] = N / nominal            # words per clock, without the few clocks of latency
    c = new(T, 566, "Adders and multipliers against throughput",
            "Two logarithmic charts for N = 4096. All designs lie on three lines of adder utilisation: 100, 50 and "
            "6.25 percent. The number of full multipliers follows two lines, one for pipelines and one for memories.")
    blue = T.data[8]

    def tag(x, y, txt, anchor="start", weight=500, color=None):
        """A label on a small piece of background, so that no line runs through it."""
        w = text_width(txt, SMALL, weight)
        x0 = {"start": x, "middle": x - w / 2, "end": x - w}[anchor]
        c.rect(x0 - 3, y - 11, w + 6, 15, T.bg, None, 0, 2)
        c.text(x, y, txt, SMALL, color or T.ink, anchor, weight)

    def chart(x0, y0, w, h, letter, title, sub, key, ymin, ymax, ticks, lines, labels, head):
        c.text(x0 - 46, 34, letter, H1, T.ink3, weight=600)
        c.text(x0 - 26, 34, title, H1, T.ink, weight=600)
        c.text(x0 - 26, 54, sub, TXT, T.ink2)
        xmin, xmax = 0.25, 26
        X = lambda v: x0 + w * (log2(v) - log2(xmin)) / (log2(xmax) - log2(xmin))
        Y = lambda v: y0 + h - h * (log2(v) - log2(ymin)) / (log2(ymax) - log2(ymin))
        for v in ticks:
            c.line(x0, Y(v), x0 + w, Y(v), T.hair, 1)
            c.text(x0 - 8, Y(v) + 4.5, str(v), SMALL, T.ink2, "end")
        for v, s in ((0.25, "¼"), (0.5, "½"), (1, "1"), (2, "2"), (4, "4"), (8, "8"), (16, "16")):
            c.line(X(v), y0 + 8, X(v), y0 + h, T.hair, 1)
            c.ctext(X(v), y0 + h + 14, s, SMALL, T.ink2)
        c.ctext(x0 + w / 2, y0 + h + 36, "words per clock", TXT, T.ink)
        if head:
            c.text(x0 - 26, y0 - 2, head, SMALL, T.ink2)
        for k, a, lab, anchor in lines:
            b = ymax / k
            c.line(X(a), Y(k * a), X(b), Y(k * b), T.ink3, 1.4, dash="6 4")
            tag(X(b), y0 - 2, lab, anchor, 600, T.ink2)
        for (rate, val), dx, dy, anchor, txt in labels:
            tag(X(rate) + dx, Y(val) + dy, txt, anchor)
        for d in sorted(ds, key=lambda d: d["radix"] != "16"):
            x, y = X(d["rate"]), Y(d[key])
            r16 = d["radix"] == "16"
            shared = any(o["radix"] == "16" and o["kind"] == d["kind"] and o[key] == d[key] and abs(o["rate"] - d["rate"]) < 1e-9
                         for o in ds) and not r16
            if d["kind"] == "pipeline":
                if r16:
                    c.circle(x, y, 8.5, T.bg, T.ink, 2)
                else:
                    c.circle(x, y, 4.8 if shared else 6.4, blue)
            elif r16:
                c.rect(x - 8.5, y - 8.5, 17, 17, T.bg, T.ink, 2, 2.5)
            else:
                q = 4.6 if shared else 6
                c.rect(x - q, y - q, 2 * q, 2 * q, blue, None, 0, 1.5)

    chart(76, 92, 392, 326, "a", "Complex adders", "$N=4096$; both axes are logarithmic", "adders", 6.2, 300, (8, 16, 32, 64, 128, 256),
          [(12, 0.517, "100 %", "middle"), (24, 0.2584, "50 %", "middle"), (192, 0.25, "6.25 %", "middle")],
          [((1, 192), 16, 4, "start", "R16SDF"), ((16, 192), 0, 23, "middle", "MDC, 16"),
           ((1, 24), -14, 5, "end", "R2⁴SDF"), ((8, 96), 13, 5, "start", "MDC, 8"), ((4, 48), 13, 5, "start", "MDC, 4"), ((2, 24), 13, 5, "start", "MDC, 2"),
           ((16 / 3, 64), 16, 5, "start", "memory, 16 words"), ((8 / 3, 32), 13, 5, "start", "memory, 8 words"),
           ((4 / 3, 16), 13, 5, "start", "memory, 4 words"), ((2 / 3, 8), 13, 5, "start", "memory, 2 words"), ((1 / 3, 8), 0, -13, "middle", "1 word")],
          "adders at work:")
    chart(558, 92, 350, 326, "b", "Full complex multipliers", "$W_{16}$ rotators are not counted", "full", 0.74, 44, (1, 2, 4, 8, 16, 32),
          [(2, 0.37, "pipelines", "start"), (3, 0.25, "memories", "end")],
          [((1, 2), 16, 5, "start", "both SDF"), ((16, 30), 0, 22, "middle", "MDC, 16"),
           ((8, 16), 13, 5, "start", "MDC, 8"), ((4, 8), 13, 5, "start", "MDC, 4"), ((2, 4), 13, 5, "start", "MDC, 2"),
           ((16 / 3, 15), -15, 4, "end", "memory, 16 words"), ((8 / 3, 8), -12, 4, "end", "memory, 8 words"), ((4 / 3, 4), -12, 4, "end", "memory, 4 words"),
           ((2 / 3, 2), -12, 4, "end", "2 words"), ((1 / 3, 1), 12, 5, "start", "1 word")], None)
    y = 498
    c.line(24, y - 22, W - 24, y - 22, T.hair, 1)
    x = 24
    items = [("circle", False, "pipeline, radix 16"), ("circle", True, "pipeline, radix 2⁴"),
             ("rect", False, "memory-based, radix 16"), ("rect", True, "memory-based, radix 2⁴")]
    for shape, solid, t in items:
        cx = x + 9
        if shape == "circle":
            c.circle(cx, y, 6.4 if solid else 7.5, blue if solid else T.bg, None if solid else T.ink, 2)
        else:
            q = 6 if solid else 7.5
            c.rect(cx - q, y - q, 2 * q, 2 * q, blue if solid else T.bg, None if solid else T.ink, 2, 2)
        x += 24 + c.text(x + 24, y + 4.5, t, TXT, T.ink) + 28
    c.text(24, y + 32, "A blue mark inside an open one: radix 16 and radix 2⁴ cost the same there. The numbers are words per clock. The memory-based",
           TXT, T.ink2)
    c.text(24, y + 50, "multipliers rest during the last pass, which needs no twiddles; that is why their line lies higher.", TXT, T.ink2)
    return c

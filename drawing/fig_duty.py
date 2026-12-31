"""When the adders of both pipelines work."""
import numpy as np

from models.pipelines import run_r16sdf, run_r24sdf

from .parts import H1, SMALL, TXT, new


def runs(flags):
    out, start = [], None
    for t, f in enumerate(list(flags) + [False]):
        if f and start is None:
            start = t
        if not f and start is not None:
            out.append((start, t))
            start = None
    return out


def draw(T):
    x = np.ones(256 * 3)
    t16, t2 = run_r16sdf(x, 256)[1], run_r24sdf(x, 256)[1]
    c = new(T, 706, "When the adders work",
            "256 clocks of a running stream. Rows are as high as the number of complex adders they contain, "
            "64 for a radix-16 butterfly and 2 for a radix-2 butterfly; solid areas are clocks in which the adders work.")
    x0, dx, u = 150, 2.575, 2.75
    X = lambda t: x0 + t * dx
    c.text(24, 34, "Height of a bar = its complex adders, width = clocks. Solid = the adders work", H1, T.ink, weight=600)
    y = 84
    c.text(x0 - 12, y - 14, "clock", SMALL, T.ink3, "end")
    for t in range(0, 257, 32):
        c.ctext(X(t), y - 18, str(t), SMALL, T.ink2)
        c.line(X(t), y - 8, X(t), 640, T.hair, 1)
    xr = X(256) + 20
    c.text(xr, y - 14, "adders", SMALL, T.ink3)
    c.text(xr + 54, y - 14, "work in", SMALL, T.ink3)

    def bar(y, flags, adders, name, sub=None, r=3):
        h = adders * u
        c.rect(X(0), y, 256 * dx, h, T.bf2, None, 0, r)
        for a, b in runs(flags):
            c.rect(X(a) + 0.1, y, (b - a) * dx - 0.2, h, T.bf, None, 0, min(r, 3) if (b - a) * dx > 6 else 0.8)
        c.text(x0 - 12, y + h / 2 + (4.5 if not sub else -3), name, TXT, T.ink, "end", 600)
        if sub:
            c.text(x0 - 12, y + h / 2 + 14, sub, SMALL, T.ink2, "end")
        busy = sum(flags)
        c.text(xr, y + h / 2 + 4.5, str(adders), TXT, T.ink, weight=600)
        c.text(xr + 54, y + h / 2 + 4.5, f"{busy} of 256", TXT, T.ink)
        return y + h, busy * adders
    work16 = work2 = 0
    c.text(24, y + 12, "Radix 16", 14, T.ink, weight=600)
    for s in (0, 1):
        flags = [t16[256 + t]["mode"][s] == "compute" for t in range(256)]
        y, w = bar(y, flags, 64, f"stage {s + 1}", ("clock = $(\\text{F}\\ast)_{16}$", "clock = $(\\ast\\text{F})_{16}$")[s])
        work16 += w
        y += 10
    c.rect(x0 - 2, y - 6, 256 * dx + 4, 34, T.bg)
    c.text(x0, y + 11, f"128 adders × 256 clocks: {work16} of {128 * 256} possible additions are used, 6.25 %", TXT, T.ink2)
    y += 46
    c.text(24, y + 8, "Radix 2⁴", 14, T.ink, weight=600)
    for s in range(8):
        flags = [t2[256 + t]["mode"][s] == "compute" for t in range(256)]
        y, w = bar(y, flags, 2, ("I", "II", "III", "IV")[s % 4], r=1.5)
        work2 += w
        y += 11 if s != 3 else 18
    c.rect(x0 - 2, y - 7, 256 * dx + 4, 60, T.bg)
    c.text(x0, y + 12, f"16 adders × 256 clocks: {work2} of {16 * 256} possible additions are used, 50 %", TXT, T.ink2)
    assert work16 == work2 == 2048
    c.text(24, y + 40, "The solid areas are equal: 2048 complex additions per transform.", TXT, T.ink, weight=600)
    return c

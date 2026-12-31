"""The six machines on one page."""
from models.flowgraph import bitrev, classify, radix16_twiddles, rotation_map

from .fig_r16sdf import trace as trace16
from .fig_r24sdf import trace as trace2
from .machine import states, word_color
from .parts import SMALL, TXT, comb, new, times
from .registers import word_style

CARD_W, CARD_H = 262, 220
XS = (130, 406, 682)
YS = (84, 358)
PITCH = 0.655                            # distance of two lines of the flow graphs


def field(c, T, x, y):
    """256 lines are too many for this size: a tinted field with every fourth line."""
    c.rect(x + 12, y - 2, CARD_W - 24, 256 * PITCH + 4, "#e9edf5", None, 0, 3)
    for p in range(0, 256, 4):
        c.line(x + 12, y + p * PITCH, x + CARD_W - 12, y + p * PITCH, T.row, 0.4)


def flow16(c, T, x, y):
    field(c, T, x, y)
    e = radix16_twiddles(256)[0]
    for b in range(16):
        xs = x + 24 + 7.4 * b
        c.line(xs, y + b * PITCH, xs, y + (240 + b) * PITCH, T.data[b], 1.5)
        for m in range(16):
            c.circle(xs, y + (b + 16 * m) * PITCH, 1.25, T.data[b])
    for p in range(256):
        kind = classify(int(e[p]), 256)
        if kind != "one":
            c.rect(x + 160, y + (p - 0.45) * PITCH, 18, 0.9 * PITCH, T.gen if kind == "general" else T.fix)
    for b in range(16):
        c.line(x + 218, y + 16 * b * PITCH, x + 218, y + (16 * b + 15) * PITCH, T.data[b], 3.4)


def flow24(c, T, x, y):
    field(c, T, x, y)
    maps = rotation_map(256, 4)
    xs = x + 18
    step = {128: 0.5, 64: 0.5, 32: 0.62, 16: 0.86, 8: 1.3, 4: 1.7, 2: 2.6, 1: 0}
    for s, d in enumerate((128, 64, 32, 16, 8, 4, 2, 1)):
        for p in range(256):
            if not p & d and (s >= 4 or p % 2 == 0 or s == 3):
                b = p % 16 if s < 4 else bitrev(p // 16, 4)
                xx = xs + (p % d) * step[d]
                c.line(xx, y + p * PITCH, xx, y + (p + d) * PITCH, T.data[b], 1.0 if s < 3 else 0.8)
        xs += step[d] * (d - 1)
        if s < 7:
            w = 9 if s == 3 else 4.6
            for p in range(256):
                kind = classify(int(maps[s][p]), 256)
                if kind == "one":
                    continue
                col = {"general": T.gen, "fixed": T.gen if s == 3 else T.fix, "mj": T.gen if s == 3 else T.mj}[kind]
                c.rect(xs + 2.6, y + (p - 0.45) * PITCH, w, 0.9 * PITCH if kind != "mj" or s == 3 else 0.35, col)
            xs += w + 5.2


def strip(c, T, x, y, tags, radix, w, h, now):
    for i, tag in enumerate(reversed(tags)):
        fill, _ = word_style(T, tag, radix, now)
        c.rect(x + i * w + 0.08, y, w - 0.16, h, fill)
    return x + len(tags) * w


def pipe16(c, T, x, y):
    row = trace16(3)[256 + 250]
    w, h, ym = 0.72, 28, y + 70
    c.line(x + 8, ym, x + CARD_W - 8, ym, T.edge, 1.2)
    start = xx = x + 15
    for tg in reversed(row["before"][0]):
        xx = strip(c, T, xx, ym - h / 2, tg, 16, w, h, 1) + 0.8
    end1 = xx - 0.8
    c.rect(start - 2, ym + 28, end1 - start + 4, 28, T.bf, None, 0, 5)
    c.ctext((start + end1) / 2, ym + 42, "radix-16 butterfly", SMALL, T.on_bf, 600)
    times(c, T, end1 + 11, ym, "general", 7)
    start2 = xx = end1 + 22
    for tg in reversed(row["before"][1]):
        xx = strip(c, T, xx, ym - h / 2, tg, 16, 1.5, h, 1)
    c.rect(start2 - 2, ym + 28, xx - start2 + 4, 28, T.bf, None, 0, 5)
    c.ctext((start2 + xx) / 2, ym + 42, "16", SMALL, T.on_bf, 600)
    c.ctext((start + end1) / 2, ym - 27, "15 × 16 registers", SMALL, T.ink2)
    c.ctext((start2 + xx) / 2 - 2, ym - 27, "15 × 1", SMALL, T.ink2)


def pipe24(c, T, x, y):
    row = trace2(3)[256 + 250]
    h, ym = 28, y + 70
    c.line(x + 8, ym, x + CARD_W - 8, ym, T.edge, 1.2)
    xx = x + 14
    for s, tags in enumerate(row["before"]):
        st, w = xx, 0.6 if s < 4 else 1.25
        xx = strip(c, T, xx, ym - h / 2, tags[0], 2, w, h, 1)
        cw = max(xx - st, 5)
        c.rect((st + xx) / 2 - cw / 2, ym + 28, cw, 28, T.bf, None, 0, 3 if cw > 8 else 1.8)
        if s < 3:
            c.ctext((st + xx) / 2, ym + 42, ("I", "II", "III")[s], SMALL, T.on_bf, 600)
        if s < 4:
            c.ctext((st + xx) / 2, ym - 27, ("128", "64", "32", "16")[s], SMALL, T.ink2)
        if s == 5:
            c.ctext((st + xx) / 2 + 5, ym - 27, "8, 4, 2, 1", SMALL, T.ink2)
        if s < 7:
            kind = ("mj", "fixed", "mj", "general")[s % 4]
            r, g = (4.4, 5.1) if s < 3 else (7, 8.4) if s == 3 else (3.4, 4.1)
            times(c, T, xx + g, ym, kind, r)
            xx += 2 * g


def memory(c, T, x, y, elem):
    done, _ = states(256, elem)[8]
    cell = 7.4
    x0, y0 = x + 20, y + 20
    for a in range(256):
        fill, _ = word_color(T, a, done[a], elem)
        c.rect(x0 + (a % 16) * cell + 0.35, y0 + (a // 16) * cell + 0.35, cell - 0.7, cell - 0.7, fill, None, 0, 1.2)
    x1, ym = x0 + 16 * cell, y0 + 8 * cell
    xb, wb = x + 176, 64
    c.wire([(x1 + 6, ym - 30), (xb - 4, ym - 30)], T.ink, 2.6, head=T.ink, size=8)
    c.wire([(xb - 4, ym + 30), (x1 + 6, ym + 30)], T.ink, 2.6, head=T.ink, size=8)
    if elem == "radix16":
        c.rect(xb, y0, wb, 16 * cell, T.bf, None, 0, 7)
        c.ctext(xb + wb / 2, ym - 9, "radix-16", SMALL, T.on_bf, 600)
        c.ctext(xb + wb / 2, ym + 7, "butterfly", SMALL, T.on_bf, 600)
    else:
        c.rect(xb, y0, wb, 16 * cell, T.bf2, T.bf, 1.8, 7)
        for d, off, step in ((8, 6, 2.7), (4, 30, 3), (2, 45, 4), (1, 57, 0)):
            for p in range(16):
                if not p & d:
                    comb(c, xb + off + (p % d) * step, [y0 + (p + 0.5) * cell, y0 + (p + d + 0.5) * cell], T.bf, 1.1, 1.4)
    c.ctext(x0 + 8 * cell, y0 - 12, "256 words, 16 banks", SMALL, T.ink2)


def draw(T):
    c = new(T, 606, "One transform, six machines",
            "Two rows, radix 16 and radix 2^4, and three columns: flow graph, pipeline and memory-based processor, each "
            "drawn for N = 256 with its adders, full multipliers and clocks per transform.")
    heads = [("Flow graph", "every butterfly is a unit"), ("Pipeline", "one unit per stage"), ("Memory-based", "one unit for all stages")]
    for x, (h, s) in zip(XS, heads):
        c.text(x + 2, 32, h, 17, T.ink, weight=600)
        c.text(x + 2, 52, s, TXT, T.ink2)
    for x in XS[:2]:
        xa = x + CARD_W - 50
        c.wire([(xa, 36), (xa + 46, 36)], T.ink, 1.8, head=T.ink, size=8)
        c.ctext(xa + 20, 24, "fold", SMALL, T.ink2)
    for y, (big, sup) in zip(YS, (("16", None), ("2", "4"))):
        c.text(28, y + 84, "radix", TXT, T.ink2)
        w = c.text(26, y + 134, big, 56, T.ink, weight=600)
        if sup:
            c.text(26 + w + 1, y + 108, sup, 28, T.ink, weight=600)
    c.wire([(52, YS[0] + 160), (52, YS[1] + 58)], T.ink, 1.8, head=T.ink, size=8)
    c.rect(30, YS[0] + 188, 60, 38, T.bg)
    c.text(28, YS[0] + 204, "open the", SMALL, T.ink2)
    c.text(28, YS[0] + 219, "butterfly", SMALL, T.ink2)
    facts = [
        [("2048", "adders"), ("224", "multipliers"), ("1", "step")],
        [("128", "adders"), ("1", "multiplier"), ("256", "clocks")],
        [("64", "adders"), ("15", "multipliers"), ("32", "clocks")],
        [("2048", "adders"), ("224", "multipliers"), ("1", "step")],
        [("16", "adders"), ("1", "multiplier"), ("256", "clocks")],
        [("64 to 8", "adders"), ("15 to 1", "multipliers"), ("32 to 527", "clocks")],
    ]
    funcs = [flow16, pipe16, lambda *a: memory(*a, "radix16"), flow24, pipe24, lambda *a: memory(*a, "radix2^4")]
    for i, f in enumerate(funcs):
        x, y = XS[i % 3], YS[i // 3]
        c.rect(x, y, CARD_W, CARD_H + 18, T.panel, None, 0, 12)
        f(c, T, x, y + 14)
        yy = y + CARD_H - 4
        xs = [x + 16, x + 96, x + 184] if i != 5 else [x + 16, x + 92, x + 172]
        for xf, (v, u) in zip(xs, facts[i]):
            c.text(xf, yy - 6, v, 15, T.ink, weight=600)
            c.text(xf, yy + 9, u, SMALL, T.ink2)
    return c

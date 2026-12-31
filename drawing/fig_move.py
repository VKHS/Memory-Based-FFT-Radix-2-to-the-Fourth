"""From radix 2 to radix 2^4: the rotations move to the right."""
from models.flowgraph import classify, count_rotations, rotation_map

from .parts import H1, SMALL, TXT, W, comb, new, rotation_key
from .svgkit import text_width


def chip(c, T, x, y, label, kind, w=None, size=12.6):
    w = w or text_width(label, size) + 17
    fill, line, ink = {"general": (T.gen, None, T.on_gen), "fixed": (T.fix, None, T.on_fix), "mj": (T.bg, T.mj, T.on_mj)}[kind]
    c.rect(x - w / 2, y - 13, w, 26, fill, line, 1.6, 13)
    c.ctext(x, y, label, size, ink)
    return w


def pill(c, T, x, y, label):
    c.rect(x - 13, y - 9, 26, 18, T.gen, None, 0, 9)
    c.ctext(x, y, label, TXT, T.on_gen)


def draw(T):
    c = new(T, 1010, "From radix 2 to radix 2^4",
            "A rotation with the same angle on both legs of a butterfly may move behind it. Applied to the radix-2 graph this leaves only -j "
            "after level I, only multiples of 22.5 degrees after level II, only -j after level III and one full twiddle after level IV. "
            "Below, the rotations on all 256 lines of the graphs of radix 2, 2^2, 2^3 and 2^4.")
    # a: the rule
    c.text(24, 34, "a", H1, T.ink3, weight=600)
    c.text(44, 34, "The rule", H1, T.ink, weight=600)
    y1, y2 = 82, 122
    for x0, first in ((44, True), (232, False)):
        for y in (y1, y2):
            c.line(x0, y, x0 + 140, y, T.edge, 1.4)
            pill(c, T, x0 + (34 if first else 106), y, "$\\theta$")
        comb(c, x0 + (94 if first else 44), [y1, y2], T.bf, 3, 5)
    c.ctext(208, 102, "=", 20, T.ink, 600)
    c.text(404, 76, "If both legs of a butterfly are turned by the same angle $\\theta$, the angle can be applied", TXT, T.ink2)
    c.text(404, 94, "after it instead: $e^{j\\theta}a\\pm e^{j\\theta}b=e^{j\\theta}(a\\pm b)$. An angle may therefore cross a", TXT, T.ink2)
    c.text(404, 112, "level as long as it does not contain the bit that this level combines. Level II", TXT, T.ink2)
    c.text(404, 130, "combines $p_2$, level III combines $p_3$, level IV combines $p_4$.", TXT, T.ink2)

    # b: moving the terms
    yb = 178
    c.line(24, yb - 16, W - 24, yb - 16, T.hair, 1)
    c.text(24, yb + 12, "b", H1, T.ink3, weight=600)
    c.text(44, yb + 12, "The exponents $e$ of $W_{256}^{e}$ in the first four levels", H1, T.ink, weight=600)
    c.text(W - 24, yb + 12, "$n_1=8p_1+4p_2+2p_3+p_4$,   $k_0=q_1+2q_2+4q_3+8q_4$", TXT, T.ink2, "end")
    cols = [(108, 388), (396, 604), (612, 752), (760, 938)]
    ya, yz = yb + 74, yb + 172
    for (x0, x1), nm in zip(cols, ("after level I", "after level II", "after level III", "after level IV")):
        c.rect(x0, yb + 28, x1 - x0, 184, T.panel, None, 0, 9)
        c.ctext((x0 + x1) / 2, yb + 43, nm, TXT, T.ink2)
    c.text(32, ya + 5, "radix 2", 14, T.ink, weight=600)
    c.text(32, yz + 5, "radix 2⁴", 14, T.ink, weight=600)
    tops = [(144, "$64p_2q_1$", "mj", 248), (214, "$32p_3q_1$", "fixed", 462), (284, "$16p_4q_1$", "fixed", 482), (354, "$n_0q_1$", "general", 812),
            (430, "$64p_3q_2$", "mj", 518), (500, "$32p_4q_2$", "fixed", 538), (570, "$2n_0q_2$", "general", 836),
            (648, "$64p_4q_3$", "mj", 682), (718, "$4n_0q_3$", "general", 862), (849, "$8n_0q_4$", "general", 888)]
    colour = {"mj": T.mj, "fixed": T.fix, "general": T.gen}
    for x, lab, kind, gx in tops:
        c.path(f"M{x} {ya + 14}C{x} {ya + 56} {gx} {yz - 64} {gx} {yz - 23}", None, colour[kind], 1.8)
        c.head((gx, yz - 16), (gx, yz - 27), colour[kind], 8)
    for i, (x, lab, kind, _) in enumerate(tops):
        chip(c, T, x, ya, lab, kind, 57 if i != 3 else 50)
        if i in (0, 1, 2, 4, 5, 7):
            c.ctext(x + 35, ya, "+", 13, T.ink2)
    chip(c, T, 248, yz, "$64p_2q_1$", "mj", 110)
    chip(c, T, 500, yz, "$16(2p_3+p_4)(q_1+2q_2)$", "fixed", 184)
    chip(c, T, 682, yz, "$64p_4q_3$", "mj", 96)
    chip(c, T, 849, yz, "$n_0(q_1+2q_2+4q_3+8q_4)$", "general", 170, 12)
    c.ctext(248, yz + 28, "$1$ or $-j$", TXT, T.ink2)
    c.ctext(500, yz + 28, "a power of $W_{16}$", TXT, T.ink2)
    c.ctext(682, yz + 28, "$1$ or $-j$", TXT, T.ink2)
    c.ctext(849, yz + 28, "$n_0k_0$: radix-16 twiddle", TXT, T.ink2)
    c.text(32, yb + 234, "The two terms with $p_4$ after level II could cross one more level. They stay, because now all multiples of 22.5° and 45° are at one place,",
           TXT, T.ink2)
    c.text(32, yb + 252, "and a pipeline needs one fixed rotator per group instead of two.", TXT, T.ink2)

    # c: maps
    yc = 478
    c.line(24, yc - 24, W - 24, yc - 24, T.hair, 1)
    c.text(24, yc + 4, "c", H1, T.ink3, weight=600)
    c.text(44, yc + 4, "Where the rotations sit: every column is one of the 256 lines", H1, T.ink, weight=600)
    x0, dx, h = 124, 2.42, 12
    xr = x0 + 256 * dx + 12
    for i, (hd, _) in enumerate((("full", T.gen), ("$W_{16}$", T.fix), ("$-j$", T.mj))):
        c.ctext(xr + 22 + 58 * i, yc + 26, hd, TXT, T.ink, 600)
    y = yc + 38
    words = {1: "Four of the seven rows contain general angles: four full multipliers in a pipeline.",
             2: "Two rows contain general angles. The fixed rotations are mixed with them.",
             3: "Two rows contain general angles.",
             4: "One of the seven rows contains general angles: one full multiplier in a pipeline."}
    rows_full = {1: 4, 2: 2, 3: 2, 4: 1}
    for k, nm in ((1, "Radix 2"), (2, "Radix 2²"), (3, "Radix 2³"), (4, "Radix 2⁴")):
        maps = rotation_map(256, k)
        c.text(24, y + 14, nm, 14, T.ink, weight=600)
        tot = [0, 0, 0]
        for s, row in enumerate(maps):
            yy = y + s * h
            c.text(x0 - 8, yy + h - 2.4, str(s + 1), 10, T.ink2, "end")
            c.rect(x0, yy + 0.7, 256 * dx, h - 1.4, T.panel, None, 0, 1.5)
            cnt = count_rotations([row], 256)
            for p, e in enumerate(row):
                kind = classify(int(e), 256)
                if kind != "one":
                    c.rect(x0 + p * dx + 0.2, yy + 1, dx - 0.4, h - 2, {"general": T.gen, "fixed": T.fix, "mj": "#e9cf9d"}[kind])
            for i, kd in enumerate(("general", "fixed", "mj")):
                n = cnt[kd]
                tot[i] += n
                c.ctext(xr + 22 + 58 * i, yy + h / 2, str(n) if n else "–", SMALL, T.ink if n else T.ink3)
        yy = y + 7 * h + 12
        c.line(xr, yy - 9, xr + 160, yy - 9, T.row, 1)
        for i, n in enumerate(tot):
            c.ctext(xr + 22 + 58 * i, yy + 1, str(n), TXT, T.ink, 600)
        assert sum(count_rotations([r], 256)["general"] > 0 for r in maps) == rows_full[k]
        c.text(x0, yy + 5, words[k], TXT, T.ink2)
        y += 7 * h + 32
    rotation_key(c, T, x0, y + 6)
    return c

"""The complete 256-point radix-16 flow graph, with sixteen of its lines under a magnifying glass."""
from models.flowgraph import classify, hexrev, radix16_twiddles

from .parts import MICRO, SMALL, TXT, comb, new, rotation_key, rotation_mark
from .theme import mix

PITCH, GAP = 4.1, 5
GROUP, WORD = 2, 42                     # the magnified lines 32 to 47 and the word that the page follows


def row_y(p, top):
    return top + p * PITCH + (p // 16) * GAP


def small_mark(c, T, x, y, e, N, w=13, h=3.1):
    """A rotation on a line that is too thin for its exponent."""
    kind = classify(e, N)
    if kind == "mj":
        c.rect(x - w / 2, y - h / 2, w, h, T.bg, T.mj, 0.8, h / 2)
    elif kind != "one":
        c.rect(x - w / 2, y - h / 2, w, h, T.gen if kind == "general" else T.fix, None, 0, h / 2)


def lens(c, T, x, y, w, h, x0, y0, y1):
    """The frame of the magnified part and its beam from the lines y0 to y1 at x0."""
    c.poly([(x0, y0), (x, y), (x, y + h), (x0, y1)], T.hair, None, opacity=0.55)
    c.rect(x, y, w, h, T.card, T.ink, 1.6, 10)


def note(c, T, x, y, title, lines):
    c.text(x, y, title, TXT, T.ink, weight=600)
    for i, ln in enumerate(lines):
        c.text(x, y + 19 + 17 * i, ln, TXT, T.ink2)


def draw(T):
    N, top = 256, 102
    e = radix16_twiddles(N)[0]
    bottom = row_y(255, top)
    c = new(T, round(bottom + 24), "The 256-point radix-16 flow graph",
            "256 horizontal lines, sixteen radix-16 butterflies with legs sixteen lines apart, a column of twiddle factors, and sixteen "
            "radix-16 butterflies on neighbouring lines. A magnified part shows the lines 32 to 47 with all their numbers.")
    xl, xr = 90, 474
    x1 = [112 + 14.6 * b for b in range(16)]
    xt, x2 = 372, 428
    c.rect(98, 62, 248, bottom - 62 + 12, T.panel, None, 0, 10)
    c.rect(405, 62, 50, bottom - 62 + 12, T.panel, None, 0, 10)
    c.ctext(222, 26, "Stage 1", 15.5, T.ink, 600)
    c.ctext(222, 46, "legs 16 lines apart", SMALL, T.ink2)
    c.ctext(xt, 26, "Twiddles", 15.5, T.ink, 600)
    c.ctext(xt, 46, "$W_{256}^{n_0k_0}$", TXT, T.ink2)
    c.ctext(x2 + 14, 26, "Stage 2", 15.5, T.ink, 600)
    c.ctext(x2 + 22, 46, "legs 1 line apart", SMALL, T.ink2)
    for p in range(N):
        c.line(xl, row_y(p, top), xr, row_y(p, top), T.ink if p == WORD else T.row, 1.3 if p == WORD else 0.7)
    for g in range(16):
        ym = (row_y(16 * g, top) + row_y(16 * g + 15, top)) / 2
        c.text(xl - 6, ym - 2, "lines", MICRO, T.ink3, "end")
        c.text(xl - 6, ym + 10, f"{16 * g} – {16 * g + 15}", MICRO, T.ink, "end")
    for b in range(16):
        comb(c, x1[b], [row_y(b + 16 * m, top) for m in range(16)], T.data[b], 1.9, 2.5)
        c.circle(x1[b], 78, 7, T.data[b])
        c.ctext(x1[b], 78, str(b), 9, T.on_data[b], 600)
    for p in range(N):
        small_mark(c, T, xt, row_y(p, top), int(e[p]), N)
    for b in range(16):
        ys = [row_y(16 * b + m, top) for m in range(16)]
        comb(c, x2, ys, T.data[b], 2.2, 2)
        ym = (ys[7] + ys[8]) / 2
        c.circle(x2 + 15, ym, 7.5, T.data[b])
        c.ctext(x2 + 15, ym, str(b), 9.4, T.on_data[b], 600)
    # the magnified lines
    lx, ly, lw, lp = 516, 84, 422, 21
    lh = 16 * lp + 60
    y0, y1 = row_y(16 * GROUP, top) - 3, row_y(16 * GROUP + 15, top) + 3
    lens(c, T, lx, ly, lw, lh, xr + 2, y0, y1)
    c.rect(xl - 3, y0, xr - xl + 5, y1 - y0, None, T.ink, 1.5, 4)
    c.text(lx + 16, ly + 24, "Lines 32 to 47, enlarged", TXT, T.ink, weight=600)
    yy = lambda a0: ly + 50 + a0 * lp
    x3 = [lx + 72 + 8.6 * b for b in range(16)]
    for a0 in range(16):
        y, p = yy(a0), 16 * GROUP + a0
        me = p == WORD
        c.line(lx + 56, y, lx + lw - 62, y, T.ink if me else T.row, 1.8 if me else 1)
        c.text(lx + 50, y + 3.8, f"$x$[{p}]", 10.5, T.ink, "end", 600 if me else 400)
        c.text(lx + lw - 56, y + 3.8, f"$X$[{hexrev(p, 2)}]", 10.5, T.ink, weight=600 if me else 400)
    for b in range(16):                 # every butterfly of stage 1 has one leg here
        c.line(x3[b], yy(0) - 13, x3[b], yy(15) + 9, mix(T.data[b], "#ffffff", 0.35), 1.6)
    for b in range(16):
        c.circle(x3[b], yy(b), 4.4, T.data[b], T.card, 1)
    xe, xc = lx + 252, lx + 304
    for a0 in range(16):
        rotation_mark(c, T, xe, yy(a0), int(e[16 * GROUP + a0]), N, h=15, size=11, w=27)
    comb(c, xc, [yy(a0) for a0 in range(16)], T.data[GROUP], 3.2, 4.2)
    c.circle(xc + 19, (yy(7) + yy(8)) / 2, 9, T.data[GROUP])
    c.ctext(xc + 19, (yy(7) + yy(8)) / 2, str(GROUP), 10.5, T.on_data[GROUP], 600)
    # reading guide
    x, y = lx + 4, ly + lh + 42
    note(c, T, x, y, "One line is one memory word", ["The word on line $a$ is replaced again and again, but it never",
                                                     "leaves its line: the whole transform is computed in place."])
    note(c, T, x, y + 78, "One comb is one butterfly", ["It takes the sixteen words under its dots, forms their 16-point DFT",
                                                        "and puts the sixteen results back on the same lines. The number is",
                                                        "the butterfly index $b$."])
    note(c, T, x, y + 173, "Stage 1: $b=n_0$", ["The legs are $n_1=0\\dots15$ before the butterfly and $k_0=0\\dots15$ after it."])
    note(c, T, x, y + 234, "Twiddles: exponent $n_0k_0$", ["31 of the 256 factors are 1 and have no mark. One is $-j$, sixteen are",
                                                           "other multiples of 22.5°, 208 are general angles."])
    rotation_key(c, T, x, y + 292, ("general", "mj"), gap=20)
    rotation_key(c, T, x, y + 318, ("fixed",))
    note(c, T, x, y + 362, "Stage 2: $b=k_0$", ["Sixteen neighbouring lines, $n_0=0\\dots15$ before and $k_1=0\\dots15$ after."])
    note(c, T, x, y + 423, "Output order", ["Line $16k_0+k_1$ holds $X[k_0+16k_1]$: the two hexadecimal digits of",
                                            "the line number change places. Line 42 = (2A)$_{16}$ holds $X$[162], and",
                                            "162 = (A2)$_{16}$."])
    note(c, T, x, y + 518, "The dark line is word 42", ["Butterfly 10 of stage 1 makes it, the factor $W_{256}^{20}$ turns it, and",
                                                        "butterfly 2 of stage 2 uses it. The page follows this word through",
                                                        "every machine."])
    return c

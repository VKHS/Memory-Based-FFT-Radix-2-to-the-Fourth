"""The memory-based radix-16 processor at one clock of stage 1."""
from .machine import CW, LANE, banks, exponents, rotator, states
from .parts import H1, MICRO, SMALL, TXT, W, new

B = 10


def loop(c, T, top, bottom, xb, xe, Y, text):
    """The write-back bus from the right end of the lanes round to the memory."""
    c.wire([(xe, top), (xe, bottom), (30, bottom), (30, top)], T.ink, 4, r=12)
    c.circle(xe, top, 2, T.ink)
    c.circle(30, top, 2, T.ink)
    for y in Y:
        c.line(xb + 16 * CW, y, xe, y, T.edge, 1.2)
        c.wire([(30, y), (xb - 20, y)], T.ink, 1.3, head=T.ink, size=5.5)
    c.ctext((30 + xe) / 2, bottom + 17, text, TXT, T.ink2)


def draw(T):
    done, row = states()[B]
    c = new(T, 632, "The memory-based radix-16 processor",
            "Sixteen memory banks of sixteen words feed a read rotator, one radix-16 butterfly, fifteen multipliers and a write rotator; "
            "the results return to the addresses they came from. Shown at clock 10 of stage 1.")
    c.text(24, 34, f"The whole machine for $N=256$ at clock {B}: stage 1, butterfly $b={B}$", H1, T.ink, weight=600)
    top = 108
    Y = [top + m * LANE for m in range(16)]
    bottom = Y[-1] + 42
    xb, xr, xf, xm, xw, xe = 70, 374, 468, 542, 574, 656
    loop(c, T, top, bottom, xb, xe, Y, "write-back: sixteen results to the same sixteen addresses, in place")
    banks(c, T, xb, top, done, row["read"]["addr"])
    c.ctext(xb + 8 * CW - 4, top - 25, "sixteen banks of sixteen words, hexadecimal addresses", SMALL, T.ink)
    rotator(c, T, xr, 60, top, [(m + B) % 16 for m in range(16)], [T.data[B]] * 16, "read rotator")
    c.rect(xf, top - 13, 42, 15 * LANE + 26, T.bf, None, 0, 7)
    c.ctext(xf + 21, top + 7.5 * LANE, "radix-16 butterfly", TXT, T.on_bf, 600, rotate=-90)
    exponents(c, T, xm, top, [B * m for m in range(16)])
    c.ctext(xm - 3, top - 25, "$\\times W_{256}^{bm}$", TXT, T.gen_d)
    rotator(c, T, xw, 60, top, [(j - B) % 16 for j in range(16)], [T.data[(j - B) % 16] for j in range(16)], "write rotator")
    for m, y in enumerate(Y):
        c.ctext(xf - 17, y - 6.5, str(m), MICRO, T.ink2)
    c.ctext(xf - 17, top - 25, "$m$", TXT, T.ink)
    # what the colours say
    x = 688

    def item(y, fill, a, lines, frame=None):
        c.rect(x, y - 9, 21, 18, fill, frame, 2, 4)
        c.text(x + 31, y + 4, a, TXT, T.ink, weight=600)
        for i, ln in enumerate(lines):
            c.text(x + 31, y + 21 + 16 * i, ln, TXT, T.ink2)
        return y + 26 + 17 * len(lines)
    y = item(100, T.tint[8], "Before stage 1", ["colour = $n_0$, its butterfly"])
    y = item(y + 4, T.data[8], "After stage 1", ["colour = $k_0$, its next butterfly"])
    y = item(y + 4, T.tint[B], "Read now", ["the sixteen words of", "butterfly 10"], T.ink)
    c.text(x, y + 22, "Word 42 = (2A)$_{16}$", TXT, T.ink, weight=600)
    for i, ln in enumerate(["is read now from row 2 of bank 12,", "passes slot $m=2$, is turned by $W_{256}^{20}$", "and goes back to the same place."]):
        c.text(x, y + 40 + 17 * i, ln, TXT, T.ink2)
    y += 118
    c.text(x, y, "What replaced the pipeline", TXT, T.ink, weight=600)
    for i, ln in enumerate(["The second butterfly is gone: this one", "runs stage 1 and then stage 2.",
                            "The delays are gone: a word waits at", "its address, for any number of clocks.",
                            "The switch became two rotators that", "turn by $b$."]):
        c.text(x, y + 18 + 17 * i, ln, TXT, T.ink2)
    # address generator
    yg = bottom + 48
    c.line(24, yg - 8, W - 24, yg - 8, T.hair, 1)
    c.text(24, yg + 20, "Address generator: a counter $(\\text{stage},\\,b)$ and one adder per bank", TXT, T.ink, weight=600)
    cols = [(24, "", ["stage 1", "stage 2"]), (120, "bank $j$ reads row", ["$(j-b)\\,\\mathrm{mod}\\,16$", "$b$"]),
            (310, "slot $m$ takes bank", ["$(m+b)\\,\\mathrm{mod}\\,16$", "$(m+b)\\,\\mathrm{mod}\\,16$"]),
            (510, "twiddle exponent", ["$b\\,m$", "$0$"]),
            (680, "bank $j$ gets result of slot", ["$(j-b)\\,\\mathrm{mod}\\,16$", "$(j-b)\\,\\mathrm{mod}\\,16$"])]
    for xc, h, vals in cols:
        c.text(xc, yg + 46, h, SMALL, T.ink3)
        for i, v in enumerate(vals):
            c.text(xc, yg + 68 + 21 * i, v, TXT, T.ink, weight=600 if xc == 24 else 400)
    return c

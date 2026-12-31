"""The radix-16 butterfly: symbol, inside, and the sixteen roots of unity."""
import math

from models.flowgraph import INSIDE, bitrev

from .parts import SMALL, TXT, comb, heading, new, rotation_mark


def signal_graph(c, T, x_in, x_out, ys, cols, node=6.8):
    """The four radix-2 levels of a 16-point DFT. cols = [(x0, x1), ...] of the crossings."""
    for y in ys:
        c.line(x_in, y, x_out, y, T.edge, 1.3)
    for (x0, x1), d in zip(cols, (8, 4, 2, 1)):
        for p in range(16):
            if not p & d:
                c.line(x0, ys[p], x1, ys[p + d], T.edge, 1.15)
                c.line(x0, ys[p + d], x1, ys[p], T.edge, 1.15)
        for p in range(16):
            minus = bool(p & d)
            c.circle(x0, ys[p], 1.9, T.edge)
            c.circle(x1, ys[p], node, T.bf if minus else T.bg, T.bf, 1.4)
            col = T.on_bf if minus else T.bf
            c.line(x1 - node * 0.45, ys[p], x1 + node * 0.45, ys[p], col, 1.5, cap="round")
            if not minus:
                c.line(x1, ys[p] - node * 0.45, x1, ys[p] + node * 0.45, col, 1.5, cap="round")
    for s in range(3):
        xm = (cols[s][1] + cols[s + 1][0]) / 2
        for p in range(16):
            e = int(INSIDE[s][p])
            rotation_mark(c, T, xm, ys[p], e, 16, h=17, size=SMALL, w=31,
                          label="$-j$" if e == 4 else "$W_{16}$" if e == 1 else f"$W_{{16}}^{e}$")


def draw(T):
    c = new(T, 642, "The radix-16 butterfly",
            "The comb symbol of a 16-point DFT, its signal flow graph with four radix-2 levels, eight fixed rotations by powers of W16 "
            "behind level II and nine rotations by -j, and the sixteen roots of unity on the unit circle.")
    ys = [116 + 28 * p for p in range(16)]
    # a: the symbol
    heading(c, T, 24, 34, "a", "Symbol", "one 16-point DFT")
    for p, y in enumerate(ys):
        c.line(64, y, 156, y, T.row, 1)
        c.text(57, y + 4.4, f"$a[{p}]$", TXT, T.ink, "end")
        c.text(163, y + 4.4, f"$A[{p}]$", TXT, T.ink)
    comb(c, 110, ys, T.data[8], 3, 4.4)
    c.text(24, 596, "$A[k]=\\sum_{m=0}^{15}a[m]\\,W_{16}^{mk}$", 15, T.ink)
    # b: inside
    xb = 236
    heading(c, T, xb, 34, "b", "Inside: four radix-2 levels")
    cols = [(306, 362), (414, 464), (522, 566), (618, 654)]
    for (x0, x1), name, legs in zip(cols, ("Level I", "Level II", "Level III", "Level IV"), (8, 4, 2, 1)):
        c.ctext((x0 + x1) / 2 + 6, 66, name, TXT, T.ink, 600)
        c.ctext((x0 + x1) / 2 + 6, 83, f"legs {legs} apart", SMALL, T.ink2)
    signal_graph(c, T, 288, 680, ys, cols)
    for p, y in enumerate(ys):
        c.text(281, y + 4.4, f"$a[{p}]$", TXT, T.ink, "end")
        c.text(687, y + 4.4, f"$A[{bitrev(p, 4)}]$", TXT, T.ink)
    c.text(xb + 20, 588, "*64 complex adders*, 16 per level; *8 fixed rotations*, all of them", TXT, T.ink2)
    c.text(xb + 20, 606, "behind level II; nine times $-j$, which costs nothing", TXT, T.ink2)
    # c: roots of unity
    xc, yc, R = 852, 190, 64
    heading(c, T, 752, 34, "c", "The sixteen factors", "powers of $W_{16}=e^{-j\\pi/8}$")
    c.line(xc - R - 10, yc, xc + R + 10, yc, T.hair, 1)
    c.line(xc, yc - R - 10, xc, yc + R + 10, T.hair, 1)
    c.circle(xc, yc, R, None, T.row, 1.2)
    names = {0: "$1$", 1: "$W_{16}$", 2: "$W_{16}^2$", 3: "$W_{16}^3$", 4: "$-j$", 6: "$W_{16}^6$", 8: "$-1$", 9: "$W_{16}^9$", 12: "$j$"}
    for m in range(16):
        a = -m * math.pi / 8
        px, py = xc + R * math.cos(a), yc - R * math.sin(a)
        if m % 4:
            used = m in (1, 2, 3, 6, 9)
            c.line(xc, yc, px, py, T.fix if used else T.fix_t, 1.5)
            c.circle(px, py, 5.5 if used else 4, T.fix if used else T.fix_t, None if used else T.fix, 1)
        else:
            c.circle(px, py, 5.5, T.bg, T.mj, 1.6)
        if m in names:
            far = 22 if m % 4 else 17
            c.ctext(xc + (R + far) * math.cos(a), yc - (R + far - 3) * math.sin(a), names[m], TXT, T.ink)
    y = 314
    c.circle(760, y - 4, 5, T.bg, T.mj, 1.5)
    c.text(772, y, "free: swap and sign", TXT, T.ink2)
    c.circle(760, y + 24, 5, T.fix)
    c.text(772, y + 28, "fixed, used five of twelve:", TXT, T.ink2)
    c.text(772, y + 45, "adders, but no multiplier", TXT, T.ink2)
    c.text(752, y + 92, "45° takes two products:", TXT, T.ink2)
    c.text(752, y + 114, "$(a+jb)W_{16}^2=$", 14, T.ink)
    c.text(752, y + 136, "$[(a+b)+j(b-a)]/\\sqrt 2$", 14, T.ink)
    c.text(752, y + 174, "22.5° takes four products:", TXT, T.ink2)
    c.text(752, y + 196, "$(a+jb)W_{16}=$", 14, T.ink)
    c.text(752, y + 218, "$(ca+sb)+j(cb-sa)$", 14, T.ink)
    c.text(752, y + 240, "$c=\\cos 22.5°$", 14, T.ink)
    c.text(752, y + 260, "$s=\\sin 22.5°$", 14, T.ink)
    return c

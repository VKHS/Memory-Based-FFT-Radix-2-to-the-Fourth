"""All 32 clocks of the memory-based radix-16 processor."""
from models.flowgraph import classify

from .machine import states, word_color
from .parts import H1, SMALL, TXT, W, hexa, new, rotation_mark

WORD = 42


def draw(T):
    st = states()
    c = new(T, 954, "The 32 clocks of the memory-based radix-16 processor",
            "For every clock and every bank the address that is read, coloured by butterfly slot; the rotation; the fifteen "
            "twiddle exponents; and the content of the 256 addresses after 0, 8, 16, 24 and 32 clocks.")
    c.text(24, 34, "a", H1, T.ink3, weight=600)
    c.text(44, 34, "Which address every bank delivers, in hexadecimal. The result returns to the same place", H1, T.ink, weight=600)
    x0, cw = 98, 26
    top, rh = 96, 17.5
    X = lambda t: x0 + t * cw + (6 if t >= 16 else 0)
    for s in (0, 1):
        c.rect(X(16 * s) + 1, top - 45, 16 * cw - 2, 20, T.bf, None, 0, 5)
        c.ctext(X(16 * s) + 8 * cw, top - 35, f"stage {s + 1}", TXT, T.on_bf, 600)
    c.text(x0 - 10, top - 9, "clock", SMALL, T.ink3, "end")
    for j in range(16):
        c.text(x0 - 10, top + (j + 0.5) * rh + 4, f"bank {j}", 12, T.ink, "end")
    for t in range(32):
        rd = st[t][1]["read"]
        c.ctext(X(t) + cw / 2, top - 13, str(t), SMALL, T.ink2)
        for m, (a, j) in enumerate(zip(rd["addr"], rd["bank"])):
            c.rect(X(t) + 0.7, top + j * rh + 0.7, cw - 1.4, rh - 1.4, T.data[m], None, 0, 3)
            c.ctext(X(t) + cw / 2, top + (j + 0.5) * rh, hexa(a), 10.4, T.on_data[m], 600)
            if a == WORD:
                c.rect(X(t) - 0.6, top + j * rh - 0.6, cw + 1.2, rh + 1.2, None, T.ink, 2.2, 4)
    y = top + 16 * rh + 14
    c.text(x0 - 10, y + 4.5, "rotation $s$", 12, T.ink, "end")
    for t in range(32):
        c.ctext(X(t) + cw / 2, y, str(t % 16), SMALL, T.ink, 500)
    yk = y + 26
    w = c.text(x0, yk + 4, "colour = slot $m$ of the butterfly", SMALL, T.ink2)
    for m in range(16):
        c.rect(x0 + w + 14 + 19 * m, yk - 7.5, 17, 15, T.data[m], None, 0, 3)
        c.ctext(x0 + w + 22.5 + 19 * m, yk, str(m), 10, T.on_data[m], 600)
    xw = x0 + w + 14 + 19 * 16 + 24
    c.rect(xw, yk - 7.5, 22, 15, None, T.ink, 2.2, 4)
    c.text(xw + 30, yk + 4, "word 2A: clock 10 and clock 18", SMALL, T.ink2)
    # twiddles
    yt = yk + 42
    c.line(24, yt - 22, W - 24, yt - 22, T.hair, 1)
    c.text(24, yt + 6, "b", H1, T.ink3, weight=600)
    c.text(44, yt + 6, "What the fifteen multipliers apply: exponents $b\\,m$ in stage 1, nothing in stage 2", H1, T.ink, weight=600)
    ty, th = yt + 22, 15.4
    for m in range(1, 16):
        yy = ty + (m - 0.5) * th
        c.text(x0 - 10, yy + 4, f"slot {m}", 12, T.ink, "end")
        for t in range(16):
            e = st[t][1]["write"]["exp"][m]
            if classify(e, 256) == "one":
                c.ctext(X(t) + cw / 2, yy, "1", 10, T.ink3)
            else:
                rotation_mark(c, T, X(t) + cw / 2, yy, e, 256, h=13, size=9.8, w=24.5)
        assert all(st[t][1]["write"]["exp"][m] == 0 for t in range(16, 32))
    xs, ym = X(16), ty + 7.5 * th
    c.rect(xs + 1, ty, 16 * cw - 2, 15 * th, T.panel, None, 0, 8)
    c.ctext(xs + 8 * cw, ym - 10, "stage 2: every factor is 1", TXT, T.ink, 600)
    c.ctext(xs + 8 * cw, ym + 10, "The multipliers let the words pass.", TXT, T.ink2)
    # snapshots
    ys = ty + 15 * th + 42
    c.line(24, ys - 22, W - 24, ys - 22, T.hair, 1)
    c.text(24, ys + 6, "c", H1, T.ink3, weight=600)
    c.text(44, ys + 6, "The 256 addresses, $a=16a_1+a_0$, while the stages run", H1, T.ink, weight=600)
    cell = 7.4
    pos = [44, 232, 420, 608, 796]
    caps = ["before clock 0", "after 8 clocks", "after 16 clocks", "after 24 clocks", "after 32 clocks"]
    subs = ["inputs", "stage 1 fills columns", "stage 1 is finished", "stage 2 fills rows", "$X[a_1+16a_0]$"]
    for x, t, cap, sub in zip(pos, (0, 8, 16, 24, 32), caps, subs):
        done = st[t][0]
        for a in range(256):
            fill, _ = word_color(T, a, done[a])
            c.rect(x + (a % 16) * cell + 0.35, ys + 24 + (a // 16) * cell + 0.35, cell - 0.7, cell - 0.7, fill, None, 0, 1.2)
        c.ctext(x + 8 * cell, ys + 24 + 16 * cell + 14, cap, TXT, T.ink, 600)
        c.ctext(x + 8 * cell, ys + 24 + 16 * cell + 31, sub, SMALL, T.ink2)
        if t < 32:
            xa = x + 16 * cell + 20
            c.wire([(xa, ys + 24 + 8 * cell), (xa + 30, ys + 24 + 8 * cell)], T.ink, 1.8, head=T.ink, size=7)
    return c

"""Three passes for N = 4096: the memory as a cube of addresses, and the way of one interim result."""
import numpy as np

from models.flowgraph import HEX, hexrev
from models.memory_based import bank_of, run_memory_fft

from .film import Soft
from .parts import H1, SMALL, TXT, W, new
from .theme import mix

N, L = 4096, 16
DIGITS = (2, 10, 7)                      # the example, address 679 = (2A7) in hexadecimal
A = 256 * DIGITS[0] + 16 * DIGITS[1] + DIGITS[2]
UX, UY, UZ = (7.2, 2.75), (0.0, 8.4), (-6.3, 3.4)      # steps for the lowest, the middle and the highest digit


def visits():
    """For each pass: the clock, the sixteen addresses and the banks of the butterfly that works on the example."""
    _, trace, info = run_memory_fft(np.ones(N), 16, "radix16")
    out = [(r["clock"], r["read"]["addr"], r["read"]["bank"]) for r in trace if A in r["read"]["addr"]]
    return out, info["clocks"]


def at(o, a2, a1, a0):
    return (o[0] + a0 * UX[0] + a1 * UY[0] + a2 * UZ[0], o[1] + a0 * UX[1] + a1 * UY[1] + a2 * UZ[1])


def face(c, pts, fill, stroke=None, sw=1.0, opacity=None):
    c.poly(pts, fill, stroke, sw, opacity=opacity)


def block(c, o, a2, a1, a0, color, line, d=(1, 1, 1), opacity=None, sw=0.8):
    """A box of d cells: the three visible faces (front, right side, top)."""
    p = lambda q2, q1, q0: at(o, a2 + q2 * d[0], a1 + q1 * d[1], a0 + q0 * d[2])
    face(c, [p(1, 0, 0), p(1, 0, 1), p(1, 1, 1), p(1, 1, 0)], color, line, sw, opacity)
    face(c, [p(0, 0, 1), p(1, 0, 1), p(1, 1, 1), p(0, 1, 1)], mix(color, "#172033", 0.10), line, sw, opacity)
    face(c, [p(0, 0, 0), p(0, 0, 1), p(1, 0, 1), p(1, 0, 0)], mix(color, "#ffffff", 0.35), line, sw, opacity)


def glass(c, T, o):
    """The whole memory: 16 x 16 x 16 addresses, drawn as an empty box with its back walls."""
    p = lambda a2, a1, a0: at(o, a2, a1, a0)
    line = "#d9e1ee"
    for wall in ([p(0, 0, 0), p(0, 0, L), p(0, L, L), p(0, L, 0)], [p(0, 0, 0), p(L, 0, 0), p(L, L, 0), p(0, L, 0)],
                 [p(0, L, 0), p(0, L, L), p(L, L, L), p(L, L, 0)]):
        face(c, wall, "#ffffff", line, 1)
    for i in range(1, L):
        for q in ((p(0, i, 0), p(0, i, L)), (p(0, 0, i), p(0, L, i)), (p(0, i, 0), p(L, i, 0)), (p(i, 0, 0), p(i, L, 0)),
                  (p(i, L, 0), p(i, L, L)), (p(0, L, i), p(L, L, i))):
            c.line(*q[0], *q[1], "#e6ecf5" if i % 4 == 0 else "#f1f4f9", 0.7)


def frame(c, T, o):
    """Front edges of the box, drawn over the content."""
    p = lambda a2, a1, a0: at(o, a2, a1, a0)
    for q in ((p(L, 0, 0), p(L, 0, L)), (p(L, 0, L), p(L, L, L)), (p(0, 0, L), p(L, 0, L)), (p(L, 0, 0), p(L, L, 0)), (p(L, L, 0), p(L, L, L)),
              (p(0, 0, 0), p(0, 0, L)), (p(0, 0, 0), p(L, 0, 0)), (p(0, 0, L), p(0, L, L)), (p(0, L, L), p(L, L, L))):
        c.line(*q[0], *q[1], "#b7c3d6", 1, opacity=0.75)


def draw(T):
    S = Soft(T)
    seen, clocks = visits()
    c = new(T, 640, "Interim results in three passes, N = 4096",
            "The 4096 addresses as a cube, one axis for each hexadecimal digit. Pass 1 works along the first digit, pass 2 along the second, "
            "pass 3 along the third. The three butterflies that contain address 2A7 are drawn as rods of sixteen cells; each rod meets all "
            "sixteen banks.")
    a2, a1, a0 = DIGITS
    names = ("Pass 1", "Pass 2", "Pass 3")
    free = ("the highest digit runs", "the middle digit runs", "the lowest digit runs")
    form = ("$(\\,m\\;\\text{A}\\;7\\,)_{16}$", "$(\\,2\\;m\\;7\\,)_{16}$", "$(\\,2\\;\\text{A}\\;m\\,)_{16}$")
    for q in range(3):
        x = 28 + q * 310
        o = (x + 122, 104)
        clock, addr, banks = seen[q]
        c.text(x, 34, names[q], H1, T.ink, weight=600)
        c.text(x + 56, 34, f"clock {clock}", H1, T.ink2)
        c.text(x, 56, free[q] + ":", TXT, T.ink2)
        c.text(x + 150, 56, form[q], 14.5, T.ink)
        glass(c, T, o)
        # shadows of the rod on the walls show where it stands
        cells = [(m, a1, a0) if q == 0 else (a2, m, a0) if q == 1 else (a2, a1, m) for m in range(L)]
        lo, d = {0: ((0, a1, a0), (L, 1, 1)), 1: ((a2, 0, a0), (1, L, 1)), 2: ((a2, a1, 0), (1, 1, L))}[q]
        shade = "#dfe7f3"
        p = lambda u2, u1, u0: at(o, u2, u1, u0)
        l2, l1, l0 = lo
        face(c, [p(0, l1, l0), p(0, l1, l0 + d[2]), p(0, l1 + d[1], l0 + d[2]), p(0, l1 + d[1], l0)], shade)
        face(c, [p(l2, l1, 0), p(l2 + d[0], l1, 0), p(l2 + d[0], l1 + d[1], 0), p(l2, l1 + d[1], 0)], shade)
        face(c, [p(l2, L, l0), p(l2 + d[0], L, l0), p(l2 + d[0], L, l0 + d[2]), p(l2, L, l0 + d[2])], shade)
        for m, cell in enumerate(cells):
            block(c, o, *cell, S.full[bank_of(addr[m], 12, 16)], "#ffffff", sw=0.5)
        # the example on top of everything
        block(c, o, *DIGITS, S.full[bank_of(A, 12, 16)], T.ink, sw=1.6)
        frame(c, T, o)
        # axes
        c.ctext(*[u + w for u, w in zip(p(L + 1.2, L + 0.2, L / 2), (-4, 4))], "$a_0$", 14, T.ink if q == 2 else T.ink3)
        c.ctext(*[u + w for u, w in zip(p(L, L / 2, 0), (-14, 0))], "$a_1$", 14, T.ink if q == 1 else T.ink3)
        c.ctext(*[u + w for u, w in zip(p(L / 2, 0, 0), (-14, -8))], "$a_2$", 14, T.ink if q == 0 else T.ink3)
        # addresses and banks
        y = 366
        for m in range(L):
            xx = x + 8 + m * 17.4
            mine = addr[m] == A
            if mine:
                c.rect(xx - 9.3, y - 14.5, 18.6, 45, None, T.ink, 1.6, 5)
            c.ctext(xx, y - 5, "".join(HEX[addr[m] >> i & 15] for i in (8, 4, 0)), 8.6, T.ink, 700 if mine else 400)
            c.circle(xx, y + 18, 7.6, S.full[banks[m]])
            c.ctext(xx, y + 18, str(banks[m]), 9, T.ink, 600)
    c.text(28, 412, "Above the circles: the sixteen addresses of the butterfly in hexadecimal. In the circles: their banks.", SMALL, T.ink2)
    # the life of the word at address 2A7
    x0, w, y = 62, 836 / clocks, 480
    per = clocks // 3
    c.line(28, 428, W - 28, 428, T.hair, 1)
    c.text(28, 453, f"The word at address 2A7 = {A} in the {clocks} clocks of the transform", H1, T.ink, weight=600)
    X = lambda t: x0 + (t + 0.5) * w
    ts = [s[0] for s in seen]
    for q in range(3):
        c.rect(x0 + per * q * w + 1, y, per * w - 2, 26, S.unit, None, 0, 7)
        c.ctext(x0 + (per * q + (30 if q == 0 else 208)) * w, y + 13, names[q].lower(), TXT, S.unit_ink)
    tone = mix(S.busy, "#ffffff", 0.1)
    yl, b = y + 58, bank_of(A, 12, 16)
    parts = [(0, ts[0], f"$x[{A}]$", 1), (ts[0], ts[1], f"first interim result: {ts[1] - ts[0]} clocks", 2),
             (ts[1], ts[2], f"second interim result: rests {ts[2] - ts[1]} clocks", 3), (ts[2], clocks - 0.5, f"result $X[{hexrev(A, 3)}]$", 4)]
    for t0, t1, text, i in parts:
        c.line(X(t0) if t0 else x0, yl, X(t1), yl, mix(S.full[b], "#ffffff", {1: 0.65, 2: 0.3, 3: 0.0, 4: 0.0}[i]) if i < 4 else S.done_line, 9, cap="butt")
        c.ctext((X(t0) if t0 else x0) / 2 + X(t1) / 2, yl + 20 + (17 if i == 2 else 0), text, TXT, T.ink)
    for t in ts:
        c.line(X(t), y - 2, X(t), yl + 5, T.ink, 1.6)
        c.circle(X(t), yl, 10.5, S.full[b], T.ink, 1.8)
        c.ctext(X(t), yl, str(b), 11, T.ink, 600)
        c.rect(X(t) - 16, y + 3.5, 32, 19, tone, None, 0, 6)
        c.ctext(X(t), y + 13, str(t), SMALL + 0.5, "#ffffff", 600)
    c.text(28, 602, "In every pass it is recalled, changed and stored again at the same address, in bank $(2+10+7)\\,\\mathrm{mod}\\,16=3$. Its partners change", TXT, T.ink2)
    c.text(28, 621, "with the pass: their addresses differ in one digit, so their digit sums, and with them the banks, take all sixteen values.", TXT, T.ink2)
    return c

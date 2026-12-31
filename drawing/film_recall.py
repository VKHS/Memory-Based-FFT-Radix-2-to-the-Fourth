"""Film: the interim results between stage 1 and stage 2 of the memory-based processor.

The one butterfly of the machine is drawn twice: on the left as it stores its results in the
clocks 0 to 15, on the right as it recalls them in the clocks 16 to 31.
"""
import numpy as np

from models.memory_based import bank_of, run_memory_fft

from .film import Film, Soft, W
from .parts import hexa
from .svgkit import num
from .theme import mix

N, FOLLOW, PAUSE = 256, 42, 3
LANE, TOP, Q, XS, R = 22, 150, 22, 258, 8.2
Y = [TOP + LANE * m for m in range(16)]
LEFT, WRITE, READ, RIGHT = (52, 86), (126, 204), (644, 722), (762, 796)
END = XS + 15 * Q                        # the last row of the shelf
FULL = 32                                # clocks for a full circle around a word
STORED, WAITED = 846, 908


def life():
    """Interim result -> (clock in which it is stored, clock in which it is recalled), from the simulated processor."""
    _, trace, _ = run_memory_fft(np.ones(N), 16, "radix16")
    store = {a: r["clock"] for r in trace if r["write"]["pass"] == 0 for a in r["write"]["addr"]}
    recall = {a: r["clock"] for r in trace if r["read"]["pass"] == 1 for a in r["read"]["addr"]}
    return {a: (store[a], recall[a]) for a in range(N)}


def cell(a):
    return XS + (a // 16) * Q, Y[bank_of(a, 8, 16)]


def draw(T):
    S = Soft(T)
    times = life()
    f = Film(T, 630, "Interim results: stored and recalled",
             "Film. In the clocks 0 to 15 the butterfly stores sixteen results per clock in sixteen different banks. In the clocks 16 to 31 it "
             "recalls them in another order: the sixteen words of one row. A circle around each word grows while it waits.",
             32 + PAUSE, 1.7, start=32 + PAUSE - 0.5, active=32, still=18.02)
    c = f.c
    c.text(28, 40, "Interim results: stored in one order, recalled in another", 18, T.ink, weight=600)
    c.text(28, 62, "Both blocks are the same butterfly at two times. A word shows its address $k_0,n_0$ in hexadecimal and a circle that grows while it waits.",
           13.5, T.ink2)
    story(f, T, S, times)
    f.counter(932, 47, [str(t) for t in range(32)] + [""], 28, T.ink, period=f.clocks, anchor="end", every=1.0)
    c.text(892, 47, "clock", 13.5, T.ink2, "end")
    machine(f, T, S)
    for a in sorted(range(N), key=lambda a: (a == FOLLOW, a)):
        word(f, T, S, a, *times[a])
    blocks(f, T, S)
    waits(f, T, S, times)
    ruler(f, T, S)
    return f


def story(f, T, S, times):
    c, a = f.c, FOLLOW
    k0, n0 = a // 16, a % 16
    t1, t2 = times[a]
    lines = [(0, t1 + 0.1, "the shelf is empty; every clock brings sixteen results, one for each bank"),
             (t1 + 0.1, t1 + 2.5, f"clock {t1}: butterfly $n_0={n0}$ makes $A[{k0},{n0}]$; it goes to bank $({k0}+{n0})\\,\\mathrm{{mod}}\\,16={bank_of(a, 8, 16)}$, row {k0}"),
             (t1 + 2.5, t2 + 0.05, f"it rests at address 2A $=16\\cdot {k0}+{n0}={a}$ while the others are stored and recalled"),
             (t2 + 0.05, t2 + 2.5, f"clock {t2}: butterfly $k_0={k0}$ recalls it after {t2 - t1} clocks, together with $A[{k0},0]$ to $A[{k0},15]$"),
             (t2 + 2.5, 32, "every other row is recalled in the same way, one per clock"),
             (32, f.clocks, "all 256 interim results were stored once and recalled once")]
    c.circle(38, 87, 8, S.full[k0], T.ink, 2)
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.04, off - 0.04, soft=0.04, own=0)), 'opacity="0"')
        c.text(56, 92, text, 13.5, T.ink)
        f.close()


def machine(f, T, S):
    c = f.c
    c.path("".join(f"M{LEFT[1]} {y}H{XS - 14}M{END + 14} {y}H{RIGHT[0]}" for y in Y), None, S.track, 1.3)
    c.rect(XS - 15, TOP - 15, 15 * Q + 30, 15 * LANE + 30, "#ffffff", "#dbe2ee", 1.3, 12)
    for x0, x1 in (WRITE, READ):
        c.rect(x0, TOP - 13, x1 - x0, 15 * LANE + 26, "#ffffff", "#dbe2ee", 1.2, 9)
        c.ctext((x0 + x1) / 2, TOP - 27, "rotator", 13, T.ink2)
    for r in range(16):
        c.ctext(XS + r * Q, TOP - 27, str(r), 12, T.ink2, 600)
    c.path("".join(f"M{XS + r * Q} {y}h0" for r in range(16) for y in Y), None, S.place_line, 2 * R + 1, cap="round")
    c.path("".join(f"M{XS + r * Q} {y}h0" for r in range(16) for y in Y), None, S.place, 2 * R - 1, cap="round")
    c.text(END + 14, TOP - 23, "row", 13, T.ink2)
    c.ctext(223, TOP - 27, "bank", 13, T.ink2)
    for m, y in enumerate(Y):
        c.ctext(223, y - 6.5, str(m), 11, T.ink3)
        c.ctext((LEFT[1] + WRITE[0]) / 2, y - 6.5, str(m), 11, T.ink3)
        c.ctext((READ[1] + RIGHT[0]) / 2, y - 6.5, str(m), 11, T.ink3)
    c.ctext((LEFT[1] + WRITE[0]) / 2, TOP - 27, "$k_0$", 13, T.ink2)
    c.ctext((READ[1] + RIGHT[0]) / 2, TOP - 27, "$n_0$", 13, T.ink2)
    # wires of the rotators and the addresses of the clock
    for s in range(16):
        for (x0, x1), t, pairs in ((WRITE, s, [(m, (m + s) % 16) for m in range(16)]), (READ, 16 + s, [((m + s) % 16, m) for m in range(16)])):
            f.open(f.cls(f.show(t + 0.04, t + 0.96, soft=0.04, own=0)), 'opacity="0"')
            c.path("".join(f"M{x0} {Y[i]}L{x1} {Y[j]}" for i, j in pairs), None, "#b9c5d9", 1.5, cap="round")
            f.close()
        for t, text in ((s, f"stores the sixteen results with $n_0={s}$ at the addresses 0{s:X}, 1{s:X}, 2{s:X}, … F{s:X}"),
                        (16 + s, f"recalls row {s}, the addresses {s:X}0 to {s:X}F")):
            f.open(f.cls(f.show(t + 0.03, t + 0.97, soft=0.03, own=0)), 'opacity="0"')
            c.ctext(XS + 7.5 * Q, Y[15] + 34, text, 13.5, T.ink)
            f.close()
    frames(f, T)


def frames(f, T):
    """The sixteen addresses of a clock: a diagonal while the results are stored, one row while they are recalled."""
    c = f.c
    tint = mix(T.gen, "#ffffff", 0.90)
    c.extra_defs.append(f'<clipPath id="shelf"><rect x="{XS - 12}" y="{TOP - 12}" width="{15 * Q + 24}" height="{15 * LANE + 24}"/></clipPath>')
    c.open('clip-path="url(#shelf)"')
    f.open(f.cls(f.show(0.06, 15.98, soft=0.03, own=0)), 'opacity="0"')
    f.open(f.cls(f.move([(s, 0, s * LANE) for s in range(16)], own=0, tol=0, timing="step-end")))
    c.path("".join(f"M{XS + k * Q - 11} {Y[0] + (k - s) * LANE - 11}h22v22h-22z" for k in range(16) for s in (0, 16)), tint, T.gen, 1.4)
    f.close()
    f.close()
    f.open(f.cls(f.show(16.02, 31.6, soft=0.04, own=0)), 'opacity="0"')
    f.open(f.cls(f.move([(0, 0, 0)] + [(16 + k, k * Q, 0) for k in range(16)], own=0, tol=0, timing="step-end")))
    c.rect(XS - 11, TOP - 11, 22, 15 * LANE + 22, tint, T.gen, 1.6, 7)
    f.close()
    f.close()
    c.close()


def word(f, T, S, a, t1, t2):
    """From the left block into the shelf, a rest, and out to the right block."""
    c = f.c
    k0, n0 = a // 16, a % 16
    x, y = cell(a)
    way = [(0, LEFT[1] - 14, Y[k0], 0, "step-end"), (t1 + 0.12, LEFT[1] - 14, Y[k0], 1, "linear"), (t1 + 0.32, WRITE[0], Y[k0], None, "linear"),
           (t1 + 0.56, WRITE[1], y, None, "ease-out"), (t1 + 0.92, x, y, None, "linear"), (t2 + 0.08, x, y, None, "ease-in"),
           (t2 + 0.36, READ[0], y, None, "linear"), (t2 + 0.60, READ[1], Y[n0], None, "linear"), (t2 + 0.78, RIGHT[0] + 14, Y[n0], 1, "step-end"),
           (t2 + 0.80, RIGHT[0] + 14, Y[n0], 0, "linear")]
    c.open(f'class="{f.cls(f.trip(way, own=0, base="linear"))}" transform="translate({num(x)} {num(y)})" opacity="0"')
    if a == FOLLOW:
        c.circle(0, 0, R + 4.4, "#ffffff", T.ink, 2)
    f.symbol(("word", k0), lambda: c.circle(0, 0, R, S.full[k0]))
    f.number(hexa(a), 9)
    r = R + 1.8
    length = 6.2832 * r
    grow = [(0, length)] + [(t1 + q, length * (1 - q / FULL)) for q in range(1, t2 - t1 + 1)]
    c.path(f"M0 {num(-r)}A{num(r)} {num(r)} 0 1 1 0 {num(r)}A{num(r)} {num(r)} 0 1 1 0 {num(-r)}", None, S.busy, 1.8,
           extra=f' class="{f.cls(f.track(grow, lambda v: f"stroke-dashoffset:{num(v)}px", own=0, tol=0, timing="step-end"))}" '
                 f'stroke-dasharray="{num(length)} {num(length)}" stroke-dashoffset="{num(length)}"')
    c.close()


def blocks(f, T, S):
    c = f.c
    for (x0, x1), name, first, (a, b) in ((LEFT, "stage 1 stores", 0, (0.04, 0.24)), (RIGHT, "stage 2 recalls", 16, (0.70, 0.94))):
        y, h, xm, ym = TOP - 15, 15 * LANE + 30, (x0 + x1) / 2 + 4.5, TOP + 7.5 * LANE
        c.rect(x0, y, x1 - x0, h, S.unit, "#cfd8e6", 1.2, 9)
        c.text(xm, ym, name, 14, S.unit_ink, "middle", 600, rotate=-90)
        pts = [(0, 0)]
        for t in range(first, first + 16):
            pts += [(max(0.001, t + a - 0.04), 0), (t + a + 0.03, 1), (t + b - 0.03, 1), (t + b + 0.05, 0)]
        f.open(f.cls(f.fade(pts, own=0)), 'opacity="0"')
        c.rect(x0, y, x1 - x0, h, S.busy, None, 0, 9)
        c.text(xm, ym, name, 14, S.busy_ink, "middle", 600, rotate=-90)
        f.close()


def waits(f, T, S, times):
    """Next to the right block: when each word was stored and how long it waited. The column of numbers moves on by one lane per clock."""
    c = f.c
    for x, a, b in ((STORED, "stored in", "clock"), (WAITED, "waited", "clocks")):
        c.ctext(x, TOP - 36, a, 13, T.ink2)
        c.ctext(x, TOP - 21, b, 13, T.ink2)
    f.open(f.cls(f.show(16.3, 32.02, soft=0.06, own=0)), 'opacity="0"')
    for n0 in range(16):
        c.ctext(STORED, Y[n0], str(times[n0][0]), 13, T.ink, 500)
    c.extra_defs.append(f'<clipPath id="wait"><rect x="{WAITED - 20}" y="{TOP - LANE / 2}" width="40" height="{16 * LANE}"/></clipPath>')
    c.open('clip-path="url(#wait)"')
    f.open(f.cls(f.move([(0, 0, 0)] + [(16.3 + k, 0, k * LANE) for k in range(16)], own=0, tol=0, timing="step-end")))
    for wait in range(1, 32):            # 16 + k0 - n0 stands on lane n0
        c.ctext(WAITED, Y[0] + (16 - wait) * LANE, str(wait), 13, T.ink, 600)
    f.close()
    c.close()
    f.close()
    k0, n0 = FOLLOW // 16, FOLLOW % 16
    f.open(f.cls(f.show(16.3 + k0, 17.3 + k0, soft=0.04, own=0)), 'opacity="0"')
    c.rect(STORED - 20, Y[n0] - 10.5, WAITED - STORED + 40, 21, None, T.ink, 2, 8)
    f.close()


def ruler(f, T, S):
    c = f.c
    x0, y, w = 52, 566, 26
    c.line(28, y - 20, W - 28, y - 20, T.hair, 1)
    for t in range(32):
        b, late = t % 16, t > 15
        x = x0 + t * w + (22 if late else 0)
        c.rect(x + 1, y, w - 2, 23, S.full[b] if late else S.pale[b], None if late else S.line[b], 1, 6)
        c.ctext(x + w / 2, y + 11.5, str(t), 12, T.ink, 600)
    pts = [(t, x0 + t * w + (22 if t > 15 else 0), 0) for t in range(32)]
    f.open(f.cls(f.show(0, 31.96, soft=0.03, own=0)), 'opacity="0"')
    f.open(f.cls(f.move(pts, own=0, tol=0, timing="step-end")))
    c.rect(-0.5, y - 2, w + 1, 27, None, T.ink, 2, 7.5)
    f.close()
    f.close()
    c.ctext(x0 + 8 * w, y + 41, "stored: sixteen colours per clock, one for each $k_0$", 13, T.ink2)
    c.ctext(x0 + 24 * w + 22, y + 41, "recalled: one colour per clock", 13, T.ink2)

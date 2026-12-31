"""Films of the memory-based processors: the closed radix-16 butterfly and the open radix-2^4 butterfly.

The words rest in sixteen banks. In every clock sixteen of them leave, pass the read rotator, the
butterfly, the multipliers and the write rotator, and return to their addresses. Addresses,
slots and exponents come from the trace of models.memory_based.
"""
import cmath

from models.flowgraph import INSIDE, bitrev, classify, hexrev
from models.memory_based import bank_of, run_memory_fft
from models.values import signal

from .film import Film, Soft, W
from .parts import hexa
from .svgkit import num
from .theme import mix

N, FOLLOW = 256, 42
WAIT = 3                                 # clocks between two transforms
LANE, TOP, CELL, R = 20, 150, 17, 7.7
Y = [TOP + LANE * m for m in range(16)]
XM = 78                                  # left edge of the memory


class Plan:
    """Where everything stands, and at which part of a clock a word gets there."""

    def __init__(self, open_element):
        self.open = open_element
        if open_element:
            self.read, self.write, self.times, self.end = (360, 404), (634, 678), 610, 692
            self.levels = (446, 490, 534, 578)
            self.stops = [(0.05, "cell", "ease-in"), (0.19, "port", "linear"), (0.32, "slot", "linear"), (0.37, 446, "linear"), (0.44, 446, "linear"),
                          (0.48, 490, "linear"), (0.54, 490, "linear"), (0.58, 534, "linear"), (0.64, 534, "linear"), (0.68, 578, "linear"), (0.74, 578, "linear"),
                          (0.79, "wr", "linear"), (0.90, "bank", "linear"), (0.93, "end", "linear")]
            self.turn = 0.71
            self.busy = ((0.365, 0.45), (0.475, 0.55), (0.575, 0.65), (0.675, 0.75))
        else:
            self.read, self.write, self.times, self.end = (366, 430), (578, 642), 546, 658
            self.levels = ()
            self.stops = [(0.05, "cell", "ease-in"), (0.23, "port", "linear"), (0.40, "slot", "linear"), (0.68, "wr", "linear"), (0.85, "bank", "linear"),
                          (0.90, "end", "linear")]
            self.turn = 0.52
            self.busy = ((0.44, 0.60),)
        self.block = (460, 512)
        self.dials = (715, 14) if open_element else (690, 15.6)


def film(T, element):
    is_open = element != "radix16"
    P, S = Plan(is_open), Soft(T)
    X, trace, info = run_memory_fft(signal(), 16, element)
    clocks = len(trace)
    f = Film(T, 632, "The memory-based processor, clock by clock",
             "Film. 256 words rest in sixteen memory banks. In every clock sixteen words leave sixteen different banks, pass a rotator, the "
             "butterfly, the multipliers and a second rotator, and return to the same sixteen places with new values.",
             clocks + WAIT, 2.5 if is_open else 2.2, start=clocks + WAIT - 0.6, active=clocks, still=10.36)
    c = f.c
    digit = (lambda b: bitrev(b, 4)) if is_open else (lambda b: b)
    order = (lambda a: bitrev(a, 8)) if is_open else (lambda a: hexrev(a, 2))
    c.text(28, 40, "Memory-based radix 2⁴, clock by clock" if is_open else "Memory-based radix 16, clock by clock", 18, T.ink, weight=600)
    c.text(28, 62, "The same machine with an open butterfly: the words meet in pairs, four times in every clock." if is_open else
           "The words rest at their addresses. In every clock sixteen of them go through the butterfly and come back.", 13.5, T.ink2)
    story(f, T, S, clocks, digit, order)
    f.counter(932, 47, [str(t) for t in range(clocks)] + [""], 28, T.ink, period=f.clocks, anchor="end", every=1.0)
    c.text(892, 47, "clock", 13.5, T.ink2, "end")
    for t, row in enumerate(trace):
        rd = row["read"]
        lab = f"stage 1, butterfly $n_0={rd['group']}$" if rd["pass"] == 0 else f"stage 2, butterfly $k_0={digit(rd['group'])}$"
        f.open(f.cls(f.show(t + 0.02, t + 0.98, soft=0.05, own=0)), 'opacity="0"')
        c.text(932, 74, lab, 13.5, T.ink2, "end")
        f.close()
    bus(f, T, S, P, clocks)
    rotators(f, T, S, P)
    # memory
    c.ctext(XM + 8 * CELL, TOP - 28, "sixteen banks, sixteen words each", 13, T.ink2)
    c.path("".join(f"M{XM + 16 * CELL - 2} {y}H{P.read[0] + 2}" for y in Y), None, S.track, 1.3)
    d = "".join(f"M{XM + (r + 0.5) * CELL} {y}h0" for y in Y for r in range(16))
    c.path(d, None, S.place_line, 2 * R + 1, cap="round")
    c.path(d, None, S.place, 2 * R - 1, cap="round")
    for j, y in enumerate(Y):
        c.ctext(XM - 13, y, str(j), 11, T.ink2, 600)
    if is_open:
        element_open(f, T, S, P, clocks)
    multipliers(f, T, P, trace)
    under(f, T, P, trace)
    for a in sorted(range(N), key=lambda q: (q == FOLLOW, q)):
        word(f, T, S, P, a, trace, digit)
    if not is_open:
        element_closed(f, T, S, P, clocks)
    dials(f, T, S, P.dials, info["images"], digit, [[b + 1 for b in range(16)], [b + 17 for b in range(16)]])
    ruler(f, T, S, trace, digit)
    return f


def cell(a):
    return XM + (a // 16 + 0.5) * CELL, Y[bank_of(a, 8, 16)]


def visit(P, a, m):
    """Stops (part of the clock, x, y, opacity, timing) of one way through the butterfly in slot m."""
    x0, y0 = cell(a)
    ys = Y[m]
    spot = {"cell": (x0, y0), "port": (P.read[0], y0), "slot": (P.read[1], ys), "wr": (P.write[0], ys), "bank": (P.write[1], y0), "end": (P.end, y0)}
    out = [(u, *(spot[s] if s in spot else (s, ys)), None, how) for u, s, how in P.stops]
    end = P.stops[-1][0]
    out[-2] = (*out[-2][:3], 1, "linear")
    out[-1] = (*out[-1][:3], 0, "step-end")
    return [(u, x, y, 1 if i == 0 else o, how) for i, (u, x, y, o, how) in enumerate(out)] + [(end + 0.005, x0, y0, 0, "linear"), (0.995, x0, y0, 1, "linear")]


def word(f, T, S, P, a, trace, digit):
    c = f.c
    visits = [(t, row["read"]["slots"][row["read"]["addr"].index(a)]) for t, row in enumerate(trace) if a in row["read"]["addr"]]
    x0, y0 = cell(a)
    way = [(0, x0, y0, 1, "linear")]
    for t, m in visits:
        way += [(t + u, x, y, o, how) for u, x, y, o, how in visit(P, a, m)]
    n0, k0 = a % 16, digit(a // 16)
    load = f.clocks - 1.0
    shades = [(0, S.pale[n0]), (visits[0][0] + P.turn, S.full[k0]), (visits[1][0] + P.turn, S.done), (load, S.pale[n0])]
    c.open(f'class="{f.cls(f.trip(way + [(f.clocks, x0, y0, 1, "linear")], own=0, base="linear"))}" transform="translate({num(x0)} {num(y0)})"')
    if a == FOLLOW:
        c.circle(0, 0, R + 3.2, "#ffffff", T.ink, 2)
    c.add(f'<circle r="{R}" class="{f.cls(f.paint(shades, timing="step-end", own=0))}" fill="{S.pale[n0]}" stroke="{T.bf}" stroke-opacity=".2" stroke-width=".8"/>')
    f.number(hexa(a), 8.7)
    c.close()


def story(f, T, S, clocks, digit, order):
    c, a = f.c, FOLLOW
    n0, b = a % 16, a // 16
    k0, e = digit(b), digit(b) * n0
    lines = [(0, n0 + 0.1, f"$x[{a}]$ rests at address {hexa(a)}, that is, in bank {bank_of(a, 8, 16)}"),
             (n0 + 0.1, n0 + 1.5, f"clock {n0}: it goes through the butterfly with $x[{n0}],\\,x[{n0 + 16}],\\,x[{n0 + 48}],\\,\\dots,\\,x[{n0 + 240}]$"),
             (n0 + 1.5, 16 + b + 0.1, f"back at address {hexa(a)} it is $A[{k0},{n0}]$, times $W_{{256}}^{{{e}}}$; it rests again"),
             (16 + b + 0.1, 16 + b + 1.5, f"clock {16 + b}: now its partners are the addresses {hexa(16 * b)} to {hexa(16 * b + 15)}"),
             (16 + b + 1.5, f.clocks - 1.0, f"address {hexa(a)} holds the result $X[{order(a)}]$"),
             (f.clocks - 1.0, f.clocks, "the next 256 samples are loaded")]
    c.circle(38, 87, 8, S.pale[n0], T.ink, 2)
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.03, off - 0.03, soft=0.03, own=0)), 'opacity="0"')
        c.text(56, 92, text, 13.5, T.ink)
        f.close()


def bus(f, T, S, P, clocks):
    """The way back: from the write rotator around the machine to the banks."""
    c = f.c
    xl, xr, yb = 32, P.end + 2, Y[15] + 42
    c.path("".join(f"M{P.write[1] - 2} {y}H{xr}M{xl} {y}H{XM - 24}M{P.read[1] - 2} {y}H{P.write[0] + 2}" for y in Y), None, S.track, 1.3)
    d = f"M{xr} {Y[0]}V{yb - 14}Q{xr} {yb} {xr - 14} {yb}H{xl + 14}Q{xl} {yb} {xl} {yb - 14}V{Y[0]}"
    c.path(d, None, S.track, 3.4, cap="round", join="round")
    length, dash = 2 * (yb - Y[0]) + xr - xl, 170
    t0 = P.stops[-1][0] - 0.03
    pts = [(t0, dash), (min(0.999, t0 + 0.10), -length)]
    run = f.track(pts, lambda v: f"stroke-dashoffset:{num(v)}px", period=1.0, own=0, tol=0)
    keep = f.fade([(0, 0), (t0 - 0.01, 0), (t0, 1), (0.998, 1), (1.0, 0)], period=1.0, own=0)
    c.open(f'class="{f.cls(f.fade([(0, 1), (clocks, 1), (clocks + 0.02, 0), (f.clocks - 0.01, 0)], own=0))}"')
    c.path(d, None, S.busy, 3.4, cap="round", join="round", extra=f' class="{f.cls(run, keep)}" stroke-dasharray="{dash} {num(length + dash)}" opacity="0"')
    c.close()
    c.ctext((xl + xr) / 2, yb + 16, "write-back: every result returns to the address it came from", 12.5, T.ink2)


def rotators(f, T, S, P):
    c = f.c
    for (x0, x1), name in ((P.read, "read rotator"), (P.write, "write rotator")):
        c.rect(x0, Y[0] - 13, x1 - x0, 15 * LANE + 26, "#ffffff", "#dbe2ee", 1.2, 9)
        for i, part in enumerate(name.split()):
            c.ctext((x0 + x1) / 2, TOP - 38 + 15 * i, part, 13, T.ink2)
    for s in range(16):                  # clocks s and 16 + s turn by s
        pts = [(0, 0)]
        for t in (s, 16 + s):
            pts += [(max(0.001, t + 0.0), 0), (t + 0.08, 1), (t + 0.93, 1), (t + 0.99, 0)]
        f.open(f.cls(f.fade(pts, own=0)), 'opacity="0"')
        c.path("".join(f"M{x0} {Y[i]}L{x1} {Y[j]}" for (x0, x1), pairs in ((P.read, [((m + s) % 16, m) for m in range(16)]), (P.write, [(m, (m + s) % 16) for m in range(16)]))
                       for i, j in pairs), None, "#b9c5d9", 1.5, cap="round")
        f.close()


def flash(f, clocks, a, b):
    """Frames of a part that works from a to b in every clock of the transform."""
    pts = [(0, 0)]
    for t in range(clocks):
        pts += [(t + a - 0.03, 0), (t + a + 0.03, 1), (t + b - 0.03, 1), (t + b + 0.05, 0)]
    return f.cls(f.fade(pts, own=0))


def element_closed(f, T, S, P, clocks):
    c = f.c
    x0, x1 = P.block
    y, h = Y[0] - 15, 15 * LANE + 30
    for fill, line, ink in ((S.unit, "#cfd8e6", S.unit_ink), (S.busy, None, S.busy_ink)):
        if fill == S.busy:
            f.open(flash(f, clocks, *P.busy[0]), 'opacity="0"')
        c.rect(x0, y, x1 - x0, h, fill, line, 1.2, 10)
        c.text((x0 + x1) / 2 + 4.5, Y[0] + 7.5 * LANE, "radix-16 butterfly", 14, ink, "middle", 600, rotate=-90)
    f.close()


def element_open(f, T, S, P, clocks):
    """Four levels of radix-2 butterflies with -j and powers of W16 between them."""
    c = f.c
    c.rect(P.levels[0] - 32, Y[0] - 13, P.levels[3] - P.levels[0] + 44, 15 * LANE + 26, "#ffffff", "#dbe2ee", 1.2, 9)
    c.path("".join(f"M{P.levels[0] - 32} {y}H{P.levels[3] + 12}" for y in Y), None, S.track, 1.3)
    for level, x in enumerate(P.levels):
        d = 8 >> level
        c.ctext(x - 6, TOP - 28, ("I", "II", "III", "IV")[level], 13, T.ink, 600)
        # a pair is joined by a bow on the left of its two words
        reach = (22, 17, 11, 6)[level]
        bows = "".join(f"M{x - 7} {Y[m]}C{x - 7 - reach} {Y[m]} {x - 7 - reach} {Y[m + d]} {x - 7} {Y[m + d]}" for m in range(16) if not m & d)
        c.path(bows, None, S.track, 1.5, cap="round")
        f.open(flash(f, clocks, *P.busy[level]), 'opacity="0"')
        c.path(bows, None, S.busy, 2.6, cap="round")
        f.close()
        if level < 3:
            for m in range(16):
                e = int(INSIDE[level][m])
                if e:
                    lab = {4: "$-j$", 1: "$W_{16}$"}.get(e, f"$W_{{16}}^{e}$")
                    c.rect(x + 8.5, Y[m] - 7, 21, 14, T.bg if e == 4 else mix(T.fix, "#ffffff", 0.2), T.mj if e == 4 else None, 1.1, 6)
                    c.ctext(x + 19, Y[m], lab, 9, T.ink, 600)


def multipliers(f, T, P, trace):
    c = f.c
    x = P.times
    c.ctext(x + 2, TOP - 28, "$\\times W_{256}^{e}$", 13, T.gen_d)

    def pill(e):
        kind = classify(e, N)
        if kind == "one":
            return None
        fill, ink, line = {"general": (mix(T.gen, "#ffffff", 0.12), "#ffffff", None), "fixed": (mix(T.fix, "#ffffff", 0.15), T.ink, None),
                           "mj": (T.bg, T.ink, T.mj)}[kind]
        return lambda: f.symbol(("pill", e), lambda: (c.rect(-12.5, -7.4, 25, 14.8, fill, line, 1.2, 7.4), c.ctext(0, 0, "$-j$" if kind == "mj" else str(e), 10, ink, 600)))
    for m in range(1, 16):
        c.circle(x, Y[m], 6.6, T.bg, mix(T.gen, "#ffffff", 0.45), 1.3)
        c.path(f"M{x - 2.4:g} {Y[m] - 2.4:g}l4.8 4.8M{x - 2.4:g} {Y[m] + 2.4:g}l4.8 -4.8", None, mix(T.gen, "#ffffff", 0.35), 1.3, cap="round")
        f.strip(x, Y[m], 27, 16.5, [pill(trace[t]["write"]["exp"][m]) for t in range(16)] + [None] * 4, period=f.clocks)


def under(f, T, P, trace):
    """What the address generator says in this clock, below each part."""
    c = f.c
    y = Y[15] + 28
    for t, row in enumerate(trace):
        b, stage = row["read"]["group"], row["read"]["pass"]
        f.open(f.cls(f.show(t + 0.04, t + 0.96, soft=0.04, own=0)), 'opacity="0"')
        c.ctext(XM + 8 * CELL, y, f"addresses 0{b:X}, 1{b:X}, 2{b:X}, … F{b:X}" if stage == 0 else f"addresses {b:X}0, {b:X}1, {b:X}2, … {b:X}F", 13, T.ink, 600)
        c.ctext(sum(P.read) / 2, y, f"turn by {b}", 12.5, T.ink, 600)
        c.ctext(sum(P.write) / 2, y, f"turn by {b}", 12.5, T.ink, 600)
        c.ctext(P.times - (26 if P.open else 6), y, (f"$e={b}\\,k_0$" if b else "$e=0$") if stage == 0 else "$e=0$", 13, T.gen_d, 600)
        f.close()


def dials(f, T, S, place_, images, digit, when, title="the values, for two tones"):
    """The values of the 256 words: a hand shows size and angle of the complex number.

    Columns change one after the other in stage 1, rows in stage 2, so every state is drawn in sixteen groups.
    when[stage][group] is the clock at whose start the new values stand in the memory.
    """
    c = f.c
    x0, q = place_
    y0, r = 146, q / 2 - 0.7
    c.text(x0 - r, TOP - 24, title, 13, T.ink2)
    load = f.clocks - 1.0

    def place(a):
        return x0 + (a % 16) * q, y0 + (a // 16) * q

    def group(words, fill, image):
        peak = abs(image).max()
        by_color, hands = {}, ""
        for a in words:
            x, y = place(a)
            by_color.setdefault(fill(a), []).append(f"M{num(x)} {num(y)}h0")
            v = complex(image[a])
            z = max(0.12, abs(v) / peak) * (r - 0.8)
            hands += f"M{num(x)} {num(y)}l{z * cmath.cos(cmath.phase(v)).real:.1f} {-z * cmath.sin(cmath.phase(v)).real:.1f}"
        for color, dots in by_color.items():
            c.path("".join(dots), None, color, 2 * r, cap="round")
        c.path(hands, None, T.ink, 1.5, cap="round")
    for n0 in range(16):
        group([16 * r_ + n0 for r_ in range(16)], lambda a: S.pale[a % 16], images[0])
    for n0 in range(16):
        t = when[0][n0]
        f.open(f.cls(f.fade([(t - 0.08, 0), (t, 1), (load - 0.2, 1), (load + 0.2, 0)], own=0)), 'opacity="0"')
        group([16 * r_ + n0 for r_ in range(16)], lambda a: mix(S.full[digit(a // 16)], "#ffffff", 0.35), images[1])
        f.close()
    for b in range(16):
        t = when[1][b]
        f.open(f.cls(f.fade([(t - 0.08, 0), (t, 1), (load - 0.2, 1), (load + 0.2, 0)], own=0)), 'opacity="0"')
        group([16 * b + n for n in range(16)], lambda a: S.done, images[2])
        f.close()
    yy = y0 + 16 * q + 8
    first, last = when[0][15], when[1][15]
    texts = [(0, first - 0.04, "at first every word", "holds a mix of both"), (first - 0.04, last - 0.04, "after stage 1: two", "rows, $k_0=6$ and $11$"),
             (last - 0.04, load, "after stage 2: two", "words, $X[27]$ and $X[70]$")]
    for on, off, l1, l2 in texts:
        f.open(f.cls(f.show(on + 0.04, off - 0.04, soft=0.04, own=0)), 'opacity="0"')
        c.text(x0 - r, yy + 4, l1, 13, T.ink)
        c.text(x0 - r, yy + 22, l2, 13, T.ink)
        f.close()


def ruler(f, T, S, trace, digit):
    """The clocks, coloured like the butterflies that run in them."""
    c = f.c
    x0, y, w = 52, 566, 26
    c.line(28, y - 20, W - 28, y - 20, T.hair, 1)
    pts = []
    for t, row in enumerate(trace):
        b, stage = row["read"]["group"], row["read"]["pass"]
        x = x0 + t * w + (22 if stage else 0)
        pts.append((t, x, 0))
        c.rect(x + 1, y, w - 2, 23, S.pale[b] if stage == 0 else S.full[digit(b)], S.line[b] if stage == 0 else None, 1, 6)
        c.ctext(x + w / 2, y + 11.5, str(t), 12, T.ink, 600)
    f.open(f.cls(f.show(0, len(trace) - 0.04, soft=0.03, own=0)), 'opacity="0"')
    f.open(f.cls(f.move(pts, own=0, tol=0, timing="step-end")))
    c.rect(-0.5, y - 2, w + 1, 27, None, T.ink, 2, 7.5)
    f.close()
    f.close()
    c.ctext(x0 + 8 * w, y + 41, "stage 1: one column of the values after the other", 13, T.ink2)
    c.ctext(x0 + 24 * w + 22, y + 41, "stage 2: one row after the other", 13, T.ink2)


def draw_r16(T):
    return film(T, "radix16")


def draw_r2(T):
    return film(T, "radix2^4")

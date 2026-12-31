"""Film of the R16MDC pipeline: sixteen lanes, sixteen words per clock, one transform in a running stream.

A word that enters at clock n0 and leaves butterfly 1 on lane k0 waits k0 clocks, changes to
lane n0 in the switch, waits 15 - n0 clocks and reaches butterfly 2 at clock k0 + 15.
"""
from models.flowgraph import classify
from models.pipelines import rotation_r16

from .film import Film, Soft, W
from .parts import hexa
from .svgkit import num
from .theme import mix

N, FOLLOW = 256, 42
PERIOD, EARLY = 36, 3                    # one transform with its pause; the film starts 3 clocks before the coloured one
LANE, TOP, R = 21, 152, 8.2
Y = [TOP + LANE * m for m in range(16)]
STEP = 17
QUEUE = [80 - 17 * j for j in range(4)]
BF1, BF2 = (96, 126), (814, 844)
TIMES = 146
PRE = [None] + [153 + STEP * r for r in range(1, 16)]              # PRE[r], r = 1..15 clocks after butterfly 1
SWITCH = (425, 541)
POST = [None] + [558 + STEP * (15 - d) for d in range(1, 16)]      # POST[d], d clocks before butterfly 2
OUT = [None] + [860 + 17 * j for j in range(4)]


def places(k0, n0):
    """Place of the word at the start of every clock, counted from its entry: (x, lane)."""
    seq = [(QUEUE[0], k0)]
    seq += [(PRE[r], k0) for r in range(1, k0 + 1)]
    seq += [(POST[d], n0) for d in range(15 - n0, 0, -1)]
    return seq + [(x, n0) for x in OUT[1:]]


def stops(k0, n0):
    """The way of a word: one stop per clock, and more in the clocks with a butterfly or the switch."""
    out = [(-3 + q, QUEUE[3 - q], Y[k0], (0, 1, None)[q], "ease-in-out") for q in range(3)]
    seq = places(k0, n0)
    for t, ((x0, l0), (x1, l1)) in enumerate(zip(seq, seq[1:])):
        first, turn, last = t == 0, t == k0, x1 == OUT[1]
        if not (first or turn or last):
            out.append((t, x0, Y[l0], None, "ease-in-out"))
            continue
        marks = [(0, x0, l0)]
        if first:
            marks += [(0.13, BF1[0], l0), (0.29, BF1[1], l0)]
        if turn:                         # all wires cross in one point: the lanes pass it one after another
            marks += [(0.36 + 0.011 * k0, SWITCH[0], l0), (0.56 + 0.011 * k0, SWITCH[1], l1)]
        if last:
            marks += [(0.80, BF2[0], l1), (0.92, BF2[1], l1)]
        out += [(t + u, x, Y[lane], None, "ease-in" if i == 0 else "ease-out" if i == len(marks) - 1 else "linear") for i, (u, x, lane) in enumerate(marks)]
    end = len(seq) - 1
    return out + [(end - 0.25, seq[-1][0], Y[n0], 1, "linear"), (end, seq[-1][0], Y[n0], 0, "linear")], end


def draw(T):
    S = Soft(T)
    f = Film(T, 628, "R16MDC, clock by clock",
             "Film. Sixteen lanes carry sixteen words per clock through two radix-16 butterflies. Between them the words of one butterfly wait "
             "on different lanes, change lanes in a rotating switch and gather in one column for the second butterfly.",
             PERIOD, 1.35, start=PERIOD - EARLY - 0.4, early=EARLY, still=12)
    c = f.c
    c.text(28, 40, "R16MDC, clock by clock", 18, T.ink, weight=600)
    c.text(28, 62, "Sixteen words enter in every clock. The columns dissolve before the switch and gather anew behind it.", 13.5, T.ink2)
    story(f, T, S)
    f.counter(932, 47, [str(t) if t < PERIOD - EARLY else f"−{PERIOD - t}" for t in range(PERIOD)], 28, T.ink, anchor="end")
    c.text(884, 47, "clock", 13.5, T.ink2, "end")
    for t in range(16):
        f.open(f.cls(f.show(t + 0.02, t + 0.98, soft=0.05, own=0)), 'opacity="0"')
        c.text(932, 74, f"column $n_0={t}$ enters", 13.5, T.ink2, "end")
        f.close()
    machine(f, T, S)
    for a in [q for q in range(N) if q != FOLLOW] + [FOLLOW]:
        word(f, T, S, a)
    blocks(f, T, S)
    ruler(f, T, S)
    return f


def story(f, T, S):
    c, a = f.c, FOLLOW
    k0, n0 = a // 16, a % 16
    lines = [(-EARLY, 0, "the coloured words are one transform; the hollow ones belong to the transforms before and after it"),
             (0, n0, f"word 2A is the sample $x[{a}]$; it waits in lane {k0} for its turn"),
             (n0, n0 + 2, f"clock {n0}: butterfly 1 turns it into $A[{k0},{n0}]$, times $W_{{256}}^{{{k0 * n0}}}$"),
             (n0 + 2, n0 + 4, f"after {k0} clocks in lane {k0} the switch puts it on lane $n_0={n0}$"),
             (n0 + 4, k0 + 15, "its column of sixteen words fills up"),
             (k0 + 15, k0 + 17, f"clock {k0 + 15}: butterfly 2 turns the whole column $k_0={k0}$ into results"),
             (k0 + 17, 30, f"word 2A has left as $X[{k0 + 16 * n0}]$; the other columns follow, one per clock"),
             (30, PERIOD - EARLY, "all 256 results have left, 30 clocks after the first samples came in")]
    c.circle(38, 87, 8, S.pale[n0], T.ink, 2)
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.06, off - 0.06, soft=0.06, own=0)), 'opacity="0"')
        c.text(56, 92, text, 13.5, T.ink)
        f.close()


def machine(f, T, S):
    c = f.c
    top = TOP - 26
    c.ctext(62, top, "next in", 13, T.ink2)
    c.ctext(TIMES + 2, top, "$\\times W_{256}^{e}$", 13, T.gen_d)
    c.ctext((PRE[1] + PRE[15]) / 2 + 14, top, "lane $k_0$ waits $k_0$ clocks", 13, T.ink2)
    c.ctext(sum(SWITCH) / 2, top, "switch", 13, T.ink2)
    c.ctext((POST[15] + POST[1]) / 2, top, "lane $n_0$ waits $15-n_0$ clocks", 13, T.ink2)
    c.ctext(880, top, "results", 13, T.ink2)
    for y in Y:
        c.line(24, y, SWITCH[0], y, S.track, 1.3)
        c.line(SWITCH[1], y, 930, y, S.track, 1.3)
    # in a running stream every register always holds a word
    dots = [(PRE[r], Y[m]) for m in range(16) for r in range(1, m + 1)] + [(POST[d], Y[m]) for m in range(16) for d in range(1, 16 - m)]
    dots += [(x, y) for y in Y for x in QUEUE[:3] + OUT[1:4]]
    d = "".join(f"M{num(x)} {num(y)}h0" for x, y in dots)
    c.path(d, None, "#b9c4d6", 2 * R - 0.6, cap="round")
    c.path(d, None, "#f3f6fa", 2 * R - 2.8, cap="round")
    c.rect(SWITCH[0], Y[0] - 14, SWITCH[1] - SWITCH[0], 15 * LANE + 28, "#ffffff", "#dbe2ee", 1.2, 9)
    for r in range(16):
        f.open(f.cls(f.show(r + 0.04, r + 0.97, period=16, soft=0.04, own=0)), 'opacity="0"')
        for k0 in range(16):
            c.line(SWITCH[0], Y[k0], SWITCH[1], Y[(r - k0) % 16], mix(T.data[k0], "#ffffff", 0.45), 1.7, cap="round")
        f.close()
    for lane in range(1, 16):
        def pill(e):
            kind = classify(e, N)
            if kind == "one":
                return None
            fill, ink, line = {"general": (mix(T.gen, "#ffffff", 0.12), "#ffffff", None), "fixed": (mix(T.fix, "#ffffff", 0.15), T.ink, None),
                               "mj": (T.bg, T.ink, T.mj)}[kind]
            return lambda: f.symbol(("pill", e), lambda: (c.rect(-13, -7.6, 26, 15.2, fill, line, 1.2, 7.6), c.ctext(0, 0, "$-j$" if kind == "mj" else str(e), 10.5, ink, 600)))
        f.strip(TIMES, Y[lane], 30, 17, [pill(rotation_r16(1, N, 16 * lane + t)) for t in range(16)], period=16)


def blocks(f, T, S):
    """The two closed butterflies; both work in every clock."""
    c = f.c
    for (x0, x1), name, (a, b) in ((BF1, "radix-16 butterfly 1", (0.14, 0.32)), (BF2, "radix-16 butterfly 2", (0.80, 0.94))):
        y, h = Y[0] - 14, 15 * LANE + 28
        c.rect(x0, y, x1 - x0, h, S.unit, "#cfd8e6", 1.2, 9)
        c.text((x0 + x1) / 2 + 4.5, Y[0] + 7.5 * LANE, name, 13.5, S.unit_ink, "middle", 600, rotate=-90)
        f.open(f.cls(f.show(a, b, period=1, soft=0.04, own=0)), 'opacity="0"')
        c.rect(x0, y, x1 - x0, h, S.busy, None, 0, 9)
        c.text((x0 + x1) / 2 + 4.5, Y[0] + 7.5 * LANE, name, 13.5, S.busy_ink, "middle", 600, rotate=-90)
        f.close()


def word(f, T, S, a):
    c = f.c
    k0, n0 = a // 16, a % 16
    me, r = a == FOLLOW, 9.2 if a == FOLLOW else R
    way, end = stops(k0, n0)
    t_in, t_out = 0.21, 15 - n0 + k0 + 0.86
    shades = [(0, S.pale[n0]), (3 + t_in, S.full[k0]), (3 + t_out, S.done)]
    age = (f.still - n0) % PERIOD                                   # its place in the picture without motion
    seq = places(k0, n0)
    at = (seq[int(age)] if age < end else (QUEUE[min(3, int(PERIOD - age))], k0))
    c.open(f'class="{f.cls(f.trip([(t + 3, x, y, o, how) for t, x, y, o, how in way]))}" {f.at(n0 - 3)} '
           f'transform="translate({num(at[0])} {num(Y[at[1]])})"' + ("" if age < end or PERIOD - age < 3 else ' opacity="0"'))
    if me:
        c.circle(0, 0, r + 2.2, "#ffffff", T.ink, 2)
    c.add(f'<circle r="{r}" class="{f.cls(f.paint(shades, timing="step-end"))}" fill="{shades[0][1]}" stroke="{T.bf}" stroke-opacity=".2" stroke-width=".9"/>')
    f.number(hexa(a), 9.6 if me else 9)
    c.close()


def ruler(f, T, S):
    """Which column each butterfly works on, clock by clock."""
    c = f.c
    x0, w, h = 116, 22.6, 20
    ys = (524, 551)
    c.line(28, 502, W - 28, 502, T.hair, 1)
    for y, name in zip(ys, ("butterfly 1", "butterfly 2")):
        c.text(x0 - 12, y + h / 2 + 4.5, name, 13, T.ink, "end", 500)
    for i in range(PERIOD):
        t = i - EARLY
        n0, k0 = t % 16, (t - 15) % 16
        x = x0 + i * w
        for y, mine, fill, line, v in ((ys[0], 0 <= t < 16, S.pale[n0], S.line[n0], n0), (ys[1], 15 <= t < 31, S.full[k0], None, k0)):
            c.rect(x + 1, y, w - 2, h, fill if mine else "#f1f4f9", line if mine else "#d5dce8", 1, 5)
            c.ctext(x + w / 2, y + h / 2, str(v), 11.5, T.ink if mine else "#66728a", 600 if mine else 400)
        c.ctext(x + w / 2, ys[1] + h + 12, str(t).replace("-", "−"), 11, T.ink2)
    c.text(28, 610, "Butterfly 1 takes the columns $n_0=0\\,\\dots\\,15$, butterfly 2 the columns $k_0=0\\,\\dots\\,15$. Both work in every clock.", 13, T.ink2)
    f.open(f.cls(f.move([(0, x0, 0), (PERIOD, x0 + PERIOD * w, 0)], tol=0, own=PERIOD - EARLY)))
    c.line(0, ys[0] - 6, 0, ys[1] + h + 4, T.gen, 2, cap="round")
    c.circle(0, ys[0] - 6, 4, T.gen)
    f.close()

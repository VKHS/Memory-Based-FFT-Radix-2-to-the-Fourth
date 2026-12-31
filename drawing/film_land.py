"""The memory-based radix-2^4 processor in three dimensions, with the values of the data.

The words are pillars on a memory of sixteen banks. In every clock sixteen of them pass the read rotator, the four
levels of the open butterfly, the twiddle factors and the write rotator and fly back to the places they came from.
All values and addresses come from models.values.memory_path.
"""
import math

from models.flowgraph import INSIDE, bitrev, classify
from models.memory_based import bank_of
from models.values import memory_path, signal

from .film import Film, Soft
from .iso import Carrier, Scene, unwind
from .parts import hexa
from .svgkit import num, text_width
from .theme import mix

N, CLOCKS, HOLD, LOAD = 256, 32, 1.9, 2.1
SECONDS = 2.7
FALL = 0.24                              # a sample falls for so many clocks
DROP = CLOCKS + HOLD                     # the first samples fall
READ, LEVELS, TIMES, WRITE, END = (16.9, 19.3), (21.0, 23.0, 25.0, 27.0), 28.8, (30.0, 32.3), 33.0
OUT, PORT, SLOT = 0.04, 0.17, 0.27       # a word leaves its place, enters the read rotator, leaves it
AT = ((0.32, 0.38), (0.44, 0.50), (0.56, 0.62), (0.68, 0.74))      # it stands at level I, II, III, IV
TURN = (0.78, 0.80)                      # it stands at its twiddle factor
BACK, HOME = (0.82, 0.90), 0.993         # it passes the write rotator, it is home
DONE = "#aebbd0"
AWAY = 1000                              # the three states of a word stand so far above each other that only one is in the picture


def digit(b):
    return bitrev(b, 4)


def cell(a):
    """Middle of the place of address a on the floor: row and bank."""
    return a // 16 + 0.5, bank_of(a, 8, 16) + 0.5


def colors(S):
    """Colours of a word before the first stage, between the stages and at the end."""
    return (lambda a: S.pale[a % 16]), (lambda a: S.full[digit(a // 16)]), (lambda a: DONE)


def draw(T):
    path = memory_path(signal())
    f = Film(T, 662, "The memory-based radix-2⁴ processor in three dimensions",
             "Film. 256 samples of two tones fall into sixteen memory banks and stand there as pillars. The height of a pillar is the size of "
             "the word. In every clock sixteen pillars pass the read rotator, four rows of arches, the twiddle factors and the write rotator "
             "and return to their places. After 32 clocks two towers are left, X[27] and X[70].",
             CLOCKS + HOLD + LOAD, SECONDS, start=DROP - 0.45, active=CLOCKS, still=10.6)
    c, S = f.c, Soft(T)
    s = Scene(c, T, 360, 160, 17.6, unit=11, radius=0.40)
    c.text(28, 40, "Memory-based radix 2⁴ in 3D, clock by clock", 18, T.ink, weight=600)
    c.text(28, 62, "The height of a pillar is the size of the number, the hand on its top is the angle.", 13.5, T.ink2)
    story(f, T)
    clock(f, T, path)
    floor(f, T, S, s)
    machine(f, T, S, s)
    standing(f, T, S, s, path)
    arches(f, T, S, s)
    flags(f, T, s, path)
    carriers(f, T, S, s, path)
    names(f, T, s, path)
    chart(f, T, S, path)
    ruler(f, T, S)
    return f


def story(f, T):
    lines = [(DROP - 0.1, f.clocks, "256 samples of a signal with two tones fall into sixteen memory banks."),
             (0.0, 16.0, "Stage 1: sixteen words from sixteen banks meet in pairs, four times in every clock."),
             (16.0, 32.0, "Stage 2: the two tones stand in two rows, and every row is gathered into one word."),
             (32.0, DROP - 0.1, "Two towers are left, the two tones of the signal.")]
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.03, off - 0.03, soft=0.03, own=0)), 'opacity="0"')
        f.c.text(28, 88, text, 13.5, T.ink, weight=500)
        f.close()


def clock(f, T, path):
    c = f.c
    f.counter(932, 47, [str(t) for t in range(CLOCKS)] + [""], 28, T.ink, period=f.clocks, anchor="end", every=1.0)
    f.open(f.cls(f.show(0.02, CLOCKS - 0.02, soft=0.05, own=0)), 'opacity="0"')
    c.text(892, 47, "clock", 13.5, T.ink2, "end")
    f.close()
    f.open(f.cls(f.show(DROP, f.clocks - 0.02, soft=0.05, own=0)), 'opacity="0"')
    c.text(932, 72, "loading, one sample per clock", 13.5, T.ink2, "end")
    f.close()
    for t, row in enumerate(path):
        lab = f"stage 1, butterfly $n_0={row['group']}$" if row["stage"] == 0 else f"stage 2, butterfly $k_0={digit(row['group'])}$"
        f.open(f.cls(f.show(t + 0.02, t + 0.98, soft=0.05, own=0)), 'opacity="0"')
        c.text(932, 72, lab, 13.5, T.ink2, "end")
        f.close()


def floor(f, T, S, s, numbers=8.4):
    """Sixteen banks as sixteen long trays with sixteen places each. The open places are dark."""
    c = f.c
    s.shadow(0, 0.05, 16, 15.95, 8)
    for j in range(16):
        s.slab(0, j + 0.05, 16, j + 0.95, h=7)
        c.ctext(*s.at(-1.5, j + 0.5), str(j), 11, T.ink2, 600)
        c.ctext(*s.at(j + 0.5, 16.8), str(j), 11, T.ink2, 600)
    x, y = s.at(-3.0, 8)
    c.ctext(x - 8, y - 6, "bank", 13, T.ink2)
    x, y = s.at(8, 18.6)
    c.ctext(x - 6, y + 4, "row", 13, T.ink2)
    places = [cell(a) for a in range(N)]
    c.path(s.rings(places), "#f3f6fb", S.place_line, 0.9)
    # the addresses of a clock: a diagonal that moves by one bank, then a row that moves by one row
    edge = " ".join(f"{num(x)},{num(y)}" for x, y in (s.at(0, 0), s.at(16, 0), s.at(16, 16), s.at(0, 16)))
    c.extra_defs.append(f'<clipPath id="tray"><polygon points="{edge}"/></clipPath>')
    tint = mix(S.busy, "#ffffff", 0.80)
    for first, d, step in ((0, s.rings([(r + 0.5, r - q + 0.5) for r in range(16) for q in (0, 16)]), (0, 1)), (16, s.rings([(0.5, j + 0.5) for j in range(16)]), (1, 0))):
        x0, y0 = s.at(0, 0)
        c.open('clip-path="url(#tray)"')
        f.open(f.cls(f.show(first + 0.01, first + 15.99, soft=0.02, own=0)), 'opacity="0"')
        f.open(f.cls(f.move([(0, 0, 0)] * (first > 0) + [(first + b, s.at(step[0] * b, step[1] * b)[0] - x0, s.at(step[0] * b, step[1] * b)[1] - y0) for b in range(16)],
                            own=0, tol=0, timing="step-end")))
        c.path(d, tint, S.busy, 1.5)
        f.close()
        f.close()
        c.close()
    for a, p in enumerate(places):
        x, y = s.at(*p)
        f.number(hexa(a), numbers, T.ink2, x, y)


def machine(f, T, S, s):
    """The floor of the processor with its lanes, rotators and signs."""
    c = f.c
    s.shadow(16.55, -0.05, END + 0.3, 16.05, 22)
    s.slab(16.55, -0.05, END + 0.3, 16.05, h=22, top="#f6f8fc", left="#dfe6f1", right="#cdd6e4")

    def lane(x0, m0, x1, m1):
        (a, b), (p, q) = s.at(x0, m0 + 0.5), s.at(x1, m1 + 0.5)
        return f"M{num(a)} {num(b)}L{num(p)} {num(q)}"
    c.path("".join(lane(x0, m, x1, m) for m in range(16) for x0, x1 in ((16.6, READ[0]), (READ[1], WRITE[0]), (WRITE[1], END + 0.2))), None, S.track, 1.4)
    for x0, x1 in (READ, WRITE):
        s.poly([(x0, 0.05, 0), (x1, 0.05, 0), (x1, 15.95, 0), (x0, 15.95, 0)], "#ffffff", "#dbe2ee", 1.1)
    for r in range(16):                  # the turn of this clock
        pts = [(0, 0)]
        for t in (r, 16 + r):
            pts += [(t + 0.005, 0), (t + 0.04, 1), (t + 0.92, 1), (t + 0.97, 0)]
        f.open(f.cls(f.fade(pts, own=0)), 'opacity="0"')
        c.path("".join(lane(READ[0], (m + r) % 16, READ[1], m) + lane(WRITE[0], m, WRITE[1], (m + r) % 16) for m in range(16)), None, "#a9b8d0", 1.5, cap="round")
        f.close()
    signs = [(sum(READ) / 2, "rotator"), (LEVELS[0], "level I"), (LEVELS[1], "II"), (LEVELS[2], "III"), (LEVELS[3], "IV"), (TIMES, "twiddle"),
             (sum(WRITE) / 2, "rotator")]
    for x, text in signs:
        s.on_side(x, 16.05, -15, text, 11.8, T.ink, "middle", 500)


def visits(path):
    """Clocks in which every address is recalled."""
    out = {a: [] for a in range(N)}
    for t, row in enumerate(path):
        for a in row["addr"]:
            out[a].append(t)
    return out


def body(f, s, S, a, state, value, y=0, x=0):
    """The pillar of address a in state 0, 1 or 2; words with the value zero share one flat coin per colour."""
    color = colors(S)[state](a)
    line = S.line[a % 16] if state == 0 else None
    if abs(value) < 1e-6:
        f.symbol(("coin", color), lambda: s.pillar(0, color, line), x, y)
    else:
        f.symbol(("pillar", a, state), lambda: s.pillar(value, color, line), x, y)


def rest(f, s, path, draw_state, reload, out=OUT, home=HOME):
    """The words at their addresses. Every word has three states, for before stage 1, after it and after stage 2; while the word is
    on its way its place is empty. reload(a) gives the clocks at which the old result vanishes and the new sample appears."""
    c, when = f.c, visits(path)
    for a in sorted(range(N), key=lambda q: (sum(cell(q)), cell(q)[1])):
        X, Y = s.at(*cell(a))
        t1, t2 = when[a]
        gone, new = reload(a)
        spots = [(0, 0), (t1 + out, 3), (t1 + home, 1), (t2 + out, 3), (t2 + home, 2), (gone, 3), (new, 0)]
        c.open(f'transform="translate({num(X)} {num(Y)})"')
        f.open(f.cls(f.move([(t, 0, AWAY * q) for t, q in spots], own=0, tol=0, timing="step-end")))
        for state in range(3):
            draw_state(a, state, -AWAY * state)
        f.close()
        c.close()


def standing(f, T, S, s, path):
    """The words that rest: the sample, the interim result and the result of every address."""
    c, x, when = f.c, signal(), visits(path)

    def land(r):                         # the samples fall row by row
        return DROP + r * (LOAD - FALL) / 15

    def draw_state(a, state, y):
        body(f, s, S, a, state, path[when[a][state - 1]]["memory"][a] if state else x[a], y)
    rest(f, s, path, draw_state, lambda a: (land(a // 16) + FALL * 0.35, land(a // 16) + FALL))
    way = f.trip([(0, 0, -112, 0, "linear"), (FALL * 0.4, 0, -40, 1, "linear"), (FALL * 0.62, 0, 0, None, "linear"), (FALL * 0.8, 0, -5, None, "linear"),
                  (FALL, 0, 0, 1, "step-end"), (FALL + 0.004, 0, 0, 0, "linear")], base="linear")
    for r in range(16):
        c.open(f'class="{f.cls(way)}" {f.at(land(r))} opacity="0"')
        for a in sorted(range(16 * r, 16 * r + 16), key=lambda q: cell(q)[1]):
            X, Y = s.at(*cell(a))
            body(f, s, S, a, 0, x[a], Y, X)
        c.close()


def bow(s, x, m, d, high, n=22):
    """An arch from lane m to lane m + d."""
    pts = [s.at(x, m + 0.5 + d * (1 - math.cos(math.pi * i / n)) / 2, high * math.sin(math.pi * i / n)) for i in range(n + 1)]
    return "M" + "L".join(f"{num(px)} {num(py)}" for px, py in pts)


def arches(f, T, S, s):
    """The four levels of the butterfly: an arch joins the two words that are added and subtracted."""
    c = f.c
    alive = f.cls(f.fade([(0, 1), (CLOCKS, 1), (CLOCKS + 0.01, 0), (f.clocks - 0.01, 0)], own=0))
    for q, (x, high) in enumerate(zip(LEVELS, (112, 78, 52, 34))):
        d = 8 >> q
        arcs = "".join(bow(s, x, m, d, high, (22, 18, 14, 10)[q]) for m in range(16) if not m & d)
        c.path(arcs, None, "#ffffff", 4.6, cap="round")
        c.path(arcs, None, "#c3cee0", 2.8, cap="round")
        f.open(alive)
        f.open(f.pulse(AT[q][0], AT[q][1] + 0.03, 0.02), 'opacity="0"')
        c.path(arcs, None, S.busy, 3.8, cap="round")
        f.close()
        f.close()


def pill(c, T, x, y, label, kind, size=10, h=14.5):
    fill, ink, line = {"general": (mix(T.gen, "#ffffff", 0.12), "#ffffff", None), "fixed": (mix(T.fix, "#ffffff", 0.15), T.ink, None),
                       "mj": (T.bg, T.ink, T.mj)}[kind]
    w = max(21, text_width(label, size, 600) + 8)
    c.rect(x - w / 2, y - h / 2, w, h, fill, line, 1.2, h / 2)
    c.ctext(x, y, label, size, ink, 600)


def flags(f, T, s, path):
    """The rotations stand beside the lanes as flags on poles, short ones and long ones in turn."""
    c = f.c
    for q in range(3):
        for m in range(16):
            e = int(INSIDE[q][m])
            if e:
                x, high = (LEVELS[q] + LEVELS[q + 1]) / 2, 26 if m % 2 else 48
                (x0, y0), (x1, y1) = s.at(x, m + 0.12), s.at(x, m + 0.12, high)
                c.line(x0, y0, x1, y1, T.mj if e == 4 else T.fix, 1.4)
                pill(c, T, x1, y1, {4: "$-j$", 1: "$W_{16}$"}.get(e, f"$W_{{16}}^{e}$"), "mj" if e == 4 else "fixed", 9)
    for m in range(1, 16):
        (x0, y0), (x1, y1) = s.at(TIMES, m + 0.12), s.at(TIMES, m + 0.12, 26 if m % 2 else 48)
        c.line(x0, y0, x1, y1, mix(T.gen, "#ffffff", 0.35), 1.4)
        c.circle(x1, y1, 6.2, T.bg, mix(T.gen, "#ffffff", 0.4), 1.3)
        c.path(f"M{num(x1 - 2.2)} {num(y1 - 2.2)}l4.4 4.4M{num(x1 - 2.2)} {num(y1 + 2.2)}l4.4 -4.4", None, mix(T.gen, "#ffffff", 0.3), 1.2, cap="round")

        def flag(e):
            kind = classify(e, N)
            if kind == "one":
                return None
            return lambda: f.symbol(("flag", e), lambda: pill(c, T, 0, 0, "$-j$" if kind == "mj" else str(e), kind))
        f.strip(x1, y1, 30, 17, [flag(row["exp"][m]) for row in path[:16]] + [None], period=f.clocks)


def carriers(f, T, S, s, path):
    """The sixteen words of a clock, one carrier for each slot. Three nested groups: the way on the floor that depends on the
    clock, the way through the levels that is the same in every clock, and the pillar with its height, hand and colour."""
    c, keep = f.c, Carrier(f, s)
    before, between, after = colors(S)
    names_ = ("recalled", "I", "II", "III", "IV")
    shift = WRITE[0] - READ[1]
    # the same in every clock: from the read rotator to the write rotator, and up and down
    ups = [(0, 0, 0), (OUT, 0, 0), (OUT + 0.045, 0, 24), (PORT - 0.03, 0, 9), (PORT, 0, 0), ((PORT + SLOT) / 2, 0, 13), (SLOT, 0, 0)]
    for x, (a, b) in zip(LEVELS, AT):
        ups += [(a, x - READ[1], 0), (b, x - READ[1], 0)]
    ups += [(TURN[0], TIMES - READ[1], 0), (TURN[1], TIMES - READ[1], 0), (BACK[0], shift, 0), (sum(BACK) / 2, shift, 13), (BACK[1], shift, 0)]
    ups += [(BACK[1] + (HOME - BACK[1]) * i / 8, shift, 92 * math.sin(math.pi * i / 8) ** 0.8) for i in range(1, 9)] + [(HOME + 0.002, 0, 0)]
    hop = f.cls(f.move([(t, x * s.u, x * s.v - z) for t, x, z in ups], period=1, own=0, tol=0),
                f.fade([(0, 0), (OUT - 0.002, 0), (OUT, 1), (HOME, 1), (HOME + 0.002, 0)], period=1, own=0))
    f.open(f.cls(f.fade([(0, 1), (CLOCKS, 1), (CLOCKS + 0.01, 0), (f.clocks - 0.01, 0)], own=0)))
    for m in range(16):
        way, heights, angles, paint = [], [], [], []
        for t, row in enumerate(path):
            a, r = row["addr"][m], row["group"]
            j, v = (m + r) % 16, {q: complex(u[m]) for q, u in row["values"].items()}
            x0, y0 = cell(a)
            spots = ((OUT, x0, y0, None, "ease-in-out"), (PORT, READ[0], j + 0.5, None, "linear"), (SLOT, READ[1], m + 0.5, None, "linear"),
                     (BACK[0], READ[1], m + 0.5, None, "linear"), (BACK[1], WRITE[1] - shift, j + 0.5, None, "ease-in-out"), (HOME, x0 - shift, y0, None, "linear"))
            way += [(t + q, *s.at(x, y), o, how) for q, x, y, o, how in spots]
            sizes = [abs(v[q]) for q in names_]
            heights.append((t + OUT, sizes[0]))
            for (a0, a1), h0, h1 in zip(AT, sizes, sizes[1:]):
                heights += [(t + a0 + 0.01, h0), (t + a1 - 0.01, h1)]
            heights.append((t + HOME, sizes[4]))
            steps = [(OUT, "recalled"), (AT[0][0] + 0.01, "recalled"), (AT[0][1] - 0.01, "I")]
            for q, (turned, nxt) in enumerate((("-j", "II"), ("W16", "III"), ("-j again", "IV"))):
                half = (AT[q][1] + AT[q + 1][0]) / 2
                steps += [(half - 0.015, names_[q + 1]), (half + 0.015, turned), (AT[q + 1][0] + 0.01, turned), (AT[q + 1][1] - 0.01, nxt)]
            steps += [(TURN[0], "IV"), (TURN[1], "twiddle"), (HOME, "twiddle")]
            angles += [(t + q, v[name]) for q, name in steps]
            old, new = (before, between) if row["stage"] == 0 else (between, after)
            paint += [(t + OUT, old(a)), (t + AT[3][0] + 0.01, old(a)), (t + AT[3][1] - 0.01, new(a)), (t + HOME, new(a))]
        labels = [hexa(row["addr"][m]) for row in path]

        def tag():
            c.rect(-9.5, -25, 19, 13, "#ffffff", "#c3cee0", 0.8, 6)
            f.strip(0, -18.5, 17, 12, [(lambda v: lambda: f.number(v, 9.2))(v) for v in labels] + [None], period=f.clocks)
        x, y = s.at(READ[1], m + 0.5)
        c.open(f'class="{f.cls(f.trip([(0, *way[0][1:3], None, "linear")] + way, own=0, base="linear"))}" transform="translate({num(x)} {num(y)})"')
        c.open(f'class="{hop}"')
        keep.body(heights, unwind(angles), paint, extra=tag, own=0)
        c.close()
        c.close()
    f.close()


def names(f, T, s, path):
    """The two results that are not zero get their names at the end."""
    c = f.c
    last, when = path[-1]["memory"], visits(path)
    for a in range(N):
        if abs(last[a]) < 1e-6:
            continue
        x, y = s.at(*cell(a), s.height(last[a]))
        f.open(f.cls(f.show(when[a][1] + 1.02, DROP - 0.05, soft=0.05, own=0)), 'opacity="0"')
        label = f"$X[{bitrev(a, 8)}]$"
        w = text_width(label, 13.5) + 16
        c.line(x, y - 7, x, y - 17, T.edge, 1.2)
        c.rect(x - w / 2, y - 39, w, 22, "#ffffff", T.edge, 1.1, 11)
        c.ctext(x, y - 28, label, 13.5, T.ink)
        f.close()


def chart(f, T, S, path):
    """At first the samples that come in, then the spectrum that comes out."""
    c = f.c
    x0, step, y0 = 604, 1.28, 164
    x = signal()
    swap = 16.0
    f.open(f.cls(f.fade([(0, 1), (swap - 0.1, 1), (swap + 0.05, 0), (DROP - 0.3, 0), (DROP - 0.12, 1)], own=0)))
    c.text(x0 - 4, 108, "the signal $x[n]$, real part", 13, T.ink2)
    c.line(x0 - 4, y0, x0 + N * step, y0, T.hair, 1)
    c.path("M" + "L".join(f"{num(x0 + n * step)} {num(y0 - 24 * x[n].real)}" for n in range(N)), None, "#cdd7e6", 0.9, join="round")
    for g in range(16):
        c.path("".join(f"M{num(x0 + n * step)} {num(y0 - 24 * x[n].real)}h0" for n in range(g, N, 16)), None, S.full[g], 3.2, cap="round")
    seen = [(0, 0), (DROP, 0), (DROP + 0.03, 1), (f.clocks - FALL, 1), (f.clocks - FALL + 0.1, 0)]
    f.open(f.cls(f.flight([(0, x0, 0), (DROP, x0, 0), (DROP + LOAD - FALL, x0 + (N - 1) * step, 0)], seen, own=0)), 'opacity="0"')
    c.line(0, y0 - 41, 0, y0 + 41, S.busy, 1.4)
    f.close()
    f.close()
    f.open(f.cls(f.show(swap + 0.1, DROP - 0.3, soft=0.05, own=0)), 'opacity="0"')
    c.text(x0 - 4, 108, "the spectrum $|X[k]|$", 13, T.ink2)
    base = y0 + 34
    c.line(x0 - 4, base, x0 + N * step, base, T.edge, 1)
    last = path[-1]["memory"]
    for t in range(16, 32):
        f.open(f.cls(f.show(t + HOME, DROP - 0.3, soft=0.03, own=0)), 'opacity="0"')
        flat = ""
        for a in path[t]["addr"]:
            k = bitrev(a, 8)
            h = 4.6 * abs(last[a])
            X = x0 + (k + 0.5) * step
            if h > 0.1:
                c.rect(X - 1.7, base - h, 3.4, h, S.busy, None, 0, 1)
                c.ctext(X, base + 12, str(k), 11.5, T.ink, 600)
            else:
                flat += f"M{num(X)} {num(base)}h0"
        c.path(flat, None, T.edge, 2, cap="round")
        f.close()
    f.close()


def ruler(f, T, S, x0=84, y0=588):
    """The 32 clocks in the colours of their butterflies."""
    c, w, h = f.c, 24, 22
    pts = []
    for t in range(CLOCKS):
        stage, b = divmod(t, 16)
        x, y = x0 + b * w, y0 + stage * (h + 5)
        pts.append((t, x, y))
        c.rect(x + 1, y, w - 2, h, S.pale[b] if stage == 0 else S.full[digit(b)], S.line[b] if stage == 0 else None, 1, 6)
        c.ctext(x + w / 2, y + h / 2, str(t), 11.5, T.ink, 600)
    f.open(f.cls(f.show(0, CLOCKS - 0.02, soft=0.03, own=0)), 'opacity="0"')
    f.open(f.cls(f.move(pts, own=0, tol=0, timing="step-end")))
    c.rect(-0.5, -2, w + 1, h + 4, None, T.ink, 2, 7.5)
    f.close()
    f.close()
    c.text(x0 - 9, y0 + h / 2 + 4.5, "stage 1", 13, T.ink2, "end")
    c.text(x0 - 9, y0 + h + 5 + h / 2 + 4.5, "stage 2", 13, T.ink2, "end")

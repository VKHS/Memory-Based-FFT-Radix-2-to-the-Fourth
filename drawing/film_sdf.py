"""Films of the two delay-feedback pipelines, R16SDF and R2^4SDF.

A delay is drawn as a coil of registers that starts and ends at its butterfly. Every word moves one register
per clock, from the input to the output in 256 clocks; tests/ compares the places with the registers of the
simulated pipelines.
"""
from dataclasses import dataclass

from models.flowgraph import bitrev, classify, hexrev
from models.pipelines import rotation_r16, rotation_r24

from .film import Film, Soft, Track, W, coil, coil_height, hop, smooth
from .parts import hexa
from .theme import mix

N, FOLLOW = 256, 42                      # the word on line 42 = 2A of the flow graph wears a ring
SECONDS = 0.3
R, STEP = 7.6, 16.3                      # radius of a word, distance of two registers
AT_GATE, FIRST, SECOND = 0.5, 0.33, 0.70  # when a word stands at a gate, as a part of its clock


@dataclass
class Stage:
    """One butterfly with radix - 1 delays of `length` registers; ports are the x positions of its gates."""
    radix: int
    length: int
    ports: list
    columns: int                         # columns of a coil, 0 for a hop
    size: float                          # height
    label: str
    first: int = 0                       # register places before this stage


PITCH = 18.6                             # distance of two columns of a coil


def layout_r16():
    a = [62 + 38.6 * j for j in range(16)]
    b = [690 + 16.1 * j for j in range(16)]
    return [Stage(16, 16, a, 2, coil_height(2, PITCH, 16 * STEP), "radix-16 butterfly 1"), Stage(16, 1, b, 0, 16, "butterfly 2")], 250


def layout_r2():
    out, x = [], 66
    for s, columns in enumerate((10, 6, 4, 2, 2, 2, 2, 0)):
        L = 128 >> s
        if columns:
            h = coil_height(columns, PITCH, L * STEP) if L > 2 else 30
            _, x1 = coil(x, columns, 0, h, PITCH)
        else:
            h, x1 = 17, x + 26
        out.append(Stage(2, L, [x, x1], columns, h, ("I", "II", "III", "IV")[s % 4]))
        x = x1 + (35 if s < 3 else 46 if s == 3 else 31)
    return out, 340


def curve(st, x0, x1, y0):
    return coil(x0, st.columns, y0, st.size, PITCH)[0] if st.columns else hop(x0, x1, y0, st.size)


def path(stages, y0, x_in=33, x_out=948):
    """The whole way of a word, its 257 places (input, 255 registers, output) and the gates."""
    tr = Track()
    tr.add([(x_in, y0)])
    places, gates, before = [0.0], [], 0
    for st in stages:
        st.first = before
        gates.append(tr.add([(st.ports[0], y0)]))
        for x0, x1 in zip(st.ports, st.ports[1:]):
            a = gates[-1]
            b = tr.add(curve(st, x0, x1, y0))
            gates.append(b)
            places += [a + (b - a) * (q + 0.5) / st.length for q in range(st.length)]
        before += (st.radix - 1) * st.length
    places.append(tr.add([(x_out, y0)]))
    return tr, places, gates


def glide(tr, places, gates):
    """Samples (clock, x, y) of the way. Between registers a word moves in the middle of the clock; at a gate it stands still for a moment."""
    pts = [(0, *tr.at(places[0]))]
    for p in range(len(places) - 1):
        a, b = places[p], places[p + 1]
        inside = [g for g in gates if a < g < b]
        if not inside:
            legs = [(0.12, 0.88, a, b)]
        elif len(inside) == 1:
            legs = [(0.02, 0.36, a, inside[0]), (0.64, 0.98, inside[0], b)]
        else:                            # through several gates in one clock
            cuts = [a, *inside, b]
            n = len(cuts) - 1
            legs = [((i + 0.1) / n, (i + 0.9) / n, cuts[i], cuts[i + 1]) for i in range(n)]
        for t0, t1, s0, s1 in legs:
            pts += [(p + t0 + (t1 - t0) * i / 2, *tr.at(s0 + smooth(i / 2) * (s1 - s0))) for i in range(3)]
    return pts


def crossings(stages, a):
    """For each stage: the clock, counted from the entry of word a, at which its butterfly transforms the word."""
    out = []
    for q, st in enumerate(stages):
        digit = (a // st.length) % st.radix      # leg on which the word meets its partners
        part = AT_GATE
        if digit == st.radix - 1 and q > 0:
            part = SECOND                        # it comes straight from the stage before
        elif digit == 0 and q < len(stages) - 1:
            part = FIRST                         # it leaves and passes the rotator in the same clock
        out.append(st.first + (st.radix - 1 - digit) * st.length + part)
    return out


def film(T, radix):
    stages, y0 = layout_r16() if radix == 16 else layout_r2()
    S = Soft(T)
    name = "R16SDF" if radix == 16 else "R2⁴SDF"
    f = Film(T, 466 if radix == 16 else 652, f"{name}, clock by clock",
             "Film. 256 words glide through the 255 registers of the pipeline, one register per clock. Each delay is a coil of "
             "registers that starts and ends at its butterfly. A butterfly lights up in the clocks in which it computes.",
             N, SECONDS, start=250.25 if radix == 16 else 138.25)
    f.digits = 3
    c = f.c
    tr, places, gates = path(stages, y0)
    c.text(28, 40, f"{name}, clock by clock", 18, T.ink, weight=600)
    c.text(28, 62, "Every arch is a delay of 16 registers. A word waits in it until its fifteen partners stand at the other gates." if radix == 16 else
           "Every coil is a delay. At its end a word meets the partner that is just coming in.", 13.5, T.ink2)
    story(f, T, S, stages, radix)
    clock(f, T, S, radix)
    # the way and the registers
    c.path(tr.d(), None, S.track, 1.3, join="round")
    c.path("".join(f"M{tr.at(s)[0]:.1f} {tr.at(s)[1]:.1f}h0" for s in places[1:-1]), None, S.place_line, 2 * R + 1, cap="round")
    c.path("".join(f"M{tr.at(s)[0]:.1f} {tr.at(s)[1]:.1f}h0" for s in places[1:-1]), None, S.place, 2 * R - 0.6, cap="round")
    units(f, T, S, stages, y0, radix)
    rotations(f, T, S, stages, y0, radix)
    # words: one way for all, one change of colour for each
    way = f.cls(f.move(glide(tr, places, gates), tol=0.2))
    for a in [q for q in range(N) if q != FOLLOW] + [FOLLOW]:
        word(f, T, S, stages, a, way, radix, tr, places)
    c.text(20, y0 - 13, "$x[n]$", 13.5, T.ink2)
    c.text(944, y0 - 24, "$X[k]$", 13.5, T.ink2, "end")
    waves(f, T, S, stages, radix, y0 + 104)
    return f


def story(f, T, S, stages, radix):
    """One line about the word with the ring."""
    c = f.c
    a, k0 = FOLLOW, FOLLOW // 16 if radix == 16 else bitrev(FOLLOW // 16, 4)
    w = crossings(stages, a)
    k = hexrev(a, 2) if radix == 16 else bitrev(a, 8)
    e = (a % 16) * k0
    if radix == 16:
        lines = [(0, w[0], f"word 2A is the sample $x[{a}]$. It waits for $x[10],\\,x[26],\\,x[58],\\,\\dots,\\,x[250]$"),
                 (w[0], 240.4, f"butterfly 1 has turned it into $A[{k0},{a % 16}]$"),
                 (240.4, w[1], f"$A[{k0},{a % 16}]$ was multiplied by $W_{{256}}^{{{e}}}$ and waits for its row"),
                 (w[1], 256, f"butterfly 2 has turned it into the result $X[{k}]$")]
    else:                                # line 42 = 0010 1010
        lines = [(0, w[0], f"word 2A is the sample $x[{a}]$. It goes around for 128 clocks and waits for $x[{a + 128}]$"),
                 (w[0], w[1], f"level I is done; it waits 64 clocks for line {a + 64}"),
                 (w[1], w[3], f"levels II and III took one clock; it waits 16 clocks for line {a + 16}"),
                 (w[3], 256, f"it is $A[{k0},{a % 16}]$, as in radix 16, times $W_{{256}}^{{{e}}}$; at the end it is $X[{k}]$")]
    y = 90
    c.circle(38, y - 5, 7, S.pale[a % 16], T.ink, 2)
    for on, off, text in lines:
        if off - on > 1:
            f.open(f.cls(f.show(on + 0.2, off - 0.2, own=a, soft=0.18)), 'opacity="0"')
            c.text(56, y, text, 13.5, T.ink)
            f.close()


def units(f, T, S, stages, y0, radix):
    """The butterflies under the gates."""
    c = f.c
    yb = y0 + 18
    for st in stages:
        x0, x1 = st.ports[0], st.ports[-1]
        period = st.radix * st.length
        busy = f.cls(f.show(period - st.length + 0.1, period - 0.04, period=period, own=0, soft=0.06))
        pad = 13 if x1 - x0 > 30 else 9
        legs = "".join(f"M{x:g} {y0 + 4:g}V{yb:g}" for x in st.ports)
        c.path(legs, None, S.track, 1.4)
        c.rect(x0 - pad, yb, x1 - x0 + 2 * pad, 24, S.unit, None, 0, 8)
        c.ctext((x0 + x1) / 2, yb + 39, st.label if radix == 16 else f"level {st.label}" if st.length > 32 else st.label, 13, S.unit_ink, 500)
        f.open(busy, 'opacity="0"')
        c.path(legs, None, S.busy, 2.2, cap="round")
        c.rect(x0 - pad, yb, x1 - x0 + 2 * pad, 24, S.busy, None, 0, 8)
        for i, x in enumerate(st.ports):     # what leaves through each gate
            c.ctext(x, yb + 12, str(st.radix - 1 - i) if st.radix == 16 else "−+"[i], (11 if st.length > 1 else 8.4) if st.radix == 16 else 14, "#ffffff", 600)
        f.close()
        for x in st.ports:
            c.circle(x, y0, 2.2, "#9aa7bd")
        if radix == 2:
            c.ctext((x0 + x1) / 2, y0 - st.size - 15, str(st.length), 13, S.unit_ink, 600)


def word(f, T, S, stages, a, way, radix, tr, places):
    c = f.c
    group = len(stages) // 2
    n0, k0 = a % 16, a // 16 if radix == 16 else bitrev(a // 16, 4)
    when = crossings(stages, a)
    me = a == FOLLOW
    r = 9 if me else R
    pale, full = S.pale[n0], S.full[k0]
    steps = [(0, pale)]
    if group == 4:                       # the colour deepens with every level
        steps += [(w, mix(pale, S.full[n0], v)) for w, v in zip(when[:3], (0.3, 0.55, 0.8))]
    steps += [(when[group - 1], full), (when[-1], S.done)]
    p = int((f.start - a) % N)           # where it stands when the film is paused
    x, y = tr.at(places[p])
    c.open(f'class="{way}" {f.at(a)} transform="translate({x:.1f} {y:.1f})"')
    if me:
        c.circle(0, 0, r + 2.4, "#ffffff", T.ink, 2)
    now = max(range(len(steps)), key=lambda i: steps[i][0] if steps[i][0] <= p else -1)
    c.add(f'<circle r="{r}" class="{f.cls(f.paint(steps, timing="step-end"))}" fill="{steps[now][1]}" stroke="{T.bf}" stroke-opacity=".16" stroke-width=".8"/>')
    f.number(hexa(a), 9.6 if me else 8.5)
    c.close()


def rotations(f, T, S, stages, y0, radix):
    """Rotators between the stages; the label shows the factor of the word that passes."""
    c = f.c
    for s, (st, nx) in enumerate(zip(stages, stages[1:]), start=1):
        x = (st.ports[-1] + nx.ports[0]) / 2
        exps = [rotation_r16(1, N, a) if radix == 16 else rotation_r24(s, 8, a) for a in range(N)]
        kind = "general" if radix == 16 else ("mj", "fixed", "mj", "general")[(s - 1) % 4]
        rim = {"general": T.gen, "fixed": T.fix, "mj": T.mj}[kind]
        big = kind == "general"
        c.circle(x, y0, 8.4 if big else 7, T.bg, mix(rim, "#ffffff", 0.35), 1.6)
        k = 3.2 if big else 2.7
        c.path(f"M{x - k:g} {y0 - k:g}l{2 * k:g} {2 * k:g}M{x - k:g} {y0 + k:g}l{2 * k:g} {-2 * k:g}", None, mix(rim, "#ffffff", 0.2), 1.5, cap="round")

        def label(e):
            cl = classify(e, N)
            if cl == "one":
                return None
            fill, ink, line = {"general": (mix(T.gen, "#ffffff", 0.12), "#ffffff", None), "fixed": (mix(T.fix, "#ffffff", 0.15), T.ink, None),
                               "mj": (T.bg, T.ink, T.mj)}[cl]
            text = "$-j$" if cl == "mj" else str(e) if big else "$W_{16}$" if e == 16 else f"$W_{{16}}^{{{e // 16}}}$"

            def draw():
                f.symbol(("factor", e, big), lambda: (c.rect(-14, -8.5, 28, 17, fill, line, 1.2, 8.5), c.ctext(0, 0, text, 11, ink, 600)))
            return draw
        made = {e: label(e) for e in sorted(set(exps))}
        leave = st.first + (st.radix - 1) * st.length
        period = N if s <= len(stages) // 2 else 16
        f.strip(x, y0 - 26, 32, 20, [made[exps[(t - leave) % N]] for t in range(period)], period=period)


def clock(f, T, S, radix):
    """Clock counter: decimal, and the digits that control the stages."""
    c = f.c
    f.counter(932, 47, [str(t) for t in range(N)], 28, T.ink, anchor="end")
    c.text(872, 47, "clock", 13.5, T.ink2, "end")
    base, digits = (16, 2) if radix == 16 else (2, 8)
    w = 21 if radix == 16 else 18
    x0 = 932 - digits * (w + 3) + 3 - (5 if radix == 2 else 0)
    c.text(x0 - 10, 75, "hexadecimal" if radix == 16 else "binary", 13.5, T.ink2, "end")
    for d in range(digits):
        x = x0 + d * (w + 3) + (5 if radix == 2 and d > 3 else 0)
        weight = base ** (digits - 1 - d)
        period = base * weight
        c.rect(x, 59, w, 22, S.unit, None, 0, 5)
        f.open(f.cls(f.show(period - weight + 0.01, period - 0.01, period=period, own=0, soft=0.05)), 'opacity="0"')
        c.rect(x, 59, w, 22, S.busy, None, 0, 5)
        f.close()

        def digit(v):
            return lambda: f.number("0123456789ABCDEF"[v], 14.5, "#ffffff" if v == base - 1 else T.ink)
        f.strip(x + w / 2, 70, w, 20, [digit(v) for v in range(base)], period=period, every=weight)


def waves(f, T, S, stages, radix, y):
    """When each butterfly computes, and a line that shows the present clock."""
    c = f.c
    x0, step = 150, 780.8 / N
    h, gap = (18, 28) if radix == 16 else (12, 18)
    c.line(28, y - 16, W - 28, y - 16, T.hair, 1)
    c.text(28, y + 6, "when it computes", 13, T.ink2)
    top = y + 22
    for q, st in enumerate(stages):
        yy = top + q * gap + (6 if radix == 2 and q > 3 else 0)
        c.text(x0 - 14, yy + h / 2 + 4.5, ("butterfly 1", "butterfly 2")[q] if radix == 16 else st.label, 13, T.ink, "end", 500)
        c.rect(x0, yy, N * step, h, S.unit, None, 0, 4)
        period = st.radix * st.length
        c.path("".join(f"M{x0 + t * step + 0.25:.2f} {yy:g}h{st.length * step - 0.5:.2f}v{h}h{0.5 - st.length * step:.2f}z" for t in range(period - st.length, N, period)), S.busy)
        bottom = yy + h
    for t in range(0, N + 1, 32):
        c.line(x0 + t * step, bottom + 3, x0 + t * step, bottom + 7, T.edge, 1)
        if t < N:
            c.text(x0 + (t + 0.5) * step, bottom + 20, str(t), 12, T.ink2, "middle")
    f.open(f.cls(f.move([(0, x0, 0), (N, x0 + N * step, 0)], tol=0, own=0)))
    c.line(0, top - 7, 0, bottom + 5, T.gen, 2, cap="round")
    c.circle(0, top - 7, 4, T.gen)
    f.close()


def draw_r16(T):
    return film(T, 16)


def draw_r2(T):
    return film(T, 2)

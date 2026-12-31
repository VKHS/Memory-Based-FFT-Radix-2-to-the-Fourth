"""The R2^4SDF pipeline in three dimensions, with the values of the data.

The words are pillars that move through 255 registers, one register per clock. The delay of every level is a loop of
places on the floor; an arch joins the two gates at which two words are added and subtracted. The values come from
models.values.pipeline_path; the clocks are those of the simulated pipeline.

There is one pillar for every step of the way. It moves again and again from one place to the next and shows the word of the
clock. A word keeps its value inside a loop, so all pillars of a loop go through the same sequence of words, one clock behind
each other.
"""
import cmath
import math

from models.flowgraph import bit, bitrev, classify
from models.pipelines import rotation_r24
from models.values import pipeline_path, signal

from .film import Film, Soft
from .iso import Carrier, Scene, changes
from .parts import hexa
from .svgkit import num
from .theme import mix

N, SECONDS = 256, 0.55
FOLLOW = (42, 216)                       # one word that ends as zero and one that ends as a tower
NAMES = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII")
P = 1.05                                 # distance of two columns
# level: number of registers, x of its columns, places in one column
LOOPS = ((128, tuple(0.6 + P * i for i in range(8)), 16), (64, tuple(9.5 + P * i for i in range(4)), 16), (32, (14.2, 14.2 + P), 16), (16, (16.8, 16.8 + P), 8),
         (8, (19.4, 19.4 + P), 4), (4, (22.0, 22.0 + P), 2), (2, (24.6, 24.6 + P), 1), (1, (27.2, 27.2 + P), 0))
FIRST = (0, 128, 192, 224, 240, 248, 252, 254, 255)      # registers in front of every level
QUEUE, TAIL = 3, 2                       # places in front of the first gate and behind the last one
Y1 = 1.1                                 # the first row of a loop
DONE = "#aebbd0"
HIGH = (116, 84, 62, 62, 62, 62, 62, 62)


def tau(s):
    """The part of the clock in which level s works. The signal runs through all levels within one clock."""
    return 0.10 + 0.105 * s


def second(s, a):
    """True for the word that comes last into the butterfly of level s; it meets its partner at the first gate."""
    return bool(bit(a, 7 - s))


def gate(s, out):
    """The two gates of a level on the main road."""
    return LOOPS[s][1][-1 if out else 0], 0.0


def road(i):
    """Places in front of the first gate (i > 0) and behind the last one (i < 0)."""
    return (LOOPS[0][1][0] - P * i, 0.0) if i > 0 else (LOOPS[7][1][-1] - P * i, 0.0)


def spot(p):
    """Floor position of register p = 1..255."""
    q = next(q for q in range(8) if FIRST[q] < p <= FIRST[q + 1])
    _, cols, deep = LOOPS[q]
    if deep == 0:
        return sum(cols) / 2, Y1
    i, r = divmod(p - FIRST[q] - 1, deep)
    return cols[i], Y1 + (r if i % 2 == 0 else deep - 1 - r)


def draw(T):
    added, turned = pipeline_path(signal())
    f = Film(T, 676, "The R2⁴SDF pipeline in three dimensions",
             "Film. The samples of a signal with two tones come in as pillars at the upper left and move through loops of 128, 64, 32, 16, 8, 4, 2 and 1 "
             "registers. At every arch two words meet. Behind the last arch only two of 256 words are high, X[70] and X[27].",
             N, SECONDS, start=170.0, still=170.45)
    f.digits = 3
    c, S = f.c, Soft(T)
    s = Scene(c, T, 340, 208, 18, unit=11, radius=0.40)
    c.text(28, 40, "R2⁴SDF in 3D, clock by clock", 18, T.ink, weight=600)
    c.text(28, 62, "The same signal in the pipeline: every word moves by one place in every clock.", 13.5, T.ink2)
    c.text(28, 86, "Follow the two flags. Word 2A ends as zero, word D8 ends as the tower $X[27]$.", 13.5, T.ink, weight=500)
    f.counter(932, 47, [str(t) for t in range(N)], 28, T.ink, anchor="end")
    c.text(872, 47, "clock", 13.5, T.ink2, "end")
    floor(f, T, S, s)
    arches(f, T, S, s)
    flags(f, T, s)
    river(f, T, S, s, added, turned)
    lamps(f, T, S, s)
    for a in FOLLOW:
        marker(f, T, s, added, turned, a)
    chart(f, T, S, added)
    fates(f, T, S, added)
    return f


def floor(f, T, S, s):
    c = f.c
    y0, y1 = -0.5, 0.5
    x0, x1 = road(QUEUE + 0.6)[0], road(-TAIL - 0.5)[0]
    s.shadow(x0, y0, x1, y1, 8)
    for L, cols, deep in LOOPS:
        s.shadow(cols[0] - 0.5, 0.5, cols[-1] + 0.5, Y1 + max(deep, 1) - 0.45, 8)
    s.slab(x0, y0, x1, y1, h=7, top="#f6f8fc")
    for L, cols, deep in LOOPS:
        far = Y1 + max(deep, 1) - 0.45
        s.slab(cols[0] - 0.52, 0.5, cols[-1] + 0.52, far, h=7)
        if L > 2:
            s.on_side((cols[0] + cols[-1]) / 2, far, -20, f"{L} registers" if L > 32 else str(L), 12, T.ink2, "middle")
    line = [(x0, 0)]
    for L, cols, deep in LOOPS:
        line += [(cols[0], 0.0)] + [spot(p) for p in range(FIRST[NAMES.index("I") + LOOPS.index((L, cols, deep))] + 1, FIRST[LOOPS.index((L, cols, deep)) + 1] + 1)] + [(cols[-1], 0.0)]
    pts = [s.at(*p) for p in line + [(x1, 0)]]
    c.path("M" + "L".join(f"{num(x)} {num(y)}" for x, y in pts), None, S.track, 1.4, join="round")
    c.path(s.rings([spot(p) for p in range(1, N)] + [road(i) for i in range(1, QUEUE + 1)] + [road(-i) for i in range(1, TAIL + 1)]), "#f3f6fb", S.place_line, 0.9)
    c.path(s.rings([gate(q, o) for q in range(8) for o in (0, 1)], 0.55), "#ffffff", S.busy, 1.2)


def arc(s, q, n=26):
    (a, _), (b, _) = gate(q, 0), gate(q, 1)
    pts = [s.at(a + (b - a) * (1 - math.cos(math.pi * i / n)) / 2, 0.0, HIGH[q] * math.sin(math.pi * i / n)) for i in range(n + 1)]
    return "M" + "L".join(f"{num(x)} {num(y)}" for x, y in pts)


def arches(f, T, S, s):
    """An arch from the gate of the new word to the gate of the old one; it is dark while the level adds and subtracts."""
    c = f.c
    for q in range(8):
        d, L = arc(s, q), LOOPS[q][0]
        c.path(d, None, "#ffffff", 6, cap="round")
        c.path(d, None, "#c3cee0", 3.6, cap="round")
        f.open(f.cls(f.show(L, 2 * L, period=2 * L, own=0, soft=0.06)), 'opacity="0"')
        c.path(d, None, S.busy, 4.4, cap="round")
        f.close()


def lamps(f, T, S, s):
    """The keystone of every arch shows the bit of the clock that controls the level."""
    c = f.c
    for q in range(8):
        x, y = s.at((gate(q, 0)[0] + gate(q, 1)[0]) / 2, 0, HIGH[q])
        L = LOOPS[q][0]
        for v, fill, ink in (("0", S.unit, S.unit_ink), ("1", S.busy, "#ffffff")):
            if v == "1":
                f.open(f.cls(f.show(L, 2 * L, period=2 * L, own=0, soft=0.06)), 'opacity="0"')
            c.rect(x - 10, y - 8.5, 20, 17, fill, "#ffffff", 1.5, 5.5)
            c.ctext(x, y, v, 12, ink, 600)
        f.close()
        c.ctext(x, y - 18, ("level " if q < 2 else "") + NAMES[q], 12.5, T.ink, 500)


def flags(f, T, s):
    """The rotation between two levels: the flag shows the factor of the word that passes."""
    c = f.c
    for q in range(7):
        x = flag_place(q)
        (x0, y0), (x1, y1) = s.at(x, -0.42), s.at(x, -0.42, 30)
        kind = ("mj", "fixed", "mj", "general")[q % 4]
        rim = {"general": T.gen, "fixed": T.fix, "mj": T.mj}[kind]
        c.line(x0, y0, x1, y1, mix(rim, "#ffffff", 0.25), 1.6)
        c.circle(x1, y1, 6.8, T.bg, mix(rim, "#ffffff", 0.35), 1.4)
        c.path(f"M{num(x1 - 2.4)} {num(y1 - 2.4)}l4.8 4.8M{num(x1 - 2.4)} {num(y1 + 2.4)}l4.8 -4.8", None, mix(rim, "#ffffff", 0.25), 1.3, cap="round")

        def label(e):
            what = classify(e, N)
            if what == "one":
                return None
            text = "$-j$" if what == "mj" else str(e) if q == 3 else "$W_{16}$" if e == 16 else f"$W_{{16}}^{e // 16}$"
            fill, ink, line = {"general": (mix(T.gen, "#ffffff", 0.12), "#ffffff", None), "fixed": (mix(T.fix, "#ffffff", 0.15), T.ink, None),
                               "mj": (T.bg, T.ink, T.mj)}[what]
            return lambda: f.symbol(("flag", text), lambda: (c.rect(-12, -7.5, 24, 15, fill, line, 1.2, 7.5), c.ctext(0, 0, text, 10.5, ink, 600)))
        exps = [rotation_r24(q + 1, 8, a) for a in range(N)]
        made = {e: label(e) for e in sorted(set(exps))}
        period = N if q < 4 else 16
        leave = FIRST[q + 1]             # word a passes at clock a + leave
        assert all(exps[a] == exps[a % period] for a in range(N))
        f.strip(x1, y1, 27, 18, [made[exps[(t - leave) % N]] for t in range(period)], period=period)


def flag_place(q):
    return (gate(q, 1)[0] + gate(q + 1, 0)[0]) / 2


# ---------------------------------------------------------------- the words

def tint(S, a, done):
    """Colour of word a after a number of levels."""
    if done < 4:
        return mix(S.pale[a % 16], S.full[a % 16], 0.24 * done)
    return S.full[bitrev(a // 16, 4)] if done < 8 else DONE


def look(f, s, pictures):
    """Classes of a pillar that shows the words 0 to 255, one per clock: height with colour, and hand. pictures[a] = (value, colour)."""
    body = changes([(a, s.height(abs(v)), color) for a, (v, color) in enumerate(pictures)])
    hands, last = [], 0.0
    for a, (v, _) in enumerate(pictures):
        if abs(v) > 0.02:
            last = -math.degrees(cmath.phase(v))
        hands.append((a, round(last), 0.8 if abs(v) > 0.02 else 0.0))
    return (f.cls(f.track(body, lambda h, k: f"transform:translateY({num(-h)}px);fill:{k}", tol=0, timing="step-end")),
            f.cls(f.track(changes(hands), lambda a, k: f"transform:rotate({a}deg) scale({num(k)})", tol=0, timing="step-end")))


def stand(f, keep, classes, p, x=0.0, y=0.0):
    """A pillar at a place of the present group. Word 0 arrives at clock p."""
    c = f.c
    c.open(f'{f.at(p)} transform="translate({num(x)} {num(y)})" clip-path="url(#foot)"')
    c.open(f'class="{classes[0]}"')
    keep.shape(classes[1])
    c.close()
    c.close()


def river(f, T, S, s, added, turned):
    c, keep = f.c, Carrier(f, s)
    inside = [look(f, s, rows_of(q, S, added, turned)) for q in range(8)]
    sums = [look(f, s, [(complex(added[q + 1][a]), tint(S, a, q + 1)) for a in range(N)]) for q in range(8)]
    after = [look(f, s, [(complex(turned[q + 1][a]), tint(S, a, q + 1)) for a in range(N)]) for q in range(7)]
    queue = look(f, s, [(complex(turned[0][a]), tint(S, a, 0)) for a in range(N)])

    def step(p0, p1):
        """Class of a group that glides from one place to the next in every clock."""
        (a, b), (x, y) = s.at(*p0), s.at(*p1)
        return f.cls(f.trip([(0, 0, 0, None, "ease-in-out"), (1, x - a, y - b, None, "ease-in-out")], period=1, own=0)), a, b

    def one(p0, p1, classes, p, seen=None):
        cls, x, y = step(p0, p1)
        c.open(f'transform="translate({num(x)} {num(y)})"')
        c.open(f'class="{cls}"')
        if seen:
            f.open(f.cls(f.fade(seen, period=1, own=0)))
        stand(f, keep, classes, p)
        if seen:
            f.close()
        c.close()
        c.close()

    for i in range(QUEUE, 1, -1):        # word t + i - 1 stands i places in front of the gate
        one(road(i), road(i - 1), queue, 1 - i)
    for i in range(1, TAIL + 1):
        one(road(-i), road(-i - (1 if i < TAIL else 0.6)), sums[7], 255 + i, None if i < TAIL else [(0, 1), (0.6, 1), (0.95, 0)])
    # over the road: from the end of one loop through one or two gates into the next loop
    for q in range(-1, 8):
        stops, looks = [(0, *road(1))], [(0, queue)]
        if q >= 0:
            stops = [(0, *spot(FIRST[q + 1])), (tau(q) - 0.03, *gate(q, 1)), (tau(q) + 0.03, *gate(q, 1))]
            looks = [(0, inside[q]), (tau(q), sums[q])]
        if q < 7:
            if q >= 0:
                looks.append(((tau(q) + tau(q + 1)) / 2, after[q]))
            stops += [(tau(q + 1) - 0.03, *gate(q + 1, 0)), (tau(q + 1) + 0.03, *gate(q + 1, 0)), (1, *spot(FIRST[q + 1] + 1))]
            looks.append((tau(q + 1), inside[q + 1]))
        else:
            stops.append((1, *road(-1)))
        pts = [(t, *s.at(x, y)) for t, x, y in stops]
        c.open(f'class="{f.cls(f.trip([(t, x, y, None, "ease-in-out") for t, x, y in pts], period=1, own=0))}" transform="translate({num(pts[0][1])} {num(pts[0][2])})"')
        for (t0, classes), t1 in zip(looks, [t for t, _ in looks[1:]] + [1.0]):
            seen = [(0, 1)] if t0 == 0 else [(0, 0), (t0 - 0.001, 0), (t0, 1)]
            seen += [(t1, 1), (t1 + 0.001, 0)] if t1 < 1 else [(1, 1)]
            f.open(f.cls(f.fade(seen, period=1, own=0)), "" if t0 == 0 else 'opacity="0"')
            stand(f, keep, classes, FIRST[q + 1])
            f.close()
        c.close()
    # the loops
    for q, (L, cols, deep) in enumerate(LOOPS):
        def turn(i):
            p = FIRST[q] + (i + 1) * deep
            one(spot(p), spot(p + 1), inside[q], p)
        for i in range(1, len(cols) - 1, 2):
            turn(i)                      # beside the road, behind the columns
        for i in range(len(cols) if deep > 1 else 0):
            places = [FIRST[q] + i * deep + 1 + r for r in range(deep - 1)]
            cls, _, _ = step(spot(places[0]), spot(places[0] + 1))
            c.open(f'class="{cls}"')     # the words of a column move together
            for p in sorted(places, key=lambda p: spot(p)[1]):
                stand(f, keep, inside[q], p, *s.at(*spot(p)))
            c.close()
        for i in range(0, len(cols) - 1, 2):
            if deep:
                turn(i)                  # at the far end, in front of the columns


def rows_of(q, S, added, turned):
    """Loop q holds the word a with its old value, or with the difference if it was the second at the gate."""
    return [(complex(added[q + 1][a]), tint(S, a, q + 1)) if second(q, a) else (complex(turned[q][a]), tint(S, a, q)) for a in range(N)]


def marker(f, T, s, added, turned, a):
    """A word that carries a flag through the whole machine."""
    c = f.c

    def high(v):
        return s.height(abs(v))
    stops = []
    for p in range(N):                   # the clocks of the word: from place p to place p + 1
        q = next(q for q in range(8) if FIRST[q] <= p < FIRST[q + 1]) if p < 255 else 8
        if p == 0:
            here, value, legs = road(1), turned[0][a], []
        else:
            loop = next(i for i in range(8) if FIRST[i] < p <= FIRST[i + 1])
            here, legs = spot(p), []
            value = added[loop + 1][a] if second(loop, a) else turned[loop][a]
            if p == FIRST[loop + 1]:
                legs = [(tau(loop), gate(loop, 1), added[loop + 1][a])]
        stops.append((p, *s.at(*here, high(value)), None, "ease-in-out"))
        for t, g, v in legs:
            stops += [(p + t - 0.02, *s.at(*g, high(value)), None, "linear"), (p + t + 0.02, *s.at(*g, high(v)), None, "ease-in-out")]
            value = v
        if p in FIRST[:8]:
            v = added[q + 1][a] if second(q, a) else value
            stops += [(p + tau(q) - 0.02, *s.at(*gate(q, 0), high(value)), None, "linear"), (p + tau(q) + 0.02, *s.at(*gate(q, 0), high(v)), None, "ease-in-out")]
    end = s.at(*road(-1), high(added[8][a]))
    stops = [(t, x, y, 0 if t == 0 else 1 if i == 1 else o, how) for i, (t, x, y, o, how) in enumerate(stops)]
    stops += [(255.92, *end, 1, "linear"), (256, *end, 0, "linear")]
    c.open(f'class="{f.cls(f.trip(stops))}" {f.at(a)}')
    c.path("M0 -4L-5 -11H5Z", T.ink)
    c.rect(-14, -28, 28, 18, T.ink, "#ffffff", 1.4, 9)
    c.ctext(0, -19, hexa(a), 12.5, "#ffffff", 600)
    c.close()


def chart(f, T, S, added):
    """The spectrum, and a pointer to the word that leaves in this clock."""
    c = f.c
    x0, step, y0 = 604, 1.28, 176
    c.text(x0 - 4, 90, "the spectrum $|X[k]|$", 13, T.ink2)
    c.line(x0 - 4, y0, x0 + N * step, y0, T.edge, 1)
    for a in range(N):
        k, h = bitrev(a, 8), 4.4 * abs(added[8][a])
        X = x0 + (k + 0.5) * step
        if h > 0.1:
            c.rect(X - 1.8, y0 - h, 3.6, h, S.busy, None, 0, 1.2)
            c.ctext(X, y0 + 22, str(k), 11.5, T.ink, 600)
    points = [(a, x0 + (bitrev(a, 8) + 0.5) * step, y0 + 4) for a in range(N)]
    f.open(f.cls(f.move(points, tol=0, own=255, timing="step-end")))
    c.path("M0 0L-4.5 8H4.5Z", T.gen)
    f.close()
    c.text(x0 - 4, y0 + 42, "the word that leaves now", 13, T.gen_d)


def fates(f, T, S, added):
    """The size of the two words with a flag after every level."""
    c = f.c
    step, unit, base = 41, 5.0, 616
    c.text(46, 520, "the size of the two words after every level", 13, T.ink2)
    for x0, a in ((96, FOLLOW[0]), (560, FOLLOW[1])):
        c.rect(x0 - 50, base - 18, 28, 18, T.ink, None, 0, 9)
        c.ctext(x0 - 36, base - 9, hexa(a), 12.5, "#ffffff", 600)
        c.line(x0 - 10, base, x0 + 8 * step + 32, base, T.edge, 1)
        # the levels change the word at the first gate if its bit is 1, else at the second gate
        when = [0.02] + [FIRST[q + (0 if second(q, a) else 1)] + tau(q) for q in range(8)] + [N]
        for q in range(9):
            v = abs(added[q][a])
            x, h = x0 + q * step, 2 + unit * v
            color = tint(S, a, q)
            c.rect(x, base - h, 22, h, color, mix(color, T.bf, 0.2), 0.8, 2)
            c.ctext(x + 11, base + 12, f"{v:.1f}" if v > 1e-6 else "0", 11.5, T.ink2)
            f.open(f.cls(f.show(when[q] + 0.02, when[q + 1] - 0.02, soft=0.03)), f'{f.at(a)} opacity="0"')
            c.rect(x - 4, base - h - 4, 30, h + 24, None, T.ink, 1.8, 6)
            f.close()
            c.ctext(x + 11, base + 31, "$x[n]$" if q == 0 else NAMES[q - 1], 12, T.ink2)

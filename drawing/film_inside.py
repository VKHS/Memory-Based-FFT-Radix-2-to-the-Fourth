"""One clock of the memory-based radix-2^4 processor in slow motion: the sixteen words inside the open butterfly.

Every word is an arrow, and every arrow is the sum of its two tones, drawn in two colours. At each level the arrows of
two words are put tip to tail, for the sum and for the difference. The values are those of clock 10 of film_land.
"""
import cmath
import math

from models.flowgraph import INSIDE, bitrev, classify
from models.values import TONES, memory_path, signal, tone

from .film import Film, Soft, smooth
from .svgkit import num, text_width
from .theme import mix

CLOCK, RAD = 10, 17                      # the clock that is shown, radius of a dial
X = (104, 292, 480, 668, 842)            # recalled, behind level I, II, III, IV
TOP, LANE = 176, 37
Y = [TOP + LANE * m for m in range(16)]
STEPS, SECONDS = 16, 2.4
FLY = (1.0, 4.0, 7.0, 10.0)              # the arrows leave for level I, II, III, IV
ADD = (1.85, 4.85, 7.85, 10.85)          # they stand tip to tail
SUM = (2.45, 5.45, 8.45, 11.45)          # the results are drawn
TURN = (3.1, 6.1, 9.1, 12.1)             # -j, W16, -j, twiddle
END = 13.6                               # the next clock edge
HALF = math.sqrt(0.5)
STATE = (("recalled", None), ("I", "-j"), ("II", "W16"), ("III", "-j again"), ("IV", "twiddle"))
NAMES = ("I", "II", "III", "IV")
INK = ("#1f86c1", "#9634b1")             # the first tone and the second tone


def angle(v):
    """Angle on the screen in degrees."""
    return -math.degrees(cmath.phase(v)) if abs(v) > 1e-9 else 0.0


def step(v, unit):
    """The arrow of a value as a step on the screen."""
    return v.real * unit, -v.imag * unit


def arrow(c, L, color, sw=2.4):
    """An arrow of L pixels along the x axis."""
    h = min(7.5, 0.6 * L + 1.0)
    c.path(f"M0 0H{num(max(0.1, L - h * 0.7))}", None, color, sw, cap="round")
    c.path(f"M{num(L)} 0L{num(L - h)} {num(-h * 0.46)}L{num(L - h * 0.72)} 0L{num(L - h)} {num(h * 0.46)}Z", color)


def bend(x0, y0, x1, y1, n=8):
    """The way from one dial to the next."""
    return [(i / n, x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * smooth(min(1, max(0, (i / n - 0.2) / 0.6)))) for i in range(n + 1)]


def draw(T):
    row = memory_path(signal())[CLOCK]
    parts = [{q: [complex(z) for z in u] for q, u in memory_path(tone(*t))[CLOCK]["values"].items()} for t in TONES]
    whole = {q: [complex(z) for z in u] for q, u in row["values"].items()}
    longest = [max(sum(abs(p[name][m]) for p in parts) for m in range(16)) for name, _ in STATE]
    units = [0.93 * RAD / v for v in longest]                      # pixels for the size 1: the longest arrow fills its dial
    f = Film(T, 846, "One clock in slow motion",
             "Film. Sixteen words pass the four levels of the open butterfly. Every word is drawn as a blue arrow for the tone at k = 27 and a purple "
             "arrow for the tone at k = 70, tip to tail. Level I separates the colours, level II leaves eight arrows, level III four, level IV two.",
             STEPS, SECONDS, start=14.95, unit="step", active=14, still=14.95)
    f.digits = 3
    c, S = f.c, Soft(T)
    c.text(28, 40, "One clock in slow motion", 18, T.ink, weight=600)
    legend(c, T)
    story(f, T, row, whole)
    edge(f, T, S)
    wires(f, S)
    dials(f, T, S, whole, parts, row, units)
    flying(f, parts, units)
    turns(f, T, row)
    energy(f, T, S, whole, parts)
    return f


def legend(c, T):
    x = 932
    for (k, *_), color in reversed(list(zip(TONES, INK))):
        x -= c.text(x, 40, f"tone $k={k}$", 13.5, T.ink2, "end") + 34
        c.open(f'transform="translate({num(x)} 35.5)"')
        arrow(c, 26, color, 3)
        c.close()
        x -= 18
    c.text(x, 40, f"clock {CLOCK} of the transform", 13.5, T.ink2, "end")


def story(f, T, row, whole):
    left = [row["exp"][m] for m in range(16) if abs(whole["IV"][m]) > 1e-9]
    lines = [(STEPS - 0.45, 17.0, "Sixteen words leave sixteen banks. Every word is a sum of two tones, here two arrows tip to tail."),
             (1.0, 3.0, "Level I adds and subtracts words that are 8 lines apart. In the upper half the blue arrows cancel, in the lower half the purple ones."),
             (3.0, 4.0, "$-j$ turns four words by a quarter of a circle. It is only a swap and a sign."),
             (4.0, 6.0, "Level II, words that are 4 lines apart: arrows in the same direction add up, opposite arrows cancel. Eight words are left."),
             (6.0, 7.0, "The powers of $W_{16}$ turn them by multiples of 22.5°. This is the only place with such angles."),
             (7.0, 9.0, "Level III, words that are 2 lines apart: four words are left."),
             (9.0, 10.0, "$-j$ again: a quarter of a circle for every fourth word."),
             (10.0, 12.0, "Level IV, neighbours: only two words are left, one for each tone."),
             (12.0, 13.0, f"The twiddle factors turn them by {left[0]}/256 and by {left[1]}/256 of a circle."),
             (13.0, STEPS - 0.45, "The next clock edge: all sixteen words are back at the addresses they came from.")]
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.02, off - 0.02, soft=0.03, own=0)), 'opacity="0"')
        f.c.text(28, 66, text, 13.5, T.ink)
        f.close()


def edge(f, T, S):
    """The clock signal from one rising edge to the next, with the present moment."""
    c = f.c
    y0, y1 = 116, 92
    x0, x1 = X[0] - 44, X[4] + 60
    mid = (x0 + x1) / 2
    c.path(f"M{x0 - 14} {y0}H{x0}V{y1}H{mid}V{y0}H{x1}V{y1}H{x1 + 22}", None, S.busy, 1.8, join="round")
    c.text(x0 - 20, y0 + 1, "clk", 13, T.ink2, "end")
    for x in (x0, x1):
        c.path(f"M{x} {y1 + 6}l-4.5 8h9Z", S.busy)
    names = [("recall", X[0]), ("level I", X[1] - 72), ("$-j$", X[1]), ("level II", X[2] - 72), ("$W_{16}$", X[2]), ("level III", X[3] - 72), ("$-j$", X[3]),
             ("level IV", X[4] - 72), ("twiddle", X[4])]
    for text, x in names:
        c.ctext(x, y0 + 16, text, 12.5, T.ink2)
    pts = [(0, x0, 0), (0.3, X[0], 0)]
    for q in range(4):
        pts += [(FLY[q] + 0.1, X[q], 0), (ADD[q], X[q + 1] - 72, 0), (SUM[q] + 0.1, X[q + 1] - 72, 0), (TURN[q], X[q + 1], 0)]
    pts += [(TURN[3] + 0.8, X[4], 0), (END, x1, 0), (STEPS - 0.6, x1, 0)]
    f.open(f.cls(f.flight(pts, [(0, 1), (STEPS - 0.8, 1), (STEPS - 0.6, 0), (STEPS - 0.2, 0), (STEPS, 1)], tol=0.1, own=0)))
    c.line(0, y1 - 8, 0, y0 + 5, T.gen, 2.2, cap="round")
    c.circle(0, y1 - 8, 4.5, T.gen)
    f.close()


def wires(f, S):
    """The butterflies of the four levels."""
    c = f.c
    for q in range(4):
        d = 8 >> q
        x0, x1 = X[q] + RAD, X[q + 1] - RAD
        a, b = x0 + 0.2 * (x1 - x0), x1 - 0.2 * (x1 - x0)
        xm = (a + b) / 2
        lines = "".join(f"M{x0} {y}H{x1}" for y in Y)
        for m in range(16):
            if not m & d:
                for p, r in ((m, m + d), (m + d, m)):
                    lines += f"M{num(a)} {Y[p]}C{num(xm)} {Y[p]} {num(xm)} {Y[r]} {num(b)} {Y[r]}"
        c.path(lines, None, S.track, 1.3, join="round")
        f.open(f.cls(f.show(FLY[q], SUM[q] + 0.3, soft=0.12, own=0)), 'opacity="0"')
        c.path(lines, None, "#9fb0cb", 1.9, join="round")
        f.close()
        for m in range(16):              # the sign with which the lower word enters
            plus = not m & d
            c.circle(x1 - 10, Y[m], 6.6, S.busy if plus else "#ffffff", S.busy, 1.3)
            c.ctext(x1 - 10, Y[m] - 0.3, "+" if plus else "−", 12, "#ffffff" if plus else S.busy, 600)


def chain(values, unit, x=0.0, y=0.0):
    """Start points of arrows that are put tip to tail."""
    out = []
    for z in values:
        out.append((x, y))
        dx, dy = step(z, unit)
        x, y = x + dx, y + dy
    return out


def dials(f, T, S, whole, parts, row, units):
    c = f.c
    for q, (name, turned) in enumerate(STATE):
        for m in range(16):
            x, y = X[q], Y[m]
            on = 0.05 if q == 0 else SUM[q - 1]
            k0 = bitrev(m, 4)
            z = whole[name][m]
            live = abs(z) > 1e-9
            rim = S.line[CLOCK] if q < 4 else mix(S.full[k0], T.bf, 0.15)
            c.circle(x, y, RAD, "#ffffff", S.place_line, 1.1)
            f.open(f.cls(f.fade([(0, 0), (on, 0), (on + 0.25, 1), (STEPS - 0.7, 1), (STEPS - 0.3, 0)], own=0)), 'opacity="0"')
            c.circle(x, y, RAD, mix(S.pale[CLOCK], "#ffffff", 0.45 if live else 0.8) if q < 4 else mix(S.full[k0], "#ffffff", 0.55 if live else 0.86), rim, 1.5)
            c.circle(x, y, 1.9, T.ink3 if not live else T.ink)
            f.close()
            if not live:
                continue
            turn = 0.0
            if q:
                turn = (angle(whole[turned][m]) - angle(z)) % 360
                turn = 0.0 if turn > 359.9 else turn
            pts = [(0, 0.0, 0.0), (on, 0.0, 0.0), (on + 0.3, 0.0, 1.0)]
            if q:
                pts += [(TURN[q - 1], 0.0, 1.0), (TURN[q - 1] + 0.65, turn, 1.0)]
            pts += [(STEPS - 0.7, turn, 1.0), (STEPS - 0.3, turn, 0.0)]
            c.open(f'transform="translate({num(x)} {num(y)})"')
            f.open(f.cls(f.track(pts, lambda a, o: f"transform:rotate({a:.1f}deg);opacity:{num(o)}", tol=0, own=0)), 'opacity="0"')
            values = [p[name][m] for p in parts]
            for z, color, (dx, dy) in zip(values, INK, chain(values, units[q])):
                if abs(z) > 1e-9:
                    c.open(f'transform="translate({num(dx)} {num(dy)}) rotate({angle(z):.1f})"')
                    arrow(c, abs(z) * units[q], color)
                    c.close()
            f.close()
            c.close()
    for m, a in enumerate(row["addr"]):
        c.text(X[0] - RAD - 8, Y[m] + 4.6, f"$x[{a}]$", 13, T.ink, "end")
        strong = abs(whole["IV"][m]) > 1e-9
        c.text(X[4] + RAD + 7, Y[m] + (13 if m else 4.6), f"$A[{bitrev(m, 4)},{CLOCK}]$", 13, T.ink if strong else T.ink3)


def flying(f, parts, units):
    """Copies of the arrows on their way into the sum and into the difference, where they stand tip to tail."""
    c = f.c
    for q in range(4):
        src = STATE[q][1] or STATE[q][0]
        d, u0, u1 = 8 >> q, units[q], units[q + 1] * HALF
        for out in range(16):
            a, b = out & ~d, out | d
            sign = 1 if out == a else -1
            order = sorted(range(2), key=lambda p: abs(parts[p][src][a] + sign * parts[p][src][b]))   # the arrows that cancel come first
            x, y = X[q + 1], Y[out]
            for p in order:
                total = abs(parts[p][src][a] + sign * parts[p][src][b])
                for m, s in ((a, 1), (b, sign)):
                    z = parts[p][src][m]
                    if abs(z) < 1e-9:
                        continue
                    x0, y0 = chain([part[src][m] for part in parts], u0, X[q], Y[m])[p]
                    t0, t1 = FLY[q] + 0.1, ADD[q]
                    pts = []
                    for u, px, py in bend(x0, y0, x, y, 10):
                        flip = 180 * smooth(min(1, max(0, (u - 0.55) / 0.35))) if s < 0 else 0
                        pts.append((t0 + (t1 - t0) * u, px, py, angle(z) + flip, 1 - (1 - u1 / u0) * u))
                    way = f.track(pts, lambda X_, Y_, r, k: f"transform:translate({X_:.1f}px,{Y_:.1f}px) rotate({r:.1f}deg) scale({k:.3f})", tol=0.05, own=0)
                    gone = SUM[q] - 0.1 if total < 1e-9 else SUM[q] + 0.2
                    fade = f.fade([(0, 0), (t0, 0), (t0 + 0.05, 1), (gone, 1), (gone + 0.2, 0)], own=0)
                    f.open(f.cls(way, fade), 'opacity="0"')
                    arrow(c, abs(z) * u0, INK[p])
                    f.close()
                    dx, dy = step(s * z, u1)
                    x, y = x + dx, y + dy


def turns(f, T, row):
    """The rotations behind the levels."""
    c = f.c
    for q in range(4):
        for m in range(16):
            e = int(INSIDE[q][m]) * 16 if q < 3 else row["exp"][m]
            if not e:
                continue
            kind = classify(e, 256)
            fill, ink, line = {"general": (mix(T.gen, "#ffffff", 0.12), "#ffffff", None), "fixed": (mix(T.fix, "#ffffff", 0.15), T.ink, None), "mj": (T.bg, T.ink, T.mj)}[kind]
            label = ("$-j$" if kind == "mj" else "$W_{16}$" if e == 16 else f"$W_{{16}}^{e // 16}$") if q < 3 else str(e)
            w = max(24, text_width(label, 11, 600) + 10)
            x, y = X[q + 1] + RAD + 5 + w / 2, Y[m] - (9 if q == 3 else 11.5)
            c.rect(x - w / 2, y - 7.5, w, 15, fill, line, 1.2, 7.5, opacity=0.5)
            c.ctext(x, y, label, 11, ink, 600)
            f.open(f.cls(f.show(TURN[q] - 0.1, TURN[q] + 0.9, soft=0.12, own=0)), 'opacity="0"')
            c.rect(x - w / 2 - 1.5, y - 9, w + 3, 18, fill, line, 1.7, 9)
            c.ctext(x, y, label, 11.5, ink, 600)
            f.close()


def energy(f, T, S, whole, parts):
    """The energy of the sixteen words: always the same length, in fewer and fewer pieces."""
    c = f.c
    y, wide = Y[15] + 44, 140
    c.text(28, y + 42, "Every column of dials has its own scale. The bars show the energy of the sixteen words. They are equally long: the sum never changes.", 12.5, T.ink3)
    for q, (name, _) in enumerate(STATE):
        size = [abs(z) ** 2 for z in whole[name]]
        total = sum(size)
        x0 = x = (28, X[1] - wide / 2, X[2] - wide / 2, X[3] - wide / 2, 932 - wide)[q]
        c.rect(x - 1, y - 8, wide + 2, 16, "#ffffff", S.place_line, 1, 4)
        on = 0.05 if q == 0 else SUM[q - 1]
        f.open(f.cls(f.fade([(0, 0), (on, 0), (on + 0.35, 1), (STEPS - 0.7, 1), (STEPS - 0.3, 0)], own=0)), 'opacity="0"')
        count = 0
        for m, p in enumerate(size):
            if p / total < 1e-9:
                continue
            count += 1
            w = wide * p / total
            mixed = min(abs(part[name][m]) for part in parts) > 1e-9
            color = "#8f9dbb" if mixed else mix(INK[max((0, 1), key=lambda i: abs(parts[i][name][m]))], "#ffffff", 0.2)
            c.rect(x + 0.5, y - 6.5, max(0.8, w - 1), 13, color, None, 0, 2.5)
            x += w
        c.ctext(x0 + wide / 2, y + 20, f"in {count} words", 12.5, T.ink2)
        f.close()

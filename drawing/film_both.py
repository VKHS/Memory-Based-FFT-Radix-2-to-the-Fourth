"""Film: stage 1 of R16SDF and the first four levels of R2^4SDF on the same clock, with the sixteen words of one butterfly in colour.

Both have 240 registers. The closed butterfly works for the sixteen words in one clock, the four
levels work for them in nineteen clocks.
"""
from models.flowgraph import bitrev

from .fig_spread import LINES, N0, additions, level_clocks
from .film import Film, Soft, Track, W, coil_height
from .film_sdf import PITCH, R, STEP, Stage, crossings, curve, glide, path
from .parts import hexa
from .svgkit import num
from .theme import mix

LOOP, SECONDS = 512, 0.18                # two transforms of a running stream
Y16, Y2, XIN = 224, 544, 30
MEET = 240 + N0                          # clock in which the closed butterfly works for the coloured words
CELLS = 64                               # additions of one radix-16 butterfly


def stages():
    r16 = [Stage(16, 16, [58 + 38.4 * j for j in range(16)], 2, coil_height(2, PITCH, 16 * STEP), "one radix-16 butterfly, 64 adders")]
    r2, x = [], 58
    for s, columns in enumerate((10, 6, 4, 2)):
        L = 128 >> s
        x1 = x + 20 + (columns - 1) * PITCH
        r2.append(Stage(2, L, [x, x1], columns, coil_height(columns, PITCH, L * STEP), ("level I, 2 adders", "level II, 2", "III, 2", "IV, 2")[s]))
        x = x1 + 41
    return r16, r2


def draw(T):
    S = Soft(T)
    f = Film(T, 700, "Radix 16 and radix 2^4 on the same clock",
             "Film. Stage 1 of both pipelines in the same stream. Sixteen words of one butterfly are coloured. In R16SDF they meet in clock 250; in "
             "R2^4SDF they meet in pairs in 32 small butterflies between the clocks 138 and 474. A bar counts the 64 additions.",
             LOOP, SECONDS, start=112, still=250.5)
    f.digits = 3
    c = f.c
    c.text(28, 40, "Radix 16 and radix 2⁴ on the same clock", 18, T.ink, weight=600)
    c.text(28, 62, f"Coloured: the sixteen words $x[{N0}],\\,x[{N0 + 16}],\\,\\dots,\\,x[{N0 + 240}]$ of one butterfly. All other words of the stream are empty circles.", 13.5, T.ink2)
    f.counter(932, 47, [str(t) for t in range(LOOP)], 28, T.ink, anchor="end")
    c.text(866, 47, "clock", 13.5, T.ink2, "end")
    r16, r2 = stages()
    row(f, T, S, r16, Y16, 16, {MEET: CELLS}, "Radix 16")
    c.line(28, 298, W - 28, 298, T.hair, 1)
    row(f, T, S, r2, Y2, 2, additions(), "Radix 2⁴")
    marks(f, T, S)
    return f


def clocks_of(q, radix):
    """Clocks in which butterfly q works for the coloured words."""
    return {MEET} if radix == 16 else {level_clocks(a)[q] for a in LINES}


def stream(f, T, S, stage, y0):
    """The registers of a running stream: every one always holds a word. All of them move on by one register per clock."""
    c = f.c
    go = [(0, 0.5), (0.12, 0.5), (0.32, 0.27), (0.5, 0.0), (0.68, -0.27), (0.88, -0.5), (1, -0.5)]
    look = f.cls(f.track(go, lambda v: f"stroke-dashoffset:{v:.2f}px", period=1.0, own=0, tol=0))
    for st in stage:
        for x0, x1 in zip(st.ports, st.ports[1:]):
            tr = Track()
            tr.add(curve(st, x0, x1, y0))
            for color, width in (("#c3cddd", 2 * R), ("#f4f7fb", 2 * R - 1.9)):
                c.path(tr.d(), None, color, width, cap="round", extra=f' class="{look}" pathLength="{st.length}" stroke-dasharray="0 1" stroke-dashoffset="0.5"')


def row(f, T, S, stage, y0, radix, adds, name):
    c = f.c
    tr, places, gates = path(stage, y0, XIN, 676)
    c.path(f"M{XIN} {y0}H676", None, S.track, 1.4)
    stream(f, T, S, stage, y0)
    yb = y0 + 17
    for q, st in enumerate(stage):
        x0, x1 = st.ports[0] - 12, st.ports[-1] + 12
        legs = "".join(f"M{x:g} {y0 + 4}V{yb}" for x in st.ports)
        period = st.radix * st.length
        c.path(legs, None, S.track, 1.4)
        c.rect(x0, yb, x1 - x0, 23, S.unit, None, 0, 7)
        # light: it works for any words of the stream; dark: it works for the coloured ones
        f.open(f.cls(f.show(period - st.length + 0.2, period - 0.1, period=period, own=0)), 'opacity="0"')
        c.path(legs, None, "#b4bfd5", 1.8, cap="round")
        c.rect(x0, yb, x1 - x0, 23, "#b4bfd5", None, 0, 7)
        f.close()
        pts = [(0, 0)]
        for t in sorted(clocks_of(q, radix)):
            pts += [(t - 0.4, 0), (t + 0.3, 1), (t + 2.4, 1), (t + 3.4, 0)]
        f.open(f.cls(f.fade(pts, own=0)), 'opacity="0"')
        c.path(legs, None, S.busy, 2.4, cap="round")
        c.rect(x0, yb, x1 - x0, 23, S.busy, None, 0, 7)
        if radix == 2:
            for x, sign in zip(st.ports, "−+"):
                c.ctext(x, yb + 11.5, sign, 14, "#ffffff", 600)
        f.close()
        c.ctext((x0 + x1) / 2, yb + 37, st.label, 13, S.unit_ink, 500)
        for x in st.ports:
            c.circle(x, y0, 2.2, "#9aa7bd")
        if radix == 2:
            c.ctext((st.ports[0] + st.ports[1]) / 2, y0 - st.size - 15, str(st.length), 13, S.unit_ink, 600)
    way = f.cls(f.move(glide(tr, places, gates), tol=0.35), f.fade([(0, 0), (0.6, 1), (240.6, 1), (240.98, 0)]))
    for a in LINES:
        colored(f, T, S, stage, a, way, tr, places, radix)
    c.text(22, y0 - 13, "$x[n]$", 13, T.ink2)
    score(f, T, S, adds, name, 716, y0 - 106 if radix == 16 else y0 - 170, radix)


def colored(f, T, S, stage, a, way, tr, places, radix):
    c = f.c
    when = crossings(stage, a)
    k0 = a // 16 if radix == 16 else bitrev(a // 16, 4)
    age = int((f.still - a) % LOOP)
    x, y = tr.at(places[min(age, 241)])
    c.open(f'class="{way}" {f.at(a)} transform="translate({num(x)} {num(y)})"' + ("" if 0 < age < 241 else ' opacity="0"'))
    pulse = []
    for w in when:
        pulse += [(w - 1.6, 1.0), (w, 1.4), (w + 3, 1.0)]
    merged = [pulse[0]]
    for p in pulse[1:]:                  # levels that follow each other within a few clocks share one pulse
        if p[0] > merged[-1][0]:
            merged.append(p)
        elif p[1] > merged[-1][1]:
            merged[-1] = (merged[-1][0], p[1])
    f.open(f.cls(f.track(merged, lambda s: f"transform:scale({s:.2f})", tol=0)))
    shades = [(0, S.pale[N0])] + [(w, mix(S.pale[N0], S.full[N0], v)) for w, v in zip(when[:-1], (0.3, 0.55, 0.8))] + [(when[-1], S.full[k0])]
    c.add(f'<circle r="{R + 0.6}" class="{f.cls(f.paint(shades, timing="step-end"))}" fill="{S.pale[N0]}" stroke="{T.bf}" stroke-opacity=".45" stroke-width="1.1"/>')
    f.number(hexa(a), 9)
    f.close()
    c.close()


def score(f, T, S, adds, name, xb, yc, radix):
    """The additions for the coloured words, counted."""
    c = f.c
    c.text(xb, yc, name, 15.5, T.ink, weight=600)
    c.text(xb, yc + 21, "additions for the coloured words", 13, T.ink2)
    c.path("".join(f"M{xb + (i % 16) * 11.2:g} {yc + 32 + (i // 16) * 11.2:g}h9.2v9.2h-9.2z" for i in range(CELLS)), S.unit)
    total, edges = 0, [(0, 0)]
    for t in sorted(adds):
        f.open(f.cls(f.fade([(0, 0), (t + 0.4, 0), (t + 0.9, 1), (LOOP - 6, 1), (LOOP - 5, 0)], own=0)), 'opacity="0"')
        c.path("".join(f"M{xb + (i % 16) * 11.2:g} {yc + 32 + (i // 16) * 11.2:g}h9.2v9.2h-9.2z" for i in range(total, total + adds[t])), mix(T.data[8], "#ffffff", 0.35))
        f.close()
        total += adds[t]
        edges.append((t + 0.5, total))
    edges.append((LOOP - 5, 0))
    f.strip(xb + 197, yc + 54, 40, 30, *numbers(f, T, edges))
    lines = [(0, MEET, "the first words wait"), (MEET, MEET + 24, f"all {CELLS} in one clock"), (MEET + 24, LOOP - 5, f"done since clock {MEET}")] if radix == 16 else \
            [(0, min(adds), "the first words wait"), (min(adds), max(adds), "two for each small butterfly"), (max(adds), LOOP - 5, f"done since clock {max(adds)}")]
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.6, off + 0.4, own=0, soft=0.4)), 'opacity="0"')
        c.text(xb, yc + 97, text, 13, T.ink)
        f.close()


def numbers(f, T, edges):
    """Pictures of the counter for Film.strip, one for each half clock."""
    out, value, marks_ = [], 0, dict(edges)
    made = {v: (lambda v: lambda: f.number(v, 24))(v) for v in {e[1] for e in edges}}
    for h in range(2 * LOOP):
        value = marks_.get(h / 2, value)
        out.append(made[value])
    return out, LOOP, 0, 0.5


def marks(f, T, S):
    """Clocks 0 to 511 with the work for the coloured words."""
    c = f.c
    x0, step, y = 112, 1.6, 646
    c.line(28, y - 28, W - 28, y - 28, T.hair, 1)
    for yy, name, work in ((y, "radix 16", {MEET: CELLS}), (y + 19, "radix 2⁴", additions())):
        c.text(x0 - 12, yy + 4.5, name, 13, T.ink2, "end")
        c.rect(x0, yy - 6.5, LOOP * step, 13, S.unit, None, 0, 4)
        for t in work:
            c.rect(x0 + t * step - 0.6, yy - 6.5, step + 1.6, 13, S.busy, None, 0, 1.4)
    for t in range(0, LOOP + 1, 64):
        c.text(x0 + t * step, y + 43, str(t), 12, T.ink2, "middle")
    f.open(f.cls(f.move([(0, x0, 0), (LOOP, x0 + LOOP * step, 0)], tol=0, own=0)))
    c.line(0, y - 13, 0, y + 29, T.gen, 2, cap="round")
    c.circle(0, y - 13, 4, T.gen)
    f.close()

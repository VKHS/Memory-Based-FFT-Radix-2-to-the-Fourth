"""The control of the memory-based radix-2^4 processor: a counter of five bits.

The five bits stand above the parts that they control. The first one is the stage. The other four are the number b
of the butterfly; each of them switches one layer of the read rotator, which turns the lanes by 8, 4, 2 or 1.
Addresses, slots and exponents come from models.values.memory_path.
"""
import math

from models.flowgraph import classify
from models.values import memory_path, signal

from .film import Film, Soft
from .film_land import CLOCKS, DONE, N, cell, digit, floor, pill, rest, ruler
from .iso import Scene
from .parts import hexa
from .svgkit import num
from .theme import mix

WAIT, SECONDS = 2.0, 2.6
LAYERS = ((17.0, 19.4, 8), (19.9, 21.7, 4), (22.2, 23.6, 2), (24.1, 25.2, 1))      # begin and end on the floor, lanes to turn
WHEN = ((0.18, 0.28), (0.31, 0.39), (0.42, 0.49), (0.515, 0.57))                  # the words pass the layers
OUT, PORT = 0.08, 0.17                   # a word leaves its place and reaches the first layer
SLOTS, BOX, TIMES, END = 25.75, (26.55, 28.55), 30.0, 30.9
IN, WORK, AWAY, FACTOR, BACK, HOME = 0.645, (0.655, 0.745), 0.75, 0.80, 0.84, 0.985
LAMPS = ((8.0, "stage"), (18.2, "$b_3$"), (20.8, "$b_2$"), (22.9, "$b_1$"), (24.7, "$b_0$"))


def draw(T):
    path = memory_path(signal())
    f = Film(T, 676, "Five bits control the processor",
             "Film. A counter of five bits runs from 0 to 31. The first bit is the stage. Each of the other four bits switches one layer of the "
             "read rotator. In every clock sixteen words leave sixteen banks and arrive in the order of the butterfly's legs.",
             CLOCKS + WAIT, SECONDS, start=CLOCKS + WAIT - 0.5, active=CLOCKS, still=10.4)
    c, S = f.c, Soft(T)
    s = Scene(c, T, 368, 176, 18.2, radius=0.42)
    c.text(28, 40, "Five bits control the processor", 18, T.ink, weight=600)
    c.text(28, 62, "One counter makes all addresses, all switch positions and all twiddle exponents.", 13.5, T.ink2)
    f.counter(932, 47, [str(t) for t in range(CLOCKS)] + [""], 28, T.ink, period=f.clocks, anchor="end", every=1.0)
    c.text(892, 47, "clock", 13.5, T.ink2, "end")
    for on, off, text in ((0, 16, "Stage 1: every bank opens a different row, so the sixteen places lie on a diagonal."), (16, 32, "Stage 2: all banks open the same row."),
                          (32, f.clocks, "The next 256 samples are loaded.")):
        f.open(f.cls(f.show(on + 0.03, off - 0.03, soft=0.03, own=0)), 'opacity="0"')
        c.text(28, 88, text, 13.5, T.ink, weight=500)
        f.close()
    panel(f, T)
    floor(f, T, S, s)
    machine(f, T, S, s)
    lamps(f, T, S, s)

    def state(a, q, y):
        coin(f, s, (S.pale[a % 16], S.full[digit(a // 16)], DONE)[q], S.line[a % 16] if q == 0 else None, y)
        f.number(hexa(a), 8.6, None, 0, y - s.height(0.12))
    rest(f, s, path, state, lambda a: (CLOCKS + 0.9 + 0.05 * (a // 16), CLOCKS + 0.95 + 0.05 * (a // 16)), OUT, HOME)
    words(f, T, S, s, path, 0)
    box(f, T, S, s)
    factors(f, T, s, path)
    words(f, T, S, s, path, 1)
    ruler(f, T, S, 84, 602)
    return f


def lanes(j, b):
    """The lane of the word from bank j in front of the rotator and behind each of its layers."""
    out = [j]
    for q, (_, _, turn) in zip((3, 2, 1, 0), LAYERS):
        out.append((out[-1] - turn) % 16 if b >> q & 1 else out[-1])
    return out


def bit_track(q, soft=0.03):
    """Visibility of something that is there when bit q of the counter is 1 (q = 4 is the stage)."""
    pts = [(0, 0)]
    for t in range(CLOCKS):
        a, b = (t >> q) & 1, ((t + 1) >> q) & 1 if t < CLOCKS - 1 else 0
        if a != b:
            pts += [(t + 1 - soft, a), (t + 1 + soft, b)]
    return pts


def panel(f, T):
    """The control word of the present clock, written as formulas."""
    c = f.c
    x, y = 626, 92
    c.rect(x, y, 306, 96, "#ffffff", "#dbe2ee", 1.1, 10)
    for i, text in enumerate(("row in bank $j$", "turn of the lanes", "twiddle exponent")):
        c.text(x + 16, y + 26 + 26 * i, text, 13, T.ink2)
    for t in range(CLOCKS):
        stage, b = divmod(t, 16)
        f.open(f.cls(f.show(t + 0.01, t + 0.99, soft=0.02, own=0)), 'opacity="0"')
        right = [f"$(j-{b})\\,\\mathrm{{mod}}\\,16$" if stage == 0 else f"${b}$",
                 f"$8\\cdot {b >> 3 & 1}+4\\cdot {b >> 2 & 1}+2\\cdot {b >> 1 & 1}+{b & 1}={b}$",
                 (f"${b}\\cdot k_0$" if b else "$0$") if stage == 0 else "$0$, last stage"]
        for i, text in enumerate(right):
            c.text(x + 290, y + 26 + 26 * i, text, 13.5, T.gen_d if i == 2 and stage == 0 else T.ink, "end", 600)
        f.close()


def machine(f, T, S, s):
    c = f.c
    s.shadow(16.55, -0.05, END + 0.3, 16.05, 22)
    s.slab(16.55, -0.05, END + 0.3, 16.05, h=22, top="#f6f8fc", left="#dfe6f1", right="#cdd6e4")

    def lane(x0, m0, x1, m1):
        (a, b), (p, q) = s.at(x0, m0 + 0.5), s.at(x1, m1 + 0.5)
        return f"M{num(a)} {num(b)}L{num(p)} {num(q)}"
    c.path("".join(lane(x0, m, x1, m) for m in range(16) for x0, x1 in ((16.6, LAYERS[0][0]), (LAYERS[0][1], LAYERS[1][0]), (LAYERS[1][1], LAYERS[2][0]),
                                                                       (LAYERS[2][1], LAYERS[3][0]), (LAYERS[3][1], END + 0.2))), None, S.track, 1.4)
    for q, (x0, x1, turn) in enumerate(LAYERS):
        s.poly([(x0, 0.05, 0), (x1, 0.05, 0), (x1, 15.95, 0), (x0, 15.95, 0)], "#ffffff", "#dbe2ee", 1.1)
        straight = "".join(lane(x0, j, x1, j) for j in range(16))
        turned = "".join(lane(x0, j, x1, (j - turn) % 16) for j in range(16))
        c.path(straight + turned, None, "#e3e9f3", 1.4, cap="round")
        on = bit_track(3 - q)
        f.open(f.cls(f.fade([(t, 1 - v) for t, v in on], own=0)))
        c.path(straight, None, "#93a5c4", 1.9, cap="round")
        f.close()
        f.open(f.cls(f.fade(on, own=0)), 'opacity="0"')
        c.path(turned, None, S.busy, 2, cap="round")
        f.close()
        s.on_side((x0 + x1) / 2, 16.05, -15, ("turn by 8", "by 4", "by 2", "by 1")[q], 11.8, T.ink, "middle", 500)
    s.on_side(TIMES + 0.05, 16.05, -15, "twiddle", 11.8, T.ink, "middle", 500)
    c.path(s.rings([(SLOTS, m + 0.5) for m in range(16)], 0.8), "#ffffff", S.busy, 1.1)
    for m in range(16):                  # the legs of the butterfly
        c.ctext(*s.at(SLOTS, m + 0.5), str(m), 8.2, T.ink2, 600)


def lamps(f, T, S, s):
    """The five bits of the counter, each above the part that it controls."""
    c = f.c
    for q, (x, name) in enumerate(LAMPS):
        foot, top = s.at(x, -0.05), s.at(x, -0.05, 44)
        c.line(*foot, *top, S.busy, 2.2)
        c.circle(*foot, 3, S.busy)
        px, py = top
        for v, fill, ink in (("0", "#ffffff", T.ink3), ("1", S.busy, "#ffffff")):
            if v == "1":
                f.open(f.cls(f.fade(bit_track(4 - q), own=0)), 'opacity="0"')
            c.rect(px - 14, py - 34, 28, 36, fill, S.busy, 1.9, 8)
            c.ctext(px, py - 16, v, 21, ink, 600)
        f.close()
        c.ctext(px, py - 45, name, 13.5, T.ink)


def coin(f, s, color, line=None, y=0):
    f.symbol(("coin", color), lambda: s.pillar(0.12, color, line, hand=False), 0, y)


def words(f, T, S, s, path, part):
    """The sixteen words of every clock: part 0 on the way into the butterfly, part 1 on the way back. The way along the machine and
    up and down is the same in every clock; the lanes follow the bits of the counter."""
    c = f.c
    if part == 0:
        hops = [(0, 0, 0), (OUT, 0, 0), (OUT + 0.03, 0, 18), (PORT - 0.02, 0, 6), (PORT, 0, 0), (WHEN[0][0], 0, 0)]
        for (x0, x1, turn), (t0, t1), high in zip(LAYERS, WHEN, (16, 12, 9, 6)):
            hops += [(t0 + (t1 - t0) * i / 4, x0 - 17.0 + (x1 - x0) * i / 4, high * math.sin(math.pi * i / 4)) for i in range(5)]
        hops += [(0.60, SLOTS - 17.0, 0), (0.615, SLOTS - 17.0, 0), (IN, BOX[0] + 0.5 - 17.0, 0), (IN + 0.002, 0, 0)]
        on, off, soft = OUT, IN, 0.002
    else:
        hops = [(0, 0, 0), (AWAY, 0, 0), (FACTOR - 0.01, TIMES - BOX[1] - 0.45, 0), (FACTOR + 0.015, TIMES - BOX[1] - 0.45, 0), (BACK, END - BOX[1] - 0.45, 0)]
        hops += [(BACK + (HOME - BACK) * i / 10, END - BOX[1] - 0.45, 96 * math.sin(math.pi * i / 10) ** 0.8) for i in range(1, 11)] + [(HOME + 0.002, 0, 0)]
        on, off, soft = AWAY, HOME, 0.01
    hop = f.cls(f.move([(t, x * s.u, x * s.v - z) for t, x, z in hops], period=1, own=0, tol=0),
                f.fade([(0, 0), (on - 0.002, 0), (on + soft, 1), (off - 0.002, 1), (off, 0)], period=1, own=0))
    f.open(f.cls(f.fade([(0, 1), (CLOCKS, 1), (CLOCKS + 0.01, 0), (f.clocks - 0.01, 0)], own=0)))
    for m in range(16):
        way, paint = [], []
        for t, row in enumerate(path):
            b, a = row["group"], row["addr"][m]
            x0, y0 = cell(a)
            if part == 0:
                lane = lanes((m + b) % 16, b)
                assert lane[-1] == m
                stops = [(OUT, x0, y0, "ease-in-out"), (PORT, 17.0, y0, "linear")]
                for (t0, t1), p, q in zip(WHEN, lane, lane[1:]):
                    if p != q:
                        stops += [(t0, 17.0, p + 0.5, "ease-in-out"), (t1, 17.0, q + 0.5, "linear")]
                stops.append((IN, 17.0, m + 0.5, "linear"))
                color = S.pale[a % 16] if row["stage"] == 0 else S.full[digit(a // 16)]
            else:
                shift = END - BOX[1] - 0.45
                stops = [(AWAY, BOX[1] + 0.45, m + 0.5, "linear"), (BACK, BOX[1] + 0.45, m + 0.5, "ease-in-out"), (HOME, x0 - shift, y0, "linear")]
                color = S.full[digit(a // 16)] if row["stage"] == 0 else DONE
            way += [(t + u, *s.at(x, y), None, how) for u, x, y, how in stops]
            paint.append((t, color))
        x, y = way[0][1:3]
        c.open(f'class="{f.cls(f.trip([(0, x, y, None, "linear")] + way, own=0, base="linear"))}" transform="translate({num(x)} {num(y)})"')
        c.open(f'class="{hop}"')
        same = [p for i, p in enumerate(paint) if i == 0 or p[1] != paint[i - 1][1]]
        c.open(f'class="{f.cls(f.paint(same, own=0, timing="step-end"))}" fill="{paint[0][1]}"')
        flat_coin(f, s)
        c.close()
        labels = [hexa(row["addr"][m]) for row in path]
        f.strip(0, -s.height(0.12), 17, 12, [(lambda v: lambda: f.number(v, 8.6))(v) for v in labels] + [None], period=f.clocks)
        c.close()
        c.close()
    f.close()


def flat_coin(f, s):
    """A coin that takes the colour of its group."""
    rx, ry, h = num(s.rx), num(s.ry), num(s.height(0.12))

    def shape():
        body = f'<path d="M-{rx} -{h}V0A{rx} {ry} 0 0 0 {rx} 0V-{h}Z"'
        disc = f'<ellipse cy="-{h}" rx="{rx}" ry="{ry}"'
        f.c.add(body + "/>" + body + f' fill="{s.T.bf}" fill-opacity=".16"/>' + disc + "/>" + disc + ' fill="#fff" fill-opacity=".42"/>'
                + disc + f' fill="none" stroke="{s.T.bf}" stroke-opacity=".28" stroke-width=".9"/>')
    f.symbol("flat coin", shape)


def box(f, T, S, s):
    """The butterfly as a closed block; its four levels are drawn on the lid."""
    c = f.c
    x0, x1 = BOX
    h, arcs = 13, ""
    for q in range(4):
        x = x0 + 0.66 + (0, 0.52, 0.86, 1.16)[q]
        d = 8 >> q
        for m in range(16):
            if not m & d:
                (p, r), (u, v) = s.at(x, m + 0.5, h), s.at(x, m + d + 0.5, h)
                (g, w) = s.at(x - 0.12 * d, m + d / 2 + 0.5, h)
                arcs += f"M{num(p)} {num(r)}Q{num(g)} {num(w)} {num(u)} {num(v)}"
    s.slab(x0, 0.0, x1, 16.0, h=h, z=h, top="#e9edf6", left="#c9d3e3", right="#b7c3d7", line="#cfd8e6")
    c.path(arcs, None, "#aebbd0", 1.3, cap="round")
    f.open(f.cls(f.fade([(0, 1), (CLOCKS, 1), (CLOCKS + 0.01, 0), (f.clocks - 0.01, 0)], own=0)))
    f.open(f.pulse(*WORK, 0.02), 'opacity="0"')
    s.slab(x0, 0.0, x1, 16.0, h=h, z=h, top=mix(S.busy, "#ffffff", 0.12), left=S.busy, right=mix(S.busy, T.bf, 0.4), line=S.busy)
    c.path(arcs, None, "#ffffff", 1.4, cap="round")
    f.close()
    f.close()
    s.on_side((x0 + x1) / 2 - 0.05, 16.05, -15, "butterfly", 11.8, T.ink, "middle", 500)


def factors(f, T, s, path):
    c = f.c
    for m in range(1, 16):
        (x0, y0), (x1, y1) = s.at(TIMES, m + 0.12), s.at(TIMES, m + 0.12, 24 if m % 2 else 46)
        c.line(x0, y0, x1, y1, mix(T.gen, "#ffffff", 0.35), 1.4)
        c.circle(x1, y1, 6.2, T.bg, mix(T.gen, "#ffffff", 0.4), 1.3)
        c.path(f"M{num(x1 - 2.2)} {num(y1 - 2.2)}l4.4 4.4M{num(x1 - 2.2)} {num(y1 + 2.2)}l4.4 -4.4", None, mix(T.gen, "#ffffff", 0.3), 1.2, cap="round")

        def flag(e):
            kind = classify(e, N)
            if kind == "one":
                return None
            return lambda: f.symbol(("flag", e), lambda: pill(c, T, 0, 0, "$-j$" if kind == "mj" else str(e), kind))
        f.strip(x1, y1, 30, 17, [flag(row["exp"][m]) for row in path[:16]] + [None], period=f.clocks)

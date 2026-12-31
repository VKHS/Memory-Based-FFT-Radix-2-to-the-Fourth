"""Film of the smallest memory-based radix-2^4 processor: one word per clock.

The open butterfly is folded to a pipeline with loops of 8, 4, 2 and 1 registers. A word leaves
the memory, runs through the small pipeline in 15 clocks and returns to its address.

Sixteen carriers go around for ever, one clock behind each other; every sixteen clocks a carrier
takes the next word. The words that rest are drawn at their addresses.
"""
from models.flowgraph import INSIDE, bitrev, classify
from models.memory_based import run_memory_fft
from models.values import signal

from .film import Film, Soft, Track, W, arch, hop
from .film_memory import dials
from .film_sdf import Stage, crossings, glide
from .parts import hexa
from .svgkit import num
from .theme import mix

N, FOLLOW = 256, 42
XM, YM, Q, R = 60, 146, 15.6, 7.2        # first place of the memory, pitch, radius of a resting word
YB, RF = 294, 9.8                        # height of the gates, radius of a flying word
PORTS = [(352, 400), (447, 491), (534, 570), (610, 634)]
SIZE = [96, 50, 28, 17]
LENGTH = (8, 4, 2, 1)
ROTATE = (423.5, 512.5, 590)             # the fixed rotators behind the levels I to III
X_IN, X_MUL, X_END = 326, 658, 675
SECONDS = 0.3
LOOP = 544                               # 527 clocks and a pause, a multiple of 16


def cell(a):
    return XM + (a % 16) * Q, YM + (a // 16) * Q


def element():
    """The way through the small pipeline: 17 places and 8 gates."""
    tr = Track()
    tr.add([(X_IN, YB)])
    places, gates, stages, first = [0.0], [], [], 0
    for (x0, x1), h, L in zip(PORTS, SIZE, LENGTH):
        gates.append(tr.add([(x0, YB)]))
        b = tr.add(hop(x0, x1, YB, h) if L <= 2 else arch(x0, x1, YB, h))
        places += [gates[-1] + (b - gates[-1]) * (q + 0.5) / L for q in range(L)]
        gates.append(b)
        stages.append(Stage(2, L, [x0, x1], 0, h, "", first))
        first += L
    places.append(tr.add([(X_END, YB)]))
    return tr, places, gates, stages


def draw(T):
    S = Soft(T)
    _, trace, info = run_memory_fft(signal(), 1, "radix2^4")
    clocks = len(trace)                  # 527
    f = Film(T, 566, "The smallest radix-2^4 processor, clock by clock",
             "Film. One memory of 256 words and a small pipeline with loops of eight, four, two and one registers. In every clock one word leaves "
             "the memory and one result returns to it.", LOOP, SECONDS, start=LOOP - 3, active=clocks, still=171.02)
    f.digits = 3
    c = f.c

    def digit(b):
        return bitrev(b, 4)
    tr, places, gates, stages = element()
    c.text(28, 40, "The smallest radix-2⁴ processor, clock by clock", 18, T.ink, weight=600)
    c.text(28, 62, "One word per clock: a memory outside, a small pipeline inside. Eight adders and one full multiplier do the whole FFT.", 13.5, T.ink2)
    order = [row["read"]["addr"][0] for row in trace if row["read"]]                       # 512 addresses
    seen = {a: [t for t, b in enumerate(order) if b == a] for a in (FOLLOW,)}[FOLLOW]
    story(f, T, S, *seen, clocks)
    f.counter(932, 47, [str(t) for t in range(clocks)] + [""], 28, T.ink, period=f.clocks, anchor="end", every=1.0)
    c.text(872, 47, "clock", 13.5, T.ink2, "end")
    c.ctext(XM + 7.5 * Q, YM - 28, "one bank, 256 addresses", 13, T.ink2)
    ways(f, T, S, clocks)
    memory(f, T, S, order, digit)
    machine(f, T, S, tr, places)
    carriers(f, T, S, order, tr, places, gates, stages, digit, seen)
    exponents(f, T, trace, clocks)
    dials(f, T, S, (701, 14.9), info["images"], digit, [[16 * b + 31 for b in range(16)], [16 * b + 287 for b in range(16)]], "the values, butterfly by butterfly")
    ruler(f, T, S, digit, clocks)
    return f


def story(f, T, S, t1, t2, clocks):
    c, a = f.c, FOLLOW
    k0, n0 = bitrev(a // 16, 4), a % 16
    lines = [(0, t1, f"$x[{a}]$ rests at address {hexa(a)}"),
             (t1, t1 + 16, f"clocks {t1} to {t1 + 15}: it runs through the small pipeline and meets the other words with $n_0={n0}$"),
             (t1 + 16, t2, f"back at address {hexa(a)} it is $A[{k0},{n0}]$, times $W_{{256}}^{{{k0 * n0}}}$; it rests for {t2 - t1 - 16} clocks"),
             (t2, t2 + 16, f"clocks {t2} to {t2 + 15}: once more through the same registers, now with the words of its row"),
             (t2 + 16, clocks, f"address {hexa(a)} holds the result $X[{bitrev(a, 8)}]$"),
             (clocks, f.clocks, "the next 256 samples are loaded")]
    c.circle(38, 87, 8, S.pale[n0], T.ink, 2)
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.4, off - 0.4, soft=0.4, own=0)), 'opacity="0"')
        c.text(56, 92, text, 13.5, T.ink)
        f.close()


def memory(f, T, S, order, digit):
    """The resting words and the two addresses of the clock."""
    c = f.c
    dots = "".join(f"M{num(x)} {num(y)}h0" for x, y in map(cell, range(N)))
    c.path(dots, None, S.place_line, 2 * R + 0.8, cap="round")
    c.path(dots, None, S.place, 2 * R - 1, cap="round")
    load = f.clocks - 6
    reads = {a: [] for a in range(N)}
    for t, a in enumerate(order):
        reads[a].append(t)
    for a in range(N):
        t1, t2 = reads[a]
        n0, k0 = a % 16, digit(a // 16)
        states = [(0, S.pale[n0], 1), (t1 + 0.05, S.pale[n0], 0), (t1 + 15.95, S.full[k0], 1), (t2 + 0.05, S.full[k0], 0), (t2 + 15.95, S.done, 1), (load, S.pale[n0], 1)]
        states = states if t1 else [(0, S.pale[n0], 0)] + states[2:]
        x, y = cell(a)
        c.open(f'class="{f.cls(f.track(states, lambda v, o: f"fill:{v};opacity:{o}", tol=0, own=0, timing="step-end"))}" transform="translate({num(x)} {num(y)})"')
        if a == FOLLOW:
            c.circle(0, 0, R + 3, "#ffffff", T.ink, 2)
        c.add(f'<circle r="{R}"/>')
        f.number(hexa(a), 8.2)
        c.close()
    # the addresses: frames that jump to the next place
    pts = [(t, *cell(a)) for t, a in enumerate(order)]
    y = YM + 15 * Q + 32
    for name, own, color, x, wd in (("reads", 0, T.gen, XM - 6, 1.8), ("writes", 15, S.busy, XM + 124, 1.8)):
        f.open(f.cls(f.show(own + 0.02, own + 512, own=0, soft=0.05)), 'opacity="0"')
        f.open(f.cls(f.move(pts, own=own, tol=0, timing="step-end")))
        c.rect(-R - 1.6, -R - 1.6, 2 * R + 3.2, 2 * R + 3.2, None, color, wd, 5)
        f.close()
        f.close()
        c.rect(x, y - 11, 13, 13, None, color, 2, 3.5)
        c.text(x + 20, y, name, 13, T.ink2)
        labels = [hexa(a) for a in order]
        texts = labels + ["–"] * 15 if own == 0 else ["–"] * 15 + labels
        f.counter(x + 96, y, texts + [""], 15, T.ink, period=f.clocks, anchor="end", every=1.0, roll=0.1)


def ways(f, T, S, clocks):
    """Read wire into the pipeline and the way back to the memory."""
    c = f.c
    right = XM + 15 * Q + 14
    c.rect(XM - 14, YM - 14, 15 * Q + 28, 15 * Q + 28, None, "#dbe2ee", 1.2, 12)
    c.line(right, YB, X_IN, YB, S.track, 1.4)
    y, mid = YM + 15 * Q + 47, YM + 7.5 * Q
    d = f"M{X_END} {YB}Q{X_END + 10} {YB} {X_END + 10} {YB + 12}V{num(y - 14)}Q{X_END + 10} {num(y)} {X_END - 4} {num(y)}H40Q26 {num(y)} 26 {num(y - 14)}V{num(mid + 12)}Q26 {num(mid)} 36 {num(mid)}H{XM - 14}"
    c.path(d, None, S.track, 3.4, cap="round", join="round")
    length = 2 * (y - YB) + X_END + (YB - mid) + 20
    dash = 120
    run = f.track([(0.80, dash), (0.995, -length)], lambda v: f"stroke-dashoffset:{num(v)}px", period=1.0, own=0, tol=0)
    keep = f.fade([(0, 0), (0.79, 0), (0.81, 1), (0.998, 1), (1.0, 0)], period=1.0, own=0)
    c.open(f'class="{f.cls(f.fade([(0, 0), (14.98, 0), (15, 1), (clocks, 1), (clocks + 0.02, 0)], own=0))}"')
    c.path(d, None, S.busy, 3.4, cap="round", join="round", extra=f' class="{f.cls(run, keep)}" stroke-dasharray="{dash} {num(length + dash)}" opacity="0"')
    c.close()
    c.ctext(490, y + 16, "write-back to the same address, 15 clocks after it was read", 12.5, T.ink2)


def machine(f, T, S, tr, places):
    c = f.c
    c.path(tr.d(), None, S.track, 1.5, join="round")
    for s in places[1:-1]:
        x, y = tr.at(s)
        c.circle(x, y, RF, S.place, S.place_line, 1)
    yb = YB + 20
    for q, ((x0, x1), L) in enumerate(zip(PORTS, LENGTH)):
        busy = f.cls(f.show(L + 0.2, 2 * L - 0.12, period=2 * L, own=0))
        legs = "".join(f"M{x:g} {YB + 5}V{yb}" for x in (x0, x1))
        c.path(legs, None, S.track, 1.6)
        c.rect(x0 - 12, yb, x1 - x0 + 24, 24, S.unit, None, 0, 8)
        c.ctext((x0 + x1) / 2, yb + 40, ("level I", "level II", "level III", "level IV")[q], 13, S.unit_ink, 500)
        f.open(f.cls(f.fade([(0, 0), (7.9, 0), (8, 1), (526.9, 1), (527, 0)], own=0)))
        f.open(busy, 'opacity="0"')
        c.path(legs, None, S.busy, 2.4, cap="round")
        c.rect(x0 - 12, yb, x1 - x0 + 24, 24, S.busy, None, 0, 8)
        for x, sign in ((x0, "−"), (x1, "+")):
            c.ctext(x, yb + 12, sign, 15, "#ffffff", 600)
        f.close()
        f.close()
        for x in (x0, x1):
            c.circle(x, YB, 2.6, "#9aa7bd")
        c.ctext((x0 + x1) / 2, YB - SIZE[q] - 20, str(L), 14, S.unit_ink, 600)
    for x, rim in zip((*ROTATE, X_MUL), (T.mj, T.fix, T.mj, T.gen)):
        c.circle(x, YB, 8.4, T.bg, mix(rim, "#ffffff", 0.35), 1.6)
        c.path(f"M{x - 3.2:g} {YB - 3.2:g}l6.4 6.4M{x - 3.2:g} {YB + 3.2:g}l6.4 -6.4", None, mix(rim, "#ffffff", 0.2), 1.5, cap="round")


def carriers(f, T, S, order, tr, places, gates, stages, digit, seen):
    c = f.c
    way = glide(tr, places, gates)
    path = f.cls(f.move(way, period=16, tol=0.3))
    for i in range(16):
        words = [order[i + 16 * j] for j in range(32)]
        turn = crossings(stages, i)[-1]  # the slot is the number of the carrier; level IV finishes the word
        shades = []
        for j, a in enumerate(words):
            n0, k0 = a % 16, digit(a // 16)
            shades += [(16 * j, S.pale[n0] if j < 16 else S.full[k0]), (16 * j + turn, S.full[k0] if j < 16 else S.done)]
        now = int(f.still) - (int(f.still) - i) % 16
        a = order[now]
        x, y = tr.at(places[int(f.still) - now])
        f.open(f.cls(f.fade([(0, 0), (0.05, 1), (511.9, 1), (512, 0)], own=i)))
        c.open(f'class="{path}" {f.at(i)} transform="translate({num(x)} {num(y)})"')
        if a % 16 == FOLLOW % 16 and i == seen[0] % 16:
            ring(f, T, i, seen[0])
        if i == seen[1] % 16:
            ring(f, T, i, seen[1])
        c.add(f'<circle r="{RF}" class="{f.cls(f.paint(shades, timing="step-end", own=i))}" fill="{shades[0][1]}" stroke="{T.bf}" stroke-opacity=".25" stroke-width="1"/>')
        f.strip(0, 0, 18, 14, [(lambda a: lambda: f.number(hexa(a), 9.8))(a) for a in words] + [None, None], period=LOOP, own=i, every=16)
        c.close()
        f.close()


def ring(f, T, i, t):
    """The ring of the followed word while it is on its way."""
    f.open(f.cls(f.show(t + 0.03, t + 15.97, own=0, soft=0.02)), 'opacity="0"')
    f.c.circle(0, 0, RF + 3.4, "#ffffff", T.ink, 2)
    f.close()


def exponents(f, T, trace, clocks):
    """The factors of the word that passes: -j after level I, a power of W16 after level II, -j after level III, the twiddle factor at the end."""
    c = f.c
    pill = {"general": (mix(T.gen, "#ffffff", 0.12), "#ffffff", None), "fixed": (mix(T.fix, "#ffffff", 0.15), T.ink, None), "mj": (T.bg, T.ink, T.mj)}

    def badge(e, kind, label):
        def paint():
            fill, ink, line = pill[kind]
            f.symbol(("badge", label), lambda: (c.rect(-15, -9.5, 30, 19, fill, line, 1.3, 9.5), c.ctext(0, 0, label, 12, ink, 600)))
        return paint
    f.open(f.cls(f.fade([(0, 0), (8, 0), (8.05, 1), (clocks, 1), (clocks + 0.05, 0)], own=0)))
    for level, (x, late) in enumerate(zip(ROTATE, (8, 12, 14))):       # slot m passes the rotator that many clocks after it was read
        made = {int(e): badge(e, "mj" if e % 16 == 4 else "fixed", {4: "$-j$", 1: "$W_{16}$"}.get(int(e), f"$W_{{16}}^{int(e)}$")) if e else None for e in set(INSIDE[level])}
        f.strip(x, YB - 27, 33, 22, [made[int(INSIDE[level][(t - late) % 16])] for t in range(16)], period=16)
    f.close()
    pictures, made = [], {}
    for row in trace:
        e = row["write"]["exp"][0] if row["write"] and row["write"]["pass"] == 0 else 0
        kind = classify(e, N)
        if e not in made:
            made[e] = None if kind == "one" else badge(e, kind, "$-j$" if kind == "mj" else str(e))
        pictures.append(made[e])
    f.strip(X_MUL, YB - 27, 33, 22, pictures + [None], period=LOOP)


def ruler(f, T, S, digit, clocks):
    """The same 32 butterflies as before; each one now takes sixteen clocks."""
    c = f.c
    x0, y, w = 52, 502, 26.4
    c.line(28, y - 20, W - 28, y - 20, T.hair, 1)
    for i in range(32):
        stage, b = divmod(i, 16)
        x = x0 + i * w
        c.rect(x + 1, y, w - 2, 23, S.pale[b] if stage == 0 else S.full[digit(b)], S.line[b] if stage == 0 else None, 1, 6)
        c.ctext(x + w / 2, y + 11.5, f"{16 * i}", 11.5, T.ink, 500)
    c.ctext(x0 + 8 * w, y + 42, "stage 1: every butterfly starts 16 clocks after the last one", 13, T.ink2)
    c.ctext(x0 + 24 * w, y + 42, "stage 2; the last result returns at clock 526", 13, T.ink2)
    f.open(f.cls(f.move([(0, x0, 0), (clocks, x0 + clocks * w / 16, 0)], tol=0, own=0), f.fade([(0, 1), (clocks, 1), (clocks + 0.3, 0), (f.clocks - 0.3, 0)], own=0)))
    c.line(0, y - 6, 0, y + 27, T.gen, 2, cap="round")
    c.circle(0, y - 6, 4, T.gen)
    f.close()

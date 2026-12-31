"""The flow graph on the clock: when every machine computes every butterfly of the same graph."""
import numpy as np

from models.flowgraph import bitrev
from models.memory_based import run_memory_fft, slot_address

from .film import Soft
from .parts import H1, TXT, W, new
from .svgkit import num
from .theme import mix

N, FOLLOW = 256, 42
X0, STEP, SLOW, PITCH = 92, 1.6, 4.7, 1.0   # clock 0, width of a clock above and below, distance of two lines
SMALL = 12


def r16sdf():
    combs = [(240 + b, 1, [b + 16 * i for i in range(16)], b) for b in range(16)]
    combs += [(255 + 16 * b, 2, [16 * b + i for i in range(16)], b) for b in range(16)]
    return dict(come=list(range(N)), go=[a + 255 for a in range(N)], combs=combs, end=511, radix=16)


def r16mdc():
    combs = [(b, 1, [b + 16 * i for i in range(16)], b) for b in range(16)]
    combs += [(15 + b, 2, [16 * b + i for i in range(16)], b) for b in range(16)]
    return dict(come=[a % 16 for a in range(N)], go=[15 + a // 16 for a in range(N)], combs=combs, end=31, radix=16)


def r24sdf():
    combs, before = [], 0
    for s in range(8):
        L = 128 >> s
        for a in range(N):
            if a & L:
                combs.append((a + before, s + 1, [a - L, a], a % 16 if s < 4 else bitrev(a // 16, 4)))
        before += L
    return dict(come=list(range(N)), go=[a + 255 for a in range(N)], combs=combs, end=511, radix=2)


def memory(P, element):
    _, trace, info = run_memory_fft(np.ones(N), P, element)
    if element == "radix16":
        combs = [(r["clock"], r["read"]["pass"] + 1, r["read"]["addr"], r["read"]["group"]) for r in trace]
    else:
        combs = []
        for t, level, m0, m1, (q, b) in info["pairs"]:
            combs.append((t, 4 * q + level + 1, [slot_address(8, q, b, m) for m in (m0, m1)], b if q == 0 else bitrev(b, 4)))
    return dict(come=[None] * N, go=[None] * N, combs=combs, end=info["clocks"], radix=16 if element == "radix16" else 2)


def panel(c, T, S, x0, y0, m, title, sub, step=STEP):
    """256 lines; a line starts when its word arrives, changes colour with every butterfly and ends when its result leaves."""
    first = 1 if m["radix"] == 16 else 4
    c.text(x0, y0 - 27, title, H1, T.ink, weight=600)
    c.text(x0, y0 - 9, sub, TXT, T.ink2)
    h = 255 * PITCH
    c.rect(x0 - 3, y0 - 3, m["end"] * step + 6, h + 6, "#ffffff", None, 0, 4)
    X = lambda t: x0 + (t + 0.5) * step
    seen = {a: [] for a in range(N)}
    for t, s, lines, col in m["combs"]:
        for a in lines:
            seen[a].append((t, s))
    rows = {}                            # all lines of one colour are one path, which keeps the file small
    for a in [q for q in range(N) if q != FOLLOW] + [FOLLOW]:
        y = y0 + a * PITCH
        n0, k0 = a % 16, a // 16 if m["radix"] == 16 else bitrev(a // 16, 4)
        ev = sorted(seen[a])
        start = X(m["come"][a]) if m["come"][a] is not None else x0
        stop = X(m["go"][a]) if m["go"][a] is not None else x0 + m["end"] * step
        turn = [t for t, s in ev if s == first][0]
        last = ev[-1][0]
        if a == FOLLOW:
            for color, d in rows.items():
                c.path("".join(d), None, color, 0.75)
            c.line(start, y, stop, y, T.ink, 3.4, cap="round")
        for xa, xb, color in ((start, X(turn), mix(T.data[n0], "#ffffff", 0.55)), (X(turn), X(last), mix(T.data[k0], "#ffffff", 0.12)), (X(last), stop, T.row)):
            if xb > xa and a != FOLLOW:
                rows.setdefault(color, []).append(f"M{num(xa)} {num(y)}H{num(xb)}")
            elif xb > xa:
                c.line(xa, y, xb, y, color, 1.2)
    spines, dots, big = {}, {}, m["radix"] == 16
    for t, s, lines, col in m["combs"]:
        ys = [y0 + a * PITCH for a in lines]
        spines.setdefault(T.data[col], []).append(f"M{num(X(t))} {num(ys[0])}V{num(ys[-1])}")
        if big or step > 2:
            dots.setdefault(T.data[col], []).extend(f"M{num(X(t))} {num(y)}h0" for y in ys)
    for color, d in spines.items():
        c.path("".join(d), None, color, 1.5 if big else 0.9 if step > 2 else 0.6, cap="round")
    for color, d in dots.items():
        c.path("".join(d), None, color, 2.2 if big else 1.6, cap="round")


def axis(c, T, x0, y, end, every=32, step=STEP):
    c.line(x0, y, x0 + end * step, y, T.edge, 1)
    for t in range(0, end + 1, every):
        x = x0 + (t + 0.5) * step
        c.line(x, y, x, y + 4, T.edge, 1)
        c.text(x, y + 16, str(t), SMALL, T.ink2, "middle")


def draw(T):
    S = Soft(T)
    h = 255 * PITCH
    c = new(T, 1096, "One flow graph, six timetables",
            "The 256 lines of the flow graph with time as the horizontal axis, for the pipelines and the memory-based processors. All machines "
            "compute the same butterflies on the same lines; only the clocks differ.")
    y1, y2, y3 = 66, 406, 760
    for y in (y1, y2):
        c.text(28, y + 4, "line 0", SMALL, T.ink2)
        c.text(28, y + 42 + 4, "line 42", SMALL, T.ink, weight=600)
        c.text(28, y + h + 4, "line 255", SMALL, T.ink2)
    panel(c, T, S, X0, y1, r16sdf(), "R16SDF", "one word per clock, 128 adders")
    axis(c, T, X0, y1 + h + 8, 512)
    panel(c, T, S, X0, y2, r24sdf(), "R2⁴SDF", "one word per clock, 16 adders")
    axis(c, T, X0, y2 + h + 8, 512)
    x = 28
    for m, title, sub in ((r16mdc(), "R16MDC", "16 words, 128 adders"), (memory(16, "radix16"), "Memory, radix 16", "16 words, 64 adders"),
                          (memory(16, "radix2^4"), "Memory, radix 2⁴", "16 words, 64 adders"), (memory(8, "radix2^4"), "Memory, radix 2⁴", "8 words per clock, 32 adders")):
        panel(c, T, S, x, y3, m, title, sub, SLOW)
        axis(c, T, x, y3 + h + 8, m["end"], 8, SLOW)
        x += m["end"] * SLOW + 47
    c.text(28, y3 - 50, "In this row a clock is drawn three times as wide.", TXT, T.ink2)
    y = y3 + h + 52
    c.line(28, y - 12, W - 28, y - 12, T.hair, 1)
    items = [("pale", "input word, waits for stage 1"), ("full", "result of stage 1, waits for stage 2"), ("done", "finished"), ("comb", "butterfly"), ("ring", "line 42")]
    x = 28
    for kind, text in items:
        yy = y + 12
        if kind == "comb":
            c.line(x + 12, yy - 9, x + 12, yy + 9, T.data[8], 2, cap="round")
            for q in (-9, 0, 9):
                c.circle(x + 12, yy + q, 2.2, T.data[8])
        else:
            if kind == "ring":
                c.line(x, yy, x + 24, yy, T.ink, 5, cap="round")
            c.line(x, yy, x + 24, yy, {"pale": mix(T.data[8], "#ffffff", 0.55), "full": mix(T.data[8], "#ffffff", 0.12), "done": T.row, "ring": mix(T.data[10], "#ffffff", 0.55)}[kind],
                   2.4 if kind != "ring" else 2)
        x += 32 + c.text(x + 32, yy + 4.5, text, TXT, T.ink2) + 26
    return c

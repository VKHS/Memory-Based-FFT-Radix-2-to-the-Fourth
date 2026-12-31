"""One butterfly of the memory-based radix-2^4 processor between recalling and storing, for 16, 8, 4, 2 and 1 words per clock."""
import numpy as np

from models.flowgraph import bitrev
from models.memory_based import run_memory_fft

from .film import Soft
from .parts import H1, SMALL, TXT, new
from .theme import mix

B = 10                                   # butterfly 10: the addresses 10, 26, 42, ..., 250
STEP, PITCH, STUB = 52, 14.2, 22         # width of a clock, distance of the lines, memory left and right of a panel
AT = ((6, 2.7), (29.5, 2.7), (41, 2.7), (47.6, 0))     # place of the levels I to IV inside a clock, distance of crossing pairs


def life(P):
    """Clocks of butterfly B in stage 1, counted from its first word: recalled, stored, and (clock, level, slot, slot) of its 32 pairs."""
    _, trace, info = run_memory_fft(np.ones(256), P)
    recall, store = {}, {}
    for t, row in enumerate(trace):
        for kind, book in (("read", recall), ("write", store)):
            r = row[kind]
            if r and (r["pass"], r["group"]) == (0, B):
                book.update({m: t for m in r["slots"]})
    t0 = min(recall.values())
    pairs = sorted((t - t0, level, a, b) for t, level, a, b, tag in info["pairs"] if tag == (0, B))
    return {m: t - t0 for m, t in recall.items()}, {m: t - t0 for m, t in store.items()}, pairs, info


def place(level, m, k=1.0):
    off, d = AT[level]
    return (off + (m % (8 >> level)) * d) * k


def free_spot(x0, x1, crossing):
    """Middle of the widest piece of a bar that no butterfly crosses."""
    cuts = [x0] + sorted(x for x in crossing if x0 < x < x1) + [x1]
    a, b = max(zip(cuts, cuts[1:]), key=lambda q: q[1] - q[0])
    return (a + b) / 2


def panel(c, T, S, x0, y0, P, letter, last=False, k=1.0):
    """One version; x0 is the left edge of the memory stub, y0 the first line, k scales the clocks."""
    recall, store, pairs, info = life(P)
    end = max(store.values()) + 1
    X = lambda t: x0 + STUB + t * STEP * k
    ys = [y0 + m * PITCH for m in range(16)]
    c.text(x0, y0 - 52, letter, H1, T.ink3, weight=600)
    c.text(x0 + 20, y0 - 52, f"{P} word{'s' if P > 1 else ''} per clock", H1, T.ink, weight=600)
    c.text(x0 + 20, y0 - 33, f"{info['adders']} adders, {info['words'] or 'no'} registers", TXT, T.ink2)
    for t in range(end):                 # the clocks as quiet columns
        c.rect(X(t) + 1, y0 - 11, STEP * k - 2, 15 * PITCH + 22, "#f1f4fa", None, 0, 7)
        c.ctext(X(t) + STEP * k / 2, ys[15] + 23, str(t), SMALL, T.ink2)
    tone = [mix(S.pale[8], S.full[8], v) for v in (0.0, 0.3, 0.6, 0.92)]
    at = {m: [] for m in range(16)}
    for t, level, a, b in pairs:
        for m in (a, b):
            at[m].append((t, X(t) + place(level, a, k)))
    for m, y in enumerate(ys):
        k0 = bitrev(m, 4)
        c.line(x0, y, X(recall[m]) + 1, y, tone[1], 2.4, cap="round")
        c.line(X(store[m] + 1) - 1, y, X(end) + STUB, y, S.full[k0], 2.4, cap="round")
        edges = [X(recall[m]) + 1] + [x for _, x in at[m]] + [X(store[m] + 1) - 1]
        for i, fill in enumerate(tone + [S.full[k0]]):
            c.rect(edges[i], y - 5, edges[i + 1] - edges[i], 10, fill, None)
        for i in (0, 1, 2):              # interim results that wait for later clocks
            wait = at[m][i + 1][0] - at[m][i][0]
            if wait:
                crossing = [X(t) + place(level, a, k) for t, level, a, b in pairs if a <= m <= b]
                c.ctext(free_spot(edges[i + 1], edges[i + 2], crossing), y, str(wait), 9.4, T.ink, 600)
        for x in (edges[0], edges[-1]):  # an access to the memory
            c.circle(x, y, 3.4, T.bg, T.gen, 1.7)
        if last:
            c.circle(X(end) + STUB + 11, y, 6.7, S.full[k0])
            c.ctext(X(end) + STUB + 11, y, str(k0), 8.8, T.ink, 600)
    for t, level, a, b in pairs:
        x = X(t) + place(level, a, k)
        thin = 1.5 if P == 16 else 1.9
        c.line(x, ys[a], x, ys[b], LEVEL(S)[level], thin, cap="round")
        c.circle(x, ys[a], thin + 0.4, LEVEL(S)[level])
        c.circle(x, ys[b], thin + 0.4, LEVEL(S)[level])
    return X(end) + STUB


def LEVEL(S):
    return S.busy, "#4f74c4", "#8d62b5", "#c0527f"


def addresses(c, T, x, y0):
    for m in range(16):
        c.text(x, y0 + m * PITCH + 3.8, str(16 * m + B), 10.6, T.ink if m == 2 else T.ink2, "end", 600 if m == 2 else 400)
    c.text(x, y0 - 14, "address", SMALL, T.ink2, "end")
    c.text(x, y0 + 15 * PITCH + 27, "clock", SMALL, T.ink2, "end")


def draw(T):
    S = Soft(T)
    c = new(T, 1080, "One butterfly between recalling and storing",
            "The sixteen words at the addresses 10, 26, ..., 250 in the memory-based radix-2^4 processor. With sixteen words per clock the four "
            "levels work in one clock. With eight, four, two and one word per clock the 32 small butterflies spread over 3, 7, 15 and 31 clocks, "
            "and the interim results wait between the levels in 8, 12, 14 or 15 registers.")
    x0, y1, y2, y3 = 68, 86, 412, 738
    for y in (y1, y2, y3):
        addresses(c, T, x0 - 10, y)
    x = panel(c, T, S, x0, y1, 16, "a")
    x = panel(c, T, S, x + 84, y1, 8, "b")
    x = panel(c, T, S, x + 24, y1, 4, "c", True)
    c.ctext(x + 11, y1 - 21, "$k_0$", TXT, T.ink2)
    x = panel(c, T, S, x0, y2, 2, "d", True)
    c.ctext(x + 11, y2 - 21, "$k_0$", TXT, T.ink2)
    x = panel(c, T, S, x0, y3, 1, "e", True, 0.505)
    c.ctext(x + 11, y3 - 21, "$k_0$", TXT, T.ink2)
    y, x = 1032, 28
    c.line(x, y, x + 24, y, mix(S.pale[8], S.full[8], 0.42), 2.6, cap="round")
    x += 31 + c.text(x + 31, y + 4.5, "rests in the memory", TXT, T.ink2) + 16
    c.circle(x + 5, y, 3.8, T.bg, T.gen, 1.9)
    x += 15 + c.text(x + 15, y + 4.5, "recalled or stored", TXT, T.ink2) + 16
    for level, text in enumerate(("level I", "II", "III", "IV")):
        c.line(x + 4, y - 7, x + 4, y + 7, LEVEL(S)[level], 2, cap="round")
        c.circle(x + 4, y - 7, 2.7, LEVEL(S)[level])
        c.circle(x + 4, y + 7, 2.7, LEVEL(S)[level])
        x += 13 + c.text(x + 13, y + 4.5, text, TXT, T.ink2) + 12
    x += 6
    for v, text in ((0.3, "after I"), (0.6, "after II"), (0.92, "after III")):
        c.rect(x, y - 6, 22, 12, mix(S.pale[8], S.full[8], v), None)
        x += 28 + c.text(x + 28, y + 4.5, text, TXT, T.ink2) + 13
    c.text(28, y + 29, "Broad bars: the word is inside the butterfly. The numbers are the clocks that an interim result waits there in registers.", TXT, T.ink2)
    return c

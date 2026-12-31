"""The sixteen words of one radix-16 butterfly in both pipelines: one clock or nineteen clocks, 64 additions in both."""
from models.flowgraph import bitrev

from .film import Soft
from .parts import H1, SMALL, TXT, W, new
from .theme import mix

N0 = 10                                  # the butterfly of the samples 10, 26, ..., 250
LINES = [16 * m + N0 for m in range(16)]
SPANS = (128, 64, 32, 16)
X0, STEP = 92, 1.63


def level_clocks(a):
    """Clocks at which the levels I to IV of R2^4SDF transform the word on line a."""
    out, before = [], 0
    for L in SPANS:
        out.append((a | L) + before)     # the partner with the higher line number is the second to arrive
        before += L
    return out


def additions():
    """Clock -> number of complex additions and subtractions for this butterfly in R2^4SDF."""
    count = {}
    for a in LINES:
        for t in level_clocks(a):
            count[t] = count.get(t, 0) + 1
    return count


def X(t):
    return X0 + (t + 0.5) * STEP


def band(c, y, t0, t1, fill, text=None, T=None, h=12.5):
    if t1 <= t0:
        return
    c.rect(X(t0) + 0.6, y - h / 2, (t1 - t0) * STEP - 1.2, h, fill, None, 0, 3.5)
    if text:
        c.ctext(X(t0) + 10.6, y, text, 9.8, T.ink, 500)


def comb(c, t, ys, color, shift=0.0, r=3.2):
    x = X(t) + shift
    c.line(x, ys[0], x, ys[-1], color, 2, cap="round")
    for y in ys:
        c.circle(x, y, r, color)


def flag(c, S, t, y, to):
    """The clock above the picture, with a thin line down to its first butterfly."""
    c.line(X(t), y + 8, X(t), to, "#b9c4d6", 1, dash="2 3")
    c.rect(X(t) - 12.3, y - 7.5, 24.6, 15, S.busy, None, 0, 5)
    c.ctext(X(t), y, str(t), 10.4, "#ffffff", 600)


def axis(c, T, y, end=496):
    c.line(X(0), y, X(end), y, T.edge, 1)
    for t in range(0, end + 1, 32):
        c.line(X(t), y, X(t), y + 4, T.edge, 1)
        c.text(X(t), y + 17, str(t), SMALL, T.ink2, "middle")


def draw(T):
    S = Soft(T)
    count = additions()
    assert sum(count.values()) == 64 and len(count) == 19
    c = new(T, 1090, "One butterfly in both pipelines",
            "The sixteen words with n0 = 10. In R16SDF they meet in one clock, 250, and one block of 64 adders computes all results. In "
            "R2^4SDF they meet in pairs in 32 small butterflies between the clocks 138 and 474. The interim results between the levels wait "
            "in the delays.")
    dark = S.busy
    tone = [mix(S.pale[8], S.full[8], v) for v in (0.0, 0.3, 0.6, 0.95)]
    # a: radix 16
    y0, pitch = 88, 15.6
    c.text(28, 34, "a", H1, T.ink3, weight=600)
    c.text(48, 34, "R16SDF: all sixteen words meet in one clock", H1, T.ink, weight=600)
    ys = [y0 + i * pitch for i in range(16)]
    for a, y in zip(LINES, ys):
        c.text(X0 - 10, y + 4, f"$x[{a}]$", 11.6, T.ink, "end")
        band(c, y, a, 250, tone[0])
        band(c, y, 250, a + 240, S.full[a // 16])
        c.text(X(max(250, a + 240)) + 8, y + 4, f"$A[{a // 16},10]$", 11.6, T.ink)
    flag(c, S, 250, ys[0] - 21, ys[0])
    comb(c, 250, ys, dark)
    # b: radix 2^4
    y0, pitch = 432, 19
    c.text(28, 366, "b", H1, T.ink3, weight=600)
    c.text(48, 366, "R2⁴SDF: they meet in pairs, in 32 small butterflies", H1, T.ink, weight=600)
    c.text(48, 385, "The numbers in the bars are the clocks that an interim result waits between two levels.", TXT, T.ink2)
    ys = {a: y0 + i * pitch for i, a in enumerate(LINES)}
    for a, y in ys.items():
        t = level_clocks(a)
        k0 = bitrev(a // 16, 4)
        c.text(X0 - 10, y + 4, f"$x[{a}]$", 11.6, T.ink, "end")
        band(c, y, a, t[0], tone[0])
        for i in range(3):
            band(c, y, t[i], t[i + 1], tone[i + 1], str(t[i + 1] - t[i]), T)
        band(c, y, t[3], a + 240, S.full[k0])
        c.text(X(max(t[3], a + 240)) + (16 if t[3] >= a + 240 else 8), y + 4, f"$A[{k0},10]$", 11.6, T.ink)
    small = [(level_clocks(a)[level], level, a, a + L) for a in LINES for level, L in enumerate(SPANS) if not a & L]
    assert len(small) == 32
    for t in sorted({q[0] for q in small}):
        flag(c, S, t, y0 - 23, min(ys[a] for u, _, a, _ in small if u == t))
    color = (dark, "#4f74c4", "#8d62b5", "#c0527f")
    for t, level, a, b in small:
        comb(c, t, [ys[a], ys[b]], color[level], (level - 1.5) * 4.2, 2.8)
    y = y0 + 16 * pitch + 8
    x = X0
    for fill, text in ((tone[0], "input"), (tone[1], "after I"), (tone[2], "after II"), (tone[3], "after III"), (S.full[2], "result")):
        c.rect(x, y - 6, 22, 12, fill, None, 0, 3.5)
        x += 29 + c.text(x + 29, y + 4.5, text, TXT, T.ink2) + 16
    x += 14
    for level, name in enumerate(("I", "II", "III", "IV")):
        c.line(x + 6, y - 7, x + 6, y + 7, color[level], 2.2, cap="round")
        c.circle(x + 6, y - 7, 3, color[level])
        c.circle(x + 6, y + 7, 3, color[level])
        x += 18 + c.text(x + 15, y + 4.5, name, TXT, T.ink2) + 14
    # c: the additions
    base, s = 1040, 3.72
    c.line(28, 774, W - 28, 774, T.hair, 1)
    c.text(28, 802, "c", H1, T.ink3, weight=600)
    c.text(48, 802, "The same 64 additions: a tower or steps", H1, T.ink, weight=600)
    c.text(48, 822, "One small bar is one complex addition or subtraction.", TXT, T.ink2)
    blue = mix(T.data[8], "#ffffff", 0.3)
    for i in range(64):
        c.rect(X(250) - 12.5, base - (i + 1) * s, 11, s - 1, S.unit, "#b9c4d6", 0.7, 1)
    for t, n in count.items():
        for i in range(n):
            c.rect(X(t) + 1, base - (i + 1) * s, 11, s - 1, blue, None, 0, 1)
        c.ctext(X(t) + 6.5, base - n * s - 9, str(n), 11, T.ink, 600)
    c.ctext(X(250) - 7, base - 64 * s - 9, "64", 11, T.ink, 600)
    c.rect(X(280), 862, 12, 12, S.unit, "#b9c4d6", 0.8, 2)
    c.text(X(280) + 18, 872.5, "radix 16: 64 adders, all in clock 250", TXT, T.ink2)
    c.rect(X(280), 886, 12, 12, blue, None, 0, 2)
    c.text(X(280) + 18, 896.5, "radix 2⁴: 2 + 2 + 2 + 2 adders, spread over 19 clocks", TXT, T.ink2)
    axis(c, T, base + 6)
    c.text(X0 - 10, base + 23, "clock", SMALL, T.ink2, "end")
    return c

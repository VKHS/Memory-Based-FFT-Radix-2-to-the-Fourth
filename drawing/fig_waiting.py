"""One interim result and three ways to wait: moving registers, a commutator, an address."""
from .film import Soft, Track, arch, hop
from .parts import H1, MICRO, SMALL, TXT, W, new
from .theme import mix

K0, N0 = 2, 10                           # the example: A[2,10], word 42
R = 9.8


def waits():
    """Clocks from the butterfly of stage 1 that makes A[k0,n0] to the butterfly of stage 2 that uses it."""
    grid = [(k0, n0) for k0 in range(16) for n0 in range(16)]
    return {
        "R16SDF": {(k0, n0): (255 + 16 * k0) - (240 + n0) for k0, n0 in grid},
        "R16MDC": {(k0, n0): (15 + k0) - n0 for k0, n0 in grid},
        "memory": {(k0, n0): (16 + k0) - n0 for k0, n0 in grid},
    }


def spot(c, T, S, x, y, label, strength=1.0, r=R):
    """The word at one moment; earlier moments are paler."""
    fill = mix(S.full[K0], "#ffffff", 0.72 * (1 - strength))
    c.circle(x, y, r, fill, mix(S.full[K0], "#ffffff", 0.25), 1)
    if label:
        c.ctext(x, y, str(label), 8.7, T.ink, 600)


def place(c, S, x, y, r=R):
    c.circle(x, y, r, S.place, S.place_line, 1)


def bar(c, T, x0, x1, y, label, marks, h=22, size=SMALL):
    """A piece of a butterfly with the numbers of its gates."""
    dark = mix(T.bf, "#ffffff", 0.22)
    c.rect(x0, y, x1 - x0, h, dark, None, 0, 7)
    for x, m in marks:
        c.line(x, y - 13, x, y, dark, 2)
        c.ctext(x, y + h / 2, m, size, "#ffffff", 600)
    c.ctext((x0 + x1) / 2, y + h + 13, label, TXT, T.ink2)


def table(c, T, x0, y0, values, mean):
    """Waiting time of all 256 interim results as a map; the corners and the example carry their numbers."""
    s = 14.4
    c.text(x0, y0 - 34, "clocks of waiting", TXT, T.ink, weight=600)
    c.text(x0 + 16 * s, y0 - 34, f"mean {mean:g}", TXT, T.ink2, "end")
    for i in range(16):
        c.ctext(x0 + (i + 0.5) * s, y0 - 9, str(i), 9, T.ink3)
        c.ctext(x0 - 11, y0 + (i + 0.5) * s, str(i), 9, T.ink3)
    c.ctext(x0 + 16 * s + 12, y0 - 10, "$n_0$", 12.5, T.ink2)
    c.ctext(x0 - 12, y0 + 16 * s + 10, "$k_0$", 12.5, T.ink2)
    for (k0, n0), v in values.items():
        shade = mix("#eaf1fb", "#3f68b0", (v / 255) ** 0.62)
        c.rect(x0 + n0 * s + 0.5, y0 + k0 * s + 0.5, s - 1, s - 1, shade, None, 0, 2)
    for k0, n0 in ((0, 0), (0, 15), (15, 0), (15, 15)):
        v = values[k0, n0]
        big = 0.8 if v > 99 else 0
        c.ctext(x0 + (n0 + 0.5) * s, y0 + (k0 + 0.5) * s, str(v), 8.2 - big, "#ffffff" if v > 90 else T.ink, 600)
    c.rect(x0 + N0 * s - 5, y0 + K0 * s - 2.5, s + 10, s + 5, T.card, T.ink, 1.8, 4)
    c.ctext(x0 + (N0 + 0.5) * s, y0 + (K0 + 0.5) * s, str(values[K0, N0]), 11, T.ink, 600)


def factor(c, T, x, y):
    """The twiddle factor of the example, W256^20."""
    c.rect(x - 13, y - 9, 26, 18, mix(T.gen, "#ffffff", 0.12), None, 0, 9)
    c.ctext(x, y, str(K0 * N0), 12, "#ffffff", 600)


def head(c, T, y, letter, title, text):
    c.text(28, y, letter, H1, T.ink3, weight=600)
    w = c.text(48, y, title, H1, T.ink, weight=600)
    c.text(48 + w + 14, y, text, TXT, T.ink2)


def draw(T):
    S = Soft(T)
    c = new(T, 1088, "One interim result, three ways to wait",
            "The way of the interim result A[2,10] from stage 1 to stage 2. In the R16SDF pipeline it moves through 37 registers in 37 clocks, "
            "in the R16MDC pipeline through 7 registers in 7 clocks, in the memory-based processor it rests at address 42 for 8 clocks. "
            "Three maps give the waiting time of all 256 interim results.")
    w = waits()
    xt = 694
    dark = mix(T.bf, "#ffffff", 0.22)
    line = mix(S.full[K0], "#ffffff", 0.1)

    # a: the delays of R16SDF
    y0 = 216
    head(c, T, 34, "a", "R16SDF", "the word moves on, one register per clock")
    a = [70 + 100 * j for j in range(3)]
    b = [342 + 20.6 * j for j in range(16)]
    tr = Track()
    tr.add([(a[0], y0)])
    spots = []
    for x0, x1 in zip(a, a[1:]):
        s0 = tr.len[-1]
        s1 = tr.add(arch(x0, x1, y0, 152, 13))
        spots += [s0 + (s1 - s0) * (q + 0.5) / 16 for q in range(16)]
    tr.add([(b[0], y0)])
    for x0, x1 in zip(b, b[1:]):
        s0 = tr.len[-1]
        s1 = tr.add(hop(x0, x1, y0, 21))
        spots.append((s0 + s1) / 2)
    tr.add([(b[-1] + 16, y0)])
    c.path(tr.d(), None, S.track, 1.6, join="round")
    c.wire([(36, y0 - 46), (36, y0), (a[0], y0)], S.track, 1.6, r=12)
    for i, s in enumerate(spots):
        x, y = tr.at(s)
        spot(c, T, S, x, y, 251 + i, 0.3 + 0.7 * i / 36) if i < 37 else place(c, S, x, y, 9)
    bar(c, T, a[0] - 20, a[2] + 20, y0 + 14, "butterfly 1", [(x, str(2 - i)) for i, x in enumerate(a)])
    bar(c, T, b[0] - 12, b[-1] + 12, y0 + 14, "butterfly 2", [(x, str(15 - i)) for i, x in enumerate(b)], size=10)
    xm = (a[2] + b[0]) / 2
    c.circle(xm, y0, 9, T.bg, mix(T.gen, "#ffffff", 0.3), 1.6)
    c.path(f"M{xm - 3.4:g} {y0 - 3.4:g}l6.8 6.8M{xm - 3.4:g} {y0 + 3.4:g}l6.8 -6.8", None, mix(T.gen, "#ffffff", 0.15), 1.6, cap="round")
    factor(c, T, xm, y0 - 30)
    for x, dx, l1, l2 in ((a[0], 18, "clock 250:", "gate 2 gives $A[2,10]$"), (b[5], 0, "clock 287:", "gate 10 takes it")):
        c.ctext(x + dx, y0 + 70, l1, TXT, T.ink, 600)
        c.ctext(x + dx, y0 + 87, l2, TXT, T.ink)
        c.circle(x, y0, 4.2, T.ink)
    table(c, T, xt, 78, w["R16SDF"], 127.5)
    c.line(28, 332, W - 28, 332, T.hair, 1)

    # b: the commutator of R16MDC
    top, lane, q = 412, 17.4, 14.2
    Y = [top + lane * m for m in range(16)]
    head(c, T, 362, "b", "R16MDC", "the word waits on its lane, changes the lane, waits again")
    pre = [None] + [140 + q * r for r in range(15)]
    sw = (352, 402)
    post = [None] + [416 + q * (15 - d) for d in range(1, 16)]
    for m, y in enumerate(Y):
        c.line(92, y, sw[0], y, S.track, 1.1)
        c.line(sw[1], y, 624, y, S.track, 1.1)
        for r in range(1, m + 1):
            place(c, S, pre[r], y, 5.8)
        for d in range(1, 16 - m):
            place(c, S, post[d], y, 5.8)
    c.rect(sw[0], Y[0] - 11, sw[1] - sw[0], 15 * lane + 22, "#ffffff", "#dbe2ee", 1.2, 8)
    c.path(f"M92 {Y[K0]:.1f}H{sw[0]}C{sum(sw) / 2} {Y[K0]:.1f} {sum(sw) / 2} {Y[N0]:.1f} {sw[1]} {Y[N0]:.1f}H624", None, line, 2.6, cap="round")
    factor(c, T, 112, Y[K0])
    clock = 11
    for x, y in [(pre[1], Y[K0]), (pre[2], Y[K0])] + [(post[d], Y[N0]) for d in (5, 4, 3, 2, 1)]:
        spot(c, T, S, x, y, None, 0.4 + 0.6 * (clock - 11) / 6, 6.4)
        c.rect(x - 7, y - 21, 14, 13, T.bg, None, 0, 3, None, 0.9)
        c.ctext(x, y - 14, str(clock), 10, T.ink, 600)
        clock += 1
    for x, name in ((58, "butterfly 1"), (624, "butterfly 2")):
        c.rect(x, Y[0] - 11, 34, 15 * lane + 22, dark, None, 0, 8)
        c.text(x + 21.5, Y[0] + 7.5 * lane, name, TXT, "#ffffff", "middle", 600, rotate=-90)
    c.ctext(120, Y[0] - 24, "lane $k_0$", TXT, T.ink2)
    c.ctext(598, Y[0] - 24, "lane $n_0$", TXT, T.ink2)
    c.text(58, Y[15] + 32, "*clock 10:* $A[2,10]$ enters lane 2", TXT, T.ink)
    c.text(658, Y[15] + 32, "*clock 17:* it leaves lane 10", TXT, T.ink, "end")
    c.ctext(sum(sw) / 2, Y[15] + 27, "clock 12", TXT, T.ink)
    table(c, T, xt, 428, w["R16MDC"], 15)
    c.line(28, 722, W - 28, 722, T.hair, 1)

    # c: one address in the memory
    top, q = 792, 15.6
    Y = [top + q * m for m in range(16)]
    head(c, T, 752, "c", "Memory", "the word rests, only the address is remembered")
    xs = 226
    c.rect(xs - q / 2 - 7, Y[0] - 15, 16 * q + 14, 15 * q + 30, "#ffffff", "#dbe2ee", 1.2, 9)
    for j in range(16):
        for r in range(16):
            place(c, S, xs + r * q, Y[j], 6.2)
    j = (K0 + N0) % 16
    x = xs + K0 * q
    c.path(f"M92 {Y[K0]:.1f}C146 {Y[K0]:.1f} 136 {Y[j]:.1f} 184 {Y[j]:.1f}H{x:.1f}", None, line, 2.6, cap="round")
    factor(c, T, 112, Y[K0] + 2)
    xe = xs + 16 * q + 8
    c.path(f"M{x:.1f} {Y[j]:.1f}H{xe:.1f}C{xe + 70:.1f} {Y[j]:.1f} {xe + 70:.1f} {Y[N0]:.1f} 624 {Y[N0]:.1f}", None, line, 2.6, cap="round")
    for i in range(16):
        c.rect(xs - q / 2 - 25, Y[i] - 6.5, 16, 13, T.bg)
        c.ctext(xs - q / 2 - 17, Y[i], str(i), MICRO, T.ink2, 600)
    c.ctext(xs - q / 2 - 17, Y[0] - 17, "bank", SMALL, T.ink2)
    c.circle(x, Y[j], 13.5, "#ffffff", T.ink, 2)
    c.circle(x, Y[j], 10.6, S.full[K0])
    c.ctext(x, Y[j], "42", 11, T.ink, 600)
    for xb, name in ((58, "butterfly, now"), (624, "butterfly, later")):
        c.rect(xb, Y[0] - 11, 34, 15 * q + 22, dark, None, 0, 8)
        c.text(xb + 21.5, Y[0] + 7.5 * q, name, TXT, "#ffffff", "middle", 600, rotate=-90)
    c.text(500, Y[4] + 4, "*address 42:*", TXT, T.ink)
    c.text(500, Y[4] + 21, "bank 12, row 2,", TXT, T.ink)
    c.text(500, Y[4] + 38, "clocks 11 to 18", TXT, T.ink)
    c.text(58, Y[15] + 34, "*clock 10:* $A[2,10]$ is stored", TXT, T.ink)
    c.text(658, Y[15] + 34, "*clock 18:* it is recalled", TXT, T.ink, "end")
    table(c, T, xt, 806, w["memory"], 16)
    return c

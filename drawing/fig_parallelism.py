"""The open butterfly folded to 16, 8, 4, 2 and 1 words per clock."""
import cmath

import numpy as np

from models.memory_based import Element, read_order, run_memory_fft

from .parts import H1, SMALL, TXT, W, comb, new, times

LEVELS = ("I", "II", "III", "IV")
PLACE = {16: (24, 186), 8: (318, 186), 4: (640, 186), 2: (24, 408), 1: (560, 420)}      # left end and middle of the five drawings
XS = {16: 180, 8: 336, 4: 492, 2: 648, 1: 804}                                          # columns of the table
RW = 8                                   # width of a register


class Spy(Element):
    """The element of the model; it notes which lanes need which rotator."""

    def __init__(self, P):
        super().__init__(P)
        self.kinds = {}

    def rotate(self, level, words):
        out = super().rotate(level, [w and (1 + 0j, *w[1:]) for w in words])      # so the values are the factors
        for lane, w in enumerate(out):
            if w is not None:
                e = round(-cmath.phase(w[0]) / (cmath.pi / 8)) % 16
                if e and (e % 4 or self.kinds.get((level, lane)) != "fixed"):
                    self.kinds[level, lane] = "fixed" if e % 4 else "mj"
        return out


def rotators(P):
    """{(level, lane): "mj" or "fixed"} found by sending one group through the element."""
    pe = Spy(P)
    for slots in read_order(P) + [[None] * P] * pe.latency:
        pe.step([None if m is None else (1 + 0j, m, 16, 0) for m in slots])
    return pe.kinds, pe


def regs(c, T, x, y, n, w=RW, h=13):
    for i in range(n):
        c.rect(x + i * w + 0.4, y - h / 2, w - 0.8, h, T.card, T.edge, 1.1, 1.6)


def switch(c, T, x, ya, yb, s=7):
    c.line(x, ya, x, yb, T.ink2, 1.6)
    for y in (ya, yb):
        c.rect(x - s / 2, y - s / 2, s, s, T.bg, T.ink2, 1.6, 1)


def element(c, T, P, x0, ys, step, r, dot):
    """Draws the element of the model lane by lane: butterflies, rotators, registers and switches. Returns the right end."""
    kinds, pe = rotators(P)
    x, first = x0 + 5, len(c.body)
    for level, D in enumerate(pe.levels):
        pairs = pe.lane_pairs(level)
        if D:                            # delay, switch, delay
            for i, j in pairs:
                regs(c, T, x, ys[j], D)
            x += D * RW + 9
            for u, (i, j) in enumerate(pairs):
                switch(c, T, x + 9 * u, ys[i], ys[j])
            x += 9 * (len(pairs) - 1) + 9
            for i, j in pairs:
                regs(c, T, x, ys[i], D)
            x += D * RW + 11
        for u, (i, j) in enumerate(pairs):
            comb(c, x + (u % pe.strides[level]) * step, [ys[i], ys[j]], T.bf, 2.1, dot)
        x += (pe.strides[level] - 1) * step + r + 5
        if level < 3:
            for lane in range(P):
                if (level, lane) in kinds:
                    times(c, T, x, ys[lane], kinds[level, lane], r)
            x += r + 8
    full = run_memory_fft(np.ones(256), P)[2]["multipliers"]
    for y in ys[P - full:]:
        times(c, T, x + 1, y, "general", r + 0.4)
    lines, c.body = c.body[first:], c.body[:first]
    for y in ys:
        c.line(x0, y, x + r + 7, y, T.edge, 1.3)
    c.body += lines
    assert sum(k == "fixed" for k in kinds.values()) == run_memory_fft(np.ones(256), P)[2]["rotators"]


def serial(c, T, x0, y):
    """One word per clock: four small butterflies with delays of 8, 4, 2 and 1 words."""
    c.line(x0 - 8, y, x0 + 332, y, T.edge, 1.3)
    for (off, L, nm) in ((24, 8, "I"), (124, 4, "II"), (204, 2, "III"), (276, 1, "IV")):
        w = 30
        c.rect(x0 + off, y - 14, w, 28, T.bf, None, 0, 5)
        c.ctext(x0 + off + w / 2, y, nm, SMALL, T.on_bf, 600)
        yr, half, xc = y - 50, L * RW / 2, x0 + off + w / 2
        out = max(half + 6, 10)
        c.wire([(xc + 9, y - 14), (xc + out, yr + 17), (xc + out, yr), (xc + half, yr)], T.ink2, 1.3, r=5)
        c.wire([(xc - half, yr), (xc - out, yr), (xc - out, yr + 17), (xc - 9, y - 14)], T.ink2, 1.3, r=5, head=T.ink2, size=5.5)
        regs(c, T, xc - half, yr, L)
        c.ctext(xc, yr - 16, str(L), 10.5, T.ink2)
    for x, kind in ((89, "mj"), (179, "fixed"), (255, "mj"), (326, "general")):
        times(c, T, x0 + x, y, kind, 6.6 if kind != "general" else 7.2)


def draw(T):
    x = np.ones(256)
    info = {P: run_memory_fft(x, P)[2] for P in XS}
    c = new(T, 776, "The open butterfly folded",
            "Five processing elements of the memory-based radix-2^4 processor: sixteen, eight, four, two and one word per clock, "
            "with their adders, multipliers, registers, banks and clocks.")
    for P, (x0, _) in PLACE.items():
        y0 = 34 if P > 2 else 338
        w = c.text(x0, y0, f"{P} word{'s' if P > 1 else ''} per clock", H1, T.ink, weight=600)
        c.text(*((x0, y0 + 19) if P > 2 else (x0 + w + 14, y0)), f"a group in {16 // P} clock{'s' if P < 16 else ''}", TXT, T.ink2)
    lanes = lambda P, pitch: [PLACE[P][1] + (i - (P - 1) / 2) * pitch for i in range(P)]
    element(c, T, 16, PLACE[16][0], lanes(16, 14), 7.4, 5.4, 2.5)
    element(c, T, 8, PLACE[8][0], lanes(8, 27), 8.6, 6.2, 3)
    element(c, T, 4, PLACE[4][0], lanes(4, 52), 10, 6.4, 3.4)
    element(c, T, 2, PLACE[2][0], lanes(2, 44), 0, 6.4, 3.4)
    serial(c, T, *PLACE[1])
    # table
    rows = [
        ("Complex adders", lambda P: str(info[P]["adders"])),
        ("Adders at work", lambda P: "50 %" if P == 1 else "100 %"),
        ("Full multipliers", lambda P: str(info[P]["multipliers"])),
        ("$W_{16}$ rotators", lambda P: str(info[P]["rotators"])),
        ("Registers inside", lambda P: str(info[P]["words"])),
        ("Memory banks", lambda P: str(info[P]["banks"])),
        ("Clocks, $N=256$", lambda P: str(info[P]["clocks"])),
    ]
    for P in info:                                    # check the utilisation printed below
        used = sum(info[P]["busy"]) * 2 / (info[P]["adders"] * (info[P]["clocks"] - (16 // P - 1)))
        assert abs(used - (0.5 if P == 1 else 1)) < 1e-9, (P, used)
    y = 506
    for P, x0 in XS.items():
        c.text(x0, y - 24, f"{P} word{'s' if P > 1 else ''}", SMALL, T.ink3)
    for i, (nm, f) in enumerate(rows):
        yy = y + 28 * i
        c.line(24, yy - 15, W - 24, yy - 15, T.hair, 1)
        c.text(24, yy + 5, nm, TXT, T.ink2)
        for P, x0 in XS.items():
            c.text(x0, yy + 5, f(P), 14, T.ink, weight=600)
    yy = y + 28 * 7
    c.line(24, yy - 15, W - 24, yy - 15, T.hair, 1)
    c.text(24, yy + 5, "Bank, $x=a_1\\oplus a_0$", TXT, T.ink2)
    for P, x0 in XS.items():
        c.text(x0, yy + 5, {16: "$(a_1+a_0)\\,\\mathrm{mod}\\,16$", 8: "$(x_3\\oplus x_0,\\,x_2,\\,x_1)$", 4: "$(x_3\\oplus x_1,\\,x_2\\oplus x_0)$",
                            2: "parity of $x$", 1: "one memory"}[P], TXT, T.ink)
    # key
    yk, x = 750, 24
    comb(c, x + 5, [yk - 8, yk + 8], T.bf, 2.2, 3)
    x += 16 + c.text(x + 16, yk + 4, "radix-2 butterfly", SMALL, T.ink2) + 20
    switch(c, T, x + 5, yk - 7, yk + 7)
    x += 16 + c.text(x + 16, yk + 4, "switch: exchanges two lanes", SMALL, T.ink2) + 20
    regs(c, T, x, yk, 1)
    x += 13 + c.text(x + 13, yk + 4, "register", SMALL, T.ink2) + 20
    for kind, tx in (("mj", "$-j$"), ("fixed", "$W_{16}$ rotator"), ("general", "full multiplier")):
        times(c, T, x + 7, yk, kind, 6)
        x += 18 + c.text(x + 18, yk + 4, tx, SMALL, T.ink2) + 20
    return c

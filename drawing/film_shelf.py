"""Film: one delay of sixteen words, once as a shift register and once as a memory with a moving address.

The stream is that of the last delay of stage 1 in the R16SDF pipeline: the interim results
A[1,0..15], A[2,0..15], ... Both versions give out the same word in every clock.
"""
from .film import Film, Soft, W, smooth
from .parts import hexa
from .svgkit import num
from .theme import mix

L, GROUPS = 16, 3                        # words in the delay, colours before the film repeats
FOLLOW = 42                              # A[2,10], word 2A
Q, X0, R = 36, 208, 14.5                 # pitch and first place, radius of a word
Y1, Y2, BUS = 166, 382, 306              # belt, shelf, wire above the shelf
XI, XO = 142, 812                        # input and output


def draw(T):
    S = Soft(T)
    n = L * GROUPS
    f = Film(T, 486, "The same delay twice: a belt and a shelf",
             "Film. Above, a shift register: sixteen words move one place in every clock. Below, a memory: the words rest, and an address moves "
             "from place to place; the old word leaves and the new one takes its place. The same words come out at the same clocks.",
             n, 1.5, start=n - 0.35, still=n - 0.35)
    c = f.c
    c.text(28, 40, "The same delay twice: as a belt and as a shelf", 18, T.ink, weight=600)
    c.text(28, 62, "Sixteen interim results wait for sixteen clocks. The word with the ring is 2A, that is $A[2,10]$.", 13.5, T.ink2)
    f.counter(932, 47, [str(t) for t in range(n)], 28, T.ink, anchor="end")
    c.text(892, 47, "clock", 13.5, T.ink2, "end")
    belt(f, T, S, n)
    c.line(28, 222, W - 28, 222, T.hair, 1)
    shelf(f, T, S, n)
    counts(f, T, S)
    return f


def pearl(f, S, T, i):
    """Word i of the stream."""
    a = L + i
    if a == FOLLOW:
        f.symbol("ring", lambda: f.c.circle(0, 0, R + 4, "#ffffff", T.ink, 2.2))
    f.symbol(("word", a // L), lambda: f.c.circle(0, 0, R, S.full[a // L], None))
    f.number(hexa(a), 13.5)


def places(c, S, y):
    for r in range(L):
        c.circle(X0 + r * Q, y, R, S.place, "#d3dbe8", 1.2)


def ends(c, T, y):
    c.ctext(XI - 62, y - 7, "from the", 13, T.ink2)
    c.ctext(XI - 62, y + 10, "delay before", 13, T.ink2)
    c.ctext(XO + 62, y - 7, "to the next", 13, T.ink2)
    c.ctext(XO + 62, y + 10, "stage", 13, T.ink2)


def words(n):
    """The followed word is drawn last."""
    return [i for i in range(n) if L + i != FOLLOW] + [FOLLOW - L]


def belt(f, T, S, n):
    c = f.c
    c.text(28, 112, "Belt", 15.5, T.ink, weight=600)
    c.text(68, 112, "a shift register: all words move on by one place in every clock", 13.5, T.ink2)
    c.line(XI, Y1, XO, Y1, S.track, 2)
    places(c, S, Y1)
    ends(c, T, Y1)
    xs = [XI] + [X0 + r * Q for r in range(L)] + [XO]
    way = [(0, XI, Y1, 0, "linear"), (0.45, XI, Y1, 0, "linear"), (0.8, XI, Y1, 1, "linear")]
    way += [(1 + p, x, Y1, None, "ease-in-out") for p, x in enumerate(xs)]
    way += [(L + 2.2, XO, Y1, 1, "linear"), (L + 2.5, XO, Y1, 0, "linear")]
    look = f.cls(f.trip(way))
    for i in words(n):
        c.open(f'class="{look}" {f.at(i - 1)} transform="translate({XI} {Y1})" opacity="0"')
        pearl(f, S, T, i)
        c.close()


def shelf(f, T, S, n):
    """Place r always holds the word with n0 = r. In clock i place i mod 16 gives its old word and takes the new one."""
    c = f.c
    c.text(28, 254, "Shelf", 15.5, T.ink, weight=600)
    c.text(72, 254, "a memory: the words rest, the address moves on by one in every clock", 13.5, T.ink2)
    c.path(f"M{XI} {BUS}H{XO}", None, S.track, 2)
    c.path("".join(f"M{X0 + r * Q} {BUS}V{Y2 - R}" for r in range(L)), None, S.track, 1.4)
    c.rect(X0 - R - 12, Y2 - R - 10, (L - 1) * Q + 2 * R + 24, 2 * R + 42, None, "#dbe2ee", 1.4, 14)
    places(c, S, Y2)
    ends(c, T, BUS)
    c.text(X0 - R - 24, Y2 + R + 20, "address", 13, T.ink2, "end")
    # the address: a frame that glides to the next place
    pts = [(0, X0, Y2)]
    for r in range(1, L):
        pts += [(r - 0.10 + 0.20 * i / 4, X0 + (r - 1 + smooth(i / 4)) * Q, Y2) for i in range(5)]
    pts += [(L - 0.10 + 0.10 * i / 4, X0 + (L - 1) * (1 - smooth(i / 4)) * Q, Y2) for i in range(5)]
    f.open(f.cls(f.move(pts, period=L, own=0, tol=0)))
    c.rect(1 - Q / 2, -R - 6, Q - 2, 2 * R + 34, mix(T.gen, "#ffffff", 0.93), T.gen, 2, 10)
    f.close()
    for r in range(L):                   # the number of the place stays readable above the frame
        c.ctext(X0 + r * Q, Y2 + R + 15, f"{r:X}", 13, T.ink, 600)
    for i in words(n):
        x = X0 + i % L * Q
        b = 1 + L                        # the word arrives one clock after its own time starts
        way = [(0, XI, BUS, 0, "linear"), (0.45, XI, BUS, 0, "linear"), (0.8, XI, BUS, 1, "linear"), (1.40, XI, BUS, None, "ease-in-out"),
               (1.68, x, BUS, None, "ease-in-out"), (1.88, x, Y2, None, "linear"), (b + 0.10, x, Y2, None, "ease-in-out"),
               (b + 0.30, x, BUS, None, "ease-in-out"), (b + 0.58, XO, BUS, None, "linear"), (L + 2.2, XO, BUS, 1, "linear"), (L + 2.5, XO, BUS, 0, "linear")]
        c.open(f'class="{f.cls(f.trip(way))}" {f.at(i - 1)} transform="translate({num(x)} {Y2})" opacity="0"')
        pearl(f, S, T, i)
        c.close()


def counts(f, T, S):
    c = f.c
    for y, v, text in ((112, "16", "words written in every clock"), (254, "1", "word written in every clock")):
        w = c.text(932, y, text, 13.5, T.ink2, "end")
        c.text(932 - w - 9, y, v, 24, T.ink, "end", 600)
    c.text(28, 462, "Both give out the same word in every clock. The belt remembers by moving, the shelf remembers by the address.", 13.5, T.ink)

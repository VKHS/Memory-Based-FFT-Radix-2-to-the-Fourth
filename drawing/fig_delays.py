"""From the fifteen delays of R16SDF to one memory: how often an interim result has to be written."""
import numpy as np

from models.flowgraph import HEX
from models.pipelines import run_r16sdf

from .film import Soft
from .parts import H1, SMALL, TXT, W, new
from .theme import mix

N, CLOCK = 256, 266                      # ten clocks after the end of stage 1
Q, H, R = 16.4, 20.5, 7.5


def contents():
    """What the fifteen delays hold at the start of the clock: delay -> tags from the oldest word to the newest."""
    trace = run_r16sdf(np.ones(3 * N), N)[1]
    return {d + 1: tags for d, tags in enumerate(trace[N + CLOCK]["before"][0])}


def word(c, T, S, x, y, tag):
    """tag = (transform, stage, line). Input words of the next transform are pale."""
    _, stage, a = tag
    if stage == 0:
        c.circle(x, y, R, S.pale[a % 16], S.line[a % 16], 1)
    else:
        c.circle(x, y, R, S.full[a // 16])
    if stage and a == 42:
        c.circle(x, y, R + 1.6, None, T.ink, 1.8)
    c.ctext(x, y, HEX[a % 16], 9, T.ink, 600)


def title(c, T, x, letter, name, count, line, kind):
    c.text(x, 34, letter, H1, T.ink3, weight=600)
    c.text(x + 20, 34, name, H1, T.ink, weight=600)
    w = c.text(x + 20, 78, count, 34, T.ink, weight=600)
    c.text(x + 28 + w, 65, line[0], TXT, T.ink2)
    c.text(x + 28 + w, 81, line[1], TXT, T.ink2)
    c.text(x + 20, 104, kind, TXT, T.ink2)


def draw(T):
    S = Soft(T)
    c = new(T, 606, "From fifteen delays to one memory",
            "The interim results of stage 1 ten clocks after it has finished. As shift registers the fifteen delays write 240 words in every "
            "clock, as memories with a common address fifteen, and in one memory for both stages none: the words stay where they are.")
    held = contents()
    xs, top = (52, 366, 680), 160
    y = lambda d: top + (15 - d) * H     # delay 15 at the top, next to the input

    # a: belts
    x0 = xs[0]
    title(c, T, 24, "a", "Fifteen belts", "240", ("words written", "in every clock"), "R16SDF, each delay a shift register")
    for d in range(15, 0, -1):
        yy = y(d)
        c.line(x0 - 11, yy, x0 + 15 * Q + 11, yy, S.track, 1.3)
        if d > 1:                        # the way to the next delay
            xr, xl = x0 + 15 * Q + 14, x0 - 14
            c.wire([(xr - 4, yy), (xr, yy), (xr, yy + H / 2), (xl, yy + H / 2), (xl, yy + H), (xl + 6, yy + H)], S.track, 1.3, r=4, head=T.edge, size=4.5)
        for i, tag in enumerate(held[d]):
            word(c, T, S, x0 + (15 - i) * Q, yy, tag)
    c.wire([(x0 + 15 * Q + 10, y(1)), (x0 + 15 * Q + 26, y(1))], T.edge, 1.6, head=T.edge, size=6)
    c.text(x0 + 15 * Q + 26, y(1) + 21, "to stage 2", SMALL, T.ink2, "end")
    c.text(24, y(1) + 21, "pale: samples of the next transform", SMALL, T.ink2)

    # b: shelves
    x0 = xs[1]
    title(c, T, 338, "b", "Fifteen shelves, one address", "15", ("words written", "in every clock"), "R16SDF, each delay a small memory")
    p = CLOCK % 16
    c.rect(x0 + p * Q - 10, y(15) - 12, 20, 14 * H + 24, mix(T.gen, "#ffffff", 0.93), T.gen, 1.8, 7)
    for d in range(15, 0, -1):
        yy = y(d)
        c.rect(x0 - 11, yy - 9, 15 * Q + 22, 18, None, "#dbe2ee", 1, 7)
        for tag in held[d]:
            word(c, T, S, x0 + (tag[2] % 16) * Q, yy, tag)
        if d > 1:
            c.line(x0 + p * Q, yy + R, x0 + p * Q, yy + H - R, T.gen, 1.8)
    for i in range(16):
        if i != p:
            c.ctext(x0 + i * Q, y(15) - 20, HEX[i], 10, T.ink2)
    c.rect(x0 + p * Q - 8, y(15) - 28.5, 16, 16, T.gen, None, 0, 5)
    c.ctext(x0 + p * Q, y(15) - 20.5, HEX[p], 10.5, "#ffffff", 600)
    c.text(x0 - 15, y(15) - 16, "$n_0$", 12.5, T.ink2, "end")
    c.wire([(x0 + p * Q, y(1) + R), (x0 + p * Q, y(1) + 27)], T.gen, 2, head=T.gen, size=6)
    c.text(x0 + p * Q + 9, y(1) + 25, "to stage 2", SMALL, T.ink2)

    # c: one memory
    x0 = xs[2]
    title(c, T, 652, "c", "One memory", "0", ("interim words", "written again"), "the memory-based processor")
    c.rect(x0 - 12, top - 12, 15 * Q + 24, 15 * H + 24, None, "#dbe2ee", 1.2, 9)
    for k0 in range(16):
        yy = top + k0 * H
        for n0 in range(16):
            x = x0 + n0 * Q
            c.circle(x, yy, R, S.done if k0 == 0 else S.full[k0], S.done_line if k0 == 0 else None, 1)
            if (k0, n0) == (2, 10):
                c.circle(x, yy, R + 1.6, None, T.ink, 1.8)
            c.ctext(x, yy, HEX[n0], 9, T.ink, 600)
    c.rect(x0 - 9.6, top + H - 9.6, 15 * Q + 19.2, 19.2, None, T.gen, 1.8, 7)
    c.wire([(x0 + 15 * Q + 10, top + H), (x0 + 15 * Q + 28, top + H)], T.gen, 2, head=T.gen, size=7)
    for k0 in range(16):
        c.ctext(x0 - 21, top + k0 * H, str(k0), 10, T.ink if k0 == 1 else T.ink2, 600 if k0 == 1 else 400)
    c.ctext(x0 - 21, top - 21, "$k_0$", 12.5, T.ink2)

    yt = top + 15 * H + 64
    c.line(24, yt - 22, W - 24, yt - 22, T.hair, 1)
    text = (("A result moves until it is needed.", "In these delays it is written", "*up to 240 times*."),
            ("The words rest, but they climb down", "one shelf every 16 clocks. A result", "is written *up to 15 times*."),
            ("A result is written *once*. Stage 2", "finds it at its address and takes", "a whole row in one clock."))
    for x, lines in zip((24, 338, 652), text):
        for i, line in enumerate(lines):
            c.text(x, yt + 4 + 18 * i, line, TXT, T.ink)
    return c

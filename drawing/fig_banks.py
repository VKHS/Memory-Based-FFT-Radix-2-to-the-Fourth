"""Why the digit sum gives a memory without conflicts."""
from models.memory_based import bank_of, slot_address

from .fig_index import grid
from .parts import H1, SMALL, TXT, W, hexa, new

CELL = 17.2
X0 = (44, 358, 672)
B1, B2 = 10, 2                           # the butterflies of the two stages that share word 42


def axes(c, T, x, y, down, across):
    for i in range(16):
        c.ctext(x + (i + 0.5) * CELL, y - 8, str(i), 9.6, T.ink2)
        c.ctext(x - 11, y + (i + 0.5) * CELL, str(i), 9.6, T.ink2)
    c.text(x + 16 * CELL - 12, y - 19, f"${across}$", TXT, T.ink)
    c.ctext(x - 12, y + 16 * CELL + 10, f"${down}$", TXT, T.ink)


def draw(T):
    c = new(T, 566, "Conflict-free bank map",
            "Left: the bank is the high digit of the address, and the sixteen words of a stage-2 butterfly lie in one bank. "
            "Middle: the bank is the digit sum modulo 16, and every row and every column holds all sixteen banks. "
            "Right: the same map seen as sixteen memories of sixteen words.")
    y0, size = 104, 16 * CELL
    maps = [lambda a1, a0: a1, lambda a1, a0: bank_of(16 * a1 + a0, 8, 16)]
    heads = [("a", "Simple map: conflicts", "bank $= a_1$"),
             ("b", "Digit-sum map: no conflicts", "bank $= (a_1+a_0)\\,\\mathrm{mod}\\,16$"),
             ("c", "The sixteen memories", "row $= a_1$; hexadecimal addresses $a$")]
    for x, (letter, t, sub) in zip(X0, heads):
        c.text(x - 20, 34, letter, H1, T.ink3, weight=600)
        c.text(x, 34, t, H1, T.ink, weight=600)
        c.text(x, 55, sub, TXT, T.ink2)
    for x, f in zip(X0, maps):
        axes(c, T, x, y0, "a_1", "a_0")
        grid(c, T, x, y0, CELL, lambda a, d, f=f: str(f(a, d)), lambda a, d, f=f: T.data[f(a, d)],
             lambda a, d, f=f: T.on_data[f(a, d)], weight=600, size=9, gap=0.5, r=2.4)
        c.rect(x + B1 * CELL - 1.2, y0 - 1.2, CELL + 2.4, size + 2.4, None, T.ink, 2, 4)
        c.rect(x - 1.2, y0 + B2 * CELL - 1.2, size + 2.4, CELL + 2.4, None, T.ink, 2, 4, dash="5 3")
    # c: physical view
    x = X0[2]
    where = {(bank_of(a, 8, 16), a >> 4): a for a in range(256)}
    for i in range(16):
        c.rect(x + i * CELL + 0.5, y0 - 17, CELL - 1, 14, T.data[i], None, 0, 2.4)
        c.ctext(x + (i + 0.5) * CELL, y0 - 10, str(i), 9, T.on_data[i], 600)
        c.ctext(x - 11, y0 + (i + 0.5) * CELL, str(i), 9.6, T.ink2)
    c.text(x + size, y0 - 23, "bank", SMALL, T.ink, "end")
    c.ctext(x - 13, y0 + size + 10, "row", SMALL, T.ink)
    grid(c, T, x, y0, CELL, lambda r, j: hexa(where[j, r]), lambda r, j: T.tint[j], size=8.6, gap=0.5, r=2.4)
    for m in range(16):
        a = slot_address(8, 0, B1, m)
        c.rect(x + bank_of(a, 8, 16) * CELL + 1, y0 + (a >> 4) * CELL + 1, CELL - 2, CELL - 2, None, T.ink, 1.9, 3.4)
    c.rect(x - 1.2, y0 + B2 * CELL - 1.2, size + 2.4, CELL + 2.4, None, T.ink, 2, 4, dash="5 3")
    # verdicts
    y = y0 + size + 44
    c.line(24, y - 20, W - 24, y - 20, T.hair, 1)

    def verdict(x, yv, solid, title, banks, text):
        c.rect(x, yv - 10, 18, 13, None, T.ink, 1.8, 3, dash=None if solid else "4 2.5")
        c.text(x + 25, yv, title, TXT, T.ink, weight=600)
        for i, j in enumerate(banks):
            c.rect(x + i * 17.2, yv + 9, 16, 15, T.data[j], None, 0, 3)
            c.ctext(x + 8 + i * 17.2, yv + 16.5, str(j), 9.6, T.on_data[j], 600)
        c.text(x, yv + 42, text, TXT, T.ink2)
    s1 = [slot_address(8, 0, B1, m) for m in range(16)]
    s2 = [slot_address(8, 1, B2, m) for m in range(16)]
    assert 42 in s1 and 42 in s2
    for x, f, t2 in ((X0[0], maps[0], "sixteen words in one bank: 16 clocks"), (X0[1], maps[1], "again one word from every bank")):
        verdict(x, y + 4, True, f"stage 1, butterfly {B1}", [f(a >> 4, a & 15) for a in s1], "one word from every bank: 1 clock")
        verdict(x, y + 74, False, f"stage 2, butterfly {B2}", [f(a >> 4, a & 15) for a in s2], t2)
    x = X0[2]
    c.rect(x, y - 6, 18, 13, None, T.ink, 1.8, 3)
    c.text(x + 25, y + 4, f"stage 1, butterfly {B1}", TXT, T.ink, weight=600)
    c.text(x, y + 23, "bank $j$ is read at row $(j-b)\\,\\mathrm{mod}\\,16$", TXT, T.ink2)
    c.rect(x, y + 64, 18, 13, None, T.ink, 1.8, 3, dash="4 2.5")
    c.text(x + 25, y + 74, f"stage 2, butterfly {B2}", TXT, T.ink, weight=600)
    c.text(x, y + 93, "all banks are read at row $b$", TXT, T.ink2)
    c.text(x, y + 116, "Both need word 2A: bank 12, row 2.", TXT, T.ink)
    return c

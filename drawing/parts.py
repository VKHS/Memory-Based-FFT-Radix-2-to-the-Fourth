"""Pieces shared by the figures."""
from models.flowgraph import HEX, classify

from .svgkit import Canvas, text_width

W = 960                       # every figure has this width, so type sizes match across figures
H1, TXT, SMALL, MICRO = 15.5, 13, 11.5, 10


def hexa(a):
    """Address or line number as two hexadecimal digits."""
    return HEX[a >> 4] + HEX[a & 15]


def new(T, height, title, desc):
    return Canvas(W, height, title, desc, T.bg)


def heading(c, T, x, y, letter, title, sub=None, width=None):
    """Panel letter, title and one line of explanation."""
    dx = 0
    if letter:
        c.text(x, y, letter, H1, T.ink3, weight=600)
        dx = 20
    c.text(x + dx, y, title, H1, T.ink, weight=600)
    if sub:
        for i, line in enumerate(sub if isinstance(sub, (list, tuple)) else [sub]):
            c.text(x + dx, y + 20 + 17 * i, line, TXT, T.ink2)


def rotation_mark(c, T, x, y, e, N, h=11.5, size=MICRO, w=None, label=None):
    """Marks a multiplication by W_N^e on a line; nothing is drawn for a factor of one."""
    kind = classify(e, N)
    if kind == "one":
        return
    label = label if label is not None else ("$-j$" if kind == "mj" else str(e % N))
    w = w or max(17, text_width(label, size, 600) + 8)
    if kind == "mj":
        c.rect(x - w / 2, y - h / 2, w, h, T.bg, T.mj, 1.1, h / 2)
        c.ctext(x, y, label, size, T.on_mj, 600)
    elif kind == "fixed":
        c.rect(x - w / 2, y - h / 2, w, h, T.fix, None, 0, h / 2)
        c.ctext(x, y, label, size, T.on_fix, 600)
    else:
        c.rect(x - w / 2, y - h / 2, w, h, T.gen, None, 0, h / 2)
        c.ctext(x, y, label, size, T.on_gen, 600)


def rotation_key(c, T, x, y, items=("general", "fixed", "mj"), size=SMALL, gap=22):
    """Legend for the three kinds of rotation."""
    text = {
        "general": ("full complex multiplier", "$W$"),
        "fixed": ("fixed multiple of 22.5°", "$W_{16}$"),
        "mj": ("swap and sign, free", "$-j$"),
    }
    for it in items:
        lab, sym = text[it]
        w = 28
        if it == "general":
            c.rect(x, y - 8, w, 16, T.gen, None, 0, 8)
            c.ctext(x + w / 2, y, sym, size, T.on_gen, 600)
        elif it == "fixed":
            c.rect(x, y - 8, w, 16, T.fix, None, 0, 8)
            c.ctext(x + w / 2, y - 1, sym, size, T.on_fix, 600)
        else:
            c.rect(x, y - 8, w, 16, T.bg, T.mj, 1.2, 8)
            c.ctext(x + w / 2, y, sym, size, T.on_mj, 600)
        x += w + 7
        x += c.text(x, y + size * 0.35, lab, size, T.ink2) + gap
    return x


def comb(c, x, ys, color, sw=2.2, r=3.3, ring=None):
    """A butterfly in the flow graph: one spine with a dot on every line it combines."""
    c.line(x, ys[0], x, ys[-1], color, sw, cap="round")
    for y in ys:
        if ring:
            c.circle(x, y, r + 1.2, ring)
        c.circle(x, y, r, color)


def block(c, T, x, y, w, h, label, sub=None, r=7, size=TXT):
    """A butterfly unit."""
    c.rect(x, y, w, h, T.bf, None, 0, r)
    if sub:
        c.ctext(x + w / 2, y + h / 2 - 8, label, size, T.on_bf, 600)
        c.ctext(x + w / 2, y + h / 2 + 9, sub, SMALL, T.on_bf)
    else:
        c.ctext(x + w / 2, y + h / 2, label, size, T.on_bf, 600)


def times(c, T, x, y, kind="general", r=10):
    """A multiplier symbol: a circle with a cross, in the colour of its kind."""
    fill = {"general": T.gen, "fixed": T.fix, "mj": T.bg}[kind]
    ink = {"general": T.on_gen, "fixed": T.on_fix, "mj": T.on_mj}[kind]
    c.circle(x, y, r, fill, T.mj if kind == "mj" else None, 1.4)
    k = r * 0.42
    c.path(f"M{x - k:.2f} {y - k:.2f}L{x + k:.2f} {y + k:.2f}M{x - k:.2f} {y + k:.2f}L{x + k:.2f} {y - k:.2f}",
           None, ink, 1.7, cap="round")

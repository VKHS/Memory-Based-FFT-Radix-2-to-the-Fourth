"""The memory-based machine: banks, rotators, processing element, write-back loop."""
from models.flowgraph import bitrev
from models.memory_based import bank_of, run_memory_fft

from .parts import MICRO, TXT, hexa

LANE = 21
CW = 17.5                                  # width of one memory word


def states(x_len=256, element="radix16", P=16):
    """For every clock: how many stages each address has seen when the clock starts."""
    import numpy as np
    _, trace, _ = run_memory_fft(np.ones(x_len), P, element)
    done = [0] * x_len
    out = []
    for row in trace:
        out.append((list(done), row))
        if row["write"]:
            for a in row["write"]["addr"]:
                done[a] += 1
    out.append((list(done), None))
    return out


def word_color(T, a, stage, element="radix16"):
    """Colour of the word at address a: the butterfly it waits for."""
    if stage == 0:
        return T.tint[a % 16], T.ink
    if stage == 1:
        k0 = a // 16 if element == "radix16" else bitrev(a // 16, 4)
        return T.data[k0], T.on_data[k0]
    return T.row, T.ink


def banks(c, T, x, top, done, addr=(), label=True, cw=CW, lane=LANE, h=16.5, element="radix16", size=8.6):
    """Sixteen banks as sixteen rows of sixteen words, with the address in every word as two hexadecimal digits."""
    where = {(bank_of(a, 8, 16), a >> 4): a for a in range(256)}
    for j in range(16):
        y = top + j * lane
        for r in range(16):
            a = where[j, r]
            fill, ink = word_color(T, a, done[a], element)
            c.rect(x + r * cw + 0.6, y - h / 2, cw - 1.2, h, fill, None, 0, 2.6)
            c.ctext(x + (r + 0.5) * cw, y, hexa(a), size, ink, 500)
            if a in addr:
                c.rect(x + r * cw - 0.3, y - h / 2 - 1, cw + 0.6, h + 2, None, T.ink, 1.8, 3.6)
        if label:
            c.ctext(x - 11, y, str(j), MICRO + 0.5, T.ink, 600)


def rotator(c, T, x, w, top, source, colors, label, lane=LANE):
    """source[m] = lane at the left that is connected to lane m at the right."""
    c.rect(x, top - 12, w, 15 * lane + 24, T.panel, T.edge, 1.2, 7)
    for m in range(16):
        y0, y1 = top + source[m] * lane, top + m * lane
        xm = x + w / 2
        c.path(f"M{x + 5:.1f} {y0:.1f}C{xm:.1f} {y0:.1f} {xm:.1f} {y1:.1f} {x + w - 5:.1f} {y1:.1f}", None, colors[m], 1.9, cap="round")
    c.ctext(x + w / 2, top - 25, label, TXT, T.ink)


def exponents(c, T, x, top, e, lane=LANE, general=range(1, 16)):
    """The fifteen full multipliers with the exponent they apply now."""
    for m in range(16):
        if m in general:
            y = top + m * lane
            active = e is not None
            c.rect(x - 14, y - 7.5, 28, 15, T.gen if active else T.gen_t, None, 0, 7.5)
            c.ctext(x, y, str(e[m]) if active else "1", MICRO, T.on_gen if active else T.gen_d, 600)

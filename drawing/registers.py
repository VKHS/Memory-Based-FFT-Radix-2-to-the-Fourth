"""Delay-feedback pipelines drawn register by register. 255 registers in a row look like a bar code: one bar is one word."""
from models.flowgraph import bitrev

from .parts import SMALL, TXT
from .theme import mix

CELL, CELL2, H = 2.25, 4.4, 30           # one register of the first and of the second stage, height
X_IN, X_S1, X_OUT1, X_MUL, X_IN2, X_S2, X_OUT2 = 54, 64, 708, 730, 752, 760, 896
S1, S2 = 636, 130                        # width of the first and the second hexadecimal stage


def word_style(T, tag, radix, now=0):
    """Fill and cap of a register: the colour names the radix-16 butterfly the word waits for. A cap marks the next transform."""
    if tag is None:
        return "#eef1f6", None
    tr, s, j = tag
    group = 4 if radix == 2 else 1
    if s < group:                          # still inside the first hexadecimal stage
        col = T.data[j % 16]
        fill = mix(T.tint[j % 16], col, 0.6 * s / group)
    elif s < 2 * group:
        k0 = j // 16 if radix == 16 else bitrev(j // 16, 4)
        col = T.data[k0]
        fill = mix(col, T.bf, 0.34 * (s - group) / group)
    else:
        return T.row, None                 # finished: only waits to leave
    if tr > now:
        return mix(col, "#ffffff", 0.86), col
    return fill, None


def cells_r16(L, x, width, cell):
    """Left edges of the 15 L registers, box 15 (next to the input) first, newest word first."""
    gap = (width - 15 * L * cell) / 14
    return [[x + b * (L * cell + gap) + i * cell for i in range(L)] for b in range(15)]


def cells_r2(lengths, x, width, cell):
    gap = (width - sum(lengths) * cell) / (len(lengths) - 1)
    boxes = []
    for L in lengths:
        boxes.append([x + i * cell for i in range(L)])
        x += L * cell + gap
    return boxes


def register(c, T, x, y, tag, radix, extra="", now=0, w=CELL, h=H):
    fill, cap = word_style(T, tag, radix, now)
    g = 0.18 if w < 4 else 0.5
    c.rect(x + g, y, w - 2 * g, h, fill, None, 0, 0.7 if w < 4 else 1.4, extra=extra)
    if cap:
        c.rect(x + g, y, w - 2 * g, 4, cap, None, 0, 0.7 if w < 4 else 1.4, extra=extra)


def link(c, T, pts, active, head=True, r=5):
    col = T.ink if active else T.row
    c.wire(pts, col, 1.5 if active else 1, r=r, head=col if head else None, size=5.5)


def ports(c, T, ym, yb, x_in, x_first, x_last, x_out, comp):
    """Input and output of a stage: through the butterfly when it computes, along the delay when it fills."""
    for active, pts, head in sorted((
        (comp, [(x_in, ym), (x_in, yb - 1)], True),
        (comp, [(x_out, yb), (x_out, ym + 4)], True),
        (not comp, [(x_in, ym), (x_first, ym)], False),
        (not comp, [(x_last, ym), (x_out, ym)], False),
    ), key=lambda u: u[0]):
        link(c, T, pts, active, head)
    c.circle(x_in, ym, 2.4, T.ink)
    c.circle(x_out, ym, 2.4, T.ink)


def feedback(c, T, box, cell, y, yb, comp):
    """The two wires between a delay and its butterfly."""
    xl, xr = box[0] + min(cell / 2, 2), box[-1] + cell - min(cell / 2, 2)
    if xr - xl > 7:
        link(c, T, [(xr, y + H + 2), (xr, yb - 1)], comp)
        link(c, T, [(xl, yb), (xl, y + H + 3)], comp)
    else:
        col, xm = T.ink if comp else T.row, (xl + xr) / 2
        c.wire([(xm, yb - 1), (xm, y + H + 3)], col, 1.4 if comp else 1, head=col, tail=col, size=4.5)


def stage_r16(c, T, x, y, width, L, tags, mode, x_in, x_out, labels=("computes", "idle"), now=0, cell=CELL):
    """One radix-16 stage: fifteen boxes of L registers above a wide butterfly block."""
    boxes = cells_r16(L, x, width, cell)
    comp = mode == "compute"
    yb = y + H + 32
    ports(c, T, y + H / 2, yb, x_in, x, x + width, x_out, comp)
    for box, tg in zip(boxes, reversed(tags)):      # tags[0] is the box next to the output
        for xi, tag in zip(box, reversed(tg)):      # tags run from the oldest to the newest
            register(c, T, xi, y, tag, 16, now=now, w=cell)
    for i, box in enumerate(boxes):
        feedback(c, T, box, cell, y, yb, comp)
        if i < 14:                                  # chain between two boxes
            c.line(box[-1] + cell + 0.3, y + H / 2, boxes[i + 1][0] - 0.3, y + H / 2, T.row if comp else T.ink, 1 if comp else 1.8)
    c.rect(x_in - 6, yb, x_out - x_in + 12, 30, T.bf if comp else T.bf2, None, 0, 7)
    c.ctext((x_in + x_out) / 2, yb + 15, labels[0] if comp else labels[1], TXT, T.on_bf if comp else T.ink3, 600)
    return yb


def stage_r2(c, T, box, y, tags, mode, x_in, x_out, label, now=0, cell=CELL):
    """One radix-2 level: L registers above its butterfly."""
    comp = mode == "compute"
    yb = y + H + 32
    x, width = box[0], len(box) * cell
    ports(c, T, y + H / 2, yb, x_in, x, x + width, x_out, comp)
    for xi, tag in zip(box, reversed(tags[0])):
        register(c, T, xi, y, tag, 2, now=now, w=cell)
    feedback(c, T, box, cell, y, yb, comp)
    pad = 5 if len(box) * cell > 20 else 3
    c.rect(x_in - pad, yb, x_out - x_in + 2 * pad, 30, T.bf if comp else T.bf2, None, 0, 6)
    c.ctext((x_in + x_out) / 2, yb + 15, label, TXT if width > 20 else SMALL, T.on_bf if comp else T.ink3, 600)
    return yb

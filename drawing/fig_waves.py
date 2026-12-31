"""Word 42 in the waveforms of the three Verilog machines, drawn from the simulation (tb/word-42.csv, see tb/waves.py)."""
import csv
import os

from .fig_code import badge
from .film import Soft
from .parts import H1, SMALL, TXT, new
from .svgkit import text_width
from .theme import mix

WORD = 42
SHOWN = ((0, 0), (42, 42), (249, 298))                 # clocks with a column of their own
X0, CW, GAP = 282, 12.0, 15
SIZE = 9.7                                              # signal names
TABLE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tb", "word-42.csv")

HEADS = {
    "flow graph": ("Flow graph", "r16_flow", "*a column:* the word passes all signals in the same clock"),
    "pipeline": ("Pipeline", "r16_pipeline", "*a staircase:* 37 registers hold the interim result, each for one clock"),
    "memory-based": ("Memory-based", "r16_memory", "*a bar:* one address holds the interim result for 8 clocks"),
}
BADGES = {("flow graph", "B[42]"): 4, ("flow graph", "C[42]"): 1, ("pipeline", "stage_1.work"): 3, ("pipeline", "C"): 4,
          ("pipeline", "stage_1.gate[2].hold.belt.place[0]"): 1, ("pipeline", "stage_2.gate[15].hold.belt.place[0]"): 1,
          ("pipeline", "stage_2.work"): 3, ("memory-based", "run"): 3, ("memory-based", "C[2]"): 4, ("memory-based", "memory[12].ram.word[2]"): 1}


def rows():
    """{machine: {signal: [(first, last, transform, word, line)]}} in the order of the file"""
    out = {}
    with open(TABLE, encoding="ascii") as fh:
        for r in csv.DictReader(fh):
            out.setdefault(r["machine"], {}).setdefault(r["signal"], []).append(
                (int(r["first"]), int(r["last"]), r["transform"], r["word"], int(r["line"] or -1)))
    return out


def edge(t):
    """x of the rising edge that opens clock t; clocks without a column share the gaps."""
    x = X0
    for i, (a, b) in enumerate(SHOWN):
        if t <= b + 1:
            return x + (max(t, a) - a) * CW
        x += (b + 1 - a) * CW
        if i + 1 < len(SHOWN) and t < SHOWN[i + 1][0]:
            return x + GAP * (t - b - 1) / (SHOWN[i + 1][0] - b - 1)
        x += GAP
    return x - GAP


def seen(a, b):
    return any(a <= q and b >= p for p, q in SHOWN)


def look(T, S, word, line, me):
    """Fill, outline and ink of a word: pale before the first stage, full after it, grey when it is finished."""
    if word == "next":
        return "#f4f6fa", "#dfe5ee", T.ink3
    if word == "x":
        fill, rim, soft = S.pale[line % 16], S.line[line % 16], 0.35
    elif word == "X":
        fill, rim, soft = S.done, S.done_line, 0.3
    else:
        fill, rim, soft = S.full[line // 16], S.full[line // 16], 0.62
    return (fill, rim, T.ink) if me else (mix(fill, "#ffffff", soft), mix(rim, "#ffffff", 0.55), T.ink2)


def outline(x, x1, y, h):
    y0, y1, s = y + 0.7, y + h - 0.7, 2.2 if h > 12 else 1.4
    ym = (y0 + y1) / 2
    return f"M{x:.1f} {ym:.1f}L{x + s:.1f} {y0:.1f}H{x1 - s:.1f}L{x1:.1f} {ym:.1f}L{x1 - s:.1f} {y1:.1f}H{x + s:.1f}Z"


def shape(c, x, x1, y, h, fill, rim, sw):
    c.path(outline(x, x1, y, h), fill, rim, sw, join="round")


def cell(c, T, S, a, b, y, h, transform, word, line, name, bag=None):
    """A word on a signal from clock a to clock b, as a waveform viewer draws it. A bag collects the shapes of one colour."""
    x, x1, ym, me = edge(a) + 0.5, edge(b + 1) - 0.5, y + h / 2, line == WORD and transform == "0"
    fill, rim, ink = look(T, S, word if transform == "0" else "next", line, me)
    if bag is not None:
        if not me:
            bag.setdefault((fill, rim), []).append(outline(x, x1, y, h))
        return
    if me:
        shape(c, x, x1, y, h, fill, T.ink, 1.6)
    show = [(max(x, edge(p)), min(x1, edge(q + 1))) for p, q in SHOWN if a <= q and b >= p]
    left, right = max(show, key=lambda s: s[1] - s[0])
    if name and me and right - left > 90:
        c.ctext((left + right) / 2, ym, name, 10.4, ink, 600)
    elif me and h > 12:
        c.ctext((left + right) / 2, ym, str(line), 8, ink, 700)
    elif right - left > 60 and h > 7:
        c.ctext((left + right) / 2, ym, str(line), 8.4, ink)


def level(c, T, S, y, h, spans):
    """A signal of one bit."""
    lo, hi = y + h - 2.5, y + 2.5
    at = lambda t: next(v for a, b, _, v, _ in spans if a <= t <= b)
    for p, q in SHOWN:
        d = ""
        for t in range(p, q + 1):
            yy = hi if at(t) == "1" else lo
            if at(t) == "1":
                c.rect(edge(t), hi, CW, lo - hi, mix(S.busy, "#ffffff", 0.84))
            d += (f"M{edge(t):.1f} {yy:.1f}" if t == p else f"V{yy:.1f}") + f"H{edge(t) + CW:.1f}"
        c.path(d, None, S.busy, 1.3, join="round")


def draw(T):
    S = Soft(T)
    data = rows()
    height = lambda s: 7.2 if "stage_1.gate" in s else 9.2 if "place" in s else 15 if s.endswith("word[2]") else 10.4 if "word[" in s else 14.4
    top, tops = 92, {}
    for m, signals in data.items():
        tops[m] = top
        top += sum(map(height, signals)) + 46
    H = round(top - 46 + 22)
    c = new(T, H, "Word 42 in the waveforms of the simulation",
            "Waveforms of the radix-16 machines. In the flow graph word 42 is a column: all signals hold it in clock 0. In the pipeline it is a "
            "staircase from clock 250 to clock 297: every clock another register holds it. In the memory-based processor it is a bar: address 2 "
            "of bank 12 holds the sample until clock 266, the interim result from clock 267 to 274 and the result from clock 275 to 330.")
    # colours of the words
    for x, y, word, text in ((28, 16, "x", "sample"), (110, 16, "C", "interim result"), (28, 38, "X", "result"), (110, 38, "next", "next transform")):
        shape(c, x, x + 22, y, 14, *look(T, S, word, WORD, word != "next")[:2], 0.9)
        c.text(x + 29, y + 11, text, SMALL, T.ink2)
    # clocks
    c.text(X0 - 12, 27, "clock", SMALL, T.ink2, "end")
    c.code(X0 - 12 - 3 * 0.6 * SIZE, 48, "clk", SIZE, T.ink)
    marks = {0, 42, 250, 266, 274, 282, 287, 297}
    for a, b in SHOWN:
        d = f"M{edge(a):.1f} 51"
        for t in range(a, b + 1):
            if t in marks:
                c.ctext(edge(t) + CW / 2, 23, str(t), SMALL, T.ink, 600)
            d += f"V39.5H{edge(t) + CW / 2:.1f}V51H{edge(t) + CW:.1f}"
        c.path(d, None, T.ink2, 1.2, join="round")
    # machines
    for m, signals in data.items():
        y = tops[m]
        name, module, text = HEADS[m]
        w = c.text(28, y - 12, name, H1, T.ink, weight=600)
        w += c.code(28 + w + 12, y - 12, module, 10.4, T.ink2) + 12
        c.text(X0, y - 12, text, TXT, T.ink)
        bottom = y + sum(map(height, signals))
        for a, b in SHOWN:
            for t in range(a, b + 2):
                c.line(edge(t) if t <= b else edge(b) + CW, y, edge(t) if t <= b else edge(b) + CW, bottom, T.hair, 0.8 if t % 8 else 1.3)
        yy, bag = y, {}
        for s, spans in signals.items():
            for q in spans if spans[0][2] else ():
                if seen(q[0], q[1]):
                    cell(c, T, S, q[0], q[1], yy, height(s), *q[2:], None, bag)
            yy += height(s)
        for (fill, rim), d in bag.items():
            c.path("".join(d), fill, rim, 0.6, join="round")
        for s, spans in signals.items():
            h = height(s)
            short = s
            if "stage_1.gate" in s:      # one name for the sixteen registers of a delay
                short = s if s.endswith("place[0]") else ""
                if s.endswith("place[7]"):
                    c.text(X0 - 12, y - 2, "one row for each", 11, T.ink2, "end")
                    c.text(X0 - 12, y + 11, "of its 16 registers", 11, T.ink2, "end")
            elif "word[" in s and not s.endswith("word[0]"):
                short = s[s.rindex("word["):]
            size = SIZE if "gate" not in s else 8.8
            left = X0 - 12 - len(short) * 0.6 * size
            c.code(left, y + h / 2 + 3.1, short, size, T.ink if any(q[4] == WORD and q[2] == "0" for q in spans) or not spans[0][2] else T.ink2)
            if (m, s) in BADGES:
                badge(c, S, left - 13, y + h / 2, BADGES[m, s], 7.2)
            if not spans[0][2]:
                level(c, T, S, y, h, [q for q in spans if q[0] <= SHOWN[-1][1]])
            else:
                for q in sorted(spans, key=lambda q: (q[4] == WORD and q[2] == "0")):
                    if seen(q[0], q[1]):
                        cell(c, T, S, q[0], q[1], y, h, *q[2:], {"x": "42: the sample $x[42]$", "C": "42: interim result", "X": "42: the result $X[162]$"}.get(q[3]))
            y += h
        if m == "flow graph":
            text = "Nothing waits: a new transform can come in with every clock."
            c.rect(edge(249) + 6, (y + tops[m]) / 2 - 12, text_width(text, TXT) + 16, 24, T.bg)
            c.text(edge(249) + 14, (y + tops[m]) / 2 + 4.5, text, TXT, T.ink2)
        # clocks that are left out
        for (_, b), (a, _) in zip(SHOWN, SHOWN[1:]):
            x = edge(b) + CW
            c.rect(x + 0.6, tops[m] - 1, GAP - 1.2, bottom - tops[m] + 2, T.bg, None, 0, 0, None, 0.8)
    for (_, b), (a, _) in zip(SHOWN, SHOWN[1:]):
        for i in (-1, 0, 1):
            c.circle(edge(b) + CW + GAP / 2 + 4 * i, 45, 1, T.ink3)
    return c

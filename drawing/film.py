"""Moving graphics: words that glide from place to place, one step per clock.

A film is an ordinary SVG image. All motion is written as CSS keyframes, so it plays
without a script. Times are given in clocks; one clock lasts Film.seconds. A program that
does not play CSS, for example an office program, shows the picture of the clock Film.still.
"""
import math
import re

from .svgkit import Canvas, num
from .theme import mix

W = 960
R = 11                                   # radius of a word
TAG = re.compile(r"<(/?)(\w+)((?:\s[^<>]*?)?)(/?)>")


def ease(t, k=0.86):
    """Position between two registers: slow at the clock edge, never at a full stop."""
    return t - k * math.sin(2 * math.pi * t) / (2 * math.pi)


def smooth(t):
    return t * t * (3 - 2 * t)


def simplify(points, tol=0.12):
    """Drop samples (time, value, …) that linear motion between their neighbours reproduces."""
    keep, i = [0], 0
    while i < len(points) - 1:
        j = i + 1
        while j + 1 < len(points):
            a, b = points[i], points[j + 1]
            span = b[0] - a[0] or 1
            if any(abs(a[q] + (b[q] - a[q]) * (p[0] - a[0]) / span - p[q]) > tol
                   for p in points[i + 1:j + 1] for q in range(1, len(a))):
                break
            j += 1
        keep.append(j)
        i = j
    return [points[i] for i in keep]


def value_at(track, t):
    """Values at time t in a list of (time, value, …), by linear interpolation."""
    if t <= track[0][0]:
        return track[0][1:]
    for a, b in zip(track, track[1:]):
        if t <= b[0]:
            u = 1 if a[0] == b[0] else (t - a[0]) / (b[0] - a[0])
            return tuple(p + (q - p) * u for p, q in zip(a[1:], b[1:]))
    return track[-1][1:]


EASES = {"ease-in-out": (0.42, 0, 0.58, 1), "ease-in": (0.42, 0, 1, 1), "ease-out": (0, 0, 0.58, 1)}


def eased(name, u):
    """The timing functions of CSS."""
    if name == "step-end":
        return 0.0 if u < 1 else 1.0
    if name == "linear":
        return u
    if name.startswith("steps("):
        n = int(name[6:-1])
        return math.floor(u * n + 1e-6) / n
    (x1, y1, x2, y2), lo, hi = EASES[name], 0.0, 1.0
    for _ in range(30):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if 3 * m * (1 - m) ** 2 * x1 + 3 * m * m * (1 - m) * x2 + m ** 3 < u else (lo, m)
    return 3 * lo * (1 - lo) ** 2 * y1 + 3 * lo * lo * (1 - lo) * y2 + lo ** 3


def between(frames, percent, timing):
    """The declarations of keyframes at a moment, as SVG attributes. A keyframe may set only some of them."""
    keys, out = {}, {}
    for p, text in frames:
        rules = dict(d.split(":", 1) for d in text.split(";"))
        own = rules.pop("animation-timing-function", timing)
        for name, value in rules.items():
            keys.setdefault(name, []).append((p, value, own))
    for name, track in keys.items():
        a, b = next((p, q) for p, q in zip(track, track[1:]) if percent <= q[0])
        u = eased(a[2], (percent - a[0]) / (b[0] - a[0])) if a[0] < b[0] else 0.0
        value, goal = a[1], b[1]
        if value.startswith("#"):
            out[name] = mix(value, goal, u)
            continue
        numbers = iter(re.findall(r"-?\d*\.?\d+", goal))
        value = re.sub(r"-?\d*\.?\d+", lambda m: num(float(m[0]) + (float(next(numbers)) - float(m[0])) * u), value)
        value = re.sub(r"(?<=\d)(px|deg)", "", value).replace("translateY(", "translate(0,").replace("scaleY(", "scale(1,")
        out[name] = value
    return out


class Film:
    def __init__(self, T, height, title, desc, clocks, seconds, start=0.0, unit="clock", early=0, active=None, still=None):
        # early: clocks before clock 0; active: number of clocks before a pause at the end; still: clock of the picture without motion
        self.T, self.clocks, self.seconds, self.start = T, clocks, seconds, start
        self.still, self.tracks = start if still is None else still, {}
        self.unit, self.early, self.active = unit, early, active or clocks
        self.c = Canvas(W, height, title, desc)
        self.c.rect(0.5, 0.5, W - 1, height - 1, T.bg, "#e4e9f2", 1, 16)
        self.rules, self.names, self.classes, self.symbols = [], {}, {}, {}
        self.digits = 2                  # decimals of the percentages in the keyframes

    # -- timing
    def shift(self, clock, period=None):
        """Delay in seconds of something whose own time starts at this clock."""
        period = period or self.clocks
        return ((clock - self.start) % period - period) * self.seconds

    def at(self, clock):
        """Attribute for a group whose animations start at this clock."""
        return f'style="--d:{num(self.shift(clock))}s"'

    # -- keyframes
    def _keys(self, frames):
        body = "".join(f"{percent(p, self.digits)}%{{{d}}}" for p, d in frames)
        if body not in self.names:
            self.names[body] = f"k{len(self.names)}"
            self.rules.append(f"@keyframes {self.names[body]}{{{body}}}")
        return self.names[body]

    def cls(self, *tracks):
        """Class for one or more tracks (frames, period in clocks, timing, own start or None)."""
        parts, delays = [], []
        for frames, period, timing, own in tracks:
            parts.append(f"{self._keys(frames)} {num(period * self.seconds)}s {timing} infinite")
            delays.append(f"var(--d,{num(self.shift(0))}s)" if own is None else f"{num(self.shift(own, period))}s")
        rule = f"animation:{','.join(parts)};animation-delay:{','.join(delays)}"
        if rule not in self.classes:
            self.classes[rule] = f"c{len(self.classes)}"
            self.tracks[self.classes[rule]] = tracks
            self.rules.append(f".{self.classes[rule]}{{{rule}}}")
        return self.classes[rule]

    def track(self, points, css, period=None, own=None, timing="linear", tol=0.12):
        """points = [(clock, value, …), …] inside one period; css turns the values into a declaration."""
        period = period or self.clocks
        pts = simplify(points, tol) if tol else points
        if pts[0][0] > 0:
            pts = [(0, *pts[0][1:])] + pts
        if pts[-1][0] < period:
            pts = pts + [(period, *pts[-1][1:])]
        return ([(100 * p[0] / period, css(*p[1:])) for p in pts], period, timing, own)

    def move(self, points, **kw):
        return self.track(points, lambda x, y: f"transform:translate({num1(x)}px,{num1(y)}px)", **kw)

    def fade(self, points, **kw):
        kw.setdefault("tol", 0.004)
        return self.track(points, lambda o: f"opacity:{num(o)}", **kw)

    def pulse(self, a, b, soft=0.03, own=0):
        """Class of a part that works from a to b in every clock."""
        return self.cls(self.fade([(0, 0), (a - soft, 0), (a + soft, 1), (b - soft, 1), (b + soft, 0)], period=1, own=own))

    def flight(self, way, seen, tol=0.4, **kw):
        """Place and visibility in one track: way = [(clock, x, y), …], seen = [(clock, opacity), …]."""
        way, seen = simplify(way, tol), simplify(seen, 0.004)
        pts = [(t, *value_at(way, t), *value_at(seen, t)) for t in sorted({p[0] for p in way} | {p[0] for p in seen})]
        return self.track(pts, lambda x, y, o: f"transform:translate({num1(x)}px,{num1(y)}px);opacity:{num(o)}", tol=0, **kw)

    def trip(self, stops, period=None, own=None, base="ease-in-out"):
        """The way of a word from stop to stop: (clock, x, y, opacity or None, timing up to the next stop). base is the timing of most stops."""
        period = period or self.clocks
        frames = []
        for t, x, y, o, timing in stops:
            text = f"transform:translate({num1(x)}px,{num1(y)}px)" + ("" if o is None else f";opacity:{num(o)}")
            frames.append((100 * t / period, text + ("" if timing == base else f";animation-timing-function:{timing}")))
        if stops[-1][0] < period:
            frames.append((100, frames[-1][1]))
        return frames, period, base, own

    def paint(self, points, **kw):
        """points = [(clock, colour), …] for the fill of a group."""
        return self.track(points, lambda c: f"fill:{c}", tol=0, **kw)

    def show(self, on, off, period=None, soft=0.12, own=None):
        """Visible from clock on to clock off, with soft edges. The interval may wrap around."""
        period = period or self.clocks
        on, off = on % period, off % period
        if on < off:
            pts = [(max(0, on - soft), 0), (on + soft, 1), (off - soft, 1), (min(period, off + soft), 0)]
            if on - soft < 0:
                pts = [(0, 0.5 if on < soft else 0)] + pts[1:]
            if off + soft > period:
                pts[-1] = (period, 0.5)
        else:
            pts = [(max(0, off - soft), 1), (off + soft, 0), (on - soft, 0), (min(period, on + soft), 1)]
        return self.fade(pts, period=period, own=own)

    # -- parts
    def open(self, cls="", attrs=""):
        self.c.open((f'class="{cls}" ' if cls else "") + attrs)

    def close(self):
        self.c.close()

    def symbol(self, key, draw, x=0, y=0):
        """Draw a part that occurs many times: once in the definitions, then by reference."""
        if key not in self.symbols:
            body, self.c.body = self.c.body, []
            draw()
            ident = self.symbols[key] = f"s{len(self.symbols)}"
            self.c.extra_defs.append(f'<g id="{ident}">{"".join(self.c.body)}</g>')
            self.c.body = body
        self.c.add(f'<use href="#{self.symbols[key]}"' + (f' x="{num(x)}"' if x else "") + (f' y="{num(y)}"' if y else "") + "/>")

    def pearl(self, look, kind, digit=0, strength=0, r=R):
        """A word: pale before the first stage, full after it, grey when it is finished."""
        k = r / R
        fill, line, q = {"pale": (look.pale[digit], look.line[digit], r), "full": (look.full[digit], None, r + 0.4 * k),
                         "deep": (mix(look.pale[digit], look.full[digit], strength), look.line[digit], r),
                         "done": (look.done, look.done_line, r + 0.4 * k), "other": ("#f1f4f9", "#b9c4d6", r - 0.6 * k), "ring": ("#ffffff", self.T.ink, r + 4.5 * k)}[kind]
        self.symbol((kind, digit, strength, r), lambda: self.c.circle(0, 0, q, fill, line, 2 if kind == "ring" else 1.1 if r > 9 else 0.8))

    def number(self, v, size=11, color=None, x=0, y=0):
        color = color or self.T.ink
        self.symbol(("number", v, size, color), lambda: self.c.ctext(0, 0, str(v), size, color, 600), x, y)

    def strip(self, x, y, w, h, pictures, period=None, own=0, every=1.0, gap=4):
        """A window that shows one picture per clock: they stand in a column that jumps. A picture is drawn around the origin."""
        ident, step = f"w{len(self.c.extra_defs)}", h + gap
        self.c.extra_defs.append(f'<clipPath id="{ident}"><rect x="{num(x - w / 2)}" y="{num(y - h / 2)}" width="{num(w)}" height="{num(h)}"/></clipPath>')
        self.c.open(f'clip-path="url(#{ident})"')
        frames, last = [], None
        for i, draw in enumerate(pictures):
            if draw != last:
                frames.append((i * every, x, y - i * step))
                last = draw
        period = period or len(pictures) * every
        self.open(self.cls(self.move(frames, period=period, tol=0, own=own, timing="step-end")), f'transform="translate({num(x)} {num(y)})"')
        for (t, _, _) in frames:
            i = round(t / every)
            if pictures[i]:
                self.c.open(f'transform="translate(0 {num(i * step)})"')
                pictures[i]()
                self.c.close()
        self.close()
        self.close()

    def counter(self, x, y, labels, size, color, period=None, anchor="middle", weight=600, roll=0.16, every=None):
        """A number that rolls to the next label at every clock edge."""
        period = period or len(labels)
        h, n = size * 1.35, len(labels)
        ident = f"w{len(self.c.extra_defs)}"
        left = {"middle": x - size * 1.6, "end": x - size * 3.2, "start": x - 2}[anchor]
        self.c.extra_defs.append(f'<clipPath id="{ident}"><rect x="{num(left)}" y="{num(y - size * 0.92)}" '
                                 f'width="{num(size * 3.2 + 2)}" height="{num(h * 0.96)}"/></clipPath>')
        step = every or period / n
        pts = [(0, 0.0, 0.0)]
        for i in range(1, n):
            pts += [(i * step - roll / 2, 0.0, -(i - 1) * h), (i * step + roll / 2, 0.0, -i * h)]
        self.c.open(f'clip-path="url(#{ident})"')
        self.open(self.cls(self.move(pts, period=period, tol=0, own=0)))
        for i, lab in enumerate(labels):
            self.c.text(x, y + i * h, lab, size, color, anchor, weight)
        self.close()
        self.close()

    def frozen(self, body):
        """The state at the clock self.still as attributes. A browser replaces them by the animation."""
        now, waits = ((self.still - self.start) % self.clocks) * self.seconds, [self.shift(0)]

        def tag(m):
            closing, name, attrs, single = m.groups()
            if closing:
                waits.pop()
                return m[0]
            own = re.search(r"--d:(-?[\d.]+)s", attrs)
            wait = float(own[1]) if own else waits[-1]
            if not single:
                waits.append(wait)
            look = re.search(r'class="(\w+)"', attrs)
            if not look:
                return m[0]
            values = {}
            for frames, period, timing, begin in self.tracks[look[1]]:
                late = wait if begin is None else self.shift(begin, period)
                values.update(between(frames, (now - late) / (period * self.seconds) % 1 * 100, timing))
            centre = re.search(r"transform-origin:([-\d.]+)px ([-\d.]+)px", attrs)
            if centre:
                x, y = float(centre[1]), float(centre[2])
                values["transform"] = f"translate({num(x)},{num(y)}) {values['transform']} translate({num(-x)},{num(-y)})"
            for key, value in values.items():
                attrs = re.sub(rf' {key}="[^"]*"', "", attrs) + f' {key}="{value}"'
            return f"<{name}{attrs}{single}>"
        return TAG.sub(tag, body)

    def svg(self):
        body, self.c.body = self.c.body, [self.frozen("".join(self.c.body))]
        style = ("<style>" + "".join(self.rules)
                 + "@media (prefers-reduced-motion:reduce){*{animation-play-state:paused!important}}</style>")
        self.c.extra_defs.insert(0, style)
        out = self.c.svg()
        self.c.extra_defs.pop(0)
        self.c.body = body
        data = f'data-clocks="{num(self.clocks)}" data-seconds="{num(self.seconds)}" data-start="{num(self.start)}" data-unit="{self.unit}" ' \
               f'data-early="{self.early}" data-active="{num(self.active)}"'
        return out.replace("<svg ", f"<svg {data} ", 1)

    def save(self, path):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.svg())


def percent(v, digits):
    s = f"{v:.{digits}f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


def num1(v):
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


# ---------------------------------------------------------------- the look of a word

class Soft:
    """Quiet versions of the data colours for the films."""

    def __init__(self, T):
        self.pale = [mix(c, "#ffffff", 0.76 if i % 2 == 0 else 0.66) for i, c in enumerate(T.data)]
        self.line = [mix(c, "#ffffff", 0.30 if i % 2 == 0 else 0.12) for i, c in enumerate(T.data)]
        self.full = [mix(c, "#ffffff", 0.42 if i % 2 == 0 else 0.10) for i, c in enumerate(T.data)]
        self.done, self.done_line = "#e3e8f1", "#a9b4c7"
        self.place, self.place_line = "#ffffff", "#dde4ef"
        self.track = "#d3dbe8"
        self.unit, self.unit_ink = "#e9edf6", "#5d6a83"
        self.busy, self.busy_ink = mix(T.bf, "#ffffff", 0.22), "#ffffff"


class Track:
    """A curve through all places of a machine, measured by its length."""

    def __init__(self):
        self.pts, self.len = [], [0.0]

    def add(self, pts):
        for p in pts:
            if self.pts:
                d = math.dist(p, self.pts[-1])
                if d < 1e-9:
                    continue
                self.len.append(self.len[-1] + d)
            self.pts.append(p)
        return self.len[-1]

    def at(self, s):
        lo, hi = 0, len(self.len) - 1
        s = min(max(s, 0.0), self.len[-1])
        while hi - lo > 1:
            m = (lo + hi) // 2
            lo, hi = (m, hi) if self.len[m] <= s else (lo, m)
        a, b = self.pts[lo], self.pts[hi]
        f = (s - self.len[lo]) / ((self.len[hi] - self.len[lo]) or 1)
        return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f

    def d(self):
        pts = self.pts[::2] + [self.pts[-1]]
        return "M" + "L".join(f"{num1(x)} {num1(y)}" for x, y in pts)


def arch(x0, x1, y0, h, e=12.5):
    """Up from one gate, over the top and down to the next gate."""
    r = (x1 - x0) / 2 - e
    pts = [(x0 + e * math.sin(u * math.pi / 40), y0 - e * (1 - math.cos(u * math.pi / 40))) for u in range(21)]
    pts += [(x0 + e + r * (1 - math.cos(math.pi * u / 40)), y0 - h + r - r * math.sin(math.pi * u / 40)) for u in range(41)]
    pts += [(x1 - e * math.sin(u * math.pi / 40), y0 - e * (1 - math.cos(u * math.pi / 40))) for u in range(20, -1, -1)]
    return fine(pts)


def coil(x0, columns, y0, h, pitch, low=13):
    """The same way for a long delay: up and down in several columns, from a gate on the left to a gate on the right."""
    e, r = 10.0, pitch / 2
    top, bottom, x = y0 - h, y0 - low - r, x0 + e
    pts = [(x0 + e * math.sin(u * math.pi / 40), y0 - e * (1 - math.cos(u * math.pi / 40))) for u in range(21)]
    for i in range(columns):
        half = [(x + r - r * math.cos(math.pi * u / 30), (top + r - r * math.sin(math.pi * u / 30)) if i % 2 == 0 else (bottom + r * math.sin(math.pi * u / 30)))
                for u in range(31)]
        pts += half if i < columns - 1 else []
        x += pitch
    x1 = x0 + 2 * e + (columns - 1) * pitch
    pts += [(x1 - e * math.sin(u * math.pi / 40), y0 - e * (1 - math.cos(u * math.pi / 40))) for u in range(20, -1, -1)]
    return fine(pts), x1


def coil_height(columns, pitch, length):
    """Height at which the coil has this length."""
    lo, hi = 20.0, 600.0
    for _ in range(40):
        mid = (lo + hi) / 2
        tr = Track()
        tr.add(coil(0, columns, 0, mid, pitch)[0])
        lo, hi = (mid, hi) if tr.len[-1] < length else (lo, mid)
    return lo


def hop(x0, x1, y0, h):
    return fine([((x0 + x1) / 2 - (x1 - x0) / 2 * math.cos(math.pi * i / 40), y0 - h * math.sin(math.pi * i / 40)) for i in range(41)])


def fine(pts, d=2.5):
    """The same curve with a point every few pixels."""
    tr = Track()
    tr.add(pts)
    n = max(2, round(tr.len[-1] / d))
    return [tr.at(tr.len[-1] * i / n) for i in range(n + 1)]

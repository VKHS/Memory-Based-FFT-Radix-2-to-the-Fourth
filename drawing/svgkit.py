"""A small SVG drawing kit.

Text is converted to outlines, so a figure looks the same in every browser. Labels
are set in IBM Plex Sans; anything between dollar signs is set as mathematics in
IBM Plex Math and understands _ ^ { } and the commands listed in SYMBOLS. Program
code is set in IBM Plex Mono by Canvas.code(), without any special characters.
"""
import io
import math
import os
from html import escape

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))

SYMBOLS = {
    "cdot": "\u22c5", "times": "\u00d7", "nu": "\U0001d708", "kappa": "\U0001d705", "pi": "\U0001d70b",
    "theta": "\U0001d703", "lambda": "\U0001d706", "varphi": "\U0001d711", "sum": "\u2211", "to": "\u2192",
    "leftarrow": "\u2190", "oplus": "\u2295", "ge": "\u2265", "le": "\u2264", "ne": "\u2260", "approx": "\u2248",
    "pm": "\u00b1", "infty": "\u221e", "lfloor": "\u230a", "rfloor": "\u230b", "lceil": "\u2308", "rceil": "\u2309",
    "dots": "\u2026", "cdots": "\u22ef", "in": "\u2208", "equiv": "\u2261", "sqrt": "\u221a", "langle": "\u27e8",
    "rangle": "\u27e9", "ast": "\u2217", "leftrightarrow": "\u2194", "Rightarrow": "\u21d2",
}
OPERATORS = {"log", "mod", "exp", "cos", "sin", "min", "max"}
THIN = 0.167                          # thin space in em
SUPERIOR, RAISE = 0.548, 0.324          # size and height of a raised digit in em, as the font draws 2 and 3
RELATIONS = set("=\u2192\u2190\u2265\u2264\u2260\u2248\u2208\u2261\u21d2\u2194<>")
BINARY = set("+\u2212\u00d7\u2295\u00b1")


class Face:
    """One font file: shaping with HarfBuzz, outlines with fontTools."""

    def __init__(self, filename):
        font = TTFont(os.path.join(HERE, "fonts", filename))
        font.flavor = None
        raw = io.BytesIO()
        font.save(raw)
        self.tt = TTFont(io.BytesIO(raw.getvalue()))
        self.hb = hb.Font(hb.Face(raw.getvalue()))
        self.upem = self.tt["head"].unitsPerEm
        self.glyphs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.cmap = self.tt.getBestCmap()
        self.outline = {}

    def has(self, ch):
        return ord(ch) in self.cmap

    def shape(self, text, features=None):
        """Glyph ids and x positions (font units) and the total advance."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, features or {})
        x, out = 0, []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            out.append((info.codepoint, x + pos.x_offset, pos.y_offset))
            x += pos.x_advance
        return out, x

    def path(self, gid):
        if gid not in self.outline:
            pen = SVGPathPen(self.glyphs, ntos=lambda v: str(int(round(v))))
            self.glyphs[self.order[gid]].draw(pen)
            self.outline[gid] = pen.getCommands()
        return self.outline[gid]


_FACES = {}


def face(name):
    files = {
        400: "ibm-plex-sans-latin-400-normal.woff2", 500: "ibm-plex-sans-latin-500-normal.woff2",
        600: "ibm-plex-sans-latin-600-normal.woff2", 700: "ibm-plex-sans-latin-700-normal.woff2",
        "math": "IBMPlexMath-Regular.woff2",
        "mono": "ibm-plex-mono-latin-400-normal.woff2", "mono bold": "ibm-plex-mono-latin-600-normal.woff2",
    }
    if name not in _FACES:
        _FACES[name] = Face(files[name])
    return _FACES[name]


def italic(ch):
    """Mathematical italic form of a Latin letter."""
    if "a" <= ch <= "z":
        return "\u210e" if ch == "h" else chr(0x1D44E + ord(ch) - 97)
    if "A" <= ch <= "Z":
        return chr(0x1D434 + ord(ch) - 65)
    return ch


# ---------------------------------------------------------------- text layout

class Run:
    """Glyphs of one face at one size: placed later at (x, y)."""

    def __init__(self, face_name, text, dx, dy, size, features=None):
        self.face_name, self.text, self.dx, self.dy, self.size, self.features = face_name, text, dx, dy, size, features


def tokens(s):
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\":
            j = i + 1
            if j < len(s) and not s[j].isalpha():
                yield ("space", {",": THIN, ";": 0.28, " ": 0.25, "!": -THIN}.get(s[j], 0.25))
                i = j + 1
                continue
            while j < len(s) and s[j].isalpha():
                j += 1
            name = s[i + 1:j]
            if name in ("text", "mathrm"):
                depth, k = 1, j + 1
                while depth:
                    depth += {"{": 1, "}": -1}.get(s[k], 0)
                    k += 1
                yield (name, s[j + 1:k - 1])
                i = k
            elif name in OPERATORS:
                yield ("mathrm", name)
                i = j
                if i < len(s) and s[i] == " ":
                    i += 1
                    yield ("space", THIN)
            else:
                yield ("sym", SYMBOLS[name])
                i = j
                if i < len(s) and s[i] == " ":
                    i += 1
        elif c in "_^":
            if s[i + 1] == "{":
                depth, k = 1, i + 2
                while depth:
                    depth += {"{": 1, "}": -1}.get(s[k], 0)
                    k += 1
                yield (c, s[i + 2:k - 1])
                i = k
            elif s[i + 1] == "\\":
                k = i + 2
                while k < len(s) and s[k].isalpha():
                    k += 1
                yield (c, s[i + 1:k])
                i = k
            else:
                yield (c, s[i + 1])
                i += 2
        elif c == " ":
            i += 1
        else:
            yield ("ch", c)
            i += 1


def layout_math(s, size, x0=0.0, y0=0.0, script=False):
    """Lay out a formula. Returns (runs, width)."""
    runs, x = [], x0
    m = face("math")
    toks = list(tokens(s))
    prev = None
    i = 0
    while i < len(toks):
        kind, val = toks[i]
        if kind == "space":
            x += val * size
        elif kind in ("ch", "sym"):
            ch = "\u2212" if val == "-" else val
            glyph = italic(ch) if kind == "ch" else ch
            pad = lead = 0
            if not script and prev is None and ch in RELATIONS:
                pad, lead = 0.26, 0.24
            if not script and prev is not None:
                if ch in RELATIONS:
                    pad = 0.24
                elif ch in BINARY and prev not in RELATIONS and prev not in BINARY and prev not in "([,":
                    pad = 0.18
                elif ch == "\u22c5":
                    pad = 0.08
            elif script and ch in RELATIONS | BINARY and prev is not None:
                pad = 0.05
            x += (pad - lead) * size
            f = m if m.has(glyph) else face(400)
            g, adv = f.shape(glyph)
            w = adv * size / f.upem
            runs.append(Run("math" if f is m else 400, glyph, x, y0, size))
            x += w + pad * size
            if ch == "," and not script:
                x += THIN * size
            prev = ch
        elif kind == "text":
            r, w = layout_plain(val, size, 400, x, y0)
            runs += r
            x += w
            prev = "x"
        elif kind == "mathrm":
            g, adv = m.shape(val)
            runs.append(Run("math", val, x, y0, size))
            x += adv * size / m.upem
            prev = "x"
        elif kind in "_^":
            group = {kind: val}
            if i + 1 < len(toks) and toks[i + 1][0] in "_^" and toks[i + 1][0] != kind:
                group[toks[i + 1][0]] = toks[i + 1][1]
                i += 1
            widest = 0
            both = len(group) == 2
            for k, v in group.items():
                if script:
                    dy = 0.15 * size if k == "_" else -0.30 * size
                else:
                    dy = (0.25 if both else 0.20) * size if k == "_" else (-0.45 if both else -0.38) * size
                r, w = layout_math(v, size * 0.72, x + 0.03 * size, y0 + dy, script=True)
                runs += r
                widest = max(widest, w)
            x += widest + 0.06 * size
            prev = "x"
        i += 1
    return runs, x - x0


def layout_plain(s, size, weight, x0=0.0, y0=0.0, features=None):
    """Plain text in Plex Sans; characters it lacks come from Plex Math. The font files have the raised digits 2 and 3
    but no raised 4: it is set as a small 4 of the next weight, at the same height."""
    runs, x, i = [], x0, 0
    f, m = face(weight), face("math")
    while i < len(s):
        if s[i] == "\u2074":
            small = face(min(weight + 100, 700))
            g, adv = small.shape("4")
            runs.append(Run(min(weight + 100, 700), "4", x + 0.004 * size, y0 - RAISE * size, SUPERIOR * size))
            x += (adv * SUPERIOR / small.upem + 0.012) * size
            i += 1
            continue
        use = f if f.has(s[i]) else m
        j = i
        while j < len(s) and s[j] != "\u2074" and (f if f.has(s[j]) else m) is use:
            j += 1
        part = s[i:j]
        g, adv = use.shape(part, features if use is f else None)
        runs.append(Run(weight if use is f else "math", part, x, y0, size, features if use is f else None))
        x += adv * size / use.upem
        i = j
    return runs, x - x0


def layout(s, size, weight=400, features=None):
    """Text with $formulas$ and *bold* parts. Returns (runs, width)."""
    runs, x = [], 0.0
    for n, part in enumerate(s.split("$")):
        if n % 2:
            r, w = layout_math(part, size * 1.04, x)
            runs += r
            x += w
        else:
            for b, piece in enumerate(part.split("*")):
                if piece:
                    r, w = layout_plain(piece, size, 600 if b % 2 else weight, x, 0, features)
                    runs += r
                    x += w
    return runs, x


def text_width(s, size, weight=400):
    return layout(s, size, weight)[1]


# ---------------------------------------------------------------- the canvas

def num(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


class Canvas:
    def __init__(self, width, height, title, desc, background=None):
        self.w, self.h, self.title, self.desc, self.bg = width, height, title, desc, background
        self.body, self.defs, self.seen = [], [], {}
        self.extra_defs = []

    # -- shapes
    def add(self, s):
        self.body.append(s)

    def _paint(self, fill, stroke, sw, dash=None, opacity=None, cap=None, join=None):
        s = f' fill="{fill or "none"}"'
        if stroke:
            s += f' stroke="{stroke}" stroke-width="{num(sw)}"'
            if dash:
                s += f' stroke-dasharray="{dash}"'
            if cap:
                s += f' stroke-linecap="{cap}"'
            if join:
                s += f' stroke-linejoin="{join}"'
        if opacity is not None:
            s += f' opacity="{num(opacity)}"'
        return s

    def rect(self, x, y, w, h, fill=None, stroke=None, sw=1, r=0, dash=None, opacity=None, extra=""):
        rr = f' rx="{num(r)}"' if r else ""
        self.add(f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}"{rr}'
                 f'{self._paint(fill, stroke, sw, dash, opacity)}{extra}/>')

    def circle(self, x, y, r, fill=None, stroke=None, sw=1, opacity=None, extra=""):
        self.add(f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r)}"{self._paint(fill, stroke, sw, None, opacity)}{extra}/>')

    def line(self, x1, y1, x2, y2, stroke, sw=1, dash=None, opacity=None, cap=None):
        self.add(f'<path d="M{num(x1)} {num(y1)}L{num(x2)} {num(y2)}"{self._paint(None, stroke, sw, dash, opacity, cap)}/>')

    def path(self, d, fill=None, stroke=None, sw=1, dash=None, opacity=None, cap=None, join=None, extra=""):
        self.add(f'<path d="{d}"{self._paint(fill, stroke, sw, dash, opacity, cap, join)}{extra}/>')

    def poly(self, pts, fill=None, stroke=None, sw=1, close=True, opacity=None, join="round"):
        d = "M" + "L".join(f"{num(x)} {num(y)}" for x, y in pts) + ("Z" if close else "")
        self.path(d, fill, stroke, sw, opacity=opacity, join=join)

    def wire(self, pts, stroke, sw=1.4, r=6, head=None, tail=None, dash=None, opacity=None, size=6.5, cap="butt"):
        """A polyline with rounded corners; head/tail = colour of an arrow head."""
        pts = [tuple(p) for p in pts]
        body = list(pts)
        if head:
            body[-1] = _towards(pts[-1], pts[-2], size * 0.8)
        if tail:
            body[0] = _towards(pts[0], pts[1], size * 0.8)
        d = f"M{num(body[0][0])} {num(body[0][1])}"
        for i in range(1, len(body) - 1):
            a, b, c = body[i - 1], body[i], body[i + 1]
            la, lc = math.dist(a, b), math.dist(b, c)
            q = min(r, la / 2, lc / 2)
            p1, p2 = _towards(b, a, q), _towards(b, c, q)
            d += f"L{num(p1[0])} {num(p1[1])}Q{num(b[0])} {num(b[1])} {num(p2[0])} {num(p2[1])}"
        d += f"L{num(body[-1][0])} {num(body[-1][1])}"
        self.path(d, None, stroke, sw, dash, opacity, cap, "round")
        if head:
            self.head(pts[-1], pts[-2], head, size, opacity)
        if tail:
            self.head(pts[0], pts[1], tail, size, opacity)

    def head(self, tip, back, color, size=6.5, opacity=None):
        ang = math.atan2(tip[1] - back[1], tip[0] - back[0])
        c, s = math.cos(ang), math.sin(ang)
        pts = []
        for u, v in ((0, 0), (-size, size * 0.42), (-size * 0.78, 0), (-size, -size * 0.42)):
            pts.append((tip[0] + u * c - v * s, tip[1] + u * s + v * c))
        self.poly(pts, color, opacity=opacity)

    # -- groups
    def open(self, attrs=""):
        self.add(f"<g{' ' + attrs if attrs else ''}>")

    def close(self):
        self.add("</g>")

    # -- text
    def _glyph(self, name, gid):
        key = (name, gid)
        if key not in self.seen:
            d = face(name).path(gid)
            if not d:
                self.seen[key] = None
            else:
                ident = f"g{len(self.defs)}"
                self.defs.append(f'<path id="{ident}" d="{d}"/>')
                self.seen[key] = ident
        return self.seen[key]

    def text(self, x, y, s, size=13, color="#000", anchor="start", weight=400, features=None, rotate=None, opacity=None, extra=""):
        """Draw s with its baseline at y. Returns the width."""
        runs, w = layout(s, size, weight, features)
        x0 = {"start": x, "middle": x - w / 2, "end": x - w}[anchor]
        out = []
        for r in runs:
            f = face(r.face_name)
            k = r.size / f.upem
            glyphs, _ = f.shape(r.text, r.features)
            uses = "".join(
                f'<use href="#{ident}" x="{num(gx)}"{f" y={chr(34)}{num(gy)}{chr(34)}" if gy else ""}/>'
                for gid, gx, gy in glyphs if (ident := self._glyph(r.face_name, gid))
            )
            if uses:
                out.append(f'<g transform="translate({num(x0 + r.dx)} {num(y + r.dy)}) scale({k:.5f} {-k:.5f})">{uses}</g>')
        rot = f' transform="rotate({num(rotate)} {num(x)} {num(y)})"' if rotate else ""
        op = f' opacity="{num(opacity)}"' if opacity is not None else ""
        self.add(f'<g fill="{color}"{rot}{op}{extra}>{"".join(out)}</g>')
        return w

    def ctext(self, x, y, s, size=13, color="#000", weight=400, **kw):
        """Text centred on (x, y), also vertically (on the height of the digits)."""
        return self.text(x, y + size * 0.35, s, size, color, "middle", weight, **kw)

    def code(self, x, y, s, size=10.5, color="#000", bold=False):
        """Program code with its baseline at y; every character is 0.6 em wide. Returns the width."""
        if not s.strip():
            return len(s) * 0.6 * size
        name = "mono bold" if bold else "mono"
        f = face(name)
        k = size / f.upem
        glyphs, w = f.shape(s, {"liga": False, "calt": False})
        uses = "".join(f'<use href="#{ident}" x="{num(gx)}"/>' for gid, gx, _ in glyphs if (ident := self._glyph(name, gid)))
        if uses:
            self.add(f'<g fill="{color}" transform="translate({num(x)} {num(y)}) scale({k:.5f} {-k:.5f})">{uses}</g>')
        return w * k

    # -- output
    def svg(self):
        bg = f'<rect width="{self.w}" height="{self.h}" rx="14" fill="{self.bg}"/>' if self.bg else ""
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img">'
            f"<title>{escape(self.title)}</title><desc>{escape(self.desc)}</desc>"
            f'<defs>{"".join(self.extra_defs)}{"".join(self.defs)}</defs>{bg}{"".join(self.body)}</svg>\n'
        )

    def save(self, path):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.svg())


def _towards(p, q, d):
    L = math.dist(p, q) or 1
    return (p[0] + (q[0] - p[0]) * d / L, p[1] + (q[1] - p[1]) * d / L)

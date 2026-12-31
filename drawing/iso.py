"""Isometric scenes: machines that stand on a floor and words that stand on the machines.

A word is a pillar. Its height is the size of the complex number, the hand on its top is the angle.
"""
import cmath
import math

from .film import num1, value_at
from .svgkit import num
from .theme import mix

COIN = 3.0                               # height of a word with the value zero
TALL = 420                               # a changing pillar is a tall one that sinks into the floor, where a clip cuts it off


class Scene:
    """x runs to the lower right, y to the lower left, z goes up; one cell of the floor is 2u wide and u high."""

    def __init__(self, c, T, x0, y0, u, unit=20.0, radius=0.42, shades=None):
        self.c, self.T, self.x0, self.y0, self.u, self.v, self.unit = c, T, x0, y0, u, u / 2, unit
        self.rx, self.ry = radius * u * math.sqrt(2), radius * u / math.sqrt(2)
        self.shades = {} if shades is None else shades      # gradients, shared by all scenes of one picture

    def at(self, x, y, z=0.0):
        return self.x0 + (x - y) * self.u, self.y0 + (x + y) * self.v - z

    def poly(self, points, fill, stroke=None, sw=1.0, opacity=None):
        self.c.poly([self.at(*p) for p in points], fill, stroke, sw, opacity=opacity)

    def slab(self, x0, y0, x1, y1, h=7.0, z=0.0, top="#ffffff", left="#d3dbe8", right="#c2ccdc", line="#dbe2ee"):
        """A flat block: its top, its front left side and its front right side."""
        self.poly([(x0, y1, z), (x1, y1, z), (x1, y1, z - h), (x0, y1, z - h)], left)
        self.poly([(x1, y0, z), (x1, y1, z), (x1, y1, z - h), (x1, y0, z - h)], right)
        self.poly([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], top, line, 1)

    def shadow(self, x0, y0, x1, y1, h, depth=9):
        """A soft shadow on the ground below a slab of height h."""
        for i in range(4):
            d = 0.10 * i
            X = [self.at(*p, -h - depth) for p in ((x0 - d, y0 - d), (x1 + d, y0 - d), (x1 + d, y1 + d), (x0 - d, y1 + d))]
            self.c.poly([(x, y + 3) for x, y in X], self.T.bf, opacity=0.035)

    def rings(self, cells, k=1.0):
        """Outlines of several places as one path."""
        rx, ry, d = num(self.rx * k), num(self.ry * k), ""
        for x, y in cells:
            X, Y = self.at(x, y)
            d += f"M{num(X - self.rx * k)} {num(Y)}a{rx} {ry} 0 1 0 {num(2 * self.rx * k)} 0a{rx} {ry} 0 1 0 -{num(2 * self.rx * k)} 0z"
        return d

    def ring(self, x, y, fill=None, stroke=None, sw=1.0, k=1.0, z=0.0, opacity=None):
        X, Y = self.at(x, y, z)
        self.c.add(f'<ellipse cx="{num(X)}" cy="{num(Y)}" rx="{num(self.rx * k)}" ry="{num(self.ry * k)}"'
                   f'{self.c._paint(fill, stroke, sw, None, opacity)}/>')

    def on_floor(self, x, y, s, size, color, anchor="middle", weight=400, z=0.0):
        """Lettering that lies on the floor and runs along x."""
        X, Y = self.at(x, y, z)
        self.c.open(f'transform="matrix(0.894 0.447 -0.894 0.447 {num(X)} {num(Y)})"')
        self.c.text(0, size * 0.36, s, size, color, anchor, weight)
        self.c.close()

    def on_side(self, x, y, z, s, size, color, anchor="start", weight=400, axis="x"):
        """Lettering on a front side: along x on the left side, along y on the right side."""
        X, Y = self.at(x, y, z)
        self.c.open(f'transform="matrix(0.894 {0.447 if axis == "x" else -0.447} 0 1 {num(X)} {num(Y)})"')
        self.c.text(0, 0, s, size, color, anchor, weight)
        self.c.close()

    # -- pillars
    def shade(self, color):
        """Horizontal gradient that makes a flat body round."""
        if color not in self.shades:
            ident = self.shades[color] = f"b{len(self.shades)}"
            ink = self.T.bf
            stops = ((0, mix(color, ink, 0.20)), (0.28, mix(color, "#ffffff", 0.26)), (0.62, color), (1, mix(color, ink, 0.30)))
            self.c.extra_defs.append(f'<linearGradient id="{ident}">'
                                     + "".join(f'<stop offset="{o}" stop-color="{k}"/>' for o, k in stops) + "</linearGradient>")
        return self.shades[color]

    def height(self, value):
        return COIN + self.unit * abs(value)

    def pillar(self, value, color, line=None, ring=None, hand=True):
        """A word at the origin of the present group."""
        c, rx, ry, h = self.c, self.rx, self.ry, self.height(value)
        c.add(f'<path d="M{num(-rx)} {num(-h)}V0A{num(rx)} {num(ry)} 0 0 0 {num(rx)} 0V{num(-h)}Z" fill="url(#{self.shade(color)})"/>')
        rim = line or mix(color, self.T.bf, 0.18)
        c.add(f'<ellipse cy="{num(-h)}" rx="{num(rx)}" ry="{num(ry)}" fill="{mix(color, "#ffffff", 0.42)}" stroke="{ring or rim}" stroke-width="{2 if ring else 0.9}"/>')
        if hand and abs(value) > 1e-6:
            a, k = cmath.phase(value), 0.80
            c.add(f'<path d="M0 {num(-h)}L{num(rx * k * math.cos(a))} {num(-h - ry * k * math.sin(a))}" stroke="{self.T.ink}" stroke-width="1.7" stroke-linecap="round"/>')


class Carrier:
    """A pillar whose place, height, hand and colour change in the course of a film.

    All tracks are lists of (clock, value); the colour jumps, everything else glides.
    """

    def __init__(self, film, scene):
        self.f, self.s = film, scene
        rx, ry = num(scene.rx), num(scene.ry)
        if "shade" not in scene.shades:
            scene.shades["shade"] = "shade"
            film.c.extra_defs.append(
                '<linearGradient id="shade"><stop offset="0" stop-color="#1d2a47" stop-opacity=".22"/><stop offset=".28" stop-color="#fff" stop-opacity=".28"/>'
                '<stop offset=".62" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#1d2a47" stop-opacity=".32"/></linearGradient>'
                f'<clipPath id="foot"><path d="M-90 -{TALL}V0H-{rx}A{rx} {ry} 0 0 0 {rx} 0H90V-{TALL}Z"/></clipPath>')

    def body(self, heights, angles, colors, extra=None, jump=False, own=0, period=None):
        """The pillar at the origin of the present group. With jump=True the values stay until the next entry."""
        f, s, c = self.f, self.s, self.f.c
        kw = dict(own=own, period=period, timing="step-end" if jump else "linear")
        tall = [(t, s.height(h)) for t, h in heights]
        # angles in units of 60 degrees and lengths have about the same weight when samples are dropped
        long = [(t, a / 60, k) for t, a, k in merge(angles, [(t, 0.8 if abs(h) > 0.02 else 0.0) for t, h in heights])]
        if jump:
            tall, long = changes(tall), changes(long)
        paint = f.cls(f.paint(changes(colors) if jump else colors, **kw))
        rise = f.cls(f.track(tall, lambda h: f"transform:translateY({num1(-h)}px)", tol=0 if jump else 0.35, **kw))
        turn = f.cls(f.track(long, lambda a, k: f"transform:rotate({a * 60:.0f}deg) scale({num(k)})", tol=0 if jump else 0.03, **kw))
        c.open(f'class="{paint}" fill="{colors[0][1]}" clip-path="url(#foot)"')
        c.open(f'class="{rise}"')
        self.shape(turn)
        if extra:
            extra()
        c.close()
        c.close()

    def shape(self, turn):
        """The tall pillar with its top at the origin; it takes the colour of the group."""
        f, c, s = self.f, self.f.c, self.s
        rx, ry = num(s.rx), num(s.ry)

        def solid():
            body, disc = f'<rect x="-{rx}" width="{num(2 * s.rx)}" height="{TALL}"', f'<ellipse rx="{rx}" ry="{ry}"'
            c.add(body + "/>" + body + ' fill="url(#shade)"/>' + disc + "/>" + disc + ' fill="#fff" fill-opacity=".42"/>'
                  + disc + f' fill="none" stroke="{s.T.bf}" stroke-opacity=".28" stroke-width=".9"/>')
        f.symbol(("solid", rx), solid)
        c.add(f'<g transform="scale({rx} {ry})"><path class="{turn}" d="M0 0H1" fill="none" stroke="{s.T.ink}" stroke-width="1.7" stroke-linecap="round" '
              'vector-effect="non-scaling-stroke"/></g>')


def changes(track):
    """Only the entries at which something changes."""
    return [p for i, p in enumerate(track) if i == 0 or p[1:] != track[i - 1][1:]]


def merge(a, b):
    """Two tracks on the clocks of both."""
    return [(t, *value_at(a, t), *value_at(b, t)) for t in sorted({t for t, _ in a} | {t for t, _ in b})]


def unwind(angles):
    """Degrees on the screen for a list of (clock, complex value or None): the hand turns the short way."""
    out = []
    for t, v in angles:
        d = 0.0 if v is None or abs(v) < 1e-9 else -math.degrees(cmath.phase(v))
        if out:
            last = out[-1][1]
            d = last if v is None or abs(v) < 1e-9 else last + (d - last + 180) % 360 - 180
        out.append((t, d))
    return out

"""Film of the radix-16 FFT itself: 256 numbers as hands of small dials, step by step.

The input is the sum of two tones. Each step computes one butterfly. On the right stand the
sixteen sums of this butterfly: every sum puts the sixteen hands end to end after turning them.
"""
import cmath
import math

import numpy as np

from models.flowgraph import twiddle
from models.values import TONES, signal

from .film import Film, Soft
from .theme import mix

N = 256
Q, X0, Y0, RR = 24.6, 70, 142, 10.7      # pitch, first centre and radius of the dials
HOLD, TURN, END = 2, 3, 4                # steps of rest at the start, for the twiddles and at the end


def stages():
    """The 256 words before stage 1, after it, after the twiddles and after stage 2, as 16 x 16 tables."""
    x = signal().reshape(16, 16)                                  # x[16 n1 + n0]
    k = np.arange(16)
    F = np.exp(-2j * np.pi * np.outer(k, k) / 16)
    A = F @ x                                                     # row k0, column n0
    B = A * np.exp(-2j * np.pi * np.outer(k, k) / N)
    return x, A, B, B @ F.T                                       # X[k0 + 16 k1] in row k0, column k1


class Times:
    """When things happen, in steps."""
    first = [HOLD + i for i in range(16)]                         # start of the butterflies of stage 1
    twiddle = HOLD + 16 + 0.5
    second = [HOLD + 16 + TURN + i for i in range(16)]
    done = HOLD + 32 + TURN
    total = done + END


def draw(T):
    S = Soft(T)
    t = Times
    f = Film(T, 584, "The radix-16 FFT, step by step",
             "Film. 256 complex numbers as hands of small dials, the sum of two tones. Sixteen butterflies work down the columns, the twiddle "
             "factors turn the hands, sixteen butterflies work along the rows. At the end two hands are left: X[27] and X[70].",
             t.total, 1.25, start=t.total - 0.25, unit="step", still=6.7)
    c = f.c
    data = stages()
    peak = [abs(d).max() for d in data]
    c.text(28, 40, "The radix-16 FFT, step by step", 18, T.ink, weight=600)
    c.text(28, 62, "A dial is one complex number. The angle of the hand is its phase, the length its size compared with the largest word.", 13.5, T.ink2)
    lines = [(-0.8, t.first[0], "256 samples of two tones, $k=27$ and $k=70$. Nothing can be seen yet."),
             (t.first[0], t.first[15] + 1, "Stage 1 takes one column after the other. Each column holds the samples $n_0,\\,n_0+16,\\,\\dots,\\,n_0+240$."),
             (t.first[15] + 1, t.second[0], "The twiddle factors turn every hand by $n_0k_0/256$ of a circle. Now each row is a tone of its own."),
             (t.second[0], t.done, "Stage 2 takes one row after the other."),
             (t.done, t.total - 0.8, "Two hands are left: the two tones, with their sizes 256 and 153.6 and their phases.")]
    for on, off, text in lines:
        f.open(f.cls(f.show(on + 0.06, off - 0.06, soft=0.06, own=0)), 'opacity="0"')
        c.text(28, 92, text, 13.5, T.ink)
        f.close()
    labels(f, T)
    grid(f, T, S, data, peak)
    sums(f, T, S, data)
    return f


def labels(f, T):
    c, t = f.c, Times
    for i in range(16):
        c.ctext(X0 + i * Q, Y0 - 21, str(i), 10.5, T.ink3, 500)
        c.ctext(X0 - 23, Y0 + i * Q, str(i), 10.5, T.ink3, 500)
    top, left = (X0 + 15 * Q + 24, Y0 - 21), (X0 - 24, Y0 - 21)
    for (x, y), name, on, off in ((top, "$n_0$", t.total - 0.8, t.second[0]), (top, "$k_1$", t.second[0], t.total - 0.8),
                                  (left, "$n_1$", t.total - 0.8, t.first[15] + 1), (left, "$k_0$", t.first[15] + 1, t.total - 0.8)):
        f.open(f.cls(f.show(on, off, soft=0.15, own=0)))
        c.ctext(x, y, name, 14, T.ink)
        f.close()


def grid(f, T, S, data, peak):
    c, t = f.c, Times
    load = t.total - 0.8
    # the column or row that is being computed
    for starts, end, wide, tall, dx, dy in ((t.first, t.first[15] + 1, Q, 16 * Q, Q, 0.0), (t.second, t.done, 16 * Q, Q, 0.0, Q)):
        frame = [(0, 0.0, 0.0), (starts[0], 0.0, 0.0)]
        for i in range(1, 16):
            frame += [(starts[i] - 0.12, (i - 1) * dx, (i - 1) * dy), (starts[i] + 0.12, i * dx, i * dy)]
        f.open(f.cls(f.show(starts[0], end, own=0), f.move(frame, own=0, tol=0)), 'opacity="0"')
        c.rect(X0 - Q / 2, Y0 - Q / 2, wide, tall, "#ffffff", T.ink, 1.8, 8)
        f.close()
    at = lambda r, q: (X0 + q * Q, Y0 + r * Q)
    disc = lambda r, q, fill: c.circle(*at(r, q), RR, fill)
    for q in range(16):                  # samples: one colour for each butterfly of stage 1
        for r in range(16):
            disc(r, q, S.pale[q])
    for q in range(16):                  # a column gets the colours of k0 when its butterfly has worked
        f.open(f.cls(f.fade([(t.first[q] + 0.6, 0), (t.first[q] + 0.84, 1), (load, 1), (load + 0.4, 0)], own=0)), 'opacity="0"')
        for r in range(16):
            disc(r, q, mix(S.full[r], "#ffffff", 0.42))
        f.close()
    for r in range(16):                  # a finished row is grey
        f.open(f.cls(f.fade([(t.second[r] + 0.6, 0), (t.second[r] + 0.84, 1), (load, 1), (load + 0.4, 0)], own=0)), 'opacity="0"')
        for q in range(16):
            disc(r, q, S.done)
        f.close()
    for r in range(16):
        for q in range(16):
            v = [complex(d[r, q]) for d in data]
            size = [max(0.08, abs(z) / p) if abs(z) > 1e-9 else 0.0 for z, p in zip(v, peak)]
            ang = [-math.degrees(cmath.phase(z)) if abs(z) > 1e-9 else None for z in v]
            seq = [ang[0]]
            for a in ang[1:]:
                seq.append(seq[-1] if a is None else seq[-1] + (a - seq[-1] + 180) % 360 - 180)
            t1, t2, tw = t.first[q] + 0.72, t.second[r] + 0.72, t.twiddle + 0.4
            keys = [(0, seq[0], size[0]), (t1 - 0.2, seq[0], size[0]), (t1 + 0.2, seq[1], size[1]), (tw, seq[1], size[1]), (tw + 1.5, seq[2], size[2]),
                    (t2 - 0.2, seq[2], size[2]), (t2 + 0.2, seq[3], size[3]), (load, seq[3], size[3]), (load + 0.5, seq[0], size[0])]
            hand = f.track(keys, lambda a, z: f"transform:rotate({a:.0f}deg) scale({z:.2f})", tol=0.02, own=0)
            x, y = at(r, q)
            c.open(f'transform="translate({x:g} {y:g})"')
            c.path(f"M0 0h{RR - 1.2:g}", None, T.ink, 1.9, cap="round", extra=f' class="{f.cls(hand)}" vector-effect="non-scaling-stroke"')
            c.close()
    show = f.cls(f.show(t.done + 0.2, load, own=0))
    for k, *_ in TONES:
        x, y = at(k % 16, k // 16)
        f.open(show, 'opacity="0"')
        c.circle(x, y, RR + 1, None, S.full[k % 16], 2.6)
        c.rect(x + RR + 5, y - 11, 48, 22, T.bg, S.full[k % 16], 1.4, 8)
        c.ctext(x + RR + 29, y, f"$X[{k}]$", 13, T.ink)
        f.close()


CX, CY, DX, DY = 562, 186, 104, 100      # centres of the sixteen sums
UNIT = 2.75                              # length of a hand of size 1


def sums(f, T, S, data):
    """Sixteen chains per butterfly. The last point of a chain is the result."""
    c, t = f.c, Times
    x, _, B, _ = data
    c.rect(500, 112, 432, 420, "#ffffff", "#e4e9f2", 1, 14)
    spot = lambda k: (CX + (k % 4) * DX, CY + (k // 4) * DY)
    for on, off, k in ((t.total - 0.8, t.second[0] - 0.1, "k_0"), (t.second[0] - 0.1, t.total - 0.8, "k_1")):
        f.open(f.cls(f.show(on, off, own=0)))
        for i in range(16):
            c.ctext(spot(i)[0], spot(i)[1] - 52, f"${k}={i}$", 12.5, T.ink2)
        f.close()
    for step in range(32):
        stage, i = divmod(step, 16)
        on = (t.first if stage == 0 else t.second)[i]
        words = x[:, i] if stage == 0 else B[i, :]
        unit = UNIT if stage == 0 else UNIT / 16
        f.open(f.cls(f.show(on + 0.08, on + 1.0, soft=0.08, own=0)), 'opacity="0"')
        for k in range(16):
            cx, cy = spot(k)
            z, pts = 0j, [(cx, cy)]
            for n in range(16):
                z += complex(words[n]) * twiddle(n * k, 16)
                pts.append((cx + z.real * unit, cy - z.imag * unit))
            color = S.full[k] if stage == 0 else mix(T.ink, "#ffffff", 0.45)
            if abs(z) > 1e-6:
                c.line(cx, cy, *pts[-1], color, 7, opacity=0.55, cap="round")
            if max(abs(words)) > 1e-6:
                c.path("M" + "L".join(f"{px:.1f} {py:.1f}" for px, py in pts), None, T.ink, 1.3, join="round")
            c.circle(cx, cy, 2.2, T.ink)
        f.close()
    f.open(f.cls(f.fade([(0, 1), (t.first[0], 1), (t.first[0] + 0.08, 0), (t.first[15] + 0.9, 0), (t.first[15] + 1.05, 1), (t.second[0], 1), (t.second[0] + 0.08, 0),
                         (t.second[15] + 0.9, 0), (t.second[15] + 1.05, 1)], own=0)), 'opacity="0"')
    for k in range(16):
        c.circle(*spot(k), 2.2, T.ink3)
    f.close()
    names = [(t.total - 0.8, t.first[0], "here the sums of each butterfly appear"),
             (t.first[15] + 1, t.second[0], "no additions in this step, only turns"),
             (t.done, t.total - 0.8, "all 32 butterflies are done")]
    names += [(on, on + 1, f"column $n_0={i}$: its sixteen hands, turned for each $k_0$ and put end to end") for i, on in enumerate(t.first)]
    names += [(on, on + 1, f"row $k_0={i}$: its sixteen hands, turned for each $k_1$ and put end to end") for i, on in enumerate(t.second)]
    for on, off, text in names:
        f.open(f.cls(f.show(on + 0.05, off - 0.05, soft=0.05, own=0)), 'opacity="0"')
        c.ctext(716, 556, text, 13, T.ink)
        f.close()

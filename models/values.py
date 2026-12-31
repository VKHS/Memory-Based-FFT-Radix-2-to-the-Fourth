"""The value of every word on its way through the radix-2^4 machines, for the films that show the data themselves.

Every radix-2 level is scaled by 1/sqrt(2). No part of the machine then changes the energy, that is, the sum of
all squared sizes, and a size of 1 means the same everywhere.
"""
import numpy as np

from .flowgraph import INSIDE, bit, bitrev, twiddle
from .pipelines import rotation_r24

TONES = ((27, 1.0, 0.0), (70, 0.6, 1.0))              # two tones: k, amplitude, phase
STATIONS = ("recalled", "I", "-j", "II", "W16", "III", "-j again", "IV", "twiddle")
HALF = np.sqrt(0.5)


def tone(k, a, p, N=256):
    return a * np.exp(2j * np.pi * k * np.arange(N) / N + 1j * p)


def signal(N=256):
    return sum(tone(*t, N) for t in TONES)


def level(v, d):
    """One level of radix-2 butterflies whose legs are d words apart."""
    v = np.array(v, dtype=complex)
    out = v.copy()
    for m in range(len(v)):
        if not m & d:
            out[m], out[m + d] = (v[m] + v[m + d]) * HALF, (v[m] - v[m + d]) * HALF
    return out


def open_butterfly(v):
    """The sixteen words of one clock behind every part of the open butterfly, in the order of the slots."""
    out = [np.array(v, dtype=complex)]
    for s, d in enumerate((8, 4, 2, 1)):
        out.append(level(out[-1], d))
        if s < 3:
            out.append(out[-1] * twiddle(INSIDE[s], 16))
    return out


def memory_path(x):
    """The memory-based processor with sixteen words per clock, N = 256.

    One dictionary per clock: stage, group, the addresses in the order of the slots, the exponents of the twiddle
    factors, and for every station the sixteen values. The memory is updated in place.
    """
    mem = np.array(x, dtype=complex)
    assert len(mem) == 256
    out = []
    for t in range(32):
        stage, b = divmod(t, 16)
        addr = [16 * m + b if stage == 0 else 16 * b + m for m in range(16)]
        exp = [bitrev(m, 4) * b if stage == 0 else 0 for m in range(16)]
        values = open_butterfly(mem[addr])
        values.append(values[-1] * twiddle(np.array(exp), 256))
        mem[addr] = values[-1]
        out.append({"stage": stage, "group": b, "addr": addr, "exp": exp, "values": dict(zip(STATIONS, values)), "memory": mem.copy()})
    return out


def pipeline_path(x):
    """The R2^4SDF pipeline, N = 256: for level s = 1..8 the values of all words behind the butterfly and behind the
    rotation that follows it. Entry 0 is the input."""
    a = np.array(x, dtype=complex)
    N, n = len(a), len(a).bit_length() - 1
    added, turned = [a], [a]
    for s in range(1, n + 1):
        d, v = N >> s, turned[-1]
        w = v.copy()
        for p in range(N):
            if not bit(p, n - s):
                w[p], w[p + d] = (v[p] + v[p + d]) * HALF, (v[p] - v[p + d]) * HALF
        e = np.array([rotation_r24(s, n, p) if s < n else 0 for p in range(N)])
        added.append(w)
        turned.append(w * twiddle(e, N))
    return added, turned

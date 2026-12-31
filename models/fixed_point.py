"""The arithmetic of the Verilog machines in rtl/, bit by bit, and the test vectors for them.

    python -m models.fixed_point        writes tb/samples.hex and tb/results.hex

A complex word is a pair of integers. All machines use the same three operations in the same order,
so all of them must give exactly these results.
"""
import math
import os

import numpy as np

from .flowgraph import INSIDE, bitrev

DW, WL = 16, 25                          # word length of the samples and inside the machines
N, TRANSFORMS = 256, 8
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tb")


def fits(z, bits=WL):
    assert all(-(1 << bits - 1) <= v < 1 << bits - 1 for v in z), f"{z} does not fit into {bits} bits"
    return z


def add_sub(a, b):
    """radix2.v"""
    return fits((a[0] + b[0], a[1] + b[1])), fits((a[0] - b[0], a[1] - b[1]))


def rot16(z, e):
    """rot16.v: z W16^e for e = 0, 1, 2, 3, 4, 6, 9, with 473/512 and 196/512 for cos and sin of 22.5 degrees and
    181/256 for 1/sqrt(2)."""
    r, i = z
    if e in (0, 4):
        return fits((r, i) if e == 0 else (i, -r))
    if e in (2, 6):
        p, q = (181 * (r + i) + 128) >> 8, (181 * (i - r) + 128) >> 8
        return fits((p, q) if e == 2 else (q, -p))
    if e == 3:
        return fits(((196 * r + 473 * i + 256) >> 9, (196 * i - 473 * r + 256) >> 9))
    p, q = (473 * r + 196 * i + 256) >> 9, (473 * i - 196 * r + 256) >> 9
    return fits({1: (p, q), 9: (-p, -q)}[e])


def table(e):
    """The table of twiddle256.v: cos and sin, 1.0 = 2^16."""
    angle = 2 * math.pi * e / N
    return round(65536 * math.cos(angle)), round(65536 * math.sin(angle))


def twiddle(z, e):
    """twiddle256.v: z W256^e."""
    c, s = table(e)
    return fits(((z[0] * c + z[1] * s + 32768) >> 16, (z[1] * c - z[0] * s + 32768) >> 16))


def butterfly16(x):
    """Four levels of radix-2 butterflies; the results come in the order of the lines, k = bitrev(m)."""
    x = list(x)
    for s, D in enumerate((8, 4, 2, 1)):
        for m in range(16):
            if not m & D:
                x[m], x[m + D] = add_sub(x[m], x[m + D])
        if s < 3:
            x = [rot16(v, int(INSIDE[s][m])) for m, v in enumerate(x)]
    return x


def stage_1(x):
    """A[k0, n0] at index 16 k0 + n0, before the twiddle factors."""
    A = [None] * N
    for b in range(16):
        for m, v in enumerate(butterfly16([x[16 * m + b] for m in range(16)])):
            A[16 * bitrev(m, 4) + b] = v
    return A


def after_twiddle(A):
    return [twiddle(v, a // 16 * (a % 16)) for a, v in enumerate(A)]


def stage_2(B):
    y = [None] * N
    for b in range(16):
        for m, v in enumerate(butterfly16(B[16 * b:16 * b + 16])):
            y[16 * b + bitrev(m, 4)] = v
    return y


def fft256(x):
    """Results in the order of the lines of the radix-16 graph: line 16 a1 + a0 holds X[a1 + 16 a0]."""
    return stage_2(after_twiddle(stage_1(x)))


def samples():
    """Eight transforms: noise, two tones, and the largest inputs that 16 bits can hold."""
    rng = np.random.default_rng(2026)
    top, low = (1 << DW - 1) - 1, -(1 << DW - 1)
    n = np.arange(N)
    pack = lambda z: [(int(a), int(b)) for a, b in zip(np.rint(z.real), np.rint(z.imag))]
    tones = 20000 * np.exp(2j * np.pi * 27 * n / N) + 12000 * np.exp(2j * np.pi * (70 * n / N + 0.15))
    noise = [[(int(a), int(b)) for a, b in rng.integers(low, top + 1, (N, 2))] for _ in range(3)]
    corner = [(top if math.cos(a) >= 0 else low, top if math.sin(a) >= 0 else low) for a in 2 * np.pi * (16 * n / N) + 0.785]
    return [noise[0], noise[1], pack(tones), noise[2],
            [(low, low)] * N,                                  # everything in X[0]
            corner,                                            # large words that meet in one result
            [(top, low) if k % 2 else (low, top) for k in n],  # everything in X[128]
            [(top, 0) if k == 42 else (0, 0) for k in n]]      # one sample, word 2A


def hex_word(z, bits):
    mask = (1 << bits) - 1
    return f"{(z[0] & mask) << bits | (z[1] & mask):0{-(-2 * bits // 4)}x}"


def main():
    os.makedirs(OUT, exist_ok=True)
    data = samples()
    for name, bits, blocks in (("samples", DW, data), ("results", WL, [fft256(x) for x in data])):
        with open(os.path.join(OUT, name + ".hex"), "w", encoding="ascii") as fh:
            fh.write("\n".join(hex_word(z, bits) for block in blocks for z in block) + "\n")
        print(name + ".hex", sum(map(len, blocks)), "words")


if __name__ == "__main__":
    main()

"""Flow graphs of the N-point DFT, computed in place.

Every graph here is decimation in frequency: the input is in natural order and
row p of the graph is one memory word. A rotation is stored as an integer e and
means a multiplication by W_N^e = exp(-2j*pi*e/N).
"""
import numpy as np

HEX = "0123456789ABCDEF"


def bit(p, i):
    """Bit i of p; bits below the last one are 0."""
    return (p >> i) & 1 if i >= 0 else 0


def bitrev(p, n):
    """Reverse the n bits of p."""
    r = 0
    for _ in range(n):
        r = (r << 1) | (p & 1)
        p >>= 1
    return r


def twiddle(e, N):
    return np.exp(-2j * np.pi * (e % N) / N)


def digits_of(N):
    """Number of hexadecimal digits of an index of an N-point transform, N a power of 16."""
    nu = 0
    while 16 ** nu < N:
        nu += 1
    assert 16 ** nu == N, f"{N} is not a power of 16"
    return nu


# ---------------------------------------------------------------- radix 2, 2^2, 2^3, 2^4

def inner(q, p, level, k):
    """Rotation inside a group of k radix-2 levels, after the level with this number (0-based), as an exponent of W16.

    q are the bits of the frequency that the group has found, q[0] first; p are the bits of the index that it has
    not combined yet, p[0] first. Only p[0] is needed for radix 2^2 and 2^3. Radix 2^4 also takes p[1] after its
    second level: all multiples of 22.5 degrees then stand in one place.
    """
    kappa = sum(v << i for i, v in enumerate(q))
    if k == 4:
        return (4 * p[0] * q[0], (2 * p[0] + p[1]) * kappa, 4 * p[0] * q[-1])[level]
    return (8 >> level + 1) * p[0] * kappa


def rotation(s, n, p, k):
    """Exponent of W_N on row p after radix-2 level s (1-based) of the radix-2^k graph, N = 2^n."""
    level = (s - 1) % k                # position inside the group of k levels
    top = n - 1 - (s - 1 - level)      # address bit that the first level of the group combines
    q = [bit(p, top - i) for i in range(level + 1)]
    if level == k - 1:                 # last level of the group: the full twiddle factor
        return (p % (1 << top - level) << n - 1 - top) * sum(v << i for i, v in enumerate(q)) if top >= level else 0
    e = inner(q, [bit(p, top - level - 1 - i) for i in range(2)], level, k)
    assert (e << n) % 16 == 0
    return (e << n) // 16


def rotation_map(N, k):
    """Rotations of the radix-2^k graph (k = 1, 2, 3 or 4).

    Returns e with e[s - 1][p] = exponent on row p after radix-2 level s,
    for s = 1 .. log2(N) - 1. The last level has no rotation.
    """
    n = N.bit_length() - 1
    return [np.array([rotation(s, n, p, k) % N for p in range(N)]) for s in range(1, n)]


def run_radix2k(x, k, snapshots=False):
    """Run the radix-2^k graph. Row p of the result holds X[bitrev(p)]."""
    a = np.array(x, dtype=complex)
    N = len(a)
    n = N.bit_length() - 1
    maps = rotation_map(N, k)
    shots = [a.copy()]
    for s in range(1, n + 1):
        d = N >> s
        for p in range(N):
            if not p & d:
                a[p], a[p + d] = a[p] + a[p + d], a[p] - a[p + d]
        if s < n:
            a = a * twiddle(maps[s - 1], N)
        shots.append(a.copy())
    return (a, shots) if snapshots else a


# ---------------------------------------------------------------- radix 16

INSIDE = rotation_map(16, 4)           # the rotations inside the radix-16 butterfly: -j, powers of W16, -j


def butterfly16(a, ops=None):
    """16-point DFT of a[0..15] in natural output order, built from four radix-2 levels.

    ops, when given, counts complex additions, rotations by an odd multiple of 22.5 degrees (w16),
    by an odd multiple of 45 degrees (w8) and by -j (mj).
    """
    a = [complex(v) for v in a]
    for s, d in enumerate((8, 4, 2, 1)):
        for p in range(16):
            if not p & d:
                a[p], a[p + d] = a[p] + a[p + d], a[p] - a[p + d]
                if ops is not None:
                    ops["add"] = ops.get("add", 0) + 2
        if s < 3:
            for p in range(16):
                e = int(INSIDE[s][p])
                a[p] *= twiddle(e, 16)
                if ops is not None and e:
                    key = "w16" if e % 2 else "w8" if e % 4 else "mj"
                    ops[key] = ops.get(key, 0) + 1
    return np.array([a[bitrev(k, 4)] for k in range(16)])


def radix16_twiddles(N):
    """e[s - 1][p]: exponent on row p after radix-16 stage s, s = 1 .. log16(N) - 1."""
    maps, L, scale = [], N // 16, 1
    while L > 1:
        maps.append(np.array([scale * (p % L) * ((p // L) % 16) for p in range(N)]))
        L, scale = L // 16, scale * 16
    return maps


def run_radix16(x, snapshots=False):
    """Run the radix-16 graph (N a power of 16). Row p of the result holds X[hexrev(p)]."""
    a = np.array(x, dtype=complex)
    N = len(a)
    maps = radix16_twiddles(N)
    shots = [a.copy()]
    L, s = N // 16, 0
    while L >= 1:
        for p in range(N):
            if (p // L) % 16 == 0:
                rows = [p + m * L for m in range(16)]
                a[rows] = butterfly16(a[rows])
        if L > 1:
            a = a * twiddle(maps[s], N)
        shots.append(a.copy())
        L, s = L // 16, s + 1
    return (a, shots) if snapshots else a


def hexrev(p, nu):
    """Reverse the nu hexadecimal digits of p."""
    r = 0
    for _ in range(nu):
        r = 16 * r + p % 16
        p //= 16
    return r


# ---------------------------------------------------------------- counting

def classify(e, N):
    """'one', 'mj' (a multiple of 90 degrees), 'fixed' (another multiple of 22.5 degrees) or 'general'."""
    e %= N
    if e == 0:
        return "one"
    if e % (N // 4) == 0:
        return "mj"
    if e * 16 % N == 0:
        return "fixed"
    return "general"


def count_rotations(maps, N):
    total = {"one": 0, "mj": 0, "fixed": 0, "general": 0}
    for row in maps:
        for e in row:
            total[classify(int(e), N)] += 1
    return total

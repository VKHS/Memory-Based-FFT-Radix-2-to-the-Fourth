"""Clock-by-clock models of the memory-based FFTs.

The N-word memory is split into P banks with one read and one write port each. A pass
works on groups of sixteen words, the slots m = 0..15. The processing element takes P
words per clock, so a group needs 16/P clocks.

    element "radix16"    one closed radix-16 butterfly: P = 16, N a power of 16
    element "radix2^4"   the open butterfly, four radix-2 levels: P = 16, or folded to
                         P = 8, 4, 2 or 1; N may be any power of two from 16 on

If log2(N) is not a multiple of four, the last pass of radix 2^4 stops after level I, II or
III, because only one, two or three address bits are left.
"""
import numpy as np

from .flowgraph import bit, bitrev, butterfly16, digits_of, hexrev, inner, twiddle
from .pipelines import Delay


# ---------------------------------------------------------------- addresses

def pass_radices(n):
    return [16] * (n // 4) + ([1 << (n % 4)] if n % 4 else [])


def digits(a, n):
    """Hexadecimal digits of the address from the highest one; a short last digit is moved up
    to the top of its four bits, because its butterflies use level I first."""
    out, left = [], n
    while left >= 4:
        left -= 4
        out.append((a >> left) & 15)
    if left:
        out.append((a & ((1 << left) - 1)) << (4 - left))
    return out


def bank_of(a, n, P):
    """Bank that holds address a."""
    d = digits(a, n)
    if P == 16:
        return sum(d) % 16                             # digit sum
    x = 0
    for v in d:
        x ^= v
    if P == 8:
        return 4 * (bit(x, 3) ^ bit(x, 0)) + 2 * bit(x, 2) + bit(x, 1)
    if P == 4:
        return 2 * (bit(x, 3) ^ bit(x, 1)) + (bit(x, 2) ^ bit(x, 0))
    if P == 2:
        return bin(a).count("1") % 2                   # parity
    return 0


def slot_address(n, q, b, m):
    """Address of slot m of group b in pass q."""
    left = n - 4 * (q + 1)
    if left >= 0:
        return ((b >> left) << (left + 4)) | (m << left) | (b & ((1 << left) - 1))
    r = n % 4                                          # short last pass: sixteen neighbouring words
    digit, free = m >> (4 - r), m & ((1 << (4 - r)) - 1)
    return (b << 4) | (free << r) | digit


# ---------------------------------------------------------------- the open butterfly

class Element:
    """The radix-2^4 butterfly folded to P words per clock (P = 1, 2, 4, 8, 16).

    A word is (value, slot, radix of its pass). step() takes the P words of one clock and
    returns the P words that leave. A level that the pass does not use lets the words pass.
    """

    def __init__(self, P):
        self.P = P
        q = P.bit_length() - 1
        self.levels = [8, 4, 2, 1] if P == 1 else [0] * q + [8 >> s for s in range(q, 4)]
        self.latency = sum(self.levels)
        self.adders = 8 if P == 1 else 4 * P
        lanes = 1 if P == 1 else P // 2
        self.first = [[Delay(d) if d else None for _ in range(lanes)] for d in self.levels]
        self.second = [[Delay(d) if d and P > 1 else None for _ in range(lanes)] for d in self.levels]
        # level s combines the lanes that differ by this stride
        self.strides = [P >> 1 + s % q for s in range(4)] if P > 1 else []
        self.fixed_lanes, self.busy, self.t = set(), [0] * 4, 0
        self.pairs = []                                # (clock, level, slot, slot, (pass, group)) of every radix-2 butterfly

    @property
    def words(self):
        """Registers inside the element."""
        return sum(len(d.q) for bank in (self.first, self.second) for lv in bank for d in lv if d)

    def lane_pairs(self, level):
        d = self.strides[level]
        return [(i, i + d) for i in range(self.P) if not i & d]

    def rotate(self, level, words):
        """-j after level I, a power of W16 after level II, -j after level III."""
        out = []
        for lane, w in enumerate(words):
            if w is not None:
                v, m, R, tag = w
                e = 0
                if R >= 4 << level:                    # bits below the digit of a short pass do not count
                    free = 4 - (R.bit_length() - 1)
                    found = [bit(m, 3 - i) for i in range(level + 1)]
                    left = [bit(m, 2 - level - i) if 2 - level - i >= free else 0 for i in range(2)]
                    e = inner(found, left, level, 4)
                if e % 4:
                    self.fixed_lanes.add(lane)
                w = (v * twiddle(e, 16), m, R, tag)
            out.append(w)
        return out

    def add_sub(self, level, a, b):
        if a is None or b is None or a[2] < 2 << level:
            return a, b
        assert b[1] - a[1] == 8 >> level
        self.busy[level] += 1
        self.pairs.append((self.t - 1, level, a[1], b[1], a[3]))
        return (a[0] + b[0], *a[1:]), (a[0] - b[0], *b[1:])

    def step(self, words):
        return self.step_serial(words[0]) if self.P == 1 else self.step_parallel(words)

    def step_serial(self, w):
        """Four delay-feedback stages with 8, 4, 2 and 1 registers."""
        t = self.t
        self.t += 1
        for level, L in enumerate(self.levels):
            f, i = self.first[level][0], t - sum(self.levels[:level])
            old = f.q[0]
            if i >= 0 and (i // L) % 2 and w is not None and old is not None and w[2] >= 2 << level:
                w, diff = self.add_sub(level, old, w)
                f.shift(diff)
            else:
                w = f.shift(w)
            if level < 3:
                w = self.rotate(level, [w])[0]
        return [w]

    def step_parallel(self, words):
        """Radix-2 butterflies side by side; delay-switch-delay units where a level needs them."""
        t, w, seen = self.t, list(words), 0
        self.t += 1
        for level, D in enumerate(self.levels):
            pairs = self.lane_pairs(level)
            if D:
                for u, (i, j) in enumerate(pairs):
                    early, late = w[i], self.first[level][u].shift(w[j])
                    probe = early or late
                    if ((t - seen) // D) % 2 and probe is not None and probe[2] >= 2 << level:
                        early, late = late, early
                    w[i], w[j] = self.second[level][u].shift(early), late
                seen += D
            for i, j in pairs:
                w[i], w[j] = self.add_sub(level, w[i], w[j])
            if level < 3:
                w = self.rotate(level, w)
        return w


def read_order(P):
    """Slots read in the 16/P clocks of a group."""
    T = 16 // P
    return [[c + T * i for i in range(P)] for c in range(T)]


_WRITE_ORDER = {}


def write_order(P, R):
    """Slots written in the 16/P clocks of a group, for a pass of radix R: found by sending two groups through."""
    if (P, R) not in _WRITE_ORDER:
        pe, out = Element(P), []
        for t in range(2 * (16 // P) + pe.latency):
            slots = read_order(P)[t % (16 // P)]
            leaving = pe.step([(0j, m, R, t // (16 // P)) for m in slots])
            if leaving[0] is not None and leaving[0][3] == 0:
                out.append([w[1] for w in leaving])
        _WRITE_ORDER[P, R] = out
    return _WRITE_ORDER[P, R]


def groups_to_wait(n, P):
    """Empty groups needed between two passes so that no word is read before it is written.

    It is zero as long as the datapath has no extra pipeline registers.
    """
    N, T, radices, late = 1 << n, 16 // P, pass_radices(n), 0
    latency = Element(P).latency
    for q in range(len(radices) - 1):
        done = {}
        for b in range(N // 16):
            for c, slots in enumerate(write_order(P, radices[q])):
                for m in slots:
                    done[slot_address(n, q, b, m)] = b * T + c + latency
        for b in range(N // 16):
            for c, slots in enumerate(read_order(P)):
                for m in slots:
                    late = max(late, done[slot_address(n, q + 1, b, m)] + 1 - (N // P + b * T + c))
    return -(-late // T)


# ---------------------------------------------------------------- the processor

def run_memory_fft(x, P=16, element="radix2^4"):
    """Transform x in a memory of P banks. Returns (X, trace, info).

    trace has one dictionary per clock with the addresses and banks read and written.
    """
    mem = [complex(v) for v in x]
    N = len(mem)
    n = N.bit_length() - 1
    radices = pass_radices(n)
    closed = element == "radix16"
    assert not closed or (P == 16 and set(radices) == {16})
    pe = Element(P)
    T, wait = 16 // P, groups_to_wait(n, P)
    reads = []
    for q in range(len(radices)):
        reads += [None] * (wait * T if q else 0)
        reads += [(q, b, c) for b in range(N // 16) for c in range(T)]
    trace, images, lanes_used = [], [list(mem)], set()
    written = nontrivial = t = 0
    while written < len(radices) * N:
        row = {"clock": t, "read": None, "write": None}
        words = [None] * P
        if t < len(reads) and reads[t] is not None:
            q, b, c = reads[t]
            slots = read_order(P)[c]
            addr = [slot_address(n, q, b, m) for m in slots]
            banks = [bank_of(a, n, P) for a in addr]
            assert sorted(banks) == list(range(P)), f"read conflict at clock {t}: {banks}"
            words = [(mem[a], m, radices[q], (q, b)) for a, m in zip(addr, slots)]
            row["read"] = {"pass": q, "group": b, "slots": slots, "addr": addr, "bank": banks}
        if closed:
            y = butterfly16([w[0] for w in words])
            out = [(y[k], k, 16, words[0][3]) for k in range(16)]
        else:
            out = pe.step(words)
        if out[0] is not None:
            _, _, R, (q, b) = out[0]
            left = n - 4 * (q + 1)
            slots, addr, exps, store = [], [], [], []
            for lane, (v, m, *_rest) in enumerate(out):
                a = slot_address(n, q, b, m)
                e = 0
                if q < len(radices) - 1:               # full twiddle factor, none after the last pass
                    k0 = m if closed else bitrev(m, 4)
                    e = 16 ** q * (a & ((1 << left) - 1)) * k0
                    if k0:
                        lanes_used.add(lane)
                nontrivial += e % (N // 4) != 0
                slots.append(m); addr.append(a); exps.append(e)
                store.append((a, v * twiddle(e, N)))
            banks = [bank_of(a, n, P) for a in addr]
            assert sorted(banks) == list(range(P)), f"write conflict at clock {t}: {banks}"
            row["write"] = {"pass": q, "group": b, "slots": slots, "addr": addr, "bank": banks, "exp": exps}
            for a, v in store:                         # writes land at the end of the clock
                mem[a] = v
            written += P
            if written % N == 0:
                images.append(list(mem))
        trace.append(row)
        t += 1
    order = (lambda a: hexrev(a, digits_of(N))) if closed else (lambda a: bitrev(a, n))
    X = np.empty(N, dtype=complex)
    for a in range(N):
        X[order(a)] = mem[a]
    info = {
        "clocks": t, "radices": radices, "banks": P, "wait": wait * T,
        "words": 0 if closed else pe.words, "adders": 64 if closed else pe.adders,
        "multipliers": len(lanes_used), "rotators": 8 if closed else len(pe.fixed_lanes),
        "busy": [N // 16 * len(radices) * 8] * 4 if closed else pe.busy, "nontrivial": nontrivial,
        "images": [np.array(im) for im in images], "pairs": pe.pairs,
    }
    return X, trace, info

"""Clock-by-clock models of the pipelined FFTs.

Every word travels with a tag (transform, stage, position), so the traces and the
figures can name the content of every register at every clock. "Position" is the place
of the word in the stream that leaves the stage.

The models have no extra pipeline registers: a word that enters a butterfly leaves it
in the same clock. Extra registers would only add a constant to the latency.
"""
from collections import deque

import numpy as np

from .flowgraph import bitrev, butterfly16, digits_of, hexrev, rotation, twiddle


class Delay:
    """A first-in first-out delay of a fixed number of words."""

    def __init__(self, words):
        self.q = deque([None] * words)

    def shift(self, item):
        self.q.append(item)
        return self.q.popleft()

    def tags(self):
        """Tags from the oldest word (next to leave) to the newest."""
        return [None if w is None else w[1] for w in self.q]


# ---------------------------------------------------------------- single-path delay feedback

class R16Stage:
    """One radix-16 butterfly with fifteen feedback delays of L words."""

    radix = 16

    def __init__(self, L, N, index):
        self.L, self.N, self.index = L, N, index
        self.fifo = [Delay(L) for _ in range(15)]  # fifo[0] is the one next to the output

    @property
    def words(self):
        return 15 * self.L

    def step(self, i, word):
        """i counts the words that have entered this stage since its first one."""
        if (i // self.L) % 16 < 15:        # fill: the fifteen delays form one chain
            for f in reversed(self.fifo):
                word = f.shift(word)
            return word, "fill"
        old = [f.q[0] for f in self.fifo]  # compute: fifteen stored words and the new one
        out = [None] * 16
        if word is not None:
            y = butterfly16([w[0] for w in old] + [word[0]])
            first = i - 15 * self.L        # stream position of leg 0
            out = [(y[k], ((first // self.N), self.index, first % self.N + k * self.L)) for k in range(16)]
        for k in range(1, 16):
            self.fifo[k - 1].shift(out[k])
        return out[0], "compute"

    def tags(self):
        return [f.tags() for f in self.fifo]


class R2Stage:
    """One radix-2 butterfly with one feedback delay of L words."""

    radix = 2

    def __init__(self, L, N, index):
        self.L, self.N, self.index = L, N, index
        self.fifo = Delay(L)

    @property
    def words(self):
        return self.L

    def step(self, i, word):
        if (i // self.L) % 2 == 0:
            word = self.fifo.shift(word)
            return word, "fill"
        a, b = self.fifo.q[0], word
        total = diff = None
        if b is not None:
            first = i - self.L
            t, p = first // self.N, first % self.N
            total = (a[0] + b[0], (t, self.index, p))
            diff = (a[0] - b[0], (t, self.index, p + self.L))
        self.fifo.shift(diff)
        return total, "compute"

    def tags(self):
        return [self.fifo.tags()]


def rotation_r16(s, N, j):
    """Exponent of W_N on the j-th word leaving radix-16 stage s (1-based)."""
    L = N // 16 ** s
    return 16 ** (s - 1) * ((j // L) % 16) * (j % L)


def rotation_r24(s, n, j):
    """Exponent of W_N on the j-th word leaving radix-2 level s (1-based) of the radix-2^4 graph."""
    return rotation(s, n, j, 4)


def run_sdf(x, N, stages, rotation, order):
    """Stream len(x)/N transforms through a chain of delay-feedback stages."""
    count = len(x) // N
    start = [0]                            # clock at which each stage receives its first word
    for st in stages:
        start.append(start[-1] + (st.radix - 1) * st.L)
    trace, result = [], np.zeros((count, N), dtype=complex)
    busy = [0] * len(stages)
    for t in range(count * N + start[-1]):
        word = (complex(x[t]), (t // N, 0, t % N)) if t < count * N else None
        row = {"clock": t, "in": word and word[1], "mode": [], "out": [], "exp": [],
               "before": [st.tags() for st in stages]}
        for s, st in enumerate(stages, start=1):
            i = t - start[s - 1]
            if i < 0:                      # nothing has reached this stage yet
                word, mode = None, "idle"
            else:
                word, mode = st.step(i, word)
                busy[s - 1] += mode == "compute" and i < count * N
            e = None
            if word is not None and s < len(stages):
                e = rotation(s, word[1][2])
                word = (word[0] * twiddle(e, N), word[1])
            row["mode"].append(mode)
            row["out"].append(word and word[1])
            row["exp"].append(e)
        if word is not None:
            tr, _, j = word[1]
            row["X"] = (tr, order(j))
            result[tr, order(j)] = word[0]
        trace.append(row)
    info = {"words": sum(st.words for st in stages), "latency": start[-1], "start": start,
            "busy": busy, "lengths": [st.L for st in stages], "clocks": count * N}
    return result, trace, info


def run_r16sdf(x, N=None):
    """Radix-16 single-path delay feedback, N a power of 16."""
    N = N or len(x)
    nu, stages, L = digits_of(N), [], N // 16
    while L:
        stages.append(R16Stage(L, N, len(stages) + 1))
        L //= 16
    return run_sdf(x, N, stages, lambda s, j: rotation_r16(s, N, j), lambda j: hexrev(j, nu))


def run_r24sdf(x, N=None):
    """Radix-2^4 single-path delay feedback, N any power of two."""
    N = N or len(x)
    n = N.bit_length() - 1
    stages = [R2Stage(N >> s, N, s) for s in range(1, n + 1)]
    return run_sdf(x, N, stages, lambda s, j: rotation_r24(s, n, j), lambda j: bitrev(j, n))


# ---------------------------------------------------------------- radix-16 multi-path delay commutator

class Commutator16:
    """Delays k*D, a 16 x 16 rotating switch and delays (15 - m)*D: it transposes 16 x 16 blocks."""

    def __init__(self, D):
        self.D = D
        self.pre = [Delay(k * D) for k in range(16)]
        self.post = [Delay((15 - m) * D) for m in range(16)]
        self.t = 0

    @property
    def words(self):
        return sum(len(d.q) for d in self.pre + self.post)

    def step(self, lanes):
        r = (self.t // self.D) % 16
        self.t += 1
        a = [d.shift(w) for d, w in zip(self.pre, lanes)]
        b = [a[(r - m) % 16] for m in range(16)]
        self.inside = (a, b)               # words before and after the switch, for the figure
        return [d.shift(w) for d, w in zip(self.post, b)]


def run_r16mdc(x, N=None):
    """Radix-16 multi-path delay commutator, sixteen words per clock, N a power of 16.

    x holds len(x)/N transforms; lane m receives sample m*N/16 + t of each at clock t.
    """
    N = N or len(x)
    count = len(x) // N
    nu = digits_of(N)
    comms = [Commutator16(N // 16 ** (s + 2)) for s in range(nu - 1)]
    T = N // 16
    latency = sum(15 * c.D for c in comms)
    trace, result = [], np.zeros((count, N), dtype=complex)
    for t in range(count * T + latency):
        tr, u = t // T, t % T
        lanes = [None] * 16
        if tr < count:
            lanes = [(complex(x[tr * N + m * T + u]), (tr, 0, m * T + u)) for m in range(16)]
        row = {"clock": t, "in": [w and w[1] for w in lanes], "bf": [], "comm": [], "state": [
            ([d.tags() for d in c.pre], [d.tags() for d in c.post]) for c in comms]}
        shift = 0
        for s in range(nu):
            L = N // 16 ** (s + 1)         # distance of the legs of this stage
            i = t - shift                  # clock counted from the first word at this stage
            out = [None] * 16
            busy = lanes[0] is not None
            row["bf"].append((i // T, i % T) if busy else None)
            if busy:
                first = lanes[0][1][2]
                assert [w[1][2] - first for w in lanes] == [m * L for m in range(16)]
                y = butterfly16([w[0] for w in lanes])
                out = [(y[k], (lanes[0][1][0], s + 1, first + k * L)) for k in range(16)]
            if s < nu - 1:
                if busy:
                    out = [(v * twiddle(rotation_r16(s + 1, N, g[2]), N), g) for v, g in out]
                before = out
                out = comms[s].step(out) if i >= 0 else [None] * 16
                row["comm"].append([[w and w[1] for w in q] for q in (before, *comms[s].inside, out)]
                                   if i >= 0 else None)
                shift += 15 * comms[s].D
            lanes = out
        if lanes[0] is not None:
            row["X"] = []
            for v, (g, _, j) in lanes:
                result[g, hexrev(j, nu)] = v
                row["X"].append((g, hexrev(j, nu)))
        trace.append(row)
    info = {"words": sum(c.words for c in comms), "latency": latency, "clocks": count * T}
    return result, trace, info


# ---------------------------------------------------------------- radix-2^4 multi-path delay commutator

class BitSwap:
    """Delay-switch-delay on two lanes: exchanges a lane bit with the time bit of weight D."""

    def __init__(self, D):
        self.D, self.a, self.b, self.t = D, Delay(D), Delay(D), 0

    def step(self, upper, lower):
        early, late = upper, self.b.shift(lower)
        if (self.t // self.D) % 2:
            early, late = late, early
        self.t += 1
        return self.a.shift(early), late


def run_r24mdc(x, P):
    """Radix-2^4 multi-path delay commutator with P = 2, 4, 8 or 16 words per clock.

    Lane m receives x[m*N/P + t] at clock t. N is any power of two.
    """
    N = len(x)
    n = N.bit_length() - 1
    q = P.bit_length() - 1
    lane_bits = [n - 1 - i for i in range(q)]          # address bit carried by each lane bit, highest first
    time_bits = [n - 1 - q - i for i in range(n - q)]  # and by each time bit
    plan = []
    for s in range(1, n + 1):
        need, swap = n - s, None
        if need not in lane_bits:
            old = max(lane_bits)                       # the bit that was combined first
            i, j = lane_bits.index(old), time_bits.index(need)
            swap = (i, 1 << (n - q - 1 - j))
            lane_bits[i], time_bits[j] = need, old
        plan.append((swap, lane_bits.index(need)))
    units = {s: [BitSwap(sw[1]) for _ in range(P // 2)] for s, (sw, _) in enumerate(plan) if sw}
    T = N // P
    latency = sum(sw[1] for sw, _ in plan if sw)
    result, general, fixed = {}, {}, {}
    for t in range(T + latency):
        lanes = [(complex(x[m * T + t]), m * T + t) if t < T else None for m in range(P)]
        delay = 0
        for s, (swap, active) in enumerate(plan):
            if swap:
                stride = 1 << (q - 1 - swap[0])
                if t >= delay:
                    for u, m in zip(units[s], [m for m in range(P) if not m & stride]):
                        lanes[m], lanes[m + stride] = u.step(lanes[m], lanes[m + stride])
                delay += swap[1]
            if t < delay or t - delay >= T:
                lanes = [None] * P
                continue
            stride = 1 << (q - 1 - active)
            for m in range(P):
                if not m & stride:
                    a, b = lanes[m], lanes[m + stride]
                    assert b[1] - a[1] == N >> (s + 1)
                    lanes[m], lanes[m + stride] = (a[0] + b[0], a[1]), (a[0] - b[0], b[1])
            if s < n - 1:
                for m in range(P):
                    v, p = lanes[m]
                    e = rotation_r24(s + 1, n, p)
                    if e and s % 4 == 3:
                        general.setdefault(s, set()).add(m)
                    elif e % (N // 4) and s % 4 == 1:
                        fixed.setdefault(s, set()).add(m)
                    lanes[m] = (v * twiddle(e, N), p)
        if lanes[0] is not None:
            for v, p in lanes:
                result[bitrev(p, n)] = v
    info = {
        "words": sum(2 * u.D for us in units.values() for u in us),
        "latency": latency,
        "clocks": T,
        "adders": P * n,
        "multipliers": sum(len(v) for v in general.values()),
        "rotators": sum(len(v) for v in fixed.values()),
    }
    return np.array([result[k] for k in range(N)]), info

"""Every machine against a reference FFT, and every property that the README states."""
import itertools
import os
import re
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.costs import designs
from models.flowgraph import (INSIDE, bitrev, butterfly16, count_rotations, hexrev, radix16_twiddles, rotation_map,
                              run_radix2k, run_radix16, twiddle)
from models.memory_based import bank_of, digits, pass_radices, run_memory_fft, slot_address
from models.pipelines import run_r16mdc, run_r16sdf, run_r24mdc, run_r24sdf
from models.values import STATIONS, memory_path, pipeline_path, signal, tone

POWERS_OF_16 = [256, 4096]
POWERS_OF_2 = [1 << n for n in range(4, 13)]


def noise(n, seed=7):
    rng = np.random.default_rng(seed)
    return rng.normal(size=n) + 1j * rng.normal(size=n)


def close(a, b):
    return np.max(np.abs(np.asarray(a) - np.asarray(b))) < 1e-9


# ---------------------------------------------------------------- section 1

@pytest.mark.parametrize("N", [16] + POWERS_OF_16)
def test_radix16_flow_graph(N):
    x, nu = noise(N), (N.bit_length() - 1) // 4
    y, X = run_radix16(x), np.fft.fft(x)
    assert close(y, [X[hexrev(p, nu)] for p in range(N)])


def test_split_of_the_exponent():
    for n1, n0, k0, k1 in itertools.product(range(16), repeat=4):
        n, k = 16 * n1 + n0, k0 + 16 * k1
        assert (n * k - (16 * n1 * k0 + n0 * k0 + 16 * n0 * k1)) % 256 == 0


def test_radix16_butterfly_costs():
    ops, a = {}, noise(16)
    assert close(butterfly16(a, ops), np.fft.fft(a))
    assert ops == {"add": 64, "w16": 4, "w8": 4, "mj": 9}
    assert [sum(int(e) % 4 != 0 for e in row) for row in INSIDE] == [0, 8, 0]         # all fixed rotators behind level II


def test_twiddle_column():
    assert count_rotations(radix16_twiddles(256), 256) == {"one": 31, "mj": 1, "fixed": 16, "general": 208}


def test_constants_of_w16():
    """The three constants of rot16.v, two or three adders each."""
    five, three = lambda v: v + 4 * v, lambda v: v + 2 * v
    assert 512 - 8 * five(1) + 1 == 473 and 4 * (16 * three(1) + 1) == 196 and five(1) + 32 * five(1) + 16 == 181
    c, s = np.cos(np.pi / 8), np.sin(np.pi / 8)
    assert abs(473 / 512 - c) < 1e-3 and abs(196 / 512 - s) < 2e-4 and abs(181 / 256 - 2 ** -0.5) < 1e-4
    a, b = 0.3, -1.7
    z = a + 1j * b
    assert abs(z * twiddle(1, 16) - ((c * a + s * b) + 1j * (c * b - s * a))) < 1e-12
    assert abs(z * twiddle(2, 16) - ((a + b) + 1j * (b - a)) / np.sqrt(2)) < 1e-12
    assert abs(z * twiddle(3, 16) - ((s * a + c * b) + 1j * (s * b - c * a))) < 1e-12
    assert abs(twiddle(6, 16) + 1j * twiddle(2, 16)) < 1e-12 and abs(twiddle(9, 16) + twiddle(1, 16)) < 1e-12


# ---------------------------------------------------------------- section 2

@pytest.mark.parametrize("N", POWERS_OF_16)
def test_r16sdf(N):
    x = noise(3 * N)
    X, trace, info = run_r16sdf(x, N)
    assert close(X, np.fft.fft(x.reshape(3, N), axis=1))
    assert info["words"] == info["latency"] == N - 1
    nu = len(info["lengths"])
    assert all(b * 16 == info["clocks"] for b in info["busy"])
    for row in trace[N:2 * N]:                         # a stage computes when its hexadecimal digit is F
        for s, mode in enumerate(row["mode"]):
            digit = row["clock"] // 16 ** (nu - 1 - s) % 16
            assert (mode == "compute") == (digit == 15)
        words = [w for stage in row["before"] for box in stage for w in box]
        assert len(words) == N - 1 and None not in words


def test_r16sdf_clocks_of_n256():
    _, trace, _ = run_r16sdf(noise(256))
    assert [r["X"][1] for r in trace if "X" in r][:17] == [16 * k for k in range(16)] + [1]
    assert [r["clock"] for r in trace if "X" in r] == list(range(255, 511))


@pytest.mark.parametrize("N", POWERS_OF_16)
def test_r16mdc(N):
    x = noise(3 * N)
    X, trace, info = run_r16mdc(x, N)
    assert close(X, np.fft.fft(x.reshape(3, N), axis=1))
    assert info["words"] == N - 16 and info["latency"] == N // 16 - 1
    assert all(b is not None for row in trace[N // 16:3 * N // 16] for b in row["bf"])


# ---------------------------------------------------------------- section 3

def test_simple_map_fails_and_digit_sum_works():
    for b in range(16):
        for q in (0, 1):
            a = [slot_address(8, q, b, m) for m in range(16)]
            assert sorted(bank_of(v, 8, 16) for v in a) == list(range(16))
            assert len({v >> 4 for v in a}) == (16 if q == 0 else 1)     # bank = high digit


def test_address_rules_of_figure_9():
    _, trace, _ = run_memory_fft(noise(256), 16, "radix16")
    for t, row in enumerate(trace):
        stage, b = divmod(t, 16)
        for m, a, j in zip(row["read"]["slots"], row["read"]["addr"], row["read"]["bank"]):
            assert j == (m + b) % 16
            assert a >> 4 == ((j - b) % 16 if stage == 0 else b)
            assert row["write"]["exp"][m] == (b * m if stage == 0 else 0)


@pytest.mark.parametrize("N", POWERS_OF_16)
def test_memory_radix16(N):
    x = noise(N)
    X, _, info = run_memory_fft(x, 16, "radix16")      # raises if two words need one bank
    assert close(X, np.fft.fft(x))
    assert info["clocks"] == N // 16 * len(info["radices"])


# ---------------------------------------------------------------- section 4

@pytest.mark.parametrize("N", POWERS_OF_2)
@pytest.mark.parametrize("k", [1, 2, 3, 4])
def test_radix_2k_flow_graph(N, k):
    x, n = noise(N), N.bit_length() - 1
    X = np.fft.fft(x)
    assert close(run_radix2k(x, k), [X[bitrev(p, n)] for p in range(N)])


def test_nested_sum_of_radix_2_4():
    x = noise(256)
    X = np.fft.fft(x)
    n1, n0 = np.arange(16), np.arange(16)
    p1, p2, p3, p4 = (n1 >> 3 & 1, n1 >> 2 & 1, n1 >> 1 & 1, n1 & 1)
    assert np.array_equal(n1, 8 * p1 + 4 * p2 + 2 * p3 + p4)
    for k0 in range(16):
        q1, q2, q3, q4 = (k0 >> i & 1 for i in range(4))
        a = x.reshape(16, 16)                                             # a[n1, n0]
        s1 = a[:8] + (-1) ** q1 * a[8:]                                   # p1 is gone, rows 4 p2 + 2 p3 + p4
        s1 = s1 * ((-1j) ** (p2[:8] * q1))[:, None]
        s2 = s1[:4] + (-1) ** q2 * s1[4:]                                 # rows 2 p3 + p4
        s2 = s2 * twiddle((2 * p3[:4] + p4[:4]) * (q1 + 2 * q2), 16)[:, None]
        s3 = s2[:2] + (-1) ** q3 * s2[2:]                                 # rows p4
        s3 = s3 * ((-1j) ** (p4[:2] * q3))[:, None]
        s4 = (s3[0] + (-1) ** q4 * s3[1]) * twiddle(n0 * k0, 256)
        for k1 in range(16):
            assert abs((s4 * twiddle(n0 * k1, 16)).sum() - X[k0 + 16 * k1]) < 1e-9


def test_rotation_counts():
    maps = {k: rotation_map(256, k) for k in (1, 2, 3, 4)}
    general = {k: [count_rotations([r], 256)["general"] for r in m] for k, m in maps.items()}
    assert general == {1: [120, 112, 96, 64, 0, 0, 0], 2: [0, 176, 0, 128, 0, 0, 0], 3: [0, 0, 200, 0, 0, 64, 0], 4: [0, 0, 0, 208, 0, 0, 0]}
    assert count_rotations(maps[4], 256) == {"one": 1023, "mj": 289, "fixed": 272, "general": 208}
    # the full column is the radix-16 column with its rows in bit-reversed order
    r16 = radix16_twiddles(256)[0].reshape(16, 16)
    order = [bitrev(p, 4) for p in range(16)]
    assert order == [0, 8, 4, 12, 2, 10, 6, 14, 1, 9, 5, 13, 3, 11, 7, 15]
    assert np.array_equal(maps[4][3].reshape(16, 16), r16[order])


@pytest.mark.parametrize("N", [64, 128, 256, 512, 1024, 4096])
def test_r24sdf(N):
    x, n = noise(3 * N), N.bit_length() - 1
    X, trace, info = run_r24sdf(x, N)
    assert close(X, np.fft.fft(x.reshape(3, N), axis=1))
    assert info["lengths"] == [N >> s for s in range(1, n + 1)]
    assert info["words"] == info["latency"] == N - 1
    assert all(2 * b == info["clocks"] for b in info["busy"])
    for row in trace[N:2 * N]:                         # a level computes when its bit is 1
        for s, mode in enumerate(row["mode"]):
            assert (mode == "compute") == bool(row["clock"] >> (n - 1 - s) & 1)


@pytest.mark.parametrize("N", [128, 256, 512, 1024])
@pytest.mark.parametrize("P", [2, 4, 8, 16])
def test_r24mdc(N, P):
    x = noise(N)
    X, info = run_r24mdc(x, P)
    assert close(X, np.fft.fft(x))
    assert info["words"] == N - P and info["clocks"] == N // P


@pytest.mark.parametrize("N", POWERS_OF_2)
@pytest.mark.parametrize("P", [1, 2, 4, 8, 16])
def test_memory_radix_2_4(N, P):
    x, n = noise(N), N.bit_length() - 1
    X, _, info = run_memory_fft(x, P)                  # raises if two words need one bank
    assert close(X, np.fft.fft(x))
    if (N, P) == (32, 4):                              # the only case in which stage 2 has to wait for one group
        assert info["wait"] == 4
        return
    assert info["wait"] == 0
    assert info["clocks"] == N // P * -(-n // 4) + 16 // P - 1
    assert info["words"] == (16 - P if P > 1 else 15) and info["adders"] == {16: 64, 8: 32, 4: 16, 2: 8, 1: 8}[P]
    if N >= 256:
        assert info["multipliers"] == {16: 15, 8: 8, 4: 4, 2: 2, 1: 1}[P]


def test_values_of_every_word():
    """Section 4.6: the values in the films are those of the simulated processor, and nothing changes the energy."""
    for x in (noise(256), signal()):
        F, path = np.fft.fft(x), memory_path(x)
        _, trace, info = run_memory_fft(x, 16)
        for row, seen in zip(path, trace, strict=True):
            assert row["addr"] == seen["read"]["addr"] == seen["write"]["addr"] and row["exp"] == seen["write"]["exp"]
            assert abs((abs(row["memory"]) ** 2).sum() - (abs(x) ** 2).sum()) < 1e-8
        assert close(path[15]["memory"] * 4, info["images"][1])
        assert close(path[31]["memory"] * 16, info["images"][2]) and close(path[31]["memory"] * 16, [F[bitrev(a, 8)] for a in range(256)])
        added, turned = pipeline_path(x)               # the pipeline makes the same values, level by level
        for t, row in enumerate(path):
            s = 4 * (t // 16)
            line = [turned[s], *(v[s + i] for i in range(1, 5) for v in (added, turned))]
            for station, values in zip(STATIONS, line, strict=True):
                assert close(row["values"][station], values[row["addr"]])


def test_signal_of_section_4_6():
    """Two tones: two rows after stage 1, two words at the end, and what the slow motion of clock 10 shows."""
    x = signal()
    assert np.allclose([abs(x).min(), abs(x).max()], [0.4, 1.6], atol=1e-3)
    path = memory_path(x)
    full = lambda v: [a for a in range(256) if abs(v[a]) > 1e-9]
    assert full(path[15]["memory"]) == list(range(96, 112)) + list(range(208, 224)) and [bitrev(r, 4) for r in (6, 13)] == [6, 11]
    assert full(path[31]["memory"]) == [98, 216] and [bitrev(a, 8) for a in (98, 216)] == [70, 27]
    assert np.allclose(abs(path[31]["memory"][[98, 216]]), [9.6, 16.0])
    for t, row in enumerate(path):                     # which clock fills which place
        new = [a for a in row["addr"] if abs(row["memory"][a]) > 1e-9]
        assert new == ([96 + t, 208 + t] if t < 16 else {22: [98], 29: [216]}.get(t, []))
    assert path[10]["exp"] == [0, 80, 40, 120, 20, 100, 60, 140, 10, 90, 50, 130, 30, 110, 70, 150]
    large, small = (memory_path(tone(*q))[10]["values"] for q in ((27, 1.0, 0.0), (70, 0.6, 1.0)))
    words = lambda v: [m for m in range(16) if abs(v[m]) > 1e-9]
    assert [len(words(path[10]["values"][q])) for q in ("recalled", "I", "II", "III", "IV")] == [16, 16, 8, 4, 2]
    assert words(small["I"]) == list(range(8)) and words(large["I"]) == list(range(8, 16))
    assert words(small["IV"]) == [6] and words(large["IV"]) == [13]
    sizes = abs(np.array(pipeline_path(x)[0]))         # words 2A, 62 and D8 in the pipeline film
    assert np.allclose(sizes[:, 42].round(1), [1.3, 0.8, 0, 0, 0, 0, 0, 0, 0])
    assert np.allclose(sizes[:, 98].round(1), [0.7, 0.8, 1.2, 1.7, 2.4, 3.4, 4.8, 6.8, 9.6])
    assert np.allclose(sizes[:, 216].round(1), [0.5, 1.4, 2.0, 2.8, 4.0, 5.7, 8.0, 11.3, 16.0])
    trace = run_r24sdf(np.ones(768), 256)[1]
    leaves = {row["X"][1]: row["clock"] % 256 for row in trace if "X" in row and row["clock"] >= 512}
    assert leaves[70] == 97 and leaves[27] == 215


def test_bank_rules():
    for a in range(256):
        b = [a >> i & 1 for i in range(8)]
        x = [b[i] ^ b[i + 4] for i in range(4)]                          # the two digits, bit by bit
        assert bank_of(a, 8, 16) == (a // 16 + a % 16) % 16
        assert bank_of(a, 8, 8) == 4 * (x[3] ^ x[0]) + 2 * x[2] + x[1]
        assert bank_of(a, 8, 4) == 2 * (x[3] ^ x[1]) + (x[2] ^ x[0])
        assert bank_of(a, 8, 2) == sum(b) % 2
    assert bank_of(0b101001111, 9, 16) == (0b1010 + 0b0111 + 8 * 1) % 16         # one bit left: weight 8
    assert bank_of(0b1010011110, 10, 16) == (0b1010 + 0b0111 + 4 * 0b10) % 16    # two bits left: weight 4
    assert digits(0b101001111, 9) == [0b1010, 0b0111, 0b1000]


def test_real_time_rule():
    """A continuous stream of one word per clock needs P >= number of passes."""
    for n in range(8, 17):
        for P in (1, 2, 4, 8, 16):
            passes = len(pass_radices(n))
            assert (passes * (1 << n) // P <= 1 << n) == (P >= passes)


# ---------------------------------------------------------------- sections 3.2 and 3.5: interim results

def waits(n):
    """Clocks between storing and recalling a word, for each pair of neighbouring passes, 16 words per clock."""
    N, out = 1 << n, []
    for q in range(len(pass_radices(n)) - 1):
        stored = {slot_address(n, q, b, m): q * N // 16 + b for b in range(N // 16) for m in range(16)}
        out.append([(q + 1) * N // 16 + b - stored[slot_address(n, q + 1, b, m)] for b in range(N // 16) for m in range(16)])
    return out


@pytest.mark.parametrize("N", POWERS_OF_16)
def test_shortest_wait(N):
    """The shortest wait is N/256 clocks, between the first two passes."""
    w = [min(v) for v in waits(N.bit_length() - 1)]
    assert w[0] == N // 256 == min(w)


def test_wait_of_every_word():
    """Section 3.2: the clocks that A[k0, n0] waits in the three machines, and the example A[2, 10]."""
    sdf, mdc = run_r16sdf(np.ones(512), 256)[1], run_r16mdc(np.ones(256))[1]
    memory = run_memory_fft(np.ones(256), 16, "radix16")[1]
    found = {}
    for k0, n0 in itertools.product(range(16), repeat=2):
        a = 16 * k0 + n0
        made = 240 + n0                                                   # the butterfly of stage 1 works, then that of stage 2
        used = next(r["clock"] for r in sdf if r["clock"] >= 240 and r["out"][0] == (0, 1, 16 * k0 + 15))
        assert sdf[made]["mode"][0] == sdf[used]["mode"][1] == "compute"
        front = next(r["clock"] for r in mdc if r["bf"][0] == (0, n0))
        behind = next(r["clock"] for r in mdc if r["bf"][1] == (0, k0))
        stored = next(r["clock"] for r in memory if a in r["write"]["addr"])
        recalled = next(r["clock"] for r in memory[16:] if a in r["read"]["addr"])
        found[k0, n0] = (used - made, behind - front, recalled - stored)
        assert found[k0, n0] == (16 * k0 + 15 - n0, 15 + k0 - n0, 16 + k0 - n0)
    assert found[2, 10] == (37, 7, 8)


def test_shelves_do_the_work_of_the_delays():
    """Stage 1 of R16SDF with fifteen memories of sixteen words and one common address gives the same words."""
    x = noise(3 * 256)
    shelves, written, out = np.zeros((15, 16), dtype=complex), 0, []      # shelf 0 is the one next to the input
    for t, new in enumerate(x):
        r = t % 16                                                        # the address of all fifteen shelves
        old = [shelves[j][r] for j in range(15)]
        if t % 256 >= 240:                                                # the butterfly computes
            y = butterfly16(old[::-1] + [new])
            leaves, comes = y[0], [y[15 - j] for j in range(15)]
        else:
            leaves, comes = old[14], [new] + old[:14]
        for j in range(15):
            shelves[j][r] = comes[j]
            written += 1
        out.append(leaves)
    assert written == 15 * len(x)
    for transform in range(2):
        block = x[256 * transform:256 * (transform + 1)].reshape(16, 16)
        A = np.fft.fft(block, axis=0)                                     # A[k0, n0]
        assert close(out[256 * transform + 240:256 * transform + 496], A.reshape(-1))


def test_words_written_per_sample():
    """The table in section 3.2."""
    table = readme().split("<!-- writes -->")[1].split("<!-- end of writes -->")[0]
    body = [[c.strip() for c in line.strip().strip("|").split("|")] for line in table.strip().splitlines()][2:]
    found = {r[0]: [int(v) for v in r[2:]] for r in body}
    count = {name: [] for name in found}
    for N in POWERS_OF_16:
        x, stages = np.ones(2 * N), len(pass_radices(N.bit_length() - 1))
        registers = sum(len(box) for stage in run_r16sdf(x, N)[1][-1]["before"] for box in stage)
        count["R16SDF with belts"].append(registers)
        lanes = sum(len(lane) for unit in run_r16mdc(x, N)[1][-1]["state"] for side in unit for lane in side)
        count["R16MDC with belts"].append(lanes // 16)
        count["R16SDF with shelves"].append(15 * stages)
        _, trace, _ = run_memory_fft(np.ones(N), 16, "radix16")
        count["memory-based"].append((N + sum(len(r["write"]["addr"]) for r in trace)) // N)
    assert count == found


# ---------------------------------------------------------------- section 5: the table in the README

def readme():
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "README.md")
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def test_table_of_all_numbers():
    text = readme()
    table = text.split("<!-- numbers -->")[1].split("<!-- end -->")[0]
    rows = [[c.strip() for c in line.strip().strip("|").split("|")] for line in table.strip().splitlines()]
    body = [r for r in rows[2:]]
    found = {(r[0], int(r[1])): r for r in body}
    names = {"R16SDF": "R16SDF", "R16MDC": "R16MDC", "R2^4SDF": "R2⁴SDF", "R2^4MDC": "R2⁴MDC",
             "memory radix 16": "memory, radix 16", "memory radix 2^4": "memory, radix 2⁴"}
    checked = 0
    for d in designs(256):
        r = found[names[d["name"]], d["P"]]
        nominal = 256 * 2 // d["P"] if d["kind"] == "memory" else d["clocks"]
        numbers = [int(re.match(r"\d+", c).group()) for c in (r[2], r[4], r[5], r[6], r[7])]
        assert numbers == [d["adders"], d["fixed"], d["full"], d["words"], nominal], (r, d)
        assert float(r[3].replace("%", "").strip()) == round(100 * d["busy"], 2)
        checked += 1
    assert checked == len(body)


def test_family():
    """The table in section 5.5: which kinds of rotators the pipelines of radix 2, 2^2, 2^3 and 2^4 need behind their levels."""
    table = readme().split("<!-- family -->")[1].split("<!-- end of family -->")[0]
    body = [[c.strip() for c in line.strip().strip("|").split("|")] for line in table.strip().splitlines()][2:]
    assert [int(r[0]) for r in body] == [64, 256, 512, 1024, 2048, 4096, 65536]
    for size, *cells in body:
        N = int(size)
        for k, cell in enumerate(cells, start=1):
            count = [0, 0, 0]                                  # general angles, multiples of 22.5 degrees, multiples of 45 degrees
            for row in rotation_map(N, k):
                kinds = [np.any(row * step % N) for step in (16, 8, 4)]
                if any(kinds):
                    count[kinds.index(True)] += 1
            assert [int(v) for v in cell.split("/")] == count, (N, k)


def test_choices_of_section_5_4():
    ds = {(d["name"], d["P"]): d for d in designs(4096)}
    r2 = ds["R2^4SDF", 1]
    assert (r2["adders"], r2["full"], r2["words"]) == (24, 2, 4095)
    four = ds["memory radix 2^4", 4]
    assert (four["adders"], four["full"]) == (16, 4)
    mdc = [run_r24mdc(np.ones(4096), P)[1] for P in (2, 4, 8, 16)]
    assert [m["adders"] for m in mdc] == [24, 48, 96, 192]
    assert [m["multipliers"] for m in mdc] == [4, 8, 16, 30]
    assert [m["words"] for m in mdc] == [4094, 4092, 4088, 4080]
    assert mdc[3]["adders"] == ds["R16MDC", 16]["adders"] and mdc[3]["multipliers"] == ds["R16MDC", 16]["full"]
    assert [(ds["memory radix 2^4", P]["adders"], ds["memory radix 2^4", P]["full"]) for P in (1, 2, 8)] == [(8, 1), (8, 2), (32, 8)]
    for name in ("memory radix 16", "memory radix 2^4"):
        assert (ds[name, 16]["adders"], ds[name, 16]["full"], ds[name, 16]["clocks"]) == (64, 15, 768)

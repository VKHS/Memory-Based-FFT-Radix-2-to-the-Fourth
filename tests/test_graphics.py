"""The films and the timetable figure show what the simulated machines do."""
import os
import re
import sys

import numpy as np
import pytest

for package in ("brotli", "fontTools", "uharfbuzz"):          # needed for the lettering of the graphics
    pytest.importorskip(package)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from drawing import (build, fig_between, fig_cube, fig_delays, fig_spread, fig_waiting, film_both, film_control, film_fft, film_folded,
                     film_land, film_mdc, film_memory, film_open, film_recall, film_river, film_sdf, player)
from drawing import fig_timetables as tt
from drawing.film import Film, eased, value_at
from drawing.theme import Theme
from models.flowgraph import bitrev, hexrev
from models.memory_based import run_memory_fft
from models.pipelines import run_r16mdc, run_r16sdf, run_r24sdf
from models.values import pipeline_path, signal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = 256
STREAM = np.random.default_rng(3).normal(size=3 * N)
SDF = {16: run_r16sdf(STREAM, N)[1], 2: run_r24sdf(STREAM, N)[1]}


def registers(row):
    """Tags of all 255 registers of a delay-feedback pipeline, from the input to the output."""
    return [tag for stage in row["before"] for box in reversed(stage) for tag in reversed(box)]


HELD = {radix: [registers(row) for row in trace] for radix, trace in SDF.items()}


@pytest.mark.parametrize("radix", [16, 2])
def test_words_move_one_register_per_clock(radix):
    """Films 3 and 9: at clock t register p holds the word of line t - p."""
    for t in range(N, 2 * N):
        assert [tag[2] for tag in HELD[radix][t]] == [(t - p) % N for p in range(1, N)]


@pytest.mark.parametrize("radix", [16, 2])
def test_words_change_where_the_film_says(radix):
    """Films 3 and 9: every butterfly transforms a word in the clock given by crossings()."""
    stages, y0 = film_sdf.layout_r16() if radix == 16 else film_sdf.layout_r2()
    _, places, gates = film_sdf.path(stages, y0)
    assert len(places) == N + 1 and len(gates) == (32 if radix == 16 else 16)
    assert places == sorted(places) and gates == sorted(gates)
    for a in range(N):
        when = film_sdf.crossings(stages, a)
        assert when == sorted(when)
        for s, w in enumerate(when):
            t = N + a + int(w)
            assert SDF[radix][t]["mode"][s] == "compute"
            before = [g for g in HELD[radix][t] if g[0] == 1 and g[2] == a]
            after = [g for g in HELD[radix][t + 1] if g[0] == 1 and g[2] == a]
            assert all(g[1] <= s for g in before) and all(g[1] > s for g in after)


def test_places_in_the_commutator():
    """Film 4: the waiting words stand in the registers of the simulated commutator."""
    trace = run_r16mdc(STREAM, N)[1]
    pre = {x: r for r, x in enumerate(film_mdc.PRE) if x}
    post = {x: d for d, x in enumerate(film_mdc.POST) if x}
    seen = 0
    for k0 in range(16):
        for n0 in range(16):
            for u, (x, lane) in enumerate(film_mdc.places(k0, n0)):
                clock = 16 + n0 + u                            # second transform of the stream
                before, after = trace[clock]["state"][0]
                if x in pre:
                    tag = before[lane][len(before[lane]) - pre[x]]
                elif x in post:
                    tag = after[lane][post[x] - 1]
                else:
                    continue
                assert tag == (1, 1, 16 * k0 + n0)
                seen += 1
            stops, end = film_mdc.stops(k0, n0)
            clocks = [t for t, *_ in stops]
            assert clocks == sorted(clocks) and end == len(film_mdc.places(k0, n0)) - 1
    assert seen == 16 * (N - 16)                               # every register in every clock: 15 + k0 - n0 for each word


@pytest.mark.parametrize("element", ["radix16", "radix2^4"])
def test_memory_films_start_and_end_at_the_same_address(element):
    """Films 7 and 11: sixteen words leave sixteen banks and return to the same addresses in the same clock."""
    _, trace, info = run_memory_fft(signal(), 16, element)
    assert len(trace) == 32
    for row in trace:
        assert sorted(row["read"]["addr"]) == sorted(row["write"]["addr"]) and sorted(row["read"]["bank"]) == list(range(16))
    plan = film_memory.Plan(element != "radix16")
    way = film_memory.visit(plan, 42, 2)
    assert way[0][1:3] == way[-1][1:3] == film_memory.cell(42) and [t for t, *_ in way] == sorted(t for t, *_ in way)
    order = (lambda a: hexrev(a, 2)) if element == "radix16" else (lambda a: bitrev(a, 8))
    F = np.fft.fft(signal())
    assert np.allclose(info["images"][-1], [F[order(a)] for a in range(N)])           # the last dials are the transform
    rows = [r for r in range(16) if abs(info["images"][1][16 * r:16 * r + 16]).max() > 1e-9]
    assert rows == ([6, 11] if element == "radix16" else [6, 13])


# ---------------------------------------------------------------- interim results, section 3

def test_waiting_times():
    """Figure 10: the waiting time of every interim result in the three simulated machines."""
    w = fig_waiting.waits()
    sdf = {}
    for t in range(N, 3 * N):
        for tag in HELD[16][t]:
            if tag and tag[0] == 1 and tag[1] == 1:            # second transform, after stage 1
                sdf[tag[2]] = sdf.get(tag[2], 0) + 1
    mdc = {}
    for row in run_r16mdc(STREAM, N)[1]:
        for side in row["state"][0]:
            for lane in side:
                for tag in lane:
                    if tag and tag[0] == 1:
                        mdc[tag[2]] = mdc.get(tag[2], 0) + 1
    memory = film_recall.life()
    for k0 in range(16):
        for n0 in range(16):
            a = 16 * k0 + n0
            assert w["R16SDF"][k0, n0] == sdf.get(a, 0) == 16 * k0 + 15 - n0
            assert w["R16MDC"][k0, n0] == mdc.get(a, 0) == 15 + k0 - n0
            assert w["memory"][k0, n0] == memory[a][1] - memory[a][0] == 16 + k0 - n0


def test_stored_and_recalled():
    """Film 6: sixteen results of sixteen rows are stored in one clock, sixteen words of one row are recalled in one clock."""
    times = film_recall.life()
    for t in range(16):
        assert sorted(a // 16 for a, (s, _) in times.items() if s == t) == list(range(16))
        assert [a for a, (_, r) in times.items() if r == 16 + t] == list(range(16 * t, 16 * t + 16))
    assert times[film_recall.FOLLOW] == (10, 18)
    assert len({film_recall.cell(a) for a in range(N)}) == N


def test_belt_and_shelf():
    """Film 5: a shift register and a memory with a moving address give out the same words."""
    belt, shelf = [None] * 16, [None] * 16
    for t, word in enumerate(range(200)):
        out = belt[-1]
        belt = [word] + belt[:-1]
        assert shelf[t % 16] == out
        shelf[t % 16] = word


def test_fifteen_delays():
    """Figure 11: the 240 registers of stage 1; every shelf holds the words n0 = 0 to 15 once."""
    held = fig_delays.contents()
    assert sorted(held) == list(range(1, 16)) and sum(len(v) for v in held.values()) == 240
    for tags in held.values():
        assert sorted(a % 16 for _, _, a in tags) == list(range(16))


def test_three_passes():
    """Figure 14: the clocks, partners and banks of address 2A7 = 679 for N = 4096."""
    seen, clocks = fig_cube.visits()
    assert fig_cube.A == 0x2A7 == 679 and clocks == 768 and [t for t, *_ in seen] == [167, 295, 554]
    for (_, addr, banks), step in zip(seen, (256, 16, 1)):
        assert {b - a for a, b in zip(addr, addr[1:])} == {step} and sorted(banks) == list(range(16))
        assert banks[addr.index(679)] == 3
    assert hexrev(679, 3) == 1954 == 0x7A2


# ---------------------------------------------------------------- from radix 16 to radix 2^4, section 4

def test_cards():
    """Film 8: one, two, four, eight and sixteen inputs in every word; the last cards are the 16-point DFT."""
    M = film_open.contents()
    assert [set((abs(m) > 1e-9).sum(axis=1)) for m in M] == [{1}, {2}, {4}, {8}, {16}]
    F = np.fft.fft(np.eye(16), axis=0)
    assert np.allclose(M[-1], [F[bitrev(m, 4)] for m in range(16)])


def test_one_butterfly_in_both_pipelines():
    """Film 10 and Figure 19: the clocks of the sixteen coloured words, and 64 additions in both machines."""
    (r16, _), (r2, _), (top, below) = film_sdf.layout_r16(), film_sdf.layout_r2(), film_both.stages()
    for stages in (r16, r2, top, below):
        film_sdf.path(stages, 0)                               # counts the registers in front of every stage
    for a in fig_spread.LINES:
        assert [a + int(w) for w in film_sdf.crossings(r16, a)[:1]] == [250] == [a + int(w) for w in film_sdf.crossings(top, a)]
        clocks = [a + int(w) for w in film_sdf.crossings(r2, a)[:4]]
        assert clocks == fig_spread.level_clocks(a) == [a + int(w) for w in film_sdf.crossings(below, a)]
    adds = fig_spread.additions()
    assert min(adds) == 138 and max(adds) == 474 and len(adds) == 19 and sum(adds.values()) == 64
    assert set(adds.values()) == {2, 4, 6, 8} and adds[250] == 8
    waits = [{t[q + 1] - t[q] for t in map(fig_spread.level_clocks, fig_spread.LINES)} for q in range(3)]
    assert [(min(w), max(w)) for w in waits] == [(0, 192), (0, 96), (0, 48)]


@pytest.mark.parametrize("P,clocks,registers_inside,longest", [(16, 1, 0, 0), (8, 3, 8, 2), (4, 7, 12, 4), (2, 15, 14, 8), (1, 31, 15, 12)])
def test_between_recall_and_store(P, clocks, registers_inside, longest):
    """Figure 23: one access to recall and one to store a word, and 32 small butterflies in between."""
    recall, store, pairs, info = fig_between.life(P)
    assert sorted(recall) == sorted(store) == list(range(16)) and max(store.values()) + 1 == clocks
    assert len(pairs) == 32 and info["words"] == registers_inside
    wait = 0
    for m in range(16):
        mine = [t for t, _, a, b in pairs if m in (a, b)]
        assert len(mine) == 4 and recall[m] <= mine[0] <= mine[1] <= mine[2] <= mine[3] <= store[m]
        wait = max(wait, *(q - p for p, q in zip(mine, mine[1:])))
    assert wait == longest


# ---------------------------------------------------------------- the smallest processor, values, timetables, files

def test_smallest_processor():
    """Film 12: a word is written back to its address 15 clocks after it was read; 527 clocks in all."""
    _, trace, info = run_memory_fft(np.ones(N), 1)
    assert len(trace) == 527 and info["adders"] == 8 and info["multipliers"] == 1
    order = [row["read"]["addr"][0] for row in trace if row["read"]]
    assert order == [16 * m + b for b in range(16) for m in range(16)] + list(range(N))
    assert [row["write"]["addr"][0] for row in trace if row["write"]] == order
    assert [t for t, row in enumerate(trace) if row["write"]] == list(range(15, 527))
    for t, row in enumerate(trace[:512]):                      # carrier t mod 16 always carries slot t mod 16
        assert row["read"]["slots"] == [t % 16] and trace[t + 15]["write"]["slots"] == [t % 16]
    _, places, gates, stages = film_folded.element()
    assert len(places) == 17 and len(gates) == 8 and film_folded.LOOP % 16 == 0
    for t, level, m0, m1, (q, b) in info["pairs"]:             # the clock in which each level works for the two words
        start = 256 * q + 16 * b
        assert all(int(film_sdf.crossings(stages, m)[level]) == t - start - m for m in (m0, m1))


def test_values_in_the_films():
    """Film 2: two tones, fourteen of sixteen rows empty after stage 1, two words left at the end."""
    x, A, B, X = film_fft.stages()
    F = np.fft.fft(signal())
    assert np.allclose(X, [[F[k0 + 16 * k1] for k1 in range(16)] for k0 in range(16)]) and np.allclose(abs(A), abs(B))
    assert [k0 for k0 in range(16) if abs(A[k0]).max() > 1e-9] == [6, 11]
    size = abs(F)
    assert sorted(np.flatnonzero(size > 1e-9)) == [27, 70] and np.allclose([size[27], size[70]], [256, 153.6])


def test_places_in_the_3d_processor():
    """Films 1 and 13: every address has a place of its own, and the open places of a clock are a diagonal or a row."""
    trace = run_memory_fft(np.ones(N), 16)[1]
    assert len({film_land.cell(a) for a in range(N)}) == N
    for t, row in enumerate(trace):
        for m, a, j in zip(*(row["read"][k] for k in ("slots", "addr", "bank"))):
            assert film_land.cell(a) == (a // 16 + 0.5, j + 0.5) and j == (m + row["read"]["group"]) % 16
        b = t % 16
        shown = {(r + 0.5, (r + b) % 16 + 0.5) for r in range(16)} if t < 16 else {(b + 0.5, j + 0.5) for j in range(16)}
        assert {film_land.cell(a) for a in row["read"]["addr"]} == shown
    from models.values import memory_path
    assert film_land.visits(memory_path(signal()))[42] == [10, 18]


def test_five_bits():
    """Film 13: the counter gives the rows, the turn of the rotator and the exponents of every clock."""
    trace = run_memory_fft(np.ones(N), 16)[1]
    for t, row in enumerate(trace):
        stage, b = t >> 4, t & 15
        for m, a, j, e in zip(range(16), row["read"]["addr"], row["read"]["bank"], row["write"]["exp"]):
            assert a // 16 == (b if stage else (j - b) % 16) and e == (0 if stage else b * bitrev(m, 4))
            way = film_control.lanes(j, b)
            assert way[0] == j and way[-1] == m
            assert [(p - q) % 16 for p, q in zip(way, way[1:])] == [b & 8, b & 4, b & 2, b & 1]
        for lane in zip(*(film_control.lanes(j, b) for j in range(16))):
            assert sorted(lane) == list(range(16))             # no two words on one lane
    for q in range(5):                                         # the lamps
        on = film_control.bit_track(q)
        assert [round(value_at(on, t + 0.5)[0]) for t in range(32)] == [t >> q & 1 for t in range(32)]


def test_places_in_the_3d_pipeline():
    """Film 15: 255 different places, and every register holds the word, the level and the value of the simulated pipeline."""
    spots = [film_river.spot(p) for p in range(1, N)]
    assert len(set(spots)) == N - 1
    for q in range(8):                                         # neighbours in a loop stand side by side
        for p in range(film_river.FIRST[q] + 1, film_river.FIRST[q + 1]):
            (x0, y0), (x1, y1) = film_river.spot(p), film_river.spot(p + 1)
            assert abs(abs(x1 - x0) + abs(y1 - y0) - (1 if x0 == x1 else film_river.P)) < 1e-9
    added, turned = pipeline_path(signal())
    levels = {}
    for t in (N, N + 77, N + 170, 2 * N - 1):
        for p, (_, done, a) in enumerate(HELD[2][t], 1):
            q = next(i for i in range(8) if film_river.FIRST[i] < p <= film_river.FIRST[i + 1])
            assert a == (t - p) % N and done == q + film_river.second(q, a)
            levels[p] = done
    assert len(levels) == N - 1
    trace = run_r24sdf(signal(), N)[1]                         # words that are finished leave in the order of the lines
    assert [row["X"][1] for row in trace if "X" in row] == [bitrev(a, 8) for a in range(N)]
    assert np.allclose(added[8] * 16, [np.fft.fft(signal())[bitrev(a, 8)] for a in range(N)])


MACHINES = {"R16SDF": (tt.r16sdf, 16), "R16MDC": (tt.r16mdc, 16), "memory 16": (lambda: tt.memory(16, "radix16"), 16), "R24SDF": (tt.r24sdf, 2),
            "memory 2^4, 16 words": (lambda: tt.memory(16, "radix2^4"), 2), "memory 2^4, 8 words": (lambda: tt.memory(8, "radix2^4"), 2)}


@pytest.mark.parametrize("name", MACHINES)
def test_timetables_have_the_same_butterflies(name):
    """Figure 25: all machines of one radix compute the butterflies of one flow graph, each word in the right order."""
    make, radix = MACHINES[name]
    m = make()
    if radix == 16:
        graph = {(1, tuple(b + 16 * i for i in range(16))) for b in range(16)} | {(2, tuple(16 * b + i for i in range(16))) for b in range(16)}
    else:
        graph = {(s + 1, (a, a + (128 >> s))) for s in range(8) for a in range(N) if not a & (128 >> s)}
    assert {(s, tuple(lines)) for _, s, lines, _ in m["combs"]} == graph and len(m["combs"]) == len(graph)
    for a in range(N):
        mine = sorted((s, t) for t, s, lines, _ in m["combs"] if a in lines)
        assert [t for _, t in mine] == sorted(t for _, t in mine)
        if m["come"][a] is not None:
            assert m["come"][a] <= mine[0][1] and mine[-1][1] <= m["go"][a]
    assert max(t for t, *_ in m["combs"]) < m["end"]


@pytest.mark.parametrize("radix,make", [(16, tt.r16sdf), (2, tt.r24sdf)])
def test_timetables_of_the_pipelines(radix, make):
    """Figure 25: the clocks of the combs are the clocks in which the simulated butterflies compute."""
    x = np.random.default_rng(4).normal(size=N)
    trace = (run_r16sdf if radix == 16 else run_r24sdf)(x)[1]
    for s in range(2 if radix == 16 else 8):
        work = [t for t, row in enumerate(trace) if row["mode"][s] == "compute" and row["out"][s] is not None]
        assert sorted(t for t, stage, *_ in make()["combs"] if stage == s + 1) == work


def test_picture_without_motion():
    """A program that does not play a film shows the clock Film.still: the state stands in the attributes."""
    f = Film(Theme(), 100, "title", "text", clocks=8, seconds=2, start=6, still=1.5)
    f.open(f.cls(f.move([(0, 0, 0), (4, 40, 8)], own=1)))      # half a clock after its own start
    f.open(f.cls(f.fade([(0, 0), (1, 1)])), f.at(1.25) + ' opacity="0"')
    f.open(f.cls(f.paint([(0, "#000000"), (2, "#646464")], own=0, timing="step-end")), 'fill="#ffffff"')
    f.open(f.cls(f.paint([(0, "#000000"), (2, "#646464")], own=0)))
    f.open(f.cls(f.trip([(0, 0, 0, 1, "linear"), (1, 10, 0, None, "ease-in-out"), (2, 20, 0, None, "step-end"), (4, 90, 0, 0, "linear")], own=0)))
    for _ in range(5):
        f.close()
    tags = re.findall(r'<g class="c\d+"[^>]*>', f.svg())
    assert ['transform="translate(5,1)"' in tags[0], 'opacity="0.25"' in tags[1], 'fill="#000000"' in tags[2], 'fill="#4b4b4b"' in tags[3]] == [True] * 4
    assert "fill=\"#ffffff\"" not in tags[2] and 'opacity="0"' not in tags[1]
    assert 'transform="translate(15,0)"' in tags[4]            # half of the way after half of a symmetric step
    assert [round(eased("ease-in", u), 3) for u in (0, 0.5, 1)] == [0, 0.315, 1] and eased("steps(4)", 0.6) == 0.5


def test_files():
    """Every graphic is in the README, every image of the README exists, and all of them are light."""
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as fh:
        text = fh.read()
    images = re.findall(r'<img src="figures/([^"]+)\.svg" width="(\d+)" height="(\d+)" alt="[^"]+">', text)
    used = [name for name, _, _ in images]
    captions = re.findall(r'<img src="figures/(film-)?(\d\d)-[^>]+>\n\n\*\*(Film|Figure) (\d+)\.\*\*', text)
    assert len(captions) == len(images) and all(int(a) == int(b) and (word == "Film") == bool(film) for film, a, word, b in captions)
    for word in ("Film", "Figure"):                            # numbered in the order of the page
        assert [int(b) for _, _, w, b in captions if w == word] == list(range(1, sum(w == word for _, _, w, _ in captions) + 1))
    assert sorted(used) == sorted(build.GRAPHICS) and len(set(used)) == len(used) == text.count("<img ")
    for name, width, height in images:                         # the page keeps the right place free while a graphic loads
        with open(os.path.join(ROOT, "figures", f"{name}.svg"), encoding="utf-8") as fh:
            assert f'viewBox="0 0 {width} {height}"' in fh.read(4000)
    assert not re.search(r"prefers-color-scheme", text)
    for anchor in re.findall(r"\]\(#([\w-]+)\)", text):        # every link inside the page has its target
        assert f'<a id="{anchor}"></a>' in text, anchor
    with open(os.path.join(ROOT, "clock-by-clock.html"), encoding="utf-8") as fh:
        page = fh.read()
    for name, _, _ in player.FILMS:
        with open(os.path.join(ROOT, "figures", f"{name}.svg"), encoding="utf-8") as fh:
            assert fh.read().strip() in page

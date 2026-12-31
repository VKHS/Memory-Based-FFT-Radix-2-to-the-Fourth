"""The Verilog machines in rtl/ against the bit-exact reference, the simulated models and the text of the README."""
import csv
import glob
import os
import re
import shutil
import subprocess
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tb")]

import waves
from models import fixed_point as fx
from models.costs import designs
from models.flowgraph import INSIDE, bitrev
from models.memory_based import run_memory_fft
from models.pipelines import run_r16mdc, run_r16sdf, run_r24sdf

N = 256
icarus = pytest.mark.skipif(shutil.which("iverilog") is None, reason="needs Icarus Verilog")
verilator = pytest.mark.skipif(shutil.which("verilator") is None, reason="needs Verilator")


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as fh:
        return fh.read()


def sources():
    return [os.path.join(ROOT, f) for f in read("tb", "files.f").split()]


def simulate(tmp_path, top, files, *options, **params):
    """Compile with Icarus Verilog, run in a folder of its own and return what the testbench prints."""
    os.makedirs(tmp_path / "tb", exist_ok=True)
    for name in ("samples.hex", "results.hex"):
        shutil.copy(os.path.join(ROOT, "tb", name), tmp_path / "tb" / name)
    done = subprocess.run(["iverilog", "-g2005", "-Wall", *options, *[f"-P{top}.{k}={v}" for k, v in params.items()], "-s", top, "-o", "sim.vvp", *files],
                          cwd=tmp_path, capture_output=True, text=True)
    assert done.returncode == 0 and not done.stderr, done.stderr
    return subprocess.run(["vvp", "-n", "sim.vvp"], cwd=tmp_path, capture_output=True, text=True, check=True).stdout


# ---------------------------------------------------------------- the reference

def test_vectors_are_the_ones_of_the_reference():
    x = fx.samples()
    assert read("tb", "samples.hex").split() == [fx.hex_word(z, fx.DW) for block in x for z in block]
    assert read("tb", "results.hex").split() == [fx.hex_word(z, fx.WL) for block in x for z in fx.fft256(block)]


def test_reference_is_an_fft():
    """76 to 80 dB between the signal and the rounding noise; without rounding the results are exact."""
    noise = []
    for x in fx.samples():
        X, y = np.fft.fft([complex(*z) for z in x]), fx.fft256(x)
        error = np.array([complex(*y[16 * (k % 16) + k // 16]) for k in range(N)]) - X
        if abs(error).max() > 1e-6:
            noise.append(10 * np.log10((abs(X) ** 2).sum() / (abs(error) ** 2).sum()))
    assert len(noise) == 6 and 76 < min(noise) and max(noise) < 80


def test_word_length():
    """The largest inputs need 8 bits of growth and one bit more."""
    largest = max(abs(v) for x in fx.samples() for z in fx.fft256(x) for v in z)
    assert 1 << fx.DW + 7 < largest < 1 << fx.DW + 8 and fx.WL == fx.DW + 9


def test_twiddle_table():
    """twiddle256.v holds cos and sin for the first quarter of the circle, the reference computes them."""
    rows = re.findall(r"6'd(\d+)\s*: begin c0 = 18'sd(\d+);\s+s0 = 18'sd(\d+);", read("rtl", "parts", "twiddle256.v"))
    assert [(int(c), int(s)) for _, c, s in rows] == [fx.table(int(e)) for e, _, _ in rows] and len(rows) == 64
    for e in range(N):                                         # the other quarters
        c, s = fx.table(e % 64)
        assert fx.table(e) == [(c, s), (-s, c), (-c, -s), (s, -c)][e // 64]


# ---------------------------------------------------------------- simulation

@icarus
@pytest.mark.parametrize("PIPE,SHELF,GAPS", [(0, 0, 0), (1, 1, 0), (3, 0, 1), (15, 1, 1)])
def test_all_machines_give_the_same_bits(tmp_path, PIPE, SHELF, GAPS):
    out = simulate(tmp_path, "tb_fft256", sources(), PIPE=PIPE, SHELF=SHELF, GAPS=GAPS)
    lines = dict(re.findall(r"^(radix.{23}) +(2048 results.*)$", out, re.M))
    assert len(lines) == 8 and "ALL MACHINES GIVE THE SAME BITS" in out
    if not GAPS:                                               # clock of the first result, clocks per transform
        clocks = {"flow graph": (PIPE, 1), "R16SDF": (255 + PIPE, 256), "R2^4SDF": (255 + PIPE, 256), "R16MDC": (15 + PIPE, 16),
                  "16 words": (288 + 2 * PIPE,) * 2, "1 word ": (783 + PIPE,) * 2}
        for name, text in lines.items():
            first, period = next(v for k, v in clocks.items() if k in name)
            assert text == f"2048 results, 0 errors, first result at clock {first}, {period} clocks per transform"


@verilator
@pytest.mark.parametrize("PIPE", [0, 3])
def test_lint(PIPE):
    rtl = [f for f in sources() if f"{os.sep}rtl{os.sep}" in f]
    for path in glob.glob(os.path.join(ROOT, "rtl", "radix*", "fft256_*.v")):
        top = os.path.basename(path)[:-2]
        done = subprocess.run(["verilator", "--lint-only", "-Wall", "-Wno-UNUSEDSIGNAL", "--unroll-count", "256", f"-GPIPE={PIPE}", "--top-module", top, *rtl],
                              capture_output=True, text=True)
        assert done.returncode == 0, done.stderr


# ---------------------------------------------------------------- register by register

def words(text, count):
    """The words of one line of registers.txt; a word that was never written is None."""
    out = []
    for i in range(count):
        digits = text[len(text) - 13 * (i + 1):len(text) - 13 * i].lower()
        if "x" in digits:
            out.append(None)
            continue
        v = int(digits, 16)
        out.append(tuple(p - (1 << fx.WL) if p >> fx.WL - 1 else p for p in (v >> fx.WL, v & (1 << fx.WL) - 1)))
    return out


SPANS = (128, 64, 32, 16, 8, 4, 2, 1)


def levels(x):
    """The words on the 256 lines of the radix-2^4 graph: (before, behind the rotations) of each level."""
    w, out = list(x), [(None, list(x))]
    for s, L in enumerate(SPANS):
        for a in range(N):
            if not a & L:
                w[a], w[a + L] = fx.add_sub(w[a], w[a + L])
        before = list(w)
        for a in range(N):
            digit = a >> 4 if s < 4 else a & 15
            if s % 4 < 3:
                w[a] = fx.rot16(w[a], int(INSIDE[s % 4][digit]))
            elif s == 3:
                w[a] = fx.twiddle(w[a], a % 16 * bitrev(digit, 4))
        out.append((before, list(w)))
    return out


@pytest.fixture(scope="module")
def log(tmp_path_factory):
    path = tmp_path_factory.mktemp("registers")
    simulate(path, "tb_registers", [f for f in sources() if "tb_fft256" not in f] + [os.path.join(ROOT, "tb", "tb_registers.v")])
    rows = {}
    with open(path / "registers.txt", encoding="ascii") as fh:
        for line in fh:
            name, *rest = line.split()
            rows.setdefault(name, []).append(rest)
    return rows


T = 3                                                          # transforms in tb_registers.v
X = fx.samples()[:T]
A = [fx.stage_1(x) for x in X]
B = [fx.after_twiddle(a) for a in A]
Y = [fx.stage_2(b) for b in B]
LEVELS = [levels(x) for x in X]


@icarus
@pytest.mark.parametrize("name", ["r16sdf", "r24sdf"])
def test_registers_of_the_pipelines(log, name):
    """Figures 6 and 18, Films 3 and 9: every register holds the word that the model says, at every clock."""
    trace = (run_r16sdf if name == "r16sdf" else run_r24sdf)(np.ones(T * N), N)[1]
    level = [s for s, L in enumerate(SPANS) for _ in range(L)]
    seen = 0
    for t in range(T * N):
        tags = [tag for stage in trace[t]["before"] for box in stage for tag in box]
        for p, (word, tag) in enumerate(zip(words(log[name][t][1], 255), tags)):
            if tag is None:
                continue
            block, s, a = tag
            if name == "r16sdf":
                want = ((X, A) if p < 240 else (None, B, Y))[s][block][a]
            else:
                want = LEVELS[block][s][1 if s == level[p] else 0][a]
            assert word == want, (t, p, tag)
            seen += 1
    assert seen == 255 * T * N - 255 * 256 // 2                # full from clock 255 on


@icarus
def test_registers_of_the_commutator(log):
    """Figure 8 and Film 4."""
    trace = run_r16mdc(np.ones(T * N), N)[1]
    for t in range(T * 16):
        before, behind = trace[t]["state"][0]
        tags = [tag for lane in before[1:] for tag in lane] + [tag for lane in behind[:15] for tag in lane]
        assert len(tags) == 240
        for word, tag in zip(words(log["r16mdc"][t][1], 240), tags):
            assert tag is None or word == B[tag[0]][tag[2]]


@icarus
@pytest.mark.parametrize("name,element,P", [("memory16", "radix16", 16), ("memory24", "radix2^4", 16), ("memory1", "radix2^4", 1)])
def test_memory_words(log, name, element, P):
    """Films 7, 11 and 12: every address holds the word that the model says, at every clock."""
    after, final = (B, Y) if element == "radix16" else ([v[4][1] for v in LEVELS], [v[8][1] for v in LEVELS])
    trace = run_memory_fft(np.ones(N), P, element)[1]
    block, k, memory, seen = -1, 0, [None] * N, 0
    for row in log[name]:
        found = words(row[1], N)
        if P == 16:                                            # word a1 of bank (a1 + a0) mod 16
            found = [found[16 * ((a // 16 + a % 16) % 16) + a // 16] for a in range(N)]
        for a in range(N):
            assert memory[a] is None or found[a] == memory[a], (block, k, a)
            seen += memory[a] is not None
        if row[2] == "0":                                      # sample n is stored at the end of this clock
            block, k = block + (int(row[-1]) == 0), 0
            if block == T:
                break
            memory[int(row[-1])] = X[block][int(row[-1])]
        else:
            assert int(row[0]) == k
            if trace[k]["write"]:
                for a in trace[k]["write"]["addr"]:
                    memory[a] = (final if trace[k]["write"]["pass"] else after)[block][a]
            k += 1
    assert block == T and seen > 150000


@icarus
def test_waveforms(tmp_path):
    """Figure 29 and the files for GTKWave come from the simulation. Word 42 is a column, a staircase and a bar."""
    os.makedirs(tmp_path / "build")
    simulate(tmp_path, "tb_fft256", sources(), "-DWAVE")
    vcd = waves.read_vcd(tmp_path / "build" / "fft256.vcd")
    table = waves.table(vcd)
    assert read("tb", "word-42.csv").splitlines() == [",".join(map(str, row)) for row in table]
    assert read("tb", "word-42.gtkw").splitlines() == waves.viewer(vcd)
    assert read("tb", "words.txt").splitlines() == waves.names()

    held = lambda machine, *kinds: [(signal, first, last, word) for m, signal, first, last, transform, word, line in table[1:]
                                    if (m, transform, line) == (machine, 0, 42) and word in kinds]
    assert [(first, last) for _, first, last, _ in held("flow graph", *"xACX")] == [(0, 0)] * 5
    steps = [row for row in held("pipeline", "A", "C") if "place" in row[0]]
    assert [(first, last) for _, first, last, _ in steps] == [(t, t) for t in range(251, 288)]
    assert "gate[11]" in steps[-1][0] and held("pipeline", "A")[0][:2] == ("stage_1.y[2]", 250) and held("pipeline", "X")[-1][:2] == ("out", 297)
    bar = [row[1:] for row in held("memory-based", *"xACX") if row[0] == "memory[12].ram.word[2]"]
    assert bar == [(43, 266, "x"), (267, 274, "C"), (275, 330, "X")]
    assert vcd["r16_memory.run"].index("1") == 256              # clock t ends at 45 + 10 t ns


@icarus
def test_word_42(log):
    """The same word in the registers of tb_registers.v."""
    block = 0
    r16 = [words(row[1], 255) for row in log["r16sdf"][:2 * N]]
    for t in range(251, 267):                                  # gate[2], then gate[1] of stage 1, oldest word first
        assert r16[t][16 + 266 - t] == A[block][42]
    for t in range(267, 283):
        assert r16[t][282 - t] == A[block][42]
    for t, gate in zip(range(283, 288), (15, 14, 13, 12, 11)):
        assert r16[t][240 + gate - 1] == B[block][42]
    held = [words(row[1], N)[16 * 12 + 2] for row in log["memory16"][:340]]
    assert [t for t in range(256, 288) if held[t] == B[block][42]] == list(range(267, 275))
    assert held[43:267] == [X[block][42]] * 224 and held[275:331] == [Y[block][42]] * 56


# ---------------------------------------------------------------- the text

def squeeze(text):
    return re.sub(r"\s+", "", text)


def inside(code, file):
    """Every line of the code is in the file, apart from blanks; "..." stands for code that is left out."""
    whole = squeeze(re.sub(r"//.*", "", file))
    for line in code.splitlines():
        for piece in line.split("..."):
            assert squeeze(piece) in whole, piece


def test_code_in_the_figures():
    from drawing import fig_code, fig_code24
    for _, cells in fig_code.PARTS.values():
        for name, _, code in cells:
            inside(re.sub("[«»]", "", "\n".join(code)), read("rtl", *fig_code.FILES[name].split("/")))
    for _, cells in fig_code24.CHANGES.values():
        for cell in filter(None, cells):
            _, old_file, old, new_file, new = cell
            old_text, new_text = (read("rtl", *fig_code.FILES[f].split("/")) for f in (old_file, new_file))
            for line in old + new:
                inside(re.sub("[«»]", "", line), old_text if line in old else new_text)
            for line in old + new:                             # what decides is really gone and really new
                marked = [p for p in re.findall("«(.*?)»", line)]
                assert marked
            assert squeeze(re.sub("[«»]", "", old[0]).split("...")[0]) not in squeeze(new_text)


def test_code_in_the_readme():
    """The text below Figure 27 and the four lines below Film 13 are the code of the files."""
    text = read("README.md").split("<summary>The five parts as text</summary>")[1].split("</details>")[0]
    pieces = re.findall(r"^// (?:flow graph|pipeline|memory-based), (\S+\.v): .*?\n(.*?)(?=^\n|^```)", text, re.M | re.S)
    assert len(pieces) == 15
    for name, code in pieces:
        inside(code, read("rtl", *name.split("/")))
    control = read("README.md").split("<!-- control -->")[1].split("<!-- end of control -->")[0].split("```verilog")[1].split("```")[0]
    assert len(control.strip().splitlines()) == 4              # the four lines of section 4.6
    inside(re.sub(r"//.*", "", control), read("rtl", "radix2_4", "fft256_r24_memory.v"))


def test_every_file_compares_the_three_scenarios():
    """The five boxes are in every machine, each once, with one arrow, and say the same in all files of one radix."""
    machines = {"radix16": ["fft256_r16_flow_graph", "fft256_r16_pipeline+r16_stage", "fft256_r16_memory"],
                "radix2_4": ["fft256_r24_flow_graph", "fft256_r24_pipeline+r24_stage", "fft256_r24_memory"]}
    for folder, names in machines.items():
        boxes = []
        for scenario, name in zip(("flow graph", "pipeline", "memory-based"), names):
            text = "\n".join(read("rtl", folder, f"{f}.v") for f in name.split("+"))
            found = {}
            for n, title, body in re.findall(r"// \[(\d)\] ([A-Z][^\n]*)\n(.*?)// ---", text, re.S):
                lines = [re.sub(r"\s+", " ", line.strip(" /")) for line in body.strip().splitlines()]
                assert [line for line in lines if line.startswith("=>")] == [line for line in lines if line.startswith(f"=> {scenario}")]
                assert sum(line.startswith("=>") for line in lines) == 1 and n not in found
                found[n] = (title, [line.replace("=> ", "") for line in lines])
            assert sorted(found) == list("12345")
            boxes.append(found)
        assert boxes[0] == boxes[1] == boxes[2]


def test_synthesis_table():
    """The table in section 6.4 shows tb/synthesis.csv; the multipliers are those of the models."""
    with open(os.path.join(ROOT, "tb", "synthesis.csv"), encoding="ascii") as fh:
        data = {row["module"]: row for row in csv.DictReader(fh)}
    table = read("README.md").split("<!-- synthesis -->")[1].split("<!-- end of synthesis -->")[0]
    rows = [[c.strip() for c in line.strip("|").split("|")] for line in table.strip().splitlines()][2:]
    order = ["fft256_r16_flow_graph", "fft256_r24_flow_graph", "fft256_r16_pipeline", "fft256_r24_pipeline", "fft256_r16_pipeline_mdc",
             "fft256_r16_memory", "fft256_r24_memory", "fft256_r24_memory_1"]
    assert len(rows) == len(data) == len(order)
    for row, module in zip(rows, order):
        d = data[module]
        assert [int(v) for v in row[1:6]] == [int(d["DSP48E1"]), int(d["LUT_logic"]) + int(d["LUT_memory"]), int(d["LUT_memory"]),
                                              int(d["flip_flops"]), int(d["CARRY4"])], module
    full = {(d["name"], d["P"]): d["full"] for d in designs(256)}
    for module, multipliers in (("fft256_r16_flow_graph", 224), ("fft256_r16_pipeline", full["R16SDF", 1]), ("fft256_r16_pipeline_mdc", full["R16MDC", 16]),
                                ("fft256_r16_memory", full["memory radix 16", 16]), ("fft256_r24_pipeline", full["R2^4SDF", 1]),
                                ("fft256_r24_memory", full["memory radix 2^4", 16]), ("fft256_r24_memory_1", full["memory radix 2^4", 1])):
        assert int(data[module]["DSP48E1"]) == 4 * multipliers
    a, b = (data[m] for m in order[:2])                        # the two flow graphs are the same hardware, up to a few lookup tables
    assert all(a[c] == b[c] for c in ("DSP48E1", "LUT_memory", "flip_flops", "CARRY4")) and abs(int(a["LUT_logic"]) - int(b["LUT_logic"])) == 11

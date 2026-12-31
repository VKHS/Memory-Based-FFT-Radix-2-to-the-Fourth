"""Which word does every signal of the radix-16 machines hold, clock by clock?

    make wave                  simulates and writes build/fft256.vcd
    python tb/waves.py         reads this file and writes

        tb/word-42.csv         the clocks at which every signal holds a word (Figure 29)
        tb/word-42.gtkw        the same signals for GTKWave, in the same order
        tb/words.txt           the name of every value, GTKWave shows it in place of the value

    gtkwave tb/word-42.gtkw    opens build/fft256.vcd with these names, word 42 in blue

A word is recognised by its value. The first two transforms of the testbench are noise, so all their values are different.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from models import fixed_point as fx

CLOCKS = 340                                       # clock t ends with the rising edge at 45 + 10 t ns
TABLE = ((0, 0), (42, 42), (248, 299))             # clocks of word-42.csv: word 42 moves here
PIPE, BANK = "r16_pipeline.", "r16_memory.memory[12].ram."

# machine: signal, its name in the waveform file (below tb_fft256), the signal that says when it counts
SIGNALS = {
    "flow graph": [(f"{n}[42]", f"flow_{n}42", None) for n in "xABCy"],
    "pipeline": [
        ("x", PIPE + "x", None), ("stage_1.work", PIPE + "stage_1.work", None), ("stage_1.y[2]", "pipe_y2", PIPE + "stage_1.work"),
        *[(name, PIPE + name, None) for name in (f"stage_1.gate[{j}].hold.belt.place[{i}]" for j in (2, 1) for i in range(16))],
        ("C", PIPE + "C", None),
        *[(name, PIPE + name, None) for name in (f"stage_2.gate[{j}].hold.belt.place[0]" for j in range(15, 10, -1))],
        ("stage_2.work", PIPE + "stage_2.work", None), ("stage_2.y[10]", "pipe_y10", PIPE + "stage_2.work"),
        *[(name, PIPE + name, None) for name in (f"stage_2.gate[{j}].hold.belt.place[0]" for j in range(10, 0, -1))],
        ("out", PIPE + "out", PIPE + "out_valid")],
    "memory-based": [
        ("first", "r16_memory.first", "r16_memory.in_ready"), ("run", "r16_memory.run", None), ("stage", "r16_memory.stage", None),
        ("x[2]", "memory_x2", "r16_memory.run"), ("C[2]", "memory_C2", "r16_memory.run"),
        *[(f"memory[12].ram.word[{i}]", f"{BANK}word[{i}]", None) for i in range(16)],
        ("x[10]", "memory_x10", "r16_memory.run"), ("C[10]", "memory_C10", "r16_memory.run"),
        ("out", "r16_memory.out", "r16_memory.out_valid")],
}


def read_vcd(path, clocks=CLOCKS):
    """{name below the testbench: its value just before the end of every clock, as a string of bits}"""
    names, now, out, scope = {}, {}, {}, []
    with open(path, encoding="ascii") as fh:
        for line in fh:
            word = line.split()
            if line.startswith("$scope"):
                scope.append(word[2])
            elif line.startswith("$upscope"):
                scope.pop()
            elif line.startswith("$var"):
                name = ".".join(scope[1:] + [word[4].lstrip("\\")])
                names.setdefault(word[3], []).append((name, int(word[2])))
            elif line.startswith("$enddefinitions"):
                break
        t = 0
        for line in fh:
            if line[0] == "#":
                while t < clocks and int(line[1:]) > 44000 + 10000 * t:      # in ps
                    for code, value in now.items():
                        for name, width in names.get(code, ()):
                            fill = value[0] if value[0] in "xz" else "0"
                            out.setdefault(name, ["x" * width] * clocks)[t] = value.rjust(width, fill)
                    t += 1
                if t == clocks:
                    return out
            elif line[0] in "01xz":
                now[line[1:].strip()] = line[0]
            elif line[0] == "b":
                value, code = line[1:].split()
                now[code] = value
    raise ValueError("the simulation is too short")


def words():
    """{value: (transform, word, line)}: x sample, A result of stage 1, C the same behind the twiddle factor, X result"""
    bits = lambda z: "".join(format(v & (1 << fx.WL) - 1, f"0{fx.WL}b") for v in z)
    out = {}
    for transform, x in enumerate(fx.samples()[:2]):
        A = fx.stage_1(x)
        C = fx.after_twiddle(A)
        for name, block in (("X", fx.stage_2(C)), ("C", C), ("A", A), ("x", x)):
            for line, z in enumerate(block):
                assert out.get(bits(z), (transform, "C", line)) == (transform, "C", line)      # A and C are equal without a factor
                out[bits(z)] = (transform, name, line)
    return out


def runs(vcd):
    """Rows of word-42.csv: machine, signal, first and last clock, transform, word, line. A bit has only a value."""
    known, rows = words(), []
    for machine, signals in SIGNALS.items():
        for signal, name, when in signals:
            held = [("", v, "") if len(v) == 1 else known.get(v) if not when or vcd[when][t] == "1" else None for t, v in enumerate(vcd[name])]
            start = 0
            for t in range(1, CLOCKS + 1):
                if t == CLOCKS or held[t] != held[start]:
                    if held[start] and any(start <= b and t > a for a, b in TABLE):
                        rows.append((machine, signal, start, t - 1, *held[start]))
                    start = t
    return rows


def table(vcd):
    """word-42.csv"""
    return [("machine", "signal", "first", "last", "transform", "word", "line")] + runs(vcd)


def viewer(vcd):
    """word-42.gtkw: a list of signals with their names in the Verilog files. GTKWave cuts a name at the last dot."""
    lines = ['[dumpfile] "build/fft256.vcd"', "[timestart] 2505000", "[size] 1700 1300", "[pos] 0 0", "*-16.500000 2540000", "[sst_expanded] 0", "[signals_width] 300"]
    for machine, signals in SIGNALS.items():
        lines += ["@200", "-", "-" + machine]
        for signal, name, _ in signals:
            width = len(vcd[name][0])
            name = "tb_fft256." + re.sub(r"\.(place|word)(\[\d+\])$", r".\\\1\2", name)
            alias = "+{" + signal.replace(".hold.belt", "").replace(".ram", "").replace(".", " ") + "} "
            lines += ["@28", alias + name] if width == 1 else ["@2022", "^1 tb/words.txt", f"{alias}{name}[{width - 1}:0]"]
    return lines


def names():
    """words.txt: value and name. The names are those of the lines in the flow graph."""
    out = []
    for value, (transform, word, line) in words().items():
        mark = "?DodgerBlue?" if (transform, line) == (0, 42) else ""
        out.append(f"{int(value, 2):013X} {mark}{'next ' * transform}{word.replace('X', 'y')}[{line}]")
    return out


if __name__ == "__main__":
    vcd = read_vcd(os.path.join(ROOT, "build", "fft256.vcd"))
    for name, lines in (("word-42.csv", [",".join(map(str, row)) for row in table(vcd)]), ("word-42.gtkw", viewer(vcd)), ("words.txt", names())):
        with open(os.path.join(ROOT, "tb", name), "w", encoding="ascii") as fh:
            fh.write("\n".join(lines) + "\n")
        print(f"tb/{name}: {len(lines)} lines")

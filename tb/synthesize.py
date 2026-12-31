"""Synthesize every machine of rtl/ for a Xilinx 7-series FPGA with Yosys and write tb/synthesis.csv.

    python tb/synthesize.py

16-bit samples, 25-bit words, PIPE = 0. The numbers of another synthesizer will differ; compare the machines with
each other. It takes about ten minutes and 8 GB of memory, most of it for the two flow graphs.
"""
import csv
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MACHINES = [                             # module, parameters
    ("fft256_r16_flow_graph", {}), ("fft256_r16_pipeline", {}), ("fft256_r16_pipeline_mdc", {}), ("fft256_r16_memory", {}),
    ("fft256_r24_flow_graph", {}), ("fft256_r24_pipeline", {}), ("fft256_r24_memory", {}), ("fft256_r24_memory_1", {}),
]
AS_MEMORY = {"SRL16E": 1, "SRLC32E": 1, "RAM32M": 4, "RAM64M": 4, "RAM32X1D": 2, "RAM64X1D": 2}      # LUTs per cell


def files():
    with open(os.path.join(ROOT, "tb", "files.f"), encoding="ascii") as fh:
        return [line.strip() for line in fh if line.startswith("rtl/")]


def synthesize(job):
    top, params = job
    chparam = "".join(f"chparam -set {k} {v} {top}; " for k, v in params.items())
    script = f"read_verilog {' '.join(files())}; {chparam}synth_xilinx -family xc7 -top {top} -flatten -noiopad; tee -o /dev/stdout stat"
    out = subprocess.run(["yosys", "-q", "-p", script], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    cells = {m[1]: int(m[2]) for m in re.finditer(r"^ +([A-Z]\w+) +(\d+)$", out, re.M)}
    known = {"DSP48E1", "CARRY4", "MUXF7", "MUXF8", "INV", "BUFG", *AS_MEMORY}
    assert all(c in known or re.fullmatch(r"LUT[1-6]|FD[RCSP]E(_1)?", c) for c in cells), cells
    return [top, cells.get("DSP48E1", 0), sum(n for c, n in cells.items() if re.fullmatch(r"LUT[1-6]", c)),
            sum(n * AS_MEMORY.get(c, 0) for c, n in cells.items()), sum(n for c, n in cells.items() if c.startswith("FD")),
            cells.get("CARRY4", 0)]


def main():
    version = subprocess.run(["yosys", "-V"], capture_output=True, text=True, check=True).stdout.split("(")[0].strip()
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        rows = list(pool.map(synthesize, MACHINES))
    with open(os.path.join(ROOT, "tb", "synthesis.csv"), "w", newline="", encoding="ascii") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["module", "DSP48E1", "LUT_logic", "LUT_memory", "flip_flops", "CARRY4", "tool"])
        w.writerows(r + [version] for r in rows)
    for r in rows:
        print(*r)


if __name__ == "__main__":
    main()

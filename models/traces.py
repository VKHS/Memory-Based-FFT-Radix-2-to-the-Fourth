"""Write the clock-by-clock tables of all N = 256 machines to traces/*.csv.

    python -m models.traces
"""
import csv
import os

import numpy as np

from .flowgraph import bitrev
from .memory_based import run_memory_fft
from .pipelines import run_r16mdc, run_r16sdf, run_r24sdf

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "traces")
N = 256
LEVELS = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII")


def write(name, header, rows):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print(name, len(rows), "clocks")


def blank(v):
    return "" if v is None else v


def main():
    x = np.ones(N)
    rows = []
    for r in run_r16sdf(x)[1]:
        t, a, b = r["clock"], r["out"][0], r["out"][1]
        rows.append([t, f"{t % N:02X}", f"x[{t}]" if r["in"] else "", r["mode"][0] if t < N else "",
                     f"A[{a[2] // 16},{a[2] % 16}]" if a else "", blank(r["exp"][0]),
                     r["mode"][1] if b or (a and r["mode"][1] == "fill") else "", f"X[{r['X'][1]}]" if "X" in r else ""])
    write("pipeline_r16sdf.csv", ["clock", "clock_mod_256_hexadecimal", "input", "stage_1", "leaves_stage_1_A[k0,n0]", "twiddle_exponent",
                                  "stage_2", "output"], rows)

    rows = []
    for r in run_r16mdc(x)[1]:
        lanes = lambda q: [f"A[{w[2] // 16},{w[2] % 16}]" if w else "" for w in q]
        rows.append([r["clock"], *[f"x[{w[2]}]" if w else "" for w in r["in"]], *lanes(r["comm"][0][0]), *lanes(r["comm"][0][3]),
                     *([f"X[{k}]" for _, k in r["X"]] if "X" in r else [""] * 16)])
    head = [f"{s}_{m}" for s in ("input_lane", "after_twiddle_lane", "into_butterfly_2_lane", "output_lane") for m in range(16)]
    write("pipeline_r16mdc.csv", ["clock", *head], rows)

    rows = []
    for r in run_r24sdf(x)[1]:
        t = r["clock"]
        cells = []
        for s in range(8):
            w = r["out"][s]
            cells += [r["mode"][s] if r["mode"][s] != "idle" else "", w[2] if w else ""] + ([blank(r["exp"][s])] if s < 7 else [])
        rows.append([t, f"{t % N:08b}", f"x[{t}]" if r["in"] else "", *cells, f"X[{r['X'][1]}]" if "X" in r else ""])
    head = []
    for s, nm in enumerate(LEVELS):
        head += [f"level_{nm}", f"leaves_{nm}_line"] + ([f"exponent_after_{nm}"] if s < 7 else [])
    write("pipeline_r2-4sdf.csv", ["clock", "clock_mod_256_binary", "input", *head, "output"], rows)

    for name, P, element in (("memory_radix-16.csv", 16, "radix16"), ("memory_radix-2-4_16_words.csv", 16, "radix2^4"),
                             ("memory_radix-2-4_8_words.csv", 8, "radix2^4"), ("memory_radix-2-4_4_words.csv", 4, "radix2^4"),
                             ("memory_radix-2-4_2_words.csv", 2, "radix2^4"), ("memory_radix-2-4_1_word.csv", 1, "radix2^4")):
        rows = []
        for r in run_memory_fft(x, P, element)[1]:
            rd, wr = r["read"], r["write"]
            row = [r["clock"], rd["pass"] + 1 if rd else "", rd["group"] if rd else ""]
            for lane in range(P):
                row += [rd["slots"][lane], rd["addr"][lane], rd["bank"][lane]] if rd else [""] * 3
            for lane in range(P):
                if wr:
                    m = wr["slots"][lane]
                    row += [wr["addr"][lane], wr["bank"][lane], m if element == "radix16" else bitrev(m, 4), wr["exp"][lane]]
                else:
                    row += [""] * 4
            rows.append(row)
        head = ["clock", "read_stage", "read_group"]
        head += [f"read_{q}_lane_{i}" for i in range(P) for q in ("slot", "address", "bank")]
        head += [f"write_{q}_lane_{i}" for i in range(P) for q in ("address", "bank", "digit_k", "twiddle_exponent")]
        write(name, head, rows)


if __name__ == "__main__":
    main()

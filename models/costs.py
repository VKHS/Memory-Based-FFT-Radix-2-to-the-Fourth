"""Hardware and clocks of every architecture, taken from the simulated machines."""
import numpy as np

from .flowgraph import digits_of
from .memory_based import run_memory_fft
from .pipelines import run_r16mdc, run_r16sdf, run_r24mdc, run_r24sdf


def designs(N):
    """One dictionary per design for an N-point transform, N a power of 16."""
    nu = digits_of(N)
    x = np.ones(2 * N)
    one = x[:N]
    r16, r2 = run_r16sdf(x, N)[2], run_r24sdf(x, N)[2]
    mdc = run_r16mdc(one)[2]
    out = [
        dict(name="R16SDF", kind="pipeline", radix="16", P=1, adders=64 * nu, fixed=8 * nu, full=nu - 1,
             words=r16["words"], clocks=N, busy=sum(r16["busy"]) / (nu * r16["clocks"])),
        dict(name="R16MDC", kind="pipeline", radix="16", P=16, adders=64 * nu, fixed=8 * nu, full=15 * (nu - 1),
             words=mdc["words"], clocks=N // 16, busy=1.0),
        dict(name="R2^4SDF", kind="pipeline", radix="2^4", P=1, adders=2 * len(r2["lengths"]), fixed=nu, full=nu - 1,
             words=r2["words"], clocks=N, busy=sum(r2["busy"]) / (len(r2["lengths"]) * r2["clocks"])),
    ]
    for P in (2, 4, 8):
        m = run_r24mdc(one, P)[1]
        out.append(dict(name="R2^4MDC", kind="pipeline", radix="2^4", P=P, adders=m["adders"], fixed=m["rotators"],
                        full=m["multipliers"], words=m["words"], clocks=m["clocks"], busy=1.0))
    i16 = run_memory_fft(one, 16, "radix16")[2]
    out.append(dict(name="memory radix 16", kind="memory", radix="16", P=16, adders=64, fixed=8, full=i16["multipliers"],
                    words=N, clocks=i16["clocks"], busy=1.0))
    for P in (16, 8, 4, 2, 1):
        i = run_memory_fft(one, P)[2]
        used = 2 * sum(i["busy"]) / (i["adders"] * nu * N / P)
        out.append(dict(name="memory radix 2^4", kind="memory", radix="2^4", P=P, adders=i["adders"], fixed=i["rotators"],
                        full=i["multipliers"], words=N + i["words"], clocks=i["clocks"], busy=used))
    return out


if __name__ == "__main__":
    for size in (256, 4096):
        print(f"\nN = {size}")
        for d in designs(size):
            print("{name:18s} P={P:2d}  adders {adders:3d}  W16 {fixed:2d}  full {full:2d}  words {words:5d}  "
                  "clocks {clocks:6d}  adders busy {busy:7.2%}".format(**d))

"""What changes in the Verilog code when radix 16 becomes radix 2^4: the lines that go and the lines that come."""
from models.flowgraph import bitrev, rotation_map

from .fig_code import COLS, CW, FILES, LEAD, badge, code_line, heads
from .film import Soft
from .parts import SMALL, W, comb, new, times
from .theme import mix

FILES.update({"flow24": "radix2_4/fft256_r24_flow_graph.v", "pipe24": "radix2_4/fft256_r24_pipeline.v", "stage24": "radix2_4/r24_stage.v",
              "memory24": "radix2_4/fft256_r24_memory.v"})

# part: (title, three cells), a cell: (in words, radix-16 file, lines that go, radix-2^4 file, lines that come); None: nothing changes
CHANGES = {
    3: ("The butterfly opens", (
        ("four levels in place of one block",
         "flow", ["«butterfly16» #(.WL(WL)) stage_1 ("],
         "flow24", [f"«level16» #(.WL(WL), «.D({d})») level_{i} (" for i, d in enumerate((8, 4, 2, 1), start=1)]),
        ("each level works when its bit is 1",
         "stage", ["wire work = «(digit == 4'hF)»;"],
         "stage24", ["... .work(«digit[3]»), .in(in), ...", "... .work(«digit[2]»), .in(u_turned), ...", "... .work(«digit[1]»), .in(v_turned), ...",
                     "... .work(«digit[0]»), .in(w_turned), ..."]),
        ("four levels in place of one block",
         "memory", ["«butterfly16» #(.WL(WL)) the_only_one ("],
         "memory24", [f"«level16» #(.WL(WL), «.D({d})») level_{i} (" for i, d in enumerate((8, 4, 2, 1), start=1)]))),
    1: ("Where an interim result waits", (
        None,
        ("240 registers as before, in four delays",
         "stage", ["for (j = 1; «j <= 15»; j = j + 1) ...", "    delay #(.W(CW), «.D(D)», ... hold ("],
         "stage24", [f"r2_level #(.WL(WL), «.D({d})», ... level_{i} (" for i, d in enumerate(("8*D", "4*D", "2*D", "D"), start=1)]),
        None)),
    4: ("Where the twiddle factor comes from", (
        ("the bits of the line number change places",
         "flow", ["localparam integer K0 = «a / 16»;"],
         "flow24", ["localparam integer K0 = «8*((a>>4)&1)»", "    «+ 4*((a>>5)&1) + 2*((a>>6)&1)»", "    «+ ((a>>7)&1)»;"]),
        ("the bits of the line number change places",
         "pipe", ["wire [3:0] k0 = «a[7:4]»;"], "pipe24", ["wire [3:0] k0 = «{a[4], a[5], a[6], a[7]}»;"]),
        ("the bits of the leg number change places",
         "memory", ["wire [3:0] k0 = «m[3:0]»;"], "memory24", ["wire [3:0] k0 = «{m[0], m[1], m[2], m[3]}»;"]))),
}
GONE, COME = "#c2415a", "#1f8a5b"


def flow(c, T, S, x, y):
    pitch = 0.6375
    for a in range(0, 256, 4):
        c.line(x + 4, y + a * pitch, x + CW - 8, y + a * pitch, S.track, 0.5)
    for b in range(16):
        c.rect(x + 190, y + 16 * b * pitch, 34, 15.2 * pitch, mix(S.full[bitrev(b, 4)], "#ffffff", 0.25))
    step = {128: 0.4, 64: 0.4, 32: 0.5, 16: 0.7, 8: 1.4, 4: 1.6, 2: 2.4, 1: 0}
    for d, xs in ((128, x + 10), (64, x + 66), (32, x + 96), (16, x + 116), (8, x + 230), (4, x + 245), (2, x + 254), (1, x + 262)):
        for a in range(256):
            if not a & d and (d < 32 or a % 4 == 0):
                xx = xs + (a % d) * step[d]
                c.line(xx, y + a * pitch, xx, y + (a + d) * pitch, S.busy, 0.7 if d > 8 else 0.9)
    maps = rotation_map(256, 4)
    for a in range(256):
        e = int(maps[3][a])
        if e:
            c.rect(x + 146, y + (a - 0.45) * pitch, 15, 0.9 * pitch, T.gen if e % 16 else T.fix)
    c.rect(x + 180, y, 4, 255 * pitch, T.edge, None, 0, 1)
    for n, xx, yy in ((3, x + 68, y - 13), (4, x + 153, y - 13), (1, x + 207, y + 84)):
        badge(c, S, xx, yy, n)


def pipe(c, T, S, x, y):
    ym, h = y + 62, 24
    c.line(x + 2, ym, x + CW - 8, ym, T.edge, 1.2)
    xx, gate = x + 10, None
    for i, (n, kind) in enumerate(((128, "mj"), (64, "fixed"), (32, "mj"), (16, "general"), (8, "mj"), (4, "fixed"), (2, "mj"), (1, None))):
        q = 0.62 if n > 8 else 1.9
        start = xx
        for a in range(0, n, 2 if n > 16 else 1):
            c.rect(xx + a * q, ym - h / 2, q * (1.6 if n > 16 else 0.8), h, S.full[(a // 2 * 3 + i) % 16] if n > 8 else S.full[4])
        xx += n * q
        mid, half = (start + xx) / 2, max((xx - start) / 2, 3.4)
        for s in (-1, 1):
            c.line(mid + s * (half - 1.2), ym + h / 2 + 2, mid + s * (half - 1.2), ym + 34, S.busy, 1.1)
        c.rect(mid - half, ym + 34, 2 * half, 26, S.busy, None, 0, 6 if half > 8 else 2.4)
        if n > 16:
            c.ctext(mid, ym + 47, ("I", "II", "III")[i], SMALL, "#ffffff", 600)
            c.ctext(mid, ym - 21, str(n), SMALL, T.ink2)
        if kind:
            r = 6.4 if kind == "general" else 4 if n > 8 else 3
            times(c, T, xx + r + 2, ym, kind, r)
            if kind == "general":
                gate = xx + r + 2
                c.rect(xx + 2 * r + 7, ym - 10, 4.5, 20, T.card, T.edge, 1.3, 1)
                xx += 12
            xx += 2 * r + 4
    badge(c, S, x + 10 + 64 * 0.62, ym - 39, 1)
    badge(c, S, x + 10 + 30 * 0.62, ym + 47, 3)
    badge(c, S, gate, ym - 22, 4)
    c.ctext(x + 100, y + 144, "one word per clock", SMALL, T.ink2)


def memory(c, T, S, x, y):
    q, x0, y0 = 6.7, x + 6, y + 14
    for j in range(16):
        for r in range(16):
            c.rect(x0 + r * q + 0.35, y0 + j * q + 0.35, q - 0.7, q - 0.7, S.full[bitrev(r, 4)], None, 0, 1)
    x1 = x0 + 16 * q
    ys = [y0 + (j + 0.5) * q for j in range(16)]
    for xa, xb, by in ((x1 + 10, x1 + 34, 10), (x1 + 130, x1 + 150, -10)):
        c.rect(xa, y0 - 3, xb - xa, 16 * q + 6, T.card, S.track, 1.2, 5)
        for m in range(16):
            a, b = ys[(m + by) % 16], ys[m]
            c.path(f"M{xa} {a:.1f}C{xa + 12} {a:.1f} {xb - 12} {b:.1f} {xb} {b:.1f}", None, T.edge, 0.8)
    for yy in ys:
        for a, b in ((x1, x1 + 10), (x1 + 34, x1 + 130), (x1 + 150, x1 + 158)):
            c.line(a, yy, b, yy, S.track, 0.8)
    c.rect(x1 + 42, y0 - 3, 58, 16 * q + 6, S.unit, S.busy, 1.6, 7)
    for d, off, step in ((8, 6, 2.6), (4, 29, 2.8), (2, 42, 3.4), (1, 51.5, 0)):
        for m in range(16):
            if not m & d:
                comb(c, x1 + 42 + off + (m % d) * step, [ys[m], ys[m + d]], S.busy, 1.1, 1.4)
    for yy in ys[1:]:
        times(c, T, x1 + 109, yy, "general", 2.9)
    c.rect(x1 + 119, ys[0] - 2.5, 4, ys[-1] - ys[0] + 5, T.card, T.edge, 1.1, 1)
    yb = y0 + 16 * q + 18
    c.wire([(x1 + 158, ys[0]), (x1 + 158, yb), (x0, yb), (x0, y0 + 16 * q + 3)], T.ink2, 1.6, r=6, head=T.ink2, size=7)
    for n, bx, by in ((1, x0 + 8 * q, y0 + 8 * q), (3, x1 + 71, y0 - 13), (4, x1 + 109, y0 - 13)):
        badge(c, S, bx, by, n)
    c.ctext((x0 + x1 + 158) / 2, yb + 13, "sixteen words per clock", SMALL, T.ink2)


def draw(T):
    S = Soft(T)
    top, row = 272, [0]
    for n in CHANGES:
        row.append(row[-1] + 62 + LEAD * max(len(cell[2]) + len(cell[4]) for cell in CHANGES[n][1] if cell))
    c = new(T, round(top + row[-1] + 2), "From radix 16 to radix 2^4 in the Verilog code",
            "Three small drawings of the radix-2^4 machines, flow graph, pipeline and memory-based processor, and below them the Verilog lines "
            "that go and the lines that come when the radix-16 butterfly is opened: the butterfly, the delays of the pipeline, and the order of "
            "the twiddle factors. All other lines stay.")
    heads(c, T, ("flow24", "pipe24", "memory24"))
    flow(c, T, S, COLS[0], 88)
    pipe(c, T, S, COLS[1], 88)
    memory(c, T, S, COLS[2], 88)
    for n, y in zip(CHANGES, row):
        title, parts = CHANGES[n]
        y += top
        c.line(28, y - 12, W - 28, y - 12, T.hair, 1)
        badge(c, S, 38, y + 6, n)
        c.text(56, y + 10.5, title, 14, T.ink, weight=600)
        for x, cell in zip(COLS, parts):
            if cell is None:
                c.text(x, y + 30, "nothing changes", 12.5, T.ink2)
                continue
            words, _, old, _, new_lines = cell
            c.text(x, y + 30, words, 12.5, T.ink2)
            yy = y + 47
            for sign, lines, color in (("−", old, GONE), ("+", new_lines, COME)):
                c.rect(x - 3, yy - 10.6, CW + 4, LEAD * len(lines), mix(color, "#ffffff", 0.92), None, 0, 4)
                for line in lines:
                    c.code(x + 1, yy, sign, 10.4, color, True)
                    code_line(c, T, x + 11, yy, line, mix(color, "#ffffff", 0.78))
                    yy += LEAD
                yy += 2
    return c

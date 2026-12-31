"""The five crucial parts of the Verilog code in the three radix-16 machines: where they are in the hardware and how they read."""
import re

from models.flowgraph import classify, radix16_twiddles

from .film import Soft
from .parts import H1, SMALL, W, new, times
from .theme import mix

COLS, CW = (28, 338, 648), 284
SIZE, LEAD = 10.4, 14.2
FILES = {"flow": "radix16/fft256_r16_flow_graph.v", "pipe": "radix16/fft256_r16_pipeline.v", "stage": "radix16/r16_stage.v",
         "memory": "radix16/fft256_r16_memory.v", "delay": "parts/delay.v", "bank": "parts/bank.v"}

# part: (title, three cells), a cell: (file, in words, code). «...» marks what decides. "..." stands for code that is left out.
PARTS = {
    1: ("Where an interim result waits", (
        ("flow", "on a wire", ["wire [CW-1:0] «C [0:255]»;"]),
        ("delay", "in a belt: every word moves", ["place[0] <= in;", "for (i = 1; i < D; i = i + 1)", "    «place[i] <= place[i-1]»;"]),
        ("bank", "at an address: the word rests", ["assign q = word[ra];", "always @(posedge clk)", "    if (we) «word[wa] <= d»;"]))),
    2: ("How the sixteen words of a butterfly meet", (
        ("flow", "by the wiring: 16 lines apart", ["for (m = 0; m < 16; m = m + 1) ...", "    assign x1[m*CW +: CW] = «x[16*m + b]»;", "    assign x2[m*CW +: CW] = «C[16*b + m]»;"]),
        ("stage", "by waiting: fifteen old words and a new one", ["assign x = {«in», «old[15]», «old[14]», ...", "    ... «old[2]», «old[1]»};"]),
        ("memory", "by addresses: one word from each bank", ["wire [3:0] leg = «j[3:0] - b»;", "wire [3:0] row = !run ? n[7:4] :", "                 «stage ? b : leg»;"]))),
    3: ("How many butterflies there are", (
        ("flow", "32, all in the same clock", ["«for (b = 0; b < 16; b = b + 1)» ...", "    butterfly16 #(.WL(WL)) «stage_1» ( ...", "    butterfly16 #(.WL(WL)) «stage_2» ( ..."]),
        ("stage", "2, each works in one of sixteen clocks", ["wire work = «(digit == 4'hF)»;", "assign out = work ? y[0 +: CW] : old[1];"]),
        ("memory", "1, it works in every clock", ["butterfly16 #(.WL(WL)) «the_only_one» (", "    .x(x), .y(A));"]))),
    4: ("Where the twiddle factor comes from", (
        ("flow", "224 multipliers, constant exponents", ["localparam integer K0 = «a / 16»;", "localparam integer N0 = «a % 16»;", "localparam integer E  = K0 * N0;"]),
        ("pipe", "1 multiplier, the clock gives the exponent", ["wire [7:0] a  = «t - 8'd240»;", "wire [3:0] k0 = a[7:4];", "wire [3:0] n0 = a[3:0];", "wire [7:0] e  = k0 * n0;"]),
        ("memory", "15 multipliers, the butterfly number gives it", ["wire [3:0] k0 = m[3:0];", "wire [7:0] e  = «stage ? 8'd0 : b * k0»;"]))),
    5: ("What one more register changes", (
        ("flow", "nothing else", ["delay #(.W(CW), .D(«PIPE»)) pipe ( ...", "    .in(B[a]), .out(C[a]));"]),
        ("pipe", "the clock of stage 2 runs behind", ["wire [7:0] t2 = «t - LATE»;", "... .digit(t2[3:0]), .in(C), ..."]),
        ("memory", "stage 2 starts later", ["localparam [4:0] LAST = «5'd15 + PIPE[4:0]»;", "... else if («c != LAST») begin", "    c <= c + 5'd1;"]))),
}
WORDS = re.compile(r"\b(wire|reg|assign|always|posedge|for|if|else|begin|end|localparam|integer|generate)\b|(\.\.\.)")


def badge(c, S, x, y, n, r=9.5):
    c.circle(x, y, r + 1.6, "#ffffff")
    c.circle(x, y, r, S.busy)
    c.ctext(x, y, str(n), 12 if r > 9 else 10, "#ffffff", 600)


def code_line(c, T, x, y, line, tint=None):
    """One line of code; the part between « and » gets a tint."""
    pos, ch = x, 0.6 * SIZE
    for i, piece in enumerate(re.split("[«»]", line)):
        if i % 2:
            c.rect(pos - 2, y - 9.6, len(piece) * ch + 4, 13.2, tint or mix(T.gen, "#ffffff", 0.86), None, 0, 3)
        at = 0
        for m in WORDS.finditer(piece):
            c.code(pos + at * ch, y, piece[at:m.start()], SIZE, T.ink)
            c.code(pos + m.start() * ch, y, m[0], SIZE, "#3f5fa8" if m[1] else T.ink3, bool(m[1]))
            at = m.end()
        c.code(pos + at * ch, y, piece[at:], SIZE, T.ink)
        pos += len(piece) * ch


# ---------------------------------------------------------------- the three machines in small

def flow(c, T, S, x, y):
    pitch, e = 0.6375, radix16_twiddles(256)[0]
    for a in range(0, 256, 4):
        c.line(x + 4, y + a * pitch, x + CW - 8, y + a * pitch, S.track, 0.5)
    for b in range(16):
        c.rect(x + 178, y + 16 * b * pitch, 68, 15.2 * pitch, mix(S.full[b], "#ffffff", 0.25))
        for xs, lines in ((x + 24 + 5.4 * b, [b + 16 * m for m in range(16)]), (x + 246, [16 * b + m for m in range(16)])):
            c.line(xs, y + lines[0] * pitch, xs, y + lines[-1] * pitch, S.busy, 1.2 if xs < x + 200 else 2.6)
            if xs < x + 200:
                for a in lines:
                    c.circle(xs, y + a * pitch, 1.2, S.busy)
    for a in range(256):
        kind = classify(int(e[a]), 256)
        if kind != "one":
            c.rect(x + 128, y + (a - 0.45) * pitch, 15, 0.9 * pitch, T.gen if kind == "general" else T.fix)
    c.rect(x + 171, y, 4, 255 * pitch, T.edge, None, 0, 1)
    for n, xx, yy in ((2, x + 12, y + 14), (3, x + 106, y + 128), (4, x + 135, y - 13), (5, x + 173, y - 13), (1, x + 210, y + 84)):
        badge(c, S, xx, yy, n)


def cells(c, S, x, y, n, w, h, fill):
    for i in range(n):
        c.rect(x + i * w + 0.4, y, w - 0.8, h, fill, None, 0, 1)


def pipe(c, T, S, x, y):
    ym, w, h = y + 62, 0.69, 24
    c.line(x + 2, ym, x + CW - 8, ym, T.edge, 1.2)
    start = xx = x + 14
    for j in range(15):
        c.rect(xx, ym - h / 2, 16 * w, h, S.full[15 - j], None, 0, 1)
        for i in range(1, 16, 2):
            c.rect(xx + i * w, ym - h / 2, w * 0.6, h, mix(S.full[15 - j], "#ffffff", 0.5))
        xx += 16 * w + 1
    end = xx - 1
    times(c, T, end + 13, ym, "general", 7.5)
    c.rect(end + 25, ym - 10, 5, 20, T.card, T.edge, 1.3, 1)
    s2 = end + 39
    cells(c, S, s2, ym - h / 2, 15, 2.3, h, S.full[2])
    e2 = s2 + 15 * 2.3
    for a, b, text in ((start, end, "butterfly 1"), (s2, e2, "2")):
        for j in range(16):
            xj = a + (b - a) * j / 15
            c.line(xj, ym + h / 2 + 2, xj, ym + 34, S.busy, 0.9)
        c.rect(a - 4, ym + 34, b - a + 8, 26, S.busy, None, 0, 6)
        c.ctext((a + b) / 2, ym + 47, text, SMALL, "#ffffff", 600)
    for n, bx, by in ((1, (start + end) / 2, ym - 27), (2, start + 38, ym + 24), (3, start + 28, ym + 47), (4, end + 13, ym - 22), (5, end + 27.5, ym + 25)):
        badge(c, S, bx, by, n)
    c.ctext((start + end) / 2, y + 144, "one word per clock", SMALL, T.ink2)


def memory(c, T, S, x, y):
    q, x0, y0 = 6.7, x + 6, y + 14
    for j in range(16):
        for r in range(16):
            c.rect(x0 + r * q + 0.35, y0 + j * q + 0.35, q - 0.7, q - 0.7, S.full[r], None, 0, 1)
    x1 = x0 + 16 * q
    ys = [y0 + (j + 0.5) * q for j in range(16)]
    for xa, xb, by in ((x1 + 10, x1 + 34, 10), (x1 + 122, x1 + 146, -10)):
        c.rect(xa, y0 - 3, xb - xa, 16 * q + 6, T.card, S.track, 1.2, 5)
        for m in range(16):
            a, b = ys[(m + by) % 16], ys[m]
            c.path(f"M{xa} {a:.1f}C{xa + 14} {a:.1f} {xb - 14} {b:.1f} {xb} {b:.1f}", None, T.edge, 0.8)
    for yy in ys:
        for a, b in ((x1, x1 + 10), (x1 + 34, x1 + 46), (x1 + 88, x1 + 122), (x1 + 146, x1 + 156)):
            c.line(a, yy, b, yy, S.track, 0.8)
    c.rect(x1 + 46, y0 - 3, 42, 16 * q + 6, S.busy, None, 0, 7)
    c.text(x1 + 71, y0 + 7 * q, "butterfly", SMALL, "#ffffff", "middle", 600, rotate=-90)
    for yy in ys[1:]:
        times(c, T, x1 + 99, yy, "general", 2.9)
    c.rect(x1 + 110, ys[0] - 2.5, 4, ys[-1] - ys[0] + 5, T.card, T.edge, 1.1, 1)
    yb = y0 + 16 * q + 18
    c.wire([(x1 + 156, ys[0]), (x1 + 156, yb), (x0 - 0, yb), (x0, y0 + 16 * q + 3)], T.ink2, 1.6, r=6, head=T.ink2, size=7)
    for n, bx, by in ((1, x0 + 8 * q, y0 + 8 * q), (2, x1 + 22, y0 - 13), (3, x1 + 56, y0 + 13.4 * q), (4, x1 + 99, y0 - 13), (5, x1 + 121, y0 - 13)):
        badge(c, S, bx, by, n)
    c.ctext((x0 + x1 + 156) / 2, yb + 13, "sixteen words per clock", SMALL, T.ink2)


def heads(c, T, files):
    for x, name, f in zip(COLS, ("Flow graph", "Pipeline", "Memory-based"), files):
        c.text(x, 34, name, H1, T.ink, weight=600)
        c.code(x, 52, FILES[f].split("/")[1], SIZE, T.ink2)


def draw(T):
    S = Soft(T)
    top, row = 272, [0]
    for n in PARTS:
        row.append(row[-1] + 58 + LEAD * max(len(code) for _, _, code in PARTS[n][1]))
    c = new(T, round(top + row[-1] + 4), "The crucial parts of the Verilog code",
            "Three small drawings of the radix-16 machines, flow graph, pipeline and memory-based processor, with the numbers 1 to 5 at five places, "
            "and below them the Verilog lines for each number: where an interim result waits, how the sixteen words meet, how many butterflies "
            "there are, where the twiddle factor comes from and what one more register changes.")
    heads(c, T, ("flow", "pipe", "memory"))
    flow(c, T, S, COLS[0], 88)
    pipe(c, T, S, COLS[1], 88)
    memory(c, T, S, COLS[2], 88)
    for n, y in zip(PARTS, row):
        title, parts = PARTS[n]
        y += top
        c.line(28, y - 12, W - 28, y - 12, T.hair, 1)
        badge(c, S, 38, y + 6, n)
        c.text(56, y + 10.5, title, 14, T.ink, weight=600)
        for x, (_, words, code) in zip(COLS, parts):
            c.text(x, y + 30, words, 12.5, T.ink2)
            for i, line in enumerate(code):
                code_line(c, T, x, y + 47 + i * LEAD, line)
    return c

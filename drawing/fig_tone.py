"""One tone through both flow graphs: four bits at once, or one bit at a time."""
import numpy as np

from models.flowgraph import run_radix2k, run_radix16

from .parts import H1, SMALL, TXT, W, new
from .theme import mix

TONE = 27


def draw(T):
    x = np.exp(2j * np.pi * TONE * np.arange(256) / 256)
    s16 = run_radix16(x, snapshots=True)[1]
    s2 = run_radix2k(x, 4, snapshots=True)[1]
    c = new(T, 416, "One tone through radix 16 and radix 2^4",
            "Magnitudes of the 256 memory words for a tone at k = 27. Radix 16 goes from 256 to 16 to 1 word; radix 2^4 "
            "goes from 256 to 128, 64, 32, 16, 8, 4, 2 and 1 word.")
    cell = 5.2
    xs = [26 + 102.8 * i for i in range(9)]
    ramp = [T.tint[8]] + [mix(T.tint[8], T.data[8], i / 4) for i in (1, 2, 3, 4)] + [mix(T.data[8], T.bf, i / 4) for i in (1, 2, 3, 4)]

    def table(x0, y0, shot, step):
        mag = np.abs(shot).round(6)
        n = 0
        c.rect(x0 - 1, y0 - 1, 16 * cell + 2, 16 * cell + 2, T.panel, None, 0, 3)
        for a in range(256):
            if mag[a] > 0.5:
                n += 1
                big = 0.9 if step > 6 else 0
                c.rect(x0 + (a % 16) * cell + 0.3 - big, y0 + (a // 16) * cell + 0.3 - big, cell - 0.6 + 2 * big, cell - 0.6 + 2 * big, ramp[step], None, 0, 1)
        assert n == 256 >> step and abs(mag.max() - 2 ** step) < 1e-6
        return n
    c.text(24, 34, "Radix 16 finds four bits of $k$ in one stage", H1, T.ink, weight=600)
    c.text(24, 218, "Radix 2⁴ finds one bit of $k$ in every level", H1, T.ink, weight=600)
    c.text(W - 24, 34, "tone at $k=27=(1\\text{B})_{16}=(0001\\,1011)_2$", TXT, T.ink2, "end")
    y16, y2 = 54, 238
    h = 16 * cell
    for i, st in enumerate((0, 4, 8)):
        n = table(xs[st], y16, s16[i], st)
        c.ctext(xs[st] + h / 2, y16 + h + 15, "1 word" if n == 1 else f"{n} words", TXT, T.ink, 600)
        c.ctext(xs[st] + h / 2, y16 + h + 32, ["nothing known", "low digit of $k$ is 11", "$k=11+16\\cdot 1$"][i], SMALL, T.ink2)
        if i < 2:
            xa, xb = xs[st] + h + 12, xs[st + 4] - 12
            ym = y16 + h / 2
            c.wire([(xa, ym), (xb, ym)], T.ink, 1.8, head=T.ink, size=8)
            c.rect((xa + xb) / 2 - 82, ym - 15, 164, 30, T.bf, None, 0, 7)
            c.ctext((xa + xb) / 2, ym, f"stage {i + 1}: 16-point DFTs", TXT, T.on_bf, 600)
    for st in range(9):
        n = table(xs[st], y2, s2[st], st)
        c.ctext(xs[st] + h / 2, y2 + h + 15, "1 word" if n == 1 else f"{n} words", TXT, T.ink, 600)
        c.ctext(xs[st] + h / 2, y2 + h + 32, f"bit {st - 1} is {TONE >> st - 1 & 1}" if st else "nothing known", SMALL, T.ink2)
        if st < 8:
            xa = xs[st] + h + 2
            c.wire([(xa, y2 + h / 2), (xa + 16, y2 + h / 2)], T.ink, 1.6, head=T.ink, size=5.5)
            c.ctext(xa + 8, y2 + h / 2 - 12, ("I", "II", "III", "IV")[st % 4], SMALL, T.ink, 600)
    c.text(24, y2 + h + 62, "Rows are $a_1$, columns are $a_0$. The last word sits at address B1 in radix 16 (hexadecimal digits of 27 = 1B reversed) and at", TXT, T.ink2)
    c.text(24, y2 + h + 80, "address D8 in radix 2⁴ (bits of 27 reversed).", TXT, T.ink2)
    assert abs(s16[2][0xB1]) > 255 and abs(s2[8][0xD8]) > 255
    return c

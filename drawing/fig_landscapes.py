"""The memory of the radix-2^4 processor after every second clock: seventeen small landscapes."""
from models.values import memory_path, signal

from .film import Soft
from .film_land import DONE, N, cell, digit
from .iso import Scene
from .parts import TXT, W, heading, new
from .svgkit import num, text_width
from .theme import mix

U, UNIT = 5.45, 5.1                      # half a place, height of the size 1


def draw(T):
    path = memory_path(signal())
    c = new(T, 852, "The memory after every second clock",
            "Seventeen small landscapes of the 256 words in sixteen banks. At first 256 low hills. During stage 1 two rows grow and the others become "
            "flat. During stage 2 each row is gathered into one word. After clock 31 two towers are left, X[70] and X[27].")
    S, shades = Soft(T), {}
    states, done = [(signal(), {})], {a: 0 for a in range(N)}
    for row in path:
        for a in row["addr"]:
            done[a] += 1
        states.append((row["memory"], dict(done)))
    c.used = {}
    heading(c, T, 28, 42, "a", "Loaded: 256 samples of two tones")
    board(c, T, S, 176, 112, states[0], (), 1.55, shades)
    lines = ["Every pillar is one word at its place in the memory: sixteen banks with sixteen rows.",
             "Its height is the size of the number. A dark rim marks the 32 words of the last two clocks.",
             "Pale words are samples. Words in full colour are interim results, one colour for each $k_0$.",
             "Grey words are results.",
             "",
             "*The energy, the sum of all squared heights, is the same in all seventeen pictures.*",
             "The transform does not change it. It gathers it: first in two rows, then in two words."]
    for i, text in enumerate(lines):
        if text:
            c.text(356, 96 + 21 * i, text, TXT, T.ink2 if text[0] != "*" else T.ink)
    for stage, (letter, title, sub) in enumerate((("b", "Stage 1", "In every clock sixteen words on a diagonal are replaced, one in each bank. The two tones gather in two rows."),
                                                  ("c", "Stage 2", "In every clock one row is replaced. Each tone is gathered into one word."))):
        top = (296, 562)[stage]
        c.line(28, top - 26, W - 28, top - 26, T.hair, 1)
        heading(c, T, 28, top, letter, title, sub)
        for i in (0, 2, 4, 6, 1, 3, 5, 7):       # the front row last
            t, front = 16 * stage + 2 * i + 1, i % 2
            x, y = 28 + 90 + i * 100.5, top + (60, 90)[stage] + (68, 82)[stage] * front
            c.ctext(x - 64, y + (84 if front else 4), str(t), 15, T.ink, 600)
            s = board(c, T, S, x, y, states[t + 1], path[t - 1]["addr"] + path[t]["addr"], 1.0, shades)
            if t == 15:
                for row, name in ((6, "$k_0=6$"), (13, "$k_0=11$")):     # above the last word of each row
                    a = next(q for q in range(N) if cell(q) == (row + 0.5, 0.5))
                    X, Y = s.at(*cell(a), s.height(states[t + 1][0][a]))
                    c.text(X - 26, Y - 9, name, 12, T.ink) if row == 6 else c.text(X + 7, Y + 1, name, 12, T.ink)
            if t == 31:
                for a, name in ((0x62, "$X[70]$"), (0xD8, "$X[27]$")):
                    X, Y = s.at(*cell(a), s.height(states[-1][0][a]))
                    w = text_width(name, 12) + 10
                    c.rect(X - w / 2, Y - 23, w, 17, T.bg, T.edge, 0.9, 8.5)
                    c.ctext(X, Y - 14.5, name, 12, T.ink)
    return c


def board(c, T, S, x, y, state, new_words, k, shades):
    """One landscape: a floor of 16 by 16 places and a pillar on each. Equal pillars are drawn by reference."""
    memory, done = state
    s = Scene(c, T, x, y, U * k, UNIT * k, 0.42, shades)
    s.slab(-0.3, -0.3, 16.3, 16.3, h=4 * k, top="#f3f6fb", left="#d6deea", right="#c6d0df", line="#dbe2ee")
    new_words = set(new_words)
    for a in sorted(range(N), key=lambda q: (sum(cell(q)), cell(q)[1])):
        n = done.get(a, 0)
        color = S.pale[a % 16] if n == 0 else S.full[digit(a // 16)] if n == 1 else DONE
        hot = a in new_words
        h = round(4 * (1.1 * k + s.unit * abs(memory[a]))) / 4
        key = (color, h, hot, k)
        if key not in c.used:
            c.used[key] = f"p{len(c.used)}"
            rx, ry = num(s.rx), num(s.ry)
            c.extra_defs.append(f'<g id="{c.used[key]}"><path d="M-{rx} -{num(h)}V0A{rx} {ry} 0 0 0 {rx} 0V-{num(h)}Z" fill="url(#{s.shade(color)})"/>'
                                f'<ellipse cy="-{num(h)}" rx="{rx}" ry="{ry}" fill="{mix(color, "#ffffff", 0.42)}" '
                                f'stroke="{T.ink if hot else mix(color, T.bf, 0.22)}" stroke-width="{0.9 if hot else 0.45}"/></g>')
        X, Y = s.at(*cell(a))
        c.add(f'<use href="#{c.used[key]}" x="{num(X)}" y="{num(Y)}"/>')
    return s

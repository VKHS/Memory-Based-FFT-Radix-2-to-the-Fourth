"""Colours of the figures.

Three families carry the meaning in every figure:

* cool colours are data: sixteen steps from green to pink for the values 0..F of a digit, dark and light in turn,
* warm colours are rotations: vermilion = full complex multiplier, amber = a fixed rotation by a multiple of
  22.5 degrees (a power of W16), an empty outline = -j, which is only a swap and a sign,
* ink is arithmetic: butterflies are dark blocks.
"""


def mix(a, b, t):
    """Colour a, moved by t towards colour b."""
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join(
        f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (0, 2, 4))


class Theme:
    """One light theme for every graphic."""

    def __init__(self):
        self.bg, self.panel, self.card = "#fbfcfe", "#f3f6fb", "#ffffff"
        self.ink, self.ink2, self.ink3 = "#172033", "#525d73", "#8591a6"
        self.row, self.hair, self.edge = "#c3cbd9", "#e2e7ef", "#a9b4c7"
        self.bf, self.on_bf, self.bf2 = "#1d2a47", "#ffffff", "#e8ecf5"
        self.data = ["#3f8f1d", "#9bdc7c", "#0a8a5c", "#5edcb5", "#00808a", "#55d3ec", "#0b72a9", "#80c6ff",
                     "#2456cc", "#a3b6ff", "#5a40c6", "#c5abff", "#8c37b8", "#e59df1", "#b22c88", "#ff9ec6"]
        self.tint = [mix(c, "#ffffff", 0.66 if i % 2 == 0 else 0.58) for i, c in enumerate(self.data)]
        self.on_data = ["#ffffff", "#172033"] * 8
        self.gen, self.on_gen, self.gen_t, self.gen_d = "#d1440c", "#ffffff", "#fbe3d8", "#a83306"
        self.fix, self.on_fix, self.fix_t, self.fix_d = "#f6b73c", "#172033", "#fdf0d3", "#8a5a00"
        self.mj, self.on_mj = "#c98a12", "#172033"

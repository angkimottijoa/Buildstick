"""Generates a visually-distinct set of concrete-style colors.

Vanilla Minecraft ships 16 concrete colors; this spreads `count` colors
across an evenly-spaced hue x lightness grid (HLS color space) so that
same-hue shades stay next to each other -- handy for browsing the result
in the creative inventory.
"""
from __future__ import annotations

import colorsys
import math
from typing import List, Tuple

RGB = Tuple[int, int, int]

# Kept away from 0/1 so no shade reads as near-black or near-white "fake concrete".
_MIN_LIGHTNESS = 0.28
_MAX_LIGHTNESS = 0.82
_SATURATION = 0.55


def generate_palette(count: int = 100) -> List[RGB]:
    if count < 1:
        raise ValueError("count must be >= 1")

    lightness_steps = max(1, round(math.sqrt(count / 4)))
    hue_steps = -(-count // lightness_steps)  # ceil division

    colors: List[RGB] = []
    for hi in range(hue_steps):
        hue = hi / hue_steps
        for li in range(lightness_steps):
            if lightness_steps == 1:
                lightness = (_MIN_LIGHTNESS + _MAX_LIGHTNESS) / 2
            else:
                lightness = _MIN_LIGHTNESS + (_MAX_LIGHTNESS - _MIN_LIGHTNESS) * (li / (lightness_steps - 1))
            r, g, b = colorsys.hls_to_rgb(hue, lightness, _SATURATION)
            colors.append((round(r * 255), round(g * 255), round(b * 255)))

    return colors[:count]

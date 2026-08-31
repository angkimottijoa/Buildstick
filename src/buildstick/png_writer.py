"""Minimal, dependency-free PNG encoder.

Only what this project needs: 8-bit RGB, non-interlaced, one IDAT chunk.
Good enough for solid-color block textures and a simple swatch-grid pack
icon -- not a general-purpose imaging library.
"""
from __future__ import annotations

import struct
import zlib
from pathlib import Path
from typing import Callable, Tuple, Union

RGB = Tuple[int, int, int]
PixelFn = Callable[[int, int], RGB]

_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def encode_png(width: int, height: int, pixel_fn: PixelFn) -> bytes:
    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filter type 0 (none) for every scanline
        for x in range(width):
            r, g, b = pixel_fn(x, y)
            raw += bytes((r & 0xFF, g & 0xFF, b & 0xFF))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # bit depth 8, color type 2 = RGB
    idat = zlib.compress(bytes(raw), 9)
    return _SIGNATURE + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")


def write_png(path: Union[str, Path], width: int, height: int, pixel_fn: PixelFn) -> None:
    with open(path, "wb") as f:
        f.write(encode_png(width, height, pixel_fn))


def solid_color_pixel_fn(rgb: RGB) -> PixelFn:
    def fn(_x: int, _y: int) -> RGB:
        return rgb

    return fn


def grid_swatch_pixel_fn(colors, size: int) -> PixelFn:
    """A size x size square tiled with an as-square-as-possible grid of colors."""
    import math

    n = len(colors)
    cols = max(1, math.ceil(math.sqrt(n)))
    rows = max(1, math.ceil(n / cols))
    cell_w = max(1, size // cols)
    cell_h = max(1, size // rows)

    def fn(x: int, y: int) -> RGB:
        col = min(cols - 1, x // cell_w)
        row = min(rows - 1, y // cell_h)
        idx = row * cols + col
        if idx >= n:
            idx = n - 1
        return colors[idx]

    return fn

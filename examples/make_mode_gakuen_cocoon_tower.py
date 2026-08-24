#!/usr/bin/env python3
"""Generates a voxel model of Tokyo Shinjuku's Mode Gakuen Cocoon Tower
(モード学園コクーンタワー) as a Bedrock ``.mcstructure`` file.

Unlike the other examples, this one builds a :class:`BlockGrid` directly
in memory (there's no real-world schematic to read) and feeds it straight
into the Bedrock writer, skipping the .schem step entirely.

The real building is a ~204 m, 50-story tower with a distinctive tapering
"cocoon" silhouette -- a narrow entrance, a bulging mid-section, and a
near-point top -- wrapped in a white diagonal-lattice (diagrid) facade of
alternating glass and aluminum-louver bands. This script reproduces that
silhouette and lattice pattern at a scale (45x150x33) that still fits
inside a single Structure Block's 64x255x64 load limit.

Run from the repo root:
    python3 examples/make_mode_gakuen_cocoon_tower.py

The output is already Bedrock format, so no `buildstick` conversion step
is needed -- just drop it in a world's `structures/` folder (or a
behavior pack's) and load it by name from a Structure Block.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from buildstick import bedrock_structure  # noqa: E402
from buildstick.block_mapping import BlockMapper  # noqa: E402
from buildstick.blockgrid import BlockGrid, JavaBlock  # noqa: E402

WIDTH = 45  # x
LENGTH = 33  # z
HEIGHT = 150  # y

# (height fraction, x semi-axis, z semi-axis) keyframes describing the
# cocoon's silhouette: narrow entrance -> bulge -> tapered near-point top.
PROFILE = [
    (0.00, 9.0, 6.0),
    (0.08, 11.0, 8.0),
    (0.32, 21.0, 15.5),
    (0.62, 19.5, 14.5),
    (0.85, 13.0, 9.5),
    (0.97, 4.0, 3.0),
    (1.00, 2.0, 2.0),
]

SHELL_THICKNESS = 1.4
DIAGRID_PERIOD = 6
PLAZA_PAD = 3

AIR = "minecraft:air"
FRAME = "minecraft:white_concrete"
GLASS = "minecraft:light_blue_stained_glass"
PLINTH = "minecraft:light_gray_concrete"
PLAZA = "minecraft:polished_andesite"
HELIPAD_RING = "minecraft:yellow_concrete"
HELIPAD_MARK = "minecraft:white_concrete"


def _smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def radii_at(y_frac: float):
    """Interpolate (x semi-axis, z semi-axis) from PROFILE at a given height fraction."""
    for (f0, x0, z0), (f1, x1, z1) in zip(PROFILE, PROFILE[1:]):
        if y_frac <= f1:
            span = f1 - f0
            t = _smoothstep((y_frac - f0) / span if span > 0 else 1.0)
            return x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
    return PROFILE[-1][1], PROFILE[-1][2]


def build_grid() -> BlockGrid:
    palette_names = [AIR, FRAME, GLASS, PLINTH, PLAZA, HELIPAD_RING, HELIPAD_MARK]
    palette_index = {name: i for i, name in enumerate(palette_names)}
    blocks = [0] * (WIDTH * HEIGHT * LENGTH)
    cx, cz = (WIDTH - 1) / 2.0, (LENGTH - 1) / 2.0

    def set_block(x: int, y: int, z: int, name: str) -> None:
        blocks[(y * LENGTH + z) * WIDTH + x] = palette_index[name]

    # Ground-level plaza pavement, a bit wider than the tower's base.
    rx0, rz0 = radii_at(0.0)
    for x in range(WIDTH):
        for z in range(LENGTH):
            nx, nz = (x - cx) / (rx0 + PLAZA_PAD), (z - cz) / (rz0 + PLAZA_PAD)
            if nx * nx + nz * nz <= 1.0:
                set_block(x, 0, z, PLAZA)

    for y in range(HEIGHT):
        y_frac = y / (HEIGHT - 1)
        rx, rz = radii_at(y_frac)
        inner_rx, inner_rz = max(rx - SHELL_THICKNESS, 0.5), max(rz - SHELL_THICKNESS, 0.5)
        is_plinth = y_frac < 0.06
        is_cap = y_frac > 0.985

        for x in range(WIDTH):
            for z in range(LENGTH):
                nx, nz = (x - cx) / rx, (z - cz) / rz
                if nx * nx + nz * nz > 1.0:
                    continue  # outside the silhouette

                inner_nx, inner_nz = (x - cx) / inner_rx, (z - cz) / inner_rz
                if not is_cap and inner_nx * inner_nx + inner_nz * inner_nz <= 1.0:
                    continue  # hollow interior, keep only the shell

                if is_plinth:
                    set_block(x, y, z, PLINTH)
                elif is_cap:
                    on_cross = abs(x - cx) < 1.5 or abs(z - cz) < 1.5
                    set_block(x, y, z, HELIPAD_MARK if on_cross else HELIPAD_RING)
                else:
                    theta = math.atan2(nz, nx)
                    arc = theta * (rx + rz) / 2.0
                    diag_a = round(arc + y) % DIAGRID_PERIOD
                    diag_b = round(arc - y) % DIAGRID_PERIOD
                    set_block(x, y, z, FRAME if (diag_a <= 1 or diag_b <= 1) else GLASS)

    palette = [JavaBlock(name) for name in palette_names]
    return BlockGrid(WIDTH, HEIGHT, LENGTH, palette, blocks, source_format="procedural")


if __name__ == "__main__":
    grid = build_grid()
    mapper = BlockMapper()
    out_path = os.path.join(os.path.dirname(__file__), "mode_gakuen_cocoon_tower.mcstructure")
    bedrock_structure.write_file(out_path, grid, mapper)
    print(f"wrote {out_path} ({WIDTH}x{HEIGHT}x{LENGTH})")
    print(mapper.summary())

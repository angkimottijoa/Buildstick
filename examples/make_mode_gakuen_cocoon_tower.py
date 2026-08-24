#!/usr/bin/env python3
"""Generates a voxel model of Tokyo Shinjuku's Mode Gakuen Cocoon Tower
(モード学園コクーンタワー) as a Bedrock ``.mcstructure`` file.

Unlike the other examples, this one builds a :class:`BlockGrid` directly
in memory (there's no real-world schematic to read) and feeds it straight
into the Bedrock writer, skipping the .schem step entirely.

The real building is a ~204 m, 50-story tower: a near-cylindrical body for
most of its height that curves inward through its upper third into a
pointed, ogive-shaped crown -- not a shape that tapers at both ends. Its
white diagonal-lattice (diagrid) facade is punctuated by a handful of
large lens-shaped glass openings where the lattice drops away entirely.
This script reproduces that silhouette, the lattice, and three of those
openings, at a scale (45x150x33) that still fits inside a single
Structure Block's 64x255x64 load limit.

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
# silhouette: a near-cylindrical body that curves inward over its upper
# third into a pointed ogive crown (no taper at the base).
PROFILE = [
    (0.00, 15.5, 11.0),
    (0.05, 17.5, 12.5),
    (0.30, 20.5, 15.0),
    (0.60, 20.0, 14.5),
    (0.80, 16.0, 11.5),
    (0.93, 8.5, 6.0),
    (0.985, 2.5, 2.0),
    (1.00, 0.6, 0.6),
]

# Large lens-shaped openings in the diagrid, each as (height fraction
# center, height fraction half-span, angle center in degrees, angle
# half-span in degrees). Angle 0 points along +x; matches the one big
# void around a third of the way up plus the pair of smaller ones near
# the crown seen from above in the reference footage.
VOIDS = [
    (0.34, 0.085, 0.0, 29.0),
    (0.80, 0.055, -35.0, 17.0),
    (0.80, 0.055, 35.0, 17.0),
]

SHELL_THICKNESS = 1.4
DIAGRID_PERIOD = 6
PLAZA_PAD = 3
TIP_RADIUS = 1.6

AIR = "minecraft:air"
FRAME = "minecraft:white_concrete"
GLASS = "minecraft:light_blue_stained_glass"
VOID_GLASS = "minecraft:gray_stained_glass"
PLINTH = "minecraft:light_gray_concrete"
PLAZA = "minecraft:polished_andesite"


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


def _angle_diff(a: float, b: float) -> float:
    """Smallest signed difference between two angles, in radians."""
    return (a - b + math.pi) % (2 * math.pi) - math.pi


def in_void(y_frac: float, theta: float) -> bool:
    for y_c, y_half, ang_c_deg, ang_half_deg in VOIDS:
        dy = (y_frac - y_c) / y_half
        dtheta = _angle_diff(theta, math.radians(ang_c_deg)) / math.radians(ang_half_deg)
        if dy * dy + dtheta * dtheta <= 1.0:
            return True
    return False


def build_grid() -> BlockGrid:
    palette_names = [AIR, FRAME, GLASS, VOID_GLASS, PLINTH, PLAZA]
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
        is_plinth = y_frac < 0.03
        is_tip = rx < TIP_RADIUS or rz < TIP_RADIUS

        for x in range(WIDTH):
            for z in range(LENGTH):
                nx, nz = (x - cx) / rx, (z - cz) / rz
                if nx * nx + nz * nz > 1.0:
                    continue  # outside the silhouette

                if not is_tip:
                    inner_nx, inner_nz = (x - cx) / inner_rx, (z - cz) / inner_rz
                    if inner_nx * inner_nx + inner_nz * inner_nz <= 1.0:
                        continue  # hollow interior, keep only the shell

                if is_tip:
                    set_block(x, y, z, FRAME)  # solid nub closing off the pointed crown
                elif is_plinth:
                    set_block(x, y, z, PLINTH)
                else:
                    theta = math.atan2(nz, nx)
                    if in_void(y_frac, theta):
                        set_block(x, y, z, VOID_GLASS)
                    else:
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

"""Paints an architectural facade onto the surface of a solid
:class:`~buildstick.blockgrid.BlockGrid`.

Where :func:`buildstick.hollow.layered_shell` gives every block in a shell
layer the same material, this module varies the material *across* the
surface, so a curtain wall can carry a structural pattern -- a diagrid of
triangles, a diamond lattice, floor bands -- instead of reading as a flat
sheet of one block.

The pattern is defined in cylindrical coordinates about the building's
vertical axis: an angular coordinate ``fU`` and a height coordinate ``fV``.
Three families of lines are drawn:

    A (horizontal) : fV = integer
    B (rising)     : fU + fV = integer
    C (falling)    : fU - fV = integer

A + B + C together tile the surface with triangles; B + C alone give
diamonds. ``fU`` counts *bays around the tower* rather than arc length, so
going all the way around advances it by exactly ``bays_around`` -- an
integer -- and the pattern closes on itself seamlessly instead of showing a
visible seam where the angle wraps at +/-180 degrees. Line thickness is
still measured in world blocks: the conversion divides by the local
gradient, which accounts for the tower being fatter at the bottom than the
top.

Geometry that every variant shares (the air-distance BFS, the axis, the
per-height radii) is computed once into a :class:`FacadeContext` and reused,
because that part is far more expensive than painting.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from .blockgrid import AIR_BLOCK_NAMES, BlockGrid, JavaBlock
from .hollow import air_distance


@dataclass
class FacadeSpec:
    """What each part of the building is made of, and how the surface
    pattern is laid out."""

    # --- materials -----------------------------------------------------
    glass: str = "minecraft:cyan_stained_glass"
    # Thin-geometry blocks (bars, panes) read as slender members;
    # a full cube would look like a chunky rib.
    truss: str = "minecraft:iron_bars"
    # Surfaces facing the tower's inner slots (the core), when core_ratio > 0.
    # On the real building the crown reads as smooth dark-grey full-height
    # glazing, while further down the core is black glass cut into visible
    # storeys -- so the core is split by height and the lower part gets
    # floor lines.
    core: Optional[str] = None                 # upper core (continuous)
    core_lower: Optional[str] = None           # lower core; None -> use `core`
    core_split_ratio: float = 0.78             # fraction of height, upper/lower
    core_floor: Optional[str] = None           # floor lines drawn on lower core
    core_floor_pitch: float = 6.0              # vertical spacing of those lines
    # Second shell layer, just behind the facade. None -> air.
    inner: Optional[str] = None
    # The flat site plate at y == 0. None -> leave it as glass/truss.
    ground: Optional[str] = None
    # Emphasised horizontal bands (floor plates).
    band: Optional[str] = None
    # Up/down-facing shell voxels -- floor plates, roofs, the soffits under
    # the wings. A (theta, y) pattern degenerates into radial rays on these,
    # so they get their own solid material instead of the diagrid.
    deck: Optional[str] = None

    # Cladding: instead of substituting the pattern into the wall itself,
    # hang a thin block in the air cell just outside it. An open trapdoor
    # stands vertically against the wall, so the diagrid reads as raised
    # relief with its own shadow rather than as flat recolouring, and the
    # glass behind stays unbroken. None -> pattern is painted into the wall.
    clad: Optional[str] = None

    # --- pattern -------------------------------------------------------
    # Bays are sized from the tower's *median* surface radius: with a median
    # radius near 19 blocks, 12 bays give roughly a 10-block bay, which keeps
    # a 1-block line a clear minority of the wall.
    bays_around: int = 12          # angular divisions; integer => seamless wrap
    row_height: float = 9.0        # vertical period, in blocks
    thickness: float = 0.5         # HALF-width of a line, in blocks (0.5 -> ~1 block wide)
    horizontals: bool = True       # True -> triangles, False -> diamonds
    band_every: int = 0            # every Nth row_height gets `band` (0 = off)

    # --- classification ------------------------------------------------
    # A surface voxel closer to the axis than core_ratio * (max radius at
    # that height) is treated as core rather than curtain wall. 0 disables.
    core_ratio: float = 0.0
    ground_y: int = 0


class FacadeContext:
    """Geometry derived from one solid grid, shared across variants."""

    def __init__(self, grid: BlockGrid, max_depth: int = 3):
        self.grid = grid
        self.w, self.h, self.l = grid.width, grid.height, grid.length
        size = (self.w, self.h, self.l)

        self.is_air = [grid.palette[p].name in AIR_BLOCK_NAMES for p in grid.blocks]
        self.dist = air_distance(self.is_air, size, max_depth=max_depth)

        # Only solid voxels are ever painted, and there are far fewer of
        # them than cells in the bounding box, so walk that list instead.
        self.solid: List[Tuple[int, int, int, int]] = []  # (index, x, y, z)
        for y in range(self.h):
            for z in range(self.l):
                base = (y * self.l + z) * self.w
                for x in range(self.w):
                    i = base + x
                    if not self.is_air[i]:
                        self.solid.append((i, x, y, z))

        self.axis = self._compute_axis()
        self.rmax_by_y = self._compute_rmax()

    def _compute_axis(self) -> Tuple[float, float]:
        """Centroid of the tower in X/Z, ignoring the wide flat site plate
        at the very bottom (which would drag the axis toward the middle of
        the plate rather than the middle of the tower)."""
        sx = sz = 0.0
        n = 0
        for _, x, y, z in self.solid:
            if y <= 0:
                continue
            sx += x
            sz += z
            n += 1
        if n == 0:
            return (self.w / 2.0, self.l / 2.0)
        return (sx / n, sz / n)

    def _compute_rmax(self) -> List[float]:
        cx, cz = self.axis
        rmax = [0.0] * self.h
        for _, x, y, z in self.solid:
            r = math.hypot(x - cx, z - cz)
            if r > rmax[y]:
                rmax[y] = r
        return rmax


def _line_hit(fu: float, fv: float, r: float, spec: FacadeSpec) -> bool:
    """Is this point within `thickness` blocks of a pattern line?"""
    # d(fU)/d(arc length) -- one bay spans 2*pi*r / bays_around blocks.
    if r < 1e-6:
        return True
    gu = spec.bays_around / (2.0 * math.pi * r)
    gv = 1.0 / spec.row_height

    # Diagonals: |grad| of (fU +/- fV) is the same for both families.
    gdiag = math.hypot(gu, gv)
    for f in (fu + fv, fu - fv):
        if abs(f - round(f)) / gdiag < spec.thickness:
            return True

    if spec.horizontals:
        if abs(fv - round(fv)) * spec.row_height < spec.thickness:
            return True
    return False


# (dx, dz) -> the Minecraft compass name of that horizontal step.
# +X is east and +Z is south.
_STEP_FACING = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}


def _hang_cladding(ctx, spec, blocks, sites, mat, air_i) -> None:
    """Hang an open trapdoor in the air cell just outside each pattern hit.

    An open trapdoor lies flat against the face of its own cell *opposite*
    the way it faces, so a trapdoor placed outside the wall and facing
    outward ends up flush against that wall. Which of the four horizontal
    neighbours counts as "outside" is decided per cell by taking the step
    that points most directly away from the tower's axis, so the cladding
    keeps turning with the surface as it curves instead of breaking into
    facets wherever the voxel staircase changes direction.
    """
    w, h, l, is_air = ctx.w, ctx.h, ctx.l, ctx.is_air

    for x, y, z, dx, dz in sites:
        norm = math.hypot(dx, dz)
        if norm < 1e-6:
            continue
        rx, rz = dx / norm, dz / norm

        best = None
        best_dot = 0.0
        for (sx, sz), facing in _STEP_FACING.items():
            nx, nz = x + sx, z + sz
            if not (0 <= nx < w and 0 <= nz < l):
                continue
            j = (y * l + nz) * w + nx
            # Only hang it into genuinely empty space, and never overwrite
            # cladding already claimed by a neighbouring wall block.
            if not is_air[j] or blocks[j] != air_i:
                continue
            dot = sx * rx + sz * rz
            if dot > best_dot:
                best_dot = dot
                best = (j, facing)

        if best is None:
            continue
        j, facing = best
        blocks[j] = mat(spec.clad, {"facing": facing, "open": "true", "half": "bottom"})


def paint(ctx: FacadeContext, spec: FacadeSpec) -> BlockGrid:
    """Return a new BlockGrid with `spec` applied to `ctx`'s geometry."""
    cx, cz = ctx.axis
    two_pi = 2.0 * math.pi

    palette: List[JavaBlock] = [JavaBlock("minecraft:air")]
    index_of: Dict[Tuple[str, Tuple[Tuple[str, str], ...]], int] = {}

    def mat(name: str, props: Optional[Dict[str, str]] = None) -> int:
        key = (name, tuple(sorted((props or {}).items())))
        i = index_of.get(key)
        if i is None:
            i = len(palette)
            index_of[key] = i
            palette.append(JavaBlock(name, dict(props or {})))
        return i

    air_i = 0
    glass_i = mat(spec.glass)
    truss_i = mat(spec.truss)
    core_i = mat(spec.core) if spec.core else None
    inner_i = mat(spec.inner) if spec.inner else None
    ground_i = mat(spec.ground) if spec.ground else None
    band_i = mat(spec.band) if spec.band else None
    deck_i = mat(spec.deck) if spec.deck else None
    core_lower_i = mat(spec.core_lower) if spec.core_lower else None
    core_floor_i = mat(spec.core_floor) if spec.core_floor else None
    split_y = spec.core_split_ratio * ctx.h

    clad_name = spec.clad
    clad_sites: List[Tuple[int, int, int, float, float]] = []

    blocks = [air_i] * (ctx.w * ctx.h * ctx.l)

    w, h, l, is_air = ctx.w, ctx.h, ctx.l, ctx.is_air

    def air_at(x: int, y: int, z: int) -> bool:
        if not (0 <= x < w and 0 <= y < h and 0 <= z < l):
            return True
        return is_air[(y * l + z) * w + x]

    for i, x, y, z in ctx.solid:
        d = ctx.dist[i]

        if ground_i is not None and y == spec.ground_y:
            blocks[i] = ground_i
            continue

        if d == 1:
            dx = x - cx
            dz = z - cz
            r = math.hypot(dx, dz)

            if deck_i is not None:
                # More open sky/floor above-and-below than to the sides means
                # this face points up or down, not outward.
                vertical_openings = air_at(x, y + 1, z) + air_at(x, y - 1, z)
                side_openings = (
                    air_at(x + 1, y, z) + air_at(x - 1, y, z)
                    + air_at(x, y, z + 1) + air_at(x, y, z - 1)
                )
                if vertical_openings > side_openings:
                    blocks[i] = deck_i
                    continue

            if core_i is not None and spec.core_ratio > 0.0:
                rmax = ctx.rmax_by_y[y]
                if rmax > 0.0 and r < spec.core_ratio * rmax:
                    if y >= split_y or core_lower_i is None:
                        blocks[i] = core_i
                    elif (
                        core_floor_i is not None
                        and abs(y / spec.core_floor_pitch - round(y / spec.core_floor_pitch))
                        * spec.core_floor_pitch
                        < spec.thickness
                    ):
                        blocks[i] = core_floor_i
                    else:
                        blocks[i] = core_lower_i
                    continue

            fv = y / spec.row_height
            fu = (math.atan2(dz, dx) / two_pi) * spec.bays_around

            if band_i is not None and spec.band_every > 0:
                row = round(fv)
                if abs(fv - row) * spec.row_height < spec.thickness and row % spec.band_every == 0:
                    blocks[i] = band_i
                    continue

            if _line_hit(fu, fv, r, spec):
                if clad_name is None:
                    blocks[i] = truss_i
                else:
                    # Keep the glass unbroken and remember to hang the
                    # cladding outside it once the wall is finished.
                    blocks[i] = glass_i
                    clad_sites.append((x, y, z, dx, dz))
            else:
                blocks[i] = glass_i
            continue

        if d == 2 and inner_i is not None:
            blocks[i] = inner_i
            continue

        # Deeper than the shell (or unreached by the capped BFS) -> hollow.
        blocks[i] = air_i

    if clad_name is not None:
        _hang_cladding(ctx, spec, blocks, clad_sites, mat, air_i)

    return BlockGrid(
        width=ctx.w,
        height=ctx.h,
        length=ctx.l,
        palette=palette,
        blocks=blocks,
        block_entities=ctx.grid.block_entities,
        source_format=ctx.grid.source_format,
    )

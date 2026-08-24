"""Hollows out the solid interior of a :class:`BlockGrid`, leaving an
unbroken shell of a given thickness.

The guarantee this makes: **every block that is within ``wall_thickness``
face-steps of open air (either the space outside the schematic's bounding
box, or any air pocket already inside it) is left completely untouched.**
Only blocks strictly farther than that from any air are hollowed out.
Because the kept shell is defined purely in terms of the *original*
air/solid pattern (not recomputed as blocks are removed), hollowing can
never open a gap in it -- the surface you see from outside is pixel-for-
pixel identical to the original, just backed by empty space instead of
more solid blocks.

This is the same idea as WorldEdit's ``//hollow`` command.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import List

from .blockgrid import AIR_BLOCK_NAMES, BlockGrid, JavaBlock

_NEIGHBOR_OFFSETS = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


@dataclass
class HollowResult:
    grid: BlockGrid
    hollowed_count: int


def _find_or_add_air(palette: List[JavaBlock]) -> int:
    for i, block in enumerate(palette):
        if block.name in AIR_BLOCK_NAMES and not block.properties:
            return i
    palette.append(JavaBlock("minecraft:air"))
    return len(palette) - 1


def hollow_grid(grid: BlockGrid, wall_thickness: int = 1) -> HollowResult:
    if wall_thickness < 1:
        raise ValueError("wall_thickness must be >= 1")

    w, h, l = grid.width, grid.height, grid.length
    volume = w * h * l

    def idx(x: int, y: int, z: int) -> int:
        return (y * l + z) * w + x

    is_air = [grid.palette[p].name in AIR_BLOCK_NAMES for p in grid.blocks]

    # Multi-source BFS: real air cells start at distance 0. Cells touching
    # the outside of the bounding box are treated as one step away from an
    # infinite exterior air sea, so they seed at distance 1 (unless they're
    # already real air, in which case they keep distance 0).
    dist = [-1] * volume
    queue: deque = deque()

    for y in range(h):
        for z in range(l):
            for x in range(w):
                i = idx(x, y, z)
                if is_air[i]:
                    dist[i] = 0
                    queue.append((x, y, z))

    for y in range(h):
        for z in range(l):
            for x in range(w):
                if x in (0, w - 1) or y in (0, h - 1) or z in (0, l - 1):
                    i = idx(x, y, z)
                    if dist[i] == -1:
                        dist[i] = 1
                        queue.append((x, y, z))

    while queue:
        x, y, z = queue.popleft()
        d = dist[idx(x, y, z)]
        if d >= wall_thickness:
            continue
        for dx, dy, dz in _NEIGHBOR_OFFSETS:
            nx, ny, nz = x + dx, y + dy, z + dz
            if 0 <= nx < w and 0 <= ny < h and 0 <= nz < l:
                ni = idx(nx, ny, nz)
                if dist[ni] == -1:
                    dist[ni] = d + 1
                    queue.append((nx, ny, nz))

    new_palette = list(grid.palette)
    air_index = None
    new_blocks = list(grid.blocks)
    hollowed_count = 0

    for i in range(volume):
        if is_air[i]:
            continue
        # The BFS deliberately stops expanding once a node's distance
        # reaches wall_thickness, so a cell farther away than that is left
        # unvisited (-1) rather than holding some larger number.
        if dist[i] == -1:
            if air_index is None:
                air_index = _find_or_add_air(new_palette)
            new_blocks[i] = air_index
            hollowed_count += 1

    new_grid = BlockGrid(
        width=w,
        height=h,
        length=l,
        palette=new_palette,
        blocks=new_blocks,
        block_entities=grid.block_entities,
        source_format=grid.source_format,
    )
    return HollowResult(grid=new_grid, hollowed_count=hollowed_count)

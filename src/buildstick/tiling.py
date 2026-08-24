"""Splits a large :class:`BlockGrid` into smaller sub-grids ("tiles").

This exists for two independent reasons, both explained in the README:

  1. Bedrock's Structure Block UI refuses to *save* a structure bigger than
     64x255x64, so if you want to physically place Structure Blocks to load
     pieces of a build, each piece must fit that limit.
  2. Even when a build is loaded programmatically (via ``/structure load``
     from a behavior pack, which has no such 64-block restriction), a single
     enormous uncompressed .mcstructure file is unwieldy to distribute.

Empty (all-air) tiles are skipped entirely so a sparse build doesn't
generate hundreds of useless empty pieces.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterator, List, Tuple

from .blockgrid import BlockGrid, JavaBlock

AIR_NAMES = {"minecraft:air", "minecraft:cave_air", "minecraft:void_air"}


@dataclass
class Tile:
    index: Tuple[int, int, int]  # (ix, iy, iz) tile-grid coordinates
    offset: Tuple[int, int, int]  # block offset of this tile within the original grid
    grid: BlockGrid


def _is_air_index(grid: BlockGrid, palette_idx: int) -> bool:
    return grid.palette[palette_idx].name in AIR_NAMES


def split_grid(grid: BlockGrid, tile_size: int) -> List[Tile]:
    if tile_size <= 0:
        raise ValueError("tile_size must be positive")

    tiles: List[Tile] = []
    tiles_x = math.ceil(grid.width / tile_size)
    tiles_y = math.ceil(grid.height / tile_size)
    tiles_z = math.ceil(grid.length / tile_size)

    for iy in range(tiles_y):
        oy = iy * tile_size
        ty = min(tile_size, grid.height - oy)
        for iz in range(tiles_z):
            oz = iz * tile_size
            tz = min(tile_size, grid.length - oz)
            for ix in range(tiles_x):
                ox = ix * tile_size
                tx = min(tile_size, grid.width - ox)

                sub_palette: List[JavaBlock] = []
                remap = {}
                sub_blocks = [0] * (tx * ty * tz)
                has_content = False

                def sub_index(x, y, z, tx=tx, ty=ty, tz=tz):
                    return (y * tz + z) * tx + x

                for y in range(ty):
                    for z in range(tz):
                        for x in range(tx):
                            src_idx = grid.index(ox + x, oy + y, oz + z)
                            palette_idx = grid.blocks[src_idx]
                            if palette_idx not in remap:
                                remap[palette_idx] = len(sub_palette)
                                sub_palette.append(grid.palette[palette_idx])
                            sub_blocks[sub_index(x, y, z)] = remap[palette_idx]
                            if not _is_air_index(grid, palette_idx):
                                has_content = True

                if not has_content:
                    continue

                tile_grid = BlockGrid(
                    width=tx,
                    height=ty,
                    length=tz,
                    palette=sub_palette,
                    blocks=sub_blocks,
                    source_format=grid.source_format,
                )
                tiles.append(Tile(index=(ix, iy, iz), offset=(ox, oy, oz), grid=tile_grid))

    return tiles

"""A format-agnostic in-memory representation of a block structure.

Both schematic readers (Sponge .schem and legacy MCEdit .schematic)
produce a :class:`BlockGrid`, and the Bedrock writer consumes one. This
keeps the NBT/format-specific code isolated from the block-mapping logic.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

AIR_BLOCK_NAMES = {"minecraft:air", "minecraft:cave_air", "minecraft:void_air"}


@dataclass
class JavaBlock:
    """A single Java Edition block: its id and blockstate properties."""

    name: str
    properties: Dict[str, str] = field(default_factory=dict)


@dataclass
class BlockGrid:
    """A dense width x height x length grid of block-palette indices.

    Coordinates are (x, y, z) with x=width, y=height, z=length, all
    zero-based, matching the Sponge Schematic axis convention (which is
    also Minecraft's world axis convention).
    """

    width: int
    height: int
    length: int
    palette: List[JavaBlock]
    # Flat array, index = (y * length + z) * width + x
    blocks: List[int]
    block_entities: List[dict] = field(default_factory=list)
    source_format: str = ""

    def index(self, x: int, y: int, z: int) -> int:
        return (y * self.length + z) * self.width + x

    def get(self, x: int, y: int, z: int) -> JavaBlock:
        return self.palette[self.blocks[self.index(x, y, z)]]

    def volume(self) -> int:
        return self.width * self.height * self.length


def mirror_grid(grid: "BlockGrid", axis: str = "x") -> "BlockGrid":
    """Return a left-right (or front-back) mirrored copy of ``grid``.

    ``axis`` selects which horizontal axis gets flipped: 'x' mirrors east-west,
    'z' mirrors north-south. (Mirroring the vertical 'y' axis would just turn
    a build upside down, which isn't a "mirror mode" in the usual sense, so
    it isn't offered here.)
    """
    if axis not in ("x", "z"):
        raise ValueError("axis must be 'x' or 'z'")

    w, h, l = grid.width, grid.height, grid.length
    new_blocks = [0] * (w * h * l)
    for y in range(h):
        for z in range(l):
            for x in range(w):
                src = grid.index(x, y, z)
                if axis == "x":
                    dst = grid.index(w - 1 - x, y, z)
                else:
                    dst = grid.index(x, y, l - 1 - z)
                new_blocks[dst] = grid.blocks[src]

    return BlockGrid(
        width=w,
        height=h,
        length=l,
        palette=list(grid.palette),
        blocks=new_blocks,
        block_entities=grid.block_entities,
        source_format=grid.source_format,
    )

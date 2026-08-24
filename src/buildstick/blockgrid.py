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

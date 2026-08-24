"""Builds and serializes Bedrock Edition ``.mcstructure`` NBT.

Format reference (little-endian, uncompressed NBT):
https://github.com/Bedrock-OSS/bedrock-wiki/blob/wiki/docs/nbt/mcstructure.md
https://gist.github.com/tryashtar/87ad9654305e5df686acab05cc4b6205

Block index formula for a structure of size (sx, sy, sz), proceeding in
ZYX order from the lowest corner:

    index(x, y, z) = sz * sy * x + sz * y + z
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from . import nbt
from .block_mapping import BlockMapper, BLOCK_STATE_VERSION
from .blockgrid import BlockGrid

# Not a Mojang-documented hard limit -- files this tool writes are never run
# through the Structure Block's own "Save" UI, which is the thing that
# actually enforces 64x255x64. This is just a sanity cap on total volume so
# a malformed input can't make us try to allocate an absurd amount of
# memory. Use the `tiling` module to split a build into Structure-Block-
# sized (<=64 per axis) pieces when that UI limit matters to you.
MAX_STRUCTURE_VOLUME = 50_000_000


def state_tag(value):
    if isinstance(value, bool):
        return nbt.Byte(1 if value else 0)
    if isinstance(value, int):
        return nbt.Int(value)
    if isinstance(value, str):
        return nbt.String(value)
    raise TypeError(f"Unsupported block state value type: {value!r}")


def palette_entry(name: str, states: Dict[str, object]) -> nbt.Compound:
    entry = nbt.Compound()
    entry["name"] = nbt.String(name)
    state_compound = nbt.Compound()
    for key in sorted(states):
        state_compound[key] = state_tag(states[key])
    entry["states"] = state_compound
    entry["version"] = nbt.Int(BLOCK_STATE_VERSION)
    return entry


class PaletteBuilder:
    def __init__(self):
        self.entries: List[nbt.Compound] = []
        self._index: Dict[Tuple[str, Tuple[Tuple[str, object], ...]], int] = {}

    def add(self, name: str, states: Dict[str, object]) -> int:
        key = (name, tuple(sorted(states.items())))
        existing = self._index.get(key)
        if existing is not None:
            return existing
        idx = len(self.entries)
        self._index[key] = idx
        self.entries.append(palette_entry(name, states))
        return idx


def index_of(sx: int, sy: int, sz: int, x: int, y: int, z: int) -> int:
    """The ZYX-from-lowest-corner formula every block_indices layer uses."""
    return sz * sy * x + sz * y + z


def assemble(
    size: Tuple[int, int, int],
    layer0: List[int],
    layer1: List[int],
    palette_entries: List[nbt.Compound],
    block_position_data: Optional[Dict[int, nbt.Compound]] = None,
) -> nbt.Compound:
    """Wrap pre-computed layers/palette into a full .mcstructure root compound."""
    sx, sy, sz = size
    root = nbt.Compound()
    root["format_version"] = nbt.Int(1)
    root["size"] = nbt.NBTList(nbt.TAG_INT, [nbt.Int(sx), nbt.Int(sy), nbt.Int(sz)])
    root["structure_world_origin"] = nbt.NBTList(nbt.TAG_INT, [nbt.Int(0), nbt.Int(0), nbt.Int(0)])

    structure = nbt.Compound()
    structure["block_indices"] = nbt.NBTList(
        nbt.TAG_LIST,
        [
            nbt.NBTList(nbt.TAG_INT, [nbt.Int(v) for v in layer0]),
            nbt.NBTList(nbt.TAG_INT, [nbt.Int(v) for v in layer1]),
        ],
    )
    structure["entities"] = nbt.NBTList(nbt.TAG_COMPOUND, [])

    default_palette = nbt.Compound()
    default_palette["block_palette"] = nbt.NBTList(nbt.TAG_COMPOUND, palette_entries)
    position_data = nbt.Compound()
    for flat_index, entry in (block_position_data or {}).items():
        position_data[str(flat_index)] = entry
    default_palette["block_position_data"] = position_data

    palette_compound = nbt.Compound()
    palette_compound["default"] = default_palette
    structure["palette"] = palette_compound

    root["structure"] = structure
    return root


def build(grid: BlockGrid, mapper: BlockMapper) -> nbt.Compound:
    sx, sy, sz = grid.width, grid.height, grid.length
    volume = sx * sy * sz
    if volume > MAX_STRUCTURE_VOLUME:
        raise ValueError(
            f"Structure volume {volume} ({sx}x{sy}x{sz}) exceeds the {MAX_STRUCTURE_VOLUME}-block sanity limit; "
            "use --split to break it into smaller pieces"
        )

    layer0 = [0] * volume
    layer1 = [-1] * volume

    palette = PaletteBuilder()
    water_palette_index = None

    # Resolve each distinct Java palette entry exactly once.
    resolved = [mapper.map(b) for b in grid.palette]
    bedrock_index_for_java_index = []
    for result in resolved:
        bedrock_index_for_java_index.append(palette.add(result.block.name, result.block.states))

    for x in range(sx):
        for y in range(sy):
            for z in range(sz):
                src_idx = grid.index(x, y, z)
                java_palette_idx = grid.blocks[src_idx]
                result = resolved[java_palette_idx]
                dst_idx = index_of(sx, sy, sz, x, y, z)
                layer0[dst_idx] = bedrock_index_for_java_index[java_palette_idx]
                if result.waterlogged:
                    if water_palette_index is None:
                        water_palette_index = palette.add("minecraft:water", {"liquid_depth": 0})
                    layer1[dst_idx] = water_palette_index

    return assemble((sx, sy, sz), layer0, layer1, palette.entries)


def dumps(grid: BlockGrid, mapper: BlockMapper) -> bytes:
    root = build(grid, mapper)
    return nbt.dumps(root, name="", little_endian=True)


def write_file(path: str, grid: BlockGrid, mapper: BlockMapper) -> None:
    data = dumps(grid, mapper)
    with open(path, "wb") as f:
        f.write(data)

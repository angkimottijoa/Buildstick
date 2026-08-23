"""Reader for the Sponge Schematic Format (.schem), versions 1-3.

This is the format produced by modern WorldEdit, FAWE, and most schematic
tools in current use. Spec: https://github.com/SpongePowered/Schematic-Specification
"""
from __future__ import annotations

import re
from typing import Dict, List, Tuple

from . import nbt, varint
from .blockgrid import BlockGrid, JavaBlock

_BLOCKSTATE_RE = re.compile(r"^([a-zA-Z0-9_.\-]+:[a-zA-Z0-9_./\-]+)(?:\[(.*)\])?$")


def parse_blockstate(state: str) -> JavaBlock:
    """Parse a Sponge palette key like ``minecraft:oak_stairs[facing=east,waterlogged=false]``."""
    match = _BLOCKSTATE_RE.match(state.strip())
    if not match:
        # Fall back to treating the whole string as a bare block name.
        return JavaBlock(name=state.strip(), properties={})
    name, props_str = match.groups()
    properties: Dict[str, str] = {}
    if props_str:
        for pair in props_str.split(","):
            if not pair:
                continue
            key, _, value = pair.partition("=")
            properties[key.strip()] = value.strip()
    return JavaBlock(name=name, properties=properties)


def _read_palette_and_data(section: nbt.Compound) -> Tuple[List[JavaBlock], List[int], int]:
    palette_tag: nbt.Compound = section["Palette"]
    palette_max = len(palette_tag)
    index_to_block: List[JavaBlock] = [None] * palette_max  # type: ignore
    for state, idx in palette_tag.items():
        index_to_block[int(idx)] = parse_blockstate(state)

    data_key = "Data" if "Data" in section else "BlockData"
    raw = bytes(b & 0xFF for b in section[data_key])
    return index_to_block, raw, palette_max


def load(data: bytes) -> BlockGrid:
    """Parse the raw bytes of a .schem file into a :class:`BlockGrid`."""
    _, root = nbt.load_auto(data, little_endian=False)
    if root is None:
        raise ValueError("Not a valid NBT file")

    # Some tools nest everything under a "Schematic" name/tag, others don't;
    # nbt.load_auto already unwraps the outer named compound for us, but a
    # few writers additionally nest a "Schematic" compound *inside* the root.
    schematic = root["Schematic"] if "Schematic" in root and isinstance(root.get("Schematic"), nbt.Compound) else root

    version = int(schematic.get("Version", 2))
    width = int(schematic["Width"])
    height = int(schematic["Height"])
    length = int(schematic["Length"])

    if "Blocks" in schematic:
        # Version 3 layout: palette/data live under a "Blocks" sub-compound.
        section = schematic["Blocks"]
        block_entities_key = "BlockEntities"
    else:
        # Version 1/2 layout: palette/data live at the top level.
        section = schematic
        block_entities_key = "BlockEntities" if "BlockEntities" in schematic else "TileEntities"

    palette, raw_data, palette_max = _read_palette_and_data(section)
    volume = width * height * length
    indices = varint.decode_stream(raw_data, volume)

    block_entities = []
    for tag in section.get(block_entities_key, []) or []:
        entry = {str(k): v for k, v in tag.items()}
        block_entities.append(entry)

    return BlockGrid(
        width=width,
        height=height,
        length=length,
        palette=palette,
        blocks=indices,
        block_entities=block_entities,
        source_format=f"sponge-schem-v{version}",
    )


def load_file(path: str) -> BlockGrid:
    with open(path, "rb") as f:
        return load(f.read())

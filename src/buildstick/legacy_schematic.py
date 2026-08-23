"""Reader for the legacy MCEdit/WorldEdit ``.schematic`` format
(pre-1.13, numeric block ids). Best-effort: see legacy_ids.py for coverage.
"""
from __future__ import annotations

from typing import List

from . import nbt
from .blockgrid import BlockGrid, JavaBlock
from .legacy_ids import resolve


def load(data: bytes) -> BlockGrid:
    _, root = nbt.load_auto(data, little_endian=False)
    if root is None:
        raise ValueError("Not a valid NBT file")

    width = int(root["Width"])
    height = int(root["Height"])
    length = int(root["Length"])
    volume = width * height * length

    block_ids = bytes(b & 0xFF for b in root["Blocks"])
    block_data = bytes(b & 0xFF for b in root["Data"])

    add_blocks = root.get("AddBlocks")
    high_bits = None
    if add_blocks is not None:
        raw_add = bytes(b & 0xFF for b in add_blocks)
        high_bits = bytearray(volume)
        for i, byte in enumerate(raw_add):
            lo = i * 2
            hi = i * 2 + 1
            if lo < volume:
                high_bits[lo] = byte & 0x0F
            if hi < volume:
                high_bits[hi] = (byte >> 4) & 0x0F

    palette: List[JavaBlock] = []
    name_to_index = {}
    indices = [0] * volume

    for i in range(volume):
        full_id = block_ids[i]
        if high_bits is not None:
            full_id |= high_bits[i] << 8
        data_val = block_data[i]
        name = resolve(full_id, data_val)
        if name is None:
            key = ("__unresolved__", full_id, data_val)
            if key not in name_to_index:
                name_to_index[key] = len(palette)
                palette.append(JavaBlock(
                    name="buildstick:unresolved_legacy_block",
                    properties={"legacy_id": str(full_id), "legacy_data": str(data_val)},
                ))
            indices[i] = name_to_index[key]
            continue

        key = (name, data_val)
        if key not in name_to_index:
            name_to_index[key] = len(palette)
            palette.append(JavaBlock(name=name, properties={}))
        indices[i] = name_to_index[key]

    block_entities = []
    for tag in root.get("TileEntities", []) or []:
        block_entities.append({str(k): v for k, v in tag.items()})

    return BlockGrid(
        width=width,
        height=height,
        length=length,
        palette=palette,
        blocks=indices,
        block_entities=block_entities,
        source_format="legacy-schematic",
    )


def load_file(path: str) -> BlockGrid:
    with open(path, "rb") as f:
        return load(f.read())

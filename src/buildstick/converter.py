"""Top-level glue: detect the input schematic format, parse it, map its
blocks, and write out a Bedrock ``.mcstructure`` file."""
from __future__ import annotations

from typing import Optional, Tuple

from . import bedrock_structure, legacy_schematic, nbt, schem
from .block_mapping import BlockMapper, load_overrides
from .blockgrid import BlockGrid


def _sniff_format(data: bytes) -> str:
    _, root = nbt.load_auto(data, little_endian=False)
    if root is None:
        raise ValueError("Input file is not valid NBT")
    schematic = root["Schematic"] if isinstance(root.get("Schematic"), nbt.Compound) else root

    blocks_tag = schematic.get("Blocks")
    if isinstance(blocks_tag, nbt.Compound):
        return "schem"  # v3: Palette/Data nested under "Blocks"
    if "Palette" in schematic:
        return "schem"  # v1/v2: Palette at the top level
    if isinstance(blocks_tag, (nbt.ByteArray, list)) and "Data" in schematic:
        return "legacy"
    if "Version" in schematic:
        return "schem"
    return "legacy"


def load_schematic(path: str) -> BlockGrid:
    with open(path, "rb") as f:
        data = f.read()

    lower = path.lower()
    if lower.endswith(".schem"):
        fmt = "schem"
    elif lower.endswith(".schematic"):
        fmt = "legacy"
    else:
        fmt = _sniff_format(data)

    if fmt == "schem":
        return schem.load(data)
    return legacy_schematic.load(data)


def convert(input_path: str, output_path: str, overrides_path: Optional[str] = None) -> Tuple[BlockGrid, BlockMapper]:
    grid = load_schematic(input_path)
    overrides = load_overrides(overrides_path) if overrides_path else None
    mapper = BlockMapper(overrides)
    bedrock_structure.write_file(output_path, grid, mapper)
    return grid, mapper

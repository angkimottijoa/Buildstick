"""Top-level glue: detect the input schematic format, parse it, map its
blocks, and write out a Bedrock ``.mcstructure`` file (or, when splitting
is requested, a behavior-pack-shaped bundle of pieces plus two different
"install the whole thing" mechanisms -- see :mod:`installer`)."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import List, Optional

from . import bedrock_structure, hollow, installer, legacy_schematic, nbt, schem, tiling
from .block_mapping import BlockMapper, load_overrides
from .blockgrid import BlockGrid
from .tiling import Tile

_IDENTIFIER_RE = re.compile(r"[^a-z0-9_]+")


def sanitize_identifier(name: str) -> str:
    """Turn an arbitrary filename into a valid, lowercase Bedrock-style
    resource identifier (used as both a folder name and a structure
    namespace)."""
    slug = _IDENTIFIER_RE.sub("_", name.lower()).strip("_")
    return slug or "build"


@dataclass
class SplitResult:
    base_name: str
    pack_dir: str
    tiles: List[Tile]
    function_path: str
    structure_block_installer_path: str
    setup_notes_path: str


@dataclass
class ConversionResult:
    grid: BlockGrid
    mapper: BlockMapper
    hollowed_count: int = 0
    split: Optional[SplitResult] = None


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


def convert(
    input_path: str,
    output_path: str,
    overrides_path: Optional[str] = None,
    split_tile_size: Optional[int] = None,
    hollow_walls: bool = False,
    wall_thickness: int = 1,
) -> ConversionResult:
    """Convert ``input_path`` into ``output_path``.

    With ``split_tile_size`` left as ``None``, writes a single
    ``.mcstructure`` file at ``output_path`` (as long as it fits under
    :data:`bedrock_structure.MAX_STRUCTURE_VOLUME`).

    With ``split_tile_size`` set, ``output_path`` is treated as a directory
    that a ready-to-use behavior pack is written into: one ``.mcstructure``
    per tile (each tile capped at ``split_tile_size`` blocks per axis), a
    ``.mcfunction`` that loads every tile back into place, and a
    best-effort Structure-Block "ghost" installer. See :mod:`installer`.

    With ``hollow_walls`` set, the solid interior is carved out first (see
    :mod:`hollow`), leaving an unbroken shell ``wall_thickness`` blocks
    thick -- the visible surface is left byte-for-byte identical, only the
    inside becomes air.
    """
    grid = load_schematic(input_path)

    hollowed_count = 0
    if hollow_walls:
        hollow_result = hollow.hollow_grid(grid, wall_thickness=wall_thickness)
        grid = hollow_result.grid
        hollowed_count = hollow_result.hollowed_count

    overrides = load_overrides(overrides_path) if overrides_path else None
    mapper = BlockMapper(overrides)

    if split_tile_size is None:
        bedrock_structure.write_file(output_path, grid, mapper)
        return ConversionResult(grid=grid, mapper=mapper, hollowed_count=hollowed_count)

    base_name = sanitize_identifier(os.path.splitext(os.path.basename(input_path))[0])
    split_result = write_split_pack(
        grid, mapper, output_path, base_name, split_tile_size,
        description=f"Buildstick conversion of {os.path.basename(input_path)}",
    )
    return ConversionResult(grid=grid, mapper=mapper, hollowed_count=hollowed_count, split=split_result)


def write_split_pack(
    grid: BlockGrid,
    mapper: BlockMapper,
    pack_dir: str,
    base_name: str,
    tile_size: int,
    description: str = "",
) -> SplitResult:
    """Split ``grid`` into ``tile_size``-capped pieces and write the whole
    behavior-pack bundle (manifest, piece structures, function installer,
    Structure-Block installer) into ``pack_dir``. Shared by the schematic
    and 3D-model conversion paths."""
    os.makedirs(pack_dir, exist_ok=True)

    tiles = tiling.split_grid(grid, tile_size)
    if not tiles:
        raise ValueError("The input is entirely air; nothing to convert")

    installer.write_manifest(
        pack_dir,
        pack_display_name=base_name,
        description=description or f"Buildstick conversion: {base_name}",
    )
    installer.write_tiles(tiles, os.path.join(pack_dir, "structures"), base_name, mapper)
    function_path = installer.write_function(tiles, os.path.join(pack_dir, "functions"), base_name)

    sb_root = installer.build_structure_block_installer((grid.width, grid.height, grid.length), tiles, base_name)
    sb_path = os.path.join(pack_dir, f"{base_name}_structure_block_installer.mcstructure")
    with open(sb_path, "wb") as f:
        f.write(nbt.dumps(sb_root, name="", little_endian=True))

    notes_path = os.path.join(pack_dir, f"{base_name}_structure_block_installer_notes.txt")
    with open(notes_path, "w", encoding="utf-8") as f:
        f.write(installer.build_setup_notes(tiles, base_name))

    return SplitResult(
        base_name=base_name,
        pack_dir=pack_dir,
        tiles=tiles,
        function_path=function_path,
        structure_block_installer_path=sb_path,
        setup_notes_path=notes_path,
    )

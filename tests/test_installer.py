import os

from buildstick import installer, nbt
from buildstick.block_mapping import BlockMapper
from buildstick.blockgrid import BlockGrid, JavaBlock
from buildstick.tiling import split_grid


def _two_tile_grid():
    palette = [JavaBlock("minecraft:air"), JavaBlock("minecraft:stone")]
    blocks = [1] * 8  # 4x1x2, all stone -> both 2x1x2 tiles are non-empty
    return BlockGrid(width=4, height=1, length=2, palette=palette, blocks=blocks)


def test_write_tiles_and_function(tmp_path):
    grid = _two_tile_grid()
    tiles = split_grid(grid, tile_size=2)
    assert len(tiles) == 2
    mapper = BlockMapper()

    structures_dir = tmp_path / "structures"
    installer.write_tiles(tiles, str(structures_dir), "myhouse", mapper)
    written = sorted(os.listdir(structures_dir / "myhouse"))
    assert written == [f"tile_{t.index[0]}_{t.index[1]}_{t.index[2]}.mcstructure" for t in
                        sorted(tiles, key=lambda t: t.index)]

    func_text = installer.build_function_lines(tiles, "myhouse")
    assert "structure load myhouse:tile_0_0_0 ~0 ~0 ~0" in func_text
    assert "structure load myhouse:tile_1_0_0 ~2 ~0 ~0" in func_text


def test_structure_block_installer_places_one_block_per_tile():
    grid = _two_tile_grid()
    tiles = split_grid(grid, tile_size=2)
    root = installer.build_structure_block_installer((grid.width, grid.height, grid.length), tiles, "myhouse")

    assert list(root["size"]) == [4, 1, 2]
    structure = root["structure"]
    layer0 = structure["block_indices"][0]
    palette = structure["palette"]["default"]["block_palette"]
    names = [e["name"] for e in palette]

    def idx(x, y, z):
        return 2 * 1 * x + 2 * y + z

    assert names[layer0[idx(0, 0, 0)]] == "minecraft:structure_block"
    assert names[layer0[idx(2, 0, 0)]] == "minecraft:structure_block"
    # every other position stays air
    assert names[layer0[idx(1, 0, 0)]] == "minecraft:air"

    position_data = structure["palette"]["default"]["block_position_data"]
    entry = position_data[str(idx(0, 0, 0))]["block_entity_data"]
    assert entry["id"] == "StructureBlock"
    assert entry["structureName"] == "myhouse:tile_0_0_0"
    assert entry["xStructureSize"] == 2


def test_setup_notes_mentions_every_tile():
    grid = _two_tile_grid()
    tiles = split_grid(grid, tile_size=2)
    notes = installer.build_setup_notes(tiles, "myhouse")
    assert "myhouse:tile_0_0_0" in notes
    assert "myhouse:tile_1_0_0" in notes


def test_write_manifest_is_valid_json(tmp_path):
    installer.write_manifest(str(tmp_path), "My Pack", "a description")
    import json

    with open(tmp_path / "manifest.json") as f:
        data = json.load(f)
    assert data["header"]["name"] == "My Pack"
    assert data["format_version"] == 2
    assert len(data["modules"]) == 1

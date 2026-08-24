import os

from buildstick import converter, nbt
from fixtures import build_schem_v2, build_legacy_schematic


PALETTE = {
    "minecraft:air": 0,
    "minecraft:stone": 1,
    "minecraft:oak_stairs[facing=east,half=bottom,waterlogged=true]": 2,
}
BLOCK_INDICES = [1, 2, 0, 0, 0, 0, 0, 0]


def test_convert_schem_end_to_end(tmp_path):
    input_path = tmp_path / "test.schem"
    output_path = tmp_path / "test.mcstructure"
    input_path.write_bytes(build_schem_v2(2, 2, 2, PALETTE, BLOCK_INDICES))

    result = converter.convert(str(input_path), str(output_path))

    assert result.grid.source_format == "sponge-schem-v2"
    assert result.split is None
    assert result.hollowed_count == 0
    assert os.path.getsize(output_path) > 0

    _, root = nbt.loads(output_path.read_bytes(), little_endian=True)
    assert list(root["size"]) == [2, 2, 2]


def test_convert_legacy_schematic_end_to_end(tmp_path):
    input_path = tmp_path / "test.schematic"
    output_path = tmp_path / "test.mcstructure"
    input_path.write_bytes(build_legacy_schematic(1, 1, 1, [1], [0]))

    result = converter.convert(str(input_path), str(output_path))
    assert result.grid.source_format == "legacy-schematic"

    _, root = nbt.loads(output_path.read_bytes(), little_endian=True)
    palette = root["structure"]["palette"]["default"]["block_palette"]
    assert palette[0]["name"] == "minecraft:stone"


def test_format_sniffing_without_extension(tmp_path):
    input_path = tmp_path / "mystery_file"
    output_path = tmp_path / "out.mcstructure"
    input_path.write_bytes(build_schem_v2(1, 1, 1, {"minecraft:dirt": 0}, [0]))

    result = converter.convert(str(input_path), str(output_path))
    assert result.grid.source_format == "sponge-schem-v2"


def test_overrides_file(tmp_path):
    input_path = tmp_path / "test.schem"
    output_path = tmp_path / "test.mcstructure"
    input_path.write_bytes(build_schem_v2(1, 1, 1, {"minecraft:special_block": 0}, [0]))

    overrides_path = tmp_path / "overrides.json"
    overrides_path.write_text('{"minecraft:special_block": {"name": "minecraft:barrel", "states": {}}}')

    result = converter.convert(str(input_path), str(output_path), overrides_path=str(overrides_path))
    _, root = nbt.loads(output_path.read_bytes(), little_endian=True)
    palette = root["structure"]["palette"]["default"]["block_palette"]
    assert palette[0]["name"] == "minecraft:barrel"


def test_convert_with_split_writes_behavior_pack(tmp_path):
    input_path = tmp_path / "big.schem"
    pack_dir = tmp_path / "out_pack"
    # 4x1x4, all stone, split into 2x2 tiles -> 4 non-empty tiles.
    palette = {"minecraft:stone": 0}
    input_path.write_bytes(build_schem_v2(4, 1, 4, palette, [0] * 16))

    result = converter.convert(str(input_path), str(pack_dir), split_tile_size=2)
    split_result = result.split

    assert split_result is not None
    assert split_result.base_name == "big"
    assert len(split_result.tiles) == 4
    assert (pack_dir / "manifest.json").exists()
    assert (pack_dir / "functions" / "big" / "build.mcfunction").exists()
    assert (pack_dir / "structures" / "big").is_dir()
    assert len(list((pack_dir / "structures" / "big").glob("*.mcstructure"))) == 4
    assert os.path.exists(split_result.structure_block_installer_path)
    assert os.path.exists(split_result.setup_notes_path)

    function_text = (pack_dir / "functions" / "big" / "build.mcfunction").read_text()
    assert "structure load big:tile_0_0_0 ~0 ~0 ~0" in function_text


def test_convert_with_hollow_carves_interior_but_keeps_surface(tmp_path):
    input_path = tmp_path / "cube.schem"
    output_path = tmp_path / "cube.mcstructure"
    # 5x5x5 solid stone cube.
    palette = {"minecraft:stone": 0}
    input_path.write_bytes(build_schem_v2(5, 5, 5, palette, [0] * 125))

    result = converter.convert(str(input_path), str(output_path), hollow_walls=True, wall_thickness=1)

    assert result.hollowed_count == 27  # 5^3 - 3^3
    assert result.grid.get(2, 2, 2).name == "minecraft:air"
    assert result.grid.get(0, 2, 2).name == "minecraft:stone"

    _, root = nbt.loads(output_path.read_bytes(), little_endian=True)
    structure = root["structure"]
    palette_names = {e["name"] for e in structure["palette"]["default"]["block_palette"]}
    assert "minecraft:air" in palette_names
    assert "minecraft:stone" in palette_names

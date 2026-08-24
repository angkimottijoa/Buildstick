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

    grid, mapper, _ = converter.convert(str(input_path), str(output_path))

    assert grid.source_format == "sponge-schem-v2"
    assert os.path.getsize(output_path) > 0

    _, root = nbt.loads(output_path.read_bytes(), little_endian=True)
    assert list(root["size"]) == [2, 2, 2]


def test_convert_legacy_schematic_end_to_end(tmp_path):
    input_path = tmp_path / "test.schematic"
    output_path = tmp_path / "test.mcstructure"
    input_path.write_bytes(build_legacy_schematic(1, 1, 1, [1], [0]))

    grid, mapper, _ = converter.convert(str(input_path), str(output_path))
    assert grid.source_format == "legacy-schematic"

    _, root = nbt.loads(output_path.read_bytes(), little_endian=True)
    palette = root["structure"]["palette"]["default"]["block_palette"]
    assert palette[0]["name"] == "minecraft:stone"


def test_format_sniffing_without_extension(tmp_path):
    input_path = tmp_path / "mystery_file"
    output_path = tmp_path / "out.mcstructure"
    input_path.write_bytes(build_schem_v2(1, 1, 1, {"minecraft:dirt": 0}, [0]))

    grid, _, _split = converter.convert(str(input_path), str(output_path))
    assert grid.source_format == "sponge-schem-v2"


def test_overrides_file(tmp_path):
    input_path = tmp_path / "test.schem"
    output_path = tmp_path / "test.mcstructure"
    input_path.write_bytes(build_schem_v2(1, 1, 1, {"minecraft:special_block": 0}, [0]))

    overrides_path = tmp_path / "overrides.json"
    overrides_path.write_text('{"minecraft:special_block": {"name": "minecraft:barrel", "states": {}}}')

    grid, mapper, _ = converter.convert(str(input_path), str(output_path), overrides_path=str(overrides_path))
    _, root = nbt.loads(output_path.read_bytes(), little_endian=True)
    palette = root["structure"]["palette"]["default"]["block_palette"]
    assert palette[0]["name"] == "minecraft:barrel"


def test_convert_with_split_writes_behavior_pack(tmp_path):
    input_path = tmp_path / "big.schem"
    pack_dir = tmp_path / "out_pack"
    # 4x1x4, all stone, split into 2x2 tiles -> 4 non-empty tiles.
    palette = {"minecraft:stone": 0}
    input_path.write_bytes(build_schem_v2(4, 1, 4, palette, [0] * 16))

    grid, mapper, split_result = converter.convert(str(input_path), str(pack_dir), split_tile_size=2)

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

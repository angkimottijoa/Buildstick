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

    grid, mapper = converter.convert(str(input_path), str(output_path))

    assert grid.source_format == "sponge-schem-v2"
    assert os.path.getsize(output_path) > 0

    _, root = nbt.loads(output_path.read_bytes(), little_endian=True)
    assert list(root["size"]) == [2, 2, 2]


def test_convert_legacy_schematic_end_to_end(tmp_path):
    input_path = tmp_path / "test.schematic"
    output_path = tmp_path / "test.mcstructure"
    input_path.write_bytes(build_legacy_schematic(1, 1, 1, [1], [0]))

    grid, mapper = converter.convert(str(input_path), str(output_path))
    assert grid.source_format == "legacy-schematic"

    _, root = nbt.loads(output_path.read_bytes(), little_endian=True)
    palette = root["structure"]["palette"]["default"]["block_palette"]
    assert palette[0]["name"] == "minecraft:stone"


def test_format_sniffing_without_extension(tmp_path):
    input_path = tmp_path / "mystery_file"
    output_path = tmp_path / "out.mcstructure"
    input_path.write_bytes(build_schem_v2(1, 1, 1, {"minecraft:dirt": 0}, [0]))

    grid, _ = converter.convert(str(input_path), str(output_path))
    assert grid.source_format == "sponge-schem-v2"


def test_overrides_file(tmp_path):
    input_path = tmp_path / "test.schem"
    output_path = tmp_path / "test.mcstructure"
    input_path.write_bytes(build_schem_v2(1, 1, 1, {"minecraft:special_block": 0}, [0]))

    overrides_path = tmp_path / "overrides.json"
    overrides_path.write_text('{"minecraft:special_block": {"name": "minecraft:barrel", "states": {}}}')

    grid, mapper = converter.convert(str(input_path), str(output_path), overrides_path=str(overrides_path))
    _, root = nbt.loads(output_path.read_bytes(), little_endian=True)
    palette = root["structure"]["palette"]["default"]["block_palette"]
    assert palette[0]["name"] == "minecraft:barrel"

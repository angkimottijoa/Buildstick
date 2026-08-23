from buildstick import legacy_schematic
from fixtures import build_legacy_schematic


def test_parse_legacy_common_blocks():
    # 2x1x2 volume; MCEdit orders Blocks/Data the same as schem's BlockData:
    # idx = (y*length + z)*width + x
    width, height, length = 2, 1, 2
    # (x=0,z=0)=stone(1,data0) (x=1,z=0)=granite(1,data1)
    # (x=0,z=1)=oak_planks(5,data0) (x=1,z=1)=birch_planks(5,data2)
    block_ids = [1, 1, 5, 5]
    block_data = [0, 1, 0, 2]
    data = build_legacy_schematic(width, height, length, block_ids, block_data)

    grid = legacy_schematic.load(data)
    assert grid.get(0, 0, 0).name == "minecraft:stone"
    assert grid.get(1, 0, 0).name == "minecraft:granite"
    assert grid.get(0, 0, 1).name == "minecraft:oak_planks"
    assert grid.get(1, 0, 1).name == "minecraft:birch_planks"


def test_parse_legacy_unresolved_id_becomes_placeholder():
    width, height, length = 1, 1, 1
    data = build_legacy_schematic(width, height, length, [255], [0])
    grid = legacy_schematic.load(data)
    block = grid.get(0, 0, 0)
    assert block.name == "buildstick:unresolved_legacy_block"
    assert block.properties["legacy_id"] == "255"

from buildstick import schem
from fixtures import build_schem_v2, build_schem_v3


PALETTE = {
    "minecraft:air": 0,
    "minecraft:stone": 1,
    "minecraft:oak_stairs[facing=east,half=bottom,waterlogged=true]": 2,
}
# Order matches idx = (y*length + z)*width + x for a 2x2x2 volume.
BLOCK_INDICES = [1, 2, 0, 0, 0, 0, 0, 0]


def test_parse_v2():
    data = build_schem_v2(2, 2, 2, PALETTE, BLOCK_INDICES)
    grid = schem.load(data)

    assert (grid.width, grid.height, grid.length) == (2, 2, 2)
    assert grid.get(0, 0, 0).name == "minecraft:stone"
    stairs = grid.get(1, 0, 0)
    assert stairs.name == "minecraft:oak_stairs"
    assert stairs.properties == {"facing": "east", "half": "bottom", "waterlogged": "true"}
    assert grid.get(0, 1, 1).name == "minecraft:air"


def test_parse_v3():
    data = build_schem_v3(2, 2, 2, PALETTE, BLOCK_INDICES)
    grid = schem.load(data)

    assert grid.get(0, 0, 0).name == "minecraft:stone"
    assert grid.get(1, 0, 0).name == "minecraft:oak_stairs"


def test_parse_blockstate_bare_name():
    block = schem.parse_blockstate("minecraft:dirt")
    assert block.name == "minecraft:dirt"
    assert block.properties == {}


def test_parse_blockstate_with_properties():
    block = schem.parse_blockstate("minecraft:redstone_wire[east=side,north=none,power=7]")
    assert block.name == "minecraft:redstone_wire"
    assert block.properties == {"east": "side", "north": "none", "power": "7"}

from buildstick import bedrock_structure, nbt
from buildstick.block_mapping import BlockMapper
from buildstick.blockgrid import BlockGrid, JavaBlock


def _make_grid():
    palette = [
        JavaBlock("minecraft:air"),
        JavaBlock("minecraft:stone"),
        JavaBlock("minecraft:oak_stairs", {"facing": "east", "half": "bottom", "waterlogged": "true"}),
    ]
    # idx = (y*length + z)*width + x for width=height=length=2
    blocks = [1, 2, 0, 0, 0, 0, 0, 0]
    return BlockGrid(width=2, height=2, length=2, palette=palette, blocks=blocks)


def test_build_and_serialize_roundtrip():
    grid = _make_grid()
    mapper = BlockMapper()
    data = bedrock_structure.dumps(grid, mapper)

    name, root = nbt.loads(data, little_endian=True)
    assert root["format_version"] == 1
    assert list(root["size"]) == [2, 2, 2]

    structure = root["structure"]
    layer0 = structure["block_indices"][0]
    layer1 = structure["block_indices"][1]
    assert len(layer0) == 8
    assert len(layer1) == 8

    block_palette = structure["palette"]["default"]["block_palette"]
    names = [entry["name"] for entry in block_palette]

    def idx_at(x, y, z):
        return 2 * 2 * x + 2 * y + z

    stone_bedrock_idx = layer0[idx_at(0, 0, 0)]
    stairs_bedrock_idx = layer0[idx_at(1, 0, 0)]
    air_bedrock_idx = layer0[idx_at(0, 1, 1)]

    assert names[stone_bedrock_idx] == "minecraft:stone"
    assert names[stairs_bedrock_idx] == "minecraft:oak_stairs"
    assert names[air_bedrock_idx] == "minecraft:air"

    stairs_entry = block_palette[stairs_bedrock_idx]
    assert stairs_entry["states"]["weirdo_direction"] == 0
    assert stairs_entry["states"]["upside_down_bit"] == 0

    # The stairs block was waterlogged, so its position should reference a
    # real palette entry (water) on the second layer instead of -1.
    water_layer_idx = layer1[idx_at(1, 0, 0)]
    assert water_layer_idx != -1
    assert names[water_layer_idx] == "minecraft:water"

    # Non-waterlogged positions must be untouched (-1) on the second layer.
    assert layer1[idx_at(0, 0, 0)] == -1


def test_palette_is_deduplicated():
    grid = _make_grid()
    mapper = BlockMapper()
    root = bedrock_structure.build(grid, mapper)
    block_palette = root["structure"]["palette"]["default"]["block_palette"]
    # air, stone, oak_stairs, water = 4 distinct entries even though air
    # appears 6 times in the grid.
    assert len(block_palette) == 4


def test_oversized_structure_is_rejected():
    # width*height*length exceeds MAX_STRUCTURE_VOLUME without actually
    # allocating that many blocks (JavaBlock/blocks list stay tiny).
    grid = BlockGrid(width=100_000, height=100_000, length=100_000, palette=[JavaBlock("minecraft:air")], blocks=[0])
    mapper = BlockMapper()
    try:
        bedrock_structure.build(grid, mapper)
        assert False, "expected ValueError"
    except ValueError:
        pass

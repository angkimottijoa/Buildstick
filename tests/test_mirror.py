from buildstick.blockgrid import BlockGrid, JavaBlock, mirror_grid


def _asymmetric_grid():
    # 3x1x1: stone, dirt, air along X so mirroring is easy to verify.
    palette = [JavaBlock("minecraft:stone"), JavaBlock("minecraft:dirt"), JavaBlock("minecraft:air")]
    blocks = [0, 1, 2]
    return BlockGrid(width=3, height=1, length=1, palette=palette, blocks=blocks)


def test_mirror_x_flips_order():
    grid = _asymmetric_grid()
    mirrored = mirror_grid(grid, axis="x")
    assert mirrored.get(0, 0, 0).name == "minecraft:air"
    assert mirrored.get(1, 0, 0).name == "minecraft:dirt"
    assert mirrored.get(2, 0, 0).name == "minecraft:stone"
    # original untouched
    assert grid.get(0, 0, 0).name == "minecraft:stone"


def test_mirror_z_flips_order():
    palette = [JavaBlock("minecraft:stone"), JavaBlock("minecraft:dirt"), JavaBlock("minecraft:air")]
    blocks = [0, 1, 2]  # along z: idx = (y*length+z)*width+x, width=1 -> z-major here
    grid = BlockGrid(width=1, height=1, length=3, palette=palette, blocks=blocks)
    mirrored = mirror_grid(grid, axis="z")
    assert mirrored.get(0, 0, 0).name == "minecraft:air"
    assert mirrored.get(0, 0, 2).name == "minecraft:stone"


def test_mirror_rejects_bad_axis():
    import pytest

    with pytest.raises(ValueError):
        mirror_grid(_asymmetric_grid(), axis="y")

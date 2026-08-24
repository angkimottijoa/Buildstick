from buildstick.blockgrid import BlockGrid, JavaBlock
from buildstick.tiling import split_grid


def _grid_4x1x4_checkerboard():
    # 4x1x4 grid; stone at even (x+z), air at odd. idx = (y*4+z)*4+x
    palette = [JavaBlock("minecraft:air"), JavaBlock("minecraft:stone")]
    blocks = [0] * 16
    for z in range(4):
        for x in range(4):
            idx = z * 4 + x
            blocks[idx] = 1 if (x + z) % 2 == 0 else 0
    return BlockGrid(width=4, height=1, length=4, palette=palette, blocks=blocks)


def test_split_into_four_quadrants():
    grid = _grid_4x1x4_checkerboard()
    tiles = split_grid(grid, tile_size=2)
    # All 4 quadrants contain at least one stone block (checkerboard), so
    # all 4 should survive.
    assert len(tiles) == 4
    offsets = {t.offset for t in tiles}
    assert offsets == {(0, 0, 0), (2, 0, 0), (0, 0, 2), (2, 0, 2)}
    for t in tiles:
        assert (t.grid.width, t.grid.height, t.grid.length) == (2, 1, 2)


def test_all_air_tiles_are_skipped():
    palette = [JavaBlock("minecraft:air"), JavaBlock("minecraft:stone")]
    blocks = [0] * 16
    blocks[0] = 1  # a single stone block at (x=0,y=0,z=0)
    grid = BlockGrid(width=4, height=1, length=4, palette=palette, blocks=blocks)

    tiles = split_grid(grid, tile_size=2)
    assert len(tiles) == 1
    assert tiles[0].offset == (0, 0, 0)


def test_tile_content_matches_source():
    grid = _grid_4x1x4_checkerboard()
    tiles = split_grid(grid, tile_size=2)
    by_offset = {t.offset: t for t in tiles}
    tile = by_offset[(2, 0, 2)]
    # Original (x=2,z=2) -> stone (even sum); local (0,0) in this tile.
    assert tile.grid.get(0, 0, 0).name == "minecraft:stone"


def test_uneven_split_last_tile_is_smaller():
    palette = [JavaBlock("minecraft:stone")]
    blocks = [0] * (5 * 1 * 5)
    grid = BlockGrid(width=5, height=1, length=5, palette=palette, blocks=blocks)
    tiles = split_grid(grid, tile_size=3)
    sizes = {t.offset: (t.grid.width, t.grid.length) for t in tiles}
    assert sizes[(0, 0, 0)] == (3, 3)
    assert sizes[(3, 0, 0)] == (2, 3)
    assert sizes[(0, 0, 3)] == (3, 2)
    assert sizes[(3, 0, 3)] == (2, 2)

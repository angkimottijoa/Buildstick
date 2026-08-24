import pytest

from buildstick.blockgrid import BlockGrid, JavaBlock
from buildstick.hollow import hollow_grid, layered_shell


def _solid_cube(size, name="minecraft:stone"):
    palette = [JavaBlock(name)]
    blocks = [0] * (size ** 3)
    return BlockGrid(width=size, height=size, length=size, palette=palette, blocks=blocks)


def test_thickness_1_hollows_everything_but_the_outer_face():
    grid = _solid_cube(5)
    result = hollow_grid(grid, wall_thickness=1)
    out = result.grid

    # Outer face (any coordinate 0 or 4) must stay solid, unbroken.
    for x, y, z in [(0, 2, 2), (4, 2, 2), (2, 0, 2), (2, 4, 2), (2, 2, 0), (2, 2, 4), (0, 0, 0), (4, 4, 4)]:
        assert out.get(x, y, z).name == "minecraft:stone"

    # One step in from any face is already "interior" at thickness 1.
    assert out.get(1, 2, 2).name == "minecraft:air"
    assert out.get(2, 2, 2).name == "minecraft:air"

    # 5^3 - 3^3 = 98 shell blocks kept -> 27 hollowed out.
    assert result.hollowed_count == 27


def test_thickness_2_only_hollows_the_dead_center():
    grid = _solid_cube(5)
    result = hollow_grid(grid, wall_thickness=2)
    out = result.grid

    assert out.get(2, 2, 2).name == "minecraft:air"
    assert result.hollowed_count == 1

    # Everything one step in from a face must survive at thickness 2.
    for x, y, z in [(1, 2, 2), (3, 2, 2), (2, 1, 2), (2, 3, 2), (2, 2, 1), (2, 2, 3)]:
        assert out.get(x, y, z).name == "minecraft:stone"


def test_preexisting_interior_air_pocket_protects_its_own_walls():
    grid = _solid_cube(7)
    # Carve a single air pocket in the middle before hollowing.
    grid.palette.append(JavaBlock("minecraft:air"))
    air_idx = len(grid.palette) - 1
    grid.blocks[grid.index(3, 3, 3)] = air_idx

    result = hollow_grid(grid, wall_thickness=1)
    out = result.grid

    # The pocket itself, and its immediate neighbors, must stay exactly as
    # they were: air pocket unchanged, walls around it kept solid because
    # they're within 1 block of that air.
    assert out.get(3, 3, 3).name == "minecraft:air"
    for x, y, z in [(2, 3, 3), (4, 3, 3), (3, 2, 3), (3, 4, 3), (3, 3, 2), (3, 3, 4)]:
        assert out.get(x, y, z).name == "minecraft:stone"


def test_air_blocks_are_never_touched():
    grid = _solid_cube(3)
    grid.palette.append(JavaBlock("minecraft:air"))
    grid.blocks[grid.index(1, 1, 1)] = 1
    result = hollow_grid(grid, wall_thickness=1)
    assert result.grid.get(1, 1, 1).name == "minecraft:air"
    assert result.hollowed_count == 0  # nothing else qualifies as interior in a 3^3 cube at thickness 1


def test_rejects_non_positive_thickness():
    grid = _solid_cube(3)
    with pytest.raises(ValueError):
        hollow_grid(grid, wall_thickness=0)


def test_layered_shell_two_materials():
    grid = _solid_cube(5)
    out = layered_shell(grid, ["minecraft:cyan_stained_glass", "minecraft:gray_stained_glass_pane"])

    # Outer face (touches air/outside directly) -> layer 0 material.
    assert out.get(0, 2, 2).name == "minecraft:cyan_stained_glass"
    # One step in -> layer 1 material.
    assert out.get(1, 2, 2).name == "minecraft:gray_stained_glass_pane"
    # Two steps in (the old dead center) is beyond both layers -> air.
    assert out.get(2, 2, 2).name == "minecraft:air"


def test_layered_shell_single_material_matches_hollow_thickness_1():
    grid = _solid_cube(5)
    out = layered_shell(grid, ["minecraft:stone"])
    hollowed = hollow_grid(grid, wall_thickness=1).grid
    for x in range(5):
        for y in range(5):
            for z in range(5):
                expected = "minecraft:air" if hollowed.get(x, y, z).name == "minecraft:air" else "minecraft:stone"
                assert out.get(x, y, z).name == expected


def test_layered_shell_rejects_empty_layers():
    import pytest

    with pytest.raises(ValueError):
        layered_shell(_solid_cube(3), [])


def test_preserves_metadata():
    grid = _solid_cube(3)
    grid.source_format = "sponge-schem-v2"
    grid.block_entities = [{"Id": "minecraft:chest"}]
    result = hollow_grid(grid, wall_thickness=1)
    assert result.grid.source_format == "sponge-schem-v2"
    assert result.grid.block_entities == [{"Id": "minecraft:chest"}]

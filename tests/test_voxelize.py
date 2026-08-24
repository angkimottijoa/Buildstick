from buildstick.objmesh import Mesh
from buildstick.voxelize import fill_interior, voxelize_surface, voxels_to_block_grid


def _cube_mesh(size=4.0):
    v = [
        (0, 0, 0), (size, 0, 0), (size, size, 0), (0, size, 0),
        (0, 0, size), (size, 0, size), (size, size, size), (0, size, size),
    ]
    tris = [
        (0, 1, 2), (0, 2, 3),  # bottom z=0
        (4, 5, 6), (4, 6, 7),  # top z=size
        (0, 1, 5), (0, 5, 4),  # front y=0
        (3, 2, 6), (3, 6, 7),  # back y=size
        (0, 3, 7), (0, 7, 4),  # left x=0
        (1, 2, 6), (1, 6, 5),  # right x=size
    ]
    return Mesh(vertices=v, triangles=tris)


def test_surface_voxelization_fills_shell_but_not_interior():
    mesh = _cube_mesh(4.0)
    filled, size = voxelize_surface(mesh, resolution=4)
    assert size == (4, 4, 4)

    def get(x, y, z):
        return filled[(y * 4 + z) * 4 + x]

    # Every face, including the ones lying exactly on the max bound, must
    # be filled -- this is the "vertex exactly on the boundary" edge case.
    for x in range(4):
        for y in range(4):
            for z in range(4):
                on_boundary = x in (0, 3) or y in (0, 3) or z in (0, 3)
                if on_boundary:
                    assert get(x, y, z) == 1, f"boundary voxel ({x},{y},{z}) should be filled"

    # The 2x2x2 core strictly inside the shell must still be empty.
    for x in (1, 2):
        for y in (1, 2):
            for z in (1, 2):
                assert get(x, y, z) == 0, f"interior voxel ({x},{y},{z}) should be empty before fill"


def test_fill_interior_seals_the_core():
    mesh = _cube_mesh(4.0)
    filled, size = voxelize_surface(mesh, resolution=4)
    filled_count = fill_interior(filled, size)
    assert filled_count == 8  # the 2x2x2 core

    def get(x, y, z):
        return filled[(y * 4 + z) * 4 + x]

    for x in (1, 2):
        for y in (1, 2):
            for z in (1, 2):
                assert get(x, y, z) == 1


def test_voxels_to_block_grid():
    mesh = _cube_mesh(2.0)
    filled, size = voxelize_surface(mesh, resolution=2)
    grid = voxels_to_block_grid(filled, size, "minecraft:stone")
    assert (grid.width, grid.height, grid.length) == size
    assert grid.source_format == "obj-voxelized"
    # every voxel in a 2x2x2 grid is on the boundary, so all should be stone
    for x in range(2):
        for y in range(2):
            for z in range(2):
                assert grid.get(x, y, z).name == "minecraft:stone"


def test_rejects_empty_mesh():
    import pytest

    with pytest.raises(ValueError):
        voxelize_surface(Mesh(), resolution=10)

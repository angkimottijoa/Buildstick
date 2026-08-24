"""Turns a triangle :class:`~buildstick.objmesh.Mesh` into a Minecraft
:class:`~buildstick.blockgrid.BlockGrid` by voxelizing it.

Surface voxelization works by densely sampling every triangle (in
barycentric coordinates) at a spacing tighter than one voxel, so every
voxel a triangle passes through gets marked. This is a practical,
easy-to-verify approach rather than an exact triangle/box rasterizer; for
the kind of everyday meshes this tool targets it does not leave gaps, but
it is not a formal geometric guarantee the way :mod:`hollow`'s BFS is.

Optionally, the enclosed interior can be filled solid: a flood fill from
the grid's boundary through unfilled voxels finds everything reachable
from "outside", and whatever is left over (unfilled, unreachable) must be
sealed inside the surface, so it gets filled in too.
"""
from __future__ import annotations

import math
from collections import deque
from typing import List, Tuple

from .blockgrid import BlockGrid, JavaBlock
from .objmesh import Mesh

_NEIGHBOR_OFFSETS = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def voxelize_surface(
    mesh: Mesh, resolution: int, samples_per_voxel: float = 3.0
) -> Tuple[bytearray, Tuple[int, int, int]]:
    """Rasterize ``mesh``'s surface into a boolean voxel grid.

    ``resolution`` is the voxel count along the mesh's largest dimension;
    the other two dimensions are scaled to keep the model's proportions.
    Returns ``(filled, (size_x, size_y, size_z))`` where ``filled`` is a
    flat bytearray indexed as ``(y * size_z + z) * size_x + x``.
    """
    if resolution < 1:
        raise ValueError("resolution must be >= 1")
    if not mesh.triangles:
        raise ValueError("Mesh has no faces to voxelize")

    (minx, miny, minz), (maxx, maxy, maxz) = mesh.bounds()
    extent = max(maxx - minx, maxy - miny, maxz - minz)
    if extent <= 0:
        raise ValueError("Mesh has zero size")
    voxel_size = extent / resolution

    size_x = max(1, math.ceil((maxx - minx) / voxel_size))
    size_y = max(1, math.ceil((maxy - miny) / voxel_size))
    size_z = max(1, math.ceil((maxz - minz) / voxel_size))
    filled = bytearray(size_x * size_y * size_z)

    def idx(x: int, y: int, z: int) -> int:
        return (y * size_z + z) * size_x + x

    def to_voxel(v: Tuple[float, float, float]) -> Tuple[float, float, float]:
        return ((v[0] - minx) / voxel_size, (v[1] - miny) / voxel_size, (v[2] - minz) / voxel_size)

    def mark(vx: float, vy: float, vz: float) -> None:
        # Clamp rather than drop: a vertex sitting exactly on the mesh's
        # max bound maps to voxel index == size (one past the last valid
        # index) purely from float arithmetic, and whole faces can lie
        # exactly on that bound (e.g. an axis-aligned box) -- dropping
        # those samples would silently punch a hole in that face.
        x = min(max(int(vx), 0), size_x - 1)
        y = min(max(int(vy), 0), size_y - 1)
        z = min(max(int(vz), 0), size_z - 1)
        filled[idx(x, y, z)] = 1

    verts_v = [to_voxel(v) for v in mesh.vertices]

    for i0, i1, i2 in mesh.triangles:
        p0, p1, p2 = verts_v[i0], verts_v[i1], verts_v[i2]
        e0 = math.dist(p0, p1)
        e1 = math.dist(p1, p2)
        e2 = math.dist(p2, p0)
        n = max(1, math.ceil(max(e0, e1, e2) * samples_per_voxel))
        for i in range(n + 1):
            a = i / n
            for j in range(n + 1 - i):
                b = j / n
                c = 1.0 - a - b
                mark(
                    c * p0[0] + a * p1[0] + b * p2[0],
                    c * p0[1] + a * p1[1] + b * p2[1],
                    c * p0[2] + a * p1[2] + b * p2[2],
                )

    return filled, (size_x, size_y, size_z)


def fill_interior(filled: bytearray, size: Tuple[int, int, int]) -> int:
    """Flood-fill "outside" from the grid boundary, then fill everything
    else that's still empty (i.e. sealed inside the shell). Mutates
    ``filled`` in place; returns the number of voxels filled in."""
    sx, sy, sz = size

    def idx(x: int, y: int, z: int) -> int:
        return (y * sz + z) * sx + x

    outside = bytearray(sx * sy * sz)
    queue: deque = deque()

    for y in (0, sy - 1):
        for z in range(sz):
            for x in range(sx):
                i = idx(x, y, z)
                if not filled[i] and not outside[i]:
                    outside[i] = 1
                    queue.append((x, y, z))
    for z in (0, sz - 1):
        for y in range(sy):
            for x in range(sx):
                i = idx(x, y, z)
                if not filled[i] and not outside[i]:
                    outside[i] = 1
                    queue.append((x, y, z))
    for x in (0, sx - 1):
        for y in range(sy):
            for z in range(sz):
                i = idx(x, y, z)
                if not filled[i] and not outside[i]:
                    outside[i] = 1
                    queue.append((x, y, z))

    while queue:
        x, y, z = queue.popleft()
        for dx, dy, dz in _NEIGHBOR_OFFSETS:
            nx, ny, nz = x + dx, y + dy, z + dz
            if 0 <= nx < sx and 0 <= ny < sy and 0 <= nz < sz:
                ni = idx(nx, ny, nz)
                if not filled[ni] and not outside[ni]:
                    outside[ni] = 1
                    queue.append((nx, ny, nz))

    filled_count = 0
    for i in range(sx * sy * sz):
        if not filled[i] and not outside[i]:
            filled[i] = 1
            filled_count += 1
    return filled_count


def voxels_to_block_grid(filled: bytearray, size: Tuple[int, int, int], block_name: str) -> BlockGrid:
    sx, sy, sz = size
    palette = [JavaBlock("minecraft:air"), JavaBlock(block_name)]
    blocks: List[int] = [1 if b else 0 for b in filled]
    return BlockGrid(width=sx, height=sy, length=sz, palette=palette, blocks=blocks, source_format="obj-voxelized")

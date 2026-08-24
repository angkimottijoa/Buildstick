"""Minimal Wavefront .obj parser.

Only vertex positions (``v``) and faces (``f``) are read -- normals,
texture coordinates, and materials are ignored, since none of that carries
over into a Minecraft structure anyway. Faces with more than 3 vertices are
fan-triangulated.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Tuple

Vec3 = Tuple[float, float, float]


@dataclass
class Mesh:
    vertices: List[Vec3] = field(default_factory=list)
    triangles: List[Tuple[int, int, int]] = field(default_factory=list)

    def bounds(self) -> Tuple[Vec3, Vec3]:
        xs = [v[0] for v in self.vertices]
        ys = [v[1] for v in self.vertices]
        zs = [v[2] for v in self.vertices]
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def _remap_axes(x: float, y: float, z: float, up_axis: str) -> Vec3:
    """Reorient source coordinates so the result is (x, y=up, z)."""
    if up_axis == "z":
        return (x, z, y)
    if up_axis == "-y":
        return (x, -y, z)
    if up_axis == "-z":
        return (x, -z, y)
    return (x, y, z)  # up_axis == "y" (OBJ's own convention)


def _face_vertex_index(token: str, vertex_count: int) -> int:
    raw = token.split("/")[0]
    vi = int(raw)
    if vi < 0:
        vi = vertex_count + vi + 1
    return vi - 1  # OBJ indices are 1-based


def load_obj(path: str, up_axis: str = "z") -> Mesh:
    mesh = Mesh()
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("v ") or line.startswith("v\t"):
                parts = line.split()
                x, y, z = float(parts[1]), float(parts[2]), float(parts[3])
                mesh.vertices.append(_remap_axes(x, y, z, up_axis))
            elif line.startswith("f ") or line.startswith("f\t"):
                tokens = line.split()[1:]
                indices = [_face_vertex_index(t, len(mesh.vertices)) for t in tokens]
                for i in range(1, len(indices) - 1):
                    mesh.triangles.append((indices[0], indices[i], indices[i + 1]))
    return mesh

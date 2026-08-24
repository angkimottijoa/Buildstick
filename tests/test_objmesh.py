from buildstick.objmesh import load_obj


def test_load_simple_triangle(tmp_path):
    obj_path = tmp_path / "tri.obj"
    obj_path.write_text("v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n")
    mesh = load_obj(str(obj_path), up_axis="y")
    assert mesh.vertices == [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)]
    assert mesh.triangles == [(0, 1, 2)]


def test_quad_face_is_fan_triangulated(tmp_path):
    obj_path = tmp_path / "quad.obj"
    obj_path.write_text("v 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nf 1 2 3 4\n")
    mesh = load_obj(str(obj_path), up_axis="y")
    assert mesh.triangles == [(0, 1, 2), (0, 2, 3)]


def test_negative_relative_indices(tmp_path):
    obj_path = tmp_path / "neg.obj"
    obj_path.write_text("v 0 0 0\nv 1 0 0\nv 0 1 0\nf -3 -2 -1\n")
    mesh = load_obj(str(obj_path), up_axis="y")
    assert mesh.triangles == [(0, 1, 2)]


def test_up_axis_z_swaps_y_and_z(tmp_path):
    obj_path = tmp_path / "up_z.obj"
    obj_path.write_text("v 1 2 3\nv 0 0 0\nv 0 0 0\nf 1 2 3\n")
    mesh = load_obj(str(obj_path), up_axis="z")
    # source (x=1, y=2, z=3) with z-up becomes (x=1, y=3, z=2)
    assert mesh.vertices[0] == (1.0, 3.0, 2.0)


def test_bounds():
    from buildstick.objmesh import Mesh

    mesh = Mesh(vertices=[(0, 0, 0), (2, 5, -1), (1, 1, 1)], triangles=[(0, 1, 2)])
    lo, hi = mesh.bounds()
    assert lo == (0, 0, -1)
    assert hi == (2, 5, 1)

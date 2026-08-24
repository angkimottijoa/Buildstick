import math

import pytest

from buildstick.blockgrid import BlockGrid, JavaBlock
from buildstick.facade import FacadeContext, FacadeSpec, paint


def _solid_box(w, h, l, name="minecraft:stone"):
    palette = [JavaBlock(name)]
    return BlockGrid(width=w, height=h, length=l, palette=palette, blocks=[0] * (w * h * l))


def _cylinder(radius=10, height=20, name="minecraft:stone"):
    """A solid cylinder centred in its bounding box."""
    size = radius * 2 + 3
    palette = [JavaBlock("minecraft:air"), JavaBlock(name)]
    blocks = [0] * (size * height * size)
    c = (size - 1) / 2.0
    for y in range(height):
        for z in range(size):
            for x in range(size):
                if math.hypot(x - c, z - c) <= radius:
                    blocks[(y * size + z) * size + x] = 1
    return BlockGrid(width=size, height=height, length=size, palette=palette, blocks=blocks)


def _names(grid):
    return {b.name for b in grid.palette}


def test_shell_only_interior_becomes_air():
    grid = _solid_box(7, 7, 7)
    ctx = FacadeContext(grid)
    out = paint(ctx, FacadeSpec(glass="minecraft:glass", truss="minecraft:stone"))
    # dead centre is 3 steps from any face -> hollowed
    assert out.get(3, 3, 3).name == "minecraft:air"
    # a face voxel is part of the shell -> glass or truss, never air
    assert out.get(0, 3, 3).name != "minecraft:air"


def test_inner_layer_is_applied():
    grid = _solid_box(9, 9, 9)
    ctx = FacadeContext(grid)
    out = paint(ctx, FacadeSpec(inner="minecraft:gray_stained_glass_pane"))
    # one step in from a face
    assert out.get(1, 4, 4).name == "minecraft:gray_stained_glass_pane"
    # two steps in is deeper than the 2-layer shell -> air
    assert out.get(2, 4, 4).name == "minecraft:air"


def test_ground_layer_overrides_pattern():
    grid = _solid_box(9, 5, 9)
    ctx = FacadeContext(grid)
    out = paint(ctx, FacadeSpec(ground="minecraft:smooth_stone"))
    for x in range(9):
        for z in range(9):
            assert out.get(x, 0, z).name == "minecraft:smooth_stone"


def test_pattern_produces_both_glass_and_truss():
    grid = _cylinder(radius=20, height=60)
    ctx = FacadeContext(grid)
    out = paint(ctx, FacadeSpec(bays_around=12, row_height=10.0, thickness=0.5))
    counts = {}
    for p in out.blocks:
        n = out.palette[p].name
        counts[n] = counts.get(n, 0) + 1
    assert counts.get("minecraft:cyan_stained_glass", 0) > 0
    assert counts.get("minecraft:iron_bars", 0) > 0
    # A thin diagrid must leave far more glass than truss.
    assert counts["minecraft:cyan_stained_glass"] > counts["minecraft:iron_bars"]


def test_pattern_wraps_seamlessly_across_the_angle_discontinuity():
    """atan2 jumps from +pi to -pi along one side. Because fU counts an
    integer number of bays around, the pattern must not break there."""
    from buildstick.facade import _line_hit

    spec = FacadeSpec(bays_around=20, row_height=8.0, thickness=0.6)
    r = 25.0
    for y in range(0, 60):
        fv = y / spec.row_height
        # Two angles either side of the +/-pi seam, a hair apart.
        eps = 1e-7
        fu_a = ((math.pi - eps) / (2 * math.pi)) * spec.bays_around
        fu_b = ((-math.pi + eps) / (2 * math.pi)) * spec.bays_around
        assert _line_hit(fu_a, fv, r, spec) == _line_hit(fu_b, fv, r, spec)


def test_horizontals_toggle_changes_the_pattern():
    grid = _cylinder(radius=20, height=60)
    ctx = FacadeContext(grid)
    tri = paint(ctx, FacadeSpec(bays_around=12, row_height=10.0, horizontals=True))
    dia = paint(ctx, FacadeSpec(bays_around=12, row_height=10.0, horizontals=False))

    def truss_count(g):
        return sum(1 for p in g.blocks if g.palette[p].name == "minecraft:iron_bars")

    # Adding the horizontal family can only add truss blocks.
    assert truss_count(tri) > truss_count(dia)


def test_core_ratio_marks_inner_surfaces():
    # A hollow tube: its inner wall is close to the axis, outer wall far.
    size, height, r_out, r_in = 41, 10, 18, 8
    palette = [JavaBlock("minecraft:air"), JavaBlock("minecraft:stone")]
    blocks = [0] * (size * height * size)
    c = (size - 1) / 2.0
    for y in range(height):
        for z in range(size):
            for x in range(size):
                r = math.hypot(x - c, z - c)
                if r_in <= r <= r_out:
                    blocks[(y * size + z) * size + x] = 1
    grid = BlockGrid(width=size, height=height, length=size, palette=palette, blocks=blocks)

    ctx = FacadeContext(grid)
    out = paint(ctx, FacadeSpec(core="minecraft:polished_deepslate", core_ratio=0.7))
    assert "minecraft:polished_deepslate" in _names(out)

    mid = height // 2
    ci = int(round(c))
    # Walk outward along +x from the axis and find the first solid block:
    # that is the inner (core-facing) wall, so it must be core material.
    for dx in range(0, size - ci):
        b = out.get(ci + dx, mid, ci)
        if b.name != "minecraft:air":
            assert b.name == "minecraft:polished_deepslate"
            break


def test_axis_ignores_the_ground_plate():
    """A wide plate at y=0 plus a narrow tower offset from centre: the axis
    must follow the tower, not the plate."""
    w = l = 41
    h = 12
    palette = [JavaBlock("minecraft:air"), JavaBlock("minecraft:stone")]
    blocks = [0] * (w * h * l)
    for z in range(l):
        for x in range(w):
            blocks[(0 * l + z) * w + x] = 1          # full-width plate at y=0
    for y in range(1, h):                             # tower near x=10, z=10
        for z in range(8, 13):
            for x in range(8, 13):
                blocks[(y * l + z) * w + x] = 1
    grid = BlockGrid(width=w, height=h, length=l, palette=palette, blocks=blocks)

    ctx = FacadeContext(grid)
    assert ctx.axis[0] == pytest.approx(10.0, abs=0.5)
    assert ctx.axis[1] == pytest.approx(10.0, abs=0.5)


def test_deck_material_covers_up_and_down_facing_faces():
    """A thick slab: its top/bottom faces are deck, its side rim is wall.

    The slab has to be more than one block thick for the rim to read as a
    wall -- in a one-block slab even the edge has more sky above and below
    it than open space to the side, so it is genuinely deck.
    """
    w = l = 21
    h = 9
    palette = [JavaBlock("minecraft:air"), JavaBlock("minecraft:stone")]
    blocks = [0] * (w * h * l)
    for y in (3, 4, 5):
        for z in range(l):
            for x in range(w):
                blocks[(y * l + z) * w + x] = 1
    grid = BlockGrid(width=w, height=h, length=l, palette=palette, blocks=blocks)

    ctx = FacadeContext(grid)
    out = paint(ctx, FacadeSpec(deck="minecraft:smooth_stone", bays_around=8, row_height=6.0))

    # Top and bottom faces point up/down -> deck.
    assert out.get(10, 3, 10).name == "minecraft:smooth_stone"
    assert out.get(10, 5, 10).name == "minecraft:smooth_stone"
    # The middle of the rim faces sideways -> curtain wall.
    rim = out.get(0, 4, 10).name
    assert rim in ("minecraft:cyan_stained_glass", "minecraft:iron_bars")


def test_deck_is_optional():
    grid = _solid_box(9, 9, 9)
    ctx = FacadeContext(grid)
    out = paint(ctx, FacadeSpec())
    assert "minecraft:smooth_stone" not in _names(out)


def _tube(size=41, height=40, r_out=18, r_in=8):
    palette = [JavaBlock("minecraft:air"), JavaBlock("minecraft:stone")]
    blocks = [0] * (size * height * size)
    c = (size - 1) / 2.0
    for y in range(height):
        for z in range(size):
            for x in range(size):
                if r_in <= math.hypot(x - c, z - c) <= r_out:
                    blocks[(y * size + z) * size + x] = 1
    return BlockGrid(width=size, height=height, length=size, palette=palette, blocks=blocks)


def _first_solid_outward(grid, y):
    """Walk out from the axis and return the first non-air block: the
    core-facing inner wall."""
    c = (grid.width - 1) // 2
    for dx in range(grid.width - c):
        b = grid.get(c + dx, y, c)
        if b.name != "minecraft:air":
            return b.name
    return None


def test_core_splits_into_upper_and_lower_materials():
    grid = _tube(height=40)
    ctx = FacadeContext(grid)
    out = paint(ctx, FacadeSpec(
        core="minecraft:gray_stained_glass",
        core_lower="minecraft:black_stained_glass",
        core_split_ratio=0.75,
        core_ratio=0.7,
    ))
    # 0.75 * 40 = row 30: above it the crown material, below it the dark one.
    assert _first_solid_outward(out, 35) == "minecraft:gray_stained_glass"
    assert _first_solid_outward(out, 10) == "minecraft:black_stained_glass"


def test_lower_core_gets_floor_lines():
    grid = _tube(height=40)
    ctx = FacadeContext(grid)
    out = paint(ctx, FacadeSpec(
        core="minecraft:gray_stained_glass",
        core_lower="minecraft:black_stained_glass",
        core_floor="minecraft:light_gray_concrete",
        core_floor_pitch=6.0,
        core_split_ratio=0.75,
        core_ratio=0.7,
        thickness=0.5,
    ))
    seen = {_first_solid_outward(out, y) for y in range(2, 30)}
    assert "minecraft:light_gray_concrete" in seen   # floor lines present
    assert "minecraft:black_stained_glass" in seen   # glazing between them
    # y=12 is a multiple of the 6-block pitch -> a floor line.
    assert _first_solid_outward(out, 12) == "minecraft:light_gray_concrete"
    # y=15 sits between two lines -> glazing.
    assert _first_solid_outward(out, 15) == "minecraft:black_stained_glass"


def test_cladding_hangs_outside_the_wall_facing_outward():
    """On a cylinder the cladding must sit in the air ring just outside the
    glass, and each piece must face away from the axis so that an open
    trapdoor lies flush against the wall."""
    grid = _cylinder(radius=14, height=30)
    ctx = FacadeContext(grid)
    out = paint(ctx, FacadeSpec(clad="minecraft:iron_trapdoor",
                                bays_around=10, row_height=10.0))

    clad = [(i, b) for i, b in enumerate(out.blocks)
            if out.palette[b].name == "minecraft:iron_trapdoor"]
    assert clad, "no cladding was placed"

    c = (out.width - 1) / 2.0
    for i, b in clad:
        x = i % out.width
        y = i // (out.width * out.length)
        z = (i // out.width) % out.length
        props = out.palette[b].properties
        assert props["open"] == "true"

        # The cell it occupies was empty in the source geometry.
        assert ctx.is_air[i]

        # It faces away from the axis: stepping one more block along the
        # facing direction must not move closer to the centre.
        step = {"east": (1, 0), "west": (-1, 0), "south": (0, 1), "north": (0, -1)}[props["facing"]]
        here = math.hypot(x - c, z - c)
        beyond = math.hypot(x + step[0] - c, z + step[1] - c)
        assert beyond > here, f"cladding at {(x, y, z)} faces inward"


def test_cladding_leaves_the_glass_wall_unbroken():
    grid = _cylinder(radius=14, height=30)
    ctx = FacadeContext(grid)
    plain = paint(ctx, FacadeSpec(bays_around=10, row_height=10.0))
    clad = paint(ctx, FacadeSpec(clad="minecraft:iron_trapdoor",
                                 bays_around=10, row_height=10.0))

    # Without cladding the pattern eats into the wall as iron bars; with it
    # the wall is pure glass and the pattern lives outside instead.
    assert any(clad.palette[b].name == "minecraft:cyan_stained_glass" for b in clad.blocks)
    assert not any(clad.palette[b].name == "minecraft:iron_bars" for b in clad.blocks)
    assert any(plain.palette[b].name == "minecraft:iron_bars" for b in plain.blocks)

    def glass_count(g):
        return sum(1 for b in g.blocks if g.palette[b].name == "minecraft:cyan_stained_glass")

    assert glass_count(clad) > glass_count(plain)


def test_cladding_never_overwrites_solid_blocks():
    grid = _cylinder(radius=14, height=30)
    ctx = FacadeContext(grid)
    out = paint(ctx, FacadeSpec(clad="minecraft:iron_trapdoor",
                                bays_around=10, row_height=10.0))
    for i, b in enumerate(out.blocks):
        if out.palette[b].name == "minecraft:iron_trapdoor":
            assert ctx.is_air[i], "cladding replaced a solid voxel"

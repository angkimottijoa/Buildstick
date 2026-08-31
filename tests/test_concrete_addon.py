import json
import zipfile

from buildstick.concrete_addon import build_color_list, generate_addon, package_mcaddon
from buildstick.concrete_palette import generate_palette
from buildstick.png_writer import encode_png


def test_generate_palette_count_and_uniqueness():
    colors = generate_palette(100)
    assert len(colors) == 100
    assert len(set(colors)) == 100
    for r, g, b in colors:
        assert 0 <= r <= 255 and 0 <= g <= 255 and 0 <= b <= 255


def test_generate_palette_handles_non_round_counts():
    for count in (1, 7, 37, 100):
        colors = generate_palette(count)
        assert len(colors) == count


def test_build_color_list_ids_and_hex():
    colors = build_color_list(5, "buildstick")
    ids = [c.block_id for c in colors]
    assert ids == [
        "buildstick:concrete_1",
        "buildstick:concrete_2",
        "buildstick:concrete_3",
        "buildstick:concrete_4",
        "buildstick:concrete_5",
    ]
    for c in colors:
        assert c.hex.startswith("#") and len(c.hex) == 7


def test_build_color_list_pads_suffix_width():
    colors = build_color_list(100, "buildstick")
    assert colors[0].id_suffix == "001"
    assert colors[99].block_id == "buildstick:concrete_100"


def test_encode_png_header_and_dimensions():
    data = encode_png(16, 16, lambda x, y: (10, 20, 30))
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    import struct

    width, height = struct.unpack(">II", data[16:24])
    assert (width, height) == (16, 16)


def test_generate_addon_writes_matching_pack_pair(tmp_path):
    result = generate_addon(tmp_path, count=12, namespace="testns")
    assert len(result.colors) == 12

    bp_manifest = json.loads((result.bp_dir / "manifest.json").read_text(encoding="utf-8"))
    rp_manifest = json.loads((result.rp_dir / "manifest.json").read_text(encoding="utf-8"))

    # BP and RP must reference each other's header uuid as a dependency.
    assert bp_manifest["dependencies"][0]["uuid"] == rp_manifest["header"]["uuid"]
    assert rp_manifest["dependencies"][0]["uuid"] == bp_manifest["header"]["uuid"]

    block_files = sorted((result.bp_dir / "blocks").glob("*.json"))
    item_files = sorted((result.bp_dir / "items").glob("*.json"))
    loot_files = sorted((result.bp_dir / "loot_tables" / "blocks").glob("*.json"))
    texture_files = sorted((result.rp_dir / "textures" / "blocks").glob("*.png"))
    assert len(block_files) == 12
    assert len(item_files) == 12
    assert len(loot_files) == 12
    assert len(texture_files) == 12

    block_def = json.loads(block_files[0].read_text(encoding="utf-8"))
    block_desc = block_def["minecraft:block"]["description"]
    assert block_desc["identifier"].startswith("testns:concrete_")
    assert block_desc["menu_category"]["group"] == "itemGroup.name.concrete"

    item_def = json.loads(item_files[0].read_text(encoding="utf-8"))
    assert item_def["minecraft:item"]["description"]["menu_category"]["group"] == "itemGroup.name.concrete"

    terrain = json.loads((result.rp_dir / "textures" / "terrain_texture.json").read_text(encoding="utf-8"))
    assert len(terrain["texture_data"]) == 12

    assert (result.bp_dir / "pack_icon.png").exists()
    assert (result.rp_dir / "pack_icon.png").exists()


def test_package_mcaddon_zips_both_packs(tmp_path):
    result = generate_addon(tmp_path, count=4, namespace="testns")
    mcaddon_path = tmp_path / "out.mcaddon"
    package_mcaddon(result.bp_dir, result.rp_dir, mcaddon_path)

    assert mcaddon_path.exists()
    with zipfile.ZipFile(mcaddon_path) as zf:
        names = zf.namelist()
        assert f"{result.bp_dir.name}/manifest.json" in names
        assert f"{result.rp_dir.name}/manifest.json" in names

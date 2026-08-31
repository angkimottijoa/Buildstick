"""Builds a Bedrock Edition addon (behavior pack + resource pack) that adds
a large palette of custom "concrete" color blocks -- vanilla only ships 16.

Each color becomes its own custom block (`<namespace>:concrete_NNN`) with a
matching item, a solid-color texture, and a loot table so it drops itself
when mined. Pure Python, no external dependencies (see :mod:`png_writer`
for the from-scratch PNG encoder).
"""
from __future__ import annotations

import json
import os
import shutil
import uuid
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import List, Union

from .concrete_palette import generate_palette
from .png_writer import grid_swatch_pixel_fn, solid_color_pixel_fn, write_png

MIN_ENGINE_VERSION = [1, 21, 0]
FORMAT_VERSION = "1.21.0"


@dataclass
class ConcreteColor:
    index: int
    id_suffix: str
    block_id: str
    rgb: tuple
    hex: str


@dataclass
class AddonResult:
    bp_dir: Path
    rp_dir: Path
    colors: List[ConcreteColor]


def _write_json(path: Union[str, Path], data) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def build_color_list(count: int, namespace: str) -> List[ConcreteColor]:
    rgbs = generate_palette(count)
    width = len(str(count))
    colors = []
    for i, rgb in enumerate(rgbs, start=1):
        suffix = str(i).zfill(width)
        colors.append(
            ConcreteColor(
                index=i,
                id_suffix=suffix,
                block_id=f"{namespace}:concrete_{suffix}",
                rgb=rgb,
                hex="#%02X%02X%02X" % rgb,
            )
        )
    return colors


def _write_behavior_pack(
    bp_dir: Path,
    colors: List[ConcreteColor],
    pack_name: str,
    description: str,
    header_uuid: str,
    module_uuid: str,
    rp_header_uuid: str,
) -> None:
    (bp_dir / "blocks").mkdir(parents=True, exist_ok=True)
    (bp_dir / "items").mkdir(parents=True, exist_ok=True)
    (bp_dir / "loot_tables" / "blocks").mkdir(parents=True, exist_ok=True)

    manifest = {
        "format_version": 2,
        "header": {
            "name": pack_name,
            "description": description,
            "uuid": header_uuid,
            "version": [1, 0, 0],
            "min_engine_version": MIN_ENGINE_VERSION,
        },
        "modules": [
            {"type": "data", "uuid": module_uuid, "version": [1, 0, 0]},
        ],
        "dependencies": [
            {"uuid": rp_header_uuid, "version": [1, 0, 0]},
        ],
    }
    _write_json(bp_dir / "manifest.json", manifest)

    for c in colors:
        texture_key = f"concrete_{c.id_suffix}"
        loot_table_path = f"loot_tables/blocks/{texture_key}.json"

        block_def = {
            "format_version": FORMAT_VERSION,
            "minecraft:block": {
                "description": {
                    "identifier": c.block_id,
                    "menu_category": {"category": "construction", "group": "itemGroup.name.concrete"},
                },
                "components": {
                    "minecraft:material_instances": {
                        "*": {"texture": texture_key, "render_method": "opaque"},
                    },
                    "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.9},
                    "minecraft:destructible_by_explosion": {"explosion_resistance": 6},
                    "minecraft:friction": 0.6,
                    "minecraft:map_color": c.hex,
                    "minecraft:loot": loot_table_path,
                },
            },
        }
        _write_json(bp_dir / "blocks" / f"{texture_key}.json", block_def)

        item_def = {
            "format_version": FORMAT_VERSION,
            "minecraft:item": {
                "description": {
                    "identifier": c.block_id,
                    "menu_category": {"category": "construction", "group": "itemGroup.name.concrete"},
                },
                "components": {
                    "minecraft:icon": {"texture": texture_key},
                    "minecraft:block_placer": {"block": c.block_id},
                    "minecraft:max_stack_size": 64,
                },
            },
        }
        _write_json(bp_dir / "items" / f"{texture_key}.json", item_def)

        loot_table = {
            "pools": [
                {"rolls": 1, "entries": [{"type": "item", "name": c.block_id, "weight": 1}]},
            ],
        }
        _write_json(bp_dir / "loot_tables" / "blocks" / f"{texture_key}.json", loot_table)


def _write_resource_pack(
    rp_dir: Path,
    colors: List[ConcreteColor],
    namespace: str,
    pack_name: str,
    description: str,
    header_uuid: str,
    module_uuid: str,
    bp_header_uuid: str,
) -> None:
    tex_dir = rp_dir / "textures" / "blocks"
    tex_dir.mkdir(parents=True, exist_ok=True)
    (rp_dir / "texts").mkdir(parents=True, exist_ok=True)

    manifest = {
        "format_version": 2,
        "header": {
            "name": pack_name,
            "description": description,
            "uuid": header_uuid,
            "version": [1, 0, 0],
            "min_engine_version": MIN_ENGINE_VERSION,
        },
        "modules": [
            {"type": "resources", "uuid": module_uuid, "version": [1, 0, 0]},
        ],
        "dependencies": [
            {"uuid": bp_header_uuid, "version": [1, 0, 0]},
        ],
    }
    _write_json(rp_dir / "manifest.json", manifest)

    terrain_texture = {
        "resource_pack_name": namespace,
        "texture_name": "atlas.terrain",
        "padding": 8,
        "num_mip_levels": 4,
        "texture_data": {},
    }
    item_texture = {
        "resource_pack_name": namespace,
        "texture_name": "atlas.items",
        "texture_data": {},
    }
    lang_en = []
    lang_ko = []

    for c in colors:
        texture_key = f"concrete_{c.id_suffix}"
        write_png(tex_dir / f"{texture_key}.png", 16, 16, solid_color_pixel_fn(c.rgb))
        rel_path = f"textures/blocks/{texture_key}"
        terrain_texture["texture_data"][texture_key] = {"textures": rel_path}
        item_texture["texture_data"][texture_key] = {"textures": rel_path}

        lang_en.append(f"tile.{c.block_id}.name=Color Concrete {c.id_suffix} ({c.hex})")
        lang_en.append(f"item.{c.block_id}.name=Color Concrete {c.id_suffix} ({c.hex})")
        lang_ko.append(f"tile.{c.block_id}.name=색깔 콘크리트 {c.id_suffix} ({c.hex})")
        lang_ko.append(f"item.{c.block_id}.name=색깔 콘크리트 {c.id_suffix} ({c.hex})")

    _write_json(rp_dir / "textures" / "terrain_texture.json", terrain_texture)
    _write_json(rp_dir / "textures" / "item_texture.json", item_texture)

    (rp_dir / "texts" / "en_US.lang").write_text("\n".join(lang_en) + "\n", encoding="utf-8")
    (rp_dir / "texts" / "ko_KR.lang").write_text("\n".join(lang_ko) + "\n", encoding="utf-8")
    _write_json(rp_dir / "texts" / "languages.json", ["en_US", "ko_KR"])

    write_png(rp_dir / "pack_icon.png", 128, 128, grid_swatch_pixel_fn([c.rgb for c in colors], 128))


def generate_addon(output_dir: Union[str, Path], count: int = 100, namespace: str = "buildstick") -> AddonResult:
    """Writes a `<namespace>_concrete_colors_bp` and `..._rp` pack pair
    with `count` custom concrete-color blocks under `output_dir`.
    """
    output_dir = Path(output_dir)
    bp_dir = output_dir / f"{namespace}_concrete_colors_bp"
    rp_dir = output_dir / f"{namespace}_concrete_colors_rp"
    for d in (bp_dir, rp_dir):
        if d.exists():
            shutil.rmtree(d)

    colors = build_color_list(count, namespace)

    bp_header_uuid = str(uuid.uuid4())
    bp_module_uuid = str(uuid.uuid4())
    rp_header_uuid = str(uuid.uuid4())
    rp_module_uuid = str(uuid.uuid4())

    pack_name = f"{count}색 콘크리트 팔레트"
    _write_behavior_pack(
        bp_dir,
        colors,
        f"{pack_name} (동작)",
        f"{namespace} 커스텀 콘크리트 색상 블록 {count}종을 정의합니다.",
        bp_header_uuid,
        bp_module_uuid,
        rp_header_uuid,
    )
    _write_resource_pack(
        rp_dir,
        colors,
        namespace,
        f"{pack_name} (리소스)",
        f"{namespace} 커스텀 콘크리트 색상 블록 {count}종의 텍스처/이름을 정의합니다.",
        rp_header_uuid,
        rp_module_uuid,
        bp_header_uuid,
    )
    shutil.copy(rp_dir / "pack_icon.png", bp_dir / "pack_icon.png")

    return AddonResult(bp_dir=bp_dir, rp_dir=rp_dir, colors=colors)


def package_mcaddon(bp_dir: Union[str, Path], rp_dir: Union[str, Path], mcaddon_path: Union[str, Path]) -> Path:
    """Zips the two pack folders into a single .mcaddon Bedrock imports directly."""
    bp_dir = Path(bp_dir)
    rp_dir = Path(rp_dir)
    mcaddon_path = Path(mcaddon_path)
    mcaddon_path.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(mcaddon_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for pack_dir in (bp_dir, rp_dir):
            base = pack_dir.name
            for root, _dirs, files in os.walk(pack_dir):
                for filename in files:
                    full_path = Path(root) / filename
                    arcname = Path(base) / full_path.relative_to(pack_dir)
                    zf.write(full_path, arcname.as_posix())

    return mcaddon_path

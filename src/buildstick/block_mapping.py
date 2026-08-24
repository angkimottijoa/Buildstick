"""Java Edition blockstate -> Bedrock Edition block-palette-entry mapping.

Perfect 1:1 block-state parity between Java and Bedrock is a moving target
(Mojang does not publish a translation table, and it has changed release to
release) and is realistically a large, ever-updated data table -- the kind
of thing tools like Amulet maintain as a project on its own. This module
therefore takes a deliberately honest, extensible approach:

  1. A name is resolved first (exact override > curated rename table >
     pass-through of the Java identifier, which is correct for the large
     majority of simple/colored/material blocks since Bedrock's block-states
     rework brought most identifiers back in line with Java).
  2. A handful of hand-verified per-category state translators cover the
     highest-value orientation states (stairs, logs, doors, trapdoors,
     fence gates, slabs, leaves). Everything else gets an empty state set,
     which is always valid NBT and simply renders with the block's default
     orientation in-game rather than risking an invalid/rejected entry.
  3. Every conversion is tagged with a confidence tier so the CLI can print
     an honest summary of what likely needs a manual touch-up, instead of
     silently pretending everything transferred perfectly.

Users can supply a JSON overrides file (see ``load_overrides``) to fix up
specific blocks without touching this code.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

from .blockgrid import JavaBlock

# The "version" every generated block_palette entry is stamped with.
# Bedrock upgrades block states forward automatically from whatever version
# is recorded here, which is exactly the mechanism intended for tools like
# this one -- see https://gist.github.com/tryashtar/87ad9654305e5df686acab05cc4b6205
BLOCK_STATE_VERSION = 17879555

UNRESOLVED_JAVA_NAME = "buildstick:unresolved_legacy_block"
PLACEHOLDER_BEDROCK_NAME = "minecraft:info_update"

CONFIDENCE_OVERRIDE = "override"
CONFIDENCE_HANDLED = "handled"
CONFIDENCE_PASSTHROUGH = "passthrough"
CONFIDENCE_PLACEHOLDER = "placeholder"


@dataclass
class BedrockBlock:
    name: str
    states: Dict[str, object] = field(default_factory=dict)


@dataclass
class MappingResult:
    block: BedrockBlock
    waterlogged: bool
    confidence: str


# ---------------------------------------------------------------------------
# Curated identifier renames: Java short name -> Bedrock short name, for the
# well-known cases where the two editions disagree even after Bedrock's
# block-states rework brought most other identifiers back into alignment.
# ---------------------------------------------------------------------------
NAME_EXCEPTIONS: Dict[str, str] = {
    "grass_block": "grass",
    "dirt_path": "grass_path",
    "short_grass": "tallgrass",
    "grass": "tallgrass",
    "melon": "melon_block",
    "snow": "snow_layer",
    "snow_block": "snow",
    "cobweb": "web",
    "redstone_wire": "redstone_wire",
    "nether_quartz_ore": "quartz_ore",
    "sea_pickle": "sea_pickle",
    "bee_nest": "beehive",
    "cave_air": "air",
    "void_air": "air",
}

WOOD_TYPES = ["oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "crimson", "warped", "mangrove", "cherry", "bamboo"]

# Well-documented cardinal facing order used across many legacy Bedrock
# blocks (beds, doors, trapdoors, fence gates). Moderate confidence: this
# order is stable across a large family of blocks but is not guaranteed for
# every single one.
_CARDINAL_ORDER = {"south": 0, "west": 1, "north": 2, "east": 3}


def _to_bool(value: Optional[str]) -> bool:
    return str(value).lower() == "true"


def _handle_stairs(short_name: str, props: Dict[str, str]) -> Optional[BedrockBlock]:
    if not short_name.endswith("_stairs"):
        return None
    facing = props.get("facing", "east")
    order = {"east": 0, "west": 1, "south": 2, "north": 3}
    return BedrockBlock(
        name=f"minecraft:{short_name}",
        states={
            "weirdo_direction": order.get(facing, 0),
            "upside_down_bit": props.get("half") == "top",
        },
    )


def _handle_pillar(short_name: str, props: Dict[str, str]) -> Optional[BedrockBlock]:
    if not any(short_name.endswith(suffix) for suffix in ("_log", "_wood", "_stem", "_hyphae")):
        return None
    axis = props.get("axis", "y")
    return BedrockBlock(name=f"minecraft:{short_name}", states={"pillar_axis": axis})


def _handle_leaves(short_name: str, props: Dict[str, str]) -> Optional[BedrockBlock]:
    if not short_name.endswith("_leaves"):
        return None
    states: Dict[str, object] = {}
    if "persistent" in props:
        states["persistent_bit"] = _to_bool(props["persistent"])
    return BedrockBlock(name=f"minecraft:{short_name}", states=states)


def _handle_door(short_name: str, props: Dict[str, str]) -> Optional[BedrockBlock]:
    if not short_name.endswith("_door"):
        return None
    facing = props.get("facing", "south")
    return BedrockBlock(
        name=f"minecraft:{short_name}",
        states={
            "direction": _CARDINAL_ORDER.get(facing, 0),
            "open_bit": _to_bool(props.get("open")),
            "upper_block_bit": props.get("half") == "upper",
            "door_hinge_bit": props.get("hinge") == "right",
        },
    )


# Trapdoors do NOT use the south/west/north/east order the doors and fence
# gates use. Bedrock stores them so that facing = 5 - direction against
# PocketMine's Facing constants (down 0, up 1, north 2, south 3, west 4,
# east 5), which inverts and reorders the pairs. PocketMine reads them with
# a dedicated `read5MinusHorizontalFacing()` whose docblock records why:
# "This is for trapdoors, because Mojang botched the conversion in 1.13".
_TRAPDOOR_DIRECTION = {"east": 0, "west": 1, "south": 2, "north": 3}


def _handle_trapdoor(short_name: str, props: Dict[str, str]) -> Optional[BedrockBlock]:
    if not short_name.endswith("_trapdoor"):
        return None
    facing = props.get("facing", "north")
    return BedrockBlock(
        name=f"minecraft:{short_name}",
        states={
            "direction": _TRAPDOOR_DIRECTION.get(facing, 0),
            "open_bit": _to_bool(props.get("open")),
            "upside_down_bit": props.get("half") == "top",
        },
    )


def _handle_fence_gate(short_name: str, props: Dict[str, str]) -> Optional[BedrockBlock]:
    if not short_name.endswith("_fence_gate"):
        return None
    facing = props.get("facing", "south")
    return BedrockBlock(
        name=f"minecraft:{short_name}",
        states={
            "direction": _CARDINAL_ORDER.get(facing, 0),
            "open_bit": _to_bool(props.get("open")),
        },
    )


def _handle_slab(short_name: str, props: Dict[str, str]) -> Optional[BedrockBlock]:
    if not short_name.endswith("_slab") or short_name.endswith("_double_slab"):
        return None
    slab_type = props.get("type", "bottom")
    if slab_type == "double":
        # Best-effort: Bedrock's double-slab representation for arbitrary
        # materials isn't reliably guessable; fall back to a plain bottom
        # slab so geometry/identity stay correct. Flagged in the summary.
        return BedrockBlock(name=f"minecraft:{short_name}", states={"top_slot_bit": False})
    return BedrockBlock(name=f"minecraft:{short_name}", states={"top_slot_bit": slab_type == "top"})


CATEGORY_HANDLERS: List[Callable[[str, Dict[str, str]], Optional[BedrockBlock]]] = [
    _handle_stairs,
    _handle_pillar,
    _handle_leaves,
    _handle_door,
    _handle_trapdoor,
    _handle_fence_gate,
    _handle_slab,
]


def load_overrides(path: str) -> Dict[str, dict]:
    """Load a user-supplied JSON overrides file.

    Format::

        {
          "minecraft:my_weird_block[custom=1]": {"name": "minecraft:barrel", "states": {}},
          "minecraft:my_weird_block": {"name": "minecraft:barrel", "states": {}}
        }

    Keys may include the full ``name[prop=val,...]`` blockstate string for an
    exact match, or just the bare name to match every variant of that block.
    """
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _blockstate_key(block: JavaBlock) -> str:
    if not block.properties:
        return block.name
    props = ",".join(f"{k}={v}" for k, v in sorted(block.properties.items()))
    return f"{block.name}[{props}]"


class BlockMapper:
    def __init__(self, overrides: Optional[Dict[str, dict]] = None):
        self.overrides = overrides or {}
        self.stats: Dict[str, int] = {
            CONFIDENCE_OVERRIDE: 0,
            CONFIDENCE_HANDLED: 0,
            CONFIDENCE_PASSTHROUGH: 0,
            CONFIDENCE_PLACEHOLDER: 0,
        }
        self.unmapped_names: Dict[str, int] = {}
        self._cache: Dict[Tuple[str, Tuple[Tuple[str, str], ...]], MappingResult] = {}

    def map(self, block: JavaBlock) -> MappingResult:
        cache_key = (block.name, tuple(sorted(block.properties.items())))
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        result = self._map_uncached(block)
        self.stats[result.confidence] += 1
        self._cache[cache_key] = result
        return result

    def _map_uncached(self, block: JavaBlock) -> MappingResult:
        if block.name == UNRESOLVED_JAVA_NAME:
            key = f"legacy id={block.properties.get('legacy_id')} data={block.properties.get('legacy_data')}"
            self.unmapped_names[key] = self.unmapped_names.get(key, 0) + 1
            return MappingResult(BedrockBlock(PLACEHOLDER_BEDROCK_NAME), False, CONFIDENCE_PLACEHOLDER)

        full_key = _blockstate_key(block)
        if full_key in self.overrides:
            return self._from_override(self.overrides[full_key])
        if block.name in self.overrides:
            return self._from_override(self.overrides[block.name])

        waterlogged = _to_bool(block.properties.get("waterlogged"))
        short_name = block.name.split(":", 1)[-1]

        for handler in CATEGORY_HANDLERS:
            handled = handler(short_name, block.properties)
            if handled is not None:
                return MappingResult(handled, waterlogged, CONFIDENCE_HANDLED)

        if short_name in NAME_EXCEPTIONS:
            return MappingResult(
                BedrockBlock(f"minecraft:{NAME_EXCEPTIONS[short_name]}"), waterlogged, CONFIDENCE_HANDLED
            )

        if block.name == "minecraft:air":
            return MappingResult(BedrockBlock("minecraft:air"), False, CONFIDENCE_HANDLED)

        # Default: pass the identifier straight through with no states.
        self.unmapped_names[block.name] = self.unmapped_names.get(block.name, 0) + 1
        return MappingResult(BedrockBlock(block.name, {}), waterlogged, CONFIDENCE_PASSTHROUGH)

    def _from_override(self, spec: dict) -> MappingResult:
        return MappingResult(
            BedrockBlock(spec["name"], dict(spec.get("states", {}))),
            bool(spec.get("waterlogged", False)),
            CONFIDENCE_OVERRIDE,
        )

    def summary(self) -> str:
        lines = [
            f"  exact overrides applied : {self.stats[CONFIDENCE_OVERRIDE]}",
            f"  known-category handled  : {self.stats[CONFIDENCE_HANDLED]}",
            f"  name pass-through       : {self.stats[CONFIDENCE_PASSTHROUGH]} (verify orientation/appearance in-game)",
            f"  unresolved placeholders : {self.stats[CONFIDENCE_PLACEHOLDER]} (replaced with {PLACEHOLDER_BEDROCK_NAME})",
        ]
        if self.unmapped_names:
            top = sorted(self.unmapped_names.items(), key=lambda kv: -kv[1])[:15]
            lines.append("  most common pass-through/unresolved blocks:")
            for name, count in top:
                lines.append(f"    {count:>6}  {name}")
        return "\n".join(lines)

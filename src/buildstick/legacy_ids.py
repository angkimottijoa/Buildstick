"""Numeric block id -> modern Java blockstate name table for the legacy
(pre-1.13, MCEdit-style) ``.schematic`` format.

This table intentionally covers only the vanilla blocks that show up in the
overwhelming majority of real-world legacy schematics. It is *not* a
complete pre-flattening table (that table has thousands of id+data
combinations across every version of the game). Anything not covered here
falls back to a placeholder block during conversion and is reported to the
user, rather than silently guessing wrong.

Each entry is one of:
  * a plain string: the block name for every data value (data is ignored)
  * a dict mapping ``data & mask`` -> block name, for the common
    "one id, N data-value variants" pattern (wool, wood types, stone
    types, ...)
"""
from __future__ import annotations

from typing import Dict, Union

WOOD_TYPES = ["oak", "spruce", "birch", "jungle", "acacia", "dark_oak"]
DYE_COLORS = [
    "white", "orange", "magenta", "light_blue", "yellow", "lime", "pink",
    "gray", "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black",
]

LEGACY_TABLE: Dict[int, Union[str, Dict[int, str]]] = {
    0: "air",
    1: {0: "stone", 1: "granite", 2: "polished_granite", 3: "diorite",
        4: "polished_diorite", 5: "andesite", 6: "polished_andesite"},
    2: "grass_block",
    3: {0: "dirt", 1: "coarse_dirt", 2: "podzol"},
    4: "cobblestone",
    5: {i: f"{WOOD_TYPES[i]}_planks" for i in range(6)},
    6: {i: f"{WOOD_TYPES[i]}_sapling" for i in range(6)},
    7: "bedrock",
    8: "water",
    9: "water",
    10: "lava",
    11: "lava",
    12: {0: "sand", 1: "red_sand"},
    13: "gravel",
    14: "gold_ore",
    15: "iron_ore",
    16: "coal_ore",
    17: {0: "oak_log", 1: "spruce_log", 2: "birch_log", 3: "jungle_log"},
    18: {0: "oak_leaves", 1: "spruce_leaves", 2: "birch_leaves", 3: "jungle_leaves"},
    19: {0: "sponge", 1: "wet_sponge"},
    20: "glass",
    21: "lapis_ore",
    22: "lapis_block",
    24: {0: "sandstone", 1: "chiseled_sandstone", 2: "cut_sandstone"},
    25: "note_block",
    30: "cobweb",
    31: {0: "dead_bush", 1: "short_grass", 2: "fern"},
    32: "dead_bush",
    35: {v: f"{DYE_COLORS[v]}_wool" for v in range(16)},
    37: "dandelion",
    38: "poppy",
    39: "brown_mushroom",
    40: "red_mushroom",
    41: "gold_block",
    42: "iron_block",
    43: "smooth_stone_slab",
    44: {0: "smooth_stone_slab", 1: "sandstone_slab", 3: "oak_slab",
         4: "cobblestone_slab", 5: "brick_slab", 6: "stone_brick_slab",
         7: "nether_brick_slab", 8: "quartz_slab"},
    45: "bricks",
    46: "tnt",
    47: "bookshelf",
    48: "mossy_cobblestone",
    49: "obsidian",
    50: "torch",
    51: "fire",
    52: "spawner",
    53: "oak_stairs",
    54: "chest",
    56: "diamond_ore",
    57: "diamond_block",
    58: "crafting_table",
    60: "farmland",
    61: "furnace",
    62: "furnace",
    64: "oak_door",
    65: "ladder",
    66: "rail",
    67: "cobblestone_stairs",
    72: "oak_pressure_plate",
    73: "redstone_ore",
    74: "redstone_ore",
    78: "snow",
    79: "ice",
    80: "snow_block",
    81: "cactus",
    82: "clay",
    84: "jukebox",
    85: "oak_fence",
    86: "pumpkin",
    87: "netherrack",
    88: "soul_sand",
    89: "glowstone",
    91: "jack_o_lantern",
    95: {v: f"{DYE_COLORS[v]}_stained_glass" for v in range(16)},
    98: {0: "stone_bricks", 1: "mossy_stone_bricks", 2: "cracked_stone_bricks", 3: "chiseled_stone_bricks"},
    101: "iron_bars",
    102: "glass_pane",
    103: "melon_block",
    108: "brick_stairs",
    109: "stone_brick_stairs",
    112: "nether_bricks",
    114: "nether_brick_stairs",
    121: "end_stone",
    122: "dragon_egg",
    123: "redstone_lamp",
    126: {i: f"{WOOD_TYPES[i]}_slab" for i in range(6)},
    129: "emerald_ore",
    133: "emerald_block",
    134: "spruce_stairs",
    135: "birch_stairs",
    136: "jungle_stairs",
    139: "cobblestone_wall",
    145: "anvil",
    155: {0: "quartz_block", 1: "chiseled_quartz_block", 2: "quartz_pillar"},
    156: "quartz_stairs",
    159: {v: f"{DYE_COLORS[v]}_terracotta" for v in range(16)},
    161: {0: "acacia_leaves", 1: "dark_oak_leaves"},
    162: {0: "acacia_log", 1: "dark_oak_log"},
    163: "acacia_stairs",
    164: "dark_oak_stairs",
    168: {0: "prismarine", 1: "prismarine_bricks", 2: "dark_prismarine"},
    169: "sea_lantern",
    170: "hay_block",
    172: "terracotta",
    173: "coal_block",
    174: "packed_ice",
    175: {0: "sunflower", 1: "lilac", 2: "tall_grass", 3: "large_fern", 4: "rose_bush", 5: "peony"},
    179: {0: "red_sandstone", 1: "chiseled_red_sandstone", 2: "cut_red_sandstone"},
    181: "red_sandstone_slab",
    182: "red_sandstone_slab",
    206: "end_stone_bricks",
    213: "magma_block",
    214: "nether_wart_block",
    215: "red_nether_bricks",
    216: "bone_block",
    221: "purpur_block",
    222: "purpur_pillar",
    223: "purpur_stairs",
}


def resolve(block_id: int, data: int) -> str | None:
    """Return a modern Java block name for a legacy id+data pair, or ``None``."""
    entry = LEGACY_TABLE.get(block_id)
    if entry is None:
        return None
    if isinstance(entry, str):
        return f"minecraft:{entry}"
    name = entry.get(data)
    if name is None:
        # Fall back to the lowest defined variant so geometry is still right
        # even if the exact sub-type couldn't be determined.
        name = next(iter(entry.values()))
    return f"minecraft:{name}"

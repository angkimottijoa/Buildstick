#!/usr/bin/env python3
"""Generates examples/demo.schem: a tiny 2x2x2 Sponge Schematic used to try
out the converter without needing a real WorldEdit export.

Run from the repo root:
    python3 examples/make_demo_schem.py
    buildstick examples/demo.schem examples/demo.mcstructure
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from buildstick import nbt, varint  # noqa: E402

PALETTE = {
    "minecraft:air": 0,
    "minecraft:stone": 1,
    "minecraft:oak_stairs[facing=east,half=bottom,waterlogged=true]": 2,
    "minecraft:oak_log[axis=y]": 3,
    "minecraft:grass_block": 4,
    "minecraft:redstone_wire[power=5]": 5,
}
# idx = (y*length + z)*width + x, for a 2x2x2 cube
BLOCK_INDICES = [1, 4, 1, 4, 2, 3, 2, 3]


def build_demo_schem() -> bytes:
    root = nbt.Compound()
    root["Version"] = nbt.Int(2)
    root["DataVersion"] = nbt.Int(3700)
    root["Width"] = nbt.Short(2)
    root["Height"] = nbt.Short(2)
    root["Length"] = nbt.Short(2)
    root["Offset"] = nbt.IntArray([0, 0, 0])
    root["PaletteMax"] = nbt.Int(len(PALETTE))
    root["Palette"] = nbt.Compound({state: nbt.Int(idx) for state, idx in PALETTE.items()})
    root["BlockData"] = nbt.ByteArray(list(varint.encode_stream(BLOCK_INDICES)))
    return nbt.dump_gzip(root, name="Schematic", little_endian=False)


if __name__ == "__main__":
    out_path = os.path.join(os.path.dirname(__file__), "demo.schem")
    with open(out_path, "wb") as f:
        f.write(build_demo_schem())
    print(f"wrote {out_path}")

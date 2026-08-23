"""Helpers to build minimal, spec-correct schematic files in memory for tests."""
from buildstick import nbt, varint


def build_schem_v2(width, height, length, palette: dict, block_indices) -> bytes:
    root = nbt.Compound()
    root["Version"] = nbt.Int(2)
    root["DataVersion"] = nbt.Int(3700)
    root["Width"] = nbt.Short(width)
    root["Height"] = nbt.Short(height)
    root["Length"] = nbt.Short(length)
    root["Offset"] = nbt.IntArray([0, 0, 0])
    root["PaletteMax"] = nbt.Int(len(palette))
    root["Palette"] = nbt.Compound({state: nbt.Int(idx) for state, idx in palette.items()})
    root["BlockData"] = nbt.ByteArray(list(varint.encode_stream(block_indices)))
    return nbt.dump_gzip(root, name="Schematic", little_endian=False)


def build_schem_v3(width, height, length, palette: dict, block_indices) -> bytes:
    blocks = nbt.Compound()
    blocks["Palette"] = nbt.Compound({state: nbt.Int(idx) for state, idx in palette.items()})
    blocks["Data"] = nbt.ByteArray(list(varint.encode_stream(block_indices)))
    blocks["BlockEntities"] = nbt.NBTList(nbt.TAG_COMPOUND, [])

    root = nbt.Compound()
    root["Version"] = nbt.Int(3)
    root["DataVersion"] = nbt.Int(3700)
    root["Width"] = nbt.Short(width)
    root["Height"] = nbt.Short(height)
    root["Length"] = nbt.Short(length)
    root["Offset"] = nbt.IntArray([0, 0, 0])
    root["Blocks"] = blocks
    return nbt.dump_gzip(root, name="Schematic", little_endian=False)


def build_legacy_schematic(width, height, length, block_ids, block_data) -> bytes:
    root = nbt.Compound()
    root["Width"] = nbt.Short(width)
    root["Height"] = nbt.Short(height)
    root["Length"] = nbt.Short(length)
    root["Blocks"] = nbt.ByteArray(list(block_ids))
    root["Data"] = nbt.ByteArray(list(block_data))
    root["Entities"] = nbt.NBTList(nbt.TAG_COMPOUND, [])
    root["TileEntities"] = nbt.NBTList(nbt.TAG_COMPOUND, [])
    root["Materials"] = nbt.String("Alpha")
    return nbt.dump_gzip(root, name="Schematic", little_endian=False)

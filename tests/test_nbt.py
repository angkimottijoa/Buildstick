from buildstick import nbt


def test_big_endian_byte_matches_known_bytes():
    root = nbt.Compound({"b": nbt.Byte(5)})
    data = nbt.dumps(root, name="", little_endian=False)
    assert data == bytes([0x0A, 0x00, 0x00, 0x01, 0x00, 0x01, 0x62, 0x05, 0x00])


def test_little_endian_short_matches_known_bytes():
    root = nbt.Compound({"s": nbt.Short(300)})
    data = nbt.dumps(root, name="", little_endian=True)
    assert data == bytes([0x0A, 0x00, 0x00, 0x02, 0x01, 0x00, 0x73, 0x2C, 0x01, 0x00])


def _roundtrip(root, little_endian):
    data = nbt.dumps(root, name="root", little_endian=little_endian)
    name, parsed = nbt.loads(data, little_endian=little_endian)
    return name, parsed


def test_roundtrip_nested_structure_big_endian():
    root = nbt.Compound()
    root["an_int"] = nbt.Int(-12345)
    root["a_long"] = nbt.Long(123456789012)
    root["a_float"] = nbt.Float(1.5)
    root["a_double"] = nbt.Double(2.5)
    root["a_string"] = nbt.String("hello world")
    root["a_byte_array"] = nbt.ByteArray([0, 1, -1, 127, -128])
    root["an_int_array"] = nbt.IntArray([1, -2, 300000])
    root["a_long_array"] = nbt.LongArray([1, -2, 5_000_000_000])
    root["a_list_of_int"] = nbt.NBTList(nbt.TAG_INT, [nbt.Int(1), nbt.Int(2), nbt.Int(3)])
    inner = nbt.Compound({"x": nbt.Int(1)})
    root["a_list_of_compound"] = nbt.NBTList(nbt.TAG_COMPOUND, [inner])
    root["nested_compound"] = nbt.Compound({"deep": nbt.Compound({"deeper": nbt.String("!")})})
    root["empty_list"] = nbt.NBTList(nbt.TAG_END, [])

    name, parsed = _roundtrip(root, little_endian=False)
    assert name == "root"
    assert parsed == root


def test_roundtrip_little_endian():
    root = nbt.Compound()
    root["size"] = nbt.NBTList(nbt.TAG_INT, [nbt.Int(2), nbt.Int(3), nbt.Int(4)])
    root["flag"] = nbt.Byte(1)
    name, parsed = _roundtrip(root, little_endian=True)
    assert name == "root"
    assert parsed == root


def test_load_auto_handles_gzip():
    root = nbt.Compound({"x": nbt.Int(42)})
    data = nbt.dump_gzip(root, name="Schematic", little_endian=False)
    name, parsed = nbt.load_auto(data, little_endian=False)
    assert name == "Schematic"
    assert parsed == root


def test_load_auto_handles_uncompressed():
    root = nbt.Compound({"x": nbt.Int(42)})
    data = nbt.dumps(root, name="Schematic", little_endian=False)
    name, parsed = nbt.load_auto(data, little_endian=False)
    assert name == "Schematic"
    assert parsed == root

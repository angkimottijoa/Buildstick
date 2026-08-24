"""Minimal, dependency-free NBT reader/writer.

Supports both the big-endian, gzip-friendly NBT used by Java Edition
(schematic files) and the little-endian, uncompressed NBT used by
Bedrock Edition (.mcstructure files).

Only the subset of NBT needed by this project is implemented, but it is a
complete, spec-correct implementation of the tag types themselves (it does
not special-case any particular file format).
"""
from __future__ import annotations

import gzip
import struct
from typing import Any, Dict, List, Union

TAG_END = 0
TAG_BYTE = 1
TAG_SHORT = 2
TAG_INT = 3
TAG_LONG = 4
TAG_FLOAT = 5
TAG_DOUBLE = 6
TAG_BYTE_ARRAY = 7
TAG_STRING = 8
TAG_LIST = 9
TAG_COMPOUND = 10
TAG_INT_ARRAY = 11
TAG_LONG_ARRAY = 12


class Byte(int):
    """A signed 8-bit NBT integer (TAG_Byte)."""


class Short(int):
    """A signed 16-bit NBT integer (TAG_Short)."""


class Int(int):
    """A signed 32-bit NBT integer (TAG_Int)."""


class Long(int):
    """A signed 64-bit NBT integer (TAG_Long)."""


class Float(float):
    """A 32-bit NBT float (TAG_Float)."""


class Double(float):
    """A 64-bit NBT float (TAG_Double)."""


class ByteArray(list):
    """TAG_Byte_Array: a list of signed byte ints."""


class IntArray(list):
    """TAG_Int_Array: a list of signed 32-bit ints."""


class LongArray(list):
    """TAG_Long_Array: a list of signed 64-bit ints."""


class String(str):
    """TAG_String."""


class Compound(dict):
    """TAG_Compound: an ordered name -> tag mapping."""


class NBTList(list):
    """TAG_List: a homogeneous list. ``elem_type`` records the NBT tag id
    of its elements so an empty list still round-trips correctly."""

    def __init__(self, elem_type: int, items=None):
        super().__init__(items or [])
        self.elem_type = elem_type


_PY_TYPE_TO_TAG = {
    Byte: TAG_BYTE,
    Short: TAG_SHORT,
    Int: TAG_INT,
    Long: TAG_LONG,
    Float: TAG_FLOAT,
    Double: TAG_DOUBLE,
    ByteArray: TAG_BYTE_ARRAY,
    String: TAG_STRING,
    NBTList: TAG_LIST,
    Compound: TAG_COMPOUND,
    IntArray: TAG_INT_ARRAY,
    LongArray: TAG_LONG_ARRAY,
}


def tag_id_of(value: Any) -> int:
    for py_type, tag_id in _PY_TYPE_TO_TAG.items():
        if isinstance(value, py_type):
            return tag_id
    raise TypeError(f"Value {value!r} of type {type(value)} is not a recognized NBT tag type")


def _to_signed_byte(value: int) -> int:
    """Wrap an int into the signed byte range NBT requires, accepting the
    natural unsigned 0-255 range too (common when the value came from raw
    game data such as legacy block ids)."""
    value = int(value)
    if -128 <= value <= 127:
        return value
    return ((value + 128) & 0xFF) - 128


class _Writer:
    def __init__(self, little_endian: bool):
        self.buf = bytearray()
        self.fmt_prefix = "<" if little_endian else ">"
        self.little_endian = little_endian

    def write_bytes(self, data: bytes):
        self.buf += data

    def write_struct(self, fmt: str, *values):
        self.buf += struct.pack(self.fmt_prefix + fmt, *values)

    def write_string(self, s: str):
        encoded = s.encode("utf-8")
        self.write_struct("H", len(encoded))
        self.write_bytes(encoded)

    def write_payload(self, tag_id: int, value: Any):
        if tag_id == TAG_BYTE:
            self.write_struct("b", _to_signed_byte(value))
        elif tag_id == TAG_SHORT:
            self.write_struct("h", int(value))
        elif tag_id == TAG_INT:
            self.write_struct("i", int(value))
        elif tag_id == TAG_LONG:
            self.write_struct("q", int(value))
        elif tag_id == TAG_FLOAT:
            self.write_struct("f", float(value))
        elif tag_id == TAG_DOUBLE:
            self.write_struct("d", float(value))
        elif tag_id == TAG_BYTE_ARRAY:
            self.write_struct("i", len(value))
            if value:
                self.write_struct(f"{len(value)}b", *(_to_signed_byte(v) for v in value))
        elif tag_id == TAG_STRING:
            self.write_string(value)
        elif tag_id == TAG_LIST:
            elem_type = value.elem_type
            self.write_struct("b", elem_type)
            self.write_struct("i", len(value))
            for item in value:
                self.write_payload(elem_type, item)
        elif tag_id == TAG_COMPOUND:
            for name, item in value.items():
                item_tag_id = tag_id_of(item)
                self.write_struct("b", item_tag_id)
                self.write_string(name)
                self.write_payload(item_tag_id, item)
            self.write_struct("b", TAG_END)
        elif tag_id == TAG_INT_ARRAY:
            self.write_struct("i", len(value))
            for v in value:
                self.write_struct("i", v)
        elif tag_id == TAG_LONG_ARRAY:
            self.write_struct("i", len(value))
            for v in value:
                self.write_struct("q", v)
        else:
            raise TypeError(f"Unknown tag id {tag_id}")

    def write_named_tag(self, name: str, value: Any):
        tag_id = tag_id_of(value)
        self.write_struct("b", tag_id)
        self.write_string(name)
        self.write_payload(tag_id, value)


class _Reader:
    def __init__(self, data: bytes, little_endian: bool):
        self.data = data
        self.pos = 0
        self.fmt_prefix = "<" if little_endian else ">"

    def read_struct(self, fmt: str):
        size = struct.calcsize(fmt)
        values = struct.unpack_from(self.fmt_prefix + fmt, self.data, self.pos)
        self.pos += size
        return values

    def read_string(self) -> str:
        (length,) = self.read_struct("H")
        raw = self.data[self.pos:self.pos + length]
        self.pos += length
        return raw.decode("utf-8")

    def read_payload(self, tag_id: int) -> Any:
        if tag_id == TAG_BYTE:
            return Byte(self.read_struct("b")[0])
        if tag_id == TAG_SHORT:
            return Short(self.read_struct("h")[0])
        if tag_id == TAG_INT:
            return Int(self.read_struct("i")[0])
        if tag_id == TAG_LONG:
            return Long(self.read_struct("q")[0])
        if tag_id == TAG_FLOAT:
            return Float(self.read_struct("f")[0])
        if tag_id == TAG_DOUBLE:
            return Double(self.read_struct("d")[0])
        if tag_id == TAG_BYTE_ARRAY:
            (length,) = self.read_struct("i")
            values = self.read_struct(f"{length}b") if length else ()
            return ByteArray(values)
        if tag_id == TAG_STRING:
            return String(self.read_string())
        if tag_id == TAG_LIST:
            (elem_type,) = self.read_struct("b")
            (length,) = self.read_struct("i")
            items = [self.read_payload(elem_type) for _ in range(length)]
            return NBTList(elem_type, items)
        if tag_id == TAG_COMPOUND:
            result = Compound()
            while True:
                (child_tag_id,) = self.read_struct("b")
                if child_tag_id == TAG_END:
                    break
                name = self.read_string()
                result[name] = self.read_payload(child_tag_id)
            return result
        if tag_id == TAG_INT_ARRAY:
            (length,) = self.read_struct("i")
            return IntArray(self.read_struct(f"{length}i") if length else ())
        if tag_id == TAG_LONG_ARRAY:
            (length,) = self.read_struct("i")
            return LongArray(self.read_struct(f"{length}q") if length else ())
        raise ValueError(f"Unknown tag id {tag_id} at offset {self.pos}")

    def read_named_tag(self):
        (tag_id,) = self.read_struct("b")
        if tag_id == TAG_END:
            return None, None
        name = self.read_string()
        value = self.read_payload(tag_id)
        return name, value


def dumps(root: Compound, name: str = "", little_endian: bool = False) -> bytes:
    """Serialize a root Compound to raw NBT bytes (no compression)."""
    writer = _Writer(little_endian)
    writer.write_named_tag(name, root)
    return bytes(writer.buf)


def dump_gzip(root: Compound, name: str = "", little_endian: bool = False) -> bytes:
    # mtime=0 keeps output byte-for-byte reproducible across runs.
    return gzip.compress(dumps(root, name, little_endian), mtime=0)


def loads(data: bytes, little_endian: bool = False):
    """Parse raw NBT bytes. Returns (name, Compound)."""
    reader = _Reader(data, little_endian)
    return reader.read_named_tag()


def load_auto(data: bytes, little_endian: bool = False):
    """Parse NBT bytes, transparently gunzipping if the data is gzip-compressed."""
    if len(data) >= 2 and data[0] == 0x1F and data[1] == 0x8B:
        data = gzip.decompress(data)
    return loads(data, little_endian=little_endian)

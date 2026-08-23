"""LEB128-style unsigned varint codec used by the Sponge Schematic format."""
from __future__ import annotations

from typing import List, Tuple


def decode_stream(data: bytes, count: int) -> List[int]:
    """Decode ``count`` consecutive unsigned varints from ``data``."""
    values = []
    pos = 0
    for _ in range(count):
        value = 0
        shift = 0
        while True:
            if pos >= len(data):
                raise ValueError("Unexpected end of varint stream")
            b = data[pos]
            pos += 1
            value |= (b & 0x7F) << shift
            shift += 7
            if shift > 35:
                raise ValueError("Varint too long")
            if not (b & 0x80):
                break
        values.append(value)
    return values


def encode_value(value: int) -> bytes:
    if value < 0:
        raise ValueError("Cannot varint-encode a negative value")
    out = bytearray()
    while True:
        b = value & 0x7F
        value >>= 7
        if value:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)


def encode_stream(values) -> bytes:
    out = bytearray()
    for v in values:
        out += encode_value(v)
    return bytes(out)

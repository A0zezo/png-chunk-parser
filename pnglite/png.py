"""Read a PNG's structure chunk by chunk, and verify every CRC.

A PNG is a signature followed by chunks: a length, a four-letter type, the data, and a CRC32 over the
type and data. This module walks that structure, checks the checksums, reports what the header says,
and can build a small valid PNG so the parser has something real to read. It does not undo the
per-scanline filters or decode pixels; that is a different job and the docstring says so.
"""
from __future__ import annotations

import struct
import zlib

SIGNATURE = b"\x89PNG\r\n\x1a\n"


class PNGError(ValueError):
    pass


def _crc(chunk_type: bytes, data: bytes) -> int:
    return zlib.crc32(chunk_type + data) & 0xFFFFFFFF


def read_chunks(data: bytes):
    """Return [(type, data, crc_ok)] for every chunk after the signature."""
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("data must be bytes")
    if data[:8] != SIGNATURE:
        raise PNGError("not a PNG: bad signature")
    position = 8
    chunks = []
    while position < len(data):
        if position + 8 > len(data):
            raise PNGError("truncated chunk header")
        length, chunk_type = struct.unpack(">I4s", data[position:position + 8])
        start = position + 8
        end = start + length
        if end + 4 > len(data):
            raise PNGError(f"chunk {chunk_type!r} runs past the end of the file")
        payload = data[start:end]
        stored = struct.unpack(">I", data[end:end + 4])[0]
        chunks.append((chunk_type.decode("latin-1"), payload, stored == _crc(chunk_type, payload)))
        position = end + 4
        if chunk_type == b"IEND":
            break
    return chunks


def parse(data: bytes) -> dict:
    """Header fields, chunk summary and the decompressed image data size."""
    chunks = read_chunks(data)
    bad = [name for name, _, ok in chunks if not ok]
    if bad:
        raise PNGError(f"checksum mismatch in chunk(s): {', '.join(bad)}")
    if not chunks or chunks[0][0] != "IHDR":
        raise PNGError("first chunk must be IHDR")
    header = chunks[0][1]
    if len(header) != 13:
        raise PNGError("IHDR must be 13 bytes")
    width, height, bit_depth, colour_type, compression, filtering, interlace = struct.unpack(">IIBBBBB", header)
    compressed = b"".join(payload for name, payload, _ in chunks if name == "IDAT")
    try:
        raw = zlib.decompress(compressed)
    except zlib.error as exc:
        raise PNGError(f"image data does not decompress: {exc}") from None
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(colour_type)
    expected = None if channels is None else height * (1 + width * channels * bit_depth // 8)
    return {
        "width": width,
        "height": height,
        "bit_depth": bit_depth,
        "colour_type": colour_type,
        "compression": compression,
        "filtering": filtering,
        "interlace": interlace,
        "chunks": [(name, len(payload), ok) for name, payload, ok in chunks],
        "image_bytes": len(raw),
        "expected_bytes": expected,
    }


def _chunk(chunk_type: bytes, payload: bytes) -> bytes:
    return (struct.pack(">I", len(payload)) + chunk_type + payload
            + struct.pack(">I", _crc(chunk_type, payload)))


def build_png(width: int, height: int, pixels=None) -> bytes:
    """A valid 8-bit greyscale PNG, one byte per pixel, filter 0 on every row."""
    if width < 1 or height < 1:
        raise ValueError("width and height must be positive")
    if pixels is None:
        rows = [[(x * 7 + y * 13) % 256 for x in range(width)] for y in range(height)]
    else:
        rows = [list(row) for row in pixels]
        if len(rows) != height or any(len(row) != width for row in rows):
            raise ValueError("pixels must be height rows of width values")
    raw = b"".join(b"\x00" + bytes(row) for row in rows)
    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    return (SIGNATURE + _chunk(b"IHDR", header) + _chunk(b"IDAT", zlib.compress(raw, 9))
            + _chunk(b"IEND", b""))

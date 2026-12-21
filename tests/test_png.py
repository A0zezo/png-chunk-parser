import struct

import pytest

from pnglite import PNGError, build_png, parse, read_chunks


def test_build_and_parse_round_trip():
    data = build_png(4, 3)
    info = parse(data)
    assert info["width"] == 4 and info["height"] == 3
    assert info["bit_depth"] == 8 and info["colour_type"] == 0
    assert info["image_bytes"] == info["expected_bytes"] == 3 * (1 + 4)
    assert [name for name, _, _ in info["chunks"]] == ["IHDR", "IDAT", "IEND"]


def test_every_chunk_passes_its_crc():
    chunks = read_chunks(build_png(8, 8))
    assert all(ok for _, _, ok in chunks)


def test_corrupt_payload_is_caught():
    data = bytearray(build_png(4, 4))
    data[20] ^= 0xFF                       # inside the IHDR payload
    with pytest.raises(PNGError):
        parse(bytes(data))


def test_bad_signature_and_truncation():
    with pytest.raises(PNGError):
        parse(b"not a png at all")
    with pytest.raises(PNGError):
        parse(build_png(2, 2)[:20])
    with pytest.raises(TypeError):
        read_chunks("string")


def test_unknown_chunk_is_reported():
    data = bytearray(build_png(2, 2))
    payload = b"comment here"
    import zlib
    chunk = (struct.pack(">I", len(payload)) + b"tEXt" + payload
             + struct.pack(">I", zlib.crc32(b"tEXt" + payload) & 0xFFFFFFFF))
    data = bytes(data[:-12]) + chunk + bytes(data[-12:])
    names = [name for name, _, _ in read_chunks(data)]
    assert "tEXt" in names


def test_custom_pixels_and_validation():
    data = build_png(2, 2, pixels=[[0, 255], [128, 64]])
    assert parse(data)["width"] == 2
    with pytest.raises(ValueError):
        build_png(0, 2)
    with pytest.raises(ValueError):
        build_png(2, 2, pixels=[[1, 2]])

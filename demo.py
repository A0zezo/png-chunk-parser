"""Build a PNG, read its structure back, then corrupt one byte and watch the checksum catch it."""
from pnglite import PNGError, build_png, parse, read_chunks

data = build_png(16, 16)
print(f"built a 16x16 greyscale PNG: {len(data)} bytes")

info = parse(data)
print(f"  size: {info['width']}x{info['height']}, bit depth {info['bit_depth']}, "
      f"colour type {info['colour_type']}")
print(f"  image bytes after decompression: {info['image_bytes']} (expected {info['expected_bytes']})")
print("  chunks:")
for name, length, ok in info["chunks"]:
    print(f"    {name:4} {length:5d} bytes  crc ok: {ok}")

print()
chunks = read_chunks(data)
print(f"every chunk passed its CRC: {all(ok for _, _, ok in chunks)}")

corrupted = bytearray(data)
corrupted[50] ^= 0x01
try:
    parse(bytes(corrupted))
    print("corruption went unnoticed (unexpected)")
except PNGError as exc:
    print(f"one flipped bit inside IDAT: {exc}")

truncated = data[: len(data) // 2]
try:
    parse(truncated)
except PNGError as exc:
    print(f"truncated file: {exc}")

print()
big = build_png(256, 256)
big_info = parse(big)
print(f"256x256: {len(big)} bytes on disk, {big_info['image_bytes']} bytes of scanlines")
print(f"  compression ratio: {big_info['image_bytes'] / len(big):.1f}x")

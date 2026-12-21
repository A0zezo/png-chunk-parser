# png-chunk-parser

Walk a PNG chunk by chunk and check every CRC32: the signature, the length-prefixed chunks, the IHDR fields and the decompressed image data. It can also build a small valid greyscale PNG, so the parser has something real to read and the tests can corrupt it on purpose.

## Layout

```
pnglite/png.py       parse, read_chunks, build_png, PNGError
tests/test_png.py    6 tests
demo.py              the run below
```

## Run it

```
pip install -r requirements.txt
python demo.py
python -m pytest -q
```

## Real output

`python demo.py`:

```
built a 16x16 greyscale PNG: 340 bytes
  size: 16x16, bit depth 8, colour type 0
  image bytes after decompression: 272 (expected 272)
  chunks:
    IHDR    13 bytes  crc ok: True
    IDAT   283 bytes  crc ok: True
    IEND     0 bytes  crc ok: True

every chunk passed its CRC: True
one flipped bit inside IDAT: checksum mismatch in chunk(s): IDAT
truncated file: chunk b'IDAT' runs past the end of the file

256x256: 1540 bytes on disk, 65792 bytes of scanlines
  compression ratio: 42.7x
```

`python -m pytest -q`:

```
......                                                                   [100%]
6 passed in 0.01s
```

## What the numbers say

- A built 16x16 greyscale PNG is 340 bytes: IHDR 13 bytes, IDAT 283, IEND empty, all three CRCs valid.
- The decompressed image data is 272 bytes, exactly 16 rows of one filter byte plus 16 pixels, which is what the header says it should be.
- One flipped bit inside IDAT is caught: `checksum mismatch in chunk(s): IDAT`.
- A file cut in half is caught with `chunk IDAT runs past the end of the file`.
- A 256x256 gradient compresses from 65792 bytes of scanlines to 1540 bytes on disk, 42.7x.

## Limits

- This reads structure, not pixels. The per-scanline filters are not undone, palettes are not expanded, 16-bit samples are not unpacked and interlaced images are not reassembled.
- `build_png` only writes 8-bit greyscale. Reading handles the standard colour types, but the expected-size check is only computed for non-interlaced images.
- The whole file is read into memory; there is no streaming reader for large images.
- Chunk ordering is only enforced for IHDR first and IEND last. A file that puts IDAT before PLTE, or repeats a chunk illegally, will parse.
- Ancillary chunks are reported but not interpreted.

# Design-Sprints

Forensics / PNG tooling for CTF-style challenges.

## `png_crc_fix.py`

A solver for the classic **PNG IHDR CRC** challenge (e.g. `CRC_IS_H3R3`,
"huh... this image doesn't look quite right, weird.").

In this family of challenges the PNG's `IHDR` chunk has been tampered with:
the declared width and/or height no longer match the real canvas, so image
viewers only render the top-left portion (and hide whatever is drawn further
down, such as a flag). The `IHDR` CRC-32 at the end of the chunk, however,
is still the one computed from the original width/height pair, so we can
brute-force the real dimensions that make the CRC valid again.

### Usage

```bash
# Recover the original dimensions and write a fixed copy
python3 png_crc_fix.py broken.png -o fixed.png

# Just print candidate (width, height) pairs without writing anything
python3 png_crc_fix.py broken.png --dry-run

# Search a larger range (default is 0..4095 for both width and height)
python3 png_crc_fix.py broken.png --max 8192
```

The script prints every `(width, height)` pair whose CRC matches the stored
IHDR CRC, then (unless `--dry-run`) patches the first match into a new file
so the hidden content becomes visible.

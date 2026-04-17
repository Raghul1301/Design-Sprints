#!/usr/bin/env python3
"""Recover the real width/height of a PNG whose IHDR has been tampered with.

Many "broken image" CTF challenges (for example the `CRC_IS_H3R3` challenge
hinted by "huh... this image doesn't look quite right, weird.") ship a PNG
whose IHDR width and/or height bytes have been rewritten so the canvas looks
truncated, hiding a flag drawn further down. The stored IHDR CRC-32 is still
the original one, so the correct dimensions are whatever (width, height) pair
makes the CRC match again.

This module brute-forces that pair and, optionally, patches a fixed copy of
the file so the hidden content becomes visible.
"""

from __future__ import annotations

import argparse
import struct
import sys
import zlib
from pathlib import Path
from typing import Iterable


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class PngError(RuntimeError):
    """Raised when the input does not look like a usable PNG file."""


def _read_ihdr(data: bytes) -> tuple[int, bytes, int]:
    """Return (offset_of_ihdr_length_field, ihdr_chunk_payload, stored_crc).

    The IHDR chunk is always the first chunk after the 8-byte signature.
    Its layout is: 4-byte length, 4-byte type ("IHDR"), 13-byte payload,
    4-byte CRC-32 computed over type+payload.
    """
    if not data.startswith(PNG_SIGNATURE):
        raise PngError("not a PNG file (bad signature)")

    offset = len(PNG_SIGNATURE)
    if len(data) < offset + 4 + 4 + 13 + 4:
        raise PngError("file is too short to contain a valid IHDR chunk")

    length = struct.unpack(">I", data[offset : offset + 4])[0]
    chunk_type = data[offset + 4 : offset + 8]
    if chunk_type != b"IHDR" or length != 13:
        raise PngError("first chunk is not a 13-byte IHDR")

    payload = data[offset + 8 : offset + 8 + 13]
    stored_crc = struct.unpack(">I", data[offset + 8 + 13 : offset + 8 + 13 + 4])[0]
    return offset, payload, stored_crc


def find_dimensions(
    data: bytes,
    max_width: int = 4096,
    max_height: int = 4096,
) -> list[tuple[int, int]]:
    """Return every (width, height) pair whose IHDR CRC matches the stored CRC."""
    _, payload, stored_crc = _read_ihdr(data)
    # The IHDR payload layout is: width (4), height (4), then 5 trailing bytes
    # describing bit depth, color type, compression, filter, interlace. The
    # trailing bytes are usually left untouched by the challenge author, so we
    # only vary width and height.
    trailing = payload[8:]

    matches: list[tuple[int, int]] = []
    for width in range(1, max_width + 1):
        w_bytes = struct.pack(">I", width)
        for height in range(1, max_height + 1):
            candidate = b"IHDR" + w_bytes + struct.pack(">I", height) + trailing
            if zlib.crc32(candidate) == stored_crc:
                matches.append((width, height))
    return matches


def patch_dimensions(data: bytes, width: int, height: int) -> bytes:
    """Return a new PNG byte string with IHDR width/height overwritten."""
    offset, payload, _ = _read_ihdr(data)
    new_payload = (
        struct.pack(">I", width) + struct.pack(">I", height) + payload[8:]
    )
    start = offset + 8
    end = start + 13
    return data[:start] + new_payload + data[end:]


def _format_matches(matches: Iterable[tuple[int, int]]) -> str:
    return "\n".join(f"  width={w}, height={h}" for w, h in matches) or "  (none)"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("image", type=Path, help="path to the broken PNG")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="where to write the repaired PNG (default: <image>.fixed.png)",
    )
    parser.add_argument(
        "--max",
        dest="max_dim",
        type=int,
        default=4096,
        help="maximum width/height to try (default: 4096)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="only print candidate dimensions, do not write a fixed file",
    )
    args = parser.parse_args(argv)

    try:
        data = args.image.read_bytes()
    except OSError as exc:
        print(f"error: cannot read {args.image}: {exc}", file=sys.stderr)
        return 2

    try:
        matches = find_dimensions(data, args.max_dim, args.max_dim)
    except PngError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if not matches:
        print(
            "no dimensions up to "
            f"{args.max_dim}x{args.max_dim} matched the stored IHDR CRC; "
            "try a larger --max value.",
            file=sys.stderr,
        )
        return 1

    print(f"found {len(matches)} matching dimension(s):")
    print(_format_matches(matches))

    if args.dry_run:
        return 0

    width, height = matches[0]
    output = args.output or args.image.with_suffix(".fixed.png")
    output.write_bytes(patch_dimensions(data, width, height))
    print(f"wrote repaired PNG to {output} ({width}x{height}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""The content stage for two images whose checksums differ: equal pixel for pixel, or not.

    from compare_image import compare_images
    outcome, detail = compare_images(production_png, clone_png)

    python3 compare_image.py <production image> <clone image>   # prints both, exits 0

`outcome` is one of:
  content_equal   same size, and every pixel equal in its colour bands and its alpha;
                  `detail` says so and, for a PNG, names the chunks other than the
                  pixel data that differ (a stamped time or path), which explain the
                  differing checksums
  differs         same size, some pixel differs; `detail` says whether the colour, the
                  alpha or both differ, and gives the number of differing pixels, their
                  bounding box and the largest channel difference
  not_comparable  the sizes differ

Exact equality, no tolerance. Both images are converted to RGBA and the colour bands
and the alpha band are compared separately. `Image.getbbox()` on an RGBA image looks at
the alpha band alone (Pillow 10 and later), so a bounding box taken on an RGBA
difference calls two opaque images of different colours identical (Meta-Agent inbox,
2026-10-20). Splitting the bands needs no `alpha_only` keyword, which Pillow before 9.5
lacks. Per-project verification scripts import this function from the audit subtree's
`lib/` and do not re-implement it.
"""
import sys
import zlib
from pathlib import Path

from PIL import Image, ImageChops

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def png_chunks(path):
    """The chunks of a PNG other than its pixel data, as (type, payload) pairs; None if not a PNG."""
    data = Path(path).read_bytes()
    if not data.startswith(PNG_SIGNATURE):
        return None
    out, i = [], len(PNG_SIGNATURE)
    while i + 8 <= len(data):
        n = int.from_bytes(data[i:i + 4], "big")
        kind = data[i + 4:i + 8].decode("latin-1")
        if kind != "IDAT":
            out.append((kind, data[i + 8:i + 8 + n]))
        i += 12 + n
    return out


def _chunk_text(kind, payload):
    if kind == "zTXt":
        key, _, rest = payload.partition(b"\0")
        try:
            payload = key + b"\0" + zlib.decompress(rest[1:])
        except zlib.error:
            pass
    return payload.replace(b"\0", b"=").decode("latin-1", "replace")[:120]


def chunk_difference(a, b):
    """One line naming the non-pixel PNG chunks that differ between two files."""
    ca, cb = png_chunks(a), png_chunks(b)
    if ca is None or cb is None:
        return "not both PNG: no chunk comparison"
    if ca == cb:
        return "the non-pixel chunks are equal; the checksums differ in the compressed pixel data only"
    only_a = [x for x in ca if x not in cb]
    only_b = [y for y in cb if y not in ca]
    if not only_a and not only_b:
        return "the non-pixel chunks are the same, in another order"
    fmt = lambda xs: ", ".join(f"{k} {_chunk_text(k, v)!r}" for k, v in xs) or "none"
    parts = [f"production only: {fmt(only_a)}", f"clone only: {fmt(only_b)}"]
    return "non-pixel chunks differ: " + "; ".join(parts)


def compare_images(a, b):
    """Compare two images exactly; return (outcome, detail) as the module docstring gives."""
    ia, ib = Image.open(a), Image.open(b)
    if ia.size != ib.size:
        return "not_comparable", f"size {ia.size[0]}x{ia.size[1]} {ia.mode} vs {ib.size[0]}x{ib.size[1]} {ib.mode}: not comparable pixel for pixel"
    mode = ia.mode if ia.mode == ib.mode else f"{ia.mode} vs {ib.mode}"
    ra, rb = ia.convert("RGBA"), ib.convert("RGBA")
    colour = ImageChops.difference(ra.convert("RGB"), rb.convert("RGB"))
    alpha = ImageChops.difference(ra.getchannel("A"), rb.getchannel("A"))
    box_c, box_a = colour.getbbox(), alpha.getbbox()
    w, h = ia.size
    if box_c is None and box_a is None:
        return "content_equal", f"pixels identical ({w}x{h} {mode}), colour and alpha; {chunk_difference(a, b)}"
    # a pixel differs where any of the four bands differs
    any_band = ImageChops.lighter(ImageChops.lighter(colour.getchannel("R"), colour.getchannel("G")),
                                  ImageChops.lighter(colour.getchannel("B"), alpha))
    count = w * h - any_band.histogram()[0]
    largest = max(hi for _, hi in colour.getextrema() + (alpha.getextrema(),))
    which = ("colour and alpha differ" if box_c and box_a
             else "colour differs, alpha equal" if box_c else "alpha differs, colour equal")
    xs = [bx for bx in (box_c, box_a) if bx]
    box = (min(x[0] for x in xs), min(x[1] for x in xs), max(x[2] for x in xs), max(x[3] for x in xs))
    return "differs", (f"{which} ({w}x{h} {mode}): {count} of {w * h} pixels ({100 * count / (w * h):.2f}%), "
                       f"bounding box {box}, largest channel difference {largest}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print("\t".join(compare_images(sys.argv[1], sys.argv[2])))

#!/usr/bin/env python3
"""Check that all original glyphs render and decimal digits have equal advances.
Requires Pillow. This is a raster uniqueness check, not a human legibility test.
"""
from pathlib import Path
import json
from PIL import ImageFont

ROOT = Path(__file__).resolve().parent
spec = json.loads((ROOT/"glyphs.json").read_text(encoding="utf-8"))
mapping = {g["latin"]: chr(int(g["codepoint"], 16)) for g in spec["glyphs"]}

for style in spec["styles"].values():
    for size in (12, 16, 24, 48):
        f = ImageFont.truetype(str(ROOT/(style["file_stem"]+".ttf")), size)
        masks = {}
        for ch, native in mapping.items():
            a = f.getmask(native)
            key = (a.size, bytes(a))
            assert any(bytes(a)), (style["family"], size, ch, "empty")
            assert key not in masks, (style["family"], size, ch, masks.get(key), "duplicate")
            masks[key] = ch
            b = f.getmask(ch)
            assert key == (b.size, bytes(b)), (style["family"], ch, "alias mismatch")
        assert len(masks) == len(mapping)
        assert len({f.getlength(mapping[str(i)]) for i in range(10)}) == 1
        print(f'{style["family"]} {size}px: {len(masks)} unique glyph rasters; decimal advances equal')

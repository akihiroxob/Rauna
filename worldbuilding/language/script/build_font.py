#!/usr/bin/env python3
"""Build the original Lil Standard and Lil Ancient fonts from glyphs.json.

Dependencies: Inkscape CLI, fontTools with Brotli support. The input SVG centerlines
are converted to joined filled outlines by Inkscape, then to quadratic TTF curves.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple

ROOT = Path(__file__).resolve().parent
UNITS = 1000
SCALE = 22
BASELINE = 43
BEARING = 72
# Mac epoch timestamp corresponding to 2026-12-03T00:00:00Z.
FONT_DATE = 3879100800
DIGIT_ADVANCE = 960

def load_spec():
    spec = json.loads((ROOT / "glyphs.json").read_text(encoding="utf-8"))
    glyphs = spec["glyphs"]
    assert len(glyphs) == 29
    assert {g["latin"] for g in glyphs} == set("aiueopbtdkgmnshlryw0123456789")
    assert [int(g["codepoint"], 16) for g in glyphs] == list(range(0xE000, 0xE01D))
    assert sum(g["kind"] == "vowel" for g in glyphs) == 5
    assert sum(g["kind"] == "digit" for g in glyphs) == 10
    return spec

def outlined(glyph, style, directory):
    letter = glyph["latin"]
    source, target = directory / f"{letter}.svg", directory / f"{letter}.outline.svg"
    source.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48">'
        f'<path d="{glyph[style["path_field"]]}" fill="none" stroke="#000" stroke-width="{style["stroke_width"]}" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>', encoding="utf-8")
    subprocess.run(
        ["inkscape", str(source), "--batch-process",
         f"--actions=select-all;object-stroke-to-path;export-filename:{target};export-do"],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    tree = ET.parse(target)
    paths = tree.findall(".//{http://www.w3.org/2000/svg}path")
    assert len(paths) == 1 and not paths[0].get("transform"), letter
    d = paths[0].attrib["d"]
    bounds = BoundsPen(None)
    parse_path(d, bounds)
    xmin, _, xmax, _ = bounds.bounds
    width = round((xmax - xmin) * SCALE)
    advance = DIGIT_ADVANCE if glyph["kind"] == "digit" else width + BEARING * 2
    bearing = (advance - width) // 2 if glyph["kind"] == "digit" else BEARING
    assert bearing >= 0, letter
    offset = bearing - xmin * SCALE
    ttpen = TTGlyphPen(None)
    # Transform source coordinates before cubic-to-quadratic conversion so the
    # error tolerance is in font units, not in 48-unit design-grid coordinates.
    quad = Cu2QuPen(ttpen, max_err=0.75, reverse_direction=False)
    transformed = TransformPen(quad, (SCALE, 0, 0, -SCALE, offset, BASELINE * SCALE))
    parse_path(d, transformed)
    result = ttpen.glyph()
    # Inkscape normally joins overlapping strokes. Set the overlap flag as an
    # additional hint for rasterizers that use non-zero winding on intersections.
    if result.numberOfContours > 0:
        result.flags[0] |= flagOverlapSimple
    return letter, result, (advance, bearing)

def blank_glyph():
    return TTGlyphPen(None).glyph()

def notdef_glyph():
    p = TTGlyphPen(None)
    p.moveTo((72, 0)); p.lineTo((72, 780)); p.lineTo((600, 780)); p.lineTo((600, 0)); p.closePath()
    p.moveTo((126, 54)); p.lineTo((546, 54)); p.lineTo((546, 726)); p.lineTo((126, 726)); p.closePath()
    return p.glyph()

def build(style_name):
    spec = load_spec()
    style = spec["styles"][style_name]
    family, stem, version = style["family"], style["file_stem"], style["version"]
    revision = float(".".join(version.split(".")[:2]))
    with tempfile.TemporaryDirectory(prefix="lil_font_") as tmp:
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda glyph: outlined(glyph, style, Path(tmp)), spec["glyphs"]))
    shapes = {".notdef": notdef_glyph(), "space": blank_glyph()}
    metrics = {".notdef": (672, 72), "space": (330, 0)}
    cmap = {0x20: "space", 0xA0: "space"}
    order = [".notdef", "space"]
    for entry, (letter, glyph, metric) in zip(spec["glyphs"], results):
        assert entry["latin"] == letter
        name = "lil_" + letter
        order.append(name)
        shapes[name], metrics[name] = glyph, metric
        # PUA is canonical project encoding. Latin letters are convenience
        # aliases for typing previews in word processors, not native characters.
        cmap[int(entry["codepoint"], 16)] = name
        cmap[ord(letter)] = name
        cmap[ord(letter.upper())] = name
    builder = FontBuilder(UNITS, isTTF=True)
    builder.setupGlyphOrder(order)
    builder.setupCharacterMap(cmap)
    builder.setupGlyf(shapes)
    builder.setupHorizontalMetrics(metrics)
    builder.setupHorizontalHeader(ascent=900, descent=-180, lineGap=80)
    builder.setupNameTable({
        "familyName": family,
        "styleName": "Regular",
        "uniqueFontIdentifier": f"Rauna:{stem}:{version}",
        "fullName": f"{family} Regular",
        "psName": stem,
        "version": f"Version {revision:.3f}",
        "description": "Provisional Lil alphabet and decimal digits by the Rauna worldbuilding project.",
    })
    builder.setupOS2(sTypoAscender=900, sTypoDescender=-180,
                    sTypoLineGap=80, usWinAscent=950, usWinDescent=200,
                    sxHeight=680, sCapHeight=780, usWeightClass=400,
                    usWidthClass=5, fsType=0)
    builder.setupPost()
    builder.setupMaxp()
    font = builder.font
    font["head"].created = FONT_DATE
    font["head"].modified = FONT_DATE
    font["head"].fontRevision = revision
    font.recalcTimestamp = False
    ttf = ROOT / (stem + ".ttf")
    font.save(ttf)
    woff = TTFont(ttf, recalcTimestamp=False)
    woff.flavor = "woff2"
    woff.save(ROOT / (stem + ".woff2"))
    validate(style_name)

def validate(style_name):
    spec = load_spec()
    stem = spec["styles"][style_name]["file_stem"]
    ttf = TTFont(ROOT / (stem + ".ttf"))
    woff = TTFont(ROOT / (stem + ".woff2"))
    for f in (ttf, woff):
        cmap = f.getBestCmap()
        for g in spec["glyphs"]:
            ch = g["latin"]
            native = int(g["codepoint"], 16)
            name = "lil_" + ch
            assert cmap[native] == cmap[ord(ch)] == cmap[ord(ch.upper())] == name
            assert f["glyf"][name].numberOfContours > 0
            assert f["hmtx"][name][0] > 0
        assert len(set(cmap[int(g["codepoint"], 16)] for g in spec["glyphs"])) == 29
        assert {f["hmtx"][cmap[ord(str(i))]][0] for i in range(10)} == {DIGIT_ADVANCE}
    assert ttf.getBestCmap() == woff.getBestCmap()
    print(f"OK: {stem}; 29 glyphs including 10 tabular digits; TTF + WOFF2; native PUA and Latin aliases")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    p.add_argument("--style", choices=["standard", "ancient", "all"], default="all")
    args = p.parse_args()
    styles = ["standard", "ancient"] if args.style == "all" else [args.style]
    for style in styles:
        validate(style) if args.check else build(style)

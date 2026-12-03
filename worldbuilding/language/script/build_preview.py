#!/usr/bin/env python3
"""Generate the offline font specimen page and optional PNG from the font source."""
from __future__ import annotations
import argparse
import base64
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FONT = ROOT / "LilStandard-Regular.ttf"
E = html.escape

def preview(spec):
    font = base64.b64encode((ROOT / "LilStandard-Regular.woff2").read_bytes()).decode()
    ancient_font = base64.b64encode((ROOT / "LilAncient-Regular.woff2").read_bytes()).decode()
    mapping = {g["latin"]: chr(int(g["codepoint"],16)) for g in spec["glyphs"]}
    cells = lambda kind: "".join(
        f'<li><div class="letter-pair"><span class="native ancient" aria-hidden="true">{mapping[g["latin"]]}</span><span class="native standard" aria-hidden="true">{mapping[g["latin"]]}</span></div><strong>{g["latin"]}</strong>'
        f'<small>U+{g["codepoint"]}</small></li>' for g in spec["glyphs"] if g["kind"]==kind)
    initial = "An ari nela di en."
    native = "".join(mapping.get(c.lower(),c) for c in initial)
    text = (ROOT / "preview_template.html").read_text(encoding="utf-8")
    for key,value in {"@@FONT@@":font,"@@ANCIENT_FONT@@":ancient_font,"@@VERSION@@":spec["version"],"@@VOWELS@@":cells("vowel"),
                      "@@CONSONANTS@@":cells("consonant"),"@@DIGITS@@":cells("digit"),"@@MATH@@":E("".join(mapping.get(c.lower(),c) for c in "23 + 17 = 40")),"@@MAPPING@@":json.dumps(mapping,ensure_ascii=True),
                      "@@NATIVE@@":E(native),"@@INITIAL@@":E(initial)}.items():
        assert key in text
        text=text.replace(key,value)
    return text

def specimen(spec, label_font, style_name):
    style=spec["styles"][style_name]
    from PIL import Image, ImageDraw, ImageFont
    mapping={g["latin"]:chr(int(g["codepoint"],16)) for g in spec["glyphs"]}
    encode=lambda word: "".join(mapping.get(c.lower(),c) for c in word)
    font=lambda s: ImageFont.truetype(str(ROOT/(style["file_stem"]+".ttf")),s)
    latin=lambda s: ImageFont.truetype(label_font,s)
    im=Image.new("RGB",(1000,930),"#f7f5ed")
    d=ImageDraw.Draw(im); ink="#244438"; muted="#667b6c"
    d.text((45,32),style["family"].upper(),font=latin(36),fill=ink)
    d.text((47,80),f"TYPE SPECIMEN / {style['version']}  |  19 letters + 10 digits, provisional",font=latin(17),fill=muted)
    for j,(kind,label) in enumerate((("vowel","VOWELS"),("consonant","CONSONANTS"),("digit","DECIMAL DIGITS"))):
        y=125+j*130
        d.text((47,y),label,font=latin(15),fill=muted)
        for i,g in enumerate(q for q in spec["glyphs"] if q["kind"]==kind):
            x=45+i*(130 if j==0 else (64 if j==1 else 90))
            d.text((x+8,y+20),mapping[g["latin"]],font=font(70 if j==0 else 62),fill=ink)
            d.text((x+20,y+92),g["latin"],font=latin(17),fill=muted)
    d.line((45,523,955,523),fill="#bbc9bd",width=1)
    for i,(s,t) in enumerate([("Rauna","Planet"),("Ela","Magic field"),("An ari nela di en","I am your friend")]):
        y=539+i*105
        d.text((45,y),encode(s),font=font(59 if i<2 else 48),fill=ink)
        d.text((50,y+65),s+"  /  "+t,font=latin(17),fill=muted)
    d.text((45,877),"Small-size check  |  16 px",font=latin(15),fill=muted)
    d.text((270,877),encode("an ari nela di en 0123456789"),font=font(16),fill=ink)
    im.save(ROOT/("specimen.png" if style_name=="standard" else "specimen-ancient.png"),optimize=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--check",action="store_true")
    p.add_argument("--specimen",action="store_true")
    p.add_argument("--label-font",default="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    args=p.parse_args()
    spec=json.loads((ROOT/"glyphs.json").read_text(encoding="utf-8"))
    text=preview(spec)
    target=ROOT/"index.html"
    if args.check:
        assert target.read_text(encoding="utf-8")==text, "stale preview"
    else:
        target.write_text(text,encoding="utf-8")
    if args.specimen:
        specimen(spec,args.label_font,"standard")
        specimen(spec,args.label_font,"ancient")
    print("OK: generated font specimen")

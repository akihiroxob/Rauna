#!/usr/bin/env python3
"""Validate the Lil lexicon and render a self-contained offline HTML dictionary."""
from __future__ import annotations
import argparse
import base64
import collections
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
E = lambda text: html.escape(str(text), quote=True)
STATUS = {"confirmed": "確定", "provisional": "暫定"}
TYPES = {"root": "語根・基本語", "compound": "複合語", "derived": "派生語"}
TRANSLATION = {"approximate": "近似対訳", "world_specific": "世界固有"}
VOWELS = "aiueo"
CONSONANTS = "pbtdkgmnshlryw"
CODAS = "nmlrs"
# The current working lexicon avoids adjacent consonants. Vowel sequences
# are either diphthongs (au, ai, ei) or hiatus between syllables.
WORD = re.compile(rf"[{CONSONANTS}]?[{VOWELS}]+(?:[{CONSONANTS}][{VOWELS}]+)*[{CODAS}]?")
REQUIRED = {"id", "word", "reading_ja", "part_of_speech", "meaning_ja", "domain",
            "word_type", "components", "etymology", "etymology_status", "cultural_notes",
            "translation_type", "status", "origin"}

def validate(data):
    entries = data["entries"]
    ids = set()
    words = set()
    affixes = {s["form"] for s in data["suffixes"]}
    for entry in entries:
        assert REQUIRED <= entry.keys(), entry
        word, ident = entry["word"], entry["id"]
        assert re.fullmatch(r"LIL-\d{4,}", ident) and ident not in ids, ident
        assert WORD.fullmatch(word) and word not in words, word
        ids.add(ident); words.add(word)
        assert entry["part_of_speech"] in data["part_of_speech_labels"], word
        assert entry["domain"] and set(entry["domain"]) <= data["domain_labels"].keys(), word
        assert entry["status"] in STATUS and entry["translation_type"] in TRANSLATION, word
        assert entry["word_type"] in TYPES, word
        assert entry["etymology_status"] in {"confirmed", "provisional", "unresolved"}, word
        assert (entry["etymology"] is None) == (entry["etymology_status"] == "unresolved"), word
        assert entry["origin"] in {"discussion", "initial_draft"}, word
        assert entry["reading_ja"] and entry["meaning_ja"], word
    for entry in entries:
        parts = entry["components"]
        if entry["word_type"] == "root":
            assert not parts, entry
        else:
            assert len(parts) >= 2 and set(parts) <= words | affixes, entry
            assert "".join(part.lstrip("-") for part in parts) == entry["word"], entry
            assert entry["word_type"] == ("derived" if any(p in affixes for p in parts) else "compound"), entry
    for line in (ROOT / "grammar.md").read_text(encoding="utf-8").splitlines():
        if re.match(r"^\| [A-Z][a-z]+ ", line):
            sentence = line.split("|")[1].strip()
            missing = set(re.findall(r"[a-z]+", sentence.lower())) - words
            assert not missing, (sentence, missing)
    assert {"ela", "rauna"} <= {e["word"] for e in entries if e["status"] == "confirmed"}
    return entries

def option(value, label):
    return f'<option value="{E(value)}">{E(label)}</option>'

def render(data, entries):
    domains, pos = data["domain_labels"], data["part_of_speech_labels"]
    script = ROOT / "script"
    glyphs = json.loads((script / "glyphs.json").read_text(encoding="utf-8"))["glyphs"]
    mapping = {g["latin"]: chr(int(g["codepoint"], 16)) for g in glyphs}
    font = base64.b64encode((script / "LilStandard-Regular.woff2").read_bytes()).decode("ascii")
    cards = []
    for e in sorted(entries, key=lambda x: x["word"]):
        labels = " / ".join(domains[d] for d in e["domain"])
        native = "".join(mapping[c] for c in e["word"])
        fields = [("語の種類", TYPES[e["word_type"]])]
        if e["components"]:
            fields.append(("構成", " + ".join(e["components"])))
        if e["etymology"]:
            fields.append(("語源（" + STATUS.get(e["etymology_status"], "未決") + "）", e["etymology"]))
        else:
            fields.append(("語源", "未決"))
        if e["cultural_notes"]:
            fields.append(("文化・用法", e["cultural_notes"]))
        fields.append(("翻訳", TRANSLATION[e["translation_type"]]))
        details = "".join(f"<dt>{E(k)}</dt><dd>{E(v)}</dd>" for k,v in fields)
        search = " ".join([e["word"], native, e["reading_ja"], e["meaning_ja"], labels,
                           pos[e["part_of_speech"]], e["etymology"] or "", e["cultural_notes"] or "",
                           " ".join(e["components"]), e["id"]])
        cards.append(
            f'<li class="entry" id="{E(e["id"])}" data-search="{E(search)}" '
            f'data-domain="{E(" ".join(e["domain"]))}" data-pos="{E(e["part_of_speech"])}" '
            f'data-status="{E(e["status"])}" data-type="{E(e["translation_type"])}">'
            f'<div class="headword"><span class="lil-native" aria-hidden="true">{E(native)}</span><strong>{E(e["word"])}</strong><span>{E(e["reading_ja"])}</span></div>'
            f'<div class="definition"><p>{E(e["meaning_ja"])}</p><div class="tags"><span>{E(pos[e["part_of_speech"]])}</span><span>{E(labels)}</span>'
            f'{"<span class=world>世界固有</span>" if e["translation_type"]=="world_specific" else ""}</div>'
            f'<details><summary>語源・用法・ID</summary><dl>{details}<dt>ID</dt><dd>{E(e["id"])}</dd></dl></details></div>'
            f'<div class="state {E(e["status"])}">{STATUS[e["status"]]}</div></li>')
    gaps = "".join(f'<li><strong>{E(g["concept_ja"])}</strong><span>{E(g["note"])}</span></li>' for g in data["translation_gaps"])
    counts = collections.Counter(e["status"] for e in entries)
    replacements = {
        "@@VERSION@@": E(data["version"]), "@@DATE@@": E(data["updated"]),
        "@@TOTAL@@": str(len(entries)), "@@CONFIRMED@@": str(counts["confirmed"]),
        "@@PROVISIONAL@@": str(counts["provisional"]),
        "@@DOMAINS@@": "".join(option(k,v) for k,v in domains.items()),
        "@@POS@@": "".join(option(k,v) for k,v in pos.items()),
        "@@ENTRIES@@": "\n".join(cards),
        "@@GAPS@@": gaps,
        "@@PRINCIPLE@@": E(data["principle"]), "@@FONT@@": font,
    }
    template = (ROOT / "dictionary_template.html").read_text(encoding="utf-8")
    for k,v in replacements.items():
        assert k in template, k
        template = template.replace(k,v)
    assert not re.search(r"@@[A-Z_]+@@", template)
    return template

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Validate and check that generated HTML is up to date.")
    args = parser.parse_args()
    data = json.loads((ROOT / "lexicon.json").read_text(encoding="utf-8"))
    entries = validate(data)
    rendered = render(data, entries)
    target = ROOT / "index.html"
    if args.check:
        if not target.exists() or target.read_text(encoding="utf-8") != rendered:
            raise SystemExit("index.html is stale; run without --check")
    else:
        target.write_text(rendered, encoding="utf-8")
    counts = collections.Counter(e["status"] for e in entries)
    print(f"OK: {len(entries)} entries; {counts['confirmed']} confirmed, {counts['provisional']} provisional.")

if __name__ == "__main__":
    main()

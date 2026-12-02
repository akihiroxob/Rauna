#!/usr/bin/env python3
"""Extract summary statistics from existing simulation stdout files."""
import csv
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).parent / "results"
rows = []
for p in sorted(root.glob("*.txt")):
    raw = p.read_text()
    t = re.search(r"^TOTAL (.*)$", raw, flags=re.M)
    per = re.search(r"^mean_period_days (.*)$", raw, flags=re.M)
    spin = re.search(r"^SPIN (.*)$", raw, flags=re.M)
    if not t or not per:
        raise ValueError(f"Incomplete simulation: {p.name}")
    row = {"case": p.stem, "fail_marker": str(bool(re.search(r"^FAIL",raw,re.M))).lower()}
    for prefix, match in (("", t), ("period_days_", per), ("spin_", spin)):
        if match is None:
            continue
        for key, val in re.findall(r"([A-Za-z0-9_]+)=([^\s]+)", match.group(1)):
            if ".." in val:
                lo, hi = val.split("..")
                row[prefix + key + "_min"] = lo
                row[prefix + key + "_max"] = hi
            else:
                row[prefix + key] = val
    rows.append(row)
if not rows:
    raise ValueError("No logs")
fields = list(dict.fromkeys(key for row in rows for key in row))
with (root / "summary.csv").open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
print(f"{len(rows)} cases → {root / 'summary.csv'}")

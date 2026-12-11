"""CLI: python run_template.py drawing.json template.xlsx out.xlsx [wall_height_m]"""
import json, sys
from pathlib import Path
from export.template import fill_template
from pipeline import analyse_drawing

if len(sys.argv) < 4: sys.exit("Usage: python run_template.py <ingested.json> <template.xlsx> <out.xlsx> [wall_height_m]")
P = {"wall_height_m": float(sys.argv[4])} if len(sys.argv) > 4 else {}
res = analyse_drawing(json.load(open(sys.argv[1])), P, name=Path(sys.argv[1]).stem[:40])
info = fill_template(sys.argv[2], sys.argv[3], [res])
print("wrote", sys.argv[3], "| BOQ item rows kept:", info["item_rows"], "| rows filled:", len(info["linked"]), "| sheets removed:", len(info["removed_sheets"]))
for code, row, item in info["linked"]: print(f"   {code:7} (BOQ row {row}) <- {item}")
print("COVERAGE (share of the reference BOQ value):")
for m, v in sorted(info["coverage"].items(), key=lambda z: -z[1]["weight"]):
    print(f"   {m:11} rows {v['rows']:3} filled {v['filled']:2}  share {v['weight']/info['total_weight']:6.1%}  reached {v['filled_weight']/info['total_weight']:6.1%}" if info["total_weight"] else f"   {m:11} rows {v['rows']:3} filled {v['filled']:2}")
if info["total_weight"]: print(f"   TOTAL reached: {sum(v['filled_weight'] for v in info['coverage'].values())/info['total_weight']:.1%} of the reference value")
if info["missing"]: print("NOT FOUND in template:", info["missing"])
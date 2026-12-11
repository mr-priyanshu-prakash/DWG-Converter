"""CLI: python run_demo.py drawing.json out.xlsx [wall_height_m] [view_id]  (JSON from run_ingest.py)"""
import json, sys
from pathlib import Path
from export.excel import write_workbook
from pipeline import analyse_drawing

if len(sys.argv) < 3: sys.exit("Usage: python run_demo.py <ingested.json> <out.xlsx> [wall_height_m] [view_id]")
P = {}
if len(sys.argv) > 3: P["wall_height_m"] = float(sys.argv[3])
if len(sys.argv) > 4: P["view"] = int(sys.argv[4])
res = analyse_drawing(json.load(open(sys.argv[1])), P, name=Path(sys.argv[1]).stem[:40])
write_workbook(sys.argv[2], [res], "Quantity take-off (proof of concept)")
print("wrote", sys.argv[2]); print("unit", res["unit"], "|", res["unit_note"], "| view", res["view"], "| wall layers", res["wall_layers"])
g = res["group"]; print("wall group:", g and f"{g['thickness']*res['f']*1000:.0f} mm, centre length {g['centre_length_equiv']*res['f']:.1f} m")
from collections import OrderedDict
net = OrderedDict()
for l in res["lines"]:
    n = net.setdefault(l["item"], {"qty": 0.0, "unit": l["unit"], "name": "", "status": l["status"]}); n["qty"] += l["qty"]; n["name"] = n["name"] or l["item_name"]
for k, n in net.items(): print(f"  {k:22} {n['unit']:5} {n['qty']:12.2f}  [{n['status']}]  {n['name']}")
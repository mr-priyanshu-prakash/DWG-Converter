"""CLI: python run_classify.py drawing.json -> element summary + unclassified layers."""
import json, sys
from classify.rules_based import classify_all, summarise

if len(sys.argv) != 2:
    sys.exit("Usage: python run_classify.py <ingested drawing.json>")
d = json.load(open(sys.argv[1]))
u = d["meta"]["units"]; f = 0.001 if u.get("suggested") == "mm" or u.get("meters_per_unit") == 0.001 else (u.get("meters_per_unit") or 1)
print(f"unit assumption: {f} m per unit (confirm in the app)\n")
S = summarise(classify_all(d["entities"]))
print(f"{'element':32}{'group':9}{'n':>6}  {'length m':>10} {'area m2':>10}  entity types")
for el, s in sorted(S.items(), key=lambda x: (x[1]["group"] != "measure", -x[1]["count"])):
    print(f"{el:32}{s['group']:9}{s['count']:>6}  {s['length']*f:>10.1f} {s['area']*f*f:>10.1f}  {dict(s['by_type'])}")
if "unclassified" in S:
    print("\nUNCLASSIFIED layers:", dict(S["unclassified"]["layers"]))
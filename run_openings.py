"""CLI: python run_openings.py drawing.json view_id [metres_per_unit=0.001] [wall_layers]"""
import json, sys
from collections import Counter
from elements.walls import analyse, collect_segments
from elements.openings import classify_openings, parse_count_notes, parse_schedule, reconcile_claims

if len(sys.argv) < 3:
    sys.exit("Usage: python run_openings.py <ingested.json> <view_id> [metres_per_unit] [wall layers, comma separated]")
d = json.load(open(sys.argv[1])); view = int(sys.argv[2]); f = float(sys.argv[3]) if len(sys.argv) > 3 else 0.001
layers = set(sys.argv[4].split(",")) if len(sys.argv) > 4 else None
E = d["entities"]
w = analyse(collect_segments(E, view=view, layers=layers), 0.05 / f, 0.60 / f, 0.3 / f, 0.5 / f, 8.0 / f)
sched = parse_schedule(E)
print("SCHEDULE:", sched["heading"] if sched else None)
for r in (sched or {"rows": []})["rows"]:
    print(f"   {str(r['type'] or '-'):6} width {r['width']} height {r['height']} sill {r['sill']}  [{r['kind']}]  {str(r['desc'])[:48]}")
c = classify_openings(w["openings"], E, (sched or {"rows": []})["rows"], f, view=view)
print(f"\nOPENINGS in view {view}: {len(c)}")
tot = Counter(); area = Counter()
for o in c:
    tot[o["kind"]] += 1
    if o["schedule"] and o["schedule"]["height"]: area[o["kind"]] += o["width"] * f * o["schedule"]["height"] * 0.001
for k, n in tot.most_common():
    ev = Counter(o["evidence"][0].split(" ")[0] for o in c if o["kind"] == k); cf = sorted({o["confidence"] for o in c if o["kind"] == k})
    sz = {(o["width"] * f, o["schedule"]["height"] * 0.001 if o["schedule"] else None) for o in c if o["kind"] == k}
    print(f"   {k:16} {n:3}  evidence {dict(ev)}  confidence {cf}  size(m) {sorted(sz, key=str)[:2]}  opening area {area[k]:.1f} m2")
print("\nLINES:", dict(Counter((o["line"], o["kind"]) for o in c)))
print("\nDRAWING'S OWN COUNT NOTES:")
for r in reconcile_claims(parse_count_notes(E, view=view), c):
    print(f"   '{r['label']} - {r['count']} NOS.' -> {'SUPPORTED by geometry on ' + str(r['lines']) if r['supported'] else 'NOT supported'} (all {r['kind']} openings: {r['total_of_kind']})")
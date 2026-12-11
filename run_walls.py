"""CLI: python run_walls.py drawing.json [view_id] [unit_m=0.001] [layer,layer,...]"""
import json, sys
from collections import Counter
from elements.walls import analyse, collect_segments

if len(sys.argv) < 2:
    sys.exit("Usage: python run_walls.py <ingested.json> [view_id] [metres_per_unit] [layers]")
d = json.load(open(sys.argv[1]))
view = int(sys.argv[2]) if len(sys.argv) > 2 else None
f = float(sys.argv[3]) if len(sys.argv) > 3 else 0.001
layers = set(sys.argv[4].split(",")) if len(sys.argv) > 4 else None
segs = collect_segments(d["entities"], view=view, layers=layers)
r = analyse(segs, t_min=0.05 / f, t_max=0.60 / f, min_overlap=0.3 / f, g_min=0.5 / f, g_max=8.0 / f)
print(f"segments {len(segs)} -> wall pieces {len(r['pieces'])}, junctions {r['junctions']}, total plan area {r['area']*f*f:.1f} m2")
for g in r["groups"]:
    print(f"  thickness {g['thickness']*f*1000:.0f} mm: {g['pieces']} pieces, area {g['area']*f*f:.1f} m2, equivalent centre length {g['centre_length_equiv']*f:.1f} m")
w = Counter(round(o["width"] * f * 10) / 10 for o in r["openings"])
print(f"openings (gaps 0.5-8 m): {len(r['openings'])}; widths m: {sorted(w.items())[:10]}")
print("layers used by walls:", Counter(l for p in r["pieces"] for l in p["layers"]).most_common(5))
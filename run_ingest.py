"""CLI: python run_ingest.py drawing.dwg  -> prints summary, writes <name>.json"""
import json, logging, sys
from pathlib import Path
from ingest.pipeline import ingest
from ingest.convert import IngestError

if len(sys.argv) != 2:
    sys.exit("Usage: python run_ingest.py <drawing.dwg or .dxf>")
logging.basicConfig(level=logging.INFO)
try:
    d = ingest(sys.argv[1])
except IngestError as e:
    sys.exit(f"ERROR: {e}")
out = Path(sys.argv[1]).with_suffix(".json")
out.write_text(json.dumps(d, indent=1))
print(f"wrote: {out}  (extract version {d['meta']['extract_version']})")
print("units:", d["meta"]["units"]); print("extents:", d["meta"]["extents"])
print("units verified:", d["meta"]["units"]["verified"], "| suggested:", d["meta"]["units"]["suggested"])
print("block entities:", len(d["block_entities"]))
print("entities:", len(d["entities"]), "skipped:", d["skipped_types"])
for layer, c in d["layer_counts"].items(): print(f"  {layer}: {c}")
print("views:", len(d["views"]))
for v in d["views"]:
    w, h = v["region"][2] - v["region"][0], v["region"][3] - v["region"][1]
    print(f"  #{v['id']} {v['layout']} [{v['kind']}] source={v['source']} scale={v['scale']} window={round(w)}x{round(h)} entities={v['entity_count']}",
          list(v["layer_counts"].items())[:5])
print("warnings:", d["warnings"])
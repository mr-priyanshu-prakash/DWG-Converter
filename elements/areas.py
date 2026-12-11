"""Module 4c: closed-outline areas and a generic per-layer takeoff (works on any drawing)."""
from collections import Counter, defaultdict


def area_by_layer(entities, view=None):
    g = defaultdict(lambda: {"n": 0, "area": 0.0, "largest": 0.0, "perimeter": 0.0})
    for e in entities:
        if view is not None and view not in e.get("views", []): continue
        if e.get("area") and (e.get("closed") or e["type"] == "HATCH"):
            r = g[(e["layer"], e["type"])]; r["n"] += 1; r["area"] += e["area"]; r["largest"] = max(r["largest"], e["area"])
            r["perimeter"] += e.get("length") or 0.0
    return [{"layer": k[0], "type": k[1], **v} for k, v in sorted(g.items(), key=lambda x: -x[1]["area"])]


def layer_takeoff(entities, view=None):
    """Per layer: entity count, total line length, closed area, top blocks. Generic fallback for unknown drawings."""
    g = defaultdict(lambda: {"entities": 0, "length": 0.0, "area": 0.0, "blocks": Counter()})
    for e in entities:
        if view is not None and view not in e.get("views", []): continue
        r = g[e["layer"]]; r["entities"] += 1
        if e["type"] in ("LINE", "LWPOLYLINE"): r["length"] += e.get("length") or 0.0
        if e.get("area") and (e.get("closed") or e["type"] == "HATCH"): r["area"] += e["area"]
        if e["type"] == "INSERT": r["blocks"][e["block"]] += 1
    return [{"layer": k, **{x: v[x] for x in ("entities", "length", "area")}, "blocks": dict(v["blocks"].most_common(3))}
            for k, v in sorted(g.items(), key=lambda x: -x[1]["entities"])]
"""One drawing in -> everything needed for the Excel (units, views, walls, openings, schedule, areas, quantity lines)."""
from collections import Counter
from classify.rules_based import classify_entity, load_rules
from elements.areas import area_by_layer, layer_takeoff
from elements.openings import classify_openings, parse_count_notes, parse_schedule, reconcile_claims
from elements.walls import analyse, collect_segments
from elements.footprint import detect_footprint
from quantity.engine import build_lines
from quantity.floor import floor_lines

UNIT_M = {"mm": 0.001, "cm": 0.01, "m": 1.0}


def pick_unit(data, params):
    u = data["meta"]["units"]
    if params.get("unit"): return params["unit"], UNIT_M[params["unit"]], "chosen by user"
    if u.get("suggested"): return u["suggested"], UNIT_M[u["suggested"]], "suggested by the app; user must confirm"
    m = u.get("meters_per_unit") or 1.0
    return next((k for k, v in UNIT_M.items() if v == m), "m"), m, "declared in the file" + ("" if u.get("verified") else " (not verified)")


def pick_view(data, params):
    if params.get("view") is not None: return params["view"]
    plans = [v for v in data.get("views", []) if v["kind"] == "plan"]
    big = lambda v: (v["region"][2] - v["region"][0]) * (v["region"][3] - v["region"][1])
    return max(plans, key=big)["id"] if plans else None


def analyse_drawing(data, params=None, name="drawing"):
    P = dict(params or {}); E = data["entities"]; unit, f, why = pick_unit(data, P); view = pick_view(data, P)
    rules = load_rules()
    auto = Counter(e["layer"] for e in E if (view is None or view in e.get("views", [])) and classify_entity(e, rules)["element"] == "wall")
    layers = set(P["wall_layers"]) if P.get("wall_layers") else (set(auto) if auto else None)
    if layers is None:      # never guess walls from every layer: site plans are full of double lines (roads, boundaries)
        w = {"groups": [], "openings": [], "pieces": [], "junctions": 0, "area": 0.0}
    else:
        w = analyse(collect_segments(E, view=view, layers=layers), 0.05 / f, 0.60 / f, 0.3 / f, 0.5 / f, 8.0 / f)
    groups = [g for g in w["groups"] if 0.05 <= g["thickness"] * f <= 0.6]
    if P.get("wall_thickness_mm"):
        group = min(groups, key=lambda g: abs(g["thickness"] * f * 1000 - P["wall_thickness_mm"]), default=None)
    else:
        group = max(groups, key=lambda g: g["area"], default=None)
    sched = parse_schedule(E); rows = sched["rows"] if sched else []
    ops = classify_openings(w["openings"], E, rows, f, view=view, schedule_unit_m=P.get("schedule_unit_m", 0.001))
    claims = reconcile_claims(parse_count_notes(E, view=view), ops)
    areas = area_by_layer(E, view=view)
    P.setdefault("area_map", {r["layer"]: "Canopy roofing (plan area)" for r in areas if "canopy" in r["layer"].lower()})
    lines, flags = build_lines(P, f, group, ops, areas)
    fp = detect_footprint(w["pieces"], f)
    rects = P.get("floor_rects")
    if rects is None and fp: rects = [{"name": "Main building", "L": round(fp["L"], 2), "B": round(fp["B"], 2), "source": "detected"}]
    if rects: lines += floor_lines(rects, P)
    else: flags.append("Floor area could not be detected; enter the floor rectangles (length x breadth) to get slab, joints and floor finishes.")
    if rects: flags.append("Floor group: slab thickness 0.175 m, joints every 4 m and dowels every 0.6 m are inputs taken from the reference practice; edit them if the project differs.")
    if layers is None: flags.insert(0, "Wall layers were not identified. Select the layers that contain walls to get wall, plaster and paint quantities (nothing was guessed).")
    if why != "chosen by user": flags.insert(0, f"Drawing unit: {unit} ({why}).")
    amb = sum(1 for o in ops if o["kind"] in ("unknown", "ambiguous")); low = sum(1 for o in ops if 0 < o["confidence"] < 0.7 and o["kind"] not in ("unknown", "ambiguous"))
    if amb: flags.append(f"{amb} opening(s) could not be typed; please classify them.")
    if low: flags.append(f"{low} opening(s) were typed by elimination (low confidence); please confirm.")
    for c in claims:
        flags.append(f"Drawing note '{c['label']} - {c['count']} NOS.': " + ("supported by the geometry." if c["supported"] else f"NOT matched by geometry (found {c['total_of_kind']} of that type)."))
    if not sched: flags.append("No schedule table was found; opening sizes and heights are unknown.")
    view_info = next((v for v in data.get("views", []) if v["id"] == view), None)
    return {"name": name, "unit": unit, "f": f, "unit_note": why, "view": view, "view_info": view_info, "params": P,
            "wall_layers": sorted(layers) if layers else None, "wall_groups": w["groups"], "group": group, "openings": ops,
            "schedule": sched, "claims": claims, "areas": areas, "layer_takeoff": layer_takeoff(E, view=view),
            "lines": lines, "flags": flags, "footprint": fp, "floor_rects": rects or [], "verified_unit": data["meta"]["units"].get("verified")}
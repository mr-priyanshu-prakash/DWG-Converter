"""Step 2: read a DXF with ezdxf into plain, JSON-serialisable Python dicts."""
import logging, statistics
from pathlib import Path
import ezdxf
from ezdxf import bbox, recover, units
from ezdxf import path as ezpath
from ezdxf.math import Z_AXIS, Vec3
from ezdxf.tools.text import plain_mtext
from .views import assign_views, extract_views, fallback_frames, view_stats

log = logging.getLogger(__name__)
logging.getLogger('ezdxf').setLevel(logging.ERROR)   # hide harmless converter warnings
MAX_BLOCK_ENTITIES = 200_000
EXTRACT_VERSION = "10"      # bump whenever extraction output changes; invalidates the cache
# DXF unit code -> metres per unit; 0 means the drawing does not say.
M_PER = {1: 0.0254, 2: 0.3048, 4: 0.001, 5: 0.01, 6: 1.0}  # inch, foot, mm, cm, m


def _pt(p):
    return [round(float(p[0]), 4), round(float(p[1]), 4)]


def _owcs(e, pts, z=0.0):
    """OCS -> WCS for 2D entities. Mirrored block references produce shapes with a flipped
    extrusion axis (0,0,-1); their raw coordinates are x-mirrored until converted."""
    o = e.ocs()
    if not o.transform:
        return [[round(float(x), 4), round(float(y), 4)] for x, y in pts]
    return [[round(v.x, 4), round(v.y, 4)] for v in o.points_to_wcs(Vec3(x, y, z) for x, y in pts)]


def _ocs_pt(e, v):
    return _owcs(e, [(v.x, v.y)], v.z)[0]


def _shoelace(pts):
    s = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
        s += x1 * y2 - x2 * y1
    return abs(s) / 2


def _path_len(pts, closed):
    n = len(pts) if closed else len(pts) - 1
    return sum(((pts[i][0] - pts[(i + 1) % len(pts)][0]) ** 2 +
                (pts[i][1] - pts[(i + 1) % len(pts)][1]) ** 2) ** 0.5 for i in range(n))


def _entity(e):
    """Convert one DXF entity to a dict, or None if we don't use that type."""
    t = e.dxftype()
    base = {"type": t, "layer": e.dxf.layer, "handle": e.dxf.get("handle")}
    if t == "LINE":
        s, f = _pt(e.dxf.start), _pt(e.dxf.end)
        return {**base, "start": s, "end": f, "length": round(_path_len([s, f], False), 4)}
    if t == "LWPOLYLINE":
        raw = e.get_points("xyb")
        pts = _owcs(e, [(p[0], p[1]) for p in raw], e.dxf.get("elevation", 0.0))
        closed = bool(e.closed)
        d = {**base, "points": pts, "closed": closed,
             "has_arcs": any(abs(p[2]) > 1e-9 for p in raw),
             "length": round(_path_len(pts, closed), 4)}
        if closed and len(pts) >= 3:
            d["area"] = round(_shoelace(pts), 4)   # arcs ignored; see has_arcs
        return d
    if t == "POLYLINE":
        pts = ([_pt(v) for v in e.points()] if e.is_3d_polyline else
               _owcs(e, [(v[0], v[1]) for v in e.points()], e.dxf.elevation.z if e.dxf.hasattr("elevation") else 0.0))
        closed = bool(e.is_closed)
        d = {**base, "points": pts, "closed": closed, "has_arcs": False,
             "length": round(_path_len(pts, closed), 4) if len(pts) > 1 else 0}
        if closed and len(pts) >= 3:
            d["area"] = round(_shoelace(pts), 4)
        return d
    if t == "CIRCLE":
        return {**base, "center": _ocs_pt(e, e.dxf.center), "radius": round(e.dxf.radius, 4)}
    if t == "ARC":
        return {**base, "center": _ocs_pt(e, e.dxf.center), "radius": round(e.dxf.radius, 4),
                "start_angle": round(e.dxf.start_angle, 3), "end_angle": round(e.dxf.end_angle, 3),
                "start": _pt(e.start_point), "end": _pt(e.end_point)}
    if t == "TEXT":
        return {**base, "text": e.dxf.text.strip(), "pos": _ocs_pt(e, e.dxf.insert),
                "height": round(e.dxf.height, 4)}
    if t == "MTEXT":
        return {**base, "text": e.plain_text().strip(), "pos": _pt(e.dxf.insert),
                "height": round(e.dxf.char_height, 4)}
    if t == "DIMENSION":
        try:
            m = round(float(e.get_measurement()), 4)
        except Exception:
            m = None
        return {**base, "measurement": m, "text_override": e.dxf.text,
                "pos": _pt(e.dxf.defpoint)}
    if t == "INSERT":
        attribs = {a.dxf.tag: a.dxf.text for a in e.attribs}
        return {**base, "block": e.dxf.name, "pos": _ocs_pt(e, e.dxf.insert),
                "scale": [e.dxf.xscale, e.dxf.yscale, e.dxf.zscale],
                "rotation": round(e.dxf.rotation, 3), "attribs": attribs}
    if t == "HATCH":
        areas = []
        for pth in ezpath.from_hatch(e):
            cv = [(v.x, v.y) for v in pth.control_vertices()]
            if len(cv) < 2:
                continue
            xs, ys = [v[0] for v in cv], [v[1] for v in cv]
            diag = ((max(xs) - min(xs)) ** 2 + (max(ys) - min(ys)) ** 2) ** 0.5 or 1.0
            pts = [(v.x, v.y) for v in pth.flattening(diag / 200)]
            if len(pts) >= 3:
                areas.append(_shoelace(pts))
        outer = max(areas) if areas else 0.0
        net = max(outer - (sum(areas) - outer), 0.0)     # subtract islands
        return {**base, "pattern": e.dxf.pattern_name, "solid": bool(e.dxf.solid_fill),
                "boundaries": len(areas), "area": round(net, 4)}
    if t == "MULTILEADER":
        try:
            txt = plain_mtext(e.get_mtext_content()).strip()
        except Exception:
            txt = ""
        try:
            pos = _pt(e.context.mtext.insert)
        except Exception:
            pos = None
        return {**base, "text": txt, "pos": pos}
    if t == "LEADER":
        return {**base, "vertices": [_pt(v) for v in e.vertices],
                "annotation_handle": e.dxf.get("annotation_handle")}
    return None


def safe_extents(msp):
    """Model-space bounding box that survives entities ezdxf cannot render (bad colours etc.)."""
    cache, box, bad = bbox.Cache(), bbox.BoundingBox(), 0
    for e in msp:
        try:
            b = bbox.extents([e], cache=cache)
        except Exception:
            bad += 1                                  # skip this entity, keep going
            continue
        if b.has_data:
            box.extend([b.extmin, b.extmax])
    return box, bad


RANGES = {"dimension_median": (1.0, 60.0), "extent": (10.0, 10000.0),
          "viewport_scale": (0.001, 2.0)}   # value = 1/scale, so v*f = f/scale; paper assumed in mm   # plausible size in metres
PRIORITY = {"mm": 0.001, "m": 1.0, "cm": 0.01}                          # tie-break: mm first


def _points(d):
    pts = [d[k] for k in ("start", "end", "center", "pos") if d.get(k)]
    return pts + (d.get("points") or [])


def core_extents(entities, trim=0.01):
    """Drawing size ignoring stray far-away objects (1st-99th percentile of all coordinates)."""
    pts = [p for d in entities for p in _points(d)]
    if len(pts) < 20:
        return None, 0
    X, Y = sorted(p[0] for p in pts), sorted(p[1] for p in pts)
    n = len(pts) - 1
    lo, hi = int(trim * n), int((1 - trim) * n)
    core = {"min": [X[lo], Y[lo]], "max": [X[hi], Y[hi]],
            "width": round(X[hi] - X[lo], 3), "height": round(Y[hi] - Y[lo], 3)}
    mx, my = core["width"] * 0.5, core["height"] * 0.5
    stray = sum(1 for d in entities for p in _points(d)[:1]
                if not (X[lo] - mx <= p[0] <= X[hi] + mx and Y[lo] - my <= p[1] <= Y[hi] + my))
    return core, stray


def check_units(declared_m, dims, extent_size=None, scales=()):
    """Weigh two independent signals (median DIMENSION value, overall drawing size)
    against the declared unit. Returns (verified, suggested, info)."""
    vals = [d for d in dims if d and d > 0]
    sig = {}
    if len(vals) >= 5:
        sig["dimension_median"] = statistics.median(vals)
    if extent_size:
        sig["extent"] = extent_size
    scales = [x for x in scales if x and x > 0]
    if scales:
        sig["viewport_scale"] = 1 / statistics.median(scales)
    if not sig:
        return None, None, {"method": "none", "reason": "no usable signals"}

    def ok(f):
        return all(RANGES[k][0] <= v * f <= RANGES[k][1] for k, v in sig.items())

    info = {"signals": {k: round(v, 3) for k, v in sig.items()}}
    if declared_m is not None and ok(declared_m):
        return True, None, info
    fits = [u for u, f in PRIORITY.items() if ok(f)]
    info.update({"fits": fits, "conflict": not fits})
    return False, (fits[0] if fits else None), info


def expand_blocks(msp, max_depth=3):
    """Flatten INSERTs into world-coordinate entities (position, scale, rotation applied)."""
    out, capped = [], False

    def walk(ins, depth, root):
        nonlocal capped
        if depth > max_depth or ins.dxf.name.startswith("*") or capped:
            return
        try:
            subs = list(ins.virtual_entities())
        except Exception as ex:
            log.debug("cannot explode %s: %s", ins.dxf.name, ex)
            return
        for sub in subs:
            if sub.dxf.layer == "0":                       # layer 0 inherits the INSERT's layer
                sub.dxf.layer = root.dxf.layer
            if sub.dxftype() == "INSERT":
                walk(sub, depth + 1, root)
                continue
            try:
                d = _entity(sub)
            except Exception:
                continue
            if d:
                d.update({"from_block": ins.dxf.name, "parent": root.dxf.get("handle")})
                out.append(d)
                if len(out) >= MAX_BLOCK_ENTITIES:
                    capped = True
                    return

    for e in msp.query("INSERT"):
        walk(e, 0, e)
    return out, capped


def extract(dxf_path: Path, expand: bool = True) -> dict:
    """Return the full drawing as a dict: meta, layers, entities, block_entities, warnings."""
    doc, auditor = recover.readfile(str(dxf_path))   # tolerant of slightly broken files
    warnings = []
    if auditor.has_errors:
        warnings.append(f"DXF had {len(auditor.errors)} structural errors (auto-repaired).")

    code = int(doc.units)
    name = units.decode(code) if code else "Unitless"
    msp = doc.modelspace()
    ext, bad_bbox = safe_extents(msp)
    if bad_bbox:
        warnings.append(f"{bad_bbox} entities could not be measured for the drawing extents.")
    extents = None
    if ext.has_data:
        extents = {"min": _pt(ext.extmin), "max": _pt(ext.extmax),
                   "width": round(ext.size.x, 3), "height": round(ext.size.y, 3)}
    unit_info = {"insunits_code": code, "name": name, "known": code in M_PER,
                 "meters_per_unit": M_PER.get(code)}

    layers = {l.dxf.name: {"color": l.dxf.color, "off": l.is_off(), "frozen": l.is_frozen()}
              for l in doc.layers}

    entities, skipped, failed = [], {}, {}
    for e in msp:
        try:
            d = _entity(e)
        except Exception as ex:                  # one bad entity must not kill the job
            failed[e.dxftype()] = failed.get(e.dxftype(), 0) + 1
            log.debug("skip %s %s: %s", e.dxftype(), e.dxf.get("handle"), ex)
            continue
        if d is None:
            skipped[e.dxftype()] = skipped.get(e.dxftype(), 0) + 1
        else:
            entities.append(d)
    if failed:
        warnings.append(f"Some entities could not be read: {failed}")

    stray_blocks = 0
    views = extract_views(doc)                   # needed early: viewport scales are a unit signal
    # Unit sanity check (declared unit vs real dimension values)
    dims = [d["measurement"] for d in entities if d["type"] == "DIMENSION"]
    core, stray = core_extents(entities)
    ref = core or extents
    size = max(ref["width"], ref["height"]) if ref else None
    if stray:
        warnings.append(f"{stray} entities lie far outside the main drawing area (stray objects).")
    scales = [v["scale"] for v in views if v["scale"]]
    verified, suggested, uinfo = check_units(unit_info["meters_per_unit"], dims, size, scales)
    unit_info.update({"verified": verified, "suggested": suggested, "check": uinfo})
    if verified is False and uinfo.get("conflict"):
        warnings.append(f"Unit evidence conflicts (declared '{name}'; signals {uinfo['signals']}). "
                        "The drawing may mix scales. User must choose the unit.")
    elif verified is False:
        also = [u for u in uinfo["fits"] if u != suggested]
        warnings.append(f"Declared unit '{name}' does not fit the drawing (signals {uinfo['signals']}); "
                        f"suggested '{suggested}'" + (f" (also fits: {also})" if also else "") +
                        ". User must confirm.")
    elif verified is None and not unit_info["known"]:
        warnings.append("Drawing units are undefined and could not be inferred; user must confirm.")

    block_entities, capped = ([], False)
    if expand:
        block_entities, capped = expand_blocks(msp)
        if capped:
            warnings.append(f"Block expansion stopped at {MAX_BLOCK_ENTITIES} entities.")

    if not views:
        views = fallback_frames(entities)
        warnings.append("No paper-space viewports found; sheets were detected from frame outlines."
                        if views else "No sheets or views could be detected; the whole drawing is one view.")
    if core and block_entities:
        mx, my = core["width"] * 0.5, core["height"] * 0.5
        stray_blocks = sum(1 for b in block_entities for p in _points(b)[:1]
                           if not (core["min"][0] - mx <= p[0] <= core["max"][0] + mx and
                                   core["min"][1] - my <= p[1] <= core["max"][1] + my))
        if stray_blocks:
            warnings.append(f"{stray_blocks} block entities lie outside the main drawing area.")
    assign_views(entities, views); assign_views(block_entities, views)
    view_stats(views, entities, block_entities)

    counts = {}
    for d in entities:
        k = d["layer"]; counts.setdefault(k, {}); counts[k][d["type"]] = counts[k].get(d["type"], 0) + 1

    return {"meta": {"extract_version": EXTRACT_VERSION, "dxf_version": doc.dxfversion, "units": unit_info, "extents": extents,
                     "core_extents": core, "stray_entities": stray, "stray_block_entities": stray_blocks,
                     "layouts": doc.layout_names(),
                     "blocks": [b.name for b in doc.blocks if not b.name.startswith("*")]},
            "layers": layers, "layer_counts": counts, "entities": entities,
            "block_entities": block_entities, "views": views, "skipped_types": skipped, "warnings": warnings}
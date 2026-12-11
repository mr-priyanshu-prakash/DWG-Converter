"""Module 1.2: split a drawing into sheets/views.
Primary: paper-space layouts -> VIEWPORT entities (exact model-space window, scale, frozen layers).
Fallback: large closed polylines on a sheet/border layer (when the file has no usable viewports)."""
import re
from collections import Counter

# order matters: first match wins
KIND_RULES = [("bracket_plan", r"bracket"), ("roof_plan", r"roof"),
              ("section_elevation", r"\bele|\bsec|elevation|section"),
              ("detail", r"detail"), ("plan", r"plan|ground|floor|layout|master")]
FRAME_LAYER = re.compile(r"sheet|border|frame", re.I)


def classify_kind(name, texts=()):
    for source in (name or "", " ".join(texts)):
        s = source.lower()
        for kind, pat in KIND_RULES:
            if re.search(pat, s):
                return kind
    return "unknown"


def _points(d):
    pts = [d[k] for k in ("start", "end", "center", "pos") if d.get(k)]
    return pts + (d.get("points") or [])


def _layout_texts(layout, limit=12):
    out = []
    for e in layout.query("TEXT MTEXT"):
        t = (e.plain_text() if e.dxftype() == "MTEXT" else e.dxf.text).strip()
        if t:
            out.append(t[:80])
        if len(out) >= limit:
            break
    return out


def extract_views(doc):
    """One view per real viewport in every paper-space layout."""
    views = []
    for layout in doc.layouts:
        if layout.is_modelspace:
            continue
        texts = _layout_texts(layout)
        for vp in layout.query("VIEWPORT"):
            if vp.dxf.id == 1:                                   # the paper-space overview viewport
                continue
            w, h, vh = vp.dxf.width, vp.dxf.height, vp.dxf.view_height
            if not (w > 0 and h > 0 and vh > 0):
                continue
            c, t = vp.dxf.view_center_point, vp.dxf.view_target_point
            cx, cy = c.x + t.x, c.y + t.y
            hh = vh / 2; hw = hh * w / h
            views.append({"id": len(views), "layout": layout.name, "source": "viewport",
                          "kind": classify_kind(layout.name, texts),
                          "region": [round(cx - hw, 3), round(cy - hh, 3), round(cx + hw, 3), round(cy + hh, 3)],
                          "scale": round(h / vh, 8), "twist": round(vp.dxf.get("view_twist_angle", 0.0), 3),
                          "frozen_layers": sorted(vp.frozen_layers), "titles": texts})
    return views


def _bbox(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return [min(xs), min(ys), max(xs), max(ys)]


def _iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union else 0


def fallback_frames(entities, min_rel_area=0.2):
    """Sheet frames = the biggest closed polylines on a SHEETS/BORDER/FRAME layer; duplicates merged."""
    cand = [(_bbox(e["points"]), e) for e in entities
            if e["type"] == "LWPOLYLINE" and e.get("closed") and e.get("points")
            and FRAME_LAYER.search(e["layer"])]
    if not cand:
        return []
    area = lambda b: (b[2] - b[0]) * (b[3] - b[1])
    biggest = max(area(b) for b, _ in cand)
    boxes = []
    for b, _ in sorted(cand, key=lambda x: -area(x[0])):
        if area(b) >= min_rel_area * biggest and all(_iou(b, o) < 0.8 for o in boxes):
            boxes.append(b)
    boxes.sort(key=lambda b: (round(b[1], -3), b[0]))            # reading order
    return [{"id": i, "layout": None, "source": "frame", "kind": "unknown",
             "region": [round(v, 3) for v in b], "scale": None, "twist": 0.0,
             "frozen_layers": [], "titles": []} for i, b in enumerate(boxes)]


def assign_views(entities, views):
    """Tag each entity with the ids of the views that show it (inside the window, layer not frozen)."""
    for e in entities:
        pts = _points(e)
        if not pts:
            continue
        x, y = pts[0]
        for v in views:
            r = v["region"]
            if r[0] <= x <= r[2] and r[1] <= y <= r[3] and e["layer"] not in v["frozen_layers"]:
                e.setdefault("views", []).append(v["id"])


def view_stats(views, *entity_lists):
    for v in views:
        v["layer_counts"] = dict(Counter(e["layer"] for L in entity_lists for e in L
                                         if v["id"] in e.get("views", [])).most_common())
        v["entity_count"] = sum(v["layer_counts"].values())
    return views
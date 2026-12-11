"""Building footprint from the long wall lines: the rectangle spanned by the outermost long horizontal and vertical walls."""
import math


def detect_footprint(pieces, f, min_len_m=50.0, min_span_m=10.0, tol=0.05, offset_bin_m=1.0):
    """Walls are cut into short pieces by door/window gaps, so pieces on the same centre line are joined into runs first."""
    runs = {}
    for p in pieces:
        (x0, y0), (x1, y1) = p["p0"], p["p1"]
        if abs(y1 - y0) <= tol * abs(x1 - x0): k, off, lo, hi = "H", (y0 + y1) / 2, min(x0, x1), max(x0, x1)
        elif abs(x1 - x0) <= tol * abs(y1 - y0): k, off, lo, hi = "V", (x0 + x1) / 2, min(y0, y1), max(y0, y1)
        else: continue
        key = (k, round(off * f / offset_bin_m)); r = runs.setdefault(key, {"k": k, "offs": [], "lo": lo, "hi": hi})
        r["offs"].append(off); r["lo"] = min(r["lo"], lo); r["hi"] = max(r["hi"], hi)
    long_runs = [r for r in runs.values() if (r["hi"] - r["lo"]) * f >= min_len_m]
    H = [sum(r["offs"]) / len(r["offs"]) for r in long_runs if r["k"] == "H"]; V = [sum(r["offs"]) / len(r["offs"]) for r in long_runs if r["k"] == "V"]
    if not H or not V: return None
    w, l = (max(V) - min(V)) * f, (max(H) - min(H)) * f
    if w < min_span_m or l < min_span_m: return None
    return {"x0": min(V), "x1": max(V), "y0": min(H), "y1": max(H), "width_m": w, "length_m": l, "L": max(w, l), "B": min(w, l),
            "area_m2": w * l, "walls_used": len(long_runs), "note": "rectangle between the outermost long wall centre lines"}
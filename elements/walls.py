"""Module 4a: walls and wall openings from raw geometry. Layer-agnostic: a wall is a pair of parallel
lines a plausible thickness apart. All lengths are in drawing units; pass thresholds in the same units.
Plan area = union of wall rectangles + corner/T-junction squares, so no junction correction is needed by hand
(the result equals the book's centre-line method)."""
import math
from collections import defaultdict
from shapely.geometry import Polygon
from shapely.ops import unary_union

ANG_TOL = 0.004          # radians (0.23 degrees)


def collect_segments(entities, view=None, layers=None, min_len=0.0):
    """Straight edges of LINEs and LWPOLYLINEs (arcs and bulges are ignored for now)."""
    out = []
    for e in entities:
        if view is not None and view not in e.get("views", []):
            continue
        if layers is not None and e["layer"] not in layers:
            continue
        if e["type"] == "LINE":
            edges = [(e["start"], e["end"])]
        elif e["type"] == "LWPOLYLINE" and e.get("points"):
            P = e["points"]; edges = [(P[i], P[i + 1]) for i in range(len(P) - 1)]
            if e.get("closed") and len(P) > 2:
                edges.append((P[-1], P[0]))
        else:
            continue
        for a, b in edges:
            if math.dist(a, b) >= min_len:
                out.append({"a": tuple(a), "b": tuple(b), "layer": e["layer"], "handle": e.get("handle")})
    return out


def find_pieces(segs, t_min, t_max, min_overlap):
    """Pairs of near-parallel segments t_min..t_max apart that overlap by at least min_overlap."""
    S = []
    for s in segs:
        (ax, ay), (bx, by) = s["a"], s["b"]
        L = math.hypot(bx - ax, by - ay)
        if L > 0:
            S.append((math.atan2(by - ay, bx - ax) % math.pi, ax, ay, bx, by, s))
    S.sort(key=lambda x: x[0]); n = len(S); raw = []

    def pair(i, j):
        th, ax, ay, bx, by, si = S[i]; _, cx, cy, dx, dy, sj = S[j]
        ux, uy = math.cos(th), math.sin(th); nx, ny = -uy, ux
        off_i = ax * nx + ay * ny; off_j = ((cx * nx + cy * ny) + (dx * nx + dy * ny)) / 2
        d = abs(off_j - off_i)
        if not t_min <= d <= t_max:
            return
        ti = sorted((ax * ux + ay * uy, bx * ux + by * uy)); tj = sorted((cx * ux + cy * uy, dx * ux + dy * uy))
        lo, hi = max(ti[0], tj[0]), min(ti[1], tj[1])
        if hi - lo >= min_overlap:
            raw.append({"th": th, "u": (ux, uy), "n": (nx, ny), "off": (off_i + off_j) / 2, "t": d, "lo": lo, "hi": hi,
                        "layers": {si["layer"], sj["layer"]}, "handles": [si["handle"], sj["handle"]]})

    for i in range(n):
        for j in range(i + 1, n):
            if S[j][0] - S[i][0] > ANG_TOL:
                break
            pair(i, j)
        if S[i][0] < ANG_TOL:                                        # wrap-around near 180 degrees
            for j in range(n - 1, i, -1):
                if S[i][0] + math.pi - S[j][0] > ANG_TOL:
                    break
                pair(i, j)
    return _merge(raw, t_min)


def _merge(raw, t_min):
    """Merge duplicate/overlapping pieces that lie on the same centre line (never across a gap)."""
    q = max(t_min / 4, 1e-9); groups = defaultdict(list)
    for r in raw:
        groups[(round(r["th"] / 0.01), round(r["off"] / q), round(r["t"] / q))].append(r)
    pieces = []
    for g in groups.values():
        g.sort(key=lambda r: r["lo"]); cur = dict(g[0], layers=set(g[0]["layers"]), handles=list(g[0]["handles"]))
        for r in g[1:]:
            if r["lo"] <= cur["hi"] + 1e-6:
                cur["hi"] = max(cur["hi"], r["hi"]); cur["layers"] |= r["layers"]; cur["handles"] += r["handles"]
            else:
                pieces.append(cur); cur = dict(r, layers=set(r["layers"]), handles=list(r["handles"]))
        pieces.append(cur)
    for p in pieces:
        (ux, uy), (nx, ny) = p["u"], p["n"]
        p["p0"] = (ux * p["lo"] + nx * p["off"], uy * p["lo"] + ny * p["off"])
        p["p1"] = (ux * p["hi"] + nx * p["off"], uy * p["hi"] + ny * p["off"])
        p["len"] = p["hi"] - p["lo"]
    return pieces


def _rect(c, ax, ay, hx, hy):
    """Rectangle centred at c with half-size hx along unit axis ax and hy along ay."""
    return Polygon([(c[0] + sx * hx * ax[0] + sy * hy * ay[0], c[1] + sx * hx * ax[1] + sy * hy * ay[1])
                    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


def _junctions(pieces):
    """Squares at corners/T-junctions where the ends of two perpendicular walls meet."""
    out = []
    for i, X in enumerate(pieces):
        for Y in pieces[i + 1:]:
            if abs(X["u"][0] * Y["u"][0] + X["u"][1] * Y["u"][1]) > 0.03:
                continue
            tol = 0.3 * min(X["t"], Y["t"])
            for ex, sx in ((X["p0"], -1), (X["p1"], 1)):
                for ey, sy in ((Y["p0"], -1), (Y["p1"], 1)):
                    if math.dist(ex, ey) > X["t"] + Y["t"]:
                        continue
                    # intersection of the two centre lines
                    d = X["u"][0] * Y["u"][1] - X["u"][1] * Y["u"][0]
                    s = ((ey[0] - ex[0]) * Y["u"][1] - (ey[1] - ex[1]) * Y["u"][0]) / d
                    I = (ex[0] + s * X["u"][0], ex[1] + s * X["u"][1])
                    if abs(math.dist(I, ex) - Y["t"] / 2) <= tol and abs(math.dist(I, ey) - X["t"] / 2) <= tol \
                            and (I[0] - ex[0]) * sx * X["u"][0] + (I[1] - ex[1]) * sx * X["u"][1] >= -tol:
                        out.append((X, Y, _rect(I, X["u"], Y["u"], Y["t"] / 2, X["t"] / 2)))
    return out


def _openings(pieces, g_min, g_max):
    runs = defaultdict(list); q = 1e-9
    for p in pieces:
        runs[(round(p["th"] / 0.01), round(p["off"] / max(p["t"] / 4, q)), round(p["t"] / max(p["t"] / 4, q)))].append(p)
    res = []
    for run in runs.values():
        run.sort(key=lambda r: r["lo"])
        for a, b in zip(run, run[1:]):
            gap = b["lo"] - a["hi"]
            if g_min <= gap <= g_max:
                (ux, uy), (nx, ny) = a["u"], a["n"]; m = (a["hi"] + b["lo"]) / 2
                res.append({"width": gap, "thickness": a["t"], "centre": (ux * m + nx * a["off"], uy * m + ny * a["off"]),
                            "angle_deg": math.degrees(a["th"]), "layers": sorted(a["layers"] | b["layers"])})
    return res


def analyse(segs, t_min, t_max, min_overlap, g_min, g_max, group_tol=0.08):
    """Walls from segments -> thickness groups (area, equivalent centre length), openings."""
    pieces = find_pieces(segs, t_min, t_max, min_overlap)
    junc = _junctions(pieces)
    rect = lambda p: _rect(((p["p0"][0] + p["p1"][0]) / 2, (p["p0"][1] + p["p1"][1]) / 2), p["u"], p["n"], p["len"] / 2, p["t"] / 2)
    polys = [rect(p) for p in pieces] + [j[2] for j in junc]
    total = unary_union(polys).area if polys else 0.0
    ts = sorted({round(p["t"], 6) for p in pieces}); groups = []
    for t in ts:
        if groups and abs(t - groups[-1]["thickness"]) <= group_tol * groups[-1]["thickness"]:
            groups[-1]["members"].append(t)
        else:
            groups.append({"thickness": t, "members": [t]})
    for g in groups:
        ps = [p for p in pieces if round(p["t"], 6) in g["members"]]
        gp = [rect(p) for p in ps] + [j[2] for j in junc if round(j[0]["t"], 6) in g["members"]]
        g["thickness"] = sum(p["t"] * p["len"] for p in ps) / sum(p["len"] for p in ps)
        g["area"] = unary_union(gp).area; g["centre_length_equiv"] = g["area"] / g["thickness"]; g["pieces"] = len(ps)
        del g["members"]
    return {"pieces": pieces, "junctions": len(junc), "area": total, "groups": groups, "openings": _openings(pieces, g_min, g_max)}
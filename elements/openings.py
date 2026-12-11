"""Module 4b: classify wall openings and read schedules / count notes.
Evidence order for an opening: symbol or tag next to it > unique schedule width match > elimination."""
import math, re
from collections import Counter, defaultdict
from classify.rules_based import classify_entity, load_rules

COLS = [("type", r"^(type|mark|tag|no\.?|ref)$"), ("width", r"^(width|w)$"), ("height", r"^(height|h|ht)$"),
        ("sill", r"sill"), ("qty", r"^(qty|quantity|nos\.?|no\. of|number)$"), ("desc", r"desc|remark|material")]
NUMERIC_COLS = ("width", "height", "sill", "qty")
TAG_KINDS = {"RS": "rolling_shutter", "FD": "fire_door", "D": "door", "W": "window", "V": "ventilator", "L": "louver"}
SYNONYMS = {"dock": "rolling_shutter", "docks": "rolling_shutter", "shutter": "rolling_shutter", "shutters": "rolling_shutter",
            "door": "door", "doors": "door", "window": "window", "windows": "window"}
CLAIM = re.compile(r"([A-Za-z][A-Za-z .&/]{1,30}?)\s*[-:=]\s*(\d{1,4})\s*(?:NOS|NO|NUMBERS|UNITS)\b", re.I)


def schedule_kind(desc):
    d = (desc or "").lower()
    if "shutter" in d: return "rolling_shutter"
    if "fire" in d and "door" in d: return "fire_door"
    if "louver" in d or "louvre" in d: return "louver"
    if "door" in d or "gate" in d: return "door"
    if "window" in d or "glaz" in d: return "window"
    return "unknown"


def _num(t):
    t = t.strip()
    if re.fullmatch(r"[-\u2013\u2014\s]+", t): return None
    try: return float(t.replace(",", ""))
    except ValueError: return t


def parse_schedule(entities, heading_re=r"schedule", view=None):
    """Find a text table under a 'SCHEDULE ...' heading; returns {'heading', 'columns', 'rows'} or None."""
    T = [e for e in entities if e["type"] in ("TEXT", "MTEXT") and e.get("text") and e.get("pos")]
    heads = [e for e in T if re.search(heading_re, e["text"], re.I) and (view is None or view in e.get("views", []))]
    if not heads: return None
    h = heads[0]; hv = set(h.get("views", []))
    pool = [e for e in T if (not hv or hv & set(e.get("views", []))) and e is not h]
    groups = []                                   # rows = texts whose y is within 0.6 text heights of the row's first text
    for e in sorted(pool, key=lambda e: -e["pos"][1]):
        if groups and abs(groups[-1][0] - e["pos"][1]) <= 0.6 * e["height"]: groups[-1][1].append(e)
        else: groups.append([e["pos"][1], [e]])
    hdr = {i: g[1] for i, g in enumerate(groups)}
    best = None
    for ys, row in hdr.items():
        found = {}
        for e in row:
            for key, pat in COLS:
                if re.search(pat, e["text"].strip(), re.I) and key not in found: found[key] = e; break
        if len(found) >= 3 and (best is None or len(found) > len(best[1])): best = (row, found)
    if not best: return None
    _, cols = best; hy = min(e["pos"][1] for e in cols.values()); med_h = sorted(e["height"] for e in cols.values())[len(cols) // 2]
    body = [e for e in pool if e["pos"][1] < hy - 0.3 * med_h]
    rows = []
    for e in sorted(body, key=lambda e: -e["pos"][1]):
        if rows and abs(rows[-1]["y"] - e["pos"][1]) <= 0.9 * med_h: rows[-1]["cells"].append(e)
        else: rows.append({"y": e["pos"][1], "cells": [e]})
    num_x = {k: cols[k]["pos"][0] for k in NUMERIC_COLS if k in cols}; out = []
    for r in rows:
        rec = {k: None for k, _ in COLS}
        for c in r["cells"]:
            t = c["text"].replace("\n", " ").strip(); v = _num(t)
            if not isinstance(v, str) and (v is not None or re.fullmatch(r"[-\u2013\u2014\s]+", t)):
                if num_x: rec[min(num_x, key=lambda k: abs(num_x[k] - c["pos"][0]))] = v
            elif re.fullmatch(r"[A-Za-z]{1,4}[- ]?\d{1,3}[A-Za-z]?", t) and "type" in cols: rec["type"] = t
            else: rec["desc"] = ((rec["desc"] + " ") if rec["desc"] else "") + t
        if rec["desc"] or any(rec[k] is not None for k in NUMERIC_COLS):
            rec["kind"] = schedule_kind(rec["desc"]); out.append(rec)
    return {"heading": h["text"].strip(), "columns": list(cols), "rows": out}


def parse_count_notes(entities, view=None):
    """Notes like 'DOCKS - 18 NOS.' -> [{'label', 'count', 'kind', 'pos'}]."""
    out = []
    for e in entities:
        if e["type"] in ("TEXT", "MTEXT") and e.get("text") and (view is None or view in e.get("views", [])):
            for m in CLAIM.finditer(e["text"].replace("\n", " ")):
                lab = m.group(1).strip().lower()
                out.append({"label": m.group(1).strip(), "count": int(m.group(2)), "pos": e.get("pos"),
                            "kind": next((v for k, v in SYNONYMS.items() if lab.endswith(k)), None)})
    return out


def _line_id(o, f):
    a = math.radians(o["angle_deg"]); perp = -math.sin(a) * o["centre"][0] + math.cos(a) * o["centre"][1]
    return f"{round(o['angle_deg']) % 180}deg@{round(perp * f)}m"


def classify_openings(openings, entities, rows, f, view=None, schedule_unit_m=0.001, w_tol=0.06, rules=None):
    """Attach kind, confidence, evidence and schedule size to every opening. f = metres per drawing unit."""
    rules = rules or load_rules()
    pts = []
    for e in entities:
        if view is not None and view not in e.get("views", []): continue
        if e["type"] == "INSERT":
            k = classify_entity(e, rules)["element"]
            if k in ("rolling_shutter", "fire_door", "door", "window"): pts.append((e["pos"], k, f"symbol {e['block']} on {e['layer']}"))
        elif e["type"] in ("TEXT", "MTEXT") and e.get("pos"):
            m = re.fullmatch(r"([A-Z]{1,2})\s?-?\d{1,3}[A-Z]?", (e.get("text") or "").strip())
            if m and m.group(1) in TAG_KINDS: pts.append((e["pos"], TAG_KINDS[m.group(1)], f"tag {e['text'].strip()}"))
    res = []
    for o in openings:
        r = max(o["width"] * 0.9, 3 * o["thickness"])
        near = sorted((math.dist(p, o["centre"]), k, ev) for p, k, ev in pts if math.dist(p, o["centre"]) <= r)
        cands = [(i, row) for i, row in enumerate(rows) if row.get("width") and
                 abs(row["width"] * schedule_unit_m / f - o["width"]) <= w_tol * o["width"]]
        rec = dict(o, line=_line_id(o, f), kind=None, confidence=0.0, evidence=[], row=None)
        if near:
            rec.update(kind=near[0][1], confidence=0.9, evidence=[near[0][2]])
            rec["row"] = next((i for i, row in cands if row["kind"] == rec["kind"]), None)
        else:
            kinds = sorted({row["kind"] for _, row in cands})
            rec["cand_kinds"] = kinds
            if len(kinds) == 1: rec.update(kind=kinds[0], confidence=0.7, evidence=["schedule width match"], row=cands[0][0])
            elif kinds: rec.update(kind="ambiguous", confidence=0.3, evidence=["several schedule rows share this width"])
            else: rec.update(kind="unknown", confidence=0.1, evidence=["no symbol, tag or schedule match"])
        res.append(rec)
    marked = {r["kind"] for r in res if r["confidence"] >= 0.9}          # kinds that are drawn with symbols elsewhere
    for rec in res:
        if rec["kind"] == "ambiguous":
            left = [k for k in rec["cand_kinds"] if k not in marked]
            if len(left) == 1:
                rec.update(kind=left[0], confidence=0.5, evidence=[f"elimination: other candidates are symbol-marked ({sorted(marked & set(rec['cand_kinds']))})"])
                rec["row"] = next((i for i, row in enumerate(rows) if row["kind"] == left[0]), None)
    for rec in res:
        row = rows[rec["row"]] if rec.get("row") is not None else None
        rec["schedule"] = None if not row else {"width": row["width"], "height": row["height"], "sill": row["sill"], "desc": row["desc"]}
    return res


def reconcile_claims(claims, classified):
    """Does the drawing's own 'N NOS.' note agree with some wall line carrying N openings of that kind?"""
    per = Counter((o["line"], o["kind"]) for o in classified); out = []
    for c in claims:
        hits = [line for (line, kind), n in per.items() if kind == c["kind"] and n == c["count"]]
        total = sum(n for (_, kind), n in per.items() if kind == c["kind"])
        out.append(dict(c, supported=bool(hits), lines=hits, total_of_kind=total))
    return out
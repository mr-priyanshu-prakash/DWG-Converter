"""Module 5: quantities from detected elements, using the book's rules (rules/knowledge.py).
Every line is No x L x B x H x Factor (metres) so the Excel can show a live formula and a source."""
from collections import defaultdict
from rules.knowledge import Knowledge

KIND_NAME = {"rolling_shutter": "Rolling shutter", "fire_door": "Fire-rated steel door", "door": "Door", "window": "Window",
             "louver": "Louvre", "ventilator": "Ventilator", "unknown": "Opening (type unknown)", "ambiguous": "Opening (type ambiguous)"}
KIND_RULE = {"rolling_shutter": ("ST.ROLLSHUT", 612), "fire_door": ("ST.DOORWIN", 612), "door": ("WD.SHUTTER", 609),
             "window": ("ST.DOORWIN", 612)}
DEFAULTS = {"wall_height_m": 4.0, "plaster": True, "paint": True, "faces": 2, "schedule_unit_m": 0.001, "area_map": {}}


def _line(item, name, unit, desc, part="gross", no=1.0, l=1.0, b=1.0, h=1.0, factor=1.0, rule=None, page=None, status="measured", src=""):
    return dict(item=item, item_name=name, unit=unit, description=desc, part=part, no=no, l=l, b=b, h=h, factor=factor,
                qty=no * l * b * h * factor, rule=rule, page=page, status=status, source=src)


def build_lines(P, f, group, openings, area_rows, K=None):
    """P = parameters; f = metres per drawing unit; group = chosen wall thickness group (drawing units)."""
    K = K or Knowledge(); P = {**DEFAULTS, **P}; H = P["wall_height_m"]; lines, flags = [], []
    if group:
        t = group["thickness"] * f; Lc = group["centre_length_equiv"] * f
        ops = [o for o in openings if abs(o["thickness"] - group["thickness"]) <= 0.08 * group["thickness"]]
        span = sum(o["width"] * f for o in ops)
        grp = defaultdict(list)
        for o in ops:
            hgt = (o["schedule"]["height"] * P["schedule_unit_m"]) if o.get("schedule") and o["schedule"].get("height") else None
            grp[(o["kind"], round(o["width"] * f, 2), hgt)].append(o)
        src = f"walls found from parallel lines {t*1000:.0f} mm apart; centre length {Lc:.2f} m + {len(ops)} opening spans {span:.2f} m"
        lines.append(_line("WALL", "Masonry wall (net of openings)", "Cu.M", f"Wall {t*1000:.0f} mm thick, gross incl. opening spans, H = {H} m (assumed height)",
                           l=Lc + span, b=t, h=H, rule="WALL.M2", page=46, status="assumption", src=src))
        plaster = []
        if P["plaster"]:
            plaster.append(_line("PLASTER", "Plaster, both faces (net)", "Sq.M", f"Both faces, gross, H = {H} m", no=P["faces"], l=Lc + span, h=H,
                                 rule="FN.PLASTER", page=614, status="assumption", src="faces x centre length x height"))
        for (kind, w, hgt), g in sorted(grp.items(), key=lambda x: str(x[0])):
            n = len(g); nm = KIND_NAME.get(kind, kind)
            if hgt is None:
                flags.append(f"{n} x {nm} {w} m: no height in a schedule, so no deduction was made (add the height to deduct it).")
                continue
            hd = min(hgt, H); A = w * hgt
            if K.opening_deduction(A, "brickwork"):
                lines.append(_line("WALL", "", "Cu.M", f"Deduct {n} x {nm} {w} x {hd:g} m", part="deduction", no=-n, l=w, b=t, h=hd,
                                   rule="MAS.BRICK", page=605, src=f"{n} openings, schedule size"))
            if P["plaster"]:
                faces, reveals = K.plaster_opening(A)
                if faces:
                    plaster.append(_line("PLASTER", "", "Sq.M", f"Deduct {faces} face(s) of {n} x {nm} {w} x {hgt:g} m (area {A:.2f} Sq.M)",
                                         part="deduction", no=-n * faces, l=w, h=hgt, rule="FN.PLASTER", page=614))
                if reveals:
                    plaster += [_line("PLASTER", "", "Sq.M", f"Reveals (jambs) {nm} {w} x {hgt:g} m", part="reveal", no=2 * n, l=hgt, b=t, rule="FN.PLASTER", page=614),
                                _line("PLASTER", "", "Sq.M", f"Soffit {nm} {w} m", part="reveal", no=n, l=w, b=t, rule="FN.PLASTER", page=614)]
        lines += plaster
        if P["paint"] and plaster:
            for p in plaster:
                lines.append({**p, "item": "PAINT", "item_name": "Painting of wall surfaces (per coat)" if p["item_name"] else "",
                              "description": "Same surfaces as plaster: " + p["description"], "rule": "FN.PAINT", "page": 615})
        for (kind, w, hgt), g in sorted(grp.items(), key=lambda x: str(x[0])):
            if hgt is None: continue
            rid, pg = KIND_RULE.get(kind, ("ST.DOORWIN", 612)); nm = KIND_NAME.get(kind, kind)
            conf = min(o["confidence"] for o in g); stat = "measured" if conf >= 0.7 else "estimated"
            lines.append(_line("OPEN." + kind, f"{nm} (supply and fix)", "Sq.M", f"{len(g)} Nos {nm}, {w} x {hgt:g} m",
                               no=len(g), l=w, b=hgt, rule=rid, page=pg, status=stat,
                               src=f"{g[0]['evidence'][0]}; confidence {conf:.1f}; sizes from schedule"))
    else:
        flags.append("No wall group was selected, so wall, plaster and paint quantities were not produced.")
    for r in area_rows:
        lab = P["area_map"].get(r["layer"])
        if lab:
            lines.append(_line("AREA." + r["layer"], lab, "Sq.M", f"{r['n']} closed outline(s) on layer '{r['layer']}', plan area",
                               l=r["area"] * f * f, rule="FL.FLOOR", page=614, src=f"{r['n']} outlines, largest {r['largest']*f*f:.1f} Sq.M"))
    flags += ["Foundations, footings, columns, beams, slabs: need structural drawings; not derivable from this drawing.",
              "Reinforcement steel: needs a bar schedule; only an estimate by % of concrete is possible once concrete volumes exist."]
    if P["plaster"]: flags.append("Plaster and paint assume both faces are finished and a constant wall height (assumptions, editable).")
    return lines, flags
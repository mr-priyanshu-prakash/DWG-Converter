"""Floor group recipe: everything that follows from the slab's plan area, thickness and joint layout.
Recipes follow the reference workbook's practice (thickness, joints every 4 m, dowels every 0.6 m); the book gives the
measurement rule for each unit. All spacings are parameters the user can change."""
import math
from quantity.engine import _line

DEFAULTS = {"floor_thickness_m": 0.175, "joint_spacing_m": 4.0, "dowel_spacing_m": 0.6}


def floor_lines(rects, params=None):
    P = {**DEFAULTS, **(params or {})}; t, s, ds = P["floor_thickness_m"], P["joint_spacing_m"], P["dowel_spacing_m"]; out = []
    for r in rects:
        L, B, nm = float(r["L"]), float(r["B"]), r.get("name") or "Floor block"
        area_status = "estimated" if r.get("source") == "detected" else "input"
        src = f"{nm}: {L:g} x {B:g} m ({'detected from the long walls' if r.get('source') == 'detected' else 'entered by the user'})"
        for item, name, unit, h, kw in (("FLOOR.LDPE", "LDPE sheet under slab", "Sq.M", 1.0, dict(rule="CON.DPC", page=605)),
                                        ("FLOOR.TREAT", "Floor treatment (smooth finish)", "Sq.M", 1.0, dict(rule="FL.FLOOR", page=614)),
                                        ("FLOOR.HARDEN", "Surface hardening of slab", "Sq.M", 1.0, dict(rule="FL.FLOOR", page=614)),
                                        ("FLOOR.TOPPING", "Hard topping on slab", "Sq.M", 1.0, dict(rule="FL.FLOOR", page=614))):
            out.append(_line(item, name, unit, f"{nm}  {L:g} x {B:g} m", l=L, b=B, status=area_status, src=src, **kw))
        out.append(_line("FLOOR.CONC", "Floor concreting (slab on grade)", "Cu.M", f"{nm}  {L:g} x {B:g} x {t:g} m thick", l=L, b=B, h=t,
                         rule="CON.PCC", page=604, status="assumption", src=src + f"; thickness {t} m is an input"))
        n1, n2 = math.ceil(L / s) + 1, math.ceil(B / s) + 1
        out.append(_line("FLOOR.CJOINT", "Control joints (4 m grid)", "Rmt", f"{nm}: {n1} joints across x {B:g} m", no=n1, l=B, rule="CON.JOINT", page=605, status="assumption",
                         src=src + f"; joint spacing {s} m is an input"))
        out.append(_line("FLOOR.CJOINT", "", "Rmt", f"{nm}: {n2} joints along x {L:g} m", no=n2, l=L, rule="CON.JOINT", page=605, status="assumption", src=src))
        out.append(_line("FLOOR.DOWEL", "Dowel bars at joints", "Nos", f"{nm}: {L / s:.2f} joint lines x {B / ds:.1f} dowels per line", no=L / s, l=B / ds, status="assumption",
                         src=src + f"; practice from the reference workbook (joints {s} m, dowels {ds} m); not a book rule"))
    return out
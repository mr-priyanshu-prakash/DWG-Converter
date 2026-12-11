"""Template-driven output: the company's own BOQ workbook is the template. Its layout, item list, units, rates and
section columns stay exactly as they are; we write the measurement sheet and link the BOQ quantity cells to it."""
import re
from copy import copy
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill
from export.excel import add_audit_sheets
from rules.recipes import IMPLEMENTED, NEEDS, classify, status_text

CODE = re.compile(r"^[A-Za-z]{1,2}\s?\d+(\.\d+)?$")
GREY = PatternFill("solid", fgColor="F2F2F2"); YEL = PatternFill("solid", fgColor="FFF2CC")
# our item key -> [(BOQ code, text that must appear in its description, share of the quantity)]
# Reference workbook mapping (editable in the app). Shares split one measured quantity across BOQ rows.
DEFAULT_MAP = {
    "WALL": [("G 2.1", "200mm thk in Super Structure Over Plinth level to and including 5.0 m", 1.0)],
    "PLASTER": [("G 4.0", "internal plaster", 0.5), ("G 5.0", "exterior sand faced", 0.5)],
    "PAINT": [("G 8.1", "Oil bound distemper", 0.5), ("G 9.0", "primer", 0.5)],
    "OPEN.rolling_shutter": [("G 27.0", "Electrically operated", 1.0)],
    "OPEN.fire_door": [("G 19.0", "fire rated", 1.0)],
    "OPEN.window": [("G 21.2", "fully glazed 3 track", 1.0)],
    "AREA.canopy": [("S 5.1", "Bare Galvalume", 1.0)],
    "FLOOR.LDPE": [("C 9.1", "LDPE", 1.0)], "FLOOR.CONC": [("C 11.1", "FM2 Floor Concreting", 1.0)],
    "FLOOR.TREAT": [("C 12.1", "VD Floor Treatment", 1.0)], "FLOOR.HARDEN": [("C 13.1", "Surface Hardening", 1.0)],
    "FLOOR.TOPPING": [("C 15.1", "Hard Topping", 1.0)], "FLOOR.CJOINT": [("C 14.1", "Control Joint", 1.0)],
    "FLOOR.DOWEL": [("C 16.2", "Dowel Bars", 1.0)],
}


def read_template(path, boq_sheet=None):
    wb = load_workbook(path); name = boq_sheet or next(n for n in wb.sheetnames if n.strip().lower().startswith("boq"))
    ws = wb[name]; rows = []
    for r in range(8, ws.max_row + 1):
        code = str(ws.cell(r, 1).value or "").strip()
        if CODE.match(code):
            rows.append({"row": r, "code": re.sub(r"\s+", " ", code), "desc": str(ws.cell(r, 2).value or "").replace("\n", " "),
                         "unit": ws.cell(r, 3).value, "rate": ws.cell(r, 11).value})
    return {"boq_sheet": name, "sheets": wb.sheetnames, "rows": rows}


def find_row(rows, code, contains):
    code = re.sub(r"\s+", " ", code); c = contains.lower()
    hit = [x for x in rows if x["code"] == code and c in x["desc"].lower()]
    return hit[0] if hit else None


def fill_template(template_path, out_path, results, mapping=None, boq_sheet=None, meas_sheet=None, col="E", status_col="M"):
    wb = load_workbook(template_path); info = read_template(template_path, boq_sheet)
    try:
        wv = load_workbook(template_path, data_only=True)[info["boq_sheet"]]
        weight = {x["row"]: (wv.cell(x["row"], 12).value if isinstance(wv.cell(x["row"], 12).value, (int, float)) else 0.0) for x in info["rows"]}
    except Exception:
        weight = {x["row"]: 0.0 for x in info["rows"]}
    B = wb[info["boq_sheet"]]
    meas = meas_sheet or next((n for n in wb.sheetnames if n.strip().upper() == "WAREHOUSE"), None) or [n for n in wb.sheetnames if n != info["boq_sheet"]][0]
    M = wb[meas]; keep = {info["boq_sheet"], meas}; gone = [n for n in wb.sheetnames if n not in keep]
    for n in gone: del wb[n]
    for n in list(wb.defined_names): del wb.defined_names[n]
    for row in B.iter_rows():                                    # drop any formula that pointed at a sheet we removed
        for c in row:
            if isinstance(c.value, str) and c.value.startswith("=") and "!" in c.value and any(g.strip() in c.value for g in gone): c.value = None
    for r in range(8, B.max_row + 1):                            # clear the company's typed/linked quantities (D..I), keep J total, rate, amount
        for c in range(4, 10):
            if B.cell(r, c).value is not None and not (isinstance(B.cell(r, c).value, str) and B.cell(r, c).value.startswith("=SUM")): B.cell(r, c).value = None
    st = {k: [copy(M.cell(r, c)._style) for c in range(1, 13)] for k, r in (("head", 7), ("line", 9), ("total", 57))}
    for rng in list(M.merged_cells.ranges):
        if rng.min_row >= 7: M.unmerge_cells(str(rng))
    M.delete_rows(7, M.max_row); [M.row_dimensions.pop(r, None) for r in list(M.row_dimensions) if r >= 7]
    M["M6"] = "Source / evidence (auto)"; M["M6"].font = Font(bold=True); M.column_dimensions["M"].width = 60
    mapping = mapping or DEFAULT_MAP; by_item, status = {}, {}
    for res in results:
        for ln in res["lines"]: by_item.setdefault(ln["item"], []).append(ln)
    r = 7; linked, missing = [], []
    for item, targets in mapping.items():
        if item not in by_item: continue
        lines = by_item[item]
        for code, contains, share in targets:
            t = find_row(info["rows"], code, contains)
            if not t: missing.append((item, code, contains)); continue
            for k in range(12): M.cell(r, k + 1)._style = copy(st["head"][k])
            M.cell(r, 1, t["code"]); M.cell(r, 2, t["desc"][:95]); M.cell(r, 3, t["unit"]); r += 1; first = r
            for ln in lines:
                for k in range(12): M.cell(r, k + 1)._style = copy(st["line"][k])
                M.cell(r, 2, ln["description"] + ("" if share == 1 else f"  (share {share:.0%})")); M.cell(r, 3, ln["unit"]); M.cell(r, 4, ln["no"]); M.cell(r, 5, "x")
                M.cell(r, 6, share * ln["factor"]); M.cell(r, 7, ln["l"]); M.cell(r, 8, ln["b"]); M.cell(r, 9, ln["h"]); M.cell(r, 10, f"=PRODUCT(D{r}:I{r})")
                M.cell(r, 12, t["code"]); M.cell(r, 13, f"{ln['rule']} (book p.{ln['page']}) | {ln['status']} | {ln['source']}" if ln["rule"] else ln["source"])
                for c in (4, 6, 7, 8, 9, 10): M.cell(r, c).number_format = "0.00"
                if ln["part"] == "deduction": M.cell(r, 2).font = Font(color="C00000")
                r += 1
            last = r - 1; M.cell(last, 11, f"=SUM(J{first}:J{last})"); M.cell(last, 11)._style = copy(st["total"][10]); M.cell(last, 11).number_format = "0.00"
            B[f"{col}{t['row']}"] = f"='{meas}'!K{last}"; linked.append((t["code"], t["row"], item))
            worst = max((ln["status"] for ln in lines), key=lambda s: {"measured": 0, "estimated": 1, "input": 2, "assumption": 3}[s]); status[t["row"]] = worst
            r += 1
    B[f"{status_col}7"] = "AUTO STATUS"; B[f"{status_col}7"]._style = copy(B["L7"]._style); B.column_dimensions[status_col].width = 24
    for x in info["rows"]:
        if not x["unit"]: continue
        c = B[f"{status_col}{x['row']}"]
        if x["row"] in status: c.value = status[x["row"]].capitalize(); c.fill = YEL if status[x["row"]] != "measured" else PatternFill("solid", fgColor="E2EFDA")
        else:
            x["method"] = classify(x["code"], x["desc"], x["unit"]); c.value = status_text(x["method"]); c.font = Font(color="808080", italic=True)
    filled = {row for _, row, _ in linked}; total_w = sum(weight.values()) or 0.0; cov = {}
    for x in info["rows"]:
        if not x["unit"]: continue
        m = classify(x["code"], x["desc"], x["unit"]); c = cov.setdefault(m, {"rows": 0, "filled": 0, "weight": 0.0, "filled_weight": 0.0})
        c["rows"] += 1; c["weight"] += weight[x["row"]]
        if x["row"] in filled: c["filled"] += 1; c["filled_weight"] += weight[x["row"]]
    C = wb.create_sheet("Coverage", 1); C["A1"] = "Coverage: how much of the BOQ this drawing set can fill"; C["A1"].font = Font(bold=True, size=13)
    C["A2"] = "Value weights are the amounts of YOUR template workbook (the reference project); they show where the money sits, not this project's cost."
    for i, h in enumerate(["Method", "What the rows need", "Computed by the app", "BOQ rows", "Rows filled", "Share of reference value", "Value reached"], 1):
        C.cell(4, i, h).font = Font(bold=True, color="FFFFFF"); C.cell(4, i).fill = PatternFill("solid", fgColor="1F3864")
    for j, (m, c) in enumerate(sorted(cov.items(), key=lambda z: -z[1]["weight"]), 5):
        C.append([m, NEEDS[m], "yes" if m in IMPLEMENTED else "not yet", c["rows"], c["filled"], c["weight"] / total_w if total_w else None, c["filled_weight"] / total_w if total_w else None])
        for col in (6, 7): C.cell(j, col).number_format = "0.0%"
    last = 5 + len(cov); C.cell(last, 1, "TOTAL").font = Font(bold=True)
    C.cell(last, 4, sum(c["rows"] for c in cov.values())); C.cell(last, 5, sum(c["filled"] for c in cov.values()))
    C.cell(last, 6, 1.0 if total_w else None).number_format = "0.0%"; C.cell(last, 7, sum(c["filled_weight"] for c in cov.values()) / total_w if total_w else None).number_format = "0.0%"
    for col, w in zip("ABCDEFG", (14, 62, 18, 10, 11, 22, 16)): C.column_dimensions[col].width = w
    add_audit_sheets(wb, results); wb.save(out_path)
    return {"coverage": cov, "total_weight": total_w, "linked": linked, "missing": missing, "removed_sheets": gone, "item_rows": len(info["rows"])}
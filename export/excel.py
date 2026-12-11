"""Module 6: Excel writer. Summary quantities are live SUMIF formulas over the Measurement sheet, so every number is auditable."""
import datetime
from collections import OrderedDict
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as cl
from rules.knowledge import Knowledge

HEAD = PatternFill("solid", fgColor="1F3864"); SEC = PatternFill("solid", fgColor="D9E2F3"); WARN = PatternFill("solid", fgColor="FFF2CC")
RANK = {"measured": 0, "estimated": 1, "input": 2, "assumption": 3}


def _header(ws, row, names, widths=None):
    for i, n in enumerate(names, 1):
        c = ws.cell(row, i, n); c.font = Font(bold=True, color="FFFFFF"); c.fill = HEAD; c.alignment = Alignment(wrap_text=True, vertical="center")
    for i, w in enumerate(widths or [], 1): ws.column_dimensions[cl(i)].width = w



def add_audit_sheets(wb, results):
    """Openings, Assumptions & Flags, Layer takeoff, Rules (book): traceability sheets for any output workbook."""
    K = Knowledge()
    O = wb.create_sheet("Openings")
    _header(O, 1, ["Drawing", "Type", "Width (m)", "Height (m)", "Sill (m)", "Wall (mm)", "X (m)", "Y (m)", "Wall line", "Confidence", "Evidence", "Schedule description"],
            [18, 22, 10, 10, 9, 9, 12, 12, 16, 10, 52, 60])
    for res in results:
        f = res["f"]
        for o in sorted(res["openings"], key=lambda o: (o["kind"], o["centre"][0])):
            s = o.get("schedule") or {}
            O.append([res["name"], o["kind"], round(o["width"] * f, 3), (s.get("height") or 0) * 0.001 or None, (s.get("sill") or 0) * 0.001 or None,
                      round(o["thickness"] * f * 1000), round(o["centre"][0] * f, 1), round(o["centre"][1] * f, 1), o["line"], o["confidence"], "; ".join(o["evidence"]), s.get("desc")])
    A = wb.create_sheet("Assumptions & Flags"); _header(A, 1, ["Drawing", "Type", "Message"], [22, 16, 140]); used = set()
    for res in results:
        P = res["params"]
        for k in ("wall_height_m", "plaster", "paint", "faces"):
            A.append([res["name"], "Input", f"{k} = {P.get(k, '(default)')}"])
        A.append([res["name"], "Input", f"unit = {res['unit']} ({res['unit_note']}); main view = {res['view_info']['layout'] if res['view_info'] else 'whole drawing'}"])
        for fl in res["flags"]: A.append([res["name"], "Flag", fl]); A.cell(A.max_row, 2).fill = WARN
        for ln in res["lines"]:
            if ln["rule"]: used.add(ln["rule"])
    T = wb.create_sheet("Layer takeoff"); _header(T, 1, ["Drawing", "Layer", "Entities", "Line length (m)", "Closed area (Sq.M)", "Top blocks"], [22, 34, 10, 16, 18, 60])
    for res in results:
        for t in res["layer_takeoff"]:
            T.append([res["name"], t["layer"], t["entities"], round(t["length"] * res["f"], 1), round(t["area"] * res["f"] ** 2, 1), str(t["blocks"])])
    B = wb.create_sheet("Rules (book)"); _header(B, 1, ["Rule", "Item", "Unit", "Formula", "Notes", "Book page"], [14, 40, 10, 50, 100, 10])
    for rid in sorted(used):
        x = K.rule(rid); B.append([rid, x["item"], x["unit"], x["formula"], x["notes"], x["page"]])
    for ws in (O, A, T, B):
        for row in ws.iter_rows(min_row=2):
            for c in row: c.alignment = Alignment(wrap_text=True, vertical="top")



def write_workbook(path, results, project="Quantity take-off"):
    K = Knowledge(); wb = Workbook(); S = wb.active; S.title = "BOQ Summary"; M = wb.create_sheet("Measurement")
    _header(M, 1, ["Key", "Description", "Unit", "No.", "L (m)", "B (m)", "H/D (m)", "Factor", "Quantity", "Part", "Book rule", "Status", "Source / evidence", "Drawing"],
            [16, 62, 8, 8, 9, 9, 9, 8, 12, 11, 16, 11, 60, 18])
    M.freeze_panes = "C2"; r = 2; items = []
    for di, res in enumerate(results, 1):
        order = OrderedDict()
        for ln in res["lines"]:
            key = f"D{di}.{ln['item']}"
            M.append([key, ln["description"], ln["unit"], ln["no"], ln["l"], ln["b"], ln["h"], ln["factor"], f"=D{r}*E{r}*F{r}*G{r}*H{r}", ln["part"],
                      f"{ln['rule']} (p.{ln['page']})" if ln["rule"] else "", ln["status"], ln["source"], res["name"]])
            for col in "DEFGHI": M[f"{col}{r}"].number_format = "0.00"
            if ln["part"] == "deduction": M[f"A{r}"].font = Font(color="C00000")
            o = order.setdefault(key, {"key": key, "name": "", "unit": ln["unit"], "status": "measured", "rules": []})
            o["name"] = o["name"] or ln["item_name"]
            if RANK[ln["status"]] > RANK[o["status"]]: o["status"] = ln["status"]
            if ln["rule"] and f"{ln['rule']} (p.{ln['page']})" not in o["rules"]: o["rules"].append(f"{ln['rule']} (p.{ln['page']})")
            r += 1
        items.append((res, list(order.values())))
    S["A1"] = project; S["A1"].font = Font(bold=True, size=14)
    S["A2"] = f"Generated {datetime.date.today():%d %b %Y} from: " + ", ".join(res["name"] for res in results)
    S["A3"] = "Quantities are formulas over the 'Measurement' sheet. Status: measured = from drawing geometry; estimated = low-confidence detection; assumption = depends on an input you can change."
    S["A3"].alignment = Alignment(wrap_text=True); S.merge_cells("A3:G3"); S.row_dimensions[3].height = 32
    _header(S, 5, ["Key", "Item", "Unit", "Quantity", "Status", "Book rule(s)", "Notes"], [16, 56, 8, 14, 12, 34, 60]); row = 6
    for res, its in items:
        S.cell(row, 1, f"Drawing: {res['name']}  (unit {res['unit']}, view: {res['view_info']['layout'] if res['view_info'] else 'whole drawing'})").font = Font(bold=True)
        for c in range(1, 8): S.cell(row, c).fill = SEC
        row += 1
        for it in its:
            if not it["name"]: continue
            S.cell(row, 1, it["key"]); S.cell(row, 2, it["name"]); S.cell(row, 3, it["unit"])
            S.cell(row, 4, f"=SUMIF(Measurement!$A:$A,$A{row},Measurement!$I:$I)").number_format = "#,##0.00"
            S.cell(row, 5, it["status"]); S.cell(row, 6, "; ".join(it["rules"]))
            if it["status"] != "measured": S.cell(row, 5).fill = WARN
            row += 1
    S.freeze_panes = "A6"
    add_audit_sheets(wb, results)
    wb.save(path); return path
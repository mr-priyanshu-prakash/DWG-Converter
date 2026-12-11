"""Module 3c: per-item formula table from the company's Excel (deterministic, no LLM).
BOQ row -> link ='Sheet'!K57 -> K57 = SUM(J25:J57) -> the measurement lines (No x No2 x L x B x D)."""
import re
from collections import Counter
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string as ci, get_column_letter as cl

CODE = re.compile(r"^[A-Za-z]{1,2}\s?\d+(\.\d+)?$")
LINK = re.compile(r"(?:'([^']+)'|([A-Za-z0-9_]+))!\$?([A-Z]{1,3})\$?(\d+)")
SUM_RANGE = re.compile(r"^=SUM\(\$?([A-Z]+)\$?(\d+):\$?([A-Z]+)\$?(\d+)\)$", re.I)
BUILDUP = re.compile(r"^=\s*(\d*\.?\d+)((?:\s*\+\s*\d*\.?\d+)+)\s*$")
DEFAULT_COLS = {"no": "D", "no2": "F", "L": "G", "B": "H", "D": "I"}


def _is_formula(v):
    return isinstance(v, str) and v.startswith("=")


def buildup(f):
    """'=1.5+0.1+0.1+0.6+0.6' -> {'base': 1.5, 'adds': [0.1,0.1,0.6,0.6], 'signature': 'base+0.1+0.1+0.6+0.6'}"""
    m = _is_formula(f) and BUILDUP.match(f)
    if not m:
        return None
    adds = [float(x) for x in re.findall(r"\d*\.?\d+", m.group(2))]
    return {"base": float(m.group(1)), "adds": adds, "signature": "base+" + "+".join(f"{a:g}" for a in adds)}


def column_map(ws):
    """Find the L/B/D header row of a measurement sheet and derive the column letters."""
    for row in ws.iter_rows(min_row=1, max_row=15, max_col=20):
        names = {str(c.value).strip().lower(): c.column_letter for c in row if isinstance(c.value, str)}
        if {"l", "b", "d"} <= set(names):
            L = names["l"]
            return {"no": names.get("no.", cl(ci(L) - 3)), "no2": cl(ci(L) - 1), "L": L, "B": names["b"], "D": names["d"]}
    return dict(DEFAULT_COLS)


def _line(ws, wsv, r, cols, qty_col, sub):
    def cell(key):
        c = f"{cols[key]}{r}"
        v = ws[c].value
        return None if v is None else {"f": v if _is_formula(v) else None, "v": wsv[c].value if _is_formula(v) else v,
                                        "buildup": buildup(v)}
    q = ws[f"{qty_col}{r}"].value
    qf = str(q)
    kind = ("product" if qf.upper().startswith("=PRODUCT(") else "number" if not _is_formula(q)
            else "reference" if re.search(r"[A-Z]+\d+", qf[1:]) else "expression")
    return {"row": r, "subheader": sub, "description": (str(ws[f"B{r}"].value).strip() if ws[f"B{r}"].value else None),
            **{k: cell(k) for k in cols}, "qty_formula": qf if _is_formula(q) else None,
            "qty_kind": kind, "qty": wsv[f"{qty_col}{r}"].value}


def parse_block(wf, wv, sheet, cell):
    """Lines that feed one total cell like K57 = SUM(J25:J57)."""
    ws, wsv = wf[sheet], wv[sheet]
    f = ws[cell].value
    out = {"sheet": sheet, "total_cell": cell, "total_formula": f if _is_formula(f) else None,
           "total_value": wsv[cell].value, "lines": [], "flags": []}
    m = SUM_RANGE.match(f.strip()) if _is_formula(f) else None
    if not m:
        out["flags"].append("total is not a simple SUM; lines not extracted")
        return out
    qty_col, r1, r2 = m.group(1).upper(), int(m.group(2)), int(m.group(4))
    total_row = int(re.sub(r"\D", "", cell))
    cols, sub = column_map(ws), None
    for r in range(r1, r2 + 1):
        desc, q = ws[f"B{r}"].value, ws[f"{qty_col}{r}"].value
        if r == total_row:
            if q is not None:
                adj = wsv[f"{qty_col}{r}"].value
                out["manual_adjustment"] = adj if isinstance(adj, (int, float)) else None
                out["flags"].append(f"a manual value ({q}) typed in the total row is included in the total")
            continue
        if q is None:
            if isinstance(desc, str) and desc.strip() and not any(ws[f"{cols[k]}{r}"].value is not None for k in cols):
                sub = desc.strip()
            continue
        out["lines"].append(_line(ws, wsv, r, cols, qty_col, sub))
    s = sum(l["qty"] for l in out["lines"] if isinstance(l["qty"], (int, float))) + (out.get("manual_adjustment") or 0)
    tv = out["total_value"]
    out["reconciles"] = isinstance(tv, (int, float)) and abs(s - tv) < 1e-6 + 1e-9 * abs(tv)
    if not out["reconciles"] and isinstance(tv, (int, float)):
        out["flags"].append(f"sum of lines {s:.4f} differs from total {tv:.4f}")
    return out


def parse_boq(path, boq_sheet=None):
    wf, wv = load_workbook(path), load_workbook(path, data_only=True)
    name = boq_sheet or next(n for n in wf.sheetnames if n.strip().lower().startswith("boq"))
    ws, wsv = wf[name], wv[name]
    hdr = next(r for r in range(1, 15) if str(ws[f"A{r}"].value or "").strip().lower().replace(".", "") in ("sr no", "sno"))
    group = {cl(c): str(ws.cell(hdr + 1, c).value or "").strip() for c in range(4, 10)}
    items, code_rows, typed = [], 0, 0
    for r in range(hdr + 2, ws.max_row + 1):
        code = str(ws[f"A{r}"].value or "").strip()
        if not CODE.match(code):
            continue
        code_rows += 1
        srcs = []
        for col in group:
            v = ws[f"{col}{r}"].value
            m = _is_formula(v) and LINK.search(v)
            if m:
                sheet = m.group(1) or m.group(2)
                if sheet in wf.sheetnames:
                    srcs.append({"column": group[col] or col, **parse_block(wf, wv, sheet, f"{m.group(3)}{m.group(4)}")})
        if not srcs and isinstance(wsv[f"J{r}"].value, (int, float)):
            typed += 1
        if srcs:
            items.append({"code": re.sub(r"\s+", " ", code), "boq_row": r, "description": str(ws[f"B{r}"].value or "").strip(),
                          "unit": ws[f"C{r}"].value, "total_qty": wsv[f"J{r}"].value, "rate": wsv[f"K{r}"].value,
                          "status": "draft", "sources": srcs})
    return {"workbook": Path(path).name, "boq_sheet": name, "items": items,
            "coverage": {"item_rows": code_rows, "linked_to_measurement": len(items), "typed_quantity_only": typed}}


def summarise(res):
    lines = [l for it in res["items"] for s in it["sources"] for l in s["lines"]]
    bu = Counter(d["buildup"]["signature"] for l in lines for k in ("L", "B", "D") if (d := l.get(k)) and d["buildup"])
    return {"items": len(res["items"]), "blocks": sum(len(i["sources"]) for i in res["items"]), "lines": len(lines),
            "qty_kinds": Counter(l["qty_kind"] for l in lines), "buildups": bu.most_common(6),
            "reconciled": sum(1 for i in res["items"] for s in i["sources"] if s.get("reconciles")),
            "flagged": [(i["code"], f) for i in res["items"] for s in i["sources"] for f in s["flags"]]}
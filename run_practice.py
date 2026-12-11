"""CLI: python run_practice.py workbook.xlsx [boq_sheet]  -> data/debug/<name>.item_formulas.json + summary"""
import json, sys
from pathlib import Path
from rules.practice_table import parse_boq, summarise

if len(sys.argv) < 2:
    sys.exit("Usage: python run_practice.py <workbook.xlsx> [boq sheet name]")
res = parse_boq(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
out = Path("data/debug") / (Path(sys.argv[1]).stem[:40] + ".item_formulas.json")
out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(res, indent=1, default=str))
s = summarise(res)
print(f"wrote {out}\nBOQ sheet {res['boq_sheet']!r}: {s['items']} items, {s['blocks']} blocks, {s['lines']} lines, reconciled {s['reconciled']}/{s['blocks']}")
print("coverage:", res["coverage"])
print("qty formula kinds:", dict(s["qty_kinds"])); print("top build-ups:", s["buildups"])
for code, f in s["flagged"][:8]: print("  FLAG", code, "-", f)

from collections import defaultdict
sig = defaultdict(set)
for it in res["items"]:
    for sc in it["sources"]:
        for l in sc["lines"]:
            for k in ("L", "B", "D"):
                d = l.get(k)
                if d and d["buildup"]: sig[d["buildup"]["signature"]].add(f"{it['code']} {it['description'][:28]}")
for k, v in sorted(sig.items(), key=lambda x: -len(x[1]))[:4]: print("  ", k, "used in:", sorted(v)[:5])

from openpyxl import Workbook
wb = Workbook(); a = wb.active; a.title = "Items"
a.append(["Code", "Description", "Unit", "BOQ total qty", "Rate", "Source sheet", "Total cell", "Lines", "Reconciles", "Flags", "Status (draft/approved)"])
b = wb.create_sheet("Lines")
b.append(["Code", "Sheet", "Row", "Sub-heading", "Description", "No", "No2", "L", "B", "D", "Qty formula", "Qty value"])
fx = lambda d: None if not d else (d["f"] or d["v"])
for it in res["items"]:
    for sc in it["sources"]:
        a.append([it["code"], it["description"][:70], it["unit"], it["total_qty"], it["rate"], sc["sheet"], sc["total_cell"],
                  len(sc["lines"]), sc.get("reconciles"), "; ".join(sc["flags"]), it["status"]])
        for l in sc["lines"]:
            b.append([it["code"], sc["sheet"], l["row"], l["subheader"], l["description"], fx(l["no"]), fx(l["no2"]), fx(l["L"]),
                      fx(l["B"]), fx(l["D"]), l["qty_formula"], l["qty"]])
review = out.with_name(out.name.replace(".item_formulas.json", ".item_formulas_review.xlsx")); wb.save(review); print("review workbook:", review)
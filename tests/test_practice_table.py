from openpyxl import Workbook
from rules.practice_table import buildup, parse_boq


def _wb(tmp_path):
    wb = Workbook(); boq = wb.active; boq.title = "BOQ"
    boq.append([]); boq.append([]); boq.append([]); boq.append([]); boq.append([])
    boq.append(["Sr No", "DESCRIPTION", "UNIT", "QUANTITY", None, None, None, None, None, "Total", "RATE", "AMOUNT"])
    boq.append(["S.No", "DESC", "UNIT", "Ware House", None, None, None, None, None])
    boq.append(["E 1.1", "Excavation 0-1.5m", "Cu.M", "='MEAS'!K5", None, None, None, None, None, "=SUM(D8:I8)", 100, "=J8*K8"])
    boq.append(["foo", "not an item"])
    m = wb.create_sheet("MEAS")
    m.append(["S.No", "Description", "Unit", "No.", None, None, "L", "B", "D", "Qty", "Total Qty"])
    m.append([None, "footings"])
    m.append([None, "grid A", None, 1, "x", 4, "=1.5+0.1+0.1+0.6+0.6", "=1.5+0.1+0.1+0.6+0.6", 0.6, "=PRODUCT(D3:I3)"])
    m.append([None, "grid B", None, 2, "x", 1, 10, 3, 0.5, "=PRODUCT(D4:I4)"])
    m.append([None, None, None, None, None, None, None, None, None, 1, "=SUM(J2:J5)"])
    p = tmp_path / "t.xlsx"; wb.save(p); return p


def test_buildup_parse():
    assert buildup("=1.5+0.1+0.1+0.6+0.6")["signature"] == "base+0.1+0.1+0.6+0.6"
    assert buildup("=1.5+0.1+0.1+0.6+0.6")["base"] == 1.5 and buildup("=A1*2") is None and buildup(5) is None


def test_item_block_lines_and_flags(tmp_path):
    p = _wb(tmp_path)
    from openpyxl import load_workbook
    # cached values are absent in a freshly written file; the parser must still work structurally
    res = parse_boq(p)
    it = res["items"][0]
    assert it["code"] == "E 1.1" and it["unit"] == "Cu.M" and len(res["items"]) == 1
    blk = it["sources"][0]
    assert blk["sheet"] == "MEAS" and blk["total_cell"] == "K5" and len(blk["lines"]) == 2
    l0 = blk["lines"][0]
    assert l0["subheader"] == "footings" and l0["qty_kind"] == "product"
    assert l0["L"]["buildup"]["signature"] == "base+0.1+0.1+0.6+0.6" and l0["no2"]["v"] == 4
    assert any("typed in the total row" in f for f in blk["flags"])
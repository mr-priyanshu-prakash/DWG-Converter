from openpyxl import Workbook, load_workbook
from export.template import fill_template, find_row, read_template

LINE = {"item": "WALL", "item_name": "Wall", "unit": "Cu.M", "description": "Wall 200 mm", "part": "gross", "no": 1.0, "l": 10.0, "b": 0.2, "h": 4.0,
        "factor": 1.0, "qty": 8.0, "rule": "WALL.M2", "page": 46, "status": "assumption", "source": "test"}


def _template(tmp_path):
    wb = Workbook(); B = wb.active; B.title = "BOQ "
    B["A6"], B["B6"], B["C6"] = "Sr No", "DESCRIPTION", "UNIT"
    for c, v in zip("ABCDEFGHI", ["S.No", "DESCRIPTION", "UNIT", "Demolition", "Ware House Building", "Road", "SWD", "Cabin", "PCS"]): B[f"{c}7"] = v
    B["J7"], B["K7"], B["L7"] = "Total", "RATE", "AMOUNT"
    B["A8"], B["B8"], B["C8"], B["E8"], B["F8"], B["J8"], B["K8"], B["L8"] = "G 2.1", "AAC block 200mm thk in Super Structure", "Cu.M", 999, 55, "=SUM(D8:I8)", 100, "=J8*K8"
    B["A9"], B["B9"], B["C9"], B["K9"] = "G 4.0", "internal plaster", "Sq.M", 50
    M = wb.create_sheet("WAREHOUSE "); M["A6"] = "S.No"; M["A9"] = "x"; M["K57"] = 1
    wb.create_sheet("Other"); p = tmp_path / "t.xlsx"; wb.save(p); return p


def test_template_is_read_and_rows_found(tmp_path):
    info = read_template(_template(tmp_path))
    assert [r["code"] for r in info["rows"]] == ["G 2.1", "G 4.0"] and find_row(info["rows"], "G 2.1", "aac block")["row"] == 8


def test_fill_keeps_layout_clears_old_numbers_and_links_quantities(tmp_path):
    out = tmp_path / "o.xlsx"
    res = {"lines": [LINE], "name": "d", "unit": "mm", "f": 0.001, "unit_note": "", "view_info": None, "params": {}, "flags": [], "openings": [], "layer_takeoff": []}
    info = fill_template(_template(tmp_path), out, [res], {"WALL": [("G 2.1", "aac block", 1.0)]})
    wb = load_workbook(out); B, M = wb["BOQ "], wb["WAREHOUSE "]
    assert "Other" not in wb.sheetnames and info["linked"] == [("G 2.1", 8, "WALL")]
    assert B["E8"].value == "='WAREHOUSE '!K8" and B["F8"].value is None and B["J8"].value == "=SUM(D8:I8)" and B["K8"].value == 100
    assert M["A7"].value == "G 2.1" and M["J8"].value == "=PRODUCT(D8:I8)" and M["K8"].value == "=SUM(J8:J8)"
    assert B["M9"].value.startswith("Computable") and B["M8"].value == "Assumption"


def test_recipe_classification_and_status_text():
    from rules.recipes import classify, status_text
    assert classify("C 11.1", "FM2 Floor Concreting") == "floor" and classify("C 3.1", "Footings in grade M30") == "foundation"
    assert classify("G 27.0", "Electrically operated rolling shutter") == "plan" and classify("R 3.0", "PQC road") == "site"
    assert classify("S 5.1", "Bare Galvalume roofing") == "plan" and classify("S 1.0", "Fabrication of PEB frames") == "structural"
    assert classify("E 1.1", "Excavation 0 to 1.5 m") == "foundation" and classify("E 7.0", "Anti-termite treatment") == "floor"
    assert status_text("foundation").startswith("Needs: footing") and status_text("plan").startswith("Computable")
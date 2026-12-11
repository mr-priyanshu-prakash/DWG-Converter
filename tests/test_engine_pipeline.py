import shutil, subprocess
import ezdxf, pytest
from openpyxl import load_workbook
from export.excel import write_workbook
from ingest.extract import extract
from pipeline import analyse_drawing
from quantity.engine import build_lines


def _op(w, h, conf=0.9, kind="rolling_shutter"):
    return {"kind": kind, "width": w, "thickness": 200.0, "confidence": conf, "evidence": ["symbol"], "schedule": {"width": w, "height": h, "sill": None, "desc": "x"}}


def test_engine_matches_hand_calculation():
    group = {"thickness": 200.0, "centre_length_equiv": 18000.0, "area": 3.6e6, "pieces": 4}
    lines, flags = build_lines({"wall_height_m": 4.0}, 0.001, group, [_op(4000.0, 4000.0), _op(4000.0, 4000.0)], [])
    tot = {}
    for l in lines: tot[l["item"]] = tot.get(l["item"], 0) + l["qty"]
    assert tot["WALL"] == pytest.approx(26 * 0.2 * 4 - 2 * 4 * 4 * 0.2)                       # 20.8 gross - 6.4 openings
    assert tot["PLASTER"] == pytest.approx(2 * 26 * 4 - 2 * 2 * 16 + 2 * 2 * 4 * 0.2 + 2 * 4 * 0.2)   # both faces off, reveals on
    assert tot["PAINT"] == pytest.approx(tot["PLASTER"]) and tot["OPEN.rolling_shutter"] == pytest.approx(32)
    assert any("structural" in f for f in flags)


def test_unknown_height_gives_flag_not_a_guess():
    group = {"thickness": 200.0, "centre_length_equiv": 10000.0, "area": 2e6, "pieces": 2}
    op = _op(1200.0, 0); op["schedule"] = None
    lines, flags = build_lines({"wall_height_m": 3.0}, 0.001, group, [op], [])
    assert not any(l["part"] == "deduction" for l in lines) and any("no height" in f for f in flags)


@pytest.fixture
def dxf_data(tmp_path):
    doc = ezdxf.new("R2018", setup=True); doc.units = 4; msp = doc.modelspace(); doc.layers.add("WALL")
    for x, y in ((6100, 5100), (5900, 4900)):                       # a 12 m x 10 m room, 200 mm walls, one 1.2 m door gap
        pts = [(-x, -y), (x, -y), (x, y), (-x, y)]
        for i in range(4): msp.add_line(pts[i], pts[(i + 1) % 4], dxfattribs={"layer": "WALL"})
    msp.add_lwpolyline([(0, 0), (8000, 0), (8000, 3000), (0, 3000)], close=True, dxfattribs={"layer": "canopy"})
    for i in range(6): msp.add_linear_dim(base=(0, 9000 + i), p1=(0, 0), p2=(3500, 0)).render()
    p = tmp_path / "t.dxf"; doc.saveas(p); return extract(p)


def test_end_to_end_without_views_or_schedule(dxf_data, tmp_path):
    res = analyse_drawing(dxf_data, {"wall_height_m": 3.0}, "synthetic")
    assert res["unit"] == "mm" and res["group"]["thickness"] == pytest.approx(200)
    wall = sum(l["qty"] for l in res["lines"] if l["item"] == "WALL")
    assert wall == pytest.approx(2 * (12 + 10) * 0.2 * 3, rel=1e-6)                   # centre length 44 m x 0.2 x 3
    assert any(l["item"] == "AREA.canopy" and l["qty"] == pytest.approx(24.0) for l in res["lines"])
    assert any("schedule" in f.lower() for f in res["flags"])
    out = tmp_path / "o.xlsx"; write_workbook(out, [res]); wb = load_workbook(out)
    assert wb.sheetnames[:3] == ["BOQ Summary", "Measurement", "Openings"]
    assert wb["BOQ Summary"]["D8"].value.startswith("=SUMIF(Measurement!")


@pytest.mark.skipif(not shutil.which("soffice"), reason="LibreOffice not installed")
def test_excel_formulas_recalculate_to_the_python_numbers(dxf_data, tmp_path):
    res = analyse_drawing(dxf_data, {"wall_height_m": 3.0}, "synthetic"); out = tmp_path / "o.xlsx"; write_workbook(out, [res])
    subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", str(tmp_path / "r"), str(out)], capture_output=True, timeout=120)
    S = load_workbook(tmp_path / "r" / "o.xlsx", data_only=True)["BOQ Summary"]; got = {r[0]: r[3] for r in S.iter_rows(min_row=6, values_only=True) if r[0]}
    for item in ("WALL", "PLASTER"):
        assert got[f"D1.{item}"] == pytest.approx(sum(l["qty"] for l in res["lines"] if l["item"] == item))


def test_no_walls_are_guessed_when_no_wall_layer_is_known(tmp_path):
    doc = ezdxf.new("R2018", setup=True); doc.units = 4; msp = doc.modelspace(); doc.layers.add("ROAD-EDGES")
    for y in (0, 300): msp.add_line((0, y), (50000, y), dxfattribs={"layer": "ROAD-EDGES"})      # looks like a 300 mm wall, is a road
    p = tmp_path / "s.dxf"; doc.saveas(p)
    res = analyse_drawing(extract(p), {}, "site")
    assert res["group"] is None and not any(l["item"] == "WALL" for l in res["lines"])
    assert any("Wall layers were not identified" in f for f in res["flags"])
    res2 = analyse_drawing(extract(p), {"wall_layers": ["ROAD-EDGES"]}, "site")             # the user can still choose it explicitly
    assert res2["group"] is not None


def test_footprint_and_floor_group_hand_calculation():
    import math
    from elements.footprint import detect_footprint
    from quantity.floor import floor_lines
    mk = lambda p0, p1: {"p0": p0, "p1": p1, "len": math.dist(p0, p1)}
    pieces = [mk((0, 0), (140000, 0)), mk((0, 189000), (140000, 189000)), mk((0, 0), (0, 189000)), mk((140000, 0), (140000, 189000)), mk((5000, 5000), (9000, 5000))]
    fp = detect_footprint(pieces, 0.001)
    assert fp["L"] == pytest.approx(189) and fp["B"] == pytest.approx(140) and fp["area_m2"] == pytest.approx(26460)
    lines = floor_lines([{"name": "Main", "L": 181.5, "B": 140, "source": "input"}])
    tot = {}
    for l in lines: tot[l["item"]] = tot.get(l["item"], 0) + l["qty"]
    assert tot["FLOOR.LDPE"] == pytest.approx(25410) and tot["FLOOR.CONC"] == pytest.approx(25410 * 0.175)
    assert tot["FLOOR.CJOINT"] == pytest.approx((47 * 140) + (36 * 181.5)) and tot["FLOOR.DOWEL"] == pytest.approx(181.5 / 4 * 140 / 0.6)
    assert detect_footprint([mk((0, 0), (5000, 0))], 0.001) is None


def test_footprint_found_even_when_long_walls_are_broken_by_openings():
    import math
    from elements.footprint import detect_footprint
    mk = lambda p0, p1: {"p0": p0, "p1": p1, "len": math.dist(p0, p1)}
    pieces = []
    for y in (0, 189000):                                         # two long walls, each cut into 3 m pieces by 4 m door gaps
        pieces += [mk((x, y), (x + 3000, y)) for x in range(0, 140000, 7000)]
    for x in (0, 140000):
        pieces += [mk((x, yy), (x, yy + 3000)) for yy in range(0, 189000, 7500)]
    fp = detect_footprint(pieces, 0.001)
    assert fp is not None and fp["width_m"] == pytest.approx(140) and fp["length_m"] == pytest.approx(189, abs=3.1)
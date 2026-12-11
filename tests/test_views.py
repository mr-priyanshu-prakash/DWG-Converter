import ezdxf, pytest
from ingest.extract import extract
from ingest.views import classify_kind, fallback_frames


@pytest.mark.parametrize("name,kind", [("GROUND", "plan"), ("ROOF", "roof_plan"), ("ELE. & SEC", "section_elevation"),
                                       ("DETAILS", "detail"), ("BRACKET PLANS", "bracket_plan"), ("X1", "unknown")])
def test_kind_from_layout_name(name, kind):
    assert classify_kind(name) == kind


def test_viewport_region_scale_and_frozen_layers(tmp_path):
    doc = ezdxf.new("R2018", setup=True); msp = doc.modelspace()
    doc.layers.add("WALL"); doc.layers.add("SHEETRY")
    msp.add_line((1000, 1000), (2000, 1000), dxfattribs={"layer": "WALL"})
    msp.add_line((50000, 50000), (51000, 50000), dxfattribs={"layer": "WALL"})       # outside both windows
    for name, frozen in (("GROUND", []), ("ROOF", ["WALL"])):
        lay = doc.layouts.new(name)
        vp = lay.add_viewport(center=(200, 150), size=(300, 200), view_center_point=(5000, 5000), view_height=20000)
        vp.frozen_layers = frozen
    p = tmp_path / "t.dxf"; doc.saveas(p)
    d = extract(p)
    v = {x["layout"]: x for x in d["views"]}
    assert v["GROUND"]["kind"] == "plan" and v["ROOF"]["kind"] == "roof_plan"
    assert v["GROUND"]["region"] == [-10000, -5000, 20000, 15000] and abs(v["GROUND"]["scale"] - 0.01) < 1e-9
    walls = [e for e in d["entities"] if e["layer"] == "WALL"]
    inside = next(e for e in walls if e["start"][0] == 1000)
    assert inside["views"] == [v["GROUND"]["id"]]            # frozen on ROOF -> only GROUND shows it
    assert not next(e for e in walls if e["start"][0] == 50000).get("views")


def test_frame_fallback_merges_duplicate_borders():
    def poly(x, y, w, h, layer="SHEETS"):
        return {"type": "LWPOLYLINE", "layer": layer, "closed": True,
                "points": [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]}
    ents = [poly(0, 0, 140060, 189060), poly(60, 30, 140000, 189000),            # outer + inner border = ONE sheet
            poly(200000, 0, 140000, 189000), poly(400000, 0, 140000, 189000),
            poly(10, 10, 5000, 5000), poly(0, 0, 140000, 189000, layer="WALL")]   # small / wrong layer ignored
    assert len(fallback_frames(ents)) == 3


def test_viewport_scale_confirms_unit(tmp_path):
    def build(units):
        doc = ezdxf.new("R2018", setup=True); doc.units = units; msp = doc.modelspace()
        for i in range(6):
            msp.add_linear_dim(base=(0, 500 + i), p1=(0, 0), p2=(3500, 0)).render()
        msp.add_line((0, 0), (100000, 0))
        doc.layouts.new("GROUND").add_viewport(center=(200, 150), size=(300, 200),
                                               view_center_point=(5000, 5000), view_height=100000)   # scale 0.002 = 1:500
        p = tmp_path / f"u{units}.dxf"; doc.saveas(p); return extract(p)["meta"]["units"]
    ok = build(4)                                   # declared mm -> everything agrees
    assert ok["verified"] is True and "viewport_scale" in ok["check"]["signals"]
    bad = build(6)                                  # declared m -> wrong, mm suggested
    assert bad["verified"] is False and bad["suggested"] == "mm"
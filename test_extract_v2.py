import ezdxf
from ezdxf.math import Vec2
from ezdxf.render.mleader import ConnectionSide
from ingest.extract import extract


def _save(doc, tmp_path):
    p = tmp_path / "t.dxf"; doc.saveas(p); return p


def test_hatch_polyline_and_edge_paths(tmp_path):
    doc = ezdxf.new("R2018", setup=True); msp = doc.modelspace()
    h1 = msp.add_hatch(); h1.paths.add_polyline_path([(0, 0), (10, 0), (10, 10), (0, 10)])
    h2 = msp.add_hatch(); ep = h2.paths.add_edge_path()
    for a, b in [((0, 0), (10, 0)), ((10, 0), (10, 10)), ((10, 10), (0, 10)), ((0, 10), (0, 0))]:
        ep.add_line(a, b)
    hs = [e for e in extract(_save(doc, tmp_path))["entities"] if e["type"] == "HATCH"]
    assert len(hs) == 2 and all(abs(h["area"] - 100) < 0.5 for h in hs)


def test_multileader_text(tmp_path):
    doc = ezdxf.new("R2018", setup=True); msp = doc.modelspace()
    ml = msp.add_multileader_mtext("Standard"); ml.set_content("100 MM THK. PCC")
    ml.add_leader_line(ConnectionSide.left, [Vec2(0, 0), Vec2(5, 5)]); ml.build(insert=Vec2(10, 10))
    t = [e for e in extract(_save(doc, tmp_path))["entities"] if e["type"] == "MULTILEADER"]
    assert t and "PCC" in t[0]["text"]


def test_unit_mismatch_detected(tmp_path):
    doc = ezdxf.new("R2018", setup=True); doc.units = 6            # declared metres
    msp = doc.modelspace()
    for i in range(6):                                              # but dimensions are 3000-ish (mm)
        msp.add_linear_dim(base=(0, 500 + i), p1=(0, 0), p2=(3000 + i * 10, 0)).render()
    msp.add_line((0, 0), (30000, 0))                                # a 30 m building
    u = extract(_save(doc, tmp_path))["meta"]["units"]
    assert u["verified"] is False and u["suggested"] == "mm"


def test_block_expansion_applies_transform_and_layer(tmp_path):
    doc = ezdxf.new("R2018", setup=True); msp = doc.modelspace(); doc.layers.add("Door")
    blk = doc.blocks.new("DOORSYM"); blk.add_line((0, 0), (10, 0))   # on layer 0
    msp.add_blockref("DOORSYM", (100, 50), dxfattribs={"layer": "Door", "xscale": 2, "yscale": 2})
    be = extract(_save(doc, tmp_path))["block_entities"]
    assert len(be) == 1 and be[0]["layer"] == "Door"
    assert be[0]["start"] == [100, 50] and be[0]["end"] == [120, 50]


def test_bad_multileader_colour_does_not_crash(tmp_path):
    doc = ezdxf.new("R2018", setup=True); msp = doc.modelspace()
    ml = msp.add_multileader_mtext("Standard"); ml.set_content("100 MM THK. PCC")
    ml.add_leader_line(ConnectionSide.left, [Vec2(0, 0), Vec2(5, 5)]); ml.build(insert=Vec2(10, 10))
    ml.multileader.dxf.leader_line_color = 0                 # invalid raw colour seen in real files
    doc.mleader_styles.get("Standard").dxf.leader_line_color = 0
    msp.add_line((0, 0), (100, 0))
    d = extract(_save(doc, tmp_path))
    assert d["meta"]["extents"] is not None
    assert any("PCC" in e.get("text", "") for e in d["entities"] if e["type"] == "MULTILEADER")


def test_conflicting_unit_signals_give_no_suggestion(tmp_path):
    doc = ezdxf.new("R2018", setup=True); doc.units = 4              # declared mm
    msp = doc.modelspace()
    for i in range(6):                                              # dimensions ~42 (only sensible in metres)
        msp.add_linear_dim(base=(0, 5 + i), p1=(0, 0), p2=(42 + i * 0.1, 0)).render()
    msp.add_line((0, 0), (120000, 0))                               # but drawing is 120000 wide (only sensible in mm)
    d = extract(_save(doc, tmp_path))
    u = d["meta"]["units"]
    assert u["verified"] is False and u["suggested"] is None and u["check"]["conflict"]
    assert any("conflicts" in w for w in d["warnings"])


def test_consistent_units_are_verified(tmp_path):
    doc = ezdxf.new("R2018", setup=True); doc.units = 4              # mm, dimensions ~3000 mm
    msp = doc.modelspace()
    for i in range(6):
        msp.add_linear_dim(base=(0, 500 + i), p1=(0, 0), p2=(3000 + i * 10, 0)).render()
    msp.add_line((0, 0), (30000, 0))
    assert extract(_save(doc, tmp_path))["meta"]["units"]["verified"] is True


def test_stray_far_entity_does_not_distort_unit_check(tmp_path):
    import random; random.seed(1)
    doc = ezdxf.new("R2018", setup=True); doc.units = 4              # declared mm, really metres
    msp = doc.modelspace()
    for _ in range(300):                                            # core drawing ~3000 x 3000 (metres)
        x, y = random.uniform(0, 3000), random.uniform(0, 3000)
        msp.add_line((x, y), (x + 20, y + 20))
    for i in range(6):
        msp.add_linear_dim(base=(10, 10 + i), p1=(0, 0), p2=(42 + i * 0.1, 0)).render()
    msp.add_line((115000, 0), (115010, 0))                          # one stray object far away
    d = extract(_save(doc, tmp_path))
    u = d["meta"]["units"]
    assert u["verified"] is False and u["suggested"] == "m" and not u["check"]["conflict"]
    assert d["meta"]["stray_entities"] >= 1


def test_insert_with_flipped_extrusion_lands_at_its_true_wcs_position(tmp_path):
    """Raw insertion x=-1000 with extrusion (0,0,-1) means the true WCS position is x=+1000."""
    doc = ezdxf.new("R2018", setup=True); msp = doc.modelspace()
    blk = doc.blocks.new("SYM"); blk.add_line((0, 0), (10, 0))
    ref = msp.add_blockref("SYM", (-1000, 50)); ref.dxf.extrusion = (0, 0, -1)
    d = extract(_save(doc, tmp_path))
    assert next(e for e in d["entities"] if e["type"] == "INSERT")["pos"][0] == 1000
    be = d["block_entities"]
    assert len(be) == 1 and abs(be[0]["start"][0] - 1000) < 1e-6 and abs(be[0]["end"][0] - 990) < 1e-6


def test_mirrored_block_children_get_true_wcs_coordinates(tmp_path):
    """ezdxf stores mirrored 2D shapes with extrusion (0,0,-1); raw x would be negated."""
    doc = ezdxf.new("R2018", setup=True); msp = doc.modelspace()
    blk = doc.blocks.new("SYM")
    blk.add_lwpolyline([(0, 0), (10, 0), (10, 10)]); blk.add_circle((5, 5), 2); blk.add_line((0, 0), (10, 0))
    msp.add_blockref("SYM", (1000, 50), dxfattribs={"xscale": -1})
    be = {e["type"]: e for e in extract(_save(doc, tmp_path))["block_entities"]}
    assert [p[0] for p in be["LWPOLYLINE"]["points"]] == [1000, 990, 990]
    assert be["CIRCLE"]["center"][0] == 995 and be["LINE"]["start"][0] == 1000


def test_top_level_entity_with_flipped_extrusion_is_converted(tmp_path):
    doc = ezdxf.new("R2018", setup=True); msp = doc.modelspace()
    pl = msp.add_lwpolyline([(-100, 0), (-110, 0), (-110, 5)]); pl.dxf.extrusion = (0, 0, -1)
    pts = next(e for e in extract(_save(doc, tmp_path))["entities"] if e["type"] == "LWPOLYLINE")["points"]
    assert [p[0] for p in pts] == [100, 110, 110]


def test_nested_mirrored_block_lands_next_to_its_parent(tmp_path):
    """OUTER contains a mirrored INNER; OUTER is inserted at x=1000. INNER's line must land at 1005 -> 995."""
    doc = ezdxf.new("R2018", setup=True); msp = doc.modelspace()
    inner = doc.blocks.new("INNER"); inner.add_line((0, 0), (10, 0))
    outer = doc.blocks.new("OUTER"); outer.add_blockref("INNER", (5, 0), dxfattribs={"xscale": -1})
    msp.add_blockref("OUTER", (1000, 50))
    be = extract(_save(doc, tmp_path))["block_entities"]
    assert len(be) == 1
    assert abs(be[0]["start"][0] - 1005) < 1e-6 and abs(be[0]["end"][0] - 995) < 1e-6


def test_mirrored_outer_block_with_nested_reference(tmp_path):
    """OUTER (mirrored, at x=1000) contains INNER at local x=5 -> true WCS: line 995 -> 985."""
    doc = ezdxf.new("R2018", setup=True); msp = doc.modelspace()
    inner = doc.blocks.new("INNER"); inner.add_line((0, 0), (10, 0))
    outer = doc.blocks.new("OUTER"); outer.add_blockref("INNER", (5, 0))
    msp.add_blockref("OUTER", (1000, 50), dxfattribs={"xscale": -1})
    be = extract(_save(doc, tmp_path))["block_entities"]
    assert len(be) == 1
    assert abs(be[0]["start"][0] - 995) < 1e-6 and abs(be[0]["end"][0] - 985) < 1e-6
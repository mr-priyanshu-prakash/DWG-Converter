import ezdxf, pytest
from ingest.convert import validate, IngestError
from ingest.extract import extract


@pytest.fixture
def dxf(tmp_path):
    doc = ezdxf.new("R2010", setup=True); doc.units = 4   # mm
    msp = doc.modelspace(); doc.layers.add("FOOTING")
    msp.add_lwpolyline([(0, 0), (1800, 0), (1800, 1800), (0, 1800)], close=True,
                       dxfattribs={"layer": "FOOTING"})
    msp.add_line((0, 0), (10000, 0)); msp.add_text("PCS/GRN ROOM", height=200)
    p = tmp_path / "t.dxf"; doc.saveas(p); return p


def test_extract_polyline_area_and_units(dxf):
    d = extract(dxf)
    poly = next(e for e in d["entities"] if e["type"] == "LWPOLYLINE")
    assert poly["area"] == 1800 * 1800 and poly["layer"] == "FOOTING"
    assert d["meta"]["units"]["known"] and d["meta"]["units"]["meters_per_unit"] == 0.001
    assert any(e.get("text") == "PCS/GRN ROOM" for e in d["entities"])


def test_validate_rejects_bad_files(tmp_path):
    bad = tmp_path / "x.dwg"; bad.write_bytes(b"NOTADWG...")
    with pytest.raises(IngestError): validate(bad)
    with pytest.raises(IngestError): validate(tmp_path / "x.pdf")
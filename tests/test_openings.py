import pytest
from elements.openings import classify_openings, parse_count_notes, parse_schedule, reconcile_claims, schedule_kind


def T(text, x, y, h=500.0, **kw): return {"type": "MTEXT", "layer": "T", "text": text, "pos": [x, y], "height": h, **kw}


def schedule():
    return [T("SCHEDULE OF DOORS & WINDOWS", 15000, 10000), T("TYPE", 1800, 8200), T("WIDTH", 4800, 8200), T("HEIGHT", 8200, 8200),
            T("SILL HEIGHT", 11200, 8200), T("DESCRIPTION", 23000, 8200),
            T("4000", 4250, 6150), T("4000", 7400, 6150), T("----", 10400, 6150), T("M.S.ROLLING SHUTTER WITH PAINT", 13200, 5970),
            T("1200", 4250, 4260), T("2400", 7380, 4260), T("----", 10400, 4330), T("STEEL DOOR WITH 2HRS FIRE RATING", 13200, 4260),
            T("4000", 4170, 2480), T("1400", 7410, 2480), T("1000", 10400, 2480), T("ALUMINUM SLIDING WINDOW", 13180, 2550)]


def test_schedule_table_is_parsed_into_rows():
    s = parse_schedule(schedule())
    assert s["columns"] == ["type", "width", "height", "sill", "desc"][:len(s["columns"])] or set(s["columns"]) >= {"width", "height", "sill", "desc"}
    r = s["rows"]
    assert [(x["width"], x["height"], x["sill"], x["kind"]) for x in r] == [
        (4000, 4000, None, "rolling_shutter"), (1200, 2400, None, "fire_door"), (4000, 1400, 1000, "window")]


def test_count_notes():
    ents = [T("DOCKS - 18 NOS.", 0, 0), T("TRUCK PARKING - 2000 Sq m", 0, 0), T("WINDOWS: 12 NOS", 5, 5)]
    got = [(c["label"], c["count"], c["kind"]) for c in parse_count_notes(ents)]
    assert got == [("DOCKS", 18, "rolling_shutter"), ("WINDOWS", 12, "window")]


def O(x, w, y=0.0): return {"width": w, "thickness": 200.0, "centre": (x, y), "angle_deg": 0.0, "layers": ["WALL"]}


def test_symbol_then_schedule_then_elimination():
    rows = parse_schedule(schedule())["rows"]
    ents = [{"type": "INSERT", "layer": "DOOR_SYMBOL", "block": "RS", "pos": [10000, 0], "views": []}]
    ops = [O(10000, 4000), O(20000, 4000), O(30000, 4000), O(40000, 1200), O(50000, 2000)]
    c = classify_openings(ops, ents, rows, f=0.001)
    kinds = [o["kind"] for o in c]
    assert kinds == ["rolling_shutter", "window", "window", "fire_door", "unknown"]
    assert c[0]["confidence"] == 0.9 and c[1]["confidence"] == 0.5 and c[3]["confidence"] == 0.7
    assert c[1]["schedule"]["height"] == 1400 and c[3]["schedule"]["height"] == 2400 and c[4]["schedule"] is None


def test_claims_checked_against_geometry():
    rows = parse_schedule(schedule())["rows"]
    ents = [{"type": "INSERT", "layer": "DOOR_SYMBOL", "block": "RS", "pos": [i * 7500, 0], "views": []} for i in range(3)]
    c = classify_openings([O(i * 7500, 4000) for i in range(3)], ents, rows, f=0.001)
    out = reconcile_claims([{"label": "DOCKS", "count": 3, "kind": "rolling_shutter"}, {"label": "DOCKS", "count": 5, "kind": "rolling_shutter"}], c)
    assert [o["supported"] for o in out] == [True, False] and out[1]["total_of_kind"] == 3


def test_schedule_kind_words():
    assert schedule_kind("STEEL DOOR WITH 2HRS FIRE RATING") == "fire_door" and schedule_kind("Aluminium louvre") == "louver"


def test_header_cells_at_slightly_different_heights_still_form_one_header():
    """Real drawing: header texts at y = 8238 / 8223 / 8280 (text height 437). SILL HEIGHT must not be dropped."""
    ents = [T("SCHEDULE OF ROLLING SHUTTER , DOOR & WINDOW", 15168, 10103, 525),
            T("TYPE", 1815, 8238, 437), T("WIDTH", 4820, 8223, 437), T("HEIGHT", 8229, 8223, 437), T("SILL HEIGHT", 11242, 8280, 437),
            T("DESCRIPTION", 23035, 8238, 437),
            T("4000", 4172, 2485, 525), T("1400", 7413, 2485, 525), T("1000", 10399, 2485, 525), T("ALUMINUM SLIDING WINDOW", 13177, 2553, 500)]
    row = parse_schedule(ents)["rows"][0]
    assert (row["width"], row["height"], row["sill"], row["kind"]) == (4000, 1400, 1000, "window")
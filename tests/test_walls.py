import pytest
from elements.walls import analyse


def L(a, b): return {"a": a, "b": b, "layer": "X", "handle": None}


def room(w=5.0, h=4.0, t=0.2):
    """Walls drawn as double lines: outer rectangle and inner rectangle (centre-line 5 x 4)."""
    ox, oy, ix, iy = w / 2 + t / 2, h / 2 + t / 2, w / 2 - t / 2, h / 2 - t / 2
    segs = []
    for x, y in ((ox, oy), (ix, iy)):
        pts = [(-x, -y), (x, -y), (x, y), (-x, y)]
        segs += [L(pts[i], pts[(i + 1) % 4]) for i in range(4)]
    return segs


PAR = dict(t_min=0.05, t_max=0.6, min_overlap=0.3, g_min=0.5, g_max=8.0)


def test_single_room_matches_the_books_centre_line_example():
    r = analyse(room(), **PAR)
    assert len(r["groups"]) == 1 and r["groups"][0]["thickness"] == pytest.approx(0.2)
    assert r["junctions"] >= 4
    assert r["area"] == pytest.approx(3.60, abs=1e-6)                          # outer 5.2x4.2 - inner 4.8x3.8
    assert r["groups"][0]["centre_length_equiv"] == pytest.approx(18.0, abs=1e-6)   # 2 x (5 + 4)


def test_partition_wall_T_junctions_deduct_one_breadth():
    segs = room()
    # long walls' inner lines at y=+-1.9 are broken by a vertical partition at x=0 (thickness 0.2)
    segs = [s for s in segs if not (s["a"][1] == pytest.approx(s["b"][1]) and abs(s["a"][1]) == pytest.approx(1.9))]   # horizontal inner lines only
    for y in (-1.9, 1.9):
        segs += [L((-2.4, y), (-0.1, y)), L((0.1, y), (2.4, y))]
    segs += [L((-0.1, -1.9), (-0.1, 1.9)), L((0.1, -1.9), (0.1, 1.9))]
    r = analyse(segs, **PAR)
    # book: total centre length 18 + partition 4.0 = 22.0, two T-junctions deduct one breadth (0.2) -> 21.8
    assert r["groups"][0]["centre_length_equiv"] == pytest.approx(21.8, abs=1e-6)
    assert r["area"] == pytest.approx(4.36, abs=1e-6)


def test_gap_in_a_wall_is_an_opening_but_a_junction_is_not():
    segs = [L((0, 0), (4, 0)), L((0, 0.2), (4, 0.2)), L((5, 0), (9, 0)), L((5, 0.2), (9, 0.2))]    # 1.0 m door gap
    segs += [L((9.5, 0), (13.5, 0)), L((9.5, 0.2), (13.5, 0.2))]                                      # 0.5 m gap
    r = analyse(segs, **PAR)
    assert sorted(round(o["width"], 3) for o in r["openings"]) == [0.5, 1.0]
    assert r["openings"][0]["thickness"] == pytest.approx(0.2)


def test_far_apart_parallel_lines_are_not_a_wall():
    r = analyse([L((0, 0), (10, 0)), L((0, 5), (10, 5))], **PAR)
    assert r["pieces"] == [] and r["area"] == 0


def test_layer_names_do_not_matter_and_duplicates_are_merged():
    segs = room() + room()                                                    # every line drawn twice
    for s in segs[::2]: s["layer"] = "SOMETHING-ELSE"
    assert analyse(segs, **PAR)["area"] == pytest.approx(3.60, abs=1e-6)
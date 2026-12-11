import pytest
from rules.knowledge import Knowledge

K = Knowledge()


def test_schema_and_pages():
    ids = [r["id"] for r in K.rules.values()]
    assert len(ids) == len(set(ids)) >= 60
    for r in K.rules.values():
        assert 26 <= r["page"] <= 620 and r["status"] == "draft" and r["item"] and r["source"]
        assert r["unit"] in (None, "Cu.M", "Sq.M", "Rmt", "Nos", "MT", "km", "same as construction", "Cu.M + MT", "m", "kg/m")


@pytest.mark.parametrize("area,expect", [(0.4, (0, False)), (0.5, (0, False)), (0.51, (1, False)), (3.0, (1, False)), (3.01, (2, True))])
def test_plaster_opening_rule(area, expect):
    assert K.plaster_opening(area) == expect


@pytest.mark.parametrize("t,expect", [(0.20, 0.20), (0.23, 0.30), (0.215, 0.215), (0.19, 0.20), (0.45, 0.50), (0.65, 0.65), (0.205, 0.205)])
def test_brick_thickness_rule(t, expect):
    assert K.brick_wall_thickness(t) == pytest.approx(expect)


def test_thresholds_and_factors():
    assert not K.opening_deduction(0.1, "brickwork") and K.opening_deduction(0.11, "brickwork")
    assert not K.opening_deduction(0.4, "ceiling") and K.opening_deduction(0.5, "ceiling")
    assert K.paint_factor("steel_rolling_shutter") == 1.25 and K.paint_factor("panelled_framed_braced_door_window") == 1.125
    assert K.fill_after_shrinkage(100) == pytest.approx(90) and K.fill_after_shrinkage(100, True) == pytest.approx(95)
    assert K.skirting_unit(0.30) == "Rmt" and K.skirting_unit(0.31) == "Sq.M"
    assert K.rule("ST.ROLLSHUT")["unit"] == "Sq.M" and K.rule("RF.RWP")["unit"] == "Rmt"


def test_wall_methods_agree_on_the_books_single_room():
    """Book Ex.3: 5 m x 4 m room, 30 cm walls -> centre lengths 5.30 and 4.30; trench breadth 0.90."""
    method1 = 2 * K.long_wall_length(5.30, 0.90) + 2 * K.short_wall_length(4.30, 0.90)
    method2 = K.centre_line_length(5.30 + 4.30 + 5.30 + 4.30, 0.90)
    assert method1 == pytest.approx(19.20) and method2 == pytest.approx(19.20)


def test_centre_line_junctions():
    assert K.centre_line_length(23.5, 0.90, t_junctions=2) == pytest.approx(22.6)     # one partition, two junctions = one breadth
    assert K.footing_lengths(10.0, 0.05, 3) == pytest.approx([10.0, 9.9, 9.8])
    assert K.footing_lengths(4.0, 0.05, 3, long_wall=False) == pytest.approx([4.0, 4.1, 4.2])


@pytest.mark.parametrize("d,book", [(10, 0.62), (12, 0.89), (20, 2.47), (22, 2.98)])
def test_bar_weight_matches_the_books_examples(d, book):
    assert K.bar_weight_kg_per_m(d) == pytest.approx(book, abs=0.01)   # the book prints 2 decimals (22 mm: 2.9877 shown as 2.98)


def test_bar_lengths_from_the_books_examples():
    assert K.straight_bar_length_m(8.60, 0.04, 12) == pytest.approx(8.74, abs=0.005)    # p.233: 8.60 - 8 cm + 18 x 12 mm
    assert K.stirrup_length_m(0.44, 0.17) == pytest.approx(1.42)                         # p.237
    assert K.bent_up_extra_m(0.40, 45) == pytest.approx(0.168) and K.bent_up_extra_m(0.40, 30, 2) == pytest.approx(0.216)
    assert K.steel_by_percentage_kg(10, "slab") == pytest.approx(628)                     # 10 Cu.M x 0.8% x 7850
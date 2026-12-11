"""Measurement knowledge base: the book's rules as data plus small, tested helpers the quantity engine calls."""
import json, math
from pathlib import Path

PATH = Path(__file__).with_name("data") / "measurement_rules.json"


class Knowledge:
    def __init__(self, path=PATH):
        d = json.loads(Path(path).read_text())
        self.meta, self.p, self.rules = d["meta"], d["parameters"], {r["id"]: r for r in d["rules"]}

    def rule(self, rid): return self.rules[rid]
    def by_category(self, cat): return [r for r in self.rules.values() if r["category"] == cat]

    def round_dim(self, v): return round(v / self.p["rounding"]["dimension_m"]) * self.p["rounding"]["dimension_m"]

    def opening_deduction(self, area_sqm, work):
        """True if an opening of this area is deducted for concrete / brickwork / ceiling / roof_covering ..."""
        return area_sqm > self.p["no_deduction_up_to_sqm"][work]

    def plaster_opening(self, area_sqm):
        """-> (faces_deducted, add_reveals_jambs_soffits) per the book's plastering rule."""
        po = self.p["plaster_openings"]
        if area_sqm <= po["none_up_to_sqm"]: return 0, False
        if area_sqm <= po["one_face_up_to_sqm"]: return 1, False
        return 2, True

    def paint_factor(self, surface): return self.p["paint_factor"][surface]

    def fill_after_shrinkage(self, measured_cum, heavy_machinery=False):
        return measured_cum * (1 - self.p["fill_shrinkage"]["heavy_machinery" if heavy_machinery else "ordinary"])

    def brick_wall_thickness(self, actual_m, half_brick_m=None):
        """Thickness to measure: multiples of half brick up to 3 bricks (fractions > 2 cm count as a full half brick)."""
        b = self.p["brick_thickness"]; half = half_brick_m or b["half_brick_module_m"]
        if actual_m > half * 2 * b["max_multiple_bricks"] + 1e-9: return round(actual_m, 2)
        n = math.floor(actual_m / half + 1e-9); frac = actual_m - n * half
        return round(n * half + frac, 3) if frac <= 0.02 + 1e-9 else round((n + 1) * half, 3)

    def skirting_unit(self, height_m): return "Rmt" if height_m <= self.p["skirting_rm_up_to_height_m"] else "Sq.M"

    # ---- walls (Ch.2) ----
    @staticmethod
    def long_wall_length(centre, breadth): return centre + breadth          # out-to-out

    @staticmethod
    def short_wall_length(centre, breadth): return centre - breadth         # in-to-in

    @staticmethod
    def centre_line_length(total_centre, breadth, t_junctions=0):
        """Centre line method: corners need no correction; each T-junction deducts half the item's breadth."""
        return total_centre - t_junctions * breadth / 2

    @staticmethod
    def footing_lengths(first_length, offset, steps, long_wall=True):
        """Successive footings: long walls shrink by 2 offsets per step, short walls grow by 2 offsets."""
        sign = -1 if long_wall else 1
        return [first_length + sign * 2 * offset * i for i in range(steps)]

    # ---- reinforcement (Ch.5) ----
    def bar_weight_kg_per_m(self, d_mm): return d_mm ** 2 / self.p["bar"]["weight_divisor"]
    def hook_m(self, d_mm): return self.p["bar"]["hook_factor"] * d_mm / 1000

    def straight_bar_length_m(self, member_length_m, end_cover_m, d_mm, hooks=2):
        return member_length_m - 2 * end_cover_m + hooks * self.hook_m(d_mm)

    def bent_up_extra_m(self, vertical_m, angle_deg=45, bends=1):
        return bends * self.p["bar"]["bent_up_extra_factor"][str(angle_deg)] * vertical_m

    def stirrup_length_m(self, width_m, depth_m, extra_m=None):
        return 2 * (width_m + depth_m) + (self.p["bar"]["stirrup_extra_m_default"] if extra_m is None else extra_m)

    def steel_by_percentage_kg(self, concrete_cum, member, percent=None):
        """Estimate only (no bar schedule). member: footing, beam, column, chajja, slab, lintel."""
        pct = self.p["steel_percent"]["defaults_from_book_example_p215"][member] if percent is None else percent
        return concrete_cum * pct / 100 * self.p["steel_density_kg_per_cum"]
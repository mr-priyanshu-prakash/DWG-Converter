"""Builds rules/data/measurement_rules.json from Chapter 14 of the book (read by Claude, page-referenced).
Every entry is DRAFT until a civil engineer approves it. `verified` says how a value was checked."""
import json
from pathlib import Path

R = []   # (id, category, item, unit, formula, notes, printed page)
def add(i, c, item, unit, formula, notes, page, src="Ch.14"): R.append(dict(id=i, category=c, item=item, unit=unit, formula=formula, notes=notes, page=page, status="draft", source=f"Estimating & Costing (Dutta) 28e, {src}"))

add("GEN.NET","general","All work measured net, finished item",None,None,"Same work under different conditions or nature is measured under separate items.",602)
add("GEN.ORDER","general","Order of booking dimensions",None,"L, then B, then H/D/T","Length, breadth, height or depth or thickness.",602)
add("GEN.ROUND","general","Rounding",None,None,"Dimensions 0.01 m; areas 0.01 sq m; volumes 0.01 cu m. Slab/beam/partition thickness 0.005 m.",602)
add("GEN.LEVELS","general","Height bands",None,None,"Structural concrete, brickwork and stone: foundation to plinth, plinth to first floor, and so on, measured separately. Parapet goes with the storey below.",602)
add("GEN.UNITS","general","Principle of units",None,None,"Mass/thick work: Cu.M. Shallow/thin/surface work: Sq.M. Long thin work: Rmt. Piece or job work: Nos.",603)
add("EW.EXC.FOUND","earthwork","Excavation in foundations and trenches","Cu.M","L x B x D","Classify by kind of soil and by depth. Trench bottom width = concrete width; depth taken vertical even if sides are sloped. Includes throwing 1 m clear. No deduction for deadmen.",603)
add("EW.EXC.SURFACE","earthwork","Surface excavation","Sq.M","L x B","Applies when width > 1.5 m and plan area > 10 sq m and depth <= 0.30 m.",604)
add("EW.FILL","earthwork","Return, fill and ram","Cu.M","L x B x D","Layers of 20 cm, with watering, ramming and levelling; separate item from excavation.",603)
add("EW.FILL.BANK","earthwork","Filling or banking (profile)","Cu.M","L x 1/2 x (top width + bottom width) x height","If measured as filled: deduct shrinkage 10% (ordinary) or 5% (heavy machinery consolidation).",603)
add("EW.DRESS","earthwork","Surface dressing","Sq.M","L x B","Removing vegetation and irregularities not exceeding 15 cm deep.",604)
add("EW.TIMBER","earthwork","Timbering of trench sides","Sq.M","length x depth (both sides taken as one)","Classes: depth <= 1.5 m, 1.5-5 m, > 5 m.",604)
add("CON.PCC","concrete","Plain cement concrete","Cu.M","L x B x T","Dimensions to nearest 1 cm; slab/beam/partition thickness to 0.5 cm. No deduction for openings up to 0.1 sq m.",604)
add("CON.RCC","concrete","Reinforced cement concrete","Cu.M","L x B x T (excluding steel)","Separate items for slab, beam, lintel, column, chajja, staircase, foundation, raft, footing. Steel volume is not deducted.",605)
add("CON.FORM","concrete","Formwork (if paid separately)","Sq.M","actual surface in contact with concrete","Normally included in the RCC rate. For slabs, chajjas, arches: bottom only, vertical edges not measured.",604)
add("CON.STEEL","concrete","Bar reinforcement","MT","sum of (length x weight per m) by diameter","Book unit is quintal (1 quintal = 100 kg). Includes authorised overlaps, hooks, cranks. Binding wire not measured.",604)
add("CON.CHAJJA","concrete","Chajja (alternative)","Rmt","length","State projection and average thickness.",605)
add("CON.JOINT","concrete","Expansion joints","Rmt","length","State depth, width and filling material.",605)
add("CON.DPC","concrete","Damp proof course","Sq.M","L x B","Horizontal and vertical DPC measured separately.",605)
add("CON.PRECAST","concrete","Precast concrete","Cu.M","L x B x T","Includes moulds, finish, hoisting and setting.",605)
add("CON.ROAD","concrete","Cement concrete road","Cu.M","L x B x T","Formwork included when thickness <= 20 cm; measured separately above 20 cm.",619)
add("MAS.BRICK","masonry","Brickwork","Cu.M","L x thickness x H","Thickness in multiples of half brick up to 3 bricks (see parameters). No deduction for openings <= 0.1 sq m, ends of joists/beams/lintels, or bearings <= 10 cm thick not covering full wall width. Scaffolding not measured.",605)
add("MAS.PARTITION","masonry","Half-brick partition wall","Sq.M","L x H","State thickness. Reinforcement included.",607)
add("MAS.STONE","masonry","Stone masonry","Cu.M","L x thickness x H","Thickness to nearest 1 cm; deductions as for brickwork.",607)
add("MAS.EDGING","masonry","Brick edging","Rmt","length","",607)
add("WD.CARP","woodwork","Carpenter's work","Cu.M","L x B x T","Length to nearest 2 cm, width and thickness to 2 mm.",608)
add("WD.JOIN","woodwork","Joinery","Sq.M","surface area","State thickness.",609)
add("WD.SHUTTER","woodwork","Door and window shutters","Sq.M","closed width x closed height","Measured from inside after closing, excluding chaukhat. Glazing not measured separately.",609)
add("WD.GLASS","woodwork","Glass panes","Sq.M","L x B","Dimensions to nearest 5 mm.",609)
add("WD.CHAUKHAT","woodwork","Door/window frames (chaukhat)","Cu.M","sight length (+ tenons) x section","",610)
add("WD.HANDRAIL","woodwork","Hand rails","Rmt","length along top centre line","",610)
add("WD.HARDWARE","woodwork","Builder's hardware and small fittings","Nos","count","",610)
add("ST.STRUCT","steel","Structural steel","MT","sum of (length x weight per m)","No deduction for rivet or bolt holes. Cleats, gussets, bolts, nuts added to weight.",610)
add("ST.BOLT","steel","Bolts and anchor bolts","MT","weight","Grouped by diameter.",610)
add("ST.GRILL","steel","Grills, gratings, ladders, brackets","MT","weight (or Sq.M if specified)","",610)
add("ST.RAILING","steel","Railings","Rmt","length","State height.",611)
add("ST.EXPMET","steel","Expanded metal / wire netting","Sq.M","L x B","No deduction for openings up to 0.2 sq m.",611)
add("ST.FENCE","steel","Wire fencing","Rmt","length x number of lines","",611)
add("ST.ROLLSHUT","steel","Rolling shutters","Sq.M","clear width x height, measured flat","Includes guides, spring mechanism, top cover, bottom rail, locking.",612)
add("ST.DOORWIN","steel","Steel doors and windows","Sq.M","W x H","State sizes and number.",612)
add("ST.LIGHTNING","steel","Lightning conductor tape","Rmt","length","",612)
add("RF.COVER","roof","Roof covering (sheets, tiles)","Sq.M","net laid area","No allowance for laps. Corrugated sheets measured flat, not girthed. Openings up to 0.4 sq m: not deducted (OCR unclear; confirm).",612)
add("RF.RIDGE","roof","Ridges, hips, valleys, flashings","Rmt","length","State girth.",612)
add("RF.TERRACE","roof","Flat terraced roof treatment","Sq.M","L x B","Top and underside finish included.",613)
add("RF.RWP","roof","Rain water pipe and gutter","Rmt","length","Bends and specials included. Brackets measured separately by weight.",613)
add("RF.CEIL","roof","Ceiling","Sq.M","L x B","No deduction for openings up to 0.4 sq m.",614)
add("FL.FLOOR","floors","Floors and pavings","Sq.M","net area","State thickness and material. Underlayer in Cu.M.",614)
add("FL.SKIRT","floors","Skirting and dado","Rmt","length","Height <= 30 cm: Rmt. Height > 30 cm: Sq.M.",614)
add("FN.PLASTER","finishes","Plastering","Sq.M","L x H (dimensions before plastering)","Height from floor/skirting to ceiling. Exterior above 10 m measured separately in stages of 3 m. Bands <= 30 cm in Rmt. Deductions: see parameters.",614)
add("FN.POINT","finishes","Pointing","Sq.M","flat surface area","Deductions as for plastering.",615)
add("FN.WASH","finishes","White/colour washing, distempering","Sq.M","flat area","Deductions as for plastering. Corrugated surfaces: add percentage (see parameters).",615)
add("FN.PAINT","finishes","Painting","Sq.M","flat area x multiplying factor","Doors/windows measured closed and flat, not girthed. Width or girth <= 15 cm: Rmt.",615)
add("FN.PAINT.PIPE","finishes","Painting of eaves, gutters, pipes","Rmt","length","State size and girth.",616)
add("SA.PIPE","sanitary","Pipes","Rmt","length along centre line","Fittings included; classify by type, diameter, joint.",617)
add("SA.FIXTURE","sanitary","Fixtures, traps, valves, gullies","Nos","count","State size.",617)
add("SA.MANHOLE","sanitary","Manholes","Nos","count by depth class","Up to 6 m depth enumerated; classes in parameters.",617)
add("EL.POINT","electrical","Point wiring","Nos","count by point type","",618)
add("EL.CIRCUIT","electrical","Circuit wiring","Rmt","length","",618)
add("RD.METAL","road","Road metal / ballast / grit","Cu.M","stack volume","Boulder: deduct 10% for voids.",619)
add("RD.SOLING","road","Soling","Sq.M","L x B (brick) / Cu.M (boulder)","",619)
add("RD.SUBGRADE","road","Sub-grade / formation","Sq.M","L x B","Excavation not exceeding 15 cm.",619)
add("RD.SUBBASE","road","Sub-base and light wearing surfaces","Sq.M","L x B","State minimum thickness.",619)
add("RD.BITUMEN","road","Tar and bitumen surfacing","Sq.M","L x B","State binder quantity and stone grit.",619)
add("RD.BERM","road","Side berms","km","length","Both sides under one linear measurement.",619)
add("DM.GEN","demolition","Dismantling and demolition","same as construction","same as construction","Dismantled doors and windows enumerated with size. Plaster thickness excluded from wall.",620)
add("MT.BRICK","materials","Bricks and tiles","Nos","count","",620)
add("MT.CEMENT","materials","Cement","MT","weight","50 kg bags.",620)
add("MT.AGGREGATE","materials","Sand, ballast, grit, stone","Cu.M","stack volume","",620)

# ---- Chapter 2: wall methods (pp.29-30, 46) ----
add("WALL.M1","walls","Long wall / short wall method (separate walls)","Cu.M","long wall = centre length + 1 breadth; short wall = centre length - 1 breadth; then x breadth x height","Long walls out-to-out, short (cross) walls in-to-in. Footings: each footing taken separately with its own breadth. The wall taken first is the long wall.",29,"Ch.2")
add("WALL.M2","walls","Centre line method","Cu.M","total centre length of one wall type x breadth x height","Walls of one type taken together; each type separately. Corners: no correction. Each T-junction: deduct half the item's breadth from the total centre length. A wall meeting from both sides counts as two junctions.",46,"Ch.2")
add("WALL.FOOTING","walls","Footing offsets","Cu.M","long wall footing length = previous - 2 x offset; short wall = previous + 2 x offset","Concrete offset each side 0.10-0.20 m; brick footing offset 0.05 m (standard bricks) or 0.057 m (traditional).",30,"Ch.2")
add("WALL.SYMMETRIC","walls","Symmetrical foundation","Cu.M","same centre line for excavation, concrete, footings, plinth and superstructure","Applies to symmetrical footings on both sides of the wall.",29,"Ch.2")
# ---- Chapter 5: R.C.C. and reinforcement (pp.213-214, 233-237) ----
add("RCC.ITEMS","reinforcement","R.C.C. is two items","Cu.M + MT","concrete (incl. shuttering, binding) in Cu.M; steel and bending separately by weight","No deduction of steel volume from concrete. Binding wire not taken separately.",213,"Ch.5")
add("RCC.STEEL.PCT","reinforcement","Steel by percentage of concrete (when no bar schedule)","MT","concrete volume x percentage x 7850 kg/Cu.M","Use only when detailed drawings are not available; label as an estimate. Steel density 78.5 quintal/Cu.M.",213,"Ch.5")
add("RCC.COVER","reinforcement","Concrete cover","m","end/side 0.04-0.05; slab top/bottom 0.012-0.02; beam top/bottom 0.025-0.05","",213,"Ch.5")
add("RCC.HOOK","reinforcement","Hook","m","one hook = 9 x d; straight bar hooked both ends = L + 18 x d","L = member length minus two end covers.",213,"Ch.5")
add("RCC.BENTUP","reinforcement","Bent-up (cranked) bar extra length","m","45 deg: 0.42 x d per bend (0.9 x d for two, book approx.); 30 deg: 0.27 x d per crank (0.6 x d for two)","d = vertical distance between centres of upper and lower arms = member depth - top cover - bottom cover.",213,"Ch.5")
add("RCC.STIRRUP","reinforcement","Stirrup length","m","2 x (width + depth of stirrup) + extra","Book examples add 0.20 m extra (p.237), or hooks 18d + 0.30 m (p.233). The allowance is an estimator choice; confirm.",237,"Ch.5")
add("RCC.BARWEIGHT","reinforcement","Bar weight per metre","kg/m","d_mm^2 / 162","Matches the book's examples: 10 mm 0.62, 12 mm 0.89, 20 mm 2.47, 22 mm 2.98 kg/m (pp.233, 237, 263).",233,"Ch.5")

P = {
 "rounding": {"dimension_m": 0.01, "area_sqm": 0.01, "volume_cum": 0.01, "thin_member_thickness_m": 0.005},
 "no_deduction_up_to_sqm": {"concrete": 0.1, "brickwork": 0.1, "stone_masonry": 0.1, "ceiling": 0.4, "roof_covering": 0.4, "expanded_metal": 0.2},
 "plaster_openings": {"none_up_to_sqm": 0.5, "one_face_up_to_sqm": 3.0, "note": "<=0.5: no deduction, no reveals added. 0.5-3.0: deduct one face; other face allowed for jambs/soffits/sills. >3.0: deduct both faces and measure jambs, soffits, sills."},
 "fill_shrinkage": {"ordinary": 0.10, "heavy_machinery": 0.05},
 "corrugation_addition": {"corrugated_iron": 0.14, "ac_large_corrugation": 0.20, "ac_semi_corrugated": 0.10},
 "paint_factor": {"panelled_framed_braced_door_window": 1.125, "fully_glazed_door_window": 0.5, "part_panelled_part_glazed": 1.0,
                  "flush_door": 1.0, "flush_venetian_louvered": 1.5, "boarding_with_cover_fillets": 1.05, "roof_battens": 0.75,
                  "trellis_jaffri": 2.0, "guard_bars_grills_railings_expanded_metal": 1.0, "corrugated_iron_sheet": 1.14,
                  "ac_corrugated_sheet": 1.20, "ac_semi_corrugated_sheet": 1.10, "steel_rolling_shutter": 1.25,
                  "applies": "multiplied on flat measured area; 'each side' items give a factor per painted side",
                  "verified": "all 13 values checked on the page image (printed p.616)"},
 "brick_thickness": {"half_brick_module_m": 0.10, "half_brick_9inch_m": 0.114, "max_multiple_bricks": 3,
                     "fraction_rule": "fraction <= 0.02 m: actual; fraction > 0.02 m: full half brick. Above 3 bricks: actual to nearest 0.01 m."},
 "skirting_rm_up_to_height_m": 0.30,
 "plaster_band_rm_up_to_width_m": 0.30,
 "plaster_exterior_stage": {"above_height_m": 10.0, "stage_m": 3.0},
 "surface_excavation": {"min_width_m": 1.5, "min_plan_area_sqm": 10.0, "max_depth_m": 0.30},
 "surface_dressing_max_depth_m": 0.15,
 "cc_road_formwork_included_up_to_thickness_m": 0.20,
 "lead_lift": {"lead_m": 30, "lift_m": 1.5, "note": "ISI lead unit is 50 m"},
 "painting_rm_up_to_width_m": 0.15,
 "manhole_depth_classes_m": {"shallow_up_to": 2.1, "deep_up_to": 4.2, "extra_deep_up_to": 6.0, "ocr_uncertain": True},
 "point_wiring_classes_m": {"short_up_to": 3, "medium_up_to": 6, "long_up_to": 10, "ocr_uncertain": True},
 "steel_unit": {"book": "quintal", "app": "MT", "quintal_to_kg": 100},
 "steel_density_kg_per_cum": 7850,
 "steel_percent": {"ranges": {"lintel_slab": [0.7, 1.0], "beam": [1.0, 2.0], "column": [1.0, 5.0], "foundation": [0.5, 0.8]},
                   "defaults_from_book_example_p215": {"footing": 0.5, "beam": 1.0, "column": 1.5, "chajja": 0.5, "slab": 0.8, "lintel": 0.8},
                   "note": "foundation upper bound and column upper bound read from OCR; confirm. Defaults are the percentages the book's Example 1 uses."},
 "bar": {"hook_factor": 9, "bent_up_extra_factor": {"45": 0.42, "30": 0.27}, "stirrup_extra_m_default": 0.20, "weight_divisor": 162},
 "covers_m": {"end_side": [0.04, 0.05], "slab_top_bottom": [0.012, 0.02], "beam_top_bottom": [0.025, 0.05]},
 "footing_offset_m": {"concrete": [0.10, 0.20], "brick_standard": 0.05, "brick_traditional": 0.057},
}
out = Path(__file__).with_name("data") / "measurement_rules.json"
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps({"meta": {"source": "B.N. Dutta, Estimating and Costing in Civil Engineering, 28e (Ch.14 based on IS 1200; Ch.2; Ch.5)",
    "status": "DRAFT - read from OCR text; painting factors verified on page image; bar weights checked against the book examples; needs civil-engineer review",
    "chapters_read": ["Ch.14 (measurement rules)", "Ch.2 (wall methods)", "Ch.5 (reinforcement)"], "todo": ["Ch.7 road earthwork details", "Ch.5 slab/column worked examples", "Ch.3 deduction tables"]},
    "parameters": P, "rules": R}, indent=1))
print("wrote", out, len(R), "rules")
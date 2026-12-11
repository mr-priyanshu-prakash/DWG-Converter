"""BOQ-row knowledge: for every row of a company BOQ, HOW it can be quantified and what it needs.
Deterministic (code section + description keywords). IMPLEMENTED lists the methods the app computes today."""
import re

NEEDS = {"plan": "from the plan (walls, openings, areas)",
         "floor": "from the building footprint + slab parameters",
         "foundation": "footing / column schedule and depths (structural drawing or inputs)",
         "levels": "survey levels (cut and fill)",
         "survey": "survey of existing structures (demolition)",
         "site": "site plan: roads, parking, drains (Master Plan)",
         "services": "plumbing / MEP drawings",
         "structural": "structural, PEB or bridge drawings",
         "other": "project input"}
IMPLEMENTED = {"plan", "floor"}


def classify(code, desc, unit=None):
    s = code.split()[0]; d = (desc or "").lower()
    if s == "D": return "survey"
    if s == "L": return "levels"
    if s == "R": return "site"
    if s == "W": return "services"
    if s == "E": return "floor" if re.search(r"termite|anti-?\s?ter", d) else "foundation"
    if s == "C":
        if re.search(r"ldpe|floor|topping|hardening|densif|joint|dowel|vd ", d): return "floor"
        if re.search(r"bridge|deck|girder|pier|abutment|retaining|r\.?\s?e\.? wall|kerb|crash barrier|bearing|approach slab", d): return "structural"
        return "foundation"
    if s == "G": return "plan"
    if s == "S": return "plan" if re.search(r"roofing|cladding|galvalume|sheet", d) else "structural"
    return "other"


def status_text(method, implemented=IMPLEMENTED):
    return f"Computable: {NEEDS[method]}; mapping not set" if method in implemented else f"Needs: {NEEDS[method]}"
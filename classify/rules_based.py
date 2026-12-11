"""Module 3a: rule-based element typing. First rule that matches wins; unmatched -> 'unclassified'
(those go to the vision fallback later). Rules live in rules.json so they can be edited without code."""
import json, re
from collections import Counter, defaultdict
from pathlib import Path

RULES_FILE = Path(__file__).with_name("rules.json")
UNCLASSIFIED = {"element": "unclassified", "group": "unknown", "rule": None}


def load_rules(path=RULES_FILE):
    rules = json.loads(Path(path).read_text())
    for r in rules:
        r["_layer"] = re.compile(r["layer"], re.I)
        r["_block"] = re.compile(r["block"], re.I) if r.get("block") else None
    return rules


def classify_entity(e, rules):
    layer, block = e.get("layer", ""), e.get("block") or ""
    for r in rules:
        if r["_block"] is not None and not (e["type"] == "INSERT" and r["_block"].search(block)):
            continue
        if r["_layer"].search(layer):
            return {"element": r["type"], "group": r["group"], "rule": r["id"]}
    return UNCLASSIFIED


def classify_all(entities, rules=None):
    rules = rules or load_rules()
    for e in entities:
        e["class"] = classify_entity(e, rules)
    return entities


def summarise(entities):
    """element -> counts, by entity type, total length and area (raw drawing units)."""
    out = defaultdict(lambda: {"group": None, "count": 0, "by_type": Counter(), "length": 0.0, "area": 0.0, "layers": Counter()})
    for e in entities:
        c = e["class"]; s = out[c["element"]]
        s["group"] = c["group"]; s["count"] += 1; s["by_type"][e["type"]] += 1; s["layers"][e["layer"]] += 1
        s["length"] += e.get("length") or 0.0
        if e.get("closed") or e["type"] == "HATCH":
            s["area"] += e.get("area") or 0.0
    return out
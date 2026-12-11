from classify.rules_based import classify_all, load_rules, summarise


def E(layer, t="LINE", **kw): return {"type": t, "layer": layer, **kw}


def test_layer_rules_and_priority():
    r = load_rules()
    ents = classify_all([E("WALL"), E("Door", "INSERT", block="rs2 ele"), E("Door", "INSERT", block="FD"),
                         E("Door"), E("DOOR_SYMBOL", "INSERT", block="RS"), E("WIN", "INSERT", block="EL W1"),
                         E("31419-A-90-D-E-Column Detail$0$A400G7-FinishesGen"), E("MY NEW LAYER")], r)
    got = [e["class"]["element"] for e in ents]
    assert got == ["wall", "rolling_shutter_elevation", "fire_door", "door", "rolling_shutter",
                   "window", "column_detail", "unclassified"]


def test_block_rule_needs_an_insert_and_summary_totals():
    r = load_rules()
    ents = classify_all([E("WALL", length=1000.0), E("WALL", "LWPOLYLINE", length=500.0, closed=True, area=40.0),
                         E("x", "LINE", block="rwp 1")], r)
    assert ents[2]["class"]["element"] == "unclassified"         # block rules apply to INSERT only
    s = summarise(ents)["wall"]
    assert s["count"] == 2 and s["length"] == 1500.0 and s["area"] == 40.0
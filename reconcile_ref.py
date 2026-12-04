"""Reference implementation of the ogmp-reconcile method (METHOD.md, spec version 0.1).

Pure Python, standard library only. It is the oracle for the shared test cases in
spec/test-cases/. Any other implementation (the browser tool, the future Python
package) must reproduce its numbers within the tolerance stated in METHOD.md.
"""
from math import sqrt

SPEC_VERSION = "0.1"
Z95 = 1.959963984540054          # used to convert stated 95 % expanded uncertainty to 1 sigma
Z_TABLE = {0.90: 1.6448536269514722, 0.95: 1.959963984540054, 0.99: 2.5758293035489004}
OUTCOMES = ("P1", "P2a", "P2b", "P2c", "P2d", "P3")


def _sigma(value, unc_pct):
    return abs(value) * (unc_pct or 0.0) / 100.0 / Z95


def aggregate(values, sigmas, rho):
    """Sum of estimates with a common pairwise correlation rho (METHOD.md 4.1)."""
    total = sum(values)
    s2 = sum(s * s for s in sigmas)
    ssum = sum(sigmas)
    var = (1.0 - rho) * s2 + rho * ssum * ssum
    return total, sqrt(max(var, 0.0))


def evaluate(A, sA, B, sB, z, materiality_pct):
    """Comparison of inventory A and site-level B on the same basis (METHOD.md 5)."""
    d = B - A
    qA, qB = sA > 0, sB > 0
    sd = sqrt(sA * sA + sB * sB)
    band_A = abs(d) <= z * sA            # site-level central estimate inside the source-level band
    band_B = abs(d) <= z * sB            # inventory central estimate inside the site-level band
    if qA and qB:
        agreement = "pass" if (band_A and band_B) else ("partial" if (band_A or band_B) else "fail")
    elif qB:
        agreement = "pass" if band_B else "fail"
    elif qA:
        agreement = "pass" if band_A else "fail"
    else:
        agreement = "not_assessable"
    rel = d / A if A > 0 else None
    material = (abs(rel) > materiality_pct / 100.0) if rel is not None else (d != 0)
    z_stat = d / sd if sd > 0 else None
    eu_sig = (abs(z_stat) > z) if sd > 0 else (d != 0)
    if agreement == "not_assessable":
        status = "not_assessable"
    elif agreement == "pass":
        status = "agreement_review" if material else "agreement"
    elif agreement == "partial":
        status = "borderline"
    else:
        status = "discrepancy"
    return {"A": A, "sigma_A": sA, "B": B, "sigma_B": sB, "d": d, "sigma_d": sd, "z_stat": z_stat,
            "band_A_contains_B": band_A if qA else None, "band_B_contains_A": band_B if qB else None,
            "quantified_A": qA, "quantified_B": qB, "agreement": agreement, "rel_diff": rel,
            "material": material, "eu_significant": eu_sig, "status": status}


def reconcile(inp):
    s = inp.get("settings", {})
    mode = s.get("mode", "annualized")
    conf = s.get("confidence", 0.95)
    z = Z_TABLE[conf]
    rho = s.get("correlation", 0.0)
    H = s.get("operating_hours", 8760.0)
    temporal_pct = s.get("temporal_unc_pct", 0.0)
    mat = s.get("materiality_pct", 30.0)
    outcome = s.get("outcome")
    l5_basis = s.get("l5_basis")
    inst = mode == "instantaneous"

    sources = inp.get("sources", [])
    readings = inp.get("readings", [])
    adjustments = inp.get("adjustments", [])

    units_with_readings = []
    for r in readings:
        u = r.get("unit", "Site")
        if u not in units_with_readings:
            units_with_readings.append(u)
    all_units = list(units_with_readings)
    for src in sources:
        u = src.get("unit", "Site")
        if u not in all_units:
            all_units.append(u)

    def cmp_val(src):            # value on the comparison basis
        return src["rate_kgh"] if inst else src["annual_t"]

    def is_compared(src):
        return src.get("in_scope", True) and src.get("unit", "Site") in units_with_readings

    # ---- site-level per unit --------------------------------------------------------------
    unit_site = {}
    flags = []
    for u in units_with_readings:
        rs = [r for r in readings if r.get("unit", "Site") == u]
        n = len(rs)
        m = sum(r["rate_kgh"] for r in rs) / n
        sig_instr2 = sum(_sigma(r["rate_kgh"], r.get("unc_pct", 0.0)) ** 2 for r in rs) / (n * n)
        if n >= 2:
            var = sum((r["rate_kgh"] - m) ** 2 for r in rs) / (n - 1)
            sig_samp2 = var / n
        else:
            sig_samp2 = 0.0
            flags.append({"code": "single_reading", "unit": u})
        sig_rate = sqrt(sig_instr2 + sig_samp2)               # kg/h, 1 sigma
        B_ann = m * H / 1000.0
        sig_ann = sqrt((H / 1000.0) ** 2 * sig_rate ** 2 + (temporal_pct / 100.0 * B_ann / Z95) ** 2)
        unit_site[u] = {"n": n, "mean_rate": m, "sigma_rate": sig_rate, "B_ann": B_ann, "sigma_ann": sig_ann}

    # ---- inventory --------------------------------------------------------------------------
    def agg_annual(srcs):
        return aggregate([x["annual_t"] for x in srcs],
                         [_sigma(x["annual_t"], x.get("unc_pct", 0.0)) for x in srcs], rho)

    def agg_cmp(srcs):
        return aggregate([cmp_val(x) for x in srcs],
                         [_sigma(cmp_val(x), x.get("unc_pct", 0.0)) for x in srcs], rho)

    compared = [x for x in sources if is_compared(x)]
    omitted = [x for x in sources if not is_compared(x)]
    L4, sL4 = agg_annual(sources)
    O, sO = agg_annual(omitted)
    A_ann, sA_ann = agg_annual(compared)
    B_ann = sum(v["B_ann"] for v in unit_site.values())
    sB_ann = sqrt(sum(v["sigma_ann"] ** 2 for v in unit_site.values()))

    # ---- comparison basis --------------------------------------------------------------------
    A_c, sA_c = agg_cmp(compared)
    if inst:
        B_c = sum(v["mean_rate"] for v in unit_site.values())
        sB_c = sqrt(sum(v["sigma_rate"] ** 2 for v in unit_site.values()))
    else:
        B_c, sB_c = B_ann, sB_ann

    site = evaluate(A_c, sA_c, B_c, sB_c, z, mat) if units_with_readings else None
    if site is None:
        site = {"A": 0.0, "sigma_A": 0.0, "B": 0.0, "sigma_B": 0.0, "d": 0.0, "sigma_d": 0.0, "z_stat": None,
                "band_A_contains_B": None, "band_B_contains_A": None, "quantified_A": False,
                "quantified_B": False, "agreement": "not_assessable", "rel_diff": None, "material": False,
                "eu_significant": False, "status": "not_assessable"}

    units = []
    for u in all_units:
        cs = [x for x in compared if x.get("unit", "Site") == u]
        if u in unit_site:
            Au, sAu = agg_cmp(cs)
            if inst:
                Bu, sBu = unit_site[u]["mean_rate"], unit_site[u]["sigma_rate"]
            else:
                Bu, sBu = unit_site[u]["B_ann"], unit_site[u]["sigma_ann"]
            ev = evaluate(Au, sAu, Bu, sBu, z, mat)
            ev["unit"] = u
            ev["n_readings"] = unit_site[u]["n"]
            units.append(ev)
        else:
            flags.append({"code": "unit_no_site_data", "unit": u})
            units.append({"unit": u, "status": "no_site_data"})
    for u in units_with_readings:
        if not any(x.get("unit", "Site") == u for x in sources):
            flags.append({"code": "unit_no_inventory", "unit": u})
    if site["status"] == "not_assessable" and units_with_readings:
        flags.append({"code": "uncertainty_not_quantified"})
    if not units_with_readings:
        flags.append({"code": "no_site_readings"})
    unit_status = [x["status"] for x in units if x["status"] != "no_site_data"]
    if site["status"] in ("agreement", "agreement_review") and "discrepancy" in unit_status:
        flags.append({"code": "compensating_errors_possible"})

    # ---- adjustments and waterfall (comparison basis) ----------------------------------------
    adj_c, adj_a, adj_sig_a2 = 0.0, 0.0, 0.0
    adj_ann_complete = True
    for a in adjustments:
        v = a["value"]
        adj_c += v
        ann = a.get("annual_t", None if inst else v)
        if ann is None:
            adj_ann_complete = False
        else:
            adj_a += ann
            adj_sig_a2 += _sigma(ann, a.get("unc_pct", 0.0)) ** 2
    residual = site["d"] - adj_c

    waterfall = [{"key": "inventory", "value": site["A"]}]
    for a in adjustments:
        waterfall.append({"key": "adjustment", "cause": a.get("cause"), "value": a["value"]})
    waterfall.append({"key": "unexplained", "value": residual})
    waterfall.append({"key": "site_level", "value": site["B"]})

    # ---- Level 5 candidates (annual, t/yr) ---------------------------------------------------
    cands = {}
    cands["L4_as_L5"] = {"value": L4, "sigma": sL4}
    cands["site_based"] = {"value": B_ann + O, "sigma": sqrt(sB_ann ** 2 + sO ** 2)}
    cands["L4_plus_diff"] = {"value": L4 + (B_ann - A_ann), "sigma": sqrt(sL4 ** 2 + sA_ann ** 2 + sB_ann ** 2)}
    if adj_ann_complete:
        cands["L4_plus_adj"] = {"value": L4 + adj_a, "sigma": sqrt(sL4 ** 2 + adj_sig_a2)}
    for c in cands.values():
        c["U95_pct"] = (Z95 * c["sigma"] / c["value"] * 100.0) if c["value"] > 0 else None

    key = None
    if outcome == "P1":
        key = "site_based" if l5_basis == "site" else "L4_as_L5"
    elif outcome == "P2a":
        key = "L4_plus_adj"
    elif outcome == "P2b":
        key = "L4_plus_diff" if l5_basis == "difference" else "L4_plus_adj"
    elif outcome == "P2c":
        key = "site_based"
    elif outcome == "P2d":
        key = "L4_as_L5"
    selected = None
    if key and key in cands:
        selected = {"key": key, **cands[key]}

    return {
        "spec_version": SPEC_VERSION, "mode": mode, "z": z,
        "site": site, "units": units, "flags": flags,
        "annual": {"L4": L4, "sigma_L4": sL4, "omitted": O, "sigma_omitted": sO,
                   "compared_inventory": A_ann, "sigma_compared_inventory": sA_ann,
                   "site_level": B_ann, "sigma_site_level": sB_ann},
        "adjustments": {"explained": adj_c, "residual": residual,
                        "explained_annual": adj_a if adj_ann_complete else None},
        "waterfall": waterfall,
        "level5": {"candidates": cands, "selected": selected, "outcome": outcome},
    }

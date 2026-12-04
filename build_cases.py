"""Builds spec/test-cases/*.json. Inputs are written by hand below; expected outputs are produced by the
reference implementation and then checked by every other implementation. Run from the repo root:
    python3 spec/build_cases.py
"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "reference"))
from reconcile_ref import reconcile

OUT = os.path.join(os.path.dirname(__file__), "test-cases")

def src(i, unit, annual, unc, **kw):
    d = {"id": i, "unit": unit, "annual_t": annual, "unc_pct": unc}
    d.update(kw); return d

def rd(i, unit, rate, unc):
    return {"id": i, "unit": unit, "rate_kgh": rate, "unc_pct": unc}

CASES = []
def case(slug, description, inp):
    inp = dict(inp); inp.setdefault("schema", "ogmp-reconcile/0.1")
    CASES.append((slug, description, inp))

case("01-agreement-annualized",
     "Two sources, three readings, independent errors. Site-level inside the inventory band: agreement.",
     {"settings": {"mode": "annualized", "correlation": 0, "operating_hours": 8760, "temporal_unc_pct": 20, "outcome": "P1"},
      "sources": [src("s1", "Site", 60, 40), src("s2", "Site", 40, 30)],
      "readings": [rd("r1", "Site", 11.0, 25), rd("r2", "Site", 12.0, 25), rd("r3", "Site", 10.0, 25)]})

case("02-discrepancy-p2a",
     "Site-level about twice the inventory. Two quantified causes; outcome P2a (updated Level 4).",
     {"settings": {"mode": "annualized", "operating_hours": 8760, "temporal_unc_pct": 15, "outcome": "P2a"},
      "sources": [src("tank", "Site", 50, 30), src("fug", "Site", 20, 50), src("vent", "Site", 10, 40)],
      "readings": [rd("r1", "Site", 18.0, 20), rd("r2", "Site", 20.0, 20)],
      "adjustments": [{"cause": "missing_source", "label": "Unlisted compressor vent", "value": 45, "annual_t": 45, "unc_pct": 35},
                      {"cause": "method_error", "label": "Tank flash factor corrected", "value": 20, "annual_t": 20, "unc_pct": 40}]})

case("03-scope-omitted-and-unmeasured-unit",
     "One source excluded (below detection), one unit without readings. Omitted sources feed the site-based Level 5 estimate (P2c).",
     {"settings": {"mode": "annualized", "operating_hours": 8000, "temporal_unc_pct": 10, "outcome": "P2c"},
      "sources": [src("a1", "Pad A", 30, 35), src("a2", "Pad A", 12, 60, in_scope=False, scope_reason="below_detection"),
                  src("b1", "Pad B", 25, 30), src("c1", "Pad C", 15, 40)],
      "readings": [rd("ra1", "Pad A", 5.2, 30), rd("ra2", "Pad A", 4.6, 30), rd("rb1", "Pad B", 3.9, 30), rd("rb2", "Pad B", 4.3, 30)]})

case("04-correlated-rho-1",
     "Same sources as case 01 with fully correlated source errors (rho = 1).",
     {"settings": {"mode": "annualized", "correlation": 1, "operating_hours": 8760, "temporal_unc_pct": 20, "outcome": "P1"},
      "sources": [src("s1", "Site", 60, 40), src("s2", "Site", 40, 30)],
      "readings": [rd("r1", "Site", 11.0, 25), rd("r2", "Site", 12.0, 25), rd("r3", "Site", 10.0, 25)]})

case("05-instantaneous",
     "Instantaneous reconciliation in kg/h with annual inventory values for Level 5. Outcome P2b using the annual difference.",
     {"settings": {"mode": "instantaneous", "operating_hours": 8760, "temporal_unc_pct": 30, "outcome": "P2b", "l5_basis": "difference"},
      "sources": [src("s1", "Site", 70, 30, rate_kgh=7.0), src("s2", "Site", 25, 50, rate_kgh=2.6), src("s3", "Site", 5, 80, rate_kgh=0.5)],
      "readings": [rd("r1", "Site", 14.0, 20)]})

case("06-compensating-errors",
     "Totals agree but the two pads differ in opposite directions: compensating errors flagged.",
     {"settings": {"mode": "annualized", "operating_hours": 8760, "temporal_unc_pct": 0, "outcome": "P1"},
      "sources": [src("a", "Pad A", 40, 10), src("b", "Pad B", 40, 10)],
      "readings": [rd("ra1", "Pad A", 2.28, 5), rd("ra2", "Pad A", 2.28, 5), rd("rb1", "Pad B", 6.85, 5), rd("rb2", "Pad B", 6.85, 5)]})

case("07-only-site-uncertainty",
     "Inventory uncertainty not entered. Only the site-level band is used.",
     {"settings": {"mode": "annualized", "operating_hours": 8760, "temporal_unc_pct": 25, "outcome": "P1"},
      "sources": [src("s1", "Site", 30, 0), src("s2", "Site", 20, 0)],
      "readings": [rd("r1", "Site", 5.0, 30), rd("r2", "Site", 6.5, 30)]})

case("08-not-assessable",
     "No uncertainty anywhere and a single reading: cannot be assessed.",
     {"settings": {"mode": "annualized", "operating_hours": 8760, "outcome": "P3"},
      "sources": [src("s1", "Site", 30, 0)],
      "readings": [rd("r1", "Site", 5.0, 0)]})

case("09-overlap-but-material",
     "Large uncertainties make the intervals overlap, but the central estimates differ by more than the materiality flag.",
     {"settings": {"mode": "annualized", "operating_hours": 8760, "temporal_unc_pct": 40, "materiality_pct": 30, "outcome": "P2d"},
      "sources": [src("s1", "Site", 100, 60)],
      "readings": [rd("r1", "Site", 7.0, 60), rd("r2", "Site", 7.4, 60)]})

case("10-borderline",
     "Site-level inside the inventory band but the inventory is outside the (tighter) site-level band: partial.",
     {"settings": {"mode": "annualized", "operating_hours": 8760, "temporal_unc_pct": 0, "outcome": "P1"},
      "sources": [src("s1", "Site", 100, 60)],
      "readings": [rd("r1", "Site", 7.0, 10), rd("r2", "Site", 7.0, 10)]})

case("11-confidence-99",
     "Case 01 evaluated at 99 % confidence.",
     {"settings": {"mode": "annualized", "confidence": 0.99, "operating_hours": 8760, "temporal_unc_pct": 20, "outcome": "P2a"},
      "sources": [src("s1", "Site", 60, 40), src("s2", "Site", 40, 30)],
      "readings": [rd("r1", "Site", 14.0, 25), rd("r2", "Site", 15.0, 25), rd("r3", "Site", 13.0, 25)],
      "adjustments": [{"cause": "operational_event", "label": "Unlit flare during survey", "value": 12, "annual_t": 12, "unc_pct": 50}]})

case("12-p3-unresolved",
     "Unresolved discrepancy: stays at Level 4, no Level 5 estimate selected.",
     {"settings": {"mode": "annualized", "operating_hours": 8760, "temporal_unc_pct": 10, "outcome": "P3"},
      "sources": [src("s1", "Site", 20, 30)],
      "readings": [rd("r1", "Site", 9.0, 15), rd("r2", "Site", 10.0, 15)]})

case("13-unit-without-inventory",
     "A unit has readings but no inventory sources.",
     {"settings": {"mode": "annualized", "operating_hours": 8760, "temporal_unc_pct": 0, "outcome": "P2c"},
      "sources": [src("s1", "Pad A", 20, 30)],
      "readings": [rd("r1", "Pad A", 2.5, 20), rd("r2", "Pad A", 2.3, 20), rd("r3", "Pad B", 1.0, 20), rd("r4", "Pad B", 1.2, 20)]})

os.makedirs(OUT, exist_ok=True)
for f in os.listdir(OUT):
    if f.endswith(".json"): os.remove(os.path.join(OUT, f))
for slug, desc, inp in CASES:
    doc = {"name": slug, "description": desc, "input": inp, "expected": reconcile(inp), "tolerance": {"rel": 1e-9, "abs": 1e-9}}
    with open(os.path.join(OUT, slug + ".json"), "w") as fh:
        json.dump(doc, fh, indent=2); fh.write("\n")
print("wrote", len(CASES), "cases")

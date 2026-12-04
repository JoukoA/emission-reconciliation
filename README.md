# ogmp-reconcile

Open method and tools for reconciling bottom-up (source-level) methane inventories with top-down (site-level) measurements, framed for the OGMP 2.0 Level 4 to Level 5 step and for the comparison and reconciliation duties in Article 12 of the EU methane regulation.

Status: draft, spec version 0.1.

## What is here

| Path | Content |
|---|---|
| `METHOD.md` | The specification: inputs, calculations, status rules, Level 5 candidates |
| `spec/input.schema.json` | JSON Schema for the input |
| `spec/test-cases/` | Shared test vectors (input and expected output) |
| `spec/build_cases.py` | Regenerates the test vectors from the reference implementation |
| `reference/reconcile_ref.py` | Pure-Python reference implementation (standard library only) |
| `tests/py_conformance.py`, `tests/js_conformance.js` | Check the reference implementation and the browser tool's core against the test vectors |
| `.github/workflows/conformance.yml` | Runs both checks on every push |
| `web/ogmp-reconciliation.html` | Single-file browser tool, client side only. Hosted at https://aroheina.online/tools/ogmp-reconciliation/ |

## Quick start

    python3 tests/py_conformance.py
    node tests/js_conformance.js

Run one case through the reference implementation:

    python3 -c "import json,sys; sys.path.insert(0,'reference'); from reconcile_ref import reconcile; print(json.dumps(reconcile(json.load(open('spec/test-cases/01-agreement-annualized.json'))['input']), indent=1))"

## Planned (phase 2)

Installable Python package and CLI, a Jupyter notebook, synthetic sample facilities and a seeded Monte Carlo option. CI already runs the test vectors against both implementations.

## Disclaimer

This is a screening and documentation aid. It is not verification, assurance or legal advice. Reconciliation is an investigation by people who know the site. Where OGMP guidance or the regulation differs from this repository, they prevail.

## Licence

MIT. Sample data in this repository is synthetic.

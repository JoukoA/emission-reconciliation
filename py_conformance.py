"""Checks that the reference implementation reproduces the stored expected outputs.
Usage: python3 tests/py_conformance.py"""
import json, os, sys
root = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(root, "reference"))
from reconcile_ref import reconcile

def close(e, a, tol):
    if isinstance(e, dict):
        return isinstance(a, dict) and set(e) == set(a) and all(close(e[k], a[k], tol) for k in e)
    if isinstance(e, list):
        return isinstance(a, list) and len(e) == len(a) and all(close(x, y, tol) for x, y in zip(e, a))
    if isinstance(e, bool) or e is None or isinstance(e, str):
        return e == a
    return abs(a - e) <= tol["abs"] + tol["rel"] * abs(e)

d = os.path.join(root, "spec", "test-cases"); bad = 0; n = 0
for f in sorted(os.listdir(d)):
    if not f.endswith(".json"): continue
    t = json.load(open(os.path.join(d, f))); ok = close(t["expected"], json.loads(json.dumps(reconcile(t["input"]))), t["tolerance"])
    n += 1; bad += (not ok); print("ok  " if ok else "FAIL", f)
print(n, "cases,", bad, "failures"); sys.exit(1 if bad else 0)

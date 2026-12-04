// Runs the shared test cases against the calculation core embedded in web/ogmp-reconciliation.html.
// Usage: node tests/js_conformance.js
const fs = require('fs'), path = require('path');
const html = fs.readFileSync(path.join(__dirname, '..', 'web', 'ogmp-reconciliation.html'), 'utf8');
const a = html.indexOf('/* ===== Core'), b = html.indexOf('window.OGMP={reconcile:reconcile};');
if (a < 0 || b < 0) { console.error('core markers not found'); process.exit(2); }
global.window = {};
eval(html.slice(a, b) + 'window.OGMP={reconcile:reconcile};');
const dir = path.join(__dirname, '..', 'spec', 'test-cases');
let bad = 0, n = 0;
function cmp(e, x, p, tol) {
  if (e === null || typeof e !== 'object') {
    if (typeof e === 'number') { if (typeof x !== 'number' || Math.abs(x - e) > tol.abs + tol.rel * Math.abs(e)) { bad++; console.log('NUM', p, e, x); } }
    else if (e !== x) { bad++; console.log('VAL', p, e, x); }
    return;
  }
  if (Array.isArray(e)) {
    if (!Array.isArray(x) || x.length !== e.length) { bad++; console.log('LEN', p); return; }
    e.forEach((v, i) => cmp(v, x[i], p + '[' + i + ']', tol)); return;
  }
  const ek = Object.keys(e).sort(), xk = x && typeof x === 'object' ? Object.keys(x).sort() : [];
  if (JSON.stringify(ek) !== JSON.stringify(xk)) { bad++; console.log('KEYS', p, ek.join(), '|', xk.join()); }
  ek.forEach(k => { if (x && k in x) cmp(e[k], x[k], p + '.' + k, tol); });
}
fs.readdirSync(dir).filter(f => f.endsWith('.json')).sort().forEach(f => {
  const t = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
  const r = JSON.parse(JSON.stringify(window.OGMP.reconcile(t.input)));
  const before = bad; cmp(t.expected, r, '', t.tolerance); n++;
  console.log(bad === before ? 'ok  ' : 'FAIL', f);
});
console.log(n + ' cases, ' + bad + ' mismatches');
process.exit(bad ? 1 : 0);

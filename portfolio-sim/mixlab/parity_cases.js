// Parity check for arbitrary cases: the browser engine (engine.js) against the Python engine (portfolio_sim/flows.py).
// Usage: node mixlab/parity_cases.js cases.json   (written by portfolio_sim/builder.py and tests/test_builder.py)
// cases.json: { cases: [{ dates: [...], px: [[...], ...], weights, classes, opts, expect: {xirr, final_after_tax,
//               total_tax, trades} }] }
const fs = require("fs");
const E = require("./engine.js");
const P = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
let worst = { xirr: 0, value: 0, tax: 0, trades: 0 };
for (const c of P.cases) {
  const r = E.simulate(c.dates.map(d => new Date(d + "T00:00:00Z")), c.px, c.weights, c.classes, c.opts);
  worst.xirr = Math.max(worst.xirr, Math.abs(r.xirr - c.expect.xirr));
  worst.value = Math.max(worst.value, Math.abs(r.finalAfterTax - c.expect.final_after_tax));
  worst.tax = Math.max(worst.tax, Math.abs(r.totalTax - c.expect.total_tax));
  worst.trades = Math.max(worst.trades, Math.abs(r.trades - c.expect.trades));
}
console.log(`parity: ${P.cases.length} cases; max differences: XIRR ${worst.xirr.toExponential(2)}, ` +
  `final value ₹${worst.value.toFixed(4)}, tax ₹${worst.tax.toFixed(4)}, trades ${worst.trades}`);
if (worst.xirr > 1e-9 || worst.value > 0.01 || worst.tax > 0.01 || worst.trades > 0) process.exit(1);

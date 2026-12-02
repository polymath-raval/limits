// Parity check: the browser engine (engine.js) must reproduce the Python engine (portfolio_sim/flows.py).
// Usage: node mixlab/parity.js build/mixlab_payload.json   (run by mixlab/build.py)
const fs = require("fs");
const E = require("./engine.js");
const P = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const dates = P.dates.map(d => new Date(d + "T00:00:00Z"));
let worst = { xirr: 0, value: 0, rel: 0, tax: 0, trades: 0, dd: 0 }, n = 0;
for (const ref of P.reference) {
  const i0 = P.dates.indexOf(ref.start), i1 = P.dates.indexOf(ref.end);
  const single = P.assets.includes(ref.preset) || ref.preset === P.bench;
  const assets = single ? [ref.preset] : P.assets;
  const w = single ? [1] : P.presets[ref.preset][1].map(x => x / 100);
  const opts = { initial: P.lump, ...(single ? {} : P.rules[ref.rule][1]) };
  const px = dates.slice(i0, i1 + 1).map((_, k) => assets.map(a => P.prices[a][i0 + k]));
  const r = E.simulate(dates.slice(i0, i1 + 1), px, w, assets.map(a => P.classes[a]), opts);
  const dd = Math.min(...E.drawdowns(r.navs));
  worst.xirr = Math.max(worst.xirr, Math.abs(r.xirr - ref.xirr));
  worst.value = Math.max(worst.value, Math.abs(r.finalAfterTax - ref.final_after_tax));
  worst.rel = Math.max(worst.rel, Math.abs(r.finalAfterTax - ref.final_after_tax) / ref.final_after_tax);
  worst.tax = Math.max(worst.tax, Math.abs(r.totalTax - ref.total_tax));
  worst.trades = Math.max(worst.trades, Math.abs(r.trades - ref.trades));
  worst.dd = Math.max(worst.dd, Math.abs(dd - ref.max_dd));
  if (ref.invested != null) worst.rel = Math.max(worst.rel, Math.abs(r.invested - ref.invested) / ref.invested);
  n++;
}
console.log(`parity: ${n} runs; max differences: XIRR ${worst.xirr.toExponential(2)}, final value ₹${worst.value.toFixed(4)} (relative ${worst.rel.toExponential(1)}), ` +
  `tax ₹${worst.tax.toFixed(4)}, trades ${worst.trades}, worst fall ${worst.dd.toExponential(2)}`);
// float rounding grows with the rupee amounts, so values are compared relatively (1 part in 100 million)
if (worst.xirr > 1e-9 || worst.rel > 1e-8 || worst.tax > 0.05 || worst.trades > 0 || worst.dd > 1e-9) process.exit(1);

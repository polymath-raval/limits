/* Mix Lab engine: a line-by-line port of portfolio_sim/flows.py (simulate_flows) for lump sums, plus the metrics
 * the scorecard needs. Runs in the browser (inlined into the report) and in Node (parity check against Python).
 *
 * Monthly rows (month-end). Lump sum on the first row at target weights. Rebalancing: on December rows, if any
 * asset is more than `band` from target (or always, with calendar "annual"), sell/buy back to target. Tax: FIFO lots,
 * current Indian rules (equity 20% short / 12.5% long above a ₹1.25 lakh yearly exemption; gold and international
 * at the slab rate short-term, 12.5% long-term), settled each March and paid from the investor's pocket; the last
 * row sells everything. Returns are XIRR on every cash flow (investment, yearly tax bills, final after-tax value).
 */
const MixEngine = (() => {
  const HOLD_DAYS = { eq: 365, gold: 365, intl: 730 };
  const TAX = { stEq: 0.20, lt: 0.125, slab: 0.30, exemption: 125000 };
  const DAY = 86400000;
  const days = (a, b) => Math.round((b - a) / DAY);
  const fyOf = d => (d.getUTCMonth() >= 3 ? d.getUTCFullYear() + 1 : d.getUTCFullYear());

  function emptyGains() { return { eq_st: 0, eq_lt: 0, slab_st: 0, oth_lt: 0 }; }

  function settle(r) {
    const st = { eq_st: [r.eq_st, TAX.stEq], slab_st: [r.slab_st, TAX.slab] };
    let stLoss = -Object.values(st).reduce((s, [g]) => s + Math.min(0, g), 0);
    const stPos = { eq_st: Math.max(0, r.eq_st), slab_st: Math.max(0, r.slab_st) };
    for (const k of Object.keys(stPos).sort((a, b) => st[b][1] - st[a][1])) {          // higher rate first
      const use = Math.min(stPos[k], stLoss); stPos[k] -= use; stLoss -= use;
    }
    let ltLoss = -(Math.min(0, r.eq_lt) + Math.min(0, r.oth_lt));
    const ltPos = { eq_lt: Math.max(0, r.eq_lt), oth_lt: Math.max(0, r.oth_lt) };
    for (const k of ["oth_lt", "eq_lt"]) { const use = Math.min(ltPos[k], ltLoss); ltPos[k] -= use; ltLoss -= use; }
    for (const k of ["oth_lt", "eq_lt"]) { const use = Math.min(ltPos[k], stLoss); ltPos[k] -= use; stLoss -= use; }
    return stPos.eq_st * TAX.stEq + stPos.slab_st * TAX.slab + Math.max(0, ltPos.eq_lt - TAX.exemption) * TAX.lt + ltPos.oth_lt * TAX.lt;
  }

  /** dates: array of Date (month-ends); px: array of rows, each an array of prices in asset order;
   *  weights: fractions summing to 1; classes: "eq" | "gold" | "intl" per asset;
   *  opts: { initial, band (fraction or null), calendar ("annual" or null) } */
  function simulate(dates, px, weights, classes, opts) {
    const n = weights.length, T = dates.length, initial = opts.initial ?? 1e6;
    const band = opts.band ?? null, calendar = opts.calendar ?? null;
    const lots = Array.from({ length: n }, () => []);          // [buyDate, units, cost]
    let realised = emptyGains();
    const lifetime = emptyGains();
    const book = r => { for (const k in r) lifetime[k] += r[k]; return settle(r); };
    const flows = [], values = [], navs = [], taxByFy = {}, topups = [];
    let invested = 0, trades = 0, nav = 1, unitsTotal = 0;
    const units = i => lots[i].reduce((s, l) => s + l[1], 0);
    const buy = (i, d, amount, price) => { if (amount > 1e-9) lots[i].push([d, amount / price, price]); };
    const sell = (i, d, amount, price) => {
      let need = amount / price; const cls = classes[i];
      while (need > 1e-12 && lots[i].length) {
        const lot = lots[i][0], take = Math.min(need, lot[1]), gain = take * (price - lot[2]);
        const long = days(lot[0], d) > HOLD_DAYS[cls];
        if (cls === "eq") realised[long ? "eq_lt" : "eq_st"] += gain; else realised[long ? "oth_lt" : "slab_st"] += gain;
        lot[1] -= take; need -= take;
        if (lot[1] <= 1e-12) lots[i].shift();
      }
    };
    for (let t = 0; t < T; t++) {
      const d = dates[t], p = px[t];
      let held = p.map((pi, i) => units(i) * pi);
      const total = held.reduce((a, b) => a + b, 0);
      if (unitsTotal > 0) nav = total / unitsTotal;
      const last = t === T - 1;
      const amount = last ? 0 : (t === 0 ? initial : 0);
      if (amount > 0) {
        const alloc = weights.map(w => w * amount);
        alloc.forEach((a, i) => buy(i, d, a, p[i]));
        flows.push([d, -amount]); invested += amount; unitsTotal += amount / nav;
        held = held.map((h, i) => h + alloc[i]);
      }
      const sum = held.reduce((a, b) => a + b, 0);
      if (t > 0 && t < T - 1 && sum > 0) {
        const w = held.map(h => h / sum);
        const dec = d.getUTCMonth() === 11;
        const trigger = (calendar === "annual" && dec) ||
          (band !== null && dec && Math.max(...w.map((x, i) => Math.abs(x - weights[i]))) > band + 1e-12);
        if (trigger) {
          if (opts.topup != null) {                     // new money to the underweight assets first (no selling)
            const tot = held.reduce((a, b) => a + b, 0);
            let needTotal = 0; for (let i = 0; i < n; i++) if (weights[i] > 0) needTotal = Math.max(needTotal, held[i] / weights[i]);
            const need = Math.max(0, needTotal - tot), cap = opts.topup * tot;
            let cash, alloc;
            if (need <= cap + 1e-9) { cash = need; alloc = weights.map((x, i) => x * needTotal - held[i]); }
            else {
              cash = cap; const gap = held.map((h, i) => Math.max(0, weights[i] * (tot + cash) - h)), gs = gap.reduce((a, b) => a + b, 0);
              alloc = gs >= cash ? gap.map(g => g / gs * cash) : gap.map((g, i) => g + weights[i] * (cash - gs));
            }
            if (cash > 1e-9) {
              for (let i = 0; i < n; i++) buy(i, d, alloc[i], p[i]);
              flows.push([d, -cash]); invested += cash; unitsTotal += cash / nav; topups.push([d, cash, tot]);
              held = held.map((h, i) => h + alloc[i]);
            }
          }
          const sum2 = held.reduce((a, b) => a + b, 0);
          const want = weights.map(x => x * sum2);
          for (let i = 0; i < n; i++) if (held[i] > want[i]) sell(i, d, held[i] - want[i], p[i]);
          for (let i = 0; i < n; i++) if (held[i] < want[i]) buy(i, d, want[i] - held[i], p[i]);
          held = want; trades++;
        }
      }
      if (d.getUTCMonth() === 2 && t < T - 1) {
        const tax = book(realised); realised = emptyGains();
        if (tax > 0) { taxByFy[fyOf(d)] = (taxByFy[fyOf(d)] || 0) + tax; flows.push([d, -tax]); }
      }
      const hs = held.reduce((a, b) => a + b, 0);
      values.push(hs);
      navs.push(unitsTotal === 0 ? nav : hs / unitsTotal);
    }
    const d = dates[T - 1], p = px[T - 1], finalValue = values[T - 1];
    for (let i = 0; i < n; i++) { const u = units(i); if (u > 0) sell(i, d, u * p[i], p[i]); }
    const finalTax = book(realised);
    if (finalTax > 0) taxByFy[fyOf(d)] = (taxByFy[fyOf(d)] || 0) + finalTax;
    flows.push([d, finalValue - finalTax]);
    const totalTax = Object.values(taxByFy).reduce((a, b) => a + b, 0);
    return { values, navs, flows, invested, trades, finalValue, finalTax, totalTax, finalAfterTax: finalValue - finalTax, xirr: xirr(flows), gains: lifetime, topups, newMoney: invested - initial };
  }

  function xirr(flows) {
    const t0 = flows[0][0], t = flows.map(([d]) => days(t0, d) / 365.25), a = flows.map(([, x]) => x);
    const npv = r => a.reduce((s, x, i) => s + x / Math.pow(1 + r, t[i]), 0);
    let lo = -0.99, hi = 10;
    if (npv(lo) * npv(hi) > 0) return NaN;
    for (let k = 0; k < 200; k++) { const mid = (lo + hi) / 2; if (npv(lo) * npv(mid) <= 0) hi = mid; else lo = mid; }
    return (lo + hi) / 2;
  }

  // ------------------------------------------------------------------ metrics on a value series
  function rets(v) { const r = []; for (let i = 1; i < v.length; i++) r.push(v[i] / v[i - 1] - 1); return r; }
  function std(x) { const m = x.reduce((a, b) => a + b, 0) / x.length; return Math.sqrt(x.reduce((s, y) => s + (y - m) ** 2, 0) / (x.length - 1)); }
  function drawdowns(v) { let peak = -Infinity; return v.map(x => { peak = Math.max(peak, x); return x / peak - 1; }); }
  function longestUnderwater(v) {                           // months from a peak until it is regained (or the end)
    let peak = v[0], start = 0, best = 0;
    for (let i = 1; i < v.length; i++) {
      if (v[i] >= peak) { best = Math.max(best, i - start); peak = v[i]; start = i; }
    }
    return Math.max(best, v.length - 1 - start);
  }
  function stats(v, ret) {
    const r = rets(v), dd = drawdowns(v);
    const vol = std(r) * Math.sqrt(12), maxDd = Math.min(...dd);
    let worst12 = Infinity; for (let i = 12; i < v.length; i++) worst12 = Math.min(worst12, v[i] / v[i - 12] - 1);
    const ulcer = Math.sqrt(dd.reduce((s, x) => s + (100 * x) ** 2, 0) / dd.length);
    return { ret, vol, maxDd, worst12: isFinite(worst12) ? worst12 : NaN, ulcer, underwater: longestUnderwater(v),
             negMonths: r.filter(x => x < 0).length / r.length, perVol: ret / vol, perDd: ret / Math.abs(maxDd), dd };
  }
  function downsideCapture(v, bench) {                      // mix return in the benchmark's falling months, as a share
    const a = rets(v), b = rets(bench); let sa = 0, sb = 0;
    b.forEach((x, i) => { if (x < 0) { sa += a[i]; sb += x; } });
    return sa / sb;
  }
  function correlation(x, y) {
    const mx = x.reduce((a, b) => a + b, 0) / x.length, my = y.reduce((a, b) => a + b, 0) / y.length;
    let sxy = 0, sxx = 0, syy = 0;
    x.forEach((xi, i) => { sxy += (xi - mx) * (y[i] - my); sxx += (xi - mx) ** 2; syy += (y[i] - my) ** 2; });
    return sxy / Math.sqrt(sxx * syy);
  }
  return { simulate, xirr, rets, std, stats, drawdowns, downsideCapture, correlation, TAX };
})();
if (typeof module !== "undefined") module.exports = MixEngine;

/* Mix Lab engine: a line-by-line port of portfolio_sim/flows.py (simulate_flows): lump sum, SIP (optionally for a
 * limited number of months), rebalancing and Indian tax, plus the metrics the scorecard needs. Also used by the
 * portfolio builder (reports/global). Runs in the browser (inlined into the report) and in Node (parity check against Python).
 *
 * Monthly rows (month-end). Lump sum on the first row at target weights. Rebalancing: on December rows, if any
 * asset is more than `band` from target (or always, with calendar "annual"), sell/buy back to target. Tax: FIFO lots,
 * current Indian rules (equity 20% short / 12.5% long above a ₹1.25 lakh yearly exemption; gold and international
 * at the slab rate short-term, 12.5% long-term), settled each March and paid from the investor's pocket; the last
 * row sells everything. Options add the 4% cess and loss carry-forward. Returns are XIRR on every cash flow (investment, yearly tax bills, final after-tax value).
 */
const MixEngine = (() => {
  const HOLD_DAYS = { eq: 365, gold: 365, intl: 730, debt: 1e9 };   // debt funds: slab rate at any holding period
  const TAX = { stEq: 0.20, lt: 0.125, slab: 0.30, exemption: 125000 };
  const DAY = 86400000;
  const days = (a, b) => Math.round((b - a) / DAY);
  const fyOf = d => (d.getUTCMonth() >= 3 ? d.getUTCFullYear() + 1 : d.getUTCFullYear());

  function emptyGains() { return { eq_st: 0, eq_lt: 0, slab_st: 0, oth_lt: 0 }; }

  // tax for one financial year's realised gains r; R = rates; carry = brought-forward losses (or null)
  function settle(r, R, carry, fy) {
    const st = { eq_st: [r.eq_st, R.stEq], slab_st: [r.slab_st, R.slab] };
    let stLoss = -Object.values(st).reduce((s, [g]) => s + Math.min(0, g), 0);
    const stPos = { eq_st: Math.max(0, r.eq_st), slab_st: Math.max(0, r.slab_st) };
    const stOrder = Object.keys(stPos).sort((a, b) => st[b][1] - st[a][1]);              // higher rate first
    for (const k of stOrder) { const use = Math.min(stPos[k], stLoss); stPos[k] -= use; stLoss -= use; }
    let ltLoss = -(Math.min(0, r.eq_lt) + Math.min(0, r.oth_lt));
    const ltPos = { eq_lt: Math.max(0, r.eq_lt), oth_lt: Math.max(0, r.oth_lt) };
    for (const k of ["oth_lt", "eq_lt"]) { const use = Math.min(ltPos[k], ltLoss); ltPos[k] -= use; ltLoss -= use; }
    for (const k of ["oth_lt", "eq_lt"]) { const use = Math.min(ltPos[k], stLoss); ltPos[k] -= use; stLoss -= use; }
    if (carry) {                                                   // losses brought forward, oldest first, 8 years
      const keep = carry.filter(c => fy - c[0] <= 8); carry.length = 0; carry.push(...keep);
      for (const c of carry) {
        for (const k of ["oth_lt", "eq_lt"]) { const use = Math.min(ltPos[k], c[2]); ltPos[k] -= use; c[2] -= use; }
        for (const k of stOrder) { const use = Math.min(stPos[k], c[1]); stPos[k] -= use; c[1] -= use; }
        for (const k of ["oth_lt", "eq_lt"]) { const use = Math.min(ltPos[k], c[1]); ltPos[k] -= use; c[1] -= use; }
      }
      const left = carry.filter(c => c[1] > 1e-9 || c[2] > 1e-9); carry.length = 0; carry.push(...left);
      if (stLoss > 1e-9 || ltLoss > 1e-9) carry.push([fy, stLoss, ltLoss]);
    }
    return (stPos.eq_st * R.stEq + stPos.slab_st * R.slab + Math.max(0, ltPos.eq_lt - R.exemption) * R.lt + ltPos.oth_lt * R.lt) * (1 + R.cess);
  }

  function isCheck(d, check) {
    const m = d.getUTCMonth() + 1;
    return check === "monthly" ? true : check === "quarterly" ? m % 3 === 0 : m === 12;
  }

  function allocate(held, target, amount, mode) {
    if (mode !== "underweight" || amount <= 0) return target.map(w => w * amount);
    const total = held.reduce((a, b) => a + b, 0) + amount;
    const gap = target.map((w, i) => Math.max(0, w * total - held[i])), g = gap.reduce((a, b) => a + b, 0);
    if (g >= amount) return gap.map(x => x / g * amount);
    return gap.map((x, i) => x + target[i] * (amount - g));
  }

  /** dates: array of Date (month-ends); px: array of rows, each an array of prices in asset order;
   *  weights: fractions summing to 1; classes: "eq" | "gold" | "intl" | "debt" per asset;
   *  opts (as portfolio_sim/flows.py FlowConfig): { initial, sip, sipMonths, contrib ("prorata" | "underweight"),
   *  band (fraction or null), check ("yearly" | "quarterly" | "monthly"), calendar ("annual" or null),
   *  slab, stEq, lt, exemption, cess, carryForward }
   *  Also returns (browser only, not in flows.py): weights after each row and the rebalancing events. */
  function simulate(dates, px, weights, classes, opts) {
    const n = weights.length, T = dates.length, initial = opts.initial ?? 1e6;
    const sip = opts.sip ?? 0, sipMonths = opts.sipMonths ?? Infinity, contrib = opts.contrib ?? "prorata";
    const band = opts.band ?? null, calendar = opts.calendar ?? null, check = opts.check ?? "yearly";
    const R = { stEq: opts.stEq ?? TAX.stEq, lt: opts.lt ?? TAX.lt, slab: opts.slab ?? TAX.slab,
                exemption: opts.exemption ?? TAX.exemption, cess: opts.cess ?? 0 };
    const carry = opts.carryForward ? [] : null;
    const lots = Array.from({ length: n }, () => []);          // [buyDate, units, cost]
    let realised = emptyGains();
    const lifetime = emptyGains();
    const book = (r, fy) => { for (const k in r) lifetime[k] += r[k]; return settle(r, R, carry, fy); };
    const flows = [], values = [], navs = [], wts = [], events = [], taxByFy = {};
    let invested = 0, trades = 0, nav = 1, unitsTotal = 0;
    const U = new Array(n).fill(0);                            // units held per asset (sum of its lots)
    const units = i => U[i];
    const buy = (i, d, amount, price) => { if (amount > 1e-9) { lots[i].push([d, amount / price, price]); U[i] += amount / price; } };
    const sell = (i, d, amount, price) => {     // FIFO
      let need = amount / price; const cls = classes[i];
      while (need > 1e-12 && lots[i].length) {
        const lot = lots[i][0], take = Math.min(need, lot[1]), gain = take * (price - lot[2]);
        const long = days(lot[0], d) > HOLD_DAYS[cls];
        if (cls === "eq") realised[long ? "eq_lt" : "eq_st"] += gain; else realised[long ? "oth_lt" : "slab_st"] += gain;
        lot[1] -= take; need -= take; U[i] -= take;
        if (lot[1] <= 1e-12) lots[i].shift();
        if (!lots[i].length) U[i] = 0;
      }
    };
    for (let t = 0; t < T; t++) {
      const d = dates[t], p = px[t];
      let held = p.map((pi, i) => units(i) * pi);
      const total = held.reduce((a, b) => a + b, 0);
      if (unitsTotal > 0) nav = total / unitsTotal;
      const last = t === T - 1;
      const amount = last ? 0 : (t < sipMonths ? sip : 0) + (t === 0 ? initial : 0);
      if (amount > 0) {
        const alloc = allocate(held, weights, amount, contrib);
        alloc.forEach((a, i) => buy(i, d, a, p[i]));
        flows.push([d, -amount]); invested += amount; unitsTotal += amount / nav;
        held = held.map((h, i) => h + alloc[i]);
      }
      const sum = held.reduce((a, b) => a + b, 0);
      if (t > 0 && t < T - 1 && sum > 0) {
        const w = held.map(h => h / sum);
        let dev = 0, worst = 0;
        w.forEach((x, i) => { const e = Math.abs(x - weights[i]); if (e > dev) { dev = e; worst = i; } });
        const cal = calendar === "annual" && d.getUTCMonth() === 11;
        const drift = band !== null && isCheck(d, check) && dev > band + 1e-12;
        if (cal || drift) {
          const want = weights.map(x => x * sum);
          const before = { ...realised };
          for (let i = 0; i < n; i++) if (held[i] > want[i]) sell(i, d, held[i] - want[i], p[i]);
          for (let i = 0; i < n; i++) if (held[i] < want[i]) buy(i, d, want[i] - held[i], p[i]);
          const gain = Object.keys(realised).reduce((s, k) => s + realised[k] - before[k], 0);
          events.push({ t, value: sum, w, trades: want.map((x, i) => x - held[i]), gain, worst: drift ? worst : -1 });
          held = want; trades++;
        }
      }
      if (d.getUTCMonth() === 2 && t < T - 1) {
        const tax = book(realised, fyOf(d)); realised = emptyGains();
        if (tax > 0) { taxByFy[fyOf(d)] = (taxByFy[fyOf(d)] || 0) + tax; flows.push([d, -tax]); }
      }
      const hs = held.reduce((a, b) => a + b, 0);
      values.push(hs);
      wts.push(hs > 0 ? held.map(h => h / hs) : weights.slice());
      navs.push(unitsTotal <= 1e-12 ? nav : hs / unitsTotal);
    }
    const d = dates[T - 1], p = px[T - 1], finalValue = values[T - 1];
    for (let i = 0; i < n; i++) { const u = units(i); if (u > 0) sell(i, d, u * p[i], p[i]); }
    const finalTax = book(realised, fyOf(d));
    if (finalTax > 0) taxByFy[fyOf(d)] = (taxByFy[fyOf(d)] || 0) + finalTax;
    flows.push([d, finalValue - finalTax]);
    const totalTax = Object.values(taxByFy).reduce((a, b) => a + b, 0);
    return { values, navs, weights: wts, events, flows, invested, trades, taxByFy, finalValue, finalTax, totalTax,
             finalAfterTax: finalValue - finalTax, xirr: xirr(flows), gains: lifetime };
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

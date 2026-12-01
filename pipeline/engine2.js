// NJ tax-appeal engine v2 (tax year 2026, valuation date 10/1/2025).
// Comp rules: 4 layers agreed with the user. Works in browser (window.PTA) and Node (module.exports).
(function (root) {
  const VAL = '2025-10-01';
  const WIN = { from: '2024-10-01', to: '2026-03-31', fromWide: '2023-10-01' };   // 12 months before / 6 after; relax to 24 before
  const STRICT = { sqft: 0.25, yb: 15, lot: 0.50, cls: 1, stories: true };
  const RELAX = { sqft: 0.40, yb: 30, lot: 1.00, cls: 2, stories: false };
  const GROSS_MAX = 0.25, NET_MAX = 0.15;
  const REVAL_MARGIN = 0.10;                                          // revaluation towns: materiality margin over 100%

  const months = d => (Date.parse(d + 'T00:00:00Z') - Date.parse(VAL + 'T00:00:00Z')) / 864e5 / 30.44;
  const km = (a, b) => {
    if (a.lat == null || b.lat == null) return null;
    const t = Math.PI / 180, dl = (b.lat - a.lat) * t, dn = (b.lon - a.lon) * t;
    const h = Math.sin(dl / 2) ** 2 + Math.cos(a.lat * t) * Math.cos(b.lat * t) * Math.sin(dn / 2) ** 2;
    return 12742 * Math.asin(Math.sqrt(h));
  };
  const okCls = c => c != null && c >= 12 && c <= 25 ? c : null;      // class 10 / out of R-12..R-23 range = unknown
  const lnLot = a => a > 0 ? Math.log(Math.min(Math.max(a, 0.02), 10)) : null;
  const age = y => y ? Math.min(Math.max(2026 - y, 0), 150) : null;
  const both = (a, b) => a != null && b != null;

  function passes(s, c, T) {
    if (Math.abs(Math.log(c.sqft / s.sqft)) > Math.log(1 + T.sqft)) return false;
    if (both(s.yb, c.yb) && Math.abs(s.yb - c.yb) > T.yb) return false;
    if (both(s.lot, c.lot) && s.lot > 0 && c.lot > 0 && Math.abs(Math.log(c.lot / s.lot)) > Math.log(1 + T.lot)) return false;
    if (both(okCls(s.cls), okCls(c.cls)) && Math.abs(s.cls - c.cls) > T.cls) return false;
    if (T.stories && both(s.stories, c.stories) && s.stories !== c.stories) return false;
    return true;
  }

  function score(s, c) {
    const d = km(s, c);
    const W = root.PTA_W || {d: 5, s: 20};
    return (d == null ? 1 : d * W.d)
      + Math.abs(Math.log(c.sqft / s.sqft)) * W.s                     // living area: 10% ≈ 2 points; distance: 1 km = 5 points
      + (both(s.yb, c.yb) ? Math.abs(s.yb - c.yb) / 10 : 0.5)
      + (both(lnLot(s.lot), lnLot(c.lot)) ? Math.abs(lnLot(c.lot) - lnLot(s.lot)) : 0.5)
      + (both(okCls(s.cls), okCls(c.cls)) ? Math.abs(s.cls - c.cls) : 0.5)
      + Math.abs(months(c.date)) / 12;                               // recency
  }

  // Sequential multiplicative adjustments using the municipal coefficients (b_*)
  function adjust(s, c, b) {
    const lines = []; let p = c.price;
    const add = (key, label, delta, sv, cv) => {
      const ok = delta != null && isFinite(delta) && Math.abs(delta) > 1e-9;
      const amt = ok ? p * (Math.exp(delta) - 1) : 0; if (ok) p += amt;
      lines.push({ key, label, amt, sv, cv });
    };
    add('time', 'Time (to 10/1/2025)', b.months * (0 - months(c.date)), '10/2025', c.date.slice(0, 7));
    add('sqft', 'Living area', b.ln_sqft * Math.log(s.sqft / c.sqft), s.sqft, c.sqft);
    add('lot', 'Lot size', both(lnLot(s.lot), lnLot(c.lot)) ? b.ln_lot * (lnLot(s.lot) - lnLot(c.lot)) : null, s.lot, c.lot);
    add('age', 'Age (year built)', both(age(s.yb), age(c.yb)) ? b.age * (age(s.yb) - age(c.yb)) : null, s.yb, c.yb);
    add('cls', 'Building class', both(okCls(s.cls), okCls(c.cls)) ? b.cls * (s.cls - c.cls) : null, s.cls, c.cls);
    add('stories', 'Stories', both(s.stories, c.stories) ? b.stories * (Math.min(Math.max(s.stories, 1), 3) - Math.min(Math.max(c.stories, 1), 3)) : null, s.stories, c.stories);
    add('gar', 'Garage spaces', both(s.gar, c.gar) ? b.gar * (Math.min(s.gar, 4) - Math.min(c.gar, 4)) : null, s.gar, c.gar);
    const gross = lines.reduce((a, l) => a + Math.abs(l.amt), 0);
    return { lines, adjusted: p, grossPct: gross / c.price, netPct: (p - c.price) / c.price };
  }

  // s: subject {id (block|lot), sqft, lot (acres),yb,cls,stories,gar,lat,lon,net26,...}; comps: array; m: municipal parameters
  function analyze(s, comps, m) {
    if (!(s.sqft > 0)) return { error: 'Living area is required.' };
    const pool = comps.filter(c => c.id !== s.id && c.date <= WIN.to);       // id = block|lot; the subject's own sale is never a comp
    let relaxed = false;
    let cand = pool.filter(c => c.date >= WIN.from && passes(s, c, STRICT));
    if (cand.length < 3) { relaxed = true; cand = pool.filter(c => c.date >= WIN.fromWide && passes(s, c, RELAX)); }
    cand = cand.map(c => ({ c, sc: score(s, c) })).sort((a, b) => a.sc - b.sc);
    const chosen = [], rejected = [];
    for (const x of cand) {
      const a = adjust(s, x.c, m.b);
      const item = Object.assign({ row: x.c, km: km(s, x.c), score: x.sc }, a);
      if (a.grossPct <= GROSS_MAX && Math.abs(a.netPct) <= NET_MAX) chosen.push(item); else rejected.push(item);
      if (chosen.length === 3) break;
    }
    let overLimit = 0;
    while (chosen.length < 3 && rejected.length) {                   // fallback: least-adjusted rejects, flagged
      rejected.sort((a, b) => a.grossPct - b.grossPct); chosen.push(Object.assign(rejected.shift(), { overLimit: true })); overLimit++;
    }
    if (!chosen.length) return { error: 'No comparable sales meet the rules in this municipality.', relaxed };
    const w = chosen.map(c => 1 / (0.05 + c.grossPct)), W = w.reduce((a, b) => a + b, 0);
    const value = chosen.reduce((a, c, i) => a + c.adjusted * w[i], 0) / W;
    const adj = chosen.map(c => c.adjusted), spread = (Math.max(...adj) - Math.min(...adj)) / value;

    // Chapter 123 (TY2026). Ratios above 100% are treated as 100%. Revaluation year: common level is 100% of true value.
    let r = Math.min(m.ch123[0], 100) / 100, lo = m.ch123[1] / 100, hi = m.ch123[2] / 100, basis = 'ch123';
    if (m.ch123[0] > 100) { lo = 0.85; hi = 1.15; }
    if (m.reval26) { r = 1; lo = 1; hi = 1 + REVAL_MARGIN; basis = 'reval'; }   // flag only beyond the model's typical error
    const ratio = s.net26 / value;
    let status, corrected = s.net26;
    if (ratio > hi) { status = 'over'; corrected = value * r; }
    else if (basis === 'reval') status = 'fair';                       // revaluation year: only over-assessment is flagged
    else if (ratio < lo) { status = 'under'; corrected = value * r; }
    else status = ratio > r ? 'high-within' : 'fair';
    // 2026 rate per $100: the house's own 2025 billed rate (captures fire-district tax), rescaled like the town's general rate
    const own = s.tax25 > 0 && s.net25 > 0 ? 100 * s.tax25 / s.net25 : null;
    const rate = own != null ? own * m.g26_est / m.g25 : m.g26_est;
    const ownSale = comps.find(c => c.id === s.id) || null;              // subject's own recent usable sale: cross-check only
    const overpay = status === 'over' ? (s.net26 - corrected) * rate / 100 : 0;
    const conf = chosen.length < 3 || overLimit ? 'low' : (spread <= 0.15 && !relaxed ? 'high' : 'medium');
    chosen.forEach(c => { c.asr = c.row.net26 && c.row.price ? c.row.net26 / c.row.price : null; });
    return { subject: s, comps: chosen, value, spread, relaxed, overLimit, ratio, r, lo, hi, basis, status, corrected,
      overpay, rate, rateBasis: own != null ? 'own' : 'general', ownSale, tax26: s.net26 * rate / 100, equalized: s.net26 / r, conf, nCand: cand.length };
  }

  const api = { analyze, months, km, VAL, WIN, STRICT, RELAX, GROSS_MAX, NET_MAX };
  if (typeof module !== 'undefined') module.exports = api; else root.PTA = api;
})(typeof window !== 'undefined' ? window : globalThis);

// NJ tax-appeal engine v2 (tax year 2026, valuation date 10/1/2025).
// Comp rules: 4 layers agreed with the user. Works in browser (window.PTA) and Node (module.exports).
(function (root) {
  const VAL = '2025-10-01';
  // Comps must close in the pre-tax year, 10/1/2024 - 9/30/2025 (state and county board guidance). The window is never
  // widened: when fewer than 3 sales qualify, only the size/age/lot/class/stories limits are relaxed.
  const WIN = { from: '2024-10-01', to: '2025-09-30', fromWide: '2024-10-01' };
  // Hard limits on living area (80-120% of the subject's), lot (75-125%) and year built (by the subject's age) hold in both
  // rounds; only building class and stories are relaxed when fewer than 3 sales qualify.
  const STRICT = { sqft: 0.20, lot: 0.25, cls: 1, stories: true };
  const RELAX = { sqft: 0.20, lot: 0.25, cls: 2, stories: false };
  const YB_BY_AGE = [[20, 10], [50, 15], [80, 20], [Infinity, 30]];   // subject age under 20 -> ±10 years, 20-49 -> ±15, 50-79 -> ±20, 80+ -> ±30
  const GROSS_MAX = 0.25, NET_MAX = 0.15;
  const MIN_COMPS = 3, MAX_COMPS = 5;                               // appeals take 3 to 5 comparable sales
  const located = c => c.lat != null && c.lon != null;
  const TYPE_NAME = { '1': 'single-family', '2': 'two-family', '3': 'three-family', '4': 'four-family', T: 'townhouse / semi-detached', C: 'condo' };              // a sale with no location is never a comp or candidate
  // No adjustment for small differences: living area under 100 sq ft; lot within ±10% of the subject's (endpoints included).
  const NOADJ = { sqft: 100, lot: 0.10 };
  const HIGH_SIM = 10;                                                // similarity score at or below this = high-similarity comp
  const SAME_ST_KM = 0.8;                                             // same-street comps within this distance rank first
  const REVAL_MARGIN = 0.10;                                          // revaluation towns: materiality margin over 100%
  const NEXT_TYPE = { '2': ['3'], '3': ['2', '4'], '4': ['3'] };      // unit counts one apart, used only as a last step

  const months = d => (Date.parse(d + 'T00:00:00Z') - Date.parse(VAL + 'T00:00:00Z')) / 864e5 / 30.44;
  const km = (a, b) => {
    if (a.lat == null || b.lat == null) return null;
    const t = Math.PI / 180, dl = (b.lat - a.lat) * t, dn = (b.lon - a.lon) * t;
    const h = Math.sin(dl / 2) ** 2 + Math.cos(a.lat * t) * Math.cos(b.lat * t) * Math.sin(dn / 2) ** 2;
    return 12742 * Math.asin(Math.sqrt(h));
  };
  const mi = k => k == null ? null : k / 1.609344;
  // Compass direction from a to b, 8 points (N, NE, ... NW); null without both locations.
  const bearing = (a, b) => {
    if (a.lat == null || b.lat == null) return null;
    const t = Math.PI / 180, dn = (b.lon - a.lon) * t;
    const y = Math.sin(dn) * Math.cos(b.lat * t);
    const x = Math.cos(a.lat * t) * Math.sin(b.lat * t) - Math.sin(a.lat * t) * Math.cos(b.lat * t) * Math.cos(dn);
    return ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'][Math.round(((Math.atan2(y, x) / t + 360) % 360) / 45) % 8];
  };
  const okCls = c => c != null && c >= 12 && c <= 25 ? c : null;      // class 10 / out of R-12..R-23 range = unknown
  // Townhouses use the manual's own classes: semi-detached 27-30, row/town house 33, 35, 37, 39. They filter and rank comps
  // (±1 = same class, ±2 = the next one; semi-detached and row never mix) but carry no price adjustment.
  const clsOf = r => r.type === 'T' ? (r.cls >= 27 && r.cls < 40 ? r.cls : null) : okCls(r.cls);
  const lnLot = a => a > 0 ? Math.log(Math.min(Math.max(a, 0.02), 10)) : null;
  const age = y => y ? Math.min(Math.max(2026 - y, 0), 150) : null;
  const both = (a, b) => a != null && b != null;
  const ybLimit = y => YB_BY_AGE.find(([a]) => age(y) < a)[1];       // year-built limit for a subject built in year y

  // Street name without house number, unit or punctuation; suffixes and directions in one spelling (AVENUE = AVE, NORTH = N).
  const SUF = { AVENUE: 'AVE', AV: 'AVE', STREET: 'ST', ROAD: 'RD', DRIVE: 'DR', PLACE: 'PL', COURT: 'CT', LANE: 'LN', LA: 'LN',
    TERRACE: 'TER', TERR: 'TER', BOULEVARD: 'BLVD', PARKWAY: 'PKWY', PKY: 'PKWY', CIRCLE: 'CIR', TURNPIKE: 'TPKE', HIGHWAY: 'HWY',
    NORTH: 'N', SOUTH: 'S', EAST: 'E', WEST: 'W', NO: 'N', SO: 'S', MOUNT: 'MT', SAINT: 'ST' };
  const street = a => {
    const t = String(a || '').toUpperCase().replace(/[.,]/g, ' ').split(/\s+/).filter(Boolean);
    while (t.length > 1 && /\d/.test(t[0])) t.shift();                // house number: 12, 12A, 28-06, B-8
    while (t.length > 2 && /^(\d+X|#\S*|UNIT|APT)$/.test(t[t.length - 1])) t.pop();   // trailing unit
    return t.map(w => SUF[w] || w).join(' ');
  };

  // Rules a sale breaks under threshold set T (empty list = qualifies).
  function fails(s, c, T) {
    const f = [];
    const out = (a, b, r) => a < b * (1 - r) - 1e-9 || a > b * (1 + r) + 1e-9;
    if (out(c.sqft, s.sqft, T.sqft)) f.push('living area');
    if (both(s.yb, c.yb) && Math.abs(s.yb - c.yb) > ybLimit(s.yb)) f.push('year built');
    if (both(s.lot, c.lot) && s.lot > 0 && c.lot > 0 && out(c.lot, s.lot, T.lot)) f.push('lot');
    if (both(clsOf(s), clsOf(c)) && Math.abs(s.cls - c.cls) > T.cls) f.push('building class');
    if (T.stories && both(s.stories, c.stories) && s.stories !== c.stories) f.push('stories');
    return f;
  }
  const passes = (s, c, T) => fails(s, c, T).length === 0;

  // Score broken into its parts (same weights as score); used to show each feature's points in the grid.
  function parts(s, c) {
    const d = km(s, c), W = root.PTA_W || {d: 5, s: 20};
    return {
      dist: d == null ? 0 : d * W.d,                                    // 0 only when the subject itself has no location
      sqft: Math.abs(Math.log(c.sqft / s.sqft)) * W.s,
      yb: both(s.yb, c.yb) ? Math.abs(s.yb - c.yb) / 10 : 0.5,
      lot: both(lnLot(s.lot), lnLot(c.lot)) ? Math.abs(lnLot(c.lot) - lnLot(s.lot)) : 0.5,
      cls: both(clsOf(s), clsOf(c)) ? Math.abs(s.cls - c.cls) : 0.5,
      time: Math.abs(months(c.date)) / 12 };
  }
  // Similarity score: the sum of the parts above (lower = more similar).
  function score(s, c) {
    const p = parts(s, c);
    return p.dist + p.sqft + p.yb + p.lot + p.cls + p.time;
  }

  // Sequential multiplicative adjustments using the municipal coefficients (b_*)
  // Time trend: b.months per month from 10/1/2025, one straight line per county and property type (fit_time.py; the hinge terms are 0); building class: one level per band (edges b.cls_e).
  function timeF(b, mo) { return b.months * mo + (b.months_k || []).reduce((t, k, j) => t + b['months_h' + (j + 1)] * Math.max(mo - k, 0), 0); }
  function clsV(b, x) { if (!b.cls_e) return b.cls * x; let j = 0; while (j < b.cls_e.length && b.cls_e[j] <= x) j++; return j ? b['cls_s' + j] : 0; }
  function adjust(s, c, b) {
    const lines = []; let p = c.price;
    const add = (key, label, delta, sv, cv) => {
      const ok = delta != null && isFinite(delta) && Math.abs(delta) > 1e-9;
      const amt = ok ? p * (Math.exp(delta) - 1) : 0; if (ok) p += amt;
      lines.push({ key, label, amt, sv, cv });
    };
    add('time', 'Time (to 10/1/2025)', timeF(b, 0) - timeF(b, months(c.date)), '10/2025', c.date.slice(0, 7));
    add('sqft', 'Living area', Math.abs(s.sqft - c.sqft) < NOADJ.sqft ? 0 : b.ln_sqft * Math.log(s.sqft / c.sqft), s.sqft, c.sqft);
    const lotNear = s.lot > 0 && c.lot > 0 && c.lot >= s.lot * (1 - NOADJ.lot) - 1e-9 && c.lot <= s.lot * (1 + NOADJ.lot) + 1e-9;
    add('lot', 'Lot size', both(lnLot(s.lot), lnLot(c.lot)) ? (lotNear ? 0 : b.ln_lot * (lnLot(s.lot) - lnLot(c.lot))) : null, s.lot, c.lot);
    add('age', 'Age (year built)', both(age(s.yb), age(c.yb)) ? b.age * (age(s.yb) - age(c.yb)) : null, s.yb, c.yb);
    add('cls', 'Building class', both(okCls(s.cls), okCls(c.cls)) ? clsV(b, s.cls) - clsV(b, c.cls) : null, s.cls, c.cls);
    add('stories', 'Stories', both(s.stories, c.stories) ? b.stories * (Math.min(Math.max(s.stories, 1), 3) - Math.min(Math.max(c.stories, 1), 3)) : null, s.stories, c.stories);
    add('gar', 'Garage spaces', both(s.gar, c.gar) ? b.gar * (Math.min(s.gar, 4) - Math.min(c.gar, 4)) : null, s.gar, c.gar);
    const gross = lines.reduce((a, l) => a + Math.abs(l.amt), 0);
    return { lines, adjusted: p, grossPct: gross / c.price, netPct: (p - c.price) / c.price };
  }

  // s: subject {id (block|lot), sqft, lot (acres),yb,cls,stories,gar,lat,lon,net26,...}; comps: array; m: municipal parameters
  function analyze(s, comps, m) {
    if (!(s.sqft > 0)) return { error: 'Living area is required.' };
    // Property type: '1' single-family, '2'/'3'/'4' two- to four-family, 'T' townhouse or semi-detached, 'C' condo unit. Comps must be the same type,
    // and each type has its own adjustment rates (m.bt). Condos: units in the same complex (block|lot) rank first.
    const ty = s.type || '1';
    if (ty !== '1' && m.bt && m.bt[ty]) m = Object.assign({}, m, { b: m.bt[ty] });
    const allComps = comps;
    comps = comps.filter(c => (c.type || '1') === ty && located(c));
    const pool = comps.filter(c => c.id !== s.id && c.date <= WIN.to);       // id = block|lot (|qualifier for condos); the subject's own sale is never a comp
    let relaxed = false, nextType = false;
    let cand = pool.filter(c => c.date >= WIN.from && passes(s, c, STRICT));
    if (cand.length < MIN_COMPS) { relaxed = true; cand = pool.filter(c => c.date >= WIN.fromWide && passes(s, c, RELAX)); }
    // Two- to four-family, last step: still fewer than 3 under the relaxed limits -> add sales of the next unit count
    // (2 <-> 3, 3 <-> 2 and 4, 4 <-> 3; never single-family or condo). Adjusted with the subject type's rates, no unit-count
    // adjustment; ranked after every same-type sale and flagged.
    if (cand.length < MIN_COMPS && NEXT_TYPE[ty]) {
      const extra = allComps.filter(c => NEXT_TYPE[ty].includes(c.type || '1') && located(c) && c.id !== s.id && c.date >= WIN.fromWide && c.date <= WIN.to && passes(s, c, RELAX));
      if (extra.length) { nextType = true; cand = cand.concat(extra); }
    }
    // Same type first, then same street within SAME_ST_KM (by score), then everything else by score.
    const cap = root.PTA_SAME_ST_KM !== undefined ? root.PTA_SAME_ST_KM : SAME_ST_KM;
    const st = street(s.addr);
    const sameOf = c => { const d = km(s, c); return ty === 'C' ? c.cx === s.cx : !!st && street(c.addr) === st && d != null && d <= cap; };
    const other = c => (c.type || '1') !== ty;
    cand = cand.map(c => ({ c, sc: score(s, c), same: sameOf(c), xt: other(c) }))
      .sort((a, b) => (a.xt - b.xt) || (b.same - a.same) || (a.sc - b.sc));
    const chosen = [], rejected = [], checked = new Map();
    for (const x of cand) {
      const a = adjust(s, x.c, m.b);
      const item = Object.assign({ row: x.c, km: km(s, x.c), score: x.sc, sameStreet: x.same, otherType: x.xt }, a);
      checked.set(x.c, item);
      if (a.grossPct <= GROSS_MAX && Math.abs(a.netPct) <= NET_MAX) chosen.push(item); else rejected.push(item);
      if (chosen.length === MAX_COMPS) break;
    }
    let overLimit = 0;
    while (chosen.length < MIN_COMPS && rejected.length) {                   // fallback: least-adjusted rejects, flagged
      rejected.sort((a, b) => a.grossPct - b.grossPct); chosen.push(Object.assign(rejected.shift(), { overLimit: true })); overLimit++;
    }
    const noResult = !chosen.length;                                    // still list the candidates, with the reason
    // Candidate list for review: qualifying sales in the order considered, then the rest by score, each with its status.
    const T = relaxed ? RELAX : STRICT, inCand = new Set(cand.map(x => x.c)), used = new Set(chosen.map(c => c.row));
    const nextPool = noResult && NEXT_TYPE[ty] ? allComps.filter(c => NEXT_TYPE[ty].includes(c.type || '1') && located(c) && c.id !== s.id && c.date <= WIN.to) : [];
    const others = pool.concat(nextPool).filter(c => c.date >= WIN.from && !inCand.has(c)).map(c => ({ c, sc: score(s, c), same: false, xt: other(c) }))
      .sort((a, b) => (a.xt - b.xt) || (a.sc - b.sc));
    const candidates = cand.concat(others).map((x, i) => {
      const it = checked.get(x.c), f = inCand.has(x.c) ? [] : fails(s, x.c, T);
      const status = used.has(x.c) ? (it && it.overLimit ? 'used, over limit' : 'used')
        : f.length ? 'fails: ' + f.join(', ')
        : it ? (it.grossPct > GROSS_MAX ? 'skipped: gross adjustment over 25%' : 'skipped: net adjustment over 15%')
        : 'qualifies, not needed';
      const ad = it || adjust(s, x.c, m.b);                                 // every candidate is adjusted, used or not
      return { rank: i + 1, row: x.c, km: km(s, x.c), mi: mi(km(s, x.c)), dir: bearing(s, x.c), subject: s, score: x.sc, parts: parts(s, x.c), fails: f, used: used.has(x.c), overLimit: !!(it && it.overLimit),
        otherType: !!x.xt,
        sameStreet: x.same || sameOf(x.c),
        qualifies: !f.length, status, lines: ad.lines, grossPct: ad.grossPct, netPct: ad.netPct, adjusted: ad.adjusted,
        overGross: ad.grossPct > GROSS_MAX, overNet: Math.abs(ad.netPct) > NET_MAX };
    });
    if (noResult) {
      const nm = TYPE_NAME[ty], n = candidates.filter(c => !c.otherType).length, nx = candidates.length - n;
      const cnt = {}; candidates.forEach(c => c.fails.forEach(f => { cnt[f] = (cnt[f] || 0) + 1; }));
      const why = Object.entries(cnt).sort((a, b) => b[1] - a[1]).map(([f, k]) => `${k} fail ${f}`).join(', ');
      const error = !candidates.length
        ? `No ${nm} sales with a location in this municipality closed between 10/1/2024 and 9/30/2025${NEXT_TYPE[ty] ? ', and none of homes with one more or one fewer unit' : ''}, so there is nothing to compare.`
        : `${n} ${nm} sale${n === 1 ? '' : 's'}${nx ? ` and ${nx} of homes with one more or one fewer unit` : ''} closed in this municipality between 10/1/2024 and 9/30/2025, but none passes the comp limits: ${why} (a sale can fail more than one).`;
      return { error, noResult: true, subject: s, comps: [], candidates, relaxed, nextType: !!nextPool.length, value: null, ratio: null, nQual: 0, nHigh: 0,
        rulesUsed: nextPool.length ? 'relaxed + next unit count' : relaxed ? 'relaxed' : 'strict', rates: m.b };
    }
    // Closer qualifying sales passed over for a farther used comp, each with the deciding reason.
    explainSkips(candidates, chosen.map(c => candidates.find(x => x.row === c.row)));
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
    const nOther = chosen.filter(c => c.otherType).length;
    // Comp counts before final selection; fewer than 3 high-similarity comps caps confidence at medium.
    const nQual = candidates.filter(c => c.qualifies).length, nHigh = candidates.filter(c => c.qualifies && c.score <= HIGH_SIM).length;
    const usedHigh = chosen.filter(c => c.score <= HIGH_SIM).length;
    let conf = chosen.length < MIN_COMPS || overLimit ? 'low' : (spread <= 0.15 && !relaxed && !nOther ? 'high' : 'medium');
    const fewClose = conf !== 'low' && nHigh < MIN_COMPS;
    if (fewClose && conf === 'high') conf = 'medium';
    chosen.forEach(c => { c.asr = c.row.net26 && c.row.price ? c.row.net26 / c.row.price : null; });
    return { rates: m.b, subject: s, comps: chosen, value, spread, relaxed, overLimit, ratio, r, lo, hi, basis, status, corrected,
      overpay, rate, rateBasis: own != null ? 'own' : 'general', ownSale, tax26: s.net26 * rate / 100, equalized: s.net26 / r, conf, nCand: cand.length,
      nQual, nHigh, usedHigh, fewClose, candidates, rulesUsed: nextType ? 'relaxed + next unit count' : relaxed ? 'relaxed' : 'strict', nextType, nOther };
  }

  const FEAT = { sqft: 'living area', yb: 'year built', lot: 'lot size', cls: 'building class', time: 'sale date' };
  const fmt = (k, r) => k === 'sqft' ? Math.round(r.sqft).toLocaleString('en-US') + ' sf' : k === 'lot' ? (r.lot == null ? 'unknown' : (+r.lot).toFixed(2) + ' ac')
    : k === 'time' ? r.date : (r[k] ?? 'unknown');
  function explainSkips(L, U) {
    U.forEach((u, i) => { u.compNo = i + 1; });
    const located = U.filter(u => u.km != null);
    for (const c of L) {
      if (c.used || !c.qualifies || c.km == null) continue;
      const farther = located.filter(u => u.km > c.km);
      if (!farther.length) continue;
      const u = farther.reduce((a, b) => (b.km > a.km ? b : a));         // the farthest used comp it lost to
      const vs = `Comp ${u.compNo} (${mi(u.km).toFixed(2)} mi)`;
      let key, text;
      if (c.overGross || c.overNet) {
        key = 'limit';
        text = `Its adjustments are too large: ${c.overGross ? `gross ${Math.round(c.grossPct * 100)}% (limit 25%)` : ''}${c.overGross && c.overNet ? ', ' : ''}${c.overNet ? `net ${Math.round(c.netPct * 100)}% (limit 15%)` : ''}.`;
      } else if (c.otherType && !u.otherType) {
        key = 'type'; text = `It has a different number of units; ${vs} is the subject's property type, and those sales rank first.`;
      } else if (u.sameStreet && !c.sameStreet) {
        key = 'street'; text = `${vs} is on the subject's ${c.row.type === 'C' ? 'complex' : 'street'} and ranks first.`;
      } else {
        const d = Object.keys(FEAT).map(k => [k, c.parts[k] - u.parts[k]]).sort((a, b) => b[1] - a[1])[0];
        key = d[0];
        const sv = d[0] === 'time' ? null : fmt(d[0], c.subject || {});
        text = `${vs} is a closer match on ${FEAT[d[0]]}: ${fmt(d[0], u.row)} against ${fmt(d[0], c.row)}`
          + (d[0] === 'time' ? ' (more recent sale)' : `, subject ${sv}`) + `. Score ${u.score.toFixed(1)} against ${c.score.toFixed(1)}; lower ranks first.`;
      }
      c.skip = { key, vs: u.compNo, text };
    }
  }

  const api = { analyze, mi, bearing, timeF, months, km, street, fails, parts, VAL, WIN, STRICT, RELAX, GROSS_MAX, NET_MAX, MIN_COMPS, MAX_COMPS, SAME_ST_KM, NEXT_TYPE, YB_BY_AGE, ybLimit, NOADJ, HIGH_SIM };
  if (typeof module !== 'undefined') module.exports = api; else root.PTA = api;
})(typeof window !== 'undefined' ? window : globalThis);

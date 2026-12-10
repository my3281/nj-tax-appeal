// Leave-one-out test of the full comp-grid engine on sales inside the primary window.
const P = require('./engine2.js'), fs = require('fs');
const meta = JSON.parse(fs.readFileSync('../docs/data/meta.json'));
const C = ['block','lot','addr','date','price','sqft','lot_ac','yb','cls','stories','gar','lat','lon','net26','tax25'];
const errs = [], byC = {}, stat = {}, conf = {}; let fail = 0, nOver = 0;
for (const [code, m] of Object.entries(meta.munis)) {
  const d = JSON.parse(fs.readFileSync(`../docs/data/m${code}.json`));
  const comps = d.c.map(r => { const o = {}; C.forEach((k, i) => o[k] = r[i]); o.lot = o.lot_ac; o.lotno = r[1]; return o; });
  // engine expects block/lot identity in .block/.lot and acreage in .lot -> map identity to separate fields
  const cc = comps.map(o => Object.assign({}, o, { lot: o.lot_ac, id: o.block + '|' + o.lotno }));
  for (const s of cc) {
    if (s.date < P.WIN.from || s.date > P.WIN.to) continue;
    const a = P.analyze(Object.assign({}, s), cc, m);
    if (a.error) { fail++; continue; }
    const pred = a.value * Math.exp(P.timeF(m.b, P.months(s.date)) - P.timeF(m.b, 0));
    const e = pred / s.price - 1; errs.push(e); (byC[m.county] = byC[m.county] || []).push(e);
    conf[a.conf] = (conf[a.conf] || 0) + 1; stat[a.status] = (stat[a.status] || 0) + 1;
  }
}
const q = (a, p) => { a = [...a].sort((x, y) => x - y); return a[Math.floor(p * (a.length - 1))]; };
const rep = a => ({ n: a.length, median_abs: +q(a.map(Math.abs), .5).toFixed(3), within10: +(a.filter(x => Math.abs(x) < .1).length / a.length).toFixed(3), median_signed: +q(a, .5).toFixed(3) });
console.log('all', rep(errs), 'no result', fail);
for (const k in byC) console.log(k, rep(byC[k]));
console.log('confidence', conf, 'status among sold homes', stat);

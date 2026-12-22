const P = require('../engine2.js'), fs = require('fs');
const D = process.argv[2];
const meta = JSON.parse(fs.readFileSync(D + '/meta.json'));
const C = ['block','lotno','addr','date','price','sqft','lot','yb','cls','stories','gar','lat','lon','net26','tax25','type','qual','nu'];
const q = (a, p) => { a = [...a].sort((x, y) => x - y); return a[Math.floor(p * (a.length - 1))]; };
const R = {};
for (const [code, m] of Object.entries(meta.munis)) {
  const cc = JSON.parse(fs.readFileSync(`${D}/m${code}.json`)).c.map(r => { const o = {}; C.forEach((k, i) => o[k] = r[i]); o.type = o.type || '1'; o.cx = o.block + '|' + o.lotno; o.id = o.cx + (o.type === 'C' ? '|' + o.qual : ''); return o; });
  for (const s of cc) {
    if (s.date < P.WIN.from || s.date > P.WIN.to) continue;
    const a = P.analyze(Object.assign({}, s), cc, m);
    const k = s.type, kc = k + ' ' + m.county; for (const kk of [k, kc]) R[kk] = R[kk] || { e: [], fail: 0, conf: {} };
    if (a.error) { R[k].fail++; R[kc].fail++; continue; }
    const b = (k !== '1' && m.bt[k]) || m.b;
    const e = a.value * Math.exp(b.months * P.months(s.date)) / s.price - 1;
    R[k].e.push(e); R[kc].e.push(e); R[k].conf[a.conf] = (R[k].conf[a.conf] || 0) + 1;
  }
}
for (const [k, v] of Object.entries(R).sort()) { const a = v.e.map(Math.abs); console.log(k.padEnd(14), 'n', v.e.length, 'noresult', v.fail, 'median', (100 * q(a, .5)).toFixed(2), 'mean', (100 * a.reduce((x, y) => x + y, 0) / a.length).toFixed(2), 'w10', (100 * a.filter(x => x < .1).length / a.length).toFixed(1), JSON.stringify(v.conf)); }

const P = require('../engine2.js'), fs = require('fs');
const D = process.argv[2] || '../../docs/data/';
const meta = JSON.parse(fs.readFileSync(D + 'meta.json'));
const C = ['block','lotno','addr','date','price','sqft','lot','yb','cls','stories','gar','lat','lon','net26','tax25','type','qual','nu'];
const q = (a, p) => { a = [...a].sort((x, y) => x - y); return a[Math.floor(p * (a.length - 1))]; };
const R = {}; let mx = [];
for (const [code, m] of Object.entries(meta.munis)) {
  let t = 0; for (let mo = -12; mo <= 0; mo += .5) t = Math.max(t, Math.abs(P.timeF(m.b, 0) - P.timeF(m.b, mo))); mx.push([t, m.name]);
  const cc = JSON.parse(fs.readFileSync(`${D}/m${code}.json`)).c.map(r => { const o = {}; C.forEach((k, i) => o[k] = r[i]); o.type = o.type || '1'; o.cx = o.block + '|' + o.lotno; o.id = o.cx + (o.type === 'C' ? '|' + o.qual : ''); return o; });
  for (const s of cc) {
    if (s.date < P.WIN.from || s.date > P.WIN.to || s.nu === "nu27") continue;   // test subjects: usable sales only
    const a = P.analyze(Object.assign({}, s), cc, m); const k = s.type; R[k] = R[k] || { e: [], f: 0 };
    if (a.error) { R[k].f++; continue; }
    const b = a.rates; R[k].e.push(a.value * Math.exp(P.timeF(b, P.months(s.date)) - P.timeF(b, 0)) / s.price - 1);
  }
}
for (const [k, v] of Object.entries(R).sort()) { const a = v.e.map(Math.abs); console.log(k, 'n', a.length, 'noresult', v.f, 'median', (100 * q(a, .5)).toFixed(2), 'mean', (100 * a.reduce((x, y) => x + y, 0) / a.length).toFixed(2), 'w10', (100 * a.filter(x => x < .1).length / a.length).toFixed(1)); }
mx.sort((a, b) => b[0] - a[0]); console.log('largest time adj', mx.slice(0, 3).map(x => x[1] + ' ' + (100 * x[0]).toFixed(0) + '%').join(', '));

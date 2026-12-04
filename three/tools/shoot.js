// 헤드리스 브라우저로 three.js 캐릭터를 찍는다.
// 사용: node tools/shoot.js out.png "w=1000&h=1200&preset=comic" '{"yaw":24}'
const { chromium } = require('playwright');
const http = require('http'); const fs = require('fs'); const path = require('path');
const ROOT = path.join(__dirname, '..');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.bin': 'application/octet-stream' };
const server = http.createServer((req, res) => {
  const f = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(res);
});
(async () => {
  const [out, query = '', optsJson = '{}'] = process.argv.slice(2);
  await new Promise(r => server.listen(0, r));
  const port = server.address().port;
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const sp = new URLSearchParams(query);
  const p = await b.newPage({ viewport: { width: +(sp.get('w') || 1000), height: +(sp.get('h') || 1200) } });
  p.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') console.log('[page]', m.text().slice(0, 600)); });
  p.on('pageerror', e => console.log('[pageerror]', String(e).slice(0, 600)));
  await p.goto(`http://localhost:${port}/index.html?${query}`);
  await p.waitForFunction('window.READY === true', null, { timeout: 120000 });
  const shots = JSON.parse(optsJson); const list = Array.isArray(shots) ? shots : [shots];
  for (let i = 0; i < list.length; i++) {
    const t0 = Date.now();
    await p.evaluate(o => window.draw(o), list[i]);
    const data = await p.evaluate(() => document.querySelector('canvas').toDataURL('image/png'));
    fs.writeFileSync(list.length > 1 ? out.replace('.png', `-${i}.png`) : out, Buffer.from(data.split(',')[1], 'base64'));
    console.log('frame', i, Date.now() - t0, 'ms');
  }
  await b.close(); server.close();
})().catch(e => { console.error(e); process.exit(1); });

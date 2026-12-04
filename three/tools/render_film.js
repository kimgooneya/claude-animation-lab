// 영상 렌더러. 헤드리스 브라우저에서 film.html의 프레임을 하나씩 그려 받아 온다.
//   정지 화면: node tools/render_film.js still <폴더> 0,30,90
//   영상:      node tools/render_film.js video <out.mp4> [동시 작업 수=3] [시작 끝]
const { chromium } = require('playwright');
const { spawn, spawnSync } = require('child_process');
const http = require('http'); const fs = require('fs'); const path = require('path');
const ROOT = path.join(__dirname, '..', '..');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.ttf': 'font/ttf' };

function serve() {
  const server = http.createServer((req, res) => {
    const f = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
    if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(res);
  });
  return new Promise(r => server.listen(0, () => r(server)));
}

async function openPage(port) {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  p.on('console', m => { if (m.type() === 'error') console.log('[page]', m.text().slice(0, 400)); });
  p.on('pageerror', e => console.log('[pageerror]', String(e).slice(0, 600)));
  await p.goto(`http://localhost:${port}/three/film.html`);
  await p.waitForFunction('window.READY === true', null, { timeout: 180000 });
  return { b, p };
}

const grab = (p, f, type, q) => p.evaluate(([f, type, q]) => { window.renderFrame(f); return document.querySelector('canvas').toDataURL(type, q).split(',')[1]; }, [f, type, q]);

async function renderRange(port, from, to, out, id) {
  const { b, p } = await openPage(port);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', '30', '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', '-r', '30', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const t0 = Date.now();
  for (let f = from; f < to; f++) {
    const buf = Buffer.from(await grab(p, f, 'image/jpeg', 0.96), 'base64');
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if ((f - from) % 60 === 59) console.log(`[${id}] ${f + 1 - from}/${to - from} frames, ${((Date.now() - t0) / (f + 1 - from)).toFixed(0)} ms/frame`);
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  await b.close();
}

(async () => {
  const [mode, out, a, b_, c] = process.argv.slice(2);
  const server = await serve(); const port = server.address().port;
  if (mode === 'still') {
    fs.mkdirSync(out, { recursive: true });
    const { b, p } = await openPage(port);
    for (const f of a.split(',').map(Number)) {
      const t0 = Date.now();
      fs.writeFileSync(path.join(out, `f${String(f).padStart(4, '0')}.png`), Buffer.from(await grab(p, f, 'image/png'), 'base64'));
      console.log('frame', f, Date.now() - t0, 'ms');
    }
    await b.close();
  } else {
    const workers = +(a || 3), from = +(b_ || 0), to = +(c || 1800);
    const n = to - from, parts = [];
    const dir = path.dirname(path.resolve(out)); fs.mkdirSync(dir, { recursive: true });
    await Promise.all(Array.from({ length: workers }, (_, i) => {
      const s = from + Math.floor(n * i / workers), e = from + Math.floor(n * (i + 1) / workers);
      const part = path.join(dir, `.part${i}.mp4`); parts.push(part);
      return renderRange(port, s, e, part, i);
    }));
    const list = path.join(dir, '.parts.txt');
    fs.writeFileSync(list, parts.map(p => `file '${p}'`).join('\n'));
    spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', '-movflags', '+faststart', out], { stdio: 'inherit' });
    for (const p of [...parts, list]) fs.unlinkSync(p);
    console.log('saved', out);
  }
  server.close();
})().catch(e => { console.error(e); process.exit(1); });

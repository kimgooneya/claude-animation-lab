// svg/ 폴더의 SVG를 필터까지 적용해 투명 PNG로 굽는다 (png/ 폴더, 1500x1800).
const { chromium } = require('playwright');
const fs = require('fs'); const path = require('path');
(async () => {
  const src = path.join(__dirname, 'svg'), out = path.join(__dirname, 'png');
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1000, height: 1200 }, deviceScaleFactor: 1.5 });
  for (const f of fs.readdirSync(src).filter(f => f.endsWith('.svg'))) {
    await p.setContent(`<body style="margin:0;background:transparent">${fs.readFileSync(path.join(src, f), 'utf8')}</body>`);
    await p.screenshot({ path: path.join(out, f.replace('.svg', '.png')), omitBackground: true });
  }
  await b.close(); console.log('sprites ready');
})();

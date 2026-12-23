// Renderizador: lê lote JSON [{html,out,w,h}] e gera PNG; mede estouro de texto.
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const b = await chromium.launch();
  const res = [];
  for (const j of jobs) {
    const p = await b.newPage({ viewport: { width: j.w, height: j.h }, deviceScaleFactor: 1 });
    await p.goto('file://' + j.html);
    await p.evaluate(() => document.fonts.ready);
    const m = await p.evaluate(() => {
      const bad = [];
      document.querySelectorAll('[data-fit]').forEach(e => {
        if (e.scrollHeight > e.clientHeight + 4 || e.scrollWidth > e.clientWidth + 4) bad.push(e.getAttribute('data-fit'));
      });
      const fonts = [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family + ' ' + f.weight);
      return { overflow: bad, fonts, text: document.body.innerText };
    });
    await p.screenshot({ path: j.out });
    res.push({ out: j.out, ...m });
    await p.close();
  }
  await b.close();
  fs.writeFileSync(process.argv[3], JSON.stringify(res));
})();

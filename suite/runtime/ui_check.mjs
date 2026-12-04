// Kiểm giao diện bằng Playwright: chụp ảnh nhiều kích thước màn hình và đo lỗi bố cục.
// Tùy chọn. Cần Node 18+ và gói `playwright` đã được người dùng cài và duyệt; script không tự cài.
//
//   node ui_check.mjs --url http://localhost:5173/ --out docs/aadd/stories/S-004/ui [--path /cart --path /checkout]
//
// Ghi <out>/ui-check.json (đọc bởi gate.py) và ảnh PNG. Mỗi trang × kích thước có status 'ok' hoặc 'error' kèm lý do;
// đo hoặc chụp ảnh thất bại là 'error', không bao giờ thành kết quả rỗng. Thoát 1 khi FAIL, 2 khi không chạy được.
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const args = process.argv.slice(2);
const opt = (name) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : undefined; };
const all = (name) => args.flatMap((a, i) => (a === name ? [args[i + 1]] : []));
const url = opt('--url');
const out = opt('--out') || 'ui-check';
const paths = all('--path');
const VIEWPORTS = [
  { name: 'phone-320', width: 320, height: 640, touch: true },
  { name: 'phone-390', width: 390, height: 844, touch: true },
  { name: 'tablet-768', width: 768, height: 1024, touch: true },
  { name: 'laptop-1280', width: 1280, height: 800, touch: false },
  { name: 'desktop-1920', width: 1920, height: 1080, touch: false },
];

function finish(result, code) {
  mkdirSync(out, { recursive: true });
  writeFileSync(join(out, 'ui-check.json'), JSON.stringify(result, null, 2));
  console.log(JSON.stringify({ status: result.status, broken: result.broken, weak: result.weak, reason: result.reason }));
  process.exit(code);
}

if (!url) finish({ status: 'NOT_RUN', reason: 'thiếu --url', broken: null, weak: null }, 2);
let chromium;
try {
  ({ chromium } = await import('playwright'));
} catch {
  finish({ status: 'NOT_RUN', reason: 'chưa cài playwright (npm i -D playwright, sau khi người dùng duyệt)', broken: null, weak: null }, 2);
}

const pages = paths.length ? paths.map((p) => new URL(p, url).href) : [url];
const browser = await chromium.launch({ args: ['--mute-audio'] });
const details = [];
let broken = 0;
let weak = 0;
try {
  for (const vp of VIEWPORTS) {
    const ctx = await browser.newContext({ viewport: { width: vp.width, height: vp.height }, hasTouch: vp.touch, isMobile: vp.touch });
    for (const target of pages) {
      const page = await ctx.newPage();
      const errors = [];
      page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)); });
      page.on('pageerror', (e) => errors.push(String(e).slice(0, 200)));
      const problems = [];
      let status = null;
      try {
        const resp = await page.goto(target, { waitUntil: 'networkidle', timeout: 30000 });
        status = resp ? resp.status() : null;
      } catch (e) {
        problems.push('không tải được: ' + String(e).slice(0, 160));
      }
      let m = null;
      try {
        m = await page.evaluate((touch) => {
        const vw = document.documentElement.clientWidth;
        const overflowX = document.documentElement.scrollWidth > vw + 1;
        const offscreen = [];
        const small = [];
        for (const el of document.querySelectorAll('body *')) {
          const r = el.getBoundingClientRect();
          const cs = getComputedStyle(el);
          if (!r.width || !r.height || cs.visibility === 'hidden' || cs.display === 'none') continue;
          if (r.right > vw + 1 && cs.position !== 'fixed') offscreen.push(el.tagName.toLowerCase() + (el.id ? '#' + el.id : ''));
          const clickable = el.matches('a,button,input,select,textarea,[role=button],[onclick]');
          if (clickable && touch && (r.width < 44 || r.height < 44)) small.push(el.tagName.toLowerCase() + ':' + Math.round(r.width) + 'x' + Math.round(r.height));
        }
        const images = [...document.images].filter((i) => i.complete && i.naturalWidth === 0).map((i) => i.src.slice(0, 120));
        const clipped = [...document.querySelectorAll('body *')].filter((el) => {
          const cs = getComputedStyle(el);
          return (cs.overflow === 'hidden' || cs.textOverflow === 'ellipsis') && el.scrollWidth > el.clientWidth + 2 && el.textContent.trim().length > 0;
        }).length;
        return { overflowX, offscreen: offscreen.slice(0, 20), small: small.slice(0, 20), images, clipped, elements: document.querySelectorAll('body *').length };
      }, vp.touch);
      } catch (e) {
        problems.push('không đo được bố cục: ' + String(e).slice(0, 160));
      }
      const safe = target.replace(/[^a-z0-9]+/gi, '_').slice(-60);
      const shot = join(out, `${vp.name}${safe}.png`);
      mkdirSync(out, { recursive: true });
      let screenshot = shot;
      try {
        await page.screenshot({ path: shot, fullPage: true });
      } catch (e) {
        screenshot = null;
        problems.push('không chụp được ảnh: ' + String(e).slice(0, 160));
      }
      if (m && m.elements === 0) problems.push('0 phần tử trên trang');
      if (status === null && !problems.length) problems.push('không có phản hồi HTTP');
      const ok = problems.length === 0;
      const b = ok ? (m.overflowX ? 1 : 0) + m.images.length + errors.length + (status >= 400 ? 1 : 0) : 0;
      const w = ok ? m.small.length + (m.clipped ? 1 : 0) : 0;
      broken += b;
      weak += w;
      details.push({ viewport: vp.name, url: target, status: ok ? 'ok' : 'error', reasons: problems, http: status, broken: b, weak: w,
        ...(m || { elements: 0 }), consoleErrors: errors, screenshot });
      await page.close();
    }
    await ctx.close();
  }
} finally {
  await browser.close();
}
const elements = details.reduce((s, d) => s + (d.elements || 0), 0);
const errored = details.filter((d) => d.status !== 'ok').length;
const pass = broken === 0 && errored === 0 && elements > 0;
finish({ status: pass ? 'PASS' : 'FAIL', broken, weak, errored, viewports: VIEWPORTS.length, pages: pages.length, elements,
  note: errored ? `${errored} trang/kích thước không đo được` : (elements === 0 ? '0 phần tử được kiểm: kết quả không có ý nghĩa' : ''), details }, pass ? 0 : 1);

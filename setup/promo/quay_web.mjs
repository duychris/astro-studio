// Quay skyradar.vn thật ở cỡ điện thoại, nét gấp 2,5 lần.   node quay_web.mjs <thư mục local-studio> <thư mục ra> <điểm chụp>
import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
const [studio, out, spot] = process.argv.slice(2);
const { chromium } = createRequire(path.join(studio, 'package.json'))('playwright-core');
fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(out, { recursive: true });
const exe = ['C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(fs.existsSync);
const b = await chromium.launch({ executablePath: exe, headless: true });
const c = await b.newContext({ viewport: { width: 430, height: 878 }, deviceScaleFactor: 2.5, isMobile: true, hasTouch: true, locale: 'vi-VN', timezoneId: 'Asia/Ho_Chi_Minh' });
const p = await c.newPage();
await p.goto('https://skyradar.vn/', { waitUntil: 'commit', timeout: 45000 });
await p.waitForFunction(() => window.map?.getStyle?.(), { timeout: 30000 });
await p.waitForTimeout(3000);
const clean = () => p.evaluate(() => {
  const w = document.getElementById('welcome-modal'); if (w) w.style.display = 'none';
  for (const e of document.querySelectorAll('[id*="consent"],[class*="consent"],[class*="cookie"]')) e.style.display = 'none';
});
await clean();
const s = await c.newCDPSession(p); const marks = []; let n = 0;
// screencast chỉ ra cỡ CSS, nên chụp liên tiếp: chậm hơn nhưng nét
let on = true;
const loop = (async () => { while (on) {
  const t = Date.now() / 1000; const f = await s.send('Page.captureScreenshot', { format: 'jpeg', quality: 92, optimizeForSpeed: true }).catch(() => null);
  if (f) { fs.writeFileSync(path.join(out, String(n).padStart(5, '0') + '.jpg'), Buffer.from(f.data, 'base64')); marks.push(t); n++; }
} })();
const step = async (name, f) => { try { await f(); console.log('ok', name); } catch (e) { console.log('HỎNG', name, String(e).split('\n')[0]); } };
await p.waitForTimeout(800);
await step('tìm', async () => {
  if (!await p.locator('#searchInput').isVisible()) await p.locator('#gm-search').click({ timeout: 4000 });
  await p.locator('#searchInput').click({ timeout: 4000 }); await p.locator('#searchInput').pressSequentially(spot, { delay: 70 });
  await p.waitForTimeout(900); await p.locator('#autocompleteList li').first().click({ timeout: 5000 });
});
await p.waitForTimeout(3000); await clean();
await step('7 ngày', async () => { await p.locator('button:has-text("7 Ngày")').first().click({ timeout: 6000 }); });
await p.locator('.sky7-day').first().waitFor({ timeout: 9000 }).catch(() => {});
await p.waitForTimeout(2500);
await p.evaluate(() => document.querySelector('.pin-popup-detail .popup-body, .pin-popup-detail')?.scrollBy({ top: 260, behavior: 'smooth' }));
await p.waitForTimeout(2000);
on = false; await loop;
fs.writeFileSync(path.join(out, 'marks.json'), JSON.stringify(marks)); console.log(n, 'khung', (marks.at(-1) - marks[0]).toFixed(1), 'giây');
await b.close();

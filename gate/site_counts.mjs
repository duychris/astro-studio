// The counter of studio.skyradar.vn, against a copy of the site on this computer (never the real one: it adds to the numbers).
//   cd site; npx wrangler d1 migrations apply astro-studio-counts --local
//   npx wrangler r2 object put astro-studio-releases/thu-setup.exe --local --file <a file>   (and thu.zip, thu.dmg, thu.AppImage, thu-lon.AppImage)
//   The files: 300000 bytes, byte i is i % 251. thu-lon.AppImage: 60 MB of anything, large enough to be stopped half way.
//   npx wrangler dev --port 8799            then: node gate/site_counts.mjs
import { readdirSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
const AT = process.argv[2] ?? 'http://localhost:8799';
if (!/^http:\/\/(localhost|127\.0\.0\.1)(:|$)/.test(AT)) throw new Error('only a copy on this computer');
const WEB = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/143.0 Safari/537.36';
const get = (path, ua = WEB, more = {}, method = 'GET') => fetch(AT + path, { method, headers: { 'User-Agent': ua, ...more } });
const num = (s) => Number(s.replaceAll('.', ''));
async function shown(ua = 'curl/8') {                        // a robot reads without being counted
  const r = await get('/', ua), html = await r.text();
  const m = html.match(/id="dem">([\d.]+) lượt xem trang, ([\d.]+) lượt tải \(Windows\s([\d.]+), macOS\s([\d.]+), Linux\s([\d.]+)\), đếm từ (\d\d\/\d\d\/\d{4})\./);
  return m ? { view: num(m[1]), all: num(m[2]), win: num(m[3]), mac: num(m[4]), linux: num(m[5]), etag: r.headers.get('ETag') } : null;
}
let bad = 0;
const ok = (what, good, seen) => { console.log(good ? 'PASS' : 'FAIL', what, good ? '' : JSON.stringify(seen)); bad += !good; };
async function adds(what, act, want) {
  const a = await shown(); await act(); await new Promise((r) => setTimeout(r, 400));
  let b; for (let i = 0; i < 10 && !(b = await shown()); i++) await new Promise((r) => setTimeout(r, 500));      // the line hides when the database takes over a second
  const got = ['view', 'win', 'mac', 'linux'].map((k) => b[k] - a[k]);
  ok(what, got.join() === [...want, 0].slice(0, 4).join() && b.all === b.win + b.mac + b.linux, { got, want });
}
// Every kind that changed, read from the database of the copy itself: the page shows only some of them.
const DIR = new URL('../site/.wrangler/state/v3/d1/miniflare-D1DatabaseObject/', import.meta.url);
function kinds() {
  for (const f of readdirSync(DIR).filter((f) => f.endsWith('.sqlite') && f !== 'metadata.sqlite')) {
    const db = new DatabaseSync(new URL(f, DIR), { readOnly: true });
    try { return Object.fromEntries(db.prepare('SELECT what, SUM(n) AS n FROM counts GROUP BY what').all().map((r) => [r.what, r.n])); } catch { /* another database */ } finally { db.close(); }
  }
  throw new Error('no local database: apply the migrations first');
}
async function writes(what, act, want) {
  const a = kinds(); await act(); await new Promise((r) => setTimeout(r, 700));
  const b = kinds(), got = Object.fromEntries(Object.keys(b).sort().filter((k) => b[k] !== (a[k] ?? 0)).map((k) => [k, b[k] - (a[k] ?? 0)]));
  ok(what, JSON.stringify(got) === JSON.stringify(Object.fromEntries(Object.entries(want).sort(([x], [y]) => (x < y ? -1 : 1)))), { got, want });
}
const file = (name, ua, more, method) => async () => { const r = await get('/tai/' + name, ua, more, method); await r.arrayBuffer(); return r; };

await (await get('/')).text();
const first = await shown(WEB);
ok('the line is on the page, without an ETag', first && !first.etag, first);
await adds('a visit', async () => (await get('/')).text(), [1, 0, 0]);
await adds('a visit with a link tag', async () => (await get('/?tu=facebook')).text(), [1, 0, 0]);
await adds('a visit that knows the page already', async () => { const r = await get('/', WEB, { 'If-None-Match': '*' }); ok('  gets the page with new numbers', r.status === 200, r.status); await r.text(); }, [1, 0, 0]);
await adds('a visit to the English page and to two guides', async () => {
  const en = await (await get('/en/')).text();
  ok('  the line in English', /id="dem">Page views: [\d,]+\. Downloads: [\d,]+ \(Windows\s[\d,]+, macOS\s[\d,]+, Linux\s[\d,]+\)\. Counted since \d+ \w+ \d{4}\./.test(en), en.match(/<p[^>]*id="dem".*/)?.[0]);
  for (const p of ['/huong-dan/ghep-star-trail/', '/en/star-trail-software/']) ok(`  ${p}`, (await get(p)).status === 200);
}, [3, 0, 0]);
await adds('a guide that is not there, one without its last slash, a robot on a guide', async () => {
  ok('  404', (await get('/en/khong-co/')).status === 404);
  ok('  to the address with a slash', (await fetch(AT + '/en/star-trail-software', { redirect: 'manual', headers: { 'User-Agent': WEB } })).headers.get('Location') === '/en/star-trail-software/');
  await (await get('/en/star-trail-software/', 'Googlebot/2.1')).text();
}, [0, 0, 0]);
await adds('robots, link previews, prefetch, HEAD', async () => {
  for (const ua of ['Googlebot/2.1', 'Mozilla/5.0 (compatible; Google-InspectionTool/1.0;)', 'facebookexternalhit/1.1', 'curl/8']) await (await get('/', ua)).text();
  await (await get('/', WEB, { 'Sec-Purpose': 'prefetch' })).text(); await get('/', WEB, {}, 'HEAD');
}, [0, 0, 0]);
await adds('Windows installer', file('thu-setup.exe'), [0, 1, 0]);
await adds('Windows zip', file('thu.zip'), [0, 1, 0]);
await adds('Mac installer', file('thu.dmg'), [0, 0, 1]);
await adds('Linux app', file('thu.AppImage'), [0, 0, 0, 1]);
await adds('range from the start', file('thu-setup.exe', WEB, { Range: 'bytes=0-' }), [0, 1, 0]);
await adds('later pieces, HEAD, the app updating itself, a robot, no such file', async () => {
  for (const r of ['bytes=5-', 'bytes=0-9', 'bytes=-5']) await file('thu-setup.exe', WEB, { Range: r })();
  await file('thu-setup.exe', WEB, {}, 'HEAD')(); await file('thu-setup.exe', 'AstroStudio')(); await file('thu-setup.exe', 'Googlebot/2.1')();
  ok('  no such file is 404', (await file('khong-co.exe')()).status === 404);
}, [0, 0, 0]);
await adds('30 visits at once', () => Promise.all(Array.from({ length: 30 }, async () => (await get('/')).text())), [30, 0, 0]);
const PHONE = 'Mozilla/5.0 (Linux; Android 16; K) AppleWebKit/537.36 Chrome/143.0 Mobile Safari/537.36', TUX = 'Mozilla/5.0 (X11; Linux x86_64; rv:146.0) Gecko/20100101 Firefox/146.0';
const APPLE = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Version/26.0 Safari/605.1.15', IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 26_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148';
await writes('Linux app taken whole on Linux', file('thu.AppImage', TUX), { linux: 1, 'linux from linux': 1, 'linux done': 1 });
await writes('Linux app tapped on a phone', file('thu.AppImage', PHONE), { linux: 1, 'linux from android': 1, 'linux done': 1 });
await writes('Mac app on a Mac, on an iPhone, on something unknown', async () => { for (const ua of [APPLE, IPHONE, 'Mozilla/5.0 (X11; CrOS x86_64 16000.0.0)']) await file('thu.dmg', ua)(); },
  { mac: 3, 'mac done': 3, 'mac from ios': 1, 'mac from mac': 1, 'mac from other': 1 });
await writes('Windows installer and zip', async () => { await file('thu-setup.exe')(); await file('thu.zip')(); }, { win: 2, 'win from windows': 2, 'win done': 2 });
await writes('the app updating itself', file('thu-setup.exe', 'AstroStudio'), { update: 1, 'update done': 1 });
await writes('a robot, HEAD', async () => { await file('thu.AppImage', 'Googlebot/2.1')(); await file('thu.AppImage', TUX, {}, 'HEAD')(); }, {});
await writes('a piece from the middle to the end finishes a download', file('thu.AppImage', TUX, { Range: 'bytes=1000-' }), { 'linux done': 1 });
await writes('pieces that stop early, the last bytes alone', async () => { for (const r of ['bytes=0-9', 'bytes=1000-2000', 'bytes=-5']) await file('thu.AppImage', TUX, { Range: r })(); }, {});
const stopped = kinds()['linux done'] ?? 0;
await writes('a download stopped half way, then resumed', async () => {
  const stop = new AbortController(), r = await fetch(AT + '/tai/thu-lon.AppImage', { headers: { 'User-Agent': TUX }, signal: stop.signal });
  const got = (await r.body.getReader().read()).value.length; stop.abort();
  await new Promise((ok) => setTimeout(ok, 1500));
  const k = kinds(); ok('  not finished yet', got < 60e6 && (k['linux done'] ?? 0) === stopped, { got, done: k['linux done'], stopped });
  await file('thu-lon.AppImage', TUX, { Range: `bytes=${got}-` })();
}, { linux: 1, 'linux from linux': 1, 'linux done': 1 });
const want = Uint8Array.from({ length: 300000 }, (_, i) => i % 251), whole = new Uint8Array(await (await get('/tai/thu-setup.exe', 'curl/8')).arrayBuffer());
ok('the file arrives whole', whole.length === want.length && whole.every((b, i) => b === want[i]), whole.length);
ok('update.json, style.css, 404 page as before', (await get('/update.json')).status === 200 && (await get('/style.css')).status === 200 && (await get('/khong-co')).status === 404);
console.log(bad ? `${bad} failed` : 'all passed'); process.exit(bad ? 1 : 0);

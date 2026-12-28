// The counter of studio.skyradar.vn, against a copy of the site on this computer (never the real one: it adds to the numbers).
//   cd site; npx wrangler d1 migrations apply astro-studio-counts --local
//   npx wrangler r2 object put astro-studio-releases/thu-setup.exe --local --file <any file>   (and thu.zip, thu.dmg, thu.AppImage)
//   npx wrangler dev --port 8799            then: node gate/site_counts.mjs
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
const want = Uint8Array.from({ length: 300000 }, (_, i) => i % 251), whole = new Uint8Array(await (await get('/tai/thu-setup.exe', 'curl/8')).arrayBuffer());
ok('the file arrives whole', whole.length === want.length && whole.every((b, i) => b === want[i]), whole.length);
ok('update.json, style.css, 404 page as before', (await get('/update.json')).status === 200 && (await get('/style.css')).status === 200 && (await get('/khong-co')).status === 404);
console.log(bad ? `${bad} failed` : 'all passed'); process.exit(bad ? 1 : 0);

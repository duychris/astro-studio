// How many times the page was opened and the installers were fetched, shown to everyone on the page itself.
// Only sums by day are kept: no address, no cookie, nothing about the visitor. Counting must never stop the page or a download.
const ROBOT = /bot|crawl|spider|slurp|preview|externalhit|monitor|headless|lighthouse|curl|wget|python|^$/i;

const person = (req) => !ROBOT.test(req.headers.get('User-Agent') ?? '') && !/prefetch|prerender/i.test(req.headers.get('Sec-Purpose') ?? req.headers.get('Purpose') ?? '');
const today = () => new Date(Date.now() + 7 * 3600e3).toISOString().slice(0, 10);      // Vietnam has one time zone and no summer time
const add = (db, what) => db.prepare('INSERT INTO counts (day, what, n) VALUES (?1, ?2, 1) ON CONFLICT (day, what) DO UPDATE SET n = n + 1').bind(today(), what);

// A download is counted when it starts. Pieces fetched later (a resumed download, a download manager) are the same download.
export function download(req, env, ctx, name) {
  const range = req.headers.get('Range');
  if (range && range !== 'bytes=0-') return;
  const what = req.headers.get('User-Agent') === 'AstroStudio' ? 'update' : !person(req) ? null : name.endsWith('.exe') ? 'win' : name.endsWith('.dmg') ? 'mac' : name.endsWith('.AppImage') ? 'linux' : null;
  if (what) ctx.waitUntil((async () => add(env.DB, what).run())().catch((e) => console.error('count', e)));
}

async function totals(req, env) {
  const sums = env.DB.prepare('SELECT what, SUM(n) AS n, MIN(day) AS day FROM counts GROUP BY what');
  const done = await env.DB.batch(person(req) ? [add(env.DB, 'view'), sums] : [sums]);
  return done.at(-1).results;
}

function words(rows) {
  const n = (what) => rows.find((r) => r.what === what)?.n ?? 0;
  const vi = (x) => x.toLocaleString('vi-VN');
  const from = rows.map((r) => r.day).sort()[0].split('-').reverse().join('/');
  return `${vi(n('view'))} lượt xem trang, ${vi(n('win') + n('mac') + n('linux'))} lượt tải (Windows\u00a0${vi(n('win'))}, macOS\u00a0${vi(n('mac'))}, Linux\u00a0${vi(n('linux'))}), đếm từ ${from}.`;
}

// The page with the numbers written in. Without them (database slow or down) it is the page as it is, the line stays hidden.
export async function home(req, env, ctx) {
  const plain = new Request(req);
  for (const h of ['If-None-Match', 'If-Modified-Since']) plain.headers.delete(h);      // "not changed" would show old numbers
  const counted = req.method === 'GET' ? totals(req, env).catch((e) => console.error('count', e)) : null;
  if (counted) ctx.waitUntil(counted);
  const [page, rows] = await Promise.all([env.ASSETS.fetch(plain), Promise.race([counted, new Promise((ok) => setTimeout(ok, 1000))])]);
  if (page.status !== 200 || !rows?.length) return page;
  const res = new HTMLRewriter().on('#dem', { element(e) { e.removeAttribute('hidden'); e.setInnerContent(words(rows)); } }).transform(page);
  const out = new Response(res.body, res);
  out.headers.delete('ETag');
  return out;
}

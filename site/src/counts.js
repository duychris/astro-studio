// How many times the pages were opened and the installers were fetched, shown to everyone on the two first pages.
// Only sums by day are kept: no address, no cookie, nothing that tells one visitor from another. Counting must never stop the page or a download.
// Kinds: view; win, mac, linux (a download from the page has started) and update (the app fetching its own new version); 'linux done' (its last byte
// was taken); 'linux from android' (what the device that asked runs). The page shows the first four only, the rest is read with wrangler (setup/README.md).
const ROBOT = /bot|google-|googleother|crawl|spider|slurp|preview|externalhit|monitor|headless|lighthouse|curl|wget|python|^$/i;

const person = (req) => !ROBOT.test(req.headers.get('User-Agent') ?? '') && !/prefetch|prerender/i.test(req.headers.get('Sec-Purpose') ?? req.headers.get('Purpose') ?? '');
const today = () => new Date(Date.now() + 7 * 3600e3).toISOString().slice(0, 10);      // Vietnam has one time zone and no summer time
const device = (ua) => /android/i.test(ua) ? 'android' : /iphone|ipad|ipod/i.test(ua) ? 'ios' : /windows/i.test(ua) ? 'windows' : /mac os|macintosh/i.test(ua) ? 'mac' : /linux/i.test(ua) ? 'linux' : 'other';      // an iPad may say it is a Mac
const add = (db, what) => db.prepare('INSERT INTO counts (day, what, n) VALUES (?1, ?2, 1) ON CONFLICT (day, what) DO UPDATE SET n = n + 1').bind(today(), what);

// A download is counted when it starts. Pieces fetched later (a resumed download, a download manager) are the same download: they can only finish it.
// toEnd: settles when this answer is sent, null when the answer stops before the end of the file.
export function download(req, env, ctx, name, toEnd) {
  const ua = req.headers.get('User-Agent') ?? '', range = req.headers.get('Range');
  const what = ua === 'AstroStudio' ? 'update' : !person(req) ? null : /\.(exe|zip)$/.test(name) ? 'win' : name.endsWith('.dmg') ? 'mac' : name.endsWith('.AppImage') ? 'linux' : null;
  if (!what) return;
  const save = async (...kinds) => { try { await env.DB.batch(kinds.map((k) => add(env.DB, k))); } catch (e) { console.error('count', e); } };
  if (!range || range === 'bytes=0-') ctx.waitUntil(save(what, ...(what === 'update' ? [] : [`${what} from ${device(ua)}`])));
  if (toEnd) ctx.waitUntil(toEnd.then(() => save(`${what} done`), () => {}));      // asked for now: after the last byte it is too late to ask. The visitor may stop the download
}

async function totals(req, env) {
  const sums = env.DB.prepare('SELECT what, SUM(n) AS n, MIN(day) AS day FROM counts GROUP BY what');
  const done = await env.DB.batch(person(req) ? [add(env.DB, 'view'), sums] : [sums]);
  return done.at(-1).results;
}

function words(rows, lang) {
  const n = (what) => rows.find((r) => r.what === what)?.n ?? 0;
  const day = rows.map((r) => r.day).sort()[0];
  const s = (x) => x.toLocaleString(lang === 'en' ? 'en-US' : 'vi-VN');
  const both = `(Windows\u00a0${s(n('win'))}, macOS\u00a0${s(n('mac'))}, Linux\u00a0${s(n('linux'))})`;
  if (lang === 'en') return `Page views: ${s(n('view'))}. Downloads: ${s(n('win') + n('mac') + n('linux'))} ${both}. Counted since ${new Date(day).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' })}.`;
  return `${s(n('view'))} lượt xem trang, ${s(n('win') + n('mac') + n('linux'))} lượt tải ${both}, đếm từ ${day.split('-').reverse().join('/')}.`;
}

// A guide page: sent as it is, and one more view when it is really there.
export async function guide(req, env, ctx) {
  const res = await env.ASSETS.fetch(req);
  if (req.method === 'GET' && (res.status === 200 || res.status === 304) && person(req)) ctx.waitUntil((async () => add(env.DB, 'view').run())().catch((e) => console.error('count', e)));
  return res;
}

// The page with the numbers written in. Without them (database slow or down) it is the page as it is, the line stays hidden.
export async function home(req, env, ctx, lang) {
  const plain = new Request(req);
  for (const h of ['If-None-Match', 'If-Modified-Since']) plain.headers.delete(h);      // "not changed" would show old numbers
  const counted = req.method === 'GET' ? totals(req, env).catch((e) => console.error('count', e)) : null;
  if (counted) ctx.waitUntil(counted);
  const [page, rows] = await Promise.all([env.ASSETS.fetch(plain), Promise.race([counted, new Promise((ok) => setTimeout(ok, 1000))])]);
  if (page.status !== 200 || !rows?.length) return page;
  const res = new HTMLRewriter().on('#dem', { element(e) { e.removeAttribute('hidden'); e.setInnerContent(words(rows, lang)); } }).transform(page);
  const out = new Response(res.body, res);
  out.headers.delete('ETag');
  return out;
}

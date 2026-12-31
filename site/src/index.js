// studio.skyradar.vn/tai/<file>: installers from the private R2 bucket. /video/<file>: static, in parts. Everything else is a static file in public/.
// The pages people read and the installers are counted: counts.js.
import { download, guide, home } from './counts.js';

// Safari only plays a video when the server answers with the bytes it asked for; static files always come whole.
async function video(req, res) {
  const m = req.method === 'GET' && res.status === 200 && req.headers.get('Range')?.match(/^bytes=(\d*)-(\d*)$/);
  const h = new Headers(res.headers);
  if (res.status === 200) h.set('Accept-Ranges', 'bytes');
  if (!m || !(m[1] || m[2])) return new Response(res.body, { status: res.status, headers: h });
  const all = await res.arrayBuffer(), size = all.byteLength;
  const from = m[1] ? Number(m[1]) : Math.max(0, size - Number(m[2]));
  const to = m[1] && m[2] ? Math.min(Number(m[2]), size - 1) : size - 1;
  if (from > to) return new Response(null, { status: 416, headers: { 'Content-Range': `bytes */${size}` } });
  h.set('Content-Range', `bytes ${from}-${to}/${size}`);
  h.set('Content-Length', String(to - from + 1));
  return new Response(all.slice(from, to + 1), { status: 206, headers: h });
}

export default {
  async fetch(req, env, ctx) {
    const path = new URL(req.url).pathname;
    if (path === '/' || path === '/en/') return home(req, env, ctx, path === '/' ? 'vi' : 'en');
    if (/^\/(en|huong-dan)\//.test(path)) return guide(req, env, ctx);
    if (path.startsWith('/video/')) return video(req, await env.ASSETS.fetch(req));
    const name = path.match(/^\/tai\/([\w.-]+)$/)?.[1];
    if (!name) return env.ASSETS.fetch(req);
    if (req.method !== 'GET' && req.method !== 'HEAD') return new Response('Method not allowed', { status: 405, headers: { Allow: 'GET, HEAD' } });
    let range = req.method === 'GET' && req.headers.get('Range')?.match(/^bytes=(?:(\d+)-\d*|-[1-9]\d*)$/);
    const same = req.headers.get('If-Range');
    let obj = range || req.method === 'HEAD' ? await env.FILES.head(name) : null;
    if (range && obj) {
      if (same && same !== obj.httpEtag) range = null;      // another file by now: send all of it
      else if (Number(range[1] ?? 0) >= obj.size) return new Response(null, { status: 416, headers: { 'Content-Range': `bytes */${obj.size}` } });
    }
    if (req.method === 'GET') obj = await env.FILES.get(name, range ? { range: req.headers } : {});
    if (!obj) return env.ASSETS.fetch(new Request(new URL('/khong-co', req.url)));      // the 404 page
    const h = new Headers();
    obj.writeHttpMetadata(h);
    h.set('ETag', obj.httpEtag);
    h.set('Accept-Ranges', 'bytes');
    h.set('X-Content-Type-Options', 'nosniff');
    h.set('Cache-Control', 'public, max-age=3600');
    let length = obj.size, status = 200, toEnd = true;
    if (range && obj.range) {
      const from = obj.range.offset ?? obj.size - obj.range.suffix;
      length = obj.range.length ?? obj.size - from;
      h.set('Content-Range', `bytes ${from}-${from + length - 1}/${obj.size}`);
      status = 206;
      toEnd = Boolean(range[1]) && from + length === obj.size;      // not the last few bytes alone (bytes=-N)
    }
    h.set('Content-Length', String(length));
    if (req.method === 'HEAD') return new Response(null, { headers: h });
    const { readable, writable } = new FixedLengthStream(length);
    const sent = obj.body.pipeTo(writable);
    sent.catch(() => {});      // the visitor may stop the download
    download(req, env, ctx, name, toEnd ? sent : null);
    return new Response(readable, { status, headers: h });
  },
};

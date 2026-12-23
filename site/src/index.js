// studio.skyradar.vn/tai/<file>: installers from the private R2 bucket. Everything else is a static file in public/.
export default {
  async fetch(req, env) {
    const name = new URL(req.url).pathname.match(/^\/tai\/([\w.-]+)$/)?.[1];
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
    let length = obj.size, status = 200;
    if (range && obj.range) {
      const from = obj.range.offset ?? obj.size - obj.range.suffix;
      length = obj.range.length ?? obj.size - from;
      h.set('Content-Range', `bytes ${from}-${from + length - 1}/${obj.size}`);
      status = 206;
    }
    h.set('Content-Length', String(length));
    if (req.method === 'HEAD') return new Response(null, { headers: h });
    const { readable, writable } = new FixedLengthStream(length);
    obj.body.pipeTo(writable).catch(() => {});      // the visitor may stop the download
    return new Response(readable, { status, headers: h });
  },
};

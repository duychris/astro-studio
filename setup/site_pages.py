"""Guide pages of studio.skyradar.vn: site/pages/<vi|en>/<name>.html -> site/public/, and sitemap.xml for the whole site.
Edit the files in site/pages/, never the ones this writes. After a change: python setup/site_pages.py, then look at the page, then deploy.
`python setup/site_pages.py check` only says whether the written files are up to date and every link and picture exists.

A page file starts with `key: value` lines up to the first empty line, the rest is the text in HTML.
pair: the same page in the other language. img: picture, small width, large width, its height | words for people who cannot see it."""
import html, json, re, sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / 'site'
PUBLIC, HOST = SITE / 'public', 'https://studio.skyradar.vn'
BASE = {'vi': '/huong-dan/', 'en': '/en/'}
HOME = {'vi': '/', 'en': '/en/'}
ORDER = {'vi': ('stack-anh-milky-way', 'ghep-star-trail', 'stack-anh-thien-van', 'timelapse-bau-troi-dem', 'panorama-milky-way',
                'dwarf-3-seestar', 'chup-dai-ngan-ha-bang-dien-thoai', 'sequator-mac')}
VIDEO = {'file': '/video/timelapse-d4-038.mp4', 'poster': '/img/timelapse-d4-038.webp', 'date': '2026-12-24'}
SAY = {
    'vi': dict(skip='Tới nội dung', nav='Trang', get='Tải app', guides='Hướng dẫn', other='English', get_at='/#cai-dat', guides_at='/#huong-dan',
               crumbs='Vị trí trang', try_='Tải Astro Studio', free='Miễn phí cho Windows, macOS và Linux, đang là bản thử nghiệm. Ảnh xử lý ngay trên máy bạn.',
               more='Bài khác', part='Astro Studio là một phần của SkyRadar.', plan='Dự báo săn ảnh SkyRadar', plan_at='https://skyradar.vn',
               help='Hỗ trợ', help_at='https://skyradar.vn/support', locale='vi_VN',
               video='Timelapse: vệt sao dài dần trên thung lũng, mây trôi phía dưới'),
    'en': dict(skip='Skip to content', nav='Site', get='Download', guides='Guides', other='Tiếng Việt', get_at='/en/#install', guides_at='/en/#guides',
               crumbs='Breadcrumb', try_='Get Astro Studio', free='Free for Windows, macOS and Linux, a test release. Your photos stay on your computer.',
               more='More guides', part='Astro Studio is part of SkyRadar.', plan='SkyRadar photo forecasts', plan_at='https://skyradar.vn/en/about',
               help='Source code', help_at='https://github.com/duychris/astro-studio', locale='en_US',
               video='Timelapse: star trails growing over a valley while clouds drift below'),
}
SIZES = '(max-width:860px) 90vw, 780px'


def read(lang, name):
    head, body = (SITE / 'pages' / lang / f'{name}.html').read_text(encoding='utf-8').split('\n\n', 1)
    p = dict(line.split(': ', 1) for line in head.splitlines())
    if missing := {'pair', 'title', 'desc', 'name', 'h1', 'lead', 'og', 'date'} - set(p):
        sys.exit(f'{lang}/{name}: no {", ".join(missing)}')
    return dict(p, lang=lang, slug=name, url=f'{BASE[lang]}{name}/', body=body.strip())


def picture(p, say):
    e, cap = html.escape, f'<figcaption>{html.escape(p["cap"])}</figcaption>' if 'cap' in p else ''
    if 'video' in p:
        return (f'<figure class="big"><video controls muted loop playsinline preload="metadata" poster="{VIDEO["poster"]}" width="1920" height="1080" '
                f'aria-label="{e(say["video"])}"><source src="{VIDEO["file"]}" type="video/mp4"></video>{cap}</figure>\n')
    if 'img' not in p:
        return ''
    src, alt = p['img'].split(' | ')
    f, small, large, h = src.split()
    return (f'<figure class="big"><img src="/img/{f}-{large}.webp" srcset="/img/{f}-{small}.webp {small}w, /img/{f}-{large}.webp {large}w" sizes="{SIZES}" '
            f'width="{large}" height="{h}" fetchpriority="high" alt="{e(alt)}">{cap}</figure>\n')


def data(p, say):
    """what the page is, for search engines (schema.org)"""
    who = {'@type': 'Organization', 'name': 'SkyRadar', 'url': 'https://skyradar.vn'}
    things = [{'@type': 'Article', 'headline': p['h1'], 'description': p['desc'], 'image': f'{HOST}/img/{p["og"]}', 'inLanguage': p['lang'],
               'datePublished': p['date'], 'dateModified': p.get('updated', p['date']), 'mainEntityOfPage': HOST + p['url'], 'author': who, 'publisher': who},
              {'@type': 'BreadcrumbList', 'itemListElement': [
                  {'@type': 'ListItem', 'position': 1, 'name': 'Astro Studio', 'item': HOST + HOME[p['lang']]},
                  {'@type': 'ListItem', 'position': 2, 'name': p['name'], 'item': HOST + p['url']}]}]
    if 'video' in p:
        things.append({'@type': 'VideoObject', 'name': say['video'], 'description': p['cap'], 'thumbnailUrl': HOST + VIDEO['poster'],
                       'contentUrl': HOST + VIDEO['file'], 'uploadDate': VIDEO['date'] + 'T00:00:00+07:00'})
    return json.dumps({'@context': 'https://schema.org', '@graph': things}, ensure_ascii=False).replace('<', '\\u003c')


def page(p, pages):
    say, e = SAY[p['lang']], html.escape
    pair = next(q for q in pages if q['lang'] != p['lang'] and q['slug'] == p['pair'])
    vi, en = (p, pair) if p['lang'] == 'vi' else (pair, p)
    more = ''.join(f'<li><a href="{q["url"]}">{e(q["name"])}</a></li>' for q in pages if q['lang'] == p['lang'] and q is not p)
    return f'''<!DOCTYPE html>
<html lang="{p['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(p['title'])}</title>
<meta name="description" content="{e(p['desc'])}">
<meta name="robots" content="max-image-preview:large">
<link rel="canonical" href="{HOST}{p['url']}">
<link rel="alternate" hreflang="vi" href="{HOST}{vi['url']}">
<link rel="alternate" hreflang="en" href="{HOST}{en['url']}">
<link rel="alternate" hreflang="x-default" href="{HOST}{en['url']}">
<meta name="theme-color" content="#181818">
<meta property="og:type" content="article">
<meta property="og:site_name" content="SkyRadar Astro Studio">
<meta property="og:locale" content="{say['locale']}">
<meta property="og:url" content="{HOST}{p['url']}">
<meta property="og:title" content="{e(p['title'])}">
<meta property="og:description" content="{e(p['desc'])}">
<meta property="og:image" content="{HOST}/img/{p['og']}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" sizes="32x32" href="/img/icon-32.png">
<link rel="apple-touch-icon" href="/img/icon-180.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;600&amp;display=swap">
<link rel="stylesheet" href="/style.css">
<script type="application/ld+json">{data(p, say)}</script>
</head>
<body>
<a class="skip" href="#noi-dung">{say['skip']}</a>
<header>
  <a class="brand" href="{HOME[p['lang']]}"><img src="/img/icon-180.png" width="36" height="36" alt="">SkyRadar Astro Studio</a>
  <nav aria-label="{say['nav']}"><a href="{say['get_at']}">{say['get']}</a><a href="{say['guides_at']}">{say['guides']}</a></nav>
  <a class="lang" href="{pair['url']}" hreflang="{pair['lang']}" lang="{pair['lang']}">{say['other']}</a>
</header>

<main id="noi-dung" class="band"><article class="doc">
<nav class="crumbs" aria-label="{say['crumbs']}"><a href="{HOME[p['lang']]}">Astro Studio</a><span aria-hidden="true">/</span><span aria-current="page">{e(p['name'])}</span></nav>
<h1>{e(p['h1'])}</h1>
<p class="lead">{e(p['lead'])}</p>
{picture(p, say)}{p['body']}
<div class="act"><a class="btn" href="{say['get_at']}">{say['try_']}</a></div>
<p class="note">{say['free']}</p>
</article>
<aside class="doc more"><h2>{say['more']}</h2><ul>{more}</ul></aside>
</main>

<footer class="band"><div>
  <span>{say['part']}</span>
  <span><a href="{say['plan_at']}">{say['plan']}</a><a href="{say['help_at']}">{say['help']}</a></span>
</div></footer>
</body>
</html>
'''


def sitemap(pages):
    pairs = [(HOME['vi'], HOME['en'], None)]
    for p in pages:
        if p['lang'] == 'vi':
            q = next(q for q in pages if q['lang'] == 'en' and q['slug'] == p['pair'])
            pairs.append((p['url'], q['url'], (p.get('updated', p['date']), q.get('updated', q['date']))))
    out = []
    for vi, en, dates in pairs:
        links = ''.join(f'<xhtml:link rel="alternate" hreflang="{k}" href="{HOST}{u}"/>' for k, u in (('vi', vi), ('en', en), ('x-default', en)))
        for i, u in enumerate((vi, en)):
            out.append(f'<url><loc>{HOST}{u}</loc>{f"<lastmod>{dates[i]}</lastmod>" if dates else ""}{links}</url>')
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
            + '\n'.join(out) + '\n</urlset>\n')


def build():
    vi = [read('vi', n) for n in ORDER['vi']]
    pages = vi + [read('en', p['pair']) for p in vi]
    for lang in BASE:
        if odd := {f.stem for f in (SITE / 'pages' / lang).glob('*.html')} - {p['slug'] for p in pages if p['lang'] == lang}:
            sys.exit(f'{lang}: not in ORDER or not the pair of a page: {", ".join(odd)}')
    for p in pages:
        if next(q for q in pages if q['slug'] == p['pair'] and q['lang'] != p['lang'])['pair'] != p['slug']:
            sys.exit(f'{p["slug"]}: its pair names another page')
    files = {PUBLIC / p['url'].strip('/') / 'index.html': page(p, pages) for p in pages}
    files[PUBLIC / 'sitemap.xml'] = sitemap(pages)
    return files


def problems(files):
    """dead links, missing pictures, titles that search results would cut"""
    text = {**{f: f.read_text(encoding='utf-8') for f in (PUBLIC / 'index.html', PUBLIC / 'en' / 'index.html')}, **files}
    ids = {'/' + (f.parent.relative_to(PUBLIC).as_posix() + '/').replace('./', ''): set(re.findall(r'\bid="([^"]+)"', t)) for f, t in text.items() if f.suffix == '.html'}
    bad = []
    for f, t in text.items():
        if f.suffix != '.html':
            continue
        here, name = '/' + (f.parent.relative_to(PUBLIC).as_posix() + '/').replace('./', ''), f.parent.name
        for u in set(re.findall(r'(?:href|src|poster)="([^"]+)"', t)) | {w.split()[0] for s in re.findall(r'srcset="([^"]+)"', t) for w in s.split(', ')}:
            u = u.removeprefix(HOST) or '/'
            if u.startswith(('http', '/tai/')):
                continue
            path, _, frag = u.partition('#')
            path = path or here
            if path in ids:
                if frag and frag not in ids[path]:
                    bad.append(f'{name}: nothing called #{frag} on {path}')
            elif not (PUBLIC / path.lstrip('/')).is_file():
                bad.append(f'{name}: {u} is not there')
        for what, rx, most in (('title', r'<title>(.*?)</title>', 70), ('description', r'name="description" content="(.*?)"', 165)):
            if len(s := html.unescape(re.search(rx, t)[1])) > most:
                bad.append(f'{name}: {what} has {len(s)} characters, {most} at most')
        if t.count('<h1') != 1:
            bad.append(f'{name}: {t.count("<h1")} h1')
        for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
            json.loads(s)
    return bad


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    files, check = build(), sys.argv[1:] == ['check']
    old = [f for f, t in files.items() if not f.is_file() or f.read_text(encoding='utf-8') != t]
    if not check:
        for f in old:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(files[f], encoding='utf-8', newline='\n')
    bad = problems(files) + ([f'{f.relative_to(PUBLIC)} is out of date: run setup/site_pages.py' for f in old] if check else [])
    print('\n'.join(bad) or f'ok: {len(files) - 1} pages, {0 if check else len(old)} written')
    sys.exit(bool(bad))

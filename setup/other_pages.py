"""The Linux file and the Windows .zip on both download pages (site/public) for a new version: links, sizes, SHA-256, and the version
in the lines that name it. Changes the files only, puts nothing online. After setup/mac_page.py, before setup/release.py prepare.
  python -s setup/other_pages.py <version> <...-linux-x86_64.AppImage> <...-windows.zip>   (from the repo root)"""
import hashlib
import re
import sys
from pathlib import Path
v,linux,win=sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3])
sha=lambda f: hashlib.sha256(f.read_bytes()).hexdigest(); mb=lambda f: f'{f.stat().st_size/1e6:.0f} MB'
old=r'\d+(?:\.\d+)+'
for w in ('index.html','en/index.html'):
    f=Path('site/public')/w; t=f.read_text(encoding='utf-8')
    for pat,new,n in ((rf'SkyRadar-Astro-Studio-{old}-linux-x86_64\.AppImage',linux.name,2),(rf'SkyRadar-Astro-Studio-{old}-windows\.zip',win.name,2),
        (rf'<small id="linux">{old}, \d+ MB',f'<small id="linux">{v}, {mb(linux)}',1),(rf'<small id="win-zip">{old}, \d+ MB',f'<small id="win-zip">{v}, {mb(win)}',1),
        (r'<dd>\d+ MB <code>\.AppImage',f'<dd>{mb(linux)} <code>.AppImage',1),(rf'x86_64\.AppImage">(Tải|Download) {old}</a>',rf'x86_64.AppImage">\g<1> {v}</a>',1),
        (r'(<dt>(?:Bản \.zip|As a \.zip)</dt><dd>)\d+ MB',rf'\g<1>{mb(win)}',1),
        (r'id="sha-linux">[0-9a-f]{64}',f'id="sha-linux">{sha(linux)}',1),(r'id="sha-win-zip">[0-9a-f]{64}',f'id="sha-win-zip">{sha(win)}',1),
        (rf'<span class="eyebrow">{old} · (Miễn phí|Free)',rf'<span class="eyebrow">{v} · \g<1>',1),(rf'(Tải Astro Studio|Download) {old} ↓',rf'\g<1> {v} ↓',1)):
        t,k=re.subn(pat,new,t); assert k==n,(w,pat,k)
    f.write_text(t,encoding='utf-8',newline='\n')
print('ok')

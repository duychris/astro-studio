"""The Mac part of both download pages (site/public) for a new version: links, sizes, SHA-256. Changes the files only, puts nothing online.
  python -s setup/mac_page.py <version> <...-mac-arm64.dmg> <...-mac-intel.dmg>   (from the repo root)"""
import hashlib
import re
import sys
from pathlib import Path
v,arm,intel=sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3])
sha=lambda f: hashlib.sha256(f.read_bytes()).hexdigest(); mb=lambda f: f'{f.stat().st_size/1e6:.0f} MB'
old=r'\d+(?:\.\d+)+'
for w in ('index.html','en/index.html'):
    f=Path('site/public')/w; t=f.read_text(encoding='utf-8')
    for pat,new,n in ((rf'SkyRadar-Astro-Studio-{old}-mac-arm64\.dmg',arm.name,2),(rf'SkyRadar-Astro-Studio-{old}-mac-intel\.dmg',intel.name,2),
        (rf'<small id="mac">{old}, \d+ MB',f'<small id="mac">{v}, {mb(arm)}',1),(rf'<small id="mac-intel">{old}, \d+ MB',f'<small id="mac-intel">{v}, {mb(intel)}',1),
        (r'mac-arm64\.dmg">Apple Silicon \(\d+ MB\)',f'mac-arm64.dmg">Apple Silicon ({mb(arm)})',1),(r'mac-intel\.dmg">Intel \(\d+ MB\)',f'mac-intel.dmg">Intel ({mb(intel)})',1),
        (r'id="sha-mac">[0-9a-f]{64}',f'id="sha-mac">{sha(arm)}',1),(r'id="sha-mac-intel">[0-9a-f]{64}',f'id="sha-mac-intel">{sha(intel)}',1)):
        t,k=re.subn(pat,new,t); assert k==n,(w,pat,k)
    f.write_text(t,encoding='utf-8',newline='\n')
print('ok')

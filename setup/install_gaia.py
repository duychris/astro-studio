"""Install Siril's offline Gaia catalogues (same files/checksums as core/Siril_Catalog_Installer.py).
usage: python -I install_gaia.py <siril_userdata_dir>"""
import os, sys, bz2, hashlib, shutil, requests

base = sys.argv[1]
ASTRO = ("https://zenodo.org/records/24910089/files/", "siril_cat_dr4_healpix8_astro.dat.bz2", base)
SPCC_DIR = os.path.join(base, "siril_cat1_healpix8_xpsamp")
SPCC = [("https://zenodo.org/records/14738271/files/", f"siril_cat1_healpix8_xpsamp_{p}.dat.bz2", SPCC_DIR)
        for p in (0, 1, 6, 20, 21, 22, 23)]   # "Orion to Taurus" chunks

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def install(url, name, d):
    os.makedirs(d, exist_ok=True)
    out = os.path.join(d, name[:-4])
    if os.path.exists(out) and os.path.getsize(out) > 0:
        print("already installed:", out, flush=True); return out
    expected = requests.get(url + name + ".sha256sum", timeout=60).text.split()[0]
    bz = os.path.join(d, name)
    if not (os.path.exists(bz) and sha256(bz) == expected):
        with requests.get(url + name, stream=True, timeout=120) as r:
            r.raise_for_status()
            total = int(r.headers.get("content-length", 0)); got = 0; step = 0
            with open(bz, "wb") as f:
                for b in r.iter_content(1 << 20):
                    f.write(b); got += len(b)
                    if total and got * 10 // total > step:
                        step = got * 10 // total; print(f"  {name}: {step*10}% of {total/2**20:.0f} MB", flush=True)
        if sha256(bz) != expected:
            raise SystemExit(f"CHECKSUM FAILED for {name}")
    print("  checksum OK, decompressing", name, flush=True)
    with bz2.BZ2File(bz, "rb") as fi, open(out + ".part", "wb") as fo:
        shutil.copyfileobj(fi, fo, 1 << 22)
    os.replace(out + ".part", out)
    os.remove(bz)
    print("installed", out, f"{os.path.getsize(out)/2**20:.0f} MB", flush=True)
    return out

astro = install(*ASTRO)
for item in SPCC:
    install(*item)
print("ASTRO_PATH=" + astro)
print("PHOTO_DIR=" + SPCC_DIR)
print("free disk GB:", round(shutil.disk_usage(base).free / 2**30, 1))

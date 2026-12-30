"""Every part of run_gate.py in its own process, 5 at a time: same checks, less waiting. Usage: python -s gate/run_parallel.py"""
import os,subprocess,sys,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
os.environ.setdefault('ASTRO_LANG', 'vi')         # the texts the checks look for, whatever this computer speaks
repo=str(Path(__file__).resolve().parent.parent)
T="import tempfile;from pathlib import Path\nwith tempfile.TemporaryDirectory(prefix='gate_',ignore_cleanup_errors=True) as d: "
parts={n:f'G.{n}()' for n in ('rules','flatten','milkyway_scene','cloud_over_hill','sharpen_land','camera_colours','sky_and_land_balance')}
parts|={n:T+f'G.{n}(Path(d))' for n in ('wide_files','stack_files','star_trails','own_stars','noise_and_detail','seen_by_eye','sliders','camera_landscape','milkyway_split','as_shot','as_shot_more','light_of_the_frames','dark_land','own_stack')}
parts|={m:f'__import__("{m}").run(G.check)' for m in ('engine_synthetic','robust_synthetic','camera_synthetic','round3_synthetic','speed_synthetic','timelapse_synthetic','autotune_synthetic','curves_synthetic','plates_synthetic', 'dust_synthetic', 'objmask_synthetic', 'lean_synthetic', 'plaque_synthetic')}
parts|={'trees_'+k:f'__import__("seethrough_synthetic").run(G.check,{k!r})' for k in ('tripod','tracker')}
parts['skymask']=T+"__import__('skymask_synthetic').run(G.check,d)"
parts['areas']=T+"__import__('areas_synthetic').run(G.check,d);__import__('skyband_synthetic').run(G.check,d)"
parts|={'nights_'+k:f'__import__("timelapse_nights").run(G.check,{k!r})' for k in ('core','join','fog','cut')}
parts|={'m31':T+"G.chain(Path(d),'m31_fast','M31_16bit.tif',0)",'orion':T+"G.chain(Path(d),'orion','Orion_16bit.tif',2)"}
if not (Path(os.environ.get('ASTRO_GATE_DATA') or Path(repo)/'gate'/'data')/'approved').exists():
    print('SKIP m31, orion: gate/data/ is not on this computer'); del parts['m31'],parts['orion']
def one(kv):
    t=time.time()
    r=subprocess.run([sys.executable,'-X','utf8','-s','-c',"import sys;sys.path[:0]=['gate','.'];sys.argv=['run_gate.py']\nimport run_gate as G\n"+kv[1]+"\nsys.exit(1 if G.fails else 0)"],cwd=repo,capture_output=True,text=True,encoding='utf-8',errors='replace')
    return kv[0],r,time.time()-t
bad=0;n=0
with ThreadPoolExecutor(int(os.environ.get('ASTRO_GATE_JOBS',5))) as ex:
    for name,r,s in ex.map(one,parts.items()):
        p=r.stdout.count('\nPASS')+r.stdout.startswith('PASS'); n+=p; bad+=r.returncode!=0
        print(f'{"ok " if r.returncode==0 else "FAIL"} {name} {p} PASS {s:.0f}s',flush=True)
        if r.returncode: print('\n'.join(l for l in r.stdout.splitlines() if l.startswith('FAIL')),r.stderr[-1500:],flush=True)
        for l in r.stdout.splitlines():
            if name in('m31','orion') and l.startswith(('PASS','FAIL')): print('   ',l)
print('all passed' if not bad else f'{bad} parts failed',n,'PASS')
sys.exit(1 if bad else 0)

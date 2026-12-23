"""Check of "Dọn tệp trung gian" (cleanup.py) with small made-up steps: python -s gate/cleanup_synthetic.py"""
import shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding='utf-8')
from astrostudio import cleanup, stages, tools
from astrostudio.project import Project

bad, ran = [], []


def check(what, ok, detail=''):
    print('ok  ' if ok else 'FAIL', what, '' if ok else detail)
    if not ok:
        bad.append(what)


def step(name, key, reads):
    def fn(ctx, p, art):
        ran.append(name)
        src = Path(art[reads]).read_bytes() if reads else b'raw'          # a missing file fails here, as in a real step
        f = ctx.work / f'{name}.dat'
        f.write_bytes((src + name.encode() + str(p.get('v', '')).encode())[-200:].rjust(1000, b'.'))
        if name == 'starnet':
            (ctx.work / 'starmask_full.fits').write_bytes(b'm' * 500)
        return {key: [str(f)] if key in stages.LIST_KEYS else str(f)}
    fn.version, fn.own, fn.stage_name = 1, None, name
    return fn


NAMES = [('stack_camera', 'stacks', None), ('combine', 'linear', None), ('bge', 'linear', 'linear'), ('spcc', 'linear', 'linear'),
         ('denoise', 'linear', 'linear'), ('starnet', 'starless', 'linear'), ('finish', 'image', 'starless'), ('export', 'outputs', 'image')]
tmp, keep = Path(tempfile.mkdtemp(prefix='astro_clean_')), dict(stages.REGISTRY)
load = tools.load
tools.load = lambda *a, **k: {}
import astrostudio.project as P
P.Siril, P._write_preview = (lambda *a, **k: None), (lambda *a, **k: None)
Project._export_stack = lambda self: None
try:
    stages.REGISTRY.update({n: step(n, k, r) for n, k, r in NAMES})

    def new(name):
        # no method 'own': an old project, whose finished steps must not be swapped for the new ones
        p = Project.create(tmp / name, name, [{'stage': n, 'params': {}} for n, _, _ in NAMES])
        assert p.run()
        return p
    p = new('a')
    out = Path(p.data['state']['07_export']['art']['outputs'][0])
    before, pl = out.read_bytes(), [dict(s) for s in p.data['pipeline']]
    (p.root / 'IMG_1.NEF').write_bytes(b'raw')
    todo = cleanup.plan(p)
    names = sorted(f.name for fs in todo.values() for f in fs)
    check('only pictures between the stack and finishing go', names == ['bge.dat', 'spcc.dat', 'starmask_full.fits'], str(names))
    n = cleanup.size(todo)
    freed, left = cleanup.clean(p, todo)
    check('size told = size freed', freed == n == 2500 and not left, f'{n} {freed} {left}')
    p = Project(p.root)
    check('every step still counts as done after reopening', all(r[1] == 'done' for r in p.status()) and not p.missing(), str(p.status()))
    ran.clear(); p.run()
    check('running again runs nothing and changes no step', not ran and [dict(s) for s in p.data['pipeline']] == pl, str(ran))
    check('nothing more to clean', not cleanup.plan(p))
    check('own files and exports untouched', (p.root / 'IMG_1.NEF').exists() and out.read_bytes() == before)
    p.set_param('finish', 'v', 2); ran.clear(); p.run()
    check('a slider move runs finishing and export only', ran == ['finish', 'export'], str(ran))
    p.set_param('finish', 'v', ''); p.run()
    p.set_param('starnet', 'v', 3); ran.clear(); ok = p.run()
    check('a change after the kept pictures starts right there', ok and ran == ['starnet', 'finish', 'export'], str(ran))
    p.set_param('spcc', 'v', 3); ran.clear(); ok = p.run()
    check('a change in the middle makes the cleaned steps again, never the stack', ok and ran[:2] == ['bge', 'spcc'] and ran[-1] == 'export'
          and not {'stack_camera', 'combine'} & set(ran), str(ran))
    check('and they are ordinary steps again', all(r[1] == 'done' for r in p.status()) and len(cleanup.plan(p)) > 0)
    p = new('b')
    (p.root / 'cache' / '06_finish' / 'finish.dat').unlink()
    check('finishing may be out of date', len(cleanup.plan(p)) > 0)
    (p.root / 'cache' / '05_starnet' / 'starnet.dat').unlink()
    check('no cleaning while a step before finishing has to run', not cleanup.plan(p))
    p = new('c')
    used = (p.root / 'cache' / '02_bge' / 'bge.dat')
    check('a file another project reads stays', used.resolve() not in {f for fs in cleanup.plan(p, '{"file": "%s"}' % str(used).replace('\\', '\\\\')).values() for f in fs})
    cleanup.clean(p, cleanup.plan(p))
    (p.root / 'cache' / '04_denoise' / 'denoise.dat').unlink()
    st = {r[0]: r[1] for r in p.status()}
    ran.clear(); ok = p.run()
    check('a kept file lost by other means is noticed', st['04_denoise'] == 'stale' and ok and 'bge' in ran and all(r[1] == 'done' for r in p.status()), f'{st} {ran}')
finally:
    stages.REGISTRY.clear(); stages.REGISTRY.update(keep); tools.load = load
    shutil.rmtree(tmp, ignore_errors=True)
print('FAILED: ' + '; '.join(bad) if bad else 'all ok')
sys.exit(bool(bad))

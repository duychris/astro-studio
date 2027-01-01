"""Project = project.json (pipeline + per-stage state) + cache/ (one folder per stage) + output/.

Each stage's cache key chains the previous key with the stage name, its params and its code version,
so changing one slider re-runs only that stage and the ones after it. A failed stage leaves the
earlier ones intact; `run` resumes from the first stage whose key or files are missing."""
import hashlib
import json
import os
import re
import shutil
import time
import traceback
from datetime import datetime
from pathlib import Path

from . import presets, stackfile, tools
from . import stages as S


def _lock(fh):
    """Takes the lock of an open file; Windows and Linux free it when the process ends, however it ends."""
    try:
        if os.name == 'nt':
            import msvcrt
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def _out_of_memory(e):
    """OpenCV hides it: 'SystemError: <built-in function resize> returned a result with an exception set'."""
    while e is not None:
        if isinstance(e, MemoryError) or 'Insufficient memory' in str(e):
            return True
        e = e.__cause__ or e.__context__
    return False


# what the app itself makes in a project folder; anything else there is the user's. project.json goes last: while it is
# there the folder still opens as a project
OWN = ('cache', 'cache.old', 'output', 'run.log', 'run.lock', 'stack_export.json', 'project.json')


def running(root):
    """another window or command is running this project now"""
    f = Path(root) / 'run.lock'
    if not f.exists():
        return False
    with open(f, 'a+') as fh:
        return not _lock(fh)


def to_remove(root, keep_output):
    """-> the paths that go when the project is deleted: the folder itself when nothing in it is to stay"""
    root = Path(root)
    there = {p.name for p in root.iterdir()}
    marks = sorted(n for n in there if re.fullmatch(r'(marks_.+|land|sky|area|mw|ha)_[0-9a-f]{10}\.png', n))         # painted in the app: on photos of a panorama, land, a part, a region of the sky
    keep = keep_output and (root / 'output').is_dir() and any((root / 'output').iterdir())
    if there <= {*OWN, *marks} and not keep:
        return [root]
    return [root / n for n in (*marks, *OWN) if n in there and not (keep and n == 'output')]


def drop_cache(root):
    """Takes the files of all steps out of the way at once, or raises OSError with nothing lost: another program has one of them
    open. -> the folder that is left to delete, None when there was none. project.json, the settings and output stay."""
    root = Path(root)
    src, to = root / 'cache', root / 'cache.old'
    if to.exists():
        shutil.rmtree(to)                                     # an earlier clean-up was cut short
    if not src.exists():
        return None
    os.rename(src, to)
    return to


def clear_stack_cache(work, stage, params):
    """Remove reusable stack intermediates inside a single stage cache folder (keeps rawcache). Nothing goes while a source
    is out of reach (disk unplugged, frames moved away): the old stack could not be made again."""
    work = Path(work)
    src = [params.get(k) or [] for k in ('lights', 'darks', 'flats', 'bias', 'darkflats', 'sessions')]
    if not work.is_dir() or not all(Path(f).exists() for fs in src for f in ([fs] if isinstance(fs, str) else fs)):
        return
    if stage == 'stack_camera':
        dirs = [work] + [d for d in sorted(work.iterdir()) if d.is_dir() and re.fullmatch(r'o\d+', d.name)]
        for d in dirs:
            for pat in ('stk_*.fits', 'land_cam*.fits', 'ref.fits', 'batches.json', 'maps_*.json', 'frames.json'):
                for f in d.glob(pat):
                    if f.is_file():
                        f.unlink(missing_ok=True)
            m = d / 'masters'
            if m.is_dir():
                for f in m.glob('*_stacked.fits'):
                    if f.is_file():
                        f.unlink(missing_ok=True)
    elif stage == 'stack_dwarf':
        for pat in ('stk_*.fits', 'ref.fits'):
            for f in work.glob(pat):
                if f.is_file():
                    f.unlink(missing_ok=True)
        c = work / 'calib'
        if c.is_dir():
            for f in c.glob('*.fits'):
                if f.is_file():
                    f.unlink(missing_ok=True)


class Project:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.file = self.root / 'project.json'
        self.data = json.loads(self._read())
        self.data.setdefault('state', {})
        self._logf = None

    def _read(self):
        """The window reads while a run in another process replaces the file: Windows refuses for some milliseconds, see save"""
        for i in range(50):
            try:
                return self.file.read_text(encoding='utf-8')
            except PermissionError:
                if i == 49:
                    raise
                time.sleep(0.01 + 0.005 * i)

    # ---------- creation / persistence
    @classmethod
    def create(cls, root, name, pipeline, overwrite=False):
        root = Path(root).resolve()
        root.mkdir(parents=True, exist_ok=True)
        f = root / 'project.json'
        if f.exists() and not overwrite:
            raise FileExistsError(f'{f} exists')
        for st in pipeline:
            if st['stage'] not in S.REGISTRY:
                raise KeyError(f"unknown stage {st['stage']}")
        data = {'name': name, 'engine': '0.1', 'created': datetime.now().isoformat(timespec='seconds'),
                'pipeline': pipeline, 'state': {}}
        f.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
        return cls(root)

    def save(self):
        tmp = self.file.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), encoding='utf-8')
        # Windows refuses the replace while another process (the GUI refreshing its step list, an antivirus,
        # Synology Drive) has project.json open; that lasts milliseconds, so retry instead of failing the run
        for i in range(50):
            try:
                os.replace(tmp, self.file)
                return
            except PermissionError:
                if i == 49:
                    raise
                time.sleep(0.05 + 0.01 * i)

    def log(self, msg):
        line = f'[{datetime.now():%H:%M:%S}] {msg}'
        print(line, flush=True)
        if self._logf is None:
            self._logf = open(self.root / 'run.log', 'a', encoding='utf-8')
        self._logf.write(line + '\n')
        self._logf.flush()

    # ---------- helpers
    def stage_id(self, i):
        return f"{i:02d}_{self.data['pipeline'][i]['stage']}"

    def index_of(self, name):
        for i, st in enumerate(self.data['pipeline']):
            if name in (st['stage'], self.stage_id(i), str(i)):
                return i
        raise KeyError(f'no stage {name}')

    def keys(self):
        """'plates': True is a project made while hydrogen still went by a map (2026-12-29 to 31). Where that shows in the picture,
        finishing has to run again; the steps before it, and every other project, keep their keys"""
        prev, out = '', []
        by_map = any(st.get('params', {}).get('plates') is True for st in self.data['pipeline'])
        for st in self.data['pipeline']:
            fn = S.REGISTRY[st['stage']]
            own = getattr(fn, 'own', None) if st.get('params', {}).get('method') == 'own' else None
            drawn = ['drawn'] if by_map and S.shows_hydrogen(st['stage'], st.get('params', {})) else []
            h = hashlib.sha1(json.dumps([prev, st['stage'], st.get('params', {}), own or fn.version, *drawn],
                                        sort_keys=True).encode()).hexdigest()[:12]
            out.append(h)
            prev = h
        return out

    def _valid(self, sid, key):
        rec = self.data['state'].get(sid)
        if not rec or rec.get('status') != 'done' or rec.get('key') != key:
            return False
        return all(Path(p).exists() for p in S.artifact_files(rec.get('art', {})))

    def valid(self, keys=None):
        """One flag per step. A step whose files were cleaned away (cleanup.py) is done only while the step after it is:
        once that one has to run again it needs those files, so they are made again first."""
        keys = keys or self.keys()
        out, after = [False] * len(keys), False
        for i in reversed(range(len(keys))):
            sid = self.stage_id(i)
            rec = self.data['state'].get(sid) or {}
            after = self._valid(sid, keys[i]) or bool(
                after and rec.get('cleaned') and rec.get('status') == 'done' and rec.get('key') == keys[i]
                and {str(Path(p).resolve()) for p in S.artifact_files(rec.get('art', {})) if not Path(p).exists()} <= set(rec['cleaned']))
            out[i] = after
        return out

    def old_steps(self):
        """steps made with Cosmic Clarity or StarNet2, which the app no longer has"""
        return [i for i, s in enumerate(self.data['pipeline']) if s['stage'] in presets.OWN_STEPS
                and s.get('params', {}).get('method') != 'own' and not s.get('params', {}).get('off')]

    def modernise(self, i0=0, i1=None, force=False):
        """Old steps that are about to run (from i0 to i1) change to ours; finished ones stay as they are, with their files.
        -> the step to start from: noise reduction and sharpening change together and trade places"""
        pl = self.data['pipeline']
        for group in (('denoise', 'sharpen'), ('starnet',)):          # new sharpening means new star removal: judged after it
            valid = self.valid()
            if any(pl[i]['stage'] in group and i0 <= i <= (len(pl) - 1 if i1 is None else i1)
                   and (force or not valid[i]) for i in self.old_steps()):
                presets.modernise(pl, group)
                i0 = min([i0] + [i for i, s in enumerate(pl) if s['stage'] in group])
                self.save()
        return i0

    # ---------- run
    def run(self, start=None, until=None, force=False):
        """False when a stage failed, or when another window or command is running this project: two runs at once would
        overwrite each other's files and report errors that are none."""
        with open(self.root / 'run.lock', 'a+') as fh:
            if not _lock(fh):
                self.log('!! Dự án này đang chạy ở cửa sổ khác. Chờ nó xong rồi chạy lại.')
                return False
            return self._run(start, until, force)

    def _run(self, start, until, force):
        cfg = tools.load()
        pl = self.data['pipeline']
        i0 = self.index_of(start) if start is not None else 0
        i1 = self.index_of(until) if until is not None else len(pl) - 1
        before = len(self.old_steps())
        i0 = self.modernise(i0, i1, force)
        if len(self.old_steps()) < before:
            self.log('   ! dự án cũ: khử nhiễu, làm nét, tách sao nay làm bằng cách của Astro Studio, ảnh sẽ khác bản trước đôi chút')
        keys = self.keys()
        art = {}
        # artifacts flowing into the first stage that will run
        if i0 > 0:
            prev = self.data['state'].get(self.stage_id(i0 - 1))
            if not self._valid(self.stage_id(i0 - 1), keys[i0 - 1]):
                raise RuntimeError(f'stage {self.stage_id(i0 - 1)} is not up to date; run without --from')
            art = dict(prev['art'])
        self.log(f"== {self.data['name']}: stages {i0}..{i1} of {len(pl) - 1}")
        if len(str(self.root)) > 150:
            self.log(f'   ! project folder path is {len(str(self.root))} characters; Windows programs may fail '
                     f'past 260 - prefer a short folder such as D:\\astro\\<name>')
        t_all = time.time()
        valid = self.valid(keys)
        for i in range(i0, i1 + 1):
            st = pl[i]
            sid = self.stage_id(i)
            if not force and valid[i]:
                art = dict(self.data['state'][sid]['art'])
                self.log(f'-- {sid}: cached, skip')
                continue
            work = self.root / 'cache' / sid
            if force and i == i0:
                clear_stack_cache(work, st['stage'], st.get('params', {}))
            work.mkdir(parents=True, exist_ok=True)
            ctx = S.Context(root=self.root, work=work, tools=cfg, log=self.log)
            self.log(f'-- {sid} {json.dumps(st.get("params", {}), ensure_ascii=False)[:300]}')
            t0 = time.time()
            self._note_outputs(i)
            self.data['state'][sid] = {'status': 'running', 'key': keys[i], 'started': datetime.now().isoformat(timespec='seconds')}
            self.save()
            try:
                out = S.REGISTRY[st['stage']](ctx, dict(st.get('params', {})), dict(art))
            except Exception as e:
                why = f'{"MemoryError" if _out_of_memory(e) else type(e).__name__}: {e}'
                self.data['state'][sid] = {'status': 'failed', 'key': keys[i], 'error': why,
                                           'trace': traceback.format_exc()[-3000:]}
                self.save()
                self.log(f'!! {sid} failed: {why}')
                self.log(f'   fix the cause, then run again: finished stages are kept and it resumes at {sid}')
                return False
            art = {**art, **out}
            self.data['state'][sid] = {'status': 'done', 'key': keys[i], 'seconds': round(time.time() - t0, 1),
                                       'finished': datetime.now().isoformat(timespec='seconds'),
                                       'art': {k: v for k, v in art.items()}}
            self.save()
            _write_preview(work, out, self.log, scene=any(x['stage'] in ('mw_split', 'pano_view') for x in self.data['pipeline']),
                           raw=any(x['stage'] == 'spcc' for x in self.data['pipeline'][i + 1:]), art=art)
            if i == stackfile.source_index(pl):
                self._export_stack()
            self.log(f'   done in {time.time() - t0:.1f}s')
        self.log(f'== finished in {time.time() - t_all:.1f}s')
        return True

    def _export_stack(self):
        """The stack as files of its own, before the editing steps. Never fails the run: the picture is still in the cache."""
        try:
            for f in stackfile.export(self, stackfile.KEEP_FREE):
                self.log(f'   ảnh đã ghép -> {f}')
            self.save()
        except Exception as e:  # noqa: BLE001
            self.log(f'   ! chưa xuất ảnh đã ghép: {e if isinstance(e, stackfile.DiskFull) else f"{type(e).__name__}: {e}"}')

    def missing(self):
        """Stages that were finished with these very params, but whose files are gone (cache folder emptied)."""
        keys = self.keys()
        valid = self.valid(keys)
        return {self.stage_id(i) for i, k in enumerate(keys)
                if (r := self.data['state'].get(self.stage_id(i), {})).get('status') == 'done' and r.get('key') == k
                and not valid[i]}

    def status(self):
        keys = self.keys()
        valid = self.valid(keys)
        rows = []
        for i, st in enumerate(self.data['pipeline']):
            sid = self.stage_id(i)
            rec = self.data['state'].get(sid, {})
            if valid[i]:
                s = 'done'
            elif rec.get('status') == 'failed' and rec.get('key') == keys[i]:
                s = 'FAILED'
            elif rec:
                s = 'stale'
            else:
                s = 'todo'
            rows.append((sid, s, rec.get('seconds', ''), rec.get('error', '')))
        return rows

    def _note_outputs(self, i):
        """Before the record of an export goes: a project of an earlier version has its own files listed only there, and
        without the list the next export would write beside them instead of over them."""
        sid = self.stage_id(i)
        made = (self.data['state'].get(sid, {}).get('art') or {}).get('outputs')
        rec = self.root / 'cache' / sid / 'exported.json'
        if made and self.data['pipeline'][i]['stage'] == 'export' and not rec.exists():
            rec.parent.mkdir(parents=True, exist_ok=True)
            rec.write_text(json.dumps(made, ensure_ascii=False), encoding='utf-8')

    def force_from(self, start):
        """Drop state from `start` onwards and clear reusable stack files inside that stage's cache folder."""
        i0 = self.index_of(start)
        st = self.data['pipeline'][i0]
        clear_stack_cache(self.root / 'cache' / self.stage_id(i0), st['stage'], st.get('params', {}))
        for i in range(i0, len(self.data['pipeline'])):
            self._note_outputs(i)
            self.data['state'].pop(self.stage_id(i), None)
        self.save()

    def set_param(self, stage, key, value):
        i = self.index_of(stage)
        self.data['pipeline'][i].setdefault('params', {})[key] = value
        self.save()


def _as_shot(art):
    """-> (unit, pedestal) of a picture kept as it was shot (Milky Way, panorama, star trails of new projects), else (None, 0)"""
    from .nightscape import PEDESTAL
    from .stackfile import _unit
    if art.get('trails_info'):
        return _unit(art, 'star_trails'), 0
    return (_unit(art, 'mw_split'), PEDESTAL) if art.get('sky_info') else (None, 0)


def _write_preview(work, out, log, width=1600, scene=False, raw=False, art=None):
    """Small JPG of what this stage produced, so the app can show every step as it finishes. raw: the colours are only measured later on.
    art: all the run has made so far; it tells how bright a Milky Way picture was shot."""
    try:
        import cv2
        import numpy as np
        from .imageio import autostretch, imwrite, load_fits_rgb, read_tif16
        src = out.get('image') or out.get('linear')
        if not src and out.get('stacks'):
            src = out['stacks'][0]
        if not src or not Path(src).exists():
            return
        if str(src).lower().endswith(('.tif', '.tiff')):
            a = read_tif16(src)
        else:
            a = load_fits_rgb(src)
        h, w = a.shape[:2]
        cut = max(1, w // width)
        a = cv2.resize(a, (w // cut, h // cut), interpolation=cv2.INTER_AREA).astype(np.float32)
        if (out.get('linear') or out.get('stacks')) and not out.get('image'):          # stacks alone: dark as they are, nothing to see
            step = Path(work).name.split('_', 1)[-1]
            if step in ('stack_camera', 'combine') or raw and step in ('bge', 'solve'):
                # as the sensor counts light, green twice as strong as red: only this look is balanced, the file is not touched
                a = a - np.percentile(a[::3, ::3], .1, axis=(0, 1))
                mid = np.maximum(np.median(a[::3, ::3], (0, 1)), 1e-9)
                a = np.maximum(a * (mid.mean() / mid), 0).astype(np.float32)
            unit, pedestal = _as_shot(art or {})
            # linked: colour casts stay visible
            # scene: a picture with land keeps the look of its split in every later step; the deep-sky black point would cut the hills to black
            if unit:                         # as the stack file and the finished picture show it: a black point taken off first turned the sky purple
                from .mwlayers import srgb
                a = srgb(a - np.float32(pedestal), unit)
            else:
                a = autostretch(a, plain=scene or step in ('stack_camera', 'combine', 'mw_split', 'pano_view', 'star_trails'))
        imwrite(work / 'preview.jpg', cv2.cvtColor((np.clip(a, 0, 1) * 255).astype(np.uint8),
                                                   cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
    except Exception as e:  # noqa: BLE001 - a preview must never fail the run
        log(f'   (no preview: {type(e).__name__}: {e})')

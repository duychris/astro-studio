"""Frees disk space in a finished project: the pictures between the stack and the finishing step.

What stays: the first step and the stack (so a later change never stacks the raw frames again), every file the pages of
the window read, everything from the step before finishing onwards, and all of `output`. The steps whose pictures went are
noted in project.json and count as done only while the step after them is done (Project.valid): changing an early step
makes them run again instead of failing on a missing file."""
from pathlib import Path

from . import stackfile, stages as S

FINISH = ('finish', 'mw_finish', 'mw_layers', 'pano_finish', 'trails_finish', 'timelapse_finish')
SHOWN = ('stack_camera', 'stack_dwarf', 'combine', 'mw_split', 'pano_align', 'pano_view', 'pano', 'star_trails', 'timelapse_prep')   # read by the window


def _files(rec):
    return {Path(p).resolve() for p in S.artifact_files(rec.get('art', {}))}


def _finish(proj):
    return next((i for i, s in enumerate(proj.data['pipeline']) if s['stage'] in FINISH), 0)


def ready(proj):
    """every step before finishing is done; finishing itself runs in seconds from what stays"""
    return all(proj.valid()[:_finish(proj)])


def plan(proj, used_by=''):
    """-> {step id: [files]} that can go; {} unless ready. used_by: text of other projects' pipelines"""
    pl, fi = proj.data['pipeline'], _finish(proj)
    if not fi or not ready(proj):
        return {}
    ids = [proj.stage_id(i) for i in range(len(pl))]
    recs = [proj.data['state'].get(s, {}) for s in ids]
    src = stackfile.source_index(pl)
    keep = set()
    for i, s in enumerate(pl):
        if i in (0, src) or i >= fi - 1 or s['stage'] in SHOWN:
            keep |= _files(recs[i])
    cache = (proj.root / 'cache').resolve()
    named = _text(pl) + _text(used_by)
    out = {}
    for i in range(1, fi - 1):
        # starmask_full.fits: written by star removal, read by no step
        found = _files(recs[i]) | {(cache / ids[i] / 'starmask_full.fits').resolve()}
        go = sorted(f for f in found - keep if cache in f.parents and f.is_file() and f.as_posix().lower() not in named)
        if go:
            out[ids[i]] = go
    last = cache / ids[fi - 1] / 'starmask_full.fits'
    if last.is_file() and last.resolve() not in keep:
        out[ids[fi - 1]] = [last.resolve()]
    return out


def _text(x):
    return str(x).replace('\\\\', '/').replace('\\', '/').lower()


def size(todo):
    return sum(f.stat().st_size for f in {f for fs in todo.values() for f in fs})


def clean(proj, todo):
    """Deletes for good. The note is saved first: a crash in between leaves files too many, never a step that cannot run.
    -> (bytes freed, files that would not go)"""
    gone = {f for fs in todo.values() for f in fs}
    for i in range(len(proj.data['pipeline'])):
        rec = proj.data['state'].get(proj.stage_id(i), {})
        lost = {str(f) for f in _files(rec) & gone}
        if lost:
            rec['cleaned'] = sorted(lost | set(rec.get('cleaned', [])))
    proj.save()
    freed, left = 0, []
    for f in sorted(gone):
        try:
            n = f.stat().st_size
            f.unlink()
            freed += n
        except OSError:
            left.append(f)
    return freed, left

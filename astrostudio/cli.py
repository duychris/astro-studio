"""Command line:
  python -m astrostudio tools [--set name=path]
  python -m astrostudio new <dir> --dwarf <session folder>... --calib <CALI_FRAME> [--preset clean|galaxy|nebula]
  python -m astrostudio new <dir> --linear <stacked.fits> [--sensor NAME] [--filter NAME] [--preset ...]
  python -m astrostudio new <dir> --stacks <a.fits> <b.fits>... --align wcs [--frame auto|ref|mosaic] [--ref N] [--target M42]
        (stacks from any camera, lens or night, put on one pixel grid by their plate solve)
  python -m astrostudio new <dir> --pano <RAW folder or files>  (Milky Way panorama from a fixed tripod)
  python -m astrostudio new <dir> --trails <RAW folder or files>  (star trails: frames shot in a row from a fixed tripod)
  python -m astrostudio new <dir> --milkyway <picture>  (one wide picture of the Milky Way above a landscape)
  python -m astrostudio new <dir> --pipeline <file.json>
  python -m astrostudio run <dir> [--from STAGE] [--until STAGE] [--force]
  python -m astrostudio status <dir>
  python -m astrostudio export-stack <dir>                   (the stack or panorama before editing: FITS, TIFF, small JPG)
  python -m astrostudio set <dir> <stage> key=value ...      (value parsed as JSON when possible)
  python -m astrostudio finish <dir> key=value ...           (= set finish ... + run from finish)
"""
import argparse
import json
import sys
from pathlib import Path

from . import presets, scan, tools
from .project import Project


def _kv(items):
    out = {}
    for it in items:
        k, v = it.split('=', 1)
        try:
            out[k] = json.loads(v)
        except json.JSONDecodeError:
            out[k] = v
    return out


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):    # Vietnamese messages must not crash a cp1252 console
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(prog='astrostudio', description='SkyRadar Astro Studio engine v0.2')
    sub = ap.add_subparsers(dest='cmd', required=True)
    g = sub.add_parser('gui')
    g.add_argument('dir', nargs='?', help='project to open')
    g.add_argument('--run', action='store_true', help='start "Run all" as soon as the project opens')
    t = sub.add_parser('tools')
    t.add_argument('--set', nargs='*', default=[])
    n = sub.add_parser('new')
    n.add_argument('dir')
    n.add_argument('--name')
    n.add_argument('--camera', nargs='*', metavar='LIGHTS', help='camera RAW lights: folders and/or files (main path)')
    n.add_argument('--pano', nargs='*', metavar='LIGHTS', help='RAW frames of a Milky Way panorama from a fixed tripod')
    n.add_argument('--trails', nargs='*', metavar='LIGHTS', help='RAW frames shot in a row from a fixed tripod: star trails')
    n.add_argument('--timelapse', nargs='*', metavar='LIGHTS', help='RAW or JPG/TIF sequence -> MP4 timelapse video')
    n.add_argument('--darks', nargs='*')
    n.add_argument('--flats', nargs='*')
    n.add_argument('--bias', nargs='*')
    n.add_argument('--darkflats', nargs='*')
    n.add_argument('--target', help='object name or catalogue id, e.g. M42, "Andromeda", "NGC 7000"')
    n.add_argument('--pixelsize', type=float, help='pixel size in µm (known cameras are filled in automatically)')
    n.add_argument('--dwarf', nargs='*')
    n.add_argument('--calib')
    n.add_argument('--linear')
    n.add_argument('--milkyway', metavar='PICTURE', help='one wide picture of the Milky Way with land in it')
    n.add_argument('--focal', type=float, help='with --milkyway: focal length in mm, if the file does not tell')
    n.add_argument('--stacks', nargs='*')
    n.add_argument('--align', choices=['wcs'], help='--stacks from any camera / night: match them by plate solve')
    n.add_argument('--frame', choices=['auto', 'ref', 'mosaic', 'union'], help='with --align wcs: "auto" tells from the '
                   'plate solves, "ref" (default) keeps the reference stack\'s frame, "mosaic" joins fields side by side')
    n.add_argument('--mosaic', action='store_true', help='with --camera: the lights show several fields; stack each, then join')
    n.add_argument('--ref', type=int, help='with --align wcs: index of the stack that sets frame and colour '
                   '(default: the one covering the most sky)')
    n.add_argument('--pipeline')
    n.add_argument('--sensor')
    n.add_argument('--filter')
    n.add_argument('--flatten', action=argparse.BooleanOptionalAction, default=None,
                   help='curved sky removal after star removal (default: on for --camera without --flats)')
    n.add_argument('--bge', default='subsky', choices=['subsky', 'astro', 'dust'],
                   help="gradient removal: dust (slope and lens alone, after star removal: keeps wide faint dust), subsky (polynomial), astro (Astro Studio's own: finds the object, "
                        "removes curved gradients and vignetting)")
    n.add_argument('--preset', default=presets.DEFAULT, choices=sorted(presets.FINISH) + ['milkyway'],
                   help='with --camera: milkyway = the Milky Way above a landscape (one picture, not a pano)')
    n.add_argument('--force', action='store_true')
    r = sub.add_parser('run')
    r.add_argument('dir')
    r.add_argument('--from', dest='start')
    r.add_argument('--until')
    r.add_argument('--force', action='store_true')
    s = sub.add_parser('status')
    s.add_argument('dir')
    x = sub.add_parser('export-stack')
    x.add_argument('dir')
    st = sub.add_parser('set')
    st.add_argument('dir')
    st.add_argument('stage')
    st.add_argument('pairs', nargs='+')
    f = sub.add_parser('finish')
    f.add_argument('dir')
    f.add_argument('pairs', nargs='*')
    a = ap.parse_args(argv)

    if a.cmd == 'gui':
        from .gui.app import main as gui_main
        return gui_main([sys.argv[0]] + ([a.dir] if a.dir else []), run=a.run)

    if a.cmd == 'tools':
        cfg = tools.load()
        if a.set:
            cfg.update(_kv(a.set) if all('=' in x for x in a.set) else {})
            tools.save(cfg)
        for k, v, ok, note in tools.check(cfg):
            print(f"{'OK ' if ok else '-- '} {k:24s} {v or ''} {note}")
        print(f'config: {tools.CONFIG_FILE}')
        return 0

    if a.cmd == 'new':
        name = a.name or Path(a.dir).name
        if a.pipeline:
            pl = json.loads(Path(a.pipeline).read_text(encoding='utf-8'))
        elif a.camera:
            pl = presets.template('camera', lights=a.camera, darks=a.darks, flats=a.flats, bias=a.bias,
                                  darkflats=a.darkflats, target=a.target, pixelsize=a.pixelsize, sensor=a.sensor,
                                  bge=a.bge, preset=a.preset, flatten=a.flatten, mosaic=a.mosaic)
        elif a.trails:
            pl = presets.template('trails', lights=a.trails, darks=a.darks, flats=a.flats, pixelsize=a.pixelsize, focal=a.focal)
        elif a.timelapse:
            pl = presets.template('timelapse', lights=a.timelapse, darks=a.darks, flats=a.flats, pixelsize=a.pixelsize, focal=a.focal)
        elif a.pano:
            pl = presets.template('pano', lights=a.pano, pixelsize=a.pixelsize)
        elif a.milkyway:
            pl = presets.template('milkyway', linear=a.milkyway, meta={k: v for k, v in (('focal', a.focal),
                                                                                         ('pixelsize', a.pixelsize)) if v})
        elif a.dwarf:
            if not a.calib:
                ap.error('--dwarf needs --calib')
            pl = presets.template('dwarf', sessions=a.dwarf, calib_dir=a.calib, bge=a.bge, preset=a.preset)
        elif a.stacks:
            extra = {'meta': {'target': a.target}} if a.target else {}
            if a.align:
                extra.update(align=a.align, frame=a.frame, ref=a.ref)
            pl = presets.template('stacks', stacks=a.stacks, sensor=a.sensor, spcc_filter=a.filter, bge=a.bge,
                                  preset=a.preset, **extra)
        elif a.linear:
            pl = presets.template('linear', linear=a.linear, sensor=a.sensor, spcc_filter=a.filter, bge=a.bge,
                                  preset=a.preset)
            info = scan.fits_info(a.linear) if Path(a.linear).suffix.lower() in scan.FITS_EXT else None
            if info and scan.needs_flatten(info):
                presets.set_flatten(pl, True)
        else:
            ap.error('give --camera, --pano, --trails, --timelapse, --milkyway, --dwarf, --stacks, --linear or --pipeline')
        if a.flatten is not None:
            presets.set_flatten(pl, a.flatten)
        p = Project.create(a.dir, name, pl, overwrite=a.force)
        print(f'created {p.file} with {len(pl)} stages')
        return 0

    p = Project(a.dir)
    if a.cmd == 'run':
        from .winjob import kill_children_with_me
        kill_children_with_me()          # Stop / crash / closed window also ends its helpers
        return 0 if p.run(a.start, a.until, a.force) else 1
    if a.cmd == 'status':
        for sid, s, sec, err in p.status():
            print(f'{sid:18s} {s:7s} {str(sec):>8s}  {err}')
        return 0
    if a.cmd == 'export-stack':
        from . import stackfile
        print('\n'.join(stackfile.export(p)))
        p.save()
        return 0
    if a.cmd == 'set':
        for k, v in _kv(a.pairs).items():
            p.set_param(a.stage, k, v)
        print('ok; stages from', a.stage, 'will re-run')
        return 0
    if a.cmd == 'finish':
        st = next(x['stage'] for x in p.data['pipeline'] if x['stage'] in ('finish', 'pano_finish', 'mw_finish', 'mw_layers', 'trails_finish', 'timelapse_finish'))
        for k, v in _kv(a.pairs).items():
            p.set_param(st, k, v)
        return 0 if p.run(start=st) else 1
    return 1


if __name__ == '__main__':
    sys.exit(main())

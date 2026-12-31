"""Finishing presets (values the user approved) and pipeline templates."""
import copy
from pathlib import Path

# new projects: weigh thin stack borders by their real depth and crop them away
COMBINE = {'edge_depth': True, 'coverage': 0.65}

# noise reduction, sharpening (detail.py) and star removal (starless.py) of our own. Projects made with Cosmic Clarity and StarNet2,
# which the owner had taken out of the app 2026-12-22, have no such key: see modernise
STARLESS = {'method': 'own'}
OWN_STEPS = ('denoise', 'sharpen', 'starnet')

COOL_SKY = [1.04, 0.97, 1.18]    # user taste: bright, cool blue-magenta sky

FINISH = {
    # approved Orion (Nikon D600): emission nebula, bright cool sky, big stars kept
    'nebula': {'neb_k': 0.25, 'star_k': 0.08, 'sat': 1.9, 'star_scale': 0.9, 'small_keep': 0.3,
               'bg_keep': 0.45, 'tint': COOL_SKY},
    # approved M31 (Dwarf 3): galaxy, local contrast for dust lanes, core HDR
    'galaxy': {'neb_k': 0.32, 'star_k': 0.08, 'sat': 3.2, 'star_scale': 0.9, 'small_keep': 0.3,
               'bg_keep': 0.45, 'tint': COOL_SKY, 'flatten': False, 'mask_blur': 30, 'mask_pow': 2.5,
               'lc': 1.0, 'lc_sigma': 20, 'hdr': 0.5, 'gal_neutral': 0.7, 'lc_presmooth': 2.5,
               'sky_target': 0.17, 'chroma_in': 4,
               # Ha sliders: compare with the galaxy's own light (yellow core), so only HII knots count as Ha.
               # Read only when a Ha / RGB slider moves, so the approved look is untouched.
               'ha_local': True},
    # after the owner's hand-finished M42 (2026-12-19): dark smooth sky, deep colour (cleanlook.py)
    'clean': {'look': 'clean', 'neb_k': 0.20, 'star_k': 0.10, 'sat': 1.0, 'star_scale': 1.0, 'small_keep': 0.45,
              'bg_keep': 0.25, 'tint': [1.0, 1.0, 1.0]},
}

# the look of every new project (the owner dropped the choice 2026-12-22; the other two stay for older projects). Saved projects name their
# own preset; one without a name is older and means 'nebula'.
DEFAULT = 'clean'


# finishing values that suit a flattened sky: its noise is tiny, so the normal black point would clip dark clouds
FLAT_SKY_FINISH = {'black_sigma': 8, 'faint_smooth': 0.8, 'bg_smooth': 0.5, 'sky_target': 0.17}


def set_flatten(pipeline, on):
    """Add or remove the 'flatten_bg' step (curved sky removal for data without flats), in place. Nothing to do for the 'dust' way: it
    takes the dark corners along, and a surface that bends would eat what it kept."""
    names = [s['stage'] for s in pipeline]
    if keeps_dust(pipeline):
        return pipeline
    if on == ('flatten_bg' in names) or 'finish' not in names or 'starnet' not in names:
        return pipeline
    fin = pipeline[names.index('finish')].setdefault('params', {})
    if on:
        # lens: the colour of the lens goes first (stages.st_flatten_bg). keep_light tells a project made since 2026-12-31: older ones stay
        pipeline.insert(names.index('starnet') + 1, {'stage': 'flatten_bg', 'params': {'lens': True} if fin.get('keep_light') else {}})
        for k, v in FLAT_SKY_FINISH.items() if fin.get('preset') != 'clean' else ():      # that look measures the noise itself
            fin.setdefault(k, v)
    else:
        pipeline.pop(names.index('flatten_bg'))
        for k, v in FLAT_SKY_FINISH.items():
            if fin.get(k) == v:
                fin.pop(k)
    return pipeline


def keeps_dust(pipeline):
    return any(s['stage'] == 'bge' and s.get('params', {}).get('method') == 'dust' for s in pipeline)


def set_ground(pipeline, method, flat=False, **params):
    """How the background is taken off, in place. method: 'subsky', 'astro' (params: theirs), or 'dust': slope and lens alone, measured
    once the stars are out (background.low). flat: the curved 'flatten_bg' after the first two"""
    at = {s['stage']: s.setdefault('params', {}) for s in pipeline}
    dust, was = method == 'dust', keeps_dust(pipeline)
    at['bge'].clear()
    at['bge'].update(method=method, **({'glow': True, **params} if method == 'astro' else params))
    if dust and 'starnet' in at and 'finish' in at:
        pipeline[:] = [s for s in pipeline if s['stage'] != 'flatten_bg']
        pipeline.insert([s['stage'] for s in pipeline].index('starnet') + 1, {'stage': 'flatten_bg', 'params': {'method': 'dust'}})
        at['finish']['flatten'] = False          # its own levelling of the sky would take faint dust along as well
        return pipeline
    if was:
        pipeline[:] = [s for s in pipeline if s['stage'] != 'flatten_bg']
        at.get('finish', {}).pop('flatten', None)
    return set_flatten(pipeline, flat)


def modernise(pipeline, stages=OWN_STEPS):
    """Steps made for Cosmic Clarity or StarNet2 become ours, in place; switched-off ones stay off. Noise reduction now comes
    before sharpening."""
    for s in pipeline:
        q = s.get('params', {})
        if s['stage'] in stages and q.get('method') != 'own':
            s['params'] = {**STARLESS, **({'off': True} if q.get('off') else {})}
    names = [s['stage'] for s in pipeline]
    for i in range(len(names) - 1):
        if names[i:i + 2] == ['sharpen', 'denoise'] and 'denoise' in stages:
            pipeline[i], pipeline[i + 1] = pipeline[i + 1], pipeline[i]
    return pipeline


def sky_uneven(pipeline, art):
    """the plane took the gradient off, yet the sky still changes colour from corner to corner (background.uneven). The app then
    advises the way 'astro': a project that takes the sky off that way already is not told to change to it"""
    left = (art or {}).get('sky_left')
    plane = any(s['stage'] == 'bge' and s.get('params', {}).get('method') == 'subsky' for s in pipeline)
    return plane and bool(left) and left[1] > 6 and not any(s['stage'] == 'flatten_bg' for s in pipeline)


def linear_chain(bge='subsky', sensor=None, spcc_filter=None, preset=DEFAULT):
    # real colours (colour.py); older projects have no key and stay as they are. grain: the rim of a wide galaxy is not left green
    spcc = {'colour': True, 'fringe': True, 'grain': True}
    if sensor:
        spcc['sensor'] = sensor
    if spcc_filter:
        spcc['filter'] = spcc_filter
    pl = [
        {'stage': 'bge', 'params': {'method': bge, **({'glow': True} if bge == 'astro' else {})}},
        {'stage': 'solve', 'params': {}},
        {'stage': 'spcc', 'params': spcc},
        {'stage': 'denoise', 'params': dict(STARLESS)},
        {'stage': 'sharpen', 'params': dict(STARLESS)},
        {'stage': 'starnet', 'params': {**STARLESS, 'nuclei': True, 'even': True}},
        # plates: hydrogen.py helps the Ha sliders; keep_light: halos, dust and star clouds are no noise (cleanlook.py);
        # local_tone: tone.py
        {'stage': 'finish', 'params': {'preset': preset, 'plates': 2, 'keep_light': True, 'local_tone': True}},
        {'stage': 'export', 'params': {'name': 'final'}},
    ]
    return set_ground(pl, bge) if bge == 'dust' else pl


# sharpening of the stars only ('nebula': 0): the picture is to come out as it was shot, contrast is for the sliders (AGENTS.md 0.1)
MW_TAIL = [{'stage': 'mw_split', 'params': {}}, {'stage': 'denoise', 'params': dict(STARLESS)},
           {'stage': 'sharpen', 'params': {**STARLESS, 'nebula': 0, 'sky_only': True}}, {'stage': 'starnet', 'params': {**STARLESS, 'even': True}},
           {'stage': 'mw_layers', 'params': {'mw_seen': 1.0, 'local_tone': 1.0}}, {'stage': 'export', 'params': {'name': 'final'}}]      # see mwlayers.CHOICES


def _mw_tail(source, flatten, lights=()):
    """source: the RAW file that tells the maker's colours, or True: the picture keeps the colours it has. ground: '' = the whole
    picture follows the stars; else the file with the land the user painted. flatten: no flats, so take off the lens's dark corners.
    walls: a wall or a tree nobody painted is no dark corner, see milkyway._one_sided.
    lights: RAW frames whose stars set the white balance of the sky; the land gets its own. Other files
    (TIF, JPG) keep the colours they have. own_band: see stages_milkyway.how_shown; see_through: see seethrough.py, 2 = with the join eased, 3 = also
    measured with the corners evened out, beams told from branches, 4 = also lamps under fog are no stars; sky_first: not located, so searched once more without the land; any_lens: see stages_milkyway.solve_wide; plates: the band and Ha helped by skyplates.py and hydrogen.py; True in projects made while Ha still went by a map, see Project.keys"""
    from .camera import RAW_EXT
    lights = [str(f) for f in lights if str(f).lower().endswith(RAW_EXT) or Path(f).is_dir()]
    tail = copy.deepcopy(MW_TAIL)
    tail[0]['params'] = {'ground': '', 'fringe': True, 'colour': source, 'own_band': True, 'see_through': 4, 'sky_first': True, 'any_lens': True, 'plates': 2, **({'flatten': True, 'walls': True} if flatten else {}),
                         **({'balance': lights} if lights else {})}
    return tail


def _few(lights):
    """first, middle and last frame: enough stars to measure"""
    return [lights[i] for i in sorted({0, len(lights) // 2, len(lights) - 1})]


def keep_land(pipeline, name):
    """The land the user painted: file name inside the project folder, '' = none, the whole picture follows the stars.
    A project made before this choice existed becomes a new one: nothing guessed, brightness as shot, colours from the camera's numbers and the stars."""
    at = {s['stage']: s.setdefault('params', {}) for s in pipeline}
    old = at['mw_split']
    if 'ground' not in old:
        new = _mw_tail(old.get('colour') or True, bool(old.get('flatten')), [old['colour']] if isinstance(old.get('colour'), str) else ())[0]['params']
        old.clear()
        old.update(new)
        if 'stack_camera' in at:
            at['stack_camera']['guess_land'] = False
    old['ground'] = name


def _orient(files):
    """a camera held upright or upside down: the stack is turned to match (new projects only, so old caches stay)"""
    from .camera import orientation
    try:
        o = orientation(files)
    except OSError:
        o = None
    return {'orient': o} if o else {}


def template(kind, **kw):
    """kind: camera (DSLR/mirrorless RAW, the main path) | pano (Milky Way panorama) | trails (star trails) | dwarf (raw Dwarf 3 sessions) | stacks (batch stacks) | linear (one stacked FITS) |
    milkyway (one picture of the Milky Way above a landscape)."""
    preset = kw.get('preset', DEFAULT)
    if kind == 'dwarf':
        head = [{'stage': 'stack_dwarf', 'params': {'sessions': kw['sessions'], 'calib_dir': kw['calib_dir'], 'lean': 2}},
                {'stage': 'combine', 'params': dict(COMBINE)}]
        return head + linear_chain(kw.get('bge', 'subsky'), preset=preset)
    if kind == 'camera':
        sp = {k: kw[k] for k in ('lights', 'darks', 'flats', 'bias', 'darkflats', 'target', 'ra', 'dec', 'pixelsize',
                                 'focal', 'camera', 'sensor') if kw.get(k) not in (None, '', [])}
        sp.update(_orient(kw['lights']))
        sp['file_black'] = True                  # the black level of the file itself, not one number for the maker (camera.raw_black)
        if preset == 'milkyway':                 # the Milky Way above a landscape: the stack goes to mw_split
            sp['land'] = True                    # and the same frames stacked as shot, for a sharp land
            sp['lens_align'] = True              # stars followed with the bend of the lens (lens.py)
            sp['one_lens'] = True                # and one bend for all of them: right in dark corners too
            sp['land_mean'] = True               # a plain mean of them: drifting cloud stays smooth
            sp['lamps_out'] = 2                  # but a torch or a car stays out of it, where and when it shone (flashes.py); 2: grain is no lamp
            sp['guess_land'] = False             # the user paints the land, the app does not look for it
            sp['as_shot'] = True                 # the light of the frames kept: black level off, 1 = a burnt pixel
            sp['below_black'] = True             # and its darkest land: noise below 0 is not cut off when the dark is taken off
            # no edge depth: the land hidden for the star alignment and lit cloud fool it; the land stack fills the land
            tail = _mw_tail(str(kw['lights'][0]), not sp.get('flats'), _few(kw['lights']))
            return [{'stage': 'stack_camera', 'params': sp}, {'stage': 'combine', 'params': dict(COMBINE, edge_depth=False, dark_land=True)}] + tail
        sp['lean'] = 2                           # frames turned or moved against each other: skies levelled, edges faded (ownstack.level_out); 2: a wall in some of them is no sky
        sp['check_frames'] = True                # names frames with a lamp or a lit band in them; changes no pixel
        if kw.get('skip'):
            sp['skip'] = list(kw['skip'])
        comb = dict(COMBINE, counted=True)       # how many frames reach a place is counted (frames.count_cover), not guessed from the noise
        if kw.get('mosaic'):                     # several fields: a stack for each, joined by plate solve (mosaic.py)
            sp['mosaic'] = True
            comb.update(align='wcs', frame='auto', **({} if sp.get('flats') else {'level_sky': True}))
        pl = [{'stage': 'stack_camera', 'params': sp}, {'stage': 'combine', 'params': comb}] + \
            linear_chain(kw.get('bge', 'subsky'), preset=preset)
        next(s for s in pl if s['stage'] == 'spcc')['params']['colour'] = str(kw['lights'][0])      # its camera's real colours
        auto = not sp.get('flats')               # no flats: vignetting stays in the stack, so flatten the sky
        return set_flatten(pl, auto if kw.get('flatten') is None else bool(kw['flatten']))
    if kind == 'pano':                           # fixed-tripod Milky Way panorama, RAW frames
        sp = {k: kw[k] for k in ('lights', 'pixelsize', 'focal') if kw.get(k) not in (None, '', [])}
        return [{'stage': 'pano_align', 'params': {**sp, 'as_shot': True, 'file_black': True, 'faint': True}}, {'stage': 'pano_view', 'params': {'as_shot': True, 'plates': 2}}, *copy.deepcopy(MW_TAIL[1:])]
    if kind == 'trails':                         # star trails: one direction, many frames in a row
        sp = {k: kw[k] for k in ('lights', 'darks', 'flats', 'pixelsize', 'focal', 'skip') if kw.get(k) not in (None, '', [])}
        # fringe: red and cyan sides of the trails closed; as_shot: colours and light as the camera shot them; upright: portrait frames turned first;
        # by_stars: the sky is where stars went by, so a beam or a branch above the horizon is land too (skymask.py);
        # plain: the trails are the brightest moments as shot, lamps left out block by block (flashes.py); file_black: see camera.raw_black
        sp.update(fringe=True, as_shot=True, upright=True, by_stars=True, plain=True, file_black=True)
        if kw.get('clean') is False:             # keep aircraft and satellites
            sp['clean'] = False
        return [{'stage': 'star_trails', 'params': sp}, {'stage': 'trails_finish', 'params': {}}, {'stage': 'export', 'params': {'name': 'final'}}]
    if kind == 'timelapse':                      # timelapse video (RAW or JPG/TIF sequence -> MP4)
        sp = {k: kw[k] for k in ('lights', 'darks', 'flats', 'pixelsize', 'focal', 'skip') if kw.get(k) not in (None, '', [])}
        sp.update(fringe=True, as_shot=True, by_stars=True, file_black=True)
        return [{'stage': 'timelapse_prep', 'params': sp}, {'stage': 'timelapse_finish', 'params': {}},
                {'stage': 'timelapse_export', 'params': {'name': 'timelapse'}}]
    if kind in ('milkyway', 'linear'):
        load = {'linear': kw['linear'], 'meta': kw.get('meta', {}), **_orient([kw['linear']])}
    if kind == 'milkyway':
        return [{'stage': 'load', 'params': load}] + _mw_tail(True, False)
    if kind == 'stacks':
        comb = dict(COMBINE)
        if kw.get('align'):                     # 'wcs': stacks from any camera / night, matched by plate solve
            comb.update({k: kw[k] for k in ('align', 'frame', 'ref', 'scale', 'level_sky') if kw.get(k) is not None})
            comb.pop('coverage', None)          # that mode crops to the reference frame or to the mosaic instead
        return [{'stage': 'load', 'params': {'stacks': kw['stacks'], 'meta': kw.get('meta', {})}},
                {'stage': 'combine', 'params': comb}] + linear_chain(kw.get('bge', 'subsky'), kw.get('sensor'),
                                                                   kw.get('spcc_filter'), preset)
    if kind == 'linear':
        return [{'stage': 'load', 'params': {**load, 'trim': True}}] + \
            linear_chain(kw.get('bge', 'subsky'), kw.get('sensor'), kw.get('spcc_filter'), preset)
    raise KeyError(kind)

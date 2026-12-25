"""Where numba keeps what it compiled: once per computer (about 10 s), in a folder the user may write; the app's own may be read-only"""
import os

from . import tools

os.environ.setdefault('NUMBA_CACHE_DIR', str(tools._LOCAL / 'AstroStudio' / 'numba'))

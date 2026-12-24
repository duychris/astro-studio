"""Where numba keeps what it compiled: once per computer (about 10 s), in a folder the user may write; the app's own may be read-only"""
import os
from pathlib import Path

os.environ.setdefault('NUMBA_CACHE_DIR', str(Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'AstroStudio' / 'numba'))

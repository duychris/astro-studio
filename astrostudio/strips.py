"""Work that looks at one pixel at a time, done on strips of the picture side by side: one per core, and small enough to stay in its
cache. The picture is the same to the bit; numpy alone uses one core."""
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np

CORES = max(1, min(8, os.cpu_count() or 1))
_pool = None


def strips(fn, x, n=CORES):
    """fn(x) for a picture H x W or H x W x 3. fn must not blur, nor measure anything over the picture (a mean, a median).
    fn must not call strips itself: the strips would wait for each other."""
    global _pool
    h = x.shape[0]
    if n < 2 or x.size < 200_000 or h < 8 * n:
        return fn(x)
    if _pool is None:
        _pool = ThreadPoolExecutor(CORES, thread_name_prefix='strip')
    cut = [h * i // n for i in range(n + 1)]
    return np.concatenate(list(_pool.map(lambda i: fn(x[cut[i]:cut[i + 1]]), range(n))))

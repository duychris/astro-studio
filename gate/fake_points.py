"""Stands in for the AI model in the tests of 'Khoanh cả vật': three discs round the point pressed on. Used by gui_areas, gui_land, gui_photos."""
import time
from pathlib import Path

import cv2
import numpy as np

from astrostudio import landai


class Fake:
    def __init__(self, file):
        self.file = file

    def look(self, rgb):
        assert rgb.shape == (landai.SIDE, landai.SIDE, 3)
        time.sleep(.2)

    def pieces_at(self, x, y, size):
        w, h = size
        return [(s, cv2.circle(np.zeros((h, w), np.uint8), (int(x * w), int(y * h)), int(r * w), 255, -1)) for s, r in ((.5, .03), (.9, .1), (.6, .2))]


ITEM = type('I', (), {'installed': True, 'path': Path(__file__), 'size': 1, 'fetched': 1, 'part': Path('x'), 'name': 'x'})()


def install(models=None):
    """before the window is made; models: the list of a window that is open already"""
    landai.Sam = Fake
    landai.find_sky = lambda *_: None
    m = landai.models()[0]
    m = landai.Model(m.key, m.name, m.by, m.licence, m.page, ITEM)
    landai.models = lambda: [m]
    if models is not None:
        models.all[0].item = ITEM
        models.changed.emit()

"""MP4 (H.264) encoding via FFmpeg piped raw RGB frames. No extra Python dependencies."""
import os
import shutil
import subprocess
from pathlib import Path

import numpy as np

from . import tools

RESOLUTIONS = ('720p', '1080p', '4k', 'orig')
ASPECTS = ('fill', 'tall', 'orig')
FPS_CHOICES = (24, 25, 30, 60)
QUALITIES = {'high': (16, 'medium'), 'normal': (19, 'medium'), 'web': (23, 'medium')}
_RES_BOX = {'720p': (1280, 720), '1080p': (1920, 1080), '4k': (3840, 2160)}


def find_ffmpeg(cfg=None):
    """Path to ffmpeg executable from tools config (or PATH), else None."""
    c = (cfg if cfg is not None else tools.load()).get('ffmpeg')
    if c:
        if os.path.isabs(str(c)):
            p = Path(c)
            if p.is_file():
                return p
        else:
            w = shutil.which(str(c))
            if w:
                return Path(w)
    w = shutil.which('ffmpeg')
    return Path(w) if w else None


def _even(n):
    return max(2, int(round(n / 2.0)) * 2)


def target_size(src_w, src_h, res='1080p', aspect='fill'):
    """-> (width, height) both even (required by H.264 yuv420p)."""
    src_w, src_h = max(2, int(src_w)), max(2, int(src_h))
    if aspect == 'tall':                         # upright 9:16 for phones, cut out of a picture of any shape
        if res in _RES_BOX:
            return _RES_BOX[res][::-1]
        h = min(src_h, src_w * 16 / 9)
        return _even(h * 9 / 16), _even(h)
    if res == 'orig' or res not in _RES_BOX:
        return _even(src_w), _even(src_h)
    bw, bh = _RES_BOX[res]
    if aspect == 'fill':
        if src_h > src_w:
            return bh, bw
        return bw, bh
    # keep source aspect ratio, fit within target height (landscape) or width (portrait)
    if src_w >= src_h:
        h = bh
        w = h * src_w / src_h
        if w > bw * 1.15:
            w = bw
            h = w * src_h / src_w
    else:
        w = bh
        h = w * src_h / src_w
    return _even(w), _even(h)


# bits per pixel and frame, measured on exports of a Nikon D4 and a phone (2026-12-26): grain and star trails take most of it
RATE = {'high': 1.0, 'normal': .65, 'web': .3}


def estimate_bytes(n_frames, width, height, quality='normal', known=None):
    """-> (least, most) size of the MP4. Grain differs by the camera, so before the first export it is a wide range.
    known: {'quality', 'bppf'} of an earlier export of the same project, see rate.json: then both are the same number"""
    px = width * height * max(n_frames, 1) / 8
    rate = RATE.get(quality, RATE['normal'])
    try:
        size = int(px * float(known['bppf']) * rate / RATE[known['quality']])
        if size > 0:
            return size, size
    except (KeyError, TypeError, ValueError):
        pass
    return int(px * rate * .4), int(px * rate * 1.6)


class VideoWriter:
    """Context manager piping RGB frames to FFmpeg libx264 (yuv420p, +faststart).

    Written in the folder `work` and moved to its place at the end: stopping half way leaves an earlier video as it was, and nobody
    finds a file in the output folder that no player opens yet (without work: beside the target)."""

    def __init__(self, path, width, height, fps=30, quality='normal', ffmpeg=None, cfg=None, work=None):
        self.path = Path(path)
        self.part = Path(work or self.path.parent) / f'{self.path.stem}.part.mp4'     # becomes `path` only once it is whole
        self.width = _even(width)
        self.height = _even(height)
        self.fps = float(fps)
        self.quality = quality if quality in QUALITIES else 'normal'
        exe = Path(ffmpeg) if ffmpeg else find_ffmpeg(cfg)
        if not exe or not exe.is_file():
            raise RuntimeError('chưa tìm thấy FFmpeg để xuất video MP4: cài FFmpeg hoặc chỉ đường dẫn trong cấu hình công cụ')
        self.exe = exe
        self.proc = None
        self.frames = 0
        self._rng = np.random.default_rng(7)

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        crf, preset = QUALITIES[self.quality]
        cmd = [
            str(self.exe), '-y',
            '-hide_banner', '-loglevel', 'error',
            '-f', 'rawvideo', '-vcodec', 'rawvideo', '-pix_fmt', 'rgb24',
            '-s', f'{self.width}x{self.height}', '-r', f'{self.fps:g}',
            '-i', 'pipe:0',
            '-an',
            '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
            '-crf', str(crf), '-preset', preset,
            '-movflags', '+faststart',
            str(self.part),
        ]
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0) if os.name == 'nt' else 0
        self.proc = subprocess.Popen(
            cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            creationflags=flags,
        )
        return self

    def _why(self):
        """what FFmpeg said before it went"""
        try:
            code = self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            code = self.proc.wait(timeout=10)
        said = self.proc.stderr.read().decode('utf-8', errors='replace').strip() if self.proc.stderr else ''
        return said[-400:] or f'code {code}'

    def _drop_part(self):
        try:
            self.part.unlink(missing_ok=True)
        except OSError:
            pass

    def write(self, rgb):
        """rgb: H x W x 3 float32 [0,1] or uint8."""
        if self.proc is None or self.proc.stdin is None:
            raise RuntimeError('video writer is not open')
        if rgb.shape[1] != self.width or rgb.shape[0] != self.height:
            import cv2
            rgb = cv2.resize(rgb, (self.width, self.height), interpolation=cv2.INTER_AREA)
        if rgb.dtype == np.uint8:
            buf = np.ascontiguousarray(rgb)
        else:
            dither = (self._rng.random(rgb.shape, np.float32) - 0.5) / 255.0
            buf = np.ascontiguousarray(np.clip((rgb + dither) * 255.0 + 0.5, 0, 255).astype(np.uint8))
        try:
            self.proc.stdin.write(buf.tobytes())
        except OSError as e:                     # Windows reports the closed pipe as EINVAL, not as BrokenPipeError
            raise RuntimeError(f'FFmpeg dừng bất ngờ: {self._why()}') from e
        self.frames += 1

    def __exit__(self, exc_type, exc, tb):
        if self.proc is None:
            return False
        err = ''
        try:
            if self.proc.stdin:
                self.proc.stdin.close()
        except OSError:
            pass
        if exc_type is not None:
            self.proc.kill()
            self.proc.wait(timeout=10)
            if self.proc.stderr:
                self.proc.stderr.close()
            self._drop_part()
            return False
        if self.proc.stderr:
            err = self.proc.stderr.read().decode('utf-8', errors='replace').strip()
            self.proc.stderr.close()
        code = self.proc.wait()
        if code != 0:
            self._drop_part()
            raise RuntimeError(f'FFmpeg xuất video thất bại (mã {code}): {err[-400:]}')
        self._place()
        return False

    def _place(self):
        try:
            try:
                os.replace(self.part, self.path)
            except PermissionError:
                raise
            except OSError:                      # the output folder is on another drive: copied first, then put in place at once
                there = self.path.with_name(self.path.name + '.part')
                try:
                    shutil.copyfile(self.part, there)
                    os.replace(there, self.path)
                finally:
                    there.unlink(missing_ok=True)
                self._drop_part()
        except PermissionError as e:             # a player has the old video open: the new one took long to make, keep it
            k = 2
            while (new := self.path.with_name(f'{self.path.stem}_v{k}.mp4')).exists():
                k += 1
            shutil.move(self.part, new)
            raise RuntimeError(f'không thay được {self.path.name} vì tệp đang mở ở chương trình khác. '
                               f'Video mới nằm ở {new.name}') from e

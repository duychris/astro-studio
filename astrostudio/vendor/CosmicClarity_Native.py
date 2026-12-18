"""
# =============================================================================
# Cosmic Clarity for Siril
# =============================================================================
AI-powered sharpening, denoising, super resolution and star removal
for astrophotography images, running directly inside Siril.

Based on the Cosmic Clarity AI engines from SetiAstro Suite Pro.
Original engine code and models © SetiAstro.

Siril adaptation © Adrian Knagg-Baugh 2026.

Script version: 1.3.0
=====================
1.0.0: Original release
1.0.1: Update to use a mirror of the required model files at huggingface.co
       (the original google drive link got absolutely hammered and it's not fair
       on SetiAstro to hammer his file to the point of unavailability)
1.1.0: Add support for new AI4 versions of Darkstar, Super-resolution and
       Satellite Removal functions and add support for onnxruntime to improve
       acceleration for AMD GPU users on Windows.
       Add persistent settings, visual status of which models are available and
       the ability to set the models directory so you can use an existing
       SetiAstroSuite Pro installation models directory.
1.1.1: Fix some bugs in the new models. Everything works now, however there may
       still be an issue that the onnxruntime models are not running as fast as
       they should. This is still under investigation.
1.2.0: Add Walking Noise denoising model variant (deep_denoise_*_AI4_1w).
       Model variant is now selected via a combo box (Full / Lite / Walking Noise)
       in the Denoise tab, and via --walking on the CLI.
       Fix a bug in handling tile padding that affected ONNX models with certain
       image sizes.
1.3.0: Add optional support for Cosmic Clarity 5 (AI5), contributed by Franklin
       Marek (SetiAstro). Sharpen, Denoise, Super-resolution and Star Removal
       can use the AI5 models (AI model box above the tabs, --ai-version AI5 on
       the CLI), and there is a new Dust and Donut Remover (AI5 only, beta).
       AI4 is unchanged and stays the default. The AI5 engine section at the
       end of the file is SetiAstroSuite Pro's own AI5 code, so the results
       are the same in both programs. AI5 runs on the PyTorch and ONNX Runtime
       that sirilpy installs, like AI4: PyTorch on CUDA (NVIDIA, or AMD with
       ROCm), MPS (Apple Silicon) or XPU (Intel); where PyTorch has no GPU, ONNX
       Runtime on its GPU provider (DirectML, CUDA, ROCm / MIGraphX, OpenVINO);
       else the CPU.
       The torch device and the ONNX Runtime providers are now asked of
       sirilpy's TorchHelper and ONNXHelper, for AI4 too; AI4 converts between
       numpy and torch through DLPack (numpy 2 with torch 2.2 on Intel Macs).
       AI4 and AI5 share the tiling, border and stitching code and the NAFNet
       blocks. On MPS, AI5 checks each model's first tile against the CPU; if
       that check or the run fails there, the run starts again on the CPU and
       MPS stays off for the session. AI5 model downloads try a GitHub release
       first, then the Backblaze mirrors.
       AI4 changes, to match SetiAstroSuite Pro: Star Removal runs SASpro's own
       Dark Star code, with its Processing path option (Hybrid, the default,
       Color only or Mono per channel; --darkstar-path on the CLI). The
       temporary stretch is limited where it would push more than 1 % of the
       image above 0.9 (a full-disc Moon or Sun came out up to 20 % brighter
       after Sharpen); other images are unchanged.
       Fix: the stars-only layer from the CLI raised NameError.

SPDX-License-Identifier: GPL-3.0-or-later

This script provides the ability to inference the Cosmic Clarity models without
requiring a SetiAstroSuite Pro installation plus an additional python venv
(separate to the Siril one and required to be python-3.12) for SetiAstroSuite
which also has all the GPU libraries installed. This may save over a gigabyte of
storage.

NOTE: Although this script is based on original inferencing code written for
SetiAstroSuite Pro, it is not written by the author of that software. Bugs
MUST be reported to https://gitlab.com/free-astro/siril-scripts, not to
SetiAstro.

NOTE on Cosmic Clarity 5 (AI5): the AI4 models are free. The Cosmic Clarity 5
models are proprietary, are sold separately by SetiAstro
(https://www.setiastro.com/cosmic-clarity-ai5) and need a personal licence key.
AI4 stays free, and nothing in this script needs a licence unless AI5 is chosen.

Usage (GUI):  Run from Siril's Script menu with an image loaded.
Usage (CLI):  pyscript CosmicClarity_Native.py --mode sharpen --stellar-amount 0.6
              pyscript CosmicClarity_Native --help
              pyscript CosmicClarity_Native.py --mode sharpen --ai-version AI5
              pyscript CosmicClarity_Native.py --mode licence --key-file key.txt
=============================================================================
"""

import sirilpy as s

# ---------------------------------------------------------------------------
# Runtime package bootstrap  (must come before any other imports)
# ---------------------------------------------------------------------------
s.ensure_installed("PyQt6", "requests", "astropy")

try:
    s.ensure_installed("sep")
except Exception:
    pass

# Cosmic Clarity 5 (AI5, optional) uses three more packages. A failure here must
# never stop AI4: AI5 then says what is missing when it is chosen.
try:
    s.ensure_installed("cryptography", "scipy", "opencv-python")
except Exception:
    pass

_th = s.TorchHelper()
_th.ensure_torch()

# torchvision is normally installed alongside PyTorch by ensure_torch() or the
# GPU_Manager.py script.
# It is only required for satellite trail removal, where it provides the
# ResNet18 and MobileNetV2 backbone architectures used by the two trail-detection
# classifiers (BinaryClassificationCNN / BinaryClassificationCNN2).
# The NAFNet removal network (SatelliteRemoverCNN) does not need it.
import importlib.util as _ilu
_HAS_TORCHVISION = _ilu.find_spec("torchvision") is not None

# ---------------------------------------------------------------------------
# Standard library
# ---------------------------------------------------------------------------
import os, sys, math, time, shutil, zipfile, tempfile, traceback, platform
import argparse, atexit
from contextlib import nullcontext
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional
import json, threading, types               # Cosmic Clarity 5 (AI5) sections
from contextlib import contextmanager

# ---------------------------------------------------------------------------
# Third-party
# ---------------------------------------------------------------------------
import numpy as np
import torch
import torch.nn as nn
from torch.nn import functional as F
from astropy.io import fits

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QSlider, QCheckBox, QComboBox, QGroupBox,
    QTabWidget, QProgressBar, QFrame, QMessageBox, QLineEdit,
    QSpinBox, QDoubleSpinBox, QDialog, QTextBrowser, QDialogButtonBox,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
# Cosmic Clarity 5 (AI5): the licence window and the AI4 / AI5 pages
from PyQt6.QtWidgets import QStackedWidget, QPlainTextEdit, QFileDialog, QSizePolicy
from PyQt6.QtCore import QTimer, QUrl
from PyQt6.QtGui import QDesktopServices, QFontDatabase, QGuiApplication

try:
    import sep as _sep
    _HAS_SEP = True
except ImportError:
    _HAS_SEP = False


# =============================================================================
# Constants
# =============================================================================

VERSION        = "1.3.0"

MODEL_FILES: dict[str, str] = {
    "sharpen_stellar":         "deep_sharp_stellar_AI4.pth",
    "sharpen_stellar_onnx":    "deep_sharp_stellar_AI4.onnx",
    "sharpen_nonstellar":      "deep_nonstellar_sharp_conditional_psf_AI4.pth",
    "sharpen_nonstellar_onnx": "deep_nonstellar_sharp_conditional_psf_AI4.onnx",
    "denoise_mono":            "deep_denoise_mono_AI4.pth",
    "denoise_mono_onnx":       "deep_denoise_mono_AI4.onnx",
    "denoise_color":           "deep_denoise_color_AI4.pth",
    "denoise_color_onnx":      "deep_denoise_color_AI4.onnx",
    "denoise_mono_lite":       "deep_denoise_mono_AI4_lite.pth",
    "denoise_mono_lite_onnx":  "deep_denoise_mono_AI4_lite.onnx",
    "denoise_color_lite":      "deep_denoise_color_AI4_lite.pth",
    "denoise_color_lite_onnx": "deep_denoise_color_AI4_lite.onnx",
    "denoise_mono_1w":         "deep_denoise_mono_AI4_1w.pth",
    "denoise_mono_1w_onnx":    "deep_denoise_mono_AI4_1w.onnx",
    "denoise_color_1w":        "deep_denoise_color_AI4_1w.pth",
    "denoise_color_1w_onnx":   "deep_denoise_color_AI4_1w.onnx",
    "superres_2x":             "superres_2x.pth",
    "superres_2x_onnx":        "superres_2x.onnx",
    "superres_3x":             "superres_3x.pth",
    "superres_3x_onnx":        "superres_3x.onnx",
    "superres_4x":             "superres_4x.pth",
    "superres_4x_onnx":        "superres_4x.onnx",
    "darkstar_mono":           "darkstar_mono_AI4.pt",    # was darkstar_v2.1.pth
    "darkstar_mono_onnx":      "darkstar_mono_AI4.onnx",
    "darkstar_color":          "darkstar_color_AI4.pt",   # was darkstar_v2.1c.pth
    "darkstar_color_onnx":     "darkstar_color_AI4.onnx",
    "sat_detect1":             "satellite_trail_detector_AI3.5.pth",
    "sat_detect2":             "satellite_trail_detector_mobilenetv2.5.pth",
    "sat_remove":              "satelliteRemovalAI4.pth", # was satelliteremovalAI3.5.pth
}

MODE_MODELS: dict[str, list[str]] = {
    "sharpen":      ["sharpen_stellar", "sharpen_nonstellar"],
    "denoise":      ["denoise_mono",     "denoise_color"],
    "denoise_lite": ["denoise_mono_lite", "denoise_color_lite"],
    "denoise_1w":   ["denoise_mono_1w",  "denoise_color_1w"],
    "superres":     ["superres_2x", "superres_3x", "superres_4x"],
    "darkstar":     ["darkstar_mono", "darkstar_color"],
    "satellite":    ["sat_detect1", "sat_detect2", "sat_remove"],
}

# =============================================================================
# Siril Interface
# =============================================================================

_SIRIL_IFACE: Optional[Any] = None

def set_siril_iface(iface) -> None:
    global _SIRIL_IFACE
    _SIRIL_IFACE = iface

# =============================================================================
# Models directory
# =============================================================================

_MODELS_DIR: Optional[Path] = None
_MODELS_DIR_IS_OVERRIDE: bool = False

def set_models_dir_override(path: Optional[Path]) -> None:
    """
    Point the script at an existing models directory (e.g. a SASpro installation).
    Pass None to revert to the default Siril user-data location.
    Flushes the model cache so the next load picks up files from the new path.
    """
    global _MODELS_DIR, _MODELS_DIR_IS_OVERRIDE
    if path is None:
        _MODELS_DIR = None          # models_dir() will recompute the default
        _MODELS_DIR_IS_OVERRIDE = False
    else:
        _MODELS_DIR = Path(path)
        _MODELS_DIR_IS_OVERRIDE = True
    _MODEL_CACHE.clear()


def models_dir_override() -> Optional[Path]:
    """Return the active override path, or None if using the default."""
    return _MODELS_DIR if _MODELS_DIR_IS_OVERRIDE else None


def init_models_dir(siril_iface) -> Path:
    global _MODELS_DIR
    _MODELS_DIR = Path(siril_iface.get_siril_userdatadir()) / "cosmic_clarity"
    _MODELS_DIR.mkdir(parents=True, exist_ok=True)
    return _MODELS_DIR


def models_dir() -> Path:
    global _MODELS_DIR
    if _MODELS_DIR is not None:
        return _MODELS_DIR
    try:
        _si = s.SirilInterface()
        _si.connect()
        base = Path(_si.get_siril_userdatadir())
        _si.disconnect()
    except Exception:
        if sys.platform == "win32":
            base = Path(os.environ.get("LOCALAPPDATA",
                         str(Path.home() / "AppData" / "Local"))) / "siril"
        elif sys.platform == "darwin":
            base = Path.home() / "Library" / "Application Support" / "siril"
        else:
            xdg  = os.environ.get("XDG_DATA_HOME",
                                   str(Path.home() / ".local" / "share"))
            base = Path(xdg) / "siril"
    _MODELS_DIR = base / "cosmic_clarity"
    _MODELS_DIR.mkdir(parents=True, exist_ok=True)
    return _MODELS_DIR


def model_path(key: str) -> Path:
    return models_dir() / MODEL_FILES[key]


def models_installed(mode: str) -> bool:
    return all(model_path(k).exists() for k in MODE_MODELS.get(mode, []))


def any_models_installed() -> bool:
    return any(model_path(k).exists() for k in MODEL_FILES)


# =============================================================================
# Model download and installation
# =============================================================================

def _looks_like_html(data: bytes) -> bool:
    head = (data or b"").lstrip()[:256].lower()
    return head.startswith(b"<!doctype html") or b"<html" in head


def _parse_gdrive_confirm_form(html: str):
    import re
    m = re.search(r'<form[^>]+id="download-form"[^>]+action="([^"]+)"', html)
    if not m:
        return None, None
    action = m.group(1)
    params: dict[str, str] = {}
    for name, val in re.findall(
        r'<input[^>]+type="hidden"[^>]+name="([^"]+)"[^>]*value="([^"]*)"', html
    ):
        params[name] = val
    return action, params


HF_MODELS_URL = (
    "https://huggingface.co/ajekb78/cc_models_mirror/resolve/main/models.zip"
)


def download_models(
    dst: Path,
    *,
    progress_cb: Optional[Callable[[str], None]] = None,
    cancel_cb:   Optional[Callable[[], bool]]    = None,
) -> Path:
    """Download the Cosmic Clarity models zip from HuggingFace."""
    import requests

    tmp = dst.with_suffix(dst.suffix + ".part")
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.unlink(missing_ok=True)

    def log(msg: str) -> None:
        if progress_cb:
            progress_cb(msg)

    log("Connecting to HuggingFace…")
    with requests.Session() as sess:
        r = sess.get(HF_MODELS_URL, stream=True, timeout=60,
                     allow_redirects=True)
        r.raise_for_status()

        total  = int(r.headers.get("Content-Length") or 0)
        done   = 0
        t_last = time.time()

        with open(tmp, "wb") as fh:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                if cancel_cb and cancel_cb():
                    fh.close()
                    tmp.unlink(missing_ok=True)
                    raise RuntimeError("Download cancelled.")
                if not chunk:
                    continue
                fh.write(chunk)
                done += len(chunk)
                now = time.time()
                if now - t_last >= 0.5:
                    t_last = now
                    if total > 0:
                        log(f"Downloading… {done * 100 // total}%  "
                            f"({done // (1024*1024)} / {total // (1024*1024)} MB)")
                    else:
                        log(f"Downloading… {done // (1024*1024)} MB received")

    os.replace(str(tmp), str(dst))
    log("Download complete.")
    return dst

def install_models_zip(
    zip_path: Path,
    *,
    progress_cb: Optional[Callable[[str], None]] = None,
) -> None:
    dst    = models_dir()
    pid    = os.getpid()
    tmp_ex = Path(tempfile.gettempdir()) / f"cc_siril_extract_{pid}"
    tmp_st = Path(tempfile.gettempdir()) / f"cc_siril_stage_{pid}"

    def log(msg: str) -> None:
        if progress_cb:
            progress_cb(msg)

    shutil.rmtree(tmp_ex, ignore_errors=True)
    shutil.rmtree(tmp_st, ignore_errors=True)

    try:
        log("Extracting archive…")
        tmp_ex.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(str(zip_path), "r") as zf:
            zf.extractall(tmp_ex)

        root = tmp_ex
        kids = list(root.iterdir())
        if len(kids) == 1 and kids[0].is_dir():
            root = kids[0]

        if not any(p.suffix.lower() in (".pth", ".pt", ".onnx") for p in root.rglob("*")):
            raise RuntimeError(
                "The archive contains no model files. "
                "It may be corrupt or from the wrong source."
            )

        log(f"Installing models to: {dst}")
        shutil.copytree(root, tmp_st)

        dst.mkdir(parents=True, exist_ok=True)
        for item in dst.iterdir():
            if item.name == "ai5":
                continue   # the Cosmic Clarity 5 models: not part of this archive
            try:
                shutil.rmtree(item) if item.is_dir() else item.unlink()
            except Exception:
                pass

        for item in tmp_st.iterdir():
            target = dst / item.name
            if item.is_dir():
                shutil.copytree(item, target, dirs_exist_ok=True)
            else:
                shutil.copy2(item, target)

        log("Models installed successfully.")
    finally:
        shutil.rmtree(tmp_ex, ignore_errors=True)
        shutil.rmtree(tmp_st, ignore_errors=True)

def _safe_prune_list_onnx() -> tuple[list[Path], int]:
    """
    Return (removable, skipped) where removable are ONNX paths that have a
    Torch counterpart present, and skipped is the count that were omitted
    because no counterpart exists.
    """
    removable: list[Path] = []
    skipped = 0
    seen: set[Path] = set()
    for rows in _MODE_MODEL_INFO.values():
        for _, pth_key, onnx_key in rows:
            if not onnx_key or onnx_key not in MODEL_FILES:
                continue
            onnx_path = model_path(onnx_key)
            if onnx_path in seen or not onnx_path.exists():
                continue
            seen.add(onnx_path)
            pth_path = model_path(pth_key) if pth_key in MODEL_FILES else None
            if pth_path and pth_path.exists():
                removable.append(onnx_path)
            else:
                skipped += 1
    return removable, skipped


def _safe_prune_list_torch() -> tuple[list[Path], int]:
    """
    Return (removable, skipped) where removable are Torch paths that have an
    ONNX counterpart present, and skipped is the count that were omitted
    because no counterpart exists.
    """
    removable: list[Path] = []
    skipped = 0
    seen: set[Path] = set()
    for rows in _MODE_MODEL_INFO.values():
        for _, pth_key, onnx_key in rows:
            if pth_key not in MODEL_FILES:
                continue
            pth_path = model_path(pth_key)
            if pth_path in seen or not pth_path.exists():
                continue
            seen.add(pth_path)
            onnx_path = (model_path(onnx_key)
                         if onnx_key and onnx_key in MODEL_FILES else None)
            if onnx_path and onnx_path.exists():
                removable.append(pth_path)
            else:
                skipped += 1
    return removable, skipped


def _delete_files(
    files: list[Path],
    progress_cb: Optional[Callable[[str], None]] = None,
) -> int:
    removed = 0
    for f in files:
        try:
            f.unlink()
            removed += 1
            if progress_cb:
                progress_cb(f"Removed: {f.name}")
        except Exception as exc:
            if progress_cb:
                progress_cb(f"Error removing {f.name}: {exc}")
    return removed

def _orphaned_model_files(extension: str) -> list[Path]:
    """
    Return all files in the models directory with the given extension that are
    not referenced by any entry in MODEL_FILES (i.e. leftover from old versions).
    """
    known = {
        model_path(k).resolve()
        for k, v in MODEL_FILES.items()
        if v.endswith(extension)
    }
    return [
        f for f in models_dir().rglob(f"*{extension}")
        if f.resolve() not in known
    ]

def remove_onnx_models(
    progress_cb: Optional[Callable[[str], None]] = None,
) -> int:
    files, skipped = _safe_prune_list_onnx()
    orphans = _orphaned_model_files(".onnx")
    all_files = files + [f for f in orphans if f not in files]
    removed = _delete_files(all_files, progress_cb)
    if progress_cb:
        msg = f"Removed {removed} ONNX file(s)."
        if orphans:
            msg += f"  ({len(orphans)} obsolete file(s) included.)"
        if skipped:
            msg += (f"  {skipped} current file(s) skipped — "
                    "no Torch counterpart present.")
        progress_cb(msg)
    return removed


def remove_torch_models(
    progress_cb: Optional[Callable[[str], None]] = None,
) -> int:
    files, skipped = _safe_prune_list_torch()
    orphans = (
        _orphaned_model_files(".pth")
        + _orphaned_model_files(".pt")
    )
    all_files = files + [f for f in orphans if f not in files]
    removed = _delete_files(all_files, progress_cb)
    if progress_cb:
        msg = f"Removed {removed} Torch file(s)."
        if orphans:
            msg += f"  ({len(orphans)} obsolete file(s) included.)"
        if skipped:
            msg += (f"  {skipped} current file(s) skipped — "
                    "no ONNX counterpart present.")
        progress_cb(msg)
    return removed

def remove_obsolete_models(
    progress_cb: Optional[Callable[[str], None]] = None,
) -> int:
    orphans = (
        _orphaned_model_files(".pth")
        + _orphaned_model_files(".pt")
        + _orphaned_model_files(".onnx")
    )
    removed = _delete_files(orphans, progress_cb)
    if progress_cb:
        progress_cb(
            f"Removed {removed} obsolete file(s)."
            if removed else "No obsolete model files found."
        )
    return removed

# =============================================================================
# Device selection
# =============================================================================

_DEVICE_CACHE: dict = {}


def get_device(use_gpu: bool = True):
    """The torch device for a run, as sirilpy's TorchHelper chooses it for the torch that
    sirilpy installed: CUDA (NVIDIA, or AMD through ROCm), MPS (Apple Silicon), XPU (Intel),
    torch-directml, else the CPU. Asked once per setting: the helper prints its choice."""
    use_gpu = bool(use_gpu)
    if use_gpu not in _DEVICE_CACHE:
        dev = None
        try:
            dev = _th.get_torch_device(use_gpu)
        except Exception as exc:
            print(f"Could not choose a torch device ({exc}); using the CPU.")
        _DEVICE_CACHE[use_gpu] = dev if dev not in (None, False) else torch.device("cpu")
    return _DEVICE_CACHE[use_gpu]


def device_kind(device) -> str:
    """A short name for a device: cuda, mps, xpu, cpu, or dml for torch-directml (which
    reports itself as 'privateuseone')."""
    t = str(getattr(device, "type", None) or device).strip().lower()
    return "dml" if (t == "privateuseone" or t.startswith("directml")) else t


# numpy <-> torch through DLPack. torch.from_numpy() and Tensor.numpy() both fail with
# "Numpy is not available" where numpy 2.x meets torch 2.2.2 (the last torch for Intel Macs);
# DLPack does not depend on torch's numpy bridge. Copied from SetiAstroSuite Pro's
# runtime_torch, and used by the AI4 code and the AI5 engine alike.

def _np_to_torch(arr, device=None, dtype=None, torch=torch):
    a = np.ascontiguousarray(arr)
    try:
        t = torch.from_dlpack(a)              # numpy ndarrays expose __dlpack__ (numpy >= 1.22)
    except Exception:
        # buffer-protocol fallback (one copy, still bridge-free)
        t = torch.frombuffer(bytearray(a.astype(np.float32, copy=False).tobytes()),
                             dtype=torch.float32).reshape(a.shape)
    if dtype is not None:
        t = t.to(dtype)
    if device is not None:
        t = t.to(device)
    return t


def _torch_to_np(t) -> np.ndarray:
    return np.from_dlpack(t.detach().cpu().contiguous())


def _autocast(device):
    """An autocast context for the device, or a no-op: fp16 on CUDA with compute capability 8+,
    and on MPS. The same rule as the AI5 engine's darkstar_engine._autocast_context."""
    return _CC5.darkstar_engine._autocast_context(torch, device)

# =============================================================================
# ONNX Runtime helpers
# =============================================================================

def _get_ort():
    """Import onnxruntime if available, else return None."""
    try:
        import onnxruntime as ort
        return ort
    except ImportError:
        return None


_ORT_PROVIDERS: dict = {}


# The ONNX Runtime providers that run on a GPU (or Apple's Neural Engine). Others that
# onnxruntime may report are left out: TensorRT builds an engine for every new input shape
# (each edge tile), which costs far more than it saves (its CUDA provider is used instead), and
# the plain onnxruntime wheel's AzureExecutionProvider is a remote-inference stub, not a GPU.
_ORT_GPU_PROVIDERS = ("CUDAExecutionProvider", "ROCMExecutionProvider", "MIGraphXExecutionProvider",
                      "DmlExecutionProvider", "CoreMLExecutionProvider", "OpenVINOExecutionProvider")


def _ort_cuda_hidden() -> bool:
    """Windows, an NVIDIA driver, and CUDA_VISIBLE_DEVICES set: creating a DirectML session in that
    state was measured (SASpro, ONNX Runtime 1.23) to crash Python with an access violation, which
    nothing can catch. DirectML is then neither probed nor used."""
    if sys.platform != "win32" or not os.environ.get("CUDA_VISIBLE_DEVICES", "").strip():
        return False
    return os.path.exists(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                                       "System32", "nvcuda.dll"))


def _ort_providers(use_gpu: bool) -> list:
    """Ordered ONNX Runtime execution providers, as (name, options) pairs: the GPU ones that
    work on this computer, best first, then the CPU.

    Asked of sirilpy's ONNXHelper, which tests the providers of the installed onnxruntime once
    and caches the answer. If that fails (an older sirilpy, no 'onnx' package for its test), or
    when its DirectML probe could crash Python (_ort_cuda_hidden), the list is built from what
    onnxruntime says is available."""
    use_gpu = bool(use_gpu)
    if use_gpu in _ORT_PROVIDERS:
        return list(_ORT_PROVIDERS[use_gpu])
    ort = _get_ort()
    if ort is None:
        return []
    available = set(ort.get_available_providers())
    raw: list = []
    if use_gpu and not _ort_cuda_hidden():
        try:
            raw = list(s.ONNXHelper().get_execution_providers_ordered(ai_gpu_acceleration=True) or [])
        except Exception as exc:
            print(f"sirilpy could not list the ONNX Runtime providers ({exc}); "
                  "using onnxruntime's own list.")
    if use_gpu and not raw:
        raw = [p for p in _ORT_GPU_PROVIDERS if p in available
               and not (p == "DmlExecutionProvider" and _ort_cuda_hidden())]
    out = []
    for p in raw:
        name, opts = (p[0], dict(p[1] or {})) if isinstance(p, (tuple, list)) else (str(p), {})
        if name not in _ORT_GPU_PROVIDERS or name not in available:   # sirilpy's cache may be stale
            continue
        if name == "OpenVINOExecutionProvider" and "GPU" not in str(opts.get("device_type", "GPU")).upper():
            continue                       # OpenVINO on the CPU: the CPU provider below does that
        if all(name != n for n, _ in out): # a session takes each provider once
            out.append((name, opts))
    out.append(("CPUExecutionProvider", {}))
    _ORT_PROVIDERS[use_gpu] = out
    return list(out)


def _ort_session(path: Path, use_gpu: bool = False):
    ort = _get_ort()
    if ort is None:
        raise RuntimeError("onnxruntime is not installed.")

    providers = _ort_providers(use_gpu)
    first     = providers[0][0] if providers else ""

    so = ort.SessionOptions()
    so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    so.execution_mode           = ort.ExecutionMode.ORT_SEQUENTIAL
    so.enable_mem_pattern       = True
    so.enable_cpu_mem_arena     = True
    if first == "DmlExecutionProvider":
        so.enable_mem_pattern   = False   # DirectML does not support memory patterns
        so.intra_op_num_threads = 1
        so.inter_op_num_threads = 1
    else:
        so.intra_op_num_threads = 0   # all cores fine for CUDA / CPU
        so.inter_op_num_threads = 0

    if first == "CUDAExecutionProvider":
        cuda_opts = {
            "device_id":                    "0",
            "arena_extend_strategy":        "kNextPowerOfTwo",
            "cudnn_conv_algo_search":       "HEURISTIC",
            "do_copy_in_default_stream":    "0",
            "cudnn_conv_use_max_workspace": "1",
            "enable_cuda_graph":            "0",
        }
        providers = [(n, {**cuda_opts, **o} if n == "CUDAExecutionProvider" else o)
                     for n, o in providers]

    sess = ort.InferenceSession(str(path), sess_options=so,
                                providers=[n for n, _ in providers],
                                provider_options=[o for _, o in providers])

    # Warm-up: run one dummy inference so cuDNN benchmarks and caches
    # the convolution algorithms for the most common tile shape (512×512).
    # Without this the first real tile pays the benchmark cost and shows
    # as a spike in GPU utilisation.
    if first == "CUDAExecutionProvider":
        try:
            dummy_h, dummy_w = 512, 512
            for inp in sess.get_inputs():
                shp = inp.shape
                # Build a shape where dynamic dims use the dummy size
                concrete = [
                    (dummy_h if (d is None or str(d) in ("h", "H", "height", "?")) else
                     dummy_w if (d is None or str(d) in ("w", "W", "width"))  else
                     int(d))
                    for d in shp
                ]
                dummy = {inp.name: np.zeros(concrete, dtype=np.float32)}
            sess.run(None, dummy)
        except Exception:
            pass   # warm-up is best-effort

    return sess

def _ort_pick_io_names(session) -> tuple[str, Optional[str], str]:
    """
    Robustly identify (img_input_name, psf_input_name_or_None, output_name)
    from an ORT session by inspecting input ranks.
    """
    ins = session.get_inputs()
    out_name = session.get_outputs()[0].name
    img_name = psf_name = None
    for i in ins:
        rank = len(i.shape) if i.shape else 0
        if rank == 4:
            img_name = i.name
        elif rank in (1, 2):
            psf_name = i.name
    if img_name is None:
        img_name = ins[0].name
    if len(ins) == 1:
        psf_name = None
    elif psf_name is None and len(ins) > 1:
        psf_name = ins[1].name
    return img_name, psf_name, out_name

# =============================================================================
# Model architectures  (must exactly match the training definitions)
# =============================================================================

# --- Shared NAFNet building blocks -------------------------------------------

def _naf_block(ch: int) -> nn.Module:
    """One NAFNet block, from SetiAstroSuite Pro's Dark Star builder (the same layer names as the
    AI4 checkpoints use). Its channel attention pools with a plain mean instead of
    nn.AdaptiveAvgPool2d, which torch-directml handles badly; the result is the same."""
    return _darkstar_nafnet().NAFBlock(ch)


def _nafnet_body(width: int, enc_nums: tuple, dec_nums: tuple, mid_num: int) -> tuple:
    encoders, downs, decoders, ups = (
        nn.ModuleList(), nn.ModuleList(), nn.ModuleList(), nn.ModuleList()
    )
    ch = width
    for n in enc_nums:
        encoders.append(nn.Sequential(*[_naf_block(ch) for _ in range(n)]))
        downs.append(nn.Conv2d(ch, ch*2, 2, stride=2, bias=True))
        ch *= 2
    mid = nn.Sequential(*[_naf_block(ch) for _ in range(mid_num)])
    for n in dec_nums:
        ups.append(nn.Sequential(nn.Conv2d(ch, ch*2, 1, bias=True), nn.PixelShuffle(2)))
        ch //= 2
        decoders.append(nn.Sequential(*[_naf_block(ch) for _ in range(n)]))
    return encoders, downs, mid, decoders, ups


# --- Sharpening: stellar (RGB → RGB) -----------------------------------------

class NAFNetSharpen(nn.Module):
    def __init__(self, in_ch=3, out_ch=3, width=32,
                 enc_blk_nums=(2,4,6,8), dec_blk_nums=(2,2,2,2),
                 middle_blk_num=4, residual_out=True, clamp_out=False):
        super().__init__()
        self.intro   = nn.Conv2d(in_ch, width, 3, padding=1, bias=True)
        self.ending  = nn.Conv2d(width, out_ch, 3, padding=1, bias=True)
        self.encoders, self.downs, self.middle, self.decoders, self.ups = \
            _nafnet_body(width, enc_blk_nums, dec_blk_nums, middle_blk_num)
        self.residual_out = residual_out
        self.clamp_out    = clamp_out

    def _delta(self, x: torch.Tensor) -> torch.Tensor:
        x = self.intro(x)
        sk = []
        for e, d in zip(self.encoders, self.downs):
            x = e(x); sk.append(x); x = d(x)
        x = self.middle(x)
        for u, d in zip(self.ups, self.decoders):
            x = u(x); x = x + sk.pop(); x = d(x)
        return self.ending(x)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        y = x + self._delta(x) if self.residual_out else self._delta(x)
        return y.clamp(0, 1) if self.clamp_out else y


# --- Sharpening: non-stellar PSF-conditional (RGB + PSF → RGB) ---------------

class NAFNetSharpenPSF(NAFNetSharpen):
    def __init__(self, **kw):
        super().__init__(in_ch=4, out_ch=3, **kw)

    def forward(self, x_rgb: torch.Tensor, psf_t: torch.Tensor) -> torch.Tensor:  # type: ignore[override]
        b, _, h, w = x_rgb.shape
        psf_map = psf_t.view(b, 1, 1, 1).expand(b, 1, h, w)
        x4 = torch.cat([x_rgb, psf_map], dim=1)
        y = x_rgb + self._delta(x4) if self.residual_out else self._delta(x4)
        return y.clamp(0, 1) if self.clamp_out else y


# --- Denoising: NAFNet (full width=64, lite width=32) ------------------------

class NAFNetDenoise(nn.Module):
    def __init__(self, in_ch=3, out_ch=3, width=32,
                 enc_blk_nums=(2,4,6,8), dec_blk_nums=(2,2,2,2),
                 middle_blk_num=4, residual_out=True, clamp_out=False):
        super().__init__()
        self.intro   = nn.Conv2d(in_ch, width, 3, padding=1, bias=True)
        self.ending  = nn.Conv2d(width, out_ch, 3, padding=1, bias=True)
        self.encoders, self.downs, self.middle, self.decoders, self.ups = \
            _nafnet_body(width, enc_blk_nums, dec_blk_nums, middle_blk_num)
        self.residual_out = residual_out
        self.clamp_out    = clamp_out

    def _delta(self, x: torch.Tensor) -> torch.Tensor:
        x = self.intro(x)
        sk = []
        for e, d in zip(self.encoders, self.downs):
            x = e(x); sk.append(x); x = d(x)
        x = self.middle(x)
        for u, d in zip(self.ups, self.decoders):
            x = u(x); x = x + sk.pop(); x = d(x)
        return self.ending(x)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        y = x + self._delta(x) if self.residual_out else self._delta(x)
        return y.clamp(0, 1) if self.clamp_out else y


# --- Super resolution: U-Net CNN (per-channel) --------------------------------

class _RB(nn.Module):
    def __init__(self, ch: int):
        super().__init__()
        self.conv1 = nn.Conv2d(ch, ch, 3, padding=1)
        self.relu  = nn.ReLU(inplace=True)
        self.conv2 = nn.Conv2d(ch, ch, 3, padding=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out = self.relu(self.conv1(x))
        out = self.conv2(out)
        return self.relu(out + x)


class SuperResolutionCNN(nn.Module):
    def __init__(self):
        super().__init__()
        R, rl = _RB, lambda: nn.ReLU(True)
        self.encoder1 = nn.Sequential(nn.Conv2d(3,16,3,padding=1), rl(), R(16))
        self.encoder2 = nn.Sequential(nn.Conv2d(16,32,3,padding=1), rl(), R(32))
        self.encoder3 = nn.Sequential(nn.Conv2d(32,64,3,padding=2,dilation=2), rl(), R(64))
        self.encoder4 = nn.Sequential(nn.Conv2d(64,128,3,padding=1), rl(), R(128))
        self.encoder5 = nn.Sequential(nn.Conv2d(128,256,3,padding=2,dilation=2), rl(), R(256))
        self.decoder5 = nn.Sequential(nn.Conv2d(256+128,128,3,padding=1), rl(), R(128))
        self.decoder4 = nn.Sequential(nn.Conv2d(128+64,64,3,padding=1), rl(), R(64))
        self.decoder3 = nn.Sequential(nn.Conv2d(64+32,32,3,padding=1), rl(), R(32))
        self.decoder2 = nn.Sequential(nn.Conv2d(32+16,16,3,padding=1), rl(), R(16))
        self.decoder1 = nn.Sequential(nn.Conv2d(16,3,3,padding=1), nn.Sigmoid())

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        e1=self.encoder1(x); e2=self.encoder2(e1); e3=self.encoder3(e2)
        e4=self.encoder4(e3); e5=self.encoder5(e4)
        d=self.decoder5(torch.cat([e5,e4],1)); d=self.decoder4(torch.cat([d,e3],1))
        d=self.decoder3(torch.cat([d,e2],1)); d=self.decoder2(torch.cat([d,e1],1))
        return self.decoder1(d)


# --- Star removal: DarkStar CNN ----------------------------------------------

# DarkStar (AI4) uses SetiAstroSuite Pro's own DarkStarNAFNet, shared with the AI5 engine.

_DARKSTAR_NET = None


def _darkstar_nafnet():
    """SASpro's DarkStarNAFNet class, built once. Its NAFBlock is the block of every AI4 NAFNet."""
    global _DARKSTAR_NET
    if _DARKSTAR_NET is None:
        _DARKSTAR_NET = _CC5.darkstar_engine._build_darkstar_nafnet_model(torch)
    return _DARKSTAR_NET

# --- Satellite removal: NAFNet remover + dual ResNet/MobileNet classifiers ----

class NAFNetSatelliteRemover(nn.Module):
    """NAFNet-based satellite trail remover for AI4 checkpoint (residual output)."""
    def __init__(self, width: int = 32,
                 enc_blk_nums=(2, 4, 6, 8), dec_blk_nums=(2, 2, 2, 2),
                 middle_blk_num: int = 4, residual_out: bool = True):
        super().__init__()
        self.residual_out = residual_out
        self.intro   = nn.Conv2d(3, width, 3, padding=1, bias=True)
        self.ending  = nn.Conv2d(width, 3, 3, padding=1, bias=True)
        self.encoders = nn.ModuleList()
        self.downs    = nn.ModuleList()
        self.decoders = nn.ModuleList()
        self.ups      = nn.ModuleList()
        ch = width
        for n in enc_blk_nums:
            self.encoders.append(nn.Sequential(*[_naf_block(ch) for _ in range(n)]))
            self.downs.append(nn.Conv2d(ch, ch * 2, 2, stride=2, bias=True))
            ch *= 2
        self.middle = nn.Sequential(*[_naf_block(ch) for _ in range(middle_blk_num)])
        for n in dec_blk_nums:
            self.ups.append(nn.Sequential(nn.Conv2d(ch, ch * 2, 1, bias=True),
                                          nn.PixelShuffle(2)))
            ch //= 2
            self.decoders.append(nn.Sequential(*[_naf_block(ch) for _ in range(n)]))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x0 = x
        y = self.intro(x)
        skips = []
        for enc, down in zip(self.encoders, self.downs):
            y = enc(y); skips.append(y); y = down(y)
        y = self.middle(y)
        for up, dec in zip(self.ups, self.decoders):
            y = up(y); y = y + skips.pop(); y = dec(y)
        delta = self.ending(y)
        return (x0 + delta) if self.residual_out else delta

class BinaryClassificationCNN(nn.Module):
    """ResNet18-backbone classifier — detector 1."""
    def __init__(self):
        super().__init__()
        from torchvision import models as _tv_models
        self.pre_conv1 = nn.Sequential(nn.Conv2d(3,32,3,padding=1,bias=False), nn.BatchNorm2d(32), nn.ReLU())
        self.pre_conv2 = nn.Sequential(nn.Conv2d(32,64,3,padding=1,bias=False),nn.BatchNorm2d(64), nn.ReLU())
        self.features  = _tv_models.resnet18(weights=None)
        self.features.conv1 = nn.Conv2d(64, 64, kernel_size=7, stride=2, padding=3, bias=False)
        self.features.fc    = nn.Linear(self.features.fc.in_features, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.features(self.pre_conv2(self.pre_conv1(x)))


class BinaryClassificationCNN2(nn.Module):
    """MobileNetV2-backbone classifier — detector 2."""
    def __init__(self):
        super().__init__()
        from torchvision import models as _tv_models
        self.pre_conv1  = nn.Sequential(nn.Conv2d(3,32,3,padding=1,bias=False), nn.BatchNorm2d(32), nn.ReLU())
        self.pre_conv2  = nn.Sequential(nn.Conv2d(32,64,3,padding=1,bias=False),nn.BatchNorm2d(64), nn.ReLU())
        self.mobilenet  = _tv_models.mobilenet_v2(weights=None)
        self.mobilenet.features[0][0] = nn.Conv2d(64, 32, kernel_size=3, stride=2, padding=1, bias=False)
        in_f = self.mobilenet.classifier[-1].in_features
        self.mobilenet.classifier[-1] = nn.Linear(in_f, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.mobilenet(self.pre_conv2(self.pre_conv1(x)))

_MODEL_CACHE: dict[str, Any] = {}

_BACKEND_PREF: str = "auto"  # "auto", "torch", "onnx"

def set_backend_pref(pref: str) -> None:
    """Update the global backend preference and flush the model cache."""
    global _BACKEND_PREF
    assert pref in ("auto", "torch", "onnx")
    _BACKEND_PREF = pref
    _MODEL_CACHE.clear()

def _should_use_onnx(device: "torch.device", onnx_file_ok: bool) -> bool:
    """
    Resolve whether to use ONNX Runtime for a given model, taking the user's
    preference into account. Falls back gracefully when files are absent.
    """
    ort_ok = _get_ort() is not None
    if not ort_ok or not onnx_file_ok:
        return False
    if _BACKEND_PREF == "onnx":
        return True
    if _BACKEND_PREF == "torch":
        return False
    # "auto": prefer ONNX only when not on a native GPU accelerator
    try:
        return device.type not in ("cuda", "mps", "xpu")
    except Exception:
        return True

_SHARPEN_CFG      = dict(width=32, enc_blk_nums=(2,4,6,8), dec_blk_nums=(2,2,2,2),
                         middle_blk_num=4, residual_out=True, clamp_out=False)
_DENOISE_CFG_FULL = dict(width=64, enc_blk_nums=(2,4,6,8), dec_blk_nums=(2,2,2,2),
                         middle_blk_num=4, residual_out=True, clamp_out=False)
_DENOISE_CFG_LITE = dict(width=32, enc_blk_nums=(2,4,6,8), dec_blk_nums=(2,2,2,2),
                         middle_blk_num=4, residual_out=True, clamp_out=False)


@dataclass
class SharpenModels:
    device:  Any          # torch.device or "onnx"
    is_onnx: bool
    stellar: Any          # nn.Module or ort.InferenceSession
    ns_cond: Any


@dataclass
class DenoiseModels:
    device:  Any
    is_onnx: bool
    mono:    Any
    color:   Any
    variant: str = "full"


@dataclass
class SuperresModel:
    device:  Any
    is_onnx: bool
    model:   Any
    scale:   int


@dataclass
class DarkstarModels:
    device:  Any          # the torch device; the CPU when the nets are ONNX sessions
    is_onnx: bool
    mono:    Any          # every path uses the mono net
    color:   Any          # the colour net; None for a mono image or Mono per channel


@dataclass
class SatelliteModels:
    device:   Any
    is_onnx:  bool        # only the remover may use ORT (detectors need torchvision)
    detect1:  Any
    detect2:  Any
    remover:  Any

def _load_state(net: nn.Module, path: Path, device: torch.device) -> nn.Module:
    sd = torch.load(str(path), map_location="cpu", weights_only=False)
    if isinstance(sd, dict):
        # Try all known checkpoint wrapper keys in priority order
        for key in ("model_state_dict", "state_dict", "model_state",
                    "model", "net", "network", "params_ema", "params"):
            if key in sd and isinstance(sd[key], dict):
                sd = sd[key]
                break
        else:
            # DarkStar stage1. prefix (legacy checkpoints)
            if any(k.startswith("stage1.") for k in sd):
                sd = {k[len("stage1."):]: v for k, v in sd.items()
                      if k.startswith("stage1.")}
    # Strip DataParallel / torch.compile wrappers
    sd = {k.replace("module.", "").replace("_orig_mod.", ""): v
          for k, v in sd.items()}
    net.load_state_dict(sd)
    net.eval()
    return net.to(device)

def load_sharpen_models(use_gpu: bool = True) -> SharpenModels:
    key = f"sharpen_{use_gpu}"
    if key in _MODEL_CACHE:
        return _MODEL_CACHE[key]

    device = get_device(use_gpu)

    # Prefer ONNX when not on a native GPU (CUDA/MPS) — avoids a full torch graph
    _ort = _get_ort()
    use_onnx = _should_use_onnx(device,
                model_path("sharpen_stellar_onnx").exists()
                and model_path("sharpen_nonstellar_onnx").exists())

    if use_onnx:
        providers = _ort_providers(use_gpu)
        stellar = _ort_session(model_path("sharpen_stellar_onnx"), use_gpu)
        ns_cond = _ort_session(model_path("sharpen_nonstellar_onnx"), use_gpu)
        m = SharpenModels(device="onnx", is_onnx=True,
                          stellar=stellar, ns_cond=ns_cond)
    else:
        stellar = _load_state(NAFNetSharpen(**_SHARPEN_CFG),
                              model_path("sharpen_stellar"), device)
        ns_cond = _load_state(NAFNetSharpenPSF(**_SHARPEN_CFG),
                              model_path("sharpen_nonstellar"), device)
        m = SharpenModels(device=device, is_onnx=False,
                          stellar=stellar, ns_cond=ns_cond)

    _MODEL_CACHE[key] = m
    return m

def _astrostudio_onnx_mono_lite(device) -> None:
    """Astro Studio: the lite denoise networks come as ONNX for colour but only as .pth for mono, so lite runs
    both through torch, which is 1.3x slower than ONNX Runtime on a CPU. Export the mono .pth once, beside
    the models (same outputs to 3e-7), so lite gets ONNX Runtime like the full networks. Skipped where torch
    has a GPU; any failure leaves torch, as before."""
    dst, src = model_path("denoise_mono_lite_onnx"), model_path("denoise_mono_lite")
    if dst.exists() or not src.exists() or _get_ort() is None or device_kind(device) in ("cuda", "mps", "xpu"):
        return
    tmp = dst.with_name(dst.stem + ".astrostudio-tmp.onnx")
    try:
        import warnings
        net = _load_state(NAFNetDenoise(**_DENOISE_CFG_LITE), src, torch.device("cpu"))
        kw = dict(input_names=["image"], output_names=["output"], opset_version=17,
                  dynamic_axes={"image": {0: "N", 2: "H", 3: "W"}, "output": {0: "N", 2: "H", 3: "W"}})
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                torch.onnx.export(net, (torch.zeros(1, 3, 256, 256),), str(tmp), dynamo=False, **kw)
            except TypeError:                     # torch before 2.5 has no dynamo argument
                torch.onnx.export(net, (torch.zeros(1, 3, 256, 256),), str(tmp), **kw)
        x = np.random.default_rng(0).random((1, 3, 96, 96), dtype=np.float32)
        with torch.no_grad():
            ref = _torch_to_np(net(_np_to_torch(x)))
        sess = _get_ort().InferenceSession(str(tmp), providers=["CPUExecutionProvider"])
        err = float(np.abs(sess.run(None, {"image": x})[0] - ref).max())
        del sess
        if err > 1e-4:
            raise RuntimeError(f"differs from torch by {err:.1e}")
        os.replace(tmp, dst)
        print(f"Astro Studio: made {dst.name} from {src.name} for ONNX Runtime (once)", flush=True)
    except Exception as exc:
        print(f"Astro Studio: could not make {dst.name} ({exc}); lite denoise stays on torch", flush=True)
        try:
            tmp.unlink()
        except OSError:
            pass


def load_denoise_models(use_gpu: bool = True, lite: bool = False,
                        walking: bool = False) -> DenoiseModels:
    if walking:
        variant_str, suffix, cfg = "1w",   "_1w",   _DENOISE_CFG_FULL
    elif lite:
        variant_str, suffix, cfg = "lite", "_lite", _DENOISE_CFG_LITE
    else:
        variant_str, suffix, cfg = "full", "",      _DENOISE_CFG_FULL

    key = f"denoise_{use_gpu}_{variant_str}"
    if key in _MODEL_CACHE:
        return _MODEL_CACHE[key]

    device = get_device(use_gpu)
    if variant_str == "lite":
        _astrostudio_onnx_mono_lite(device)

    _ort = _get_ort()
    use_onnx = _should_use_onnx(device,
               model_path(f"denoise_mono{suffix}_onnx").exists()
               and model_path(f"denoise_color{suffix}_onnx").exists())

    if use_onnx:
        mono  = _ort_session(model_path(f"denoise_mono{suffix}_onnx"),  use_gpu)
        color = _ort_session(model_path(f"denoise_color{suffix}_onnx"), use_gpu)
        m = DenoiseModels(device="onnx", is_onnx=True, mono=mono, color=color,
                          variant=variant_str)
    else:
        mono  = _load_state(NAFNetDenoise(**cfg), model_path(f"denoise_mono{suffix}"),  device)
        color = _load_state(NAFNetDenoise(**cfg), model_path(f"denoise_color{suffix}"), device)
        m = DenoiseModels(device=device, is_onnx=False, mono=mono, color=color,
                          variant=variant_str)

    _MODEL_CACHE[key] = m
    return m

def load_superres_model(scale: int, use_gpu: bool = True) -> SuperresModel:
    key = f"superres_{scale}_{use_gpu}"
    if key in _MODEL_CACHE:
        return _MODEL_CACHE[key]

    device = get_device(use_gpu)

    _ort = _get_ort()
    use_onnx = _should_use_onnx(device, model_path(f"superres_{scale}x_onnx").exists())

    if use_onnx:
        model = _ort_session(model_path(f"superres_{scale}x_onnx"), use_gpu)
        m = SuperresModel(device="onnx", is_onnx=True, model=model, scale=scale)
    else:
        model = _load_state(SuperResolutionCNN(), model_path(f"superres_{scale}x"), device)
        m = SuperresModel(device=device, is_onnx=False, model=model, scale=scale)

    _MODEL_CACHE[key] = m
    return m

_DARKSTAR_CFG = dict(width=32, enc_blk_nums=(2, 4, 6, 8),
                     dec_blk_nums=(2, 2, 2, 2), middle_blk_num=4)

class _OrtAsTorchNet:
    """An AI4 ONNX session called like a torch net (NCHW tensor in, NCHW tensor out), so that
    SASpro's Dark Star code, which calls torch nets, runs it too. One tile per run, as before."""

    def __init__(self, session):
        self.session = session
        self.inp = session.get_inputs()[0].name
        self.out = session.get_outputs()[0].name

    def __call__(self, x):
        outs = []
        for tile in _torch_to_np(x):
            nchw, h, w = _ort_pad(np.ascontiguousarray(tile[None], np.float32))
            outs.append(self.session.run([self.out], {self.inp: nchw})[0][:, :, :h, :w])
        return _np_to_torch(np.concatenate(outs).astype(np.float32, copy=False))


def load_darkstar_models(use_gpu: bool = True, color: bool = True) -> DarkstarModels:
    """The mono net, and the colour net too when color is True, both torch or both ONNX."""
    key = f"darkstar_{use_gpu}_{color}"
    if key in _MODEL_CACHE:
        return _MODEL_CACHE[key]

    device = get_device(use_gpu)
    keys   = ["darkstar_mono"] + (["darkstar_color"] if color else [])
    use_onnx = _should_use_onnx(device, all(model_path(k + "_onnx").exists() for k in keys))
    if use_onnx:
        nets   = [_OrtAsTorchNet(_ort_session(model_path(k + "_onnx"), use_gpu)) for k in keys]
        device = torch.device("cpu")              # where the engine puts its tensors for the adapter
    else:
        nets = [_load_state(_darkstar_nafnet()(**_DARKSTAR_CFG), model_path(k), device) for k in keys]
    m = DarkstarModels(device=device, is_onnx=use_onnx, mono=nets[0], color=nets[1] if color else None)
    _MODEL_CACHE[key] = m
    return m

def _load_state_lenient(net: nn.Module, path: Path, device: torch.device) -> nn.Module:
    ckpt = torch.load(str(path), map_location="cpu", weights_only=False)
    if isinstance(ckpt, dict):
        for key in ("model_state_dict", "state_dict", "model_state",
                    "model", "net", "network", "params_ema", "params"):
            if key in ckpt and isinstance(ckpt[key], dict):
                ckpt = ckpt[key]
                break
    sd = {k.replace("module.", "").replace("_orig_mod.", ""): v
          for k, v in ckpt.items()}
    msd = net.state_dict()
    filtered = {k: v for k, v in sd.items() if k in msd and msd[k].shape == v.shape}
    net.load_state_dict(filtered, strict=False)
    net.eval()
    return net.to(device)

def load_satellite_models(use_gpu: bool = True) -> SatelliteModels:
    if not _HAS_TORCHVISION:
        raise RuntimeError(
            "torchvision is not available — required for satellite trail detection.")
    key = f"satellite_{use_gpu}"
    if key in _MODEL_CACHE:
        return _MODEL_CACHE[key]

    device  = get_device(use_gpu)
    detect1 = _load_state_lenient(BinaryClassificationCNN(),  model_path("sat_detect1"), device)
    detect2 = _load_state_lenient(BinaryClassificationCNN2(), model_path("sat_detect2"), device)

    # Remover: prefer ONNX on non-native-GPU backends
    _ort = _get_ort()
    use_onnx_rem = (_ort is not None
                    and device.type not in ("cuda", "mps", "xpu")
                    and model_path("sat_remove_onnx").exists()
                    if "sat_remove_onnx" in MODEL_FILES else False)

    if use_onnx_rem:
        remover = _ort_session(model_path("sat_remove_onnx"), use_gpu)
        m = SatelliteModels(device=device, is_onnx=True,
                            detect1=detect1, detect2=detect2, remover=remover)
    else:
        remover = _load_state_lenient(
            NAFNetSatelliteRemover(width=32, enc_blk_nums=(2,4,6,8),
                                   dec_blk_nums=(2,2,2,2), middle_blk_num=4),
            model_path("sat_remove"), device)
        m = SatelliteModels(device=device, is_onnx=False,
                            detect1=detect1, detect2=detect2, remover=remover)

    _MODEL_CACHE[key] = m
    return m

# =============================================================================
# Image utilities
# =============================================================================

# --- Padding -----------------------------------------------------------------

def _pad_mult16(arr2d: np.ndarray) -> tuple[np.ndarray, int, int]:
    """Pad a 2-D array so H and W are multiples of 16 (NAFNet requirement)."""
    h, w = arr2d.shape
    ph, pw = (-h) % 16, (-w) % 16
    if ph == 0 and pw == 0:
        return arr2d, h, w
    return np.pad(arr2d, ((0, ph), (0, pw)), mode="reflect"), h, w


# --- Tiling ------------------------------------------------------------------

# Splitting, borders and the soft-blend stitch are SetiAstroSuite Pro's darkstar_engine
# functions, shared with the AI5 engine (built in the "Cosmic Clarity 5 engine" section).

def _split_chunks(image: np.ndarray, chunk_size: int, overlap: int) -> list:
    """[(tile, i, j), ...] covering the image, tiles chunk_size apart less the overlap."""
    return _CC5.darkstar_engine.split_image_into_chunks_with_overlap(image, chunk_size, overlap)


def _stitch_border_ignore(
    chunks: list, shape2d: tuple, border: int = 16
) -> np.ndarray:
    """Stitch 2-D chunks, discarding border pixels to avoid seam artefacts."""
    H, W = shape2d
    out  = np.zeros((H, W), np.float32)
    wts  = np.zeros((H, W), np.float32)
    for chunk, i, j in chunks:
        h, w   = chunk.shape[:2]
        bh, bw = min(border, h // 2), min(border, w // 2)
        y0, y1 = i + bh, i + h - bh
        x0, x1 = j + bw, j + w - bw
        if y1 <= y0 or x1 <= x0:
            continue
        inner         = chunk[bh:h-bh, bw:w-bw]
        yy0, yy1      = max(0, y0), min(H, y1)
        xx0, xx1      = max(0, x0), min(W, x1)
        if yy1 <= yy0 or xx1 <= xx0:
            continue
        sy0 = yy0 - y0;  sy1 = sy0 + yy1 - yy0
        sx0 = xx0 - x0;  sx1 = sx0 + xx1 - xx0
        out[yy0:yy1, xx0:xx1] += inner[sy0:sy1, sx0:sx1]
        wts[yy0:yy1, xx0:xx1] += 1.0
    return out / np.maximum(wts, 1.0)


def _stitch_rgb_border_ignore(
    chunks: list, shape_hwc: tuple, border: int = 16
) -> np.ndarray:
    """Border-ignore stitching for HxWx3 RGB chunks."""
    H, W, C = shape_hwc
    out  = np.zeros((H, W, C), np.float32)
    wts  = np.zeros((H, W),    np.float32)
    for tile, i, j in chunks:
        h, w   = tile.shape[:2]
        bh, bw = min(border, h // 2), min(border, w // 2)
        y0, y1 = i + bh, i + h - bh
        x0, x1 = j + bw, j + w - bw
        if y1 <= y0 or x1 <= x0:
            continue
        inner         = tile[bh:h-bh, bw:w-bw]
        yy0, yy1      = max(0, y0), min(H, y1)
        xx0, xx1      = max(0, x0), min(W, x1)
        if yy1 <= yy0 or xx1 <= xx0:
            continue
        sy0 = yy0 - y0;  sy1 = sy0 + yy1 - yy0
        sx0 = xx0 - x0;  sx1 = sx0 + xx1 - xx0
        out[yy0:yy1, xx0:xx1, :] += inner[sy0:sy1, sx0:sx1, :]
        wts[yy0:yy1, xx0:xx1]    += 1.0
    return out / np.maximum(wts[:, :, None], 1.0)


def _stitch_rgb_soft_blend(
    chunks: list, shape_hwc: tuple, chunk_size: int, overlap: int, border: int = 5
) -> np.ndarray:
    """Soft-blend (linear ramp weight) stitching for DarkStar RGB tiles."""
    return _CC5.darkstar_engine.stitch_chunks_soft_blend(
        chunks, shape_hwc, chunk_size=chunk_size, overlap=overlap, border_size=border)


# --- Border ------------------------------------------------------------------

def _add_border(arr: np.ndarray, b: int = 16) -> np.ndarray:
    """Pad HxW or HxWx3 by b pixels of each channel's median."""
    return _CC5.darkstar_engine.add_border(arr, b)


def _remove_border(arr: np.ndarray, b: int) -> np.ndarray:
    return _CC5.darkstar_engine.remove_border(arr, b)


# --- Blending ----------------------------------------------------------------

def _blend(before: np.ndarray, after: np.ndarray, amount: float) -> np.ndarray:
    a = float(np.clip(amount, 0.0, 1.0))
    return (1.0 - a) * before + a * after


# --- YCbCr luminance / chroma ------------------------------------------------

_M_FWD = np.array([[ 0.299,     0.587,      0.114   ],
                   [-0.168736, -0.331264,    0.5     ],
                   [ 0.5,      -0.418688,   -0.081312]], np.float32)
_M_INV = np.array([[ 1.0,  0.0,       1.402    ],
                   [ 1.0, -0.344136, -0.714136  ],
                   [ 1.0,  1.772,     0.0       ]], np.float32)


def _extract_luminance(rgb: np.ndarray) -> tuple:
    ycbcr = rgb @ _M_FWD.T
    return ycbcr[..., 0], ycbcr[..., 1] + 0.5, ycbcr[..., 2] + 0.5


def _merge_luminance(y: np.ndarray, cb: np.ndarray, cr: np.ndarray) -> np.ndarray:
    ycbcr = np.stack([np.clip(y, 0, 1),
                      np.clip(cb, 0, 1) - 0.5,
                      np.clip(cr, 0, 1) - 0.5], axis=-1)
    return np.clip(ycbcr @ _M_INV.T, 0.0, 1.0).astype(np.float32, copy=False)


# --- Midtone-function stretch / unstretch ------------------------------------

def _stretch(image: np.ndarray, target_median: float = 0.25):
    """Unlinked midtones stretch of each channel's median to target_median. Returns (stretched,
    min, the median each channel was stretched by); _unstretch inverts it exactly.

    The median used is SASpro's stretch_median: the true median, or a higher one where the
    stretch would push more than 1 % of the channel above 0.9. That happens when a bright
    object fills much of a frame of dark sky (a full-disc Moon): the plain stretch squeezes the
    object into the top few percent, and undoing it multiplies any network error there 10-50x.
    On ordinary deep-sky images the true median is kept, so nothing changes."""
    guard = _CC5._stretch_guard.stretch_median
    x    = image.astype(np.float32, copy=True)
    omin = float(np.min(x))
    x   -= omin
    t    = float(target_median)

    planes = [x] if x.ndim == 2 else [x[..., c] for c in range(3)]
    om = []
    for p in planes:                             # views: each plane is stretched in place
        m0 = float(np.median(p))
        if m0 > 0:
            m0 = guard(p, m0, t)
            denom = m0 * (t + p - 1.0) - t * p
            p[...] = np.where(np.abs(denom) > 1e-12, (m0 - 1.0) * t * p / denom, p)
        om.append(m0)
    return np.clip(x, 0, 1), omin, om


def _unstretch(image: np.ndarray, orig_meds: list, orig_min: float,
               target_median: float = 0.25) -> np.ndarray:
    y = image.astype(np.float32, copy=True)
    t = float(target_median)

    def _inv(yc: np.ndarray, m0: float) -> np.ndarray:
        denom = t * (m0 - 1.0 + yc) - yc * m0
        return np.where(np.abs(denom) > 1e-12, yc * m0 * (t - 1.0) / denom, yc)

    if y.ndim == 2:
        if float(orig_meds[0]) > 0:
            y = _inv(y, float(orig_meds[0]))
    else:
        for c in range(3):
            if float(orig_meds[c]) > 0:
                y[..., c] = _inv(y[..., c], float(orig_meds[c]))
    y += float(orig_min)
    return np.clip(y, 0, 1).astype(np.float32, copy=False)


# --- PSF utilities -----------------------------------------------------------

def _encode_psf(r: float) -> float:
    lo, hi = math.log2(1.0), math.log2(8.0)
    return float(np.clip((math.log2(max(r, 1.0)) - lo) / (hi - lo), 0.0, 1.0))


def _measure_psf(chunk2d: np.ndarray, default: float = 3.0) -> float:
    if not _HAS_SEP:
        return default
    try:
        import sep
        data = chunk2d.astype(np.float32, copy=False)
        bkg  = sep.Background(data)
        sub  = data - bkg.back()
        rms  = bkg.rms()
        if rms.size == 0:
            return default
        objs  = sep.extract(sub, 1.5, err=rms)
        radii = []
        for o in objs:
            if o["npix"] < 5:
                continue
            sigma = float(np.sqrt(o["a"] * o["b"]))
            radii.append(sigma * 2.0 * math.sqrt(2.0 * math.log(2.0)) * 0.5)
        return float(np.median(radii)) if radii else default
    except Exception:
        return default


# =============================================================================
# Low-level inference helpers
# =============================================================================

def _ort_pad(nchw: np.ndarray, mult: int = 32) -> tuple[np.ndarray, int, int]:
    """
    Pad a (1, C, H, W) float32 array so H and W are multiples of `mult`.
    Returns (padded, orig_H, orig_W).  Keeping a uniform tile shape prevents
    cuDNN from re-benchmarking convolution algorithms on every edge tile.
    """
    h, w = nchw.shape[2], nchw.shape[3]
    ph   = (-h) % mult
    pw   = (-w) % mult
    if ph or pw:
        nchw = np.pad(nchw, ((0, 0), (0, 0), (0, ph), (0, pw)), mode="reflect")
    return nchw, h, w


def _infer_stellar(m: SharpenModels, chunk2d: np.ndarray) -> np.ndarray:
    chunk2d = np.asarray(chunk2d, np.float32)
    c, h0, w0 = _pad_mult16(chunk2d)          # Torch needs mult-16; ONNX gets mult-32 below

    if m.is_onnx:
        nchw       = np.tile(c[None, None, :, :], (1, 3, 1, 1))
        nchw, _, _ = _ort_pad(nchw)            # upgrade to mult-32; keep original h0/w0
        img_name, _, out_name = _ort_pick_io_names(m.stellar)
        raw = m.stellar.run([out_name], {img_name: nchw})[0]  # (1, 3, Hp, Wp)
        y   = raw[0, 0, :h0, :w0]
    else:
        t = _np_to_torch(c).unsqueeze(0).unsqueeze(0).repeat(1, 3, 1, 1).to(m.device)
        with torch.no_grad(), _autocast(m.device):
            y = _torch_to_np(m.stellar(t)[0, 0])
        y = y[:h0, :w0]

    return y.astype(np.float32, copy=False)


def _infer_ns(m: SharpenModels, chunk2d: np.ndarray, psf01: float) -> np.ndarray:
    chunk2d = np.asarray(chunk2d, np.float32)
    c, h0, w0 = _pad_mult16(chunk2d)

    if m.is_onnx:
        nchw       = np.tile(c[None, None, :, :], (1, 3, 1, 1))
        nchw, _, _ = _ort_pad(nchw)            # keep original h0/w0
        img_name, psf_name, out_name = _ort_pick_io_names(m.ns_cond)
        if psf_name is None:
            raise RuntimeError(
                "Non-stellar ONNX model unexpectedly has no PSF input.")
        psf  = np.array([[float(psf01)]], dtype=np.float32)
        raw  = m.ns_cond.run([out_name], {img_name: nchw, psf_name: psf})[0]
        y    = raw[0, 0, :h0, :w0]
    else:
        t_rgb = _np_to_torch(c).unsqueeze(0).unsqueeze(0).repeat(1, 3, 1, 1).to(m.device)
        psf_t = torch.tensor([[float(psf01)]], dtype=torch.float32, device=m.device)
        with torch.no_grad(), _autocast(m.device):
            y = _torch_to_np(m.ns_cond(t_rgb, psf_t)[0, 0])
        y = y[:h0, :w0]

    return y.astype(np.float32, copy=False)


def _infer_denoise_2d(m: DenoiseModels, model: Any,
                      chunk2d: np.ndarray) -> np.ndarray:
    chunk2d = np.asarray(chunk2d, np.float32)
    c, h0, w0 = _pad_mult16(chunk2d)

    if m.is_onnx:
        nchw       = np.tile(c[None, None, :, :], (1, 3, 1, 1))
        nchw, _, _ = _ort_pad(nchw)            # keep original h0/w0
        img_name   = model.get_inputs()[0].name
        out_name   = model.get_outputs()[0].name
        raw = model.run([out_name], {img_name: nchw})[0]
        y   = raw[0, 0, :h0, :w0]
    else:
        t = _np_to_torch(c).unsqueeze(0).unsqueeze(0).repeat(1, 3, 1, 1).to(m.device)
        with torch.no_grad(), _autocast(m.device):
            y = _torch_to_np(model(t)[0, 0])
        y = y[:h0, :w0]

    return y.astype(np.float32, copy=False)


def _infer_denoise_rgb(m: DenoiseModels, model: Any,
                       chunk_rgb: np.ndarray) -> np.ndarray:
    chunk_rgb = np.asarray(chunk_rgb, np.float32)
    h0, w0    = chunk_rgb.shape[:2]

    # Torch needs mult-16
    ph16, pw16 = (-h0) % 16, (-w0) % 16
    cp = (np.pad(chunk_rgb, ((0, ph16), (0, pw16), (0, 0)), mode="reflect")
          if (ph16 or pw16) else chunk_rgb)
    nchw = np.ascontiguousarray(np.transpose(cp, (2, 0, 1))[None, ...])  # (1,3,H,W)

    if m.is_onnx:
        nchw, _, _ = _ort_pad(nchw)             # upgrade to mult-32; keep original h0/w0
        img_name = model.get_inputs()[0].name
        out_name = model.get_outputs()[0].name
        raw = model.run([out_name], {img_name: nchw})[0]  # (1,3,Hp,Wp)
        y   = np.transpose(raw[0], (1, 2, 0))[:h0, :w0]
    else:
        t = _np_to_torch(nchw).to(m.device)
        with torch.no_grad(), _autocast(m.device):
            y = _torch_to_np(model(t)[0])
        y = np.transpose(y, (1, 2, 0))[:h0, :w0]

    return y.astype(np.float32, copy=False)


def _infer_superres(m: SuperresModel, patch3c: np.ndarray) -> np.ndarray:
    patch3c = np.asarray(patch3c, np.float32)
    nchw    = np.ascontiguousarray(
                  np.transpose(patch3c, (2, 0, 1))[None, ...])  # (1,3,H,W)

    if m.is_onnx:
        nchw, _h, _w = _ort_pad(nchw)
        img_name = m.model.get_inputs()[0].name
        out_name = m.model.get_outputs()[0].name
        out = m.model.run([out_name], {img_name: nchw})[0]   # (1,3,H*s,W*s)
        # Super-res output is always larger — no crop needed
    else:
        t = _np_to_torch(nchw).to(m.device)
        with torch.no_grad(), _autocast(m.device):
            out = _torch_to_np(m.model(t)[0])

    return out[0]   # first channel, shape (H*scale, W*scale)


# =============================================================================
# Processing pipelines
# =============================================================================

ProgressCB = Optional[Callable[[int, int, str], None]]  # (done, total, label)


def _check_cancel(cancel_cb: Optional[Callable[[], bool]]) -> None:
    if cancel_cb and cancel_cb():
        raise RuntimeError("Processing cancelled.")


# ---- Sharpen ----------------------------------------------------------------

def _sharpen_plane(
    m: SharpenModels, plane: np.ndarray, params: dict, psf_ref: np.ndarray,
    progress_cb: ProgressCB, label: str,
    cancel_cb: Optional[Callable[[], bool]] = None,
) -> np.ndarray:
    chunk_size = int(params.get("chunk_size", 256))
    overlap    = int(params.get("overlap", 64))
    mode       = str(params.get("sharpening_mode", "Both"))
    s_amt      = float(params.get("stellar_amount", 0.5))
    ns_amt     = float(params.get("nonstellar_amount", 0.5))
    auto_psf   = bool(params.get("auto_psf", True))
    psf_r      = float(params.get("nonstellar_psf", 3.0))

    chunks = _split_chunks(plane, chunk_size, overlap)
    total  = len(chunks)

    if mode in ("Stellar Only", "Both"):
        out = []
        denom = total * (2 if mode == "Both" else 1)
        for k, (chunk, i, j) in enumerate(chunks, 1):
            _check_cancel(cancel_cb)
            y = _infer_stellar(m, chunk)
            out.append((_blend(chunk, y, s_amt), i, j))
            if progress_cb:
                progress_cb(k, denom, f"{label} stellar")
        plane = _stitch_border_ignore(out, plane.shape)
        if mode == "Both":
            chunks = _split_chunks(plane, chunk_size, overlap)
            total  = len(chunks)

    if mode in ("Non-Stellar Only", "Both"):
        offset = total if mode == "Both" else 0
        denom  = total * (2 if mode == "Both" else 1)
        out    = []
        for k, (chunk, i, j) in enumerate(chunks, 1):
            _check_cancel(cancel_cb)
            if auto_psf:
                h, w = chunk.shape
                ref  = psf_ref[i:i+h, j:j+w]
                r    = float(np.clip(_measure_psf(ref[:h, :w]), 1.0, 8.0))
            else:
                r = float(np.clip(psf_r, 1.0, 8.0))
            y = _infer_ns(m, chunk, _encode_psf(r))
            out.append((_blend(chunk, y, ns_amt), i, j))
            if progress_cb:
                progress_cb(offset + k, denom, f"{label} non-stellar")
        plane = _stitch_border_ignore(out, plane.shape)

    return plane


def process_sharpen(
    img_rgb01: np.ndarray, params: dict,
    progress_cb: ProgressCB = None,
    cancel_cb:   Optional[Callable[[], bool]] = None,
) -> np.ndarray:
    use_gpu    = bool(params.get("use_gpu", True))
    separate   = bool(params.get("sharpen_channels_separately", False))
    t_stretch  = bool(params.get("temp_stretch", False))
    target_med = float(params.get("target_median", 0.25))

    m    = load_sharpen_models(use_gpu)
    img3 = np.clip(np.asarray(img_rgb01, np.float32), 0, 1)
    b    = _add_border(img3, 16)

    stretch_needed = t_stretch or float(np.median(b - b.min())) < 0.08
    if stretch_needed:
        b, omin, omeds = _stretch(b, target_med)
    else:
        omin, omeds = None, None

    psf_ref, _, _ = _extract_luminance(b)

    if separate:
        out = np.empty_like(b)
        for c, lbl in enumerate(("R", "G", "B")):
            out[..., c] = _sharpen_plane(m, b[..., c], params, psf_ref,
                                         progress_cb, lbl, cancel_cb)
        sharpened = out
    else:
        y, cb, cr = _extract_luminance(b)
        y2        = _sharpen_plane(m, y, params, psf_ref,
                                   progress_cb, "Luma", cancel_cb)
        sharpened = _merge_luminance(y2, cb, cr)

    if stretch_needed:
        sharpened = _unstretch(sharpened, omeds, omin, target_med)

    return np.clip(_remove_border(sharpened, 16), 0, 1).astype(np.float32, copy=False)


# ---- Denoise ----------------------------------------------------------------

def process_denoise(
    img_rgb01: np.ndarray, params: dict,
    progress_cb: ProgressCB = None,
    cancel_cb:   Optional[Callable[[], bool]] = None,
) -> np.ndarray:
    use_gpu    = bool(params.get("use_gpu", True))
    lite       = bool(params.get("lite", False))
    walking    = bool(params.get("walking", False))
    mode       = str(params.get("denoise_mode", "full"))
    strength   = float(params.get("denoise_strength", 0.5))
    c_str      = float(params.get("denoise_color", strength))
    chunk_size = int(params.get("chunk_size", 256))
    overlap    = int(params.get("overlap", 64))
    t_stretch  = bool(params.get("temp_stretch", False))
    target_med = float(params.get("target_median", 0.25))

    m   = load_denoise_models(use_gpu, lite, walking)
    img = np.asarray(img_rgb01, np.float32)

    mono_input = (
        img.ndim == 2 or
        (img.ndim == 3 and img.shape[2] == 1) or
        (img.ndim == 3 and img.shape[2] == 3 and
         np.max(np.abs(img[..., 0] - img[..., 1])) <= 1e-7 and
         np.max(np.abs(img[..., 0] - img[..., 2])) <= 1e-7)
    )

    if mono_input:
        mono = img[..., 0] if img.ndim == 3 else img
        sn   = t_stretch or float(np.median(mono - mono.min())) < 0.05
        if sn:
            ms, omin, omeds = _stretch(mono, target_med)
        else:
            ms    = mono.astype(np.float32, copy=False)
            omin  = float(mono.min())
            omeds = [float(np.median(ms))]
        ms_b   = _add_border(ms, 16)
        chunks = _split_chunks(ms_b, chunk_size, overlap)
        total  = len(chunks)
        out    = []
        for k, (chunk, i, j) in enumerate(chunks, 1):
            _check_cancel(cancel_cb)
            out.append((_infer_denoise_2d(m, m.mono, chunk), i, j))
            if progress_cb:
                progress_cb(k, total, "Denoising")
        dm  = _stitch_border_ignore(out, ms_b.shape)
        res = np.clip(_blend(ms_b, dm, strength), 0, 1)
        if sn:
            res = _unstretch(res, omeds, omin, target_med)
        res = np.clip(_remove_border(res, 16), 0, 1).astype(np.float32)
        return np.stack([res, res, res], axis=-1)

    sn = t_stretch or float(np.median(img - img.min())) < 0.05
    if sn:
        img_s, omin, omeds = _stretch(img, target_med)
    else:
        img_s = img.astype(np.float32, copy=False)
        omin  = float(img.min())
        omeds = [float(np.median(img[..., c])) for c in range(3)]
    img_b = _add_border(img_s, 16)

    if mode == "separate":
        out_ch = []
        for c in range(3):
            chunks = _split_chunks(img_b[..., c], chunk_size, overlap)
            total  = len(chunks)
            out    = []
            for k, (chunk, i, j) in enumerate(chunks, 1):
                _check_cancel(cancel_cb)
                out.append((_infer_denoise_2d(m, m.mono, chunk), i, j))
                if progress_cb:
                    progress_cb(c * total + k, 3 * total, "Denoising")
            dc = _stitch_border_ignore(out, img_b[..., c].shape)
            out_ch.append(_blend(img_b[..., c], dc, strength))
        den = np.stack(out_ch, axis=-1)

    elif mode == "luminance":
        y, cb, cr = _extract_luminance(img_b)
        chunks    = _split_chunks(y, chunk_size, overlap)
        total     = len(chunks)
        out       = []
        for k, (chunk, i, j) in enumerate(chunks, 1):
            _check_cancel(cancel_cb)
            out.append((_infer_denoise_2d(m, m.mono, chunk), i, j))
            if progress_cb:
                progress_cb(k, total, "Denoising luminance")
        dy  = _stitch_border_ignore(out, y.shape)
        den = _merge_luminance(_blend(y, dy, strength), cb, cr)

    else:  # full: luma via mono model, chroma via colour model
        y, cb, cr = _extract_luminance(img_b)

        chunks = _split_chunks(y, chunk_size, overlap)
        total_l = len(chunks)
        out_l   = []
        for k, (chunk, i, j) in enumerate(chunks, 1):
            _check_cancel(cancel_cb)
            out_l.append((_infer_denoise_2d(m, m.mono, chunk), i, j))
            if progress_cb:
                progress_cb(k, total_l * 2, "Denoising luma")
        dy = _stitch_border_ignore(out_l, y.shape)
        y2 = _blend(y, dy, strength)

        chunks_rgb = _split_chunks(img_b, chunk_size, overlap)
        total_c    = len(chunks_rgb)
        out_c      = []
        for k, (chunk, i, j) in enumerate(chunks_rgb, 1):
            _check_cancel(cancel_cb)
            out_c.append((_infer_denoise_rgb(m, m.color, chunk), i, j))
            if progress_cb:
                progress_cb(total_l + k, total_l * 2, "Denoising colour")
        den_rgb          = _stitch_rgb_border_ignore(out_c, img_b.shape)
        _, cb_d, cr_d    = _extract_luminance(den_rgb)
        den = _merge_luminance(y2, _blend(cb, cb_d, c_str), _blend(cr, cr_d, c_str))

    den = np.clip(den, 0, 1)
    if sn:
        den = _unstretch(den, omeds, omin, target_med)
    return np.clip(_remove_border(den, 16), 0, 1).astype(np.float32, copy=False)


# ---- Super Resolution -------------------------------------------------------

def process_superres(
    img_rgb01: np.ndarray, params: dict,
    progress_cb: ProgressCB = None,
    cancel_cb:   Optional[Callable[[], bool]] = None,
) -> np.ndarray:
    scale   = int(params.get("scale", 2))
    use_gpu = bool(params.get("use_gpu", True))
    border  = 16
    cs, ov  = 256, 64

    m = load_superres_model(scale, use_gpu)
    out_chans: list[np.ndarray] = []

    for c in range(3):
        _check_cancel(cancel_cb)
        chan = img_rgb01[..., c].astype(np.float32, copy=False)
        b    = _add_border(chan, border)

        sn = float(np.median(b)) < 0.08
        if sn:
            bs, omin, omeds = _stretch(b)
        else:
            bs = b; omin = float(b.min()); omeds = [float(np.median(b))]

        # Bicubic pre-upscale via torch (no OpenCV dependency)
        h, w = bs.shape
        t_up = _torch_to_np(F.interpolate(
            _np_to_torch(bs).unsqueeze(0).unsqueeze(0),
            size=(h * scale, w * scale), mode="bicubic", align_corners=False,
        ).squeeze()).astype(np.float32)

        chunks = _split_chunks(t_up, cs, ov)
        total  = len(chunks)
        proc: list = []
        for k, (patch, i, j) in enumerate(chunks, 1):
            _check_cancel(cancel_cb)
            ph, pw  = patch.shape
            patch3  = np.zeros((cs, cs, 3), np.float32)
            patch3[:ph, :pw, 0] = patch[:ph, :pw]
            patch3[:ph, :pw, 1] = patch[:ph, :pw]
            patch3[:ph, :pw, 2] = patch[:ph, :pw]
            out_p   = _infer_superres(m, patch3)
            proc.append((out_p[:ph, :pw], i, j))
            if progress_cb:
                progress_cb(c * total + k, 3 * total, f"Super-res ch {c+1}/3")

        stitched = _stitch_border_ignore(proc, t_up.shape)
        if sn:
            stitched = _unstretch(stitched, omeds, omin)
        out_chans.append(_remove_border(stitched, border * scale))

    return np.clip(np.stack(out_chans, axis=-1), 0, 1).astype(np.float32, copy=False)


# ---- Star Removal (DarkStar) ------------------------------------------------

DARKSTAR_PATHS = (("hybrid_luma_color", "Hybrid Luma + Color (best balance)"),
                  ("color_only",        "Color AI only"),
                  ("mono_per_channel",  "Mono AI per channel"))


def process_darkstar(
    img_rgb01: np.ndarray, params: dict,
    progress_cb: ProgressCB = None,
    cancel_cb:   Optional[Callable[[], bool]] = None,
) -> tuple[np.ndarray, Optional[np.ndarray]]:
    """Returns (starless, stars_only_or_None).

    SetiAstroSuite Pro's own Dark Star (darkstar_engine._darkstar_impl, which AI5 Dark Star runs
    too): its linear-data test and stretch, its processing paths (on a colour image Hybrid,
    Colour only or Mono per channel, see DARKSTAR_PATHS; a mono image takes the mono net),
    batching and tiling, on the image reflect-padded by 64 px as SASpro's star removal does."""
    dse      = _CC5.darkstar_engine
    use_gpu  = bool(params.get("use_gpu", True))
    chunk_sz = int(params.get("chunk_size", 512))
    overlap  = int(params.get("overlap", 64))
    mode     = str(params.get("darkstar_mode", "unscreen"))
    path     = str(params.get("darkstar_path", "hybrid_luma_color"))
    want_so  = bool(params.get("output_stars_only", False))

    img = np.clip(np.asarray(img_rgb01, np.float32), 0, 1)
    same_rg  = np.allclose(img[..., 0], img[..., 1], rtol=0, atol=1e-6)
    same_rb  = np.allclose(img[..., 0], img[..., 2], rtol=0, atol=1e-6)
    is_color = not (same_rg and same_rb)
    x    = img if is_color else img[..., 0]
    h, w = x.shape[:2]

    m = load_darkstar_models(use_gpu, is_color and path != "mono_per_channel")
    models = dse.DarkStarModels(device=m.device, is_onnx=m.is_onnx, mono_model=m.mono,
                                color_model=m.color, torch=torch, chunk_size=chunk_sz)
    ds_params = dse.DarkStarParams(use_gpu=use_gpu,
                                   chunk_size=dse._cap_chunk_size_for_device(m.device, chunk_sz),
                                   overlap_frac=overlap / max(1, chunk_sz), mode=mode,
                                   processing_path=path)

    def pcb(done, total, stage):
        if cancel_cb and cancel_cb():
            return False                          # the engine raises EngineCancelled
        if progress_cb:
            progress_cb(done, total, stage)

    rs = _CC5.remove_stars
    try:
        starless, _, _ = dse._darkstar_impl(rs._pad_reflect(x, 64), models=models,
                                            params=ds_params, progress_cb=pcb, status_cb=print)
    except _CC5._backend_guard.EngineCancelled:
        raise RuntimeError("Processing cancelled.") from None
    starless = rs._crop_unpad(np.asarray(starless, np.float32), 64, h, w)
    if not is_color:
        starless = np.repeat(starless.reshape(h, w, 1), 3, axis=2)

    so = stars_only_layer(img, starless, mode) if want_so else None
    return starless, so


# ---- Satellite Trail Removal ------------------------------------------------

def _infer_sat_classify(m: SatelliteModels, tile_rgb: np.ndarray) -> bool:
    """Run dual-classifier detection. Returns True if a satellite trail is present."""
    device = m.device
    # Resize to 256×256 for the classifiers (replicates torchvision ToTensor+Resize)
    t = _np_to_torch(np.transpose(tile_rgb.astype(np.float32), (2, 0, 1))).unsqueeze(0)
    t = F.interpolate(t, size=(256, 256), mode="bilinear", align_corners=False).to(device)

    with torch.no_grad():
        o1 = float(m.detect1(t).item())
    if o1 <= 0.5:
        return False
    with torch.no_grad():
        o2 = float(m.detect2(t).item())
    return o2 > 0.25


def _infer_sat_remove(m: SatelliteModels, tile_rgb: np.ndarray) -> np.ndarray:
    tile_rgb = np.asarray(tile_rgb, np.float32)
    h0, w0   = tile_rgb.shape[:2]

    ph = (-h0) % 16
    pw = (-w0) % 16
    if ph or pw:
        tile_rgb = np.pad(tile_rgb, ((0, ph), (0, pw), (0, 0)), mode="reflect")

    nchw = np.ascontiguousarray(
               np.transpose(tile_rgb, (2, 0, 1))[None, ...])   # (1,3,Hp,Wp)

    if m.is_onnx:
        nchw, fh, fw = _ort_pad(nchw)
        img_name = m.remover.get_inputs()[0].name
        out_name = m.remover.get_outputs()[0].name
        raw = m.remover.run([out_name], {img_name: nchw})[0]
        y   = np.transpose(raw[0], (1, 2, 0))[:fh, :fw]
    else:
        t = _np_to_torch(nchw).to(m.device)
        with torch.no_grad(), _autocast(m.device):
            y = _torch_to_np(m.remover(t).squeeze(0))
        y = np.transpose(y, (1, 2, 0))

    return np.clip(y[:h0, :w0], 0.0, 1.0).astype(np.float32, copy=False)

def _sat_clip_trail(processed: np.ndarray, original: np.ndarray,
                    sensitivity: float) -> np.ndarray:
    """Mask-based trail clipping from the original SASpro logic."""
    trail_only = original - processed
    mean_val   = float(np.mean(trail_only))
    clipped    = np.clip((trail_only - mean_val) * 10.0, 0.0, 1.0)
    mask       = np.where(clipped < sensitivity, 0.0, 1.0).astype(np.float32)
    return np.clip(original - mask, 0.0, 1.0)


def process_satellite(
    img_rgb01: np.ndarray, params: dict,
    progress_cb: ProgressCB = None,
    cancel_cb:   Optional[Callable[[], bool]] = None,
) -> tuple[np.ndarray, bool]:
    """
    Returns (cleaned_image, trail_was_detected).
    Luminance mode processes only the Y channel; full mode processes all three.
    """
    use_gpu     = bool(params.get("use_gpu", True))
    mode        = str(params.get("sat_mode", "full"))
    clip_trail  = bool(params.get("clip_trail", True))
    sensitivity = float(params.get("sensitivity", 0.1))
    chunk_size  = int(params.get("chunk_size", 256))
    overlap     = int(params.get("overlap", 64))
    t_stretch   = bool(params.get("temp_stretch", True))
    target_med  = float(params.get("target_median", 0.25))
    border      = 16

    m   = load_satellite_models(use_gpu)
    img = np.clip(np.asarray(img_rgb01, np.float32), 0, 1)

    def _should_stretch(x: np.ndarray) -> bool:
        return bool(np.median(x - float(x.min())) < 0.05)

    def _process_rgb(rgb: np.ndarray) -> tuple[np.ndarray, bool]:
        """Tile, detect, remove on a stretched HxWx3 array. Returns (result, detected)."""
        rgb_b  = _add_border(rgb, border)
        chunks = _split_chunks(rgb_b, chunk_size, overlap)
        total  = len(chunks)
        out_tiles: list = []
        detected_any = False

        for k, (tile, i, j) in enumerate(chunks, 1):
            _check_cancel(cancel_cb)
            tile_f = tile.astype(np.float32, copy=False)
            if _infer_sat_classify(m, tile_f):
                detected_any = True
                pred = _infer_sat_remove(m, tile_f)
                final = _sat_clip_trail(pred, tile_f, sensitivity) if clip_trail else pred
            else:
                final = tile_f
            out_tiles.append((final, i, j))
            if progress_cb:
                progress_cb(k, total, "Satellite removal")

        result = _stitch_rgb_border_ignore(out_tiles, rgb_b.shape, border=border)

        # Restore image edges unchanged (SASpro behaviour)
        if border > 0:
            result[:border,  :, :] = rgb_b[:border,  :, :]
            result[-border:, :, :] = rgb_b[-border:, :, :]
            result[:, :border,  :] = rgb_b[:, :border,  :]
            result[:, -border:, :] = rgb_b[:, -border:, :]

        result = np.clip(result, 0, 1)
        if not detected_any:
            return rgb_b.astype(np.float32, copy=False), False
        return result, True

    if mode == "luminance":
        y, cb, cr = _extract_luminance(img)
        sn = t_stretch or _should_stretch(y)
        if sn:
            y_s, omin, omeds = _stretch(y, target_med)
        else:
            y_s = y; omin = float(y.min()); omeds = [float(np.median(y))]

        y3 = np.stack([y_s, y_s, y_s], axis=-1)
        out3, detected = _process_rgb(y3)
        out_y = out3[..., 0]
        if sn:
            out_y = _unstretch(out_y, omeds, omin, target_med)
        out_y = np.clip(_remove_border(out_y, border), 0, 1)
        result = np.clip(_merge_luminance(out_y, cb, cr), 0, 1).astype(np.float32, copy=False)

    else:  # full
        sn = t_stretch or _should_stretch(img)
        if sn:
            img_s, omin, omeds = _stretch(img, target_med)
        else:
            img_s = img; omin = float(img.min()); omeds = [float(np.median(img[..., c])) for c in range(3)]

        out_rgb, detected = _process_rgb(img_s)
        if sn:
            out_rgb = _unstretch(out_rgb, omeds, omin, target_med)
        result = np.clip(_remove_border(out_rgb, border), 0, 1).astype(np.float32, copy=False)

    return result, detected

# =============================================================================
# Siril image I/O helpers
# =============================================================================

def siril_get_image(siril) -> tuple[np.ndarray, bool, bool]:
    """
    Fetch image from Siril and normalise to HxWx3 float32 [0,1].
    Returns (img_hwx3, was_mono, was_planar).
    Siril can return either (H,W), (H,W,C) or (C,H,W).
    """
    raw       = siril.get_image_pixeldata()
    orig_dtype = raw.dtype
    is_uint16  = (orig_dtype == np.uint16)

    if is_uint16:
        raw = raw.astype(np.float32) / 65535.0
    else:
        raw = raw.astype(np.float32, copy=False)

    was_planar = False
    was_mono   = False

    if raw.ndim == 2:
        was_mono = True
        img      = np.stack([raw, raw, raw], axis=-1)
    elif raw.ndim == 3 and raw.shape[0] in (1, 3) and raw.shape[0] < raw.shape[1]:
        # Channels-first (C,H,W)
        was_planar = True
        was_mono   = raw.shape[0] == 1
        img        = np.transpose(raw, (1, 2, 0))
        if was_mono:
            img = np.concatenate([img, img, img], axis=-1)
    elif raw.ndim == 3 and raw.shape[2] == 1:
        was_mono = True
        img      = np.concatenate([raw, raw, raw], axis=-1)
    elif raw.ndim == 3 and raw.shape[2] == 3:
        img = raw
    else:
        raise ValueError(f"Unsupported pixel data shape: {raw.shape}")

    return np.clip(img, 0, 1), was_mono, was_planar, is_uint16


def siril_set_image(siril, result: np.ndarray,
                    was_mono: bool, was_planar: bool, is_uint16: bool) -> None:
    """
    Write processed HxWx3 float32 array back to Siril in the original format.
    """
    out = result.astype(np.float32, copy=False)

    if was_mono:
        out = out[..., 0]          # back to 2-D

    if was_planar and out.ndim == 3:
        out = np.transpose(out, (2, 0, 1))

    if is_uint16:
        out = (np.clip(out, 0, 1) * 65535.0).astype(np.uint16)

    with siril.image_lock():
        siril.set_image_pixeldata(out)



def stars_only_layer(img: np.ndarray, starless: np.ndarray, mode: str = "unscreen") -> np.ndarray:
    """The stars removed from img: img - starless ("additive"), or the layer that screens
    back onto the starless image to give img ("unscreen")."""
    img      = np.clip(np.asarray(img, np.float32), 0, 1)
    starless = np.clip(np.asarray(starless, np.float32), 0, 1)
    if mode == "additive":
        return np.clip(img - starless, 0, 1).astype(np.float32, copy=False)
    denom = np.maximum(1.0 - starless, 1e-6)
    return np.clip((img - starless) / denom, 0, 1).astype(np.float32, copy=False)


def save_beside(siril, extra: np.ndarray, was_mono: bool, was_planar: bool,
                     is_uint16: bool, prefix: str, filter_name: str) -> str:
    """Save a second picture of a run (a stars-only layer, a dust map) as <prefix><image file
    name>, beside the image, with the image's own header and FILTER set to filter_name.
    The picture is HxWx3 in 0 - 1, as siril_get_image() gives. Returns the file name."""
    image = siril.get_image(with_pixels=False)   # metadata only
    lines = image.header.split('\n')
    lines = [line for line in lines if not line.strip().startswith('END')]
    while lines and not lines[-1].strip():
        lines.pop()
    header_dict = fits.Header.fromstring('\n'.join(lines), sep='\n')
    header_dict["FILTER"] = filter_name
    hdu = fits.PrimaryHDU(header=header_dict)
    hdu.header.remove('BG-PTS', ignore_missing=True)   # broken GraXpert header card, if present
    hdu.verify('silentfix')
    header_str = hdu.header.tostring(sep='\n')
    savename = prefix + Path(siril.get_image_filename()).name
    out = np.asarray(extra, np.float32)
    if was_mono and out.ndim == 3:
        out = out[..., 0]
    if was_planar and out.ndim == 3:
        out = np.transpose(out, (2, 0, 1))
    if is_uint16:
        out = (np.clip(out, 0, 1) * 65535.0).astype(np.uint16)
    siril.save_image_file(out, header_str, filename=savename)
    return savename


# =============================================================================
# Cosmic Clarity 5 (AI5): licence key, model storage, and the calls the script makes
# =============================================================================
#
# Contributed by Franklin Marek (SetiAstro).
#
# The Cosmic Clarity 5 models are proprietary and are sold separately. They are
# downloaded encrypted and are unlocked, in memory only, by a personal licence
# key: a decrypted model is never written to disk, and nothing is sent anywhere
# when AI5 runs (only the model download uses the network). Nothing in this
# section is needed for AI4, which works the same with or without a licence.
#
# The AI5 engine itself is SetiAstroSuite Pro's own code, in the generated
# section near the end of this file ("Cosmic Clarity 5 engine"). This section
# is what the script adds around it: where the key and the models are kept, and
# one call each for the GUI, the worker thread and the CLI.

AI5_PAGE_URL  = "https://www.setiastro.com/cosmic-clarity-ai5"
AI5_TERMS_URL = "https://www.setiastro.com/cosmic-clarity-ai5-terms"

# The two notices SetiAstroSuite Pro shows where a key is entered. Same words here.
AI5_PRIVACY_NOTE = ("The key is checked on this computer. Nothing about you, your key "
                    "or your images is sent anywhere.")
AI5_TERMS_NOTE   = ("Cosmic Clarity 5 is used under its licence terms: the key is yours "
                    "alone, and the models may not be copied, shared, or used to train "
                    "other AI models.")

# The processing modes that have AI5 models, and what the progress bar calls them.
# (Satellite removal has no AI5 model. "dust" is AI5 only.)
AI5_STAGES: dict[str, str] = {
    "sharpen":  "AI5 Sharpen",
    "denoise":  "AI5 Denoise",
    "superres": "AI5 Super Resolution",
    "darkstar": "AI5 Star Removal",
    "dust":     "AI5 Dust and Donut Remover",
}

_CC5 = types.SimpleNamespace()       # the engine's parts; filled by _cc5_build_all() (generated section)
_CC5_ERROR: str = "the AI5 engine section has not been loaded"   # "" once AI5 can be used in this run
_CC5_TLS = threading.local()         # .own = True while this script writes a key or downloads models
_CC5_CONFIG_DIR: Optional[Path] = None
_CC5_SASPRO_MODELS: dict = {}        # {"root": Path or None}: looked up once per run


def _cc5_namespace(names: dict) -> types.SimpleNamespace:
    """What each _cc5_build_*() of the generated section returns: its definitions, as attributes."""
    return types.SimpleNamespace(**names)


# ---- Stand-ins for the four SetiAstroSuite Pro modules the engine section does not carry -----------

def _cc5_import_torch(**_unused):
    """SASpro picks and installs its own torch here. In Siril, torch is the one sirilpy set up."""
    return torch


def _cc5_mps_is_usable(torch=None) -> bool:
    """True only on Apple Silicon with a working MPS backend (an Intel Mac can report MPS as available and
    then fail on first use). Copied from SASpro's runtime_torch.mps_is_usable, unchanged. The AI5 engine asks it
    before it uses the MPS device that sirilpy's TorchHelper chose (_backend_guard.ai5_device)."""
    import platform
    if platform.system() != "Darwin":
        return False
    m = platform.machine().lower()
    if not ("arm64" in m or "aarch64" in m):
        return False
    try:
        if torch is None:
            import torch as _t
            torch = _t
        b = getattr(getattr(torch, "backends", None), "mps", None)
        return bool(b and torch.backends.mps.is_available())
    except Exception:
        return False


def _cc5_free_bytes(folder) -> Optional[int]:
    """Free space where `folder` is (or will be). Copied from SASpro's data_locations.free_bytes."""
    p = Path(folder)
    while not p.exists() and p.parent != p:
        p = p.parent
    try:
        return shutil.disk_usage(p).free
    except OSError:
        return None


# ---- Where the licence key and the encrypted models are kept --------------------------------------
#
#   key      <Siril config dir>/CosmicClarity_Native/ai5_licence.key   (beside settings.json)
#   models   <models directory>/ai5/                                    (see the Models tab)
#
# A user who already has Cosmic Clarity 5 in SetiAstroSuite Pro does not need a second key entry or
# a second download: when this script has no key / no AI5 models of its own, it uses SASpro's, and
# only ever READS them. Everything this script writes (a key entered here, a download started here)
# goes to its own folders, or to the models directory the user chose on the Models tab.

def _cc5_own_config_dir() -> Path:
    """This script's own settings folder; a licence key entered here is kept in it."""
    global _CC5_CONFIG_DIR
    if _CC5_CONFIG_DIR is None:
        base: Optional[Path] = None
        try:
            if _SIRIL_IFACE is not None:
                base = Path(_SIRIL_IFACE.get_siril_configdir())
        except Exception:
            base = None
        if base is None:
            if sys.platform == "win32":
                base = Path(os.environ.get("LOCALAPPDATA",
                            str(Path.home() / "AppData" / "Local"))) / "siril"
            elif sys.platform == "darwin":
                base = Path.home() / "Library" / "Application Support" / "siril"
            else:
                base = Path(os.environ.get("XDG_CONFIG_HOME",
                            str(Path.home() / ".config"))) / "siril"
        _CC5_CONFIG_DIR = base / "CosmicClarity_Native"
    return _CC5_CONFIG_DIR


def _cc5_saspro_root() -> Optional[Path]:
    """SetiAstroSuite Pro's per-user data folder, when there is one on this computer."""
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))
    root = base / "SASpro"
    try:
        return root if root.is_dir() else None
    except OSError:
        return None


def _cc5_wanted_files(manifest: dict) -> list:
    """The entries of an AI5 download list that this script uses: the models its AI5 engine asks for,
    by name, and their ONNX Runtime twins. Anything else in the list (a model newer than this
    script, a file for another program) is skipped: it is not downloaded, "the models are here" does
    not wait for it, and it is never deleted. The engine section's missing_files() calls this, and
    then applies its own rule: the ONNX twins count only on a computer that uses them."""
    files = [e for e in (manifest.get("files") or []) if isinstance(e, dict)]
    try:
        names = set(_CC5.ai5_engine.AI5_MODELS.values())
        names |= {_CC5.ai5_onnx.onnx_name(n) for n in names}
    except Exception:
        names = set()
    return [e for e in files if e.get("name") in names] if names else files


def _cc5_files_here(manifest: dict) -> list:
    """_cc5_wanted_files(), less the files this computer does not use: the ONNX Runtime twins count
    only where the engine section's own rule (ai5_license.wanted_sets) asks for them."""
    sets = set(_CC5.ai5_license.wanted_sets())
    return [e for e in _cc5_wanted_files(manifest) if e.get("set") is None or e["set"] in sets]


def _cc5_folder_complete(folder: Path) -> bool:
    """True when `folder` holds an AI5 download list and every file of it that this script uses on
    this computer, at its full size."""
    try:
        listing = json.loads((folder / "ai5_manifest.json").read_text(encoding="utf-8"))
        files = _cc5_files_here(listing)
        return bool(files) and all(
            (folder / e["file"]).stat().st_size == int(e["enc_size"]) for e in files)
    except Exception:
        return False


def _cc5_saspro_models_root() -> Optional[Path]:
    """SetiAstroSuite Pro's models folder, when it holds a complete set of AI5 models; else None.
    Looked up once per run, and only ever read from."""
    if "root" not in _CC5_SASPRO_MODELS:
        found: Optional[Path] = None
        sas = _cc5_saspro_root()
        if sas is not None:
            try:
                chosen = json.loads((sas / "locations.json").read_text(encoding="utf-8"))
            except Exception:
                chosen = {}
            if not isinstance(chosen, dict):
                chosen = {}
            candidates: list[Path] = []
            if chosen.get("models_dir"):
                candidates.append(Path(str(chosen["models_dir"])))
            runtime = (os.environ.get("SASPRO_RUNTIME_DIR") or chosen.get("runtime_dir")
                       or str(sas / "runtime"))
            try:
                candidates += sorted((p / "models" for p in Path(str(runtime)).glob("py3*")),
                                     reverse=True)
            except OSError:
                pass
            for folder in candidates:
                if _cc5_folder_complete(folder / "ai5"):
                    found = folder
                    break
        _CC5_SASPRO_MODELS["root"] = found
    return _CC5_SASPRO_MODELS["root"]


def _cc5_data_root() -> Path:
    """The folder ai5_licence.key is read from (stands in for SASpro's data_locations.default_root)."""
    own = _cc5_own_config_dir()
    if getattr(_CC5_TLS, "own", False):
        return own
    name = _CC5.ai5_license.LICENCE_FILE_NAME
    if (own / name).is_file() or (own / (name + ".removed")).exists():
        return own                              # a key entered here, or the user removed the licence here
    sas = _cc5_saspro_root()
    if sas is not None and (sas / name).is_file():
        return sas                              # SetiAstroSuite Pro's activation on this computer (read only)
    return own


def _cc5_models_root() -> Path:
    """The folder whose 'ai5' subfolder holds the encrypted models (stands in for SASpro's
    model_manager.models_root)."""
    own = models_dir()
    if getattr(_CC5_TLS, "own", False) or models_dir_override() is not None:
        return own                              # this script is writing, or the user chose the folder
    if (own / "ai5" / "ai5_manifest.json").is_file():
        return own
    return _cc5_saspro_models_root() or own     # SetiAstroSuite Pro's complete set (read only), else ours


@contextmanager
def _cc5_own_folders():
    """While this script writes (a key, a download): its own folders only, never SetiAstroSuite Pro's."""
    before = getattr(_CC5_TLS, "own", False)
    _CC5_TLS.own = True
    try:
        yield
    finally:
        _CC5_TLS.own = before


_CC5.runtime_torch  = types.SimpleNamespace(import_torch=_cc5_import_torch,
                                            np_to_torch=_np_to_torch,
                                            torch_to_np=_torch_to_np,
                                            mps_is_usable=_cc5_mps_is_usable)
_CC5.data_locations = types.SimpleNamespace(default_root=lambda: _cc5_data_root(),
                                            free_bytes=_cc5_free_bytes)
_CC5.model_manager  = types.SimpleNamespace(models_root=lambda: str(_cc5_models_root()))


def _cc5_nvidia_driver_present() -> bool:
    """Stand-in for SASpro's quick_stack_gpu.nvidia_driver_present(). The ONNX part of the engine
    section asks it one thing, with CUDA_VISIBLE_DEVICES set: "is that hiding an NVIDIA card?"
    (then DirectML is not tried; see _ort_cuda_hidden)."""
    return _ort_cuda_hidden()


_CC5.quick_stack_gpu = types.SimpleNamespace(nvidia_driver_present=_cc5_nvidia_driver_present)


# ---- What AI5 runs on: the torch and the ONNX Runtime that sirilpy installed ---------------------
#
# The AI5 nets run in PyTorch on whatever accelerator sirilpy's TorchHelper finds (CUDA, which
# includes ROCm builds for AMD, MPS on Apple Silicon, XPU on Intel). Where torch has none, the
# ONNX Runtime versions of the nets run on whatever GPU provider sirilpy's ONNXHelper finds
# (DirectML, CUDA, ROCm / MIGraphX, OpenVINO). torch-directml is not used for AI5: as in SASpro,
# a Windows computer without CUDA runs AI5 through ONNX Runtime's DirectML. The Inference
# backend setting applies: Prefer Torch never uses the ONNX files; Prefer ONNX Runtime uses them
# in place of a torch GPU when they are on this computer (it does not make them a download).
# Use GPU off is always PyTorch on the CPU.

# CoreML compiles a model into files on disk; the AI5 models are decrypted in memory only and are
# never written to disk, so AI5 does not use it. (An Apple Silicon Mac runs AI5 on MPS instead.)
_CC5_ORT_EXCLUDED = ("CoreMLExecutionProvider",)


def _cc5_ort_gpu_providers() -> list:
    """The GPU providers of ONNX Runtime that AI5 may use, best first, as (name, options)
    pairs; [] when there is none (or no ONNX Runtime). DirectML is left out once a lost device
    has switched it off for this session (the engine's dml_disabled)."""
    try:
        dml_off = _CC5._backend_guard.dml_disabled()
    except Exception:
        dml_off = False
    return [(n, o) for n, o in _ort_providers(True)
            if n != "CPUExecutionProvider" and n not in _CC5_ORT_EXCLUDED
            and not (n == "DmlExecutionProvider" and dml_off)]


def _cc5_torch_gpu():
    """The torch GPU AI5 can run on (CUDA, MPS, XPU), or None."""
    dev = get_device(True)
    return dev if device_kind(dev) in ("cuda", "mps", "xpu") else None


def _cc5_onnx_set_here() -> bool:
    """Are the ONNX twins of all the AI5 nets that have one on this computer?"""
    try:
        onnx = _CC5.ai5_onnx
        names = [n for n in _CC5.ai5_engine.AI5_MODELS.values() if n != _CC5.ai5_dust.DUST_MODEL]
        return all(onnx.usable(n) for n in names)
    except Exception:
        return False


def _cc5_torch_device(use_gpu: bool, onnx_twins: bool = True):
    """The torch device for an AI5 run. The CPU means the ONNX Runtime twins are used, if they
    are on this computer and Use GPU is on (the engine's load_net_for). onnx_twins=False for a
    tool that has no ONNX twin (Dust): Prefer ONNX Runtime then leaves it on the torch GPU."""
    cpu = torch.device("cpu")
    if not use_gpu:
        return cpu
    if (onnx_twins and _BACKEND_PREF == "onnx" and _cc5_ort_gpu_providers()
            and _cc5_onnx_set_here()):
        return cpu
    return _cc5_torch_gpu() or cpu


def _cc5_onnx_wanted() -> bool:
    """Does this computer use the AI5 ONNX model files (and so download them)? Yes when torch
    has no GPU that AI5 can use and ONNX Runtime has one. This depends on the computer only,
    not on the Inference backend setting, so the GUI and the CLI agree on which files make the
    AI5 models complete."""
    if _cc5_torch_gpu() is not None:   # asked first: it is cheap, the ONNX Runtime probe is not
        return False
    return bool(_cc5_ort_gpu_providers())


# ---- The calls the GUI, the worker and the CLI make ------------------------------------------------

def ai5_error() -> str:
    """Why AI5 cannot be used in this run (a Python package is missing), or "" when it can."""
    return _CC5_ERROR


def ai5_status() -> dict:
    """The licence and the models on this computer.
      licensed, name            is there a valid key, and the name on it ("Licensed to ...")
      models_ready, release, models, folder
      files, uses_onnx          how many model files this computer uses, and whether the ONNX Runtime
                                twins are among them (ONNX Runtime with a GPU provider, and no
                                torch GPU for AI5: see _cc5_onnx_wanted)
      shared_licence, shared_models   True when SetiAstroSuite Pro's key / models are the ones in use
      error                     why AI5 cannot be used in this run, "" when it can"""
    out = {"licensed": False, "name": None, "models_ready": False, "release": None, "models": [],
           "folder": "", "files": 0, "uses_onnx": False,
           "shared_licence": False, "shared_models": False, "error": _CC5_ERROR}
    if _CC5_ERROR:
        return out
    try:
        st = _CC5.ai5_license.status()
        for key in ("licensed", "name", "models_ready", "release", "models", "folder"):
            out[key] = st.get(key)
        out["shared_licence"] = bool(out["licensed"]) and _cc5_data_root() != _cc5_own_config_dir()
        out["shared_models"]  = _cc5_models_root() != models_dir()
        lic  = _CC5.ai5_license
        sets = tuple(lic.wanted_sets())
        out["uses_onnx"] = _CC5.ai5_onnx.ONNX_SET in sets
        listing = lic.read_local_manifest()
        if listing:
            out["files"] = len(_cc5_files_here(listing))
    except Exception as exc:
        out["error"] = f"{type(exc).__name__}: {exc}"
    return out


def ai5_ready(stage: str, preset: Optional[dict] = None) -> tuple[bool, str]:
    """(True, "") when this stage can run with AI5 now, else (False, why): no licence, models not
    downloaded, or a model that needs a newer release of the AI5 models."""
    if _CC5_ERROR:
        return False, "Cosmic Clarity 5 is not available in this run: " + _CC5_ERROR
    try:
        engine = _CC5.ai5_engine
        ok, why = engine.ready(engine.needs(stage, preset or {}))
        return bool(ok), str(why)
    except Exception as exc:
        return False, f"Cosmic Clarity 5 could not be checked ({type(exc).__name__}: {exc})."


def ai5_save_licence(text: str) -> dict:
    """Check a licence key and, when it is good, keep it in this script's own folder.
    Returns the licence's details; raises the engine's LicenceError (str() is for the user)."""
    if _CC5_ERROR:
        raise RuntimeError("Cosmic Clarity 5 is not available in this run: " + _CC5_ERROR)
    lic = _CC5.ai5_license
    with _cc5_own_folders():
        info = lic.save_licence(text)
        try:
            (_cc5_own_config_dir() / (lic.LICENCE_FILE_NAME + ".removed")).unlink()
        except OSError:
            pass
    return info


def ai5_remove_licence() -> None:
    """Forget the licence in this script. A key that SetiAstroSuite Pro holds is not touched: a small
    marker file makes this script stop using it. The downloaded models stay."""
    if _CC5_ERROR:
        return
    lic = _CC5.ai5_license
    with _cc5_own_folders():
        lic.clear_licence()
        try:
            own = _cc5_own_config_dir()
            own.mkdir(parents=True, exist_ok=True)
            (own / (lic.LICENCE_FILE_NAME + ".removed")).write_text("", encoding="ascii")
        except OSError:
            pass


def ai5_sync_models(progress=None, should_cancel=None) -> dict:
    """Download the AI5 models, or bring them up to the current release, into this script's own models
    folder. progress(bytes done, bytes in all, text). Needs no licence (the files are useless without
    one). Raises the engine's DownloadError / DownloadCancelled."""
    if _CC5_ERROR:
        raise RuntimeError("Cosmic Clarity 5 is not available in this run: " + _CC5_ERROR)
    with _cc5_own_folders():
        return _CC5.ai5_license.sync_models(progress=progress, should_cancel=should_cancel)


def process_ai5(
    stage: str, img_rgb01: np.ndarray, was_mono: bool, params: dict,
    progress_cb: ProgressCB = None,
    cancel_cb:   Optional[Callable[[], bool]] = None,
) -> tuple[np.ndarray, Optional[np.ndarray], str]:
    """One Cosmic Clarity 5 stage on the image as siril_get_image() returns it (HxWx3 float32).

    Returns (result, second picture or None, the engine's one-line report), both pictures HxWx3.
    The second picture is the star layer (image − starless) for "darkstar" and the dust map for "dust".
    A mono image goes to the engine as mono, as SASpro passes it (its colour-only rules then stay
    off), and comes back with three equal channels, which siril_set_image() turns back into mono.
    The result of "superres" is `scale` times larger. params["ai5_preset"] holds the engine's own
    settings (see run_stage in the engine section); a missing one means SASpro's default.
    """
    if _CC5_ERROR:
        raise RuntimeError("Cosmic Clarity 5 is not available in this run: " + _CC5_ERROR)
    engine = _CC5.ai5_engine
    label  = AI5_STAGES[stage]
    preset = dict(params.get("ai5_preset") or {})
    src    = np.asarray(img_rgb01, np.float32)
    if was_mono and src.ndim == 3:
        src = src[..., 0]
    src = np.ascontiguousarray(src)

    def _progress(done, total) -> None:
        if progress_cb:
            progress_cb(int(done), max(int(total), 1), label)

    def _cancelled() -> bool:
        return bool(cancel_cb and cancel_cb())

    def _run(use_gpu: bool):
        return engine.run_stage(stage, src, preset, use_gpu=use_gpu,
                                progress=_progress, cancelled=_cancelled)

    use_gpu = bool(params.get("use_gpu", True))
    try:
        try:
            out, second, info = _run(use_gpu)
        except (engine.Cancelled, engine.AI5NotReady, _CC5.ai5_license.Ai5Error):
            raise
        except Exception as exc:
            # AI5 was made and tested on CUDA and the CPU. On XPU, which it has not been tested
            # on, a failure is not the end of the run: say why, and run it on the CPU. (A run
            # that fails on MPS has already been started again on the CPU by the engine's
            # mps_fallback.)
            dev = _cc5_torch_device(use_gpu)
            if device_kind(dev) != "xpu":
                raise
            print(f"Cosmic Clarity 5 could not run on {device_kind(dev).upper()} "
                  f"({type(exc).__name__}: {exc}). Running it again on the CPU.")
            out, second, info = _run(False)
    except engine.Cancelled:
        raise RuntimeError("Processing cancelled.") from None
    except (engine.AI5NotReady, _CC5.ai5_license.Ai5Error) as exc:
        raise RuntimeError(str(exc)) from None

    def _rgb(a) -> Optional[np.ndarray]:
        if a is None:
            return None
        a = np.asarray(a, np.float32)
        if a.ndim == 3 and a.shape[2] == 1:
            a = a[..., 0]
        return np.stack([a, a, a], axis=-1) if a.ndim == 2 else a

    return _rgb(out), _rgb(second), str(info)


def run_ai5(
    siril, stage: str, img_rgb01: np.ndarray,
    was_mono: bool, was_planar: bool, is_uint16: bool, params: dict,
    progress_cb: ProgressCB = None,
    cancel_cb:   Optional[Callable[[], bool]] = None,
    log: Callable[[str], None] = print,
) -> None:
    """Run one AI5 stage and write the result to Siril: the whole job, for the worker and the CLI.
    Mono stays mono and 16-bit stays 16-bit, for Super Resolution too."""
    result, second, info = process_ai5(stage, img_rgb01, was_mono, params,
                                       progress_cb=progress_cb, cancel_cb=cancel_cb)
    if cancel_cb and cancel_cb():
        # Cancel was pressed while the engine's last step ran (it looks between tiles and steps,
        # and a small image is one tile). "Cancelled" must mean the image was not changed.
        raise RuntimeError("Processing cancelled.")
    log(info)
    siril_set_image(siril, result, was_mono, was_planar, is_uint16)

    if stage == "darkstar" and params.get("output_stars_only"):
        so = stars_only_layer(img_rgb01, result, str(params.get("darkstar_mode", "unscreen")))
        name = save_beside(siril, so, was_mono, was_planar, is_uint16, "starmask_", "starless")
        log(f"Starmask layer computed and saved as {name}.")

    if stage == "dust" and second is not None and params.get("dust_map"):
        name = save_beside(siril, second, was_mono, was_planar, is_uint16, "dustmap_", "dustmap")
        log(f"Dust map saved as {name}.")


# =============================================================================
# Worker thread (keeps the GUI responsive during processing)
# =============================================================================

class ProcessWorker(QThread):
    progress_signal = pyqtSignal(int, int, str)   # done, total, label
    log_signal      = pyqtSignal(str)
    finished_signal = pyqtSignal(bool, str)        # success, message

    def __init__(self, mode: str, params: dict, siril):
        super().__init__()
        self.mode   = mode
        self.params = params
        self.siril  = siril
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def _cancelled(self) -> bool:
        return self._cancel

    def _progress(self, done: int, total: int, label: str) -> None:
        self.progress_signal.emit(done, total, label)

    def run(self):
        try:
            img, was_mono, was_planar, is_uint16 = siril_get_image(self.siril)

            self.log_signal.emit(
                f"Image: {img.shape[1]}×{img.shape[0]} px  "
                f"{'mono' if was_mono else 'colour'}  "
                f"{'uint16' if is_uint16 else 'float32'}"
            )

            self.siril.undo_save_state(f"Cosmic Clarity – {self.mode}")

            if self.params.get("ai5"):
                # Cosmic Clarity 5: sharpen, denoise, superres, darkstar or dust
                run_ai5(self.siril, self.mode, img, was_mono, was_planar, is_uint16,
                        self.params, progress_cb=self._progress,
                        cancel_cb=self._cancelled, log=self.log_signal.emit)

            elif self.mode == "sharpen":
                result = process_sharpen(img, self.params,
                                            progress_cb=self._progress,
                                            cancel_cb=self._cancelled)
                siril_set_image(self.siril, result, was_mono, was_planar, is_uint16)

            elif self.mode in ("denoise", "denoise_lite", "denoise_1w"):
                p = dict(self.params)
                p["lite"]    = (self.mode == "denoise_lite")
                p["walking"] = (self.mode == "denoise_1w")
                result = process_denoise(img, p,
                                            progress_cb=self._progress,
                                            cancel_cb=self._cancelled)
                siril_set_image(self.siril, result, was_mono, was_planar, is_uint16)

            elif self.mode == "superres":
                result = process_superres(img, self.params,
                                            progress_cb=self._progress,
                                            cancel_cb=self._cancelled)
                # result is (H*scale, W*scale, 3) — sirilpy expects (C, H, W)
                out = np.transpose(result.astype(np.float32, copy=False), (2, 0, 1))
                with self.siril.image_lock():
                    self.siril.set_image_pixeldata(out)

            elif self.mode == "darkstar":
                starless, so = process_darkstar(img, self.params,
                                                progress_cb=self._progress,
                                                cancel_cb=self._cancelled)
                siril_set_image(self.siril, starless, was_mono, was_planar, is_uint16)

                if so is not None:
                    savename = save_beside(self.siril, so, was_mono, was_planar, is_uint16,
                                           "starmask_", "starless")
                    self.log_signal.emit(
                        f"Starmask layer computed and saved as {savename}."
                    )

            elif self.mode == "satellite":
                result, detected = process_satellite(img, self.params,
                                                     progress_cb=self._progress,
                                                     cancel_cb=self._cancelled)
                siril_set_image(self.siril, result, was_mono, was_planar, is_uint16)
                if not detected:
                    self.log_signal.emit("No satellite trails detected in this image.")

            if self._cancel:
                self.finished_signal.emit(False, "Cancelled.")
            else:
                self.siril.log(f"Cosmic Clarity [{self.mode}] complete.")
                self.finished_signal.emit(True, "Done.")

        except RuntimeError as exc:
            if self._cancel or str(exc) == "Processing cancelled.":
                self.finished_signal.emit(False, "Cancelled.")
            else:
                self.finished_signal.emit(False, str(exc))
        except Exception as exc:
            tb = traceback.format_exc()
            self.finished_signal.emit(False, f"{exc}\n\n{tb}")


# =============================================================================
# Model download worker
# =============================================================================

class DownloadWorker(QThread):
    log_signal      = pyqtSignal(str)
    finished_signal = pyqtSignal(bool, str)

    def __init__(self, zip_dst: Path):
        super().__init__()
        self.zip_dst = zip_dst
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def run(self):
        try:
            download_models(                          # ← was download_gdrive(GDRIVE_FILE_ID, ...)
                self.zip_dst,
                progress_cb=lambda msg: self.log_signal.emit(msg),
                cancel_cb=lambda: self._cancel,
            )
            if self._cancel:
                self.finished_signal.emit(False, "Download cancelled.")
                return
            install_models_zip(
                self.zip_dst,
                progress_cb=lambda msg: self.log_signal.emit(msg),
            )
            try:
                self.zip_dst.unlink(missing_ok=True)
            except Exception:
                pass
            self.finished_signal.emit(True, "Models downloaded and installed.")
        except Exception as exc:
            self.finished_signal.emit(False, str(exc))

class ObsoleteWorker(QThread):
    log_signal      = pyqtSignal(str)
    finished_signal = pyqtSignal(bool, str)

    def run(self):
        try:
            n = remove_obsolete_models(
                progress_cb=lambda m: self.log_signal.emit(m))
            self.finished_signal.emit(True,
                f"Removed {n} obsolete file(s)."
                if n else "No obsolete model files found.")
        except Exception as exc:
            self.finished_signal.emit(False, str(exc))

class PruneWorker(QThread):
    log_signal      = pyqtSignal(str)
    finished_signal = pyqtSignal(bool, str)   # ok, summary

    def __init__(self, target: str):
        """target: 'onnx' or 'torch'"""
        super().__init__()
        self.target = target

    def run(self):
        try:
            if self.target == "onnx":
                n = remove_onnx_models(
                    progress_cb=lambda m: self.log_signal.emit(m))
                self.finished_signal.emit(True, f"Removed {n} ONNX file(s).")
            else:
                n = remove_torch_models(
                    progress_cb=lambda m: self.log_signal.emit(m))
                self.finished_signal.emit(True, f"Removed {n} Torch file(s).")
        except Exception as exc:
            self.finished_signal.emit(False, str(exc))

# =============================================================================
# GUI
# =============================================================================

def _label(text: str, bold: bool = False, pt: int = 0) -> QLabel:
    lbl  = QLabel(text)
    font = lbl.font()
    if bold: font.setBold(True)
    if pt:   font.setPointSize(pt)
    lbl.setFont(font)
    return lbl


def _widget_value(widget, how: Optional[str] = None):
    """A settings widget's value, for the settings file. how: for a QComboBox, whether its
    "text", "index" or "data" is stored."""
    if isinstance(widget, QCheckBox):
        return widget.isChecked()
    if isinstance(widget, QComboBox):
        return {"text": widget.currentText, "index": widget.currentIndex,
                "data": widget.currentData}[how or "text"]()
    return widget.value()


def _set_widget_value(widget, how: Optional[str], value) -> None:
    """The inverse of _widget_value. An unknown combo entry keeps the current one (text) or picks
    the first (data), as before."""
    if isinstance(widget, QCheckBox):
        widget.setChecked(bool(value))
    elif isinstance(widget, QComboBox):
        if how == "index":
            widget.setCurrentIndex(int(value))
        elif how == "data":
            widget.setCurrentIndex(max(0, widget.findData(value)))
        else:
            widget.setCurrentText(str(value))
    elif isinstance(widget, QDoubleSpinBox):
        widget.setValue(float(value))
    else:
        widget.setValue(int(value))


def _widget_changed(widget):
    """The signal a settings widget emits when its value changes."""
    if isinstance(widget, QCheckBox):
        return widget.stateChanged
    if isinstance(widget, QComboBox):
        return widget.currentIndexChanged
    return widget.valueChanged


def _darkstar_path_row(parent_layout) -> QComboBox:
    """The Dark Star "Processing path" row (AI4 and AI5 pages); the combo's data is the path."""
    row   = QHBoxLayout()
    combo = QComboBox()
    for key, text in DARKSTAR_PATHS:
        combo.addItem(text, key)
    combo.setToolTip(
        "For colour images (a mono image always uses the mono model).\n"
        "Hybrid: mono-model brightness with the colour model's colour (two passes).\n"
        "Color AI only: the colour model once (fastest).\n"
        "Mono AI per channel: the mono model on R, G and B (three passes, slowest).")
    row.addWidget(QLabel("Processing path:"))
    row.addWidget(combo)
    row.addStretch()
    parent_layout.addLayout(row)
    return combo


def _slider_row(parent_layout, label: str, lo: int, hi: int,
                default: int, scale: float = 100.0
                ) -> tuple[QSlider, QLabel]:
    row   = QHBoxLayout()
    slider = QSlider(Qt.Orientation.Horizontal)
    slider.setMinimum(lo)
    slider.setMaximum(hi)
    slider.setValue(default)
    val_lbl = QLabel(f"{default / scale:.2f}")
    val_lbl.setMinimumWidth(40)
    slider.valueChanged.connect(lambda v: val_lbl.setText(f"{v / scale:.2f}"))
    row.addWidget(QLabel(label))
    row.addWidget(slider)
    row.addWidget(val_lbl)
    parent_layout.addLayout(row)
    return slider, val_lbl

class HelpDialog(QDialog):
    """Reference dialog covering all controls and concepts."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Cosmic Clarity for Siril — Help")
        self.setModal(True)
        self.resize(620, 580)

        layout = QVBoxLayout(self)

        browser = QTextBrowser(self)
        browser.setOpenExternalLinks(True)
        browser.setReadOnly(True)
        browser.setHtml("""
<style>
  body  { font-family: sans-serif; font-size: 10pt; margin: 4px; }
  h2    { color: #ffffff; background: #1a237e; padding: 3px 6px;
          margin-top: 14px; margin-bottom: 2px; }
  h3    { color: #ffffff; background: #37474f; padding: 2px 6px;
          margin-top: 10px; margin-bottom: 2px; }
  p, li { margin-top: 2px; margin-bottom: 4px; }
  table { border-collapse: collapse; width: 100%; margin-top: 4px; }
  th    { background: #37474f; color: #ffffff; padding: 3px 6px; text-align: left; }
  td    { padding: 3px 6px; border-bottom: 1px solid #e0e0e0; }
  code  { font-family: monospace; font-size: 9.5pt; font-weight: bold; }
  .note { color: #555; font-style: italic; }
  .warn { color: #b71c1c; }
</style>

<h2>Overview</h2>
<p>Cosmic Clarity for Siril runs the <b>Cosmic Clarity AI models</b> (by Franklin Marek /
SetiAstro) directly inside Siril, without needing a separate SetiAstroSuite Pro
installation. Select a tab for the operation you want to perform, adjust parameters,
and click <b>Run</b>. The result replaces the currently loaded image.</p>
<p>Models must be downloaded once via the <b>⬇ Models</b> tab before any processing
can be performed.</p>

<h2>Sharpen tab</h2>
<table>
  <tr><th>Control</th><th>Description</th></tr>
  <tr><td><b>Mode</b></td>
      <td><i>Both</i> runs stellar sharpening first, then non-stellar on the result.
          Use <i>Stellar Only</i> or <i>Non-Stellar Only</i> to target just one
          component.</td></tr>
  <tr><td><b>Stellar Amount</b></td>
      <td>Blend factor between the original and the stellar-sharpened output.
          0 = no change, 1 = full AI output.</td></tr>
  <tr><td><b>Non-Stellar Amount</b></td>
      <td>Same blend factor for the non-stellar (detail / nebulosity) pass.</td></tr>
  <tr><td><b>Auto-detect PSF</b></td>
      <td>Measures the local star radius in each tile using source extraction (SEP)
          and passes it to the non-stellar model as a conditioning value. Recommended.
          Requires the <code>sep</code> package; falls back to the manual value if
          SEP is unavailable.</td></tr>
  <tr><td><b>Non-Stellar PSF radius</b></td>
      <td>Manual PSF radius (1–8 pixels) used when auto-detect is off.</td></tr>
  <tr><td><b>Sharpen channels separately</b></td>
      <td>For colour images: sharpen R, G and B independently rather than
          operating on luminance only. Slower but can recover more colour detail.</td></tr>
  <tr><td><b>Force pre-stretch</b></td>
      <td>Apply a midtone stretch before sharpening and invert it afterwards.
          Needed for linear (unstretched) or very dark images where the model
          would otherwise see near-zero input.</td></tr>
</table>

<h2>Denoise tab</h2>
<table>
  <tr><th>Control</th><th>Description</th></tr>
  <tr><td><b>Mode</b></td>
      <td><i>full</i> — denoises all three channels simultaneously using the
          colour model.<br>
          <i>luminance</i> — denoises only the Y (luma) channel; preserves
          colour noise.<br>
          <i>separate</i> — denoises each RGB channel independently with the
          mono model.</td></tr>
  <tr><td><b>Luma Strength</b></td>
      <td>Blend factor applied to the denoised luminance (or mono) output.</td></tr>
  <tr><td><b>Colour Strength</b></td>
      <td>Blend factor applied to the denoised colour channels (full mode only).</td></tr>
  <tr><td><b>Use Lite model</b></td>
      <td>Loads the smaller NAFNet variant (half the channel width). Faster and
          uses less VRAM; quality is slightly reduced for very noisy images.</td></tr>
  <tr><td><b>Force pre-stretch</b></td>
      <td>As per Sharpen — recommended for linear data.</td></tr>
</table>

<h2>Super-Res tab</h2>
<p>Upscales the image by the chosen factor (<b>2×</b>, <b>3×</b> or <b>4×</b>)
using a two-stage process: bicubic upsampling followed by AI detail enhancement.
The output image is larger than the input; Siril will reflect the new dimensions.
Super-resolution does not use tiling — the entire image is processed at once, so
large images require more VRAM.</p>

<h2>Star Removal tab</h2>
<table>
  <tr><th>Control</th><th>Description</th></tr>
  <tr><td><b>Processing path</b></td>
      <td>For colour images. <i>Hybrid</i> (the default): the mono model removes the
          stars from the brightness and the colour model gives the colour (two passes).
          <i>Color AI only</i>: the colour model once (fastest).
          <i>Mono AI per channel</i>: the mono model on R, G and B (three passes,
          slowest). A mono image always uses the mono model.</td></tr>
  <tr><td><b>Compute stars-only layer</b></td>
      <td>In addition to the starless result, calculates and saves a stars-only
          image (the difference between the original and the starless) as
          <code>starmask_&lt;filename&gt;</code> in the same directory.</td></tr>
  <tr><td><b>Compositing mode</b></td>
      <td><i>unscreen</i> — mathematically correct inverse of the screen
          blend mode; use this to re-add stars to the starless image later.<br>
          <i>additive</i> — simple pixel difference (original − starless).</td></tr>
</table>
<p class="note">Star removal runs SetiAstroSuite Pro's own Dark Star code, as SASpro
does: the same stretch, processing paths and tiling, with the AI4 mono and colour
models.</p>

<h2>Satellite Removal tab</h2>
<table>
  <tr><th>Control</th><th>Description</th></tr>
  <tr><td><b>Mode</b></td>
      <td><i>full</i> — detect and remove trails across all three channels.<br>
          <i>luminance</i> — process only the Y channel; faster and avoids
          colour fringing on faint trails.</td></tr>
  <tr><td><b>Clip trail</b></td>
      <td>After removal, clip any remaining trail brightness back towards
          the local background. Recommended for most images.</td></tr>
  <tr><td><b>Sensitivity</b></td>
      <td>Controls how aggressively the clip is applied. Lower values clip
          more of the residual trail; higher values only clip very bright
          remnants.</td></tr>
  <tr><td><b>Force pre-stretch</b></td>
      <td>Required for linear data — the trail detectors expect a
          stretched image.</td></tr>
</table>
<p class="note">Satellite removal requires <code>torchvision</code>, which is
normally installed alongside PyTorch. A warning is shown in the tab if it is
missing.</p>

<h2>Cosmic Clarity 5 (AI5)</h2>
<p><b>Cosmic Clarity 5</b> is the next generation of the Cosmic Clarity models. It is
optional. The <b>AI model</b> box at the top of the window chooses <b>AI4</b> (the default) or
<b>AI5</b> for Sharpen, Denoise, Super-Res and Star Removal. The <b>Dust (AI5)</b> tab is
AI5 only. Satellite removal is AI4 only.</p>
<p class="warn">Unlike the AI4 models, the Cosmic Clarity 5 models are proprietary and are
sold separately by SetiAstro
(<a href="https://www.setiastro.com/cosmic-clarity-ai5">setiastro.com/cosmic-clarity-ai5</a>).
They need a personal licence key. AI4 stays free and works the same with or without a
licence.</p>

<h3>Unlocking AI5</h3>
<ol>
  <li>Choose <b>AI5</b> in the AI model box and click <b>Enter licence key…</b></li>
  <li>Paste the key from your member page (it starts with <code>SASPRO-AI5</code>), or open
      the key file.</li>
  <li>The key is checked on this computer, and the AI5 models are downloaded into the
      <code>ai5</code> folder of the models directory. They stay encrypted on disk and are
      unlocked in memory when a tool runs.</li>
</ol>
<p>The key is checked on this computer. Nothing about you, your key or your images is sent
anywhere; only the model download uses the network. Cosmic Clarity 5 is used under its
<a href="https://www.setiastro.com/cosmic-clarity-ai5-terms">licence terms</a>: the key is
yours alone, and the models may not be copied, shared, or used to train other AI models.</p>
<p>If SetiAstroSuite Pro on this computer already has Cosmic Clarity 5 unlocked, this script
uses its key and its models, read only, so there is nothing to enter or download.</p>

<h3>AI5 controls</h3>
<table>
  <tr><th>Tab</th><th>Controls</th></tr>
  <tr><td><b>Sharpen</b></td>
      <td><i>Stellar Correction</i>: aberration correction then sharpening, sharpening only,
          or correction only. The two amounts go to the network itself, so 0.5 is a star
          that really is half as sharpened, not a blend. <i>Keep the faint far ends of
          diffraction spikes</i> leaves long spikes straight.</td></tr>
  <tr><td><b>Denoise</b></td>
      <td>One option per run: <i>Normal</i>, <i>Banding</i> (whole rows or columns only),
          <i>Frequency</i> (fine and coarse noise by separate amounts) or
          <i>Walking Noise</i>.</td></tr>
  <tr><td><b>Super-Res</b></td>
      <td>2×, 3× or 4×, with an optional amount of new fine <i>Grain</i>. A mono image
          stays mono.</td></tr>
  <tr><td><b>Star Removal</b></td>
      <td>The same <i>Processing path</i> and stars-only output as AI4.</td></tr>
  <tr><td><b>Dust (AI5)</b></td>
      <td>Beta. Removes the dust shadows and donuts that flats left behind. For linear,
          calibrated images.</td></tr>
</table>
<p class="note">AI5 chooses its own tiling and stretch, so the tile size, overlap and
pre-stretch settings do not apply to it. With <i>Use GPU</i> on, AI5 runs with PyTorch on the
GPU that PyTorch can use: CUDA (NVIDIA, or AMD with a ROCm build), MPS (Apple Silicon) or XPU
(Intel). Where PyTorch has no GPU but ONNX Runtime does (DirectML on Windows, CUDA, ROCm,
OpenVINO), AI5 runs through ONNX Runtime from its own ONNX model files, which are downloaded
only on such a computer. Otherwise, and with <i>Use GPU</i> off, it runs with PyTorch on the
CPU. The <i>Inference backend</i> setting applies: <i>Prefer Torch</i> never uses the AI5 ONNX
files (on a computer that downloads them they are still downloaded, so that the command line,
which does not read this setting, finds them), and <i>Prefer ONNX Runtime</i> uses them in place
of a PyTorch GPU when they are already on this computer (it does not download them). The Dust
remover always uses PyTorch, on the PyTorch GPU if there is one. If an AI5 run fails on MPS or
XPU, it is run again on the CPU.</p>

<h2>⬇ Models tab</h2>
<p>This section is about the free <b>AI4</b> models, which the tab shows while <b>AI4</b> is
the AI model. With <b>AI5</b> chosen, the tab shows the Cosmic Clarity 5 models instead:
whether they are installed, where they are, and a button that opens the AI5 licence window,
where they are downloaded and updated. The AI4 download and the AI4 Remove buttons do not
touch the AI5 models.</p>
<p>All models are downloaded as a single zip archive (~2.4 GB) from HuggingFace
and extracted to your Siril user-data directory.</p>

<h3>Models directory</h3>
<p>By default models are stored in the <code>cosmic_clarity</code> subfolder of
your Siril user-data directory, shown in the location line at the top of this
tab. If you already have the Cosmic Clarity models installed elsewhere — for
example, inside a <b>SetiAstroSuite Pro</b> installation — you can point the
script at that directory using the <b>Browse…</b> button instead of downloading
a second copy. Click <b>Reset</b> to revert to the default location at any
time. The chosen path is saved in your settings.</p>

<h3>Downloading</h3>
<p>Click <b>Download Models (~2.4GB MB)</b> to fetch and install the full model
archive into the currently active directory. The download is from HuggingFace
and can be cancelled and restarted without losing progress.</p>
<p>Only a full model pack is provided. If a new model is released you may be
able to save download time by checking the <a href="https://drive.google.com/drive/folders/1-fktZb3I9l-mQimJX2fZAmJCBj_t0yAF">SetiAstro models Google drive</a>
to see if the new model is available for download separately. If so, you will
need to unpack it yourself into the model directory shown in 'Location' in the
Models tab.</p>

<h3>Removing models</h3>
<p><b>Remove all ONNX models</b> / <b>Remove all Torch models</b> — deletes
<code>.onnx</code> or <code>.pth</code>/<code>.pt</code> files from the models
directory. For safety, a file is only removed if its counterpart in the other
format is also present — so you will never be left with no working model for
any operation. You can re-download the full archive at any time.</p>

<h3>Model status indicators</h3>
<p>The per-tab model status grids show, for each model file:</p>
<ul>
  <li><b>PTH</b> — whether the Torch checkpoint is present (green ●) or
      missing (red ○).</li>
  <li><b>ONNX</b> — whether the ONNX file is present, and whether ONNX
      Runtime is installed. Shows <i>no ORT</i> if the runtime is absent.</li>
  <li><b>Backend</b> — which backend will actually be used when you click
      Run, given the current GPU setting, backend preference, and available
      files.</li>
</ul>

<h2>⚙ Settings tab</h2>
<table>
  <tr><th>Control</th><th>Description</th></tr>
  <tr><td><b>Tile size</b></td>
      <td>Images are processed in overlapping square tiles. Larger tiles give
          smoother results but require more VRAM. Must be a multiple of 32;
          128–1024 px.</td></tr>
  <tr><td><b>Overlap</b></td>
      <td>How many pixels of each tile edge are discarded before stitching.
          Larger overlaps reduce seam artefacts at the cost of more computation.
          Must be a multiple of 32 and less than half the tile size.</td></tr>
  <tr><td><b>Use GPU</b></td>
      <td>Enable GPU acceleration. The detected device is shown below the
          checkbox. Backends are tried in order: CUDA → MPS → XPU → DirectML
          → CPU. Disabling this forces CPU execution for all operations.</td></tr>
</table>

<h2>Backend selection</h2>
<p>Two inference backends are supported:</p>
<ul>
  <li><b>Torch</b> — PyTorch is used for CUDA (NVIDIA), MPS (Apple Silicon) and
      XPU (Intel Arc) devices, where it makes full use of the accelerator.</li>
  <li><b>ONNX Runtime (ORT)</b> — preferred on CPU and DirectML (Windows
      integrated / discrete GPU via DirectX 12). Requires the
      <code>onnxruntime</code> package (or <code>onnxruntime-directml</code>
      on Windows) to be installed in the Siril Python environment. When ORT is
      available and the ONNX file is present, it will be chosen automatically
      over Torch for those backends. Note that these onnxruntime models run
      poorly on CUDA systems, so Torch is strongly recommended on those.</li>
</ul>

<h2>CLI usage</h2>
<p>The script can be run headlessly from Siril's command line:</p>
<p><code>pyscript CosmicClarity_Native.py --mode sharpen --stellar-amount 0.6</code></p>
<p>Run with <code>--help</code> for the full list of options.</p>
<p>Cosmic Clarity 5: add <code>--ai-version AI5</code>, or use <code>--mode dust</code>.
The licence key is entered with
<code>pyscript CosmicClarity_Native.py --mode licence --key-file FILE</code>
(no image needed).</p>

<h2>Reporting bugs</h2>
<p>This script is not written by SetiAstro. Please report bugs at:<br>
<a href="https://gitlab.com/free-astro/siril-scripts">
https://gitlab.com/free-astro/siril-scripts</a></p>
""")
        layout.addWidget(browser)

        btn = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        btn.accepted.connect(self.accept)
        layout.addWidget(btn)

class AboutDialog(QDialog):
    """Popup dialog showing background information about the script."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Cosmic Clarity for Siril — About")
        self.setModal(True)
        self.resize(520, 400)

        layout = QVBoxLayout(self)

        browser = QTextBrowser(self)
        browser.setOpenExternalLinks(True)
        browser.setReadOnly(True)
        browser.setHtml("""
<style>
  body  { font-family: sans-serif; font-size: 10pt; margin: 4px; }
  h2    { color: #ffffff; background: #1a237e; padding: 3px 6px;
          margin-top: 14px; margin-bottom: 2px; }
  h3    { color: #ffffff; background: #37474f; padding: 2px 6px;
          margin-top: 10px; margin-bottom: 2px; }
  p, li { margin-top: 2px; margin-bottom: 4px; }
  code  { font-family: monospace; font-size: 9.5pt; font-weight: bold; }
  .note { color: #555; font-style: italic; }
</style>

<h2>Cosmic Clarity</h2>
<p>Cosmic Clarity is a suite of AI image-processing tools written by
<b>Franklin Marek (SetiAstro)</b>, covering sharpening, denoising,
star removal, super-resolution and satellite trail removal.</p>
<p>Originally released as standalone programs, the Cosmic Clarity models
have since been incorporated as a core feature of
<b>SetiAstroSuite Pro</b>.</p>
<p>SetiAstro website:
<a href="https://www.setiastro.com">https://www.setiastro.com</a></p>
<p>SetiAstroSuite Pro and Cosmic Clarity models are © Franklin Marek.</p>
<p>The <b>Cosmic Clarity 5 (AI5)</b> models are proprietary and are sold separately at
<a href="https://www.setiastro.com/cosmic-clarity-ai5">setiastro.com/cosmic-clarity-ai5</a>;
they need a personal licence key. The AI4 models stay free.</p>

<h2>This script</h2>
<p>This Siril adaptation provides direct inferencing of the Cosmic Clarity
models without requiring a SetiAstroSuite Pro installation or its separate
Python environment. It is a lightweight alternative that may save over a
gigabyte of storage for users who do not need the full suite.</p>
<p>Both <code>torch</code> and <code>onnxruntime</code> backends are
supported. ONNX Runtime is preferred on CPU and DirectML; PyTorch is used
for CUDA, MPS and XPU devices. The active backend for each model is shown
in the per-tab status grids.</p>
<p>Cosmic Clarity 5 support (version 1.3.0) was contributed by Franklin Marek. Its engine
section is SetiAstroSuite Pro's own AI5 code, so AI5 gives the same result in both
programs.</p>

<h3>Siril adaptation</h3>
<p>© Adrian Knagg-Baugh 2026. This script is not written by SetiAstro —
please report bugs at:<br>
<a href="https://gitlab.com/free-astro/siril-scripts">
https://gitlab.com/free-astro/siril-scripts</a></p>

<h3>Licence</h3>
<p>SPDX-License-Identifier: <code>GPL-3.0-or-later</code></p>
""")
        layout.addWidget(browser)

        btn = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        btn.accepted.connect(self.accept)
        layout.addWidget(btn)

# =============================================================================
# Model availability metadata (used by GUI status panels)
# =============================================================================

# (display_name, pth_key, onnx_key_or_None)
_MODE_MODEL_INFO: dict[str, list[tuple[str, str, Optional[str]]]] = {
    "sharpen": [
        ("Stellar",      "sharpen_stellar",    "sharpen_stellar_onnx"),
        ("Non-stellar",  "sharpen_nonstellar", "sharpen_nonstellar_onnx"),
    ],
    "denoise": [
        ("Mono  (full)",    "denoise_mono",       "denoise_mono_onnx"),
        ("Color (full)",    "denoise_color",      "denoise_color_onnx"),
        ("Mono  (lite)",    "denoise_mono_lite",  "denoise_mono_lite_onnx"),
        ("Color (lite)",    "denoise_color_lite", "denoise_color_lite_onnx"),
        ("Mono  (walk.)",   "denoise_mono_1w",    "denoise_mono_1w_onnx"),
        ("Color (walk.)",   "denoise_color_1w",   "denoise_color_1w_onnx"),
    ],
    "superres": [
        ("2× scale", "superres_2x", "superres_2x_onnx"),
        ("3× scale", "superres_3x", "superres_3x_onnx"),
        ("4× scale", "superres_4x", "superres_4x_onnx"),
    ],
    "darkstar": [
        ("Mono",  "darkstar_mono",  "darkstar_mono_onnx"),
        ("Color", "darkstar_color", "darkstar_color_onnx"),
    ],
    "satellite": [
        ("Detector 1 (ResNet)",     "sat_detect1", None),
        ("Detector 2 (MobileNet)",  "sat_detect2", None),
        ("Remover",                 "sat_remove",  None),
    ],
}

# Column header labels shown in every status grid
_COL_HEADERS = ("Model", "PTH", "ONNX", "Backend")


def _row_state(pth_key: str, onnx_key: Optional[str],
               use_gpu: bool) -> tuple[bool, bool, bool, str]:
    pth_ok       = model_path(pth_key).exists() if pth_key in MODEL_FILES else False
    onnx_file_ok = (model_path(onnx_key).exists()
                    if onnx_key and onnx_key in MODEL_FILES else False)
    ort_installed = _get_ort() is not None

    if not pth_ok and not onnx_file_ok:
        preferred = "—"
    elif _BACKEND_PREF == "onnx":
        if ort_installed and onnx_file_ok:
            preferred = "ONNX"
        elif pth_ok:
            preferred = "Torch"       # ONNX preferred but unavailable — fall back
        else:
            preferred = "—"
    elif _BACKEND_PREF == "torch":
        if pth_ok:
            preferred = "Torch"
        elif ort_installed and onnx_file_ok:
            preferred = "ONNX"        # Torch preferred but unavailable — fall back
        else:
            preferred = "—"
    else:  # "auto"
        if ort_installed and onnx_file_ok:
            try:
                dev = get_device(use_gpu)
                prefer_onnx = dev.type not in ("cuda", "mps", "xpu")
            except Exception:
                prefer_onnx = True
            preferred = "ONNX" if prefer_onnx else "Torch"
        else:
            preferred = "Torch" if pth_ok else "—"

    return pth_ok, onnx_file_ok, ort_installed, preferred

def _apply_row_state(pth_lbl: "QLabel", onnx_lbl: "QLabel",
                     pref_lbl: "QLabel",
                     pth_key: str, onnx_key: Optional[str],
                     use_gpu: bool) -> None:
    """Update the three display labels for one model row."""
    pth_ok, onnx_ok, ort_ok, preferred = _row_state(pth_key, onnx_key, use_gpu)

    # PTH indicator
    if pth_ok:
        pth_lbl.setText("● PTH")
        pth_lbl.setStyleSheet("color:#2e7d32; font-weight:bold;")
    else:
        pth_lbl.setText("○ PTH")
        pth_lbl.setStyleSheet("color:#b71c1c;")

    # ONNX indicator
    if onnx_key is None:
        onnx_lbl.setText("—")
        onnx_lbl.setStyleSheet("color:#9e9e9e;")
    elif not ort_ok:
        onnx_lbl.setText("no ORT")
        onnx_lbl.setStyleSheet("color:#9e9e9e; font-style:italic;")
    elif onnx_ok:
        onnx_lbl.setText("● ONNX")
        onnx_lbl.setStyleSheet("color:#2e7d32; font-weight:bold;")
    else:
        onnx_lbl.setText("○ ONNX")
        onnx_lbl.setStyleSheet("color:#e65100;")

    # Preferred backend
    if preferred == "ONNX":
        pref_lbl.setText("→ ONNX")
        pref_lbl.setStyleSheet("color:#1565c0; font-weight:bold;")
    elif preferred == "Torch":
        pref_lbl.setText("→ Torch")
        pref_lbl.setStyleSheet("color:#4527a0; font-weight:bold;")
    else:
        pref_lbl.setText("⚠ missing")
        pref_lbl.setStyleSheet("color:#b71c1c; font-weight:bold;")

# =============================================================================
# Cosmic Clarity 5 (AI5): licence window, and the AI5 controls of the main window
# =============================================================================
# Contributed by Franklin Marek (SetiAstro). The licence window is SetiAstroSuite Pro's own,
# carried over with plain Qt widgets. All of the checking and downloading is in the engine
# section; these classes are only the windows.

_AI5_STILL_RUNNING: list = []       # download threads of closed windows that have not ended yet

_AI5_SOFT = "QLabel { color: #777; }"


class AI5SyncWorker(QThread):
    """Downloads the AI5 models off the GUI thread."""
    progressed = pyqtSignal(float, float, str)   # bytes done, bytes in all (floats: over 2 GB safe), text
    succeeded  = pyqtSignal(dict)
    failed     = pyqtSignal(str, str)            # plain words, technical detail
    stopped    = pyqtSignal()

    def __init__(self):
        super().__init__(None)                   # no parent: the window keeps the reference
        self._stop = False
        self._last = 0.0

    def stop(self):
        self._stop = True

    def _progress(self, done, total, text):
        now = time.monotonic()
        if now - self._last >= 0.1 or (total and done >= total):
            self._last = now
            self.progressed.emit(float(done), float(total), text)

    def run(self):
        lic = _CC5.ai5_license
        try:
            self.succeeded.emit(ai5_sync_models(progress=self._progress,
                                                should_cancel=lambda: self._stop))
        except lic.DownloadCancelled:
            self.stopped.emit()
        except lic.Ai5Error as exc:
            self.failed.emit(str(exc), exc.detail or "")
        except Exception as exc:                 # never let a worker die silently
            self.failed.emit("The AI5 models could not be downloaded.", repr(exc))


class AI5LicenceDialog(QDialog):
    """Paste the key; it is checked on this computer; the AI5 models are downloaded; "Licensed to ..."."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Cosmic Clarity AI5")
        self.setMinimumWidth(560)
        self._worker = None
        self._failure = None                     # (plain words, detail) of a download that just failed

        lay = QVBoxLayout(self)
        lay.setSpacing(10)

        self.lbl_state = QLabel()
        f = self.lbl_state.font()
        f.setPointSizeF(f.pointSizeF() * 1.25)
        f.setBold(True)
        self.lbl_state.setFont(f)
        lay.addWidget(self.lbl_state)

        self.lbl_sub = QLabel()
        self.lbl_sub.setWordWrap(True)
        lay.addWidget(self.lbl_sub)

        # ---- the key (shown until there is a licence)
        self.ed_key = QPlainTextEdit()
        self.ed_key.setPlaceholderText("Paste your licence key here. It starts with SASPRO-AI5")
        self.ed_key.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.ed_key.setTabChangesFocus(True)
        self.ed_key.setFixedHeight(self.ed_key.fontMetrics().lineSpacing() * 5 + 14)
        self.ed_key.textChanged.connect(self._key_changed)
        lay.addWidget(self.ed_key)

        self.lbl_key_msg = QLabel()
        self.lbl_key_msg.setWordWrap(True)
        self.lbl_key_msg.setVisible(False)
        lay.addWidget(self.lbl_key_msg)

        row = QHBoxLayout()
        self.b_paste = QPushButton("Paste")
        self.b_paste.setToolTip("Paste the key you copied on the member page.")
        self.b_file = QPushButton("Open Key File…")
        self.b_file.setToolTip("Use the key file saved from the member page.")
        self.b_unlock = QPushButton("Unlock AI5")
        self.b_unlock.setDefault(True)
        self.b_paste.clicked.connect(self._paste)
        self.b_file.clicked.connect(self._open_file)
        self.b_unlock.clicked.connect(self._unlock)
        row.addWidget(self.b_paste)
        row.addWidget(self.b_file)
        row.addStretch(1)
        row.addWidget(self.b_unlock)
        lay.addLayout(row)

        self.lbl_private = QLabel(AI5_PRIVACY_NOTE)
        self.lbl_private.setWordWrap(True)
        self.lbl_private.setStyleSheet(_AI5_SOFT)
        lay.addWidget(self.lbl_private)

        self.lbl_terms = QLabel(AI5_TERMS_NOTE.replace(
            "licence terms", f'<a href="{AI5_TERMS_URL}">licence terms</a>'))
        self.lbl_terms.setTextFormat(Qt.TextFormat.RichText)
        self.lbl_terms.setWordWrap(True)
        self.lbl_terms.setOpenExternalLinks(True)
        self.lbl_terms.setToolTip(AI5_TERMS_URL)
        self.lbl_terms.setStyleSheet(_AI5_SOFT)
        lay.addWidget(self.lbl_terms)

        self.lbl_folder = QLabel()
        self.lbl_folder.setWordWrap(True)
        self.lbl_folder.setStyleSheet(_AI5_SOFT)
        self.lbl_folder.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lay.addWidget(self.lbl_folder)

        # ---- the download
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setTextVisible(False)
        self.bar.setVisible(False)
        lay.addWidget(self.bar)
        self.lbl_progress = QLabel()
        self.lbl_progress.setWordWrap(True)
        self.lbl_progress.setVisible(False)
        self.lbl_progress.setStyleSheet(_AI5_SOFT)
        lay.addWidget(self.lbl_progress)

        lay.addStretch(1)

        bottom = QHBoxLayout()
        self.b_get = QPushButton("Get a Licence…")
        self.b_get.setToolTip("Opens the Cosmic Clarity AI5 page in your browser.")
        self.b_get.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(AI5_PAGE_URL)))
        self.b_remove = QPushButton("Remove Licence…")
        self.b_remove.setToolTip("Forget the licence key in this script. The downloaded models stay.")
        self.b_remove.clicked.connect(self._remove)
        self.b_download = QPushButton("Download the AI5 Models")
        self.b_download.clicked.connect(self._start_download)
        self.b_check = QPushButton("Check for New Models")
        self.b_check.setToolTip(
            "Looks for a newer release of the AI5 models and downloads what changed.")
        self.b_check.clicked.connect(self._check_new)
        self.b_stop = QPushButton("Stop")
        self.b_stop.clicked.connect(self._stop_download)
        self.b_close = QPushButton("Close")
        self.b_close.clicked.connect(self.close)
        bottom.addWidget(self.b_get)
        bottom.addWidget(self.b_remove)
        bottom.addStretch(1)
        bottom.addWidget(self.b_download)
        bottom.addWidget(self.b_check)
        bottom.addWidget(self.b_stop)
        bottom.addWidget(self.b_close)
        lay.addLayout(bottom)

        self._refresh()
        st = ai5_status()
        if st["licensed"] and not st["models_ready"]:
            self._start_download()               # licensed, models missing: just get them

    # ------------------------------------------------------------------ state
    def ready(self) -> bool:
        st = ai5_status()
        return bool(st["licensed"] and st["models_ready"])

    def _busy(self) -> bool:
        return self._worker is not None

    def _refresh(self):
        st = ai5_status()
        licensed, ready, busy = bool(st["licensed"]), bool(st["models_ready"]), self._busy()
        if licensed:
            self.lbl_state.setText("Licensed to {0}".format(st["name"]))
            if busy:
                sub = ("Downloading the AI5 models. If you stop or close this window, what has "
                       "arrived is kept and the next download carries on from there.")
            elif ready:
                sub = "Cosmic Clarity AI5 is unlocked and ready to use."
            else:
                sub = "Your key is good. The AI5 models still need to be downloaded."
            if st["shared_licence"]:
                sub += " The key is the one SetiAstroSuite Pro holds on this computer."
        else:
            self.lbl_state.setText("Cosmic Clarity AI5 is locked")
            sub = "Copy your licence key on the AI5 member page at setiastro.com, then paste it below."
        self.lbl_sub.setText(sub)
        folder = "AI5 models folder: {0}".format(st["folder"])
        if st["shared_models"]:
            folder += "  (SetiAstroSuite Pro's; this script only reads it)"
        self.lbl_folder.setText(folder)
        self.lbl_folder.setVisible(licensed and bool(st["folder"]))
        for w in (self.ed_key, self.b_paste, self.b_file, self.b_unlock, self.lbl_private, self.b_get):
            w.setVisible(not licensed)
        if licensed:
            self.lbl_key_msg.setVisible(False)
        self.b_remove.setVisible(licensed)
        self.b_remove.setEnabled(not busy)
        self.b_download.setVisible(licensed and not busy and not ready)
        self.b_check.setVisible(licensed and not busy and ready)
        self.b_stop.setVisible(busy)
        self.bar.setVisible(busy)
        self.lbl_progress.setVisible(busy or bool(self.lbl_progress.text()))
        self.b_unlock.setEnabled(bool(self.ed_key.toPlainText().strip()))
        self.adjustSize()

    def _say_key(self, text: str, ok: bool = False):
        self.lbl_key_msg.setText(text)
        self.lbl_key_msg.setStyleSheet("color: %s;" % ("#3ba55d" if ok else "#e0626f"))
        self.lbl_key_msg.setVisible(bool(text))

    # ------------------------------------------------------------------ the key
    def _key_changed(self):
        self.b_unlock.setEnabled(bool(self.ed_key.toPlainText().strip()))
        if self.lbl_key_msg.isVisible():
            self._say_key("")

    def _paste(self):
        text = QGuiApplication.clipboard().text()
        if not text.strip():
            self._say_key("The clipboard is empty. Press Copy key on the member page first.")
            return
        self.ed_key.setPlainText(text.strip())
        self._unlock()

    def _open_file(self):
        fn, _ = QFileDialog.getOpenFileName(self, "Licence Key File", "",
                                            "Text files (*.txt *.key);;All files (*)")
        if not fn:
            return
        try:
            with open(fn, "r", encoding="utf-8", errors="ignore") as fh:
                text = fh.read(20000)
        except OSError as exc:
            self._say_key("That file could not be read: {0}".format(exc.strerror or str(exc)))
            return
        self.ed_key.setPlainText(text.strip())
        self._unlock()

    def _unlock(self):
        try:
            info = ai5_save_licence(self.ed_key.toPlainText())
        except _CC5.ai5_license.LicenceError as exc:
            self._say_key(str(exc))
            return
        self.ed_key.setPlainText("")
        self.lbl_progress.setText("")
        self._refresh()
        self.lbl_state.setText("Licensed to {0}".format(info["name"]))
        if not ai5_status()["models_ready"]:
            self._start_download()

    def _remove(self):
        text = ("Remove the AI5 licence key from this script? Cosmic Clarity AI5 will be locked here "
                "until you enter the key again. You can get the same key again on the member page "
                "at any time.\n\nThe downloaded AI5 models stay on this computer.")
        if ai5_status()["shared_licence"]:
            text += ("\n\nThe key in use is the one SetiAstroSuite Pro holds. It is not deleted: "
                     "this script only stops using it.")
        answer = QMessageBox.question(
            self, "Remove Licence", text,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if answer == QMessageBox.StandardButton.Yes:
            ai5_remove_licence()
            self.lbl_progress.setText("")
            self._refresh()

    # ------------------------------------------------------------------ the download
    def _check_new(self):
        st = ai5_status()
        if st["shared_models"]:
            answer = QMessageBox.question(
                self, "Check for New Models",
                "The AI5 models in use are the ones SetiAstroSuite Pro downloaded:\n"
                f"{st['folder']}\n\n"
                "This script only reads that folder. Checking from here downloads a separate, "
                "complete set for Siril. To keep one copy, check for new models in "
                "SetiAstroSuite Pro instead.\n\nDownload a separate set for Siril?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
        self._start_download()

    def _start_download(self):
        if self._busy():
            return
        w = AI5SyncWorker()
        w.progressed.connect(self._on_progress)
        w.succeeded.connect(self._on_done)
        w.failed.connect(self._on_failed)
        w.stopped.connect(self._on_stopped)
        w.finished.connect(self._on_thread_finished)
        self._worker = w
        self.bar.setRange(0, 0)                  # busy until the first size is known
        self.lbl_progress.setText("Checking for the AI5 models…")
        self._refresh()
        w.start()

    def _stop_download(self):
        if self._worker is not None:
            self._worker.stop()
            self.b_stop.setEnabled(False)

    def _on_progress(self, done, total, text):
        if total > 0:
            self.bar.setRange(0, 1000)
            self.bar.setValue(int(1000 * done / total))
            mb = 1048576.0
            self.lbl_progress.setText("{0}: {1} of {2} MB".format(
                text, "%.0f" % (done / mb), "%.0f" % (total / mb)))
        else:
            self.lbl_progress.setText(text)

    def _on_thread_finished(self):
        w, self._worker = self._worker, None
        if w is not None:
            w.deleteLater()
        self.b_stop.setEnabled(True)
        self._refresh()
        failure, self._failure = self._failure, None
        if failure:                              # asked only now, so Try Again can start a new download
            QTimer.singleShot(0, lambda: self._offer_retry(*failure))

    def _on_done(self, out):
        if out.get("downloaded"):
            self.lbl_progress.setText("The AI5 models are downloaded ({0} MB).".format(
                "%.0f" % (out["bytes"] / 1048576.0)))
        else:
            self.lbl_progress.setText("You have the newest AI5 models.")

    def _on_stopped(self):
        self.lbl_progress.setText("Download stopped. What arrived so far is kept; the next "
                                  "download carries on from there.")

    def _on_failed(self, msg, detail):
        self.lbl_progress.setText(msg)
        self._failure = (msg, detail)

    def _offer_retry(self, msg, detail):
        box = QMessageBox(QMessageBox.Icon.Warning, "AI5 Download Failed",
                          msg + "\n\nTry again? It carries on from what has already arrived.",
                          QMessageBox.StandardButton.Retry | QMessageBox.StandardButton.Close, self)
        if detail:
            box.setDetailedText(detail)
        if box.exec() == QMessageBox.StandardButton.Retry:
            self._start_download()

    # ------------------------------------------------------------------ closing
    def closeEvent(self, ev):
        w, self._worker = self._worker, None
        if w is not None:
            w.stop()
            for sig in (w.progressed, w.succeeded, w.failed, w.stopped, w.finished):
                try:
                    sig.disconnect()
                except TypeError:
                    pass
            if w.wait(3000):
                w.deleteLater()
            else:
                # Stuck on a stalled connection (it gives up within a minute). A running QThread
                # must not be destroyed: keep it until it ends.
                _AI5_STILL_RUNNING.append(w)
                w.finished.connect(
                    lambda w=w: (_AI5_STILL_RUNNING.remove(w) if w in _AI5_STILL_RUNNING else None,
                                 w.deleteLater()))
        super().closeEvent(ev)


def open_ai5_licence_dialog(parent=None, check_new: bool = False) -> bool:
    """Show the licence window. True when, on closing, AI5 is licensed and its models are here.
    check_new: start "Check for New Models" as the window opens."""
    if _CC5_ERROR:
        QMessageBox.warning(parent, "Cosmic Clarity AI5",
                            "Cosmic Clarity 5 is not available in this run:\n" + _CC5_ERROR)
        return False
    dlg = AI5LicenceDialog(parent)
    if check_new:
        QTimer.singleShot(0, dlg._check_new)
    dlg.exec()
    ok = dlg.ready()
    dlg.deleteLater()
    return ok


def ensure_ai5_ready(parent, stage: str, preset: Optional[dict] = None) -> bool:
    """True when this AI5 stage can run. Opens the licence window only when the key or the models are
    missing; when the models here are an older release without the one this run needs, the window
    opens and offers to look for the new release."""
    ok, why = ai5_ready(stage, preset)
    if ok:
        return True
    if _CC5_ERROR:
        QMessageBox.warning(parent, "Cosmic Clarity AI5", why)
        return False
    st = ai5_status()
    dlg = AI5LicenceDialog(parent)
    if st["licensed"] and st["models_ready"]:    # licensed, an older release: get the new one
        QTimer.singleShot(0, dlg._check_new)
    dlg.exec()
    dlg.deleteLater()
    ok, why = ai5_ready(stage, preset)
    if not ok and ai5_status()["licensed"] and ai5_status()["models_ready"]:
        QMessageBox.information(parent, "Cosmic Clarity AI5", why)
    return ok


class _CC5GuiMixin:
    """The Cosmic Clarity 5 parts of the main window, kept apart from the AI4 code: the AI model
    choice, an AI5 page for each tab that has an AI5 model, the Dust tab, and the licence button.
    CosmicClarityGUI calls in at a few marked places; everything else here is self-contained."""

    _CC5_TAB_STAGE = {0: "sharpen", 1: "denoise", 2: "superres", 3: "darkstar"}

    # ------------------------------------------------------------------ building
    def _cc5_picker_row(self) -> QWidget:
        """'AI model: AI4 / AI5' and the licence button. One choice for every tab, as in SASpro.
        It sits at the end of the Help / About row, so the window is no taller than it was."""
        self._cc5_stacks: dict = {}
        self._cc5_status_lbls: dict = {}
        self._cc5_dust_index = -1

        w   = QWidget()
        w.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        row = QHBoxLayout(w)
        row.setContentsMargins(10, 0, 0, 0)
        row.addWidget(QLabel("AI model:"))
        self.ai_model_combo = QComboBox()
        self.ai_model_combo.addItem("AI4", "AI4")
        self.ai_model_combo.addItem("AI5 (Cosmic Clarity 5)", "AI5")
        self.ai_model_combo.setToolTip(
            "AI4: the free Cosmic Clarity models.\n"
            "AI5: Cosmic Clarity 5, the next generation, unlocked with a licence key from "
            "setiastro.com.\nBoth stay installed; choose per run. Satellite removal is AI4 only.")
        self.ai_model_combo.currentIndexChanged.connect(self._cc5_on_model_changed)
        row.addWidget(self.ai_model_combo)
        self.ai5_licence_btn = QPushButton()
        self.ai5_licence_btn.clicked.connect(self._cc5_open_licence)
        row.addWidget(self.ai5_licence_btn)
        if _CC5_ERROR:
            self.ai_model_combo.setEnabled(False)
            self.ai_model_combo.setToolTip(
                "Cosmic Clarity 5 is not available in this run:\n" + _CC5_ERROR)
        return w

    def _cc5_stack(self, stage: str, ai4_page: QWidget) -> QWidget:
        """One tab, two pages: the AI4 controls (unchanged) and the AI5 controls. The AI model
        choice shows one or the other."""
        stack = QStackedWidget()
        stack.addWidget(ai4_page)
        stack.addWidget(getattr(self, "_cc5_page_" + stage)())
        self._cc5_stacks[stage] = stack
        return stack

    def _cc5_status_box(self, stage: str) -> QGroupBox:
        box  = QGroupBox("Cosmic Clarity 5")
        vbox = QVBoxLayout(box)
        vbox.setContentsMargins(8, 6, 8, 6)
        lbl = QLabel()
        lbl.setWordWrap(True)
        vbox.addWidget(lbl)
        self._cc5_status_lbls[stage] = lbl
        return box

    def _cc5_page_sharpen(self) -> QWidget:
        w    = QWidget()
        vbox = QVBoxLayout(w)
        vbox.addWidget(self._cc5_status_box("sharpen"))
        vbox.addWidget(_label("Stellar Correction"))
        self.ai5_correct_combo = QComboBox()
        self.ai5_correct_combo.addItem("Correct + Sharpen", "correct_sharpen")
        self.ai5_correct_combo.addItem("Sharpen Only", "sharpen_only")
        self.ai5_correct_combo.addItem("Correct Only", "correct_only")
        self.ai5_correct_combo.setToolTip(
            "Correct + Sharpen: aberration correction first, then sharpening. Best for images "
            "with both shape aberrations and soft stars.\n"
            "Sharpen Only: sharpening with no correction pre-pass.\n"
            "Correct Only: the aberration correction model alone (pinched optics, coma, "
            "astigmatism, trailing). No sharpening is applied.")
        self.ai5_correct_combo.currentIndexChanged.connect(self._cc5_on_correct_changed)
        vbox.addWidget(self.ai5_correct_combo)

        self.ai5_stellar_slider, _ = _slider_row(vbox, "Stellar Amount:", 0, 100, 50)
        self.ai5_stellar_slider.setToolTip(
            "How much the stars are sharpened: 0 = not at all, 1 = fully. The amount goes to the "
            "network itself, so 0.5 gives a star that really is half as sharpened, not a blend "
            "of two images.")
        self.ai5_ns_slider, _ = _slider_row(vbox, "Non-Stellar Amount:", 0, 100, 50)
        self.ai5_ns_slider.setToolTip(
            "How much nebula and galaxy detail is sharpened: 0 = not at all, 1 = fully. "
            "The amount goes to the network itself.")

        self.ai5_spike_chk = QCheckBox("Keep the faint far ends of diffraction spikes as they are")
        self.ai5_spike_chk.setChecked(True)
        self.ai5_spike_chk.setToolTip(
            "Where a diffraction spike is too faint to sharpen, it keeps the width it had, so "
            "long spikes stay straight out to their tips. The bright part of a spike is "
            "sharpened as usual. For linear images; when no spikes are found, nothing changes.")
        vbox.addWidget(self.ai5_spike_chk)

        vbox.addWidget(self._cc5_note(
            "AI5 chooses its own tiling and stretch, so tile size, overlap, PSF and the "
            "pre-stretch option do not apply."))
        vbox.addStretch()
        return w

    def _cc5_page_denoise(self) -> QWidget:
        w    = QWidget()
        vbox = QVBoxLayout(w)
        vbox.addWidget(self._cc5_status_box("denoise"))
        vbox.addWidget(_label("Denoise Option"))
        self.ai5_dn_combo = QComboBox()
        self._ai5_dn_notes: dict = {}
        for text, key, note in (
            ("Normal", "normal",
             "Removes ordinary noise. Large-scale brightness is left exactly as it is."),
            ("Banding", "banding",
             "Removes only banding that runs along whole rows or whole columns of the image. "
             "The noise itself is left; run Normal for that."),
            ("Frequency (fine / coarse)", "freq",
             "Fine grain and coarse, blotchy noise are removed by separate amounts. "
             "Coarse noise is removed only where the signal is weak."),
            ("Walking Noise", "walking",
             "For the streaks left by drift between frames (walking noise). "
             "It removes ordinary noise too."),
        ):
            self.ai5_dn_combo.addItem(text, key)
            self.ai5_dn_combo.setItemData(self.ai5_dn_combo.count() - 1, note,
                                          Qt.ItemDataRole.ToolTipRole)
            self._ai5_dn_notes[key] = note
        self.ai5_dn_combo.setToolTip(
            "What Cosmic Clarity 5 Denoise removes. One option runs at a time; to combine two, "
            "run it again with the other option.")
        self.ai5_dn_combo.currentIndexChanged.connect(self._cc5_on_dn_option_changed)
        vbox.addWidget(self.ai5_dn_combo)
        self.ai5_dn_note = self._cc5_note(self._ai5_dn_notes["normal"])
        vbox.addWidget(self.ai5_dn_note)

        # Normal and Walking: two amounts
        self.ai5_dn_amounts = QWidget()
        av = QVBoxLayout(self.ai5_dn_amounts)
        av.setContentsMargins(0, 0, 0, 0)
        self.ai5_dn_luma_slider, _  = _slider_row(av, "Luma Strength:", 0, 100, 50)
        self.ai5_dn_luma_slider.setToolTip(
            "How much of the brightness noise that was found is removed: 1 = all of it, 0 = none.")
        self.ai5_dn_color_slider, _ = _slider_row(av, "Colour Strength:", 0, 100, 50)
        self.ai5_dn_color_slider.setToolTip(
            "How much of the colour noise that was found is removed: 1 = all of it, 0 = none. "
            "Not used on a mono image.")
        vbox.addWidget(self.ai5_dn_amounts)

        # Frequency: four amounts, the split and the SNR limit
        self.ai5_dn_freq = QWidget()
        fv = QVBoxLayout(self.ai5_dn_freq)
        fv.setContentsMargins(0, 0, 0, 0)
        self._ai5_freq_sliders: dict = {}
        for key, text, tip in (
            ("fine_luma", "Fine Luminance:",
             "Share removed of the fine brightness noise (grain): 1 = all of it."),
            ("coarse_luma", "Coarse Luminance:",
             "Share removed of the coarse, blotchy brightness noise: 1 = all of it."),
            ("fine_color", "Fine Colour:",
             "Share removed of the fine colour noise: 1 = all of it. Not used on a mono image."),
            ("coarse_color", "Coarse Colour:",
             "Share removed of the coarse, blotchy colour noise: 1 = all of it. "
             "Not used on a mono image."),
        ):
            sld, _ = _slider_row(fv, text, 0, 100, 100)
            sld.setToolTip(tip)
            self._ai5_freq_sliders[key] = sld
        split_row = QHBoxLayout()
        split_row.addWidget(QLabel("Fine / Coarse Split (px):"))
        self.ai5_dn_scale_spin = QDoubleSpinBox()
        self.ai5_dn_scale_spin.setRange(1.5, 32.0)
        self.ai5_dn_scale_spin.setSingleStep(0.5)
        self.ai5_dn_scale_spin.setDecimals(1)
        self.ai5_dn_scale_spin.setValue(6.0)
        self.ai5_dn_scale_spin.setToolTip(
            "The detail size, in pixels, where fine noise ends and coarse noise begins. "
            "6 is the default.")
        split_row.addWidget(self.ai5_dn_scale_spin)
        split_row.addStretch()
        fv.addLayout(split_row)
        snr_row = QHBoxLayout()
        snr_row.addWidget(QLabel("Coarse Only Below SNR:"))
        self.ai5_dn_snr_spin = QDoubleSpinBox()
        self.ai5_dn_snr_spin.setRange(0.0, 50.0)
        self.ai5_dn_snr_spin.setSingleStep(0.5)
        self.ai5_dn_snr_spin.setDecimals(1)
        self.ai5_dn_snr_spin.setSpecialValueText("Off (everywhere)")
        self.ai5_dn_snr_spin.setValue(3.0)
        self.ai5_dn_snr_spin.setToolTip(
            "Coarse noise is removed only where the signal is weak: where the smoothed image "
            "stands less than this many times the sky's own blotchiness above the sky. "
            "Nebulae, galaxies and the surroundings of bright stars are left alone. "
            "Higher = more of the image. 0 = everywhere. 3 is the default.")
        snr_row.addWidget(self.ai5_dn_snr_spin)
        snr_row.addStretch()
        fv.addLayout(snr_row)
        self.ai5_dn_freq.setVisible(False)
        vbox.addWidget(self.ai5_dn_freq)

        vbox.addStretch()
        return w

    def _cc5_page_superres(self) -> QWidget:
        w    = QWidget()
        vbox = QVBoxLayout(w)
        vbox.addWidget(self._cc5_status_box("superres"))
        vbox.addWidget(_label("Scale Factor"))
        self.ai5_scale_combo = QComboBox()
        self.ai5_scale_combo.addItems(["2×", "3×", "4×"])
        vbox.addWidget(self.ai5_scale_combo)
        self.ai5_grain_slider, _ = _slider_row(vbox, "Grain:", 0, 100, 0)
        self.ai5_grain_slider.setToolTip(
            "An enlarged image has no grain finer than the original's pixels, so it can look "
            "smooth beside an image taken at that scale. This adds new fine grain, matched to "
            "the image's own noise: 0 = none, 1 = as much as an image taken at this scale would "
            "have. The grain is added, not recovered.")
        vbox.addWidget(self._cc5_note(
            "Cosmic Clarity 5 enlarges the image and gives back the sharpness the enlargement "
            "costs. It does not invent detail. It does the most for undersampled images, where "
            "the stars are only a pixel or two wide. A mono image stays mono."))
        vbox.addStretch()
        return w

    def _cc5_page_darkstar(self) -> QWidget:
        w    = QWidget()
        vbox = QVBoxLayout(w)
        vbox.setSpacing(10)
        vbox.addWidget(self._cc5_status_box("darkstar"))

        self.ai5_ds_path_combo = _darkstar_path_row(vbox)

        so_box  = QGroupBox("Stars-Only Output")
        so_vbox = QVBoxLayout(so_box)
        self.ai5_ds_stars_only_chk = QCheckBox("Compute stars-only layer")
        so_vbox.addWidget(self.ai5_ds_stars_only_chk)
        mode_row = QHBoxLayout()
        mode_row.addWidget(QLabel("Compositing mode:"))
        self.ai5_ds_mode_combo = QComboBox()
        self.ai5_ds_mode_combo.addItems(["unscreen", "additive"])
        self.ai5_ds_mode_combo.setToolTip(
            "unscreen: mathematically correct inverse of screen blending\n"
            "additive: simple difference (img − starless)")
        mode_row.addWidget(self.ai5_ds_mode_combo)
        mode_row.addStretch()
        so_vbox.addLayout(mode_row)
        so_vbox.addWidget(self._cc5_note(
            "The stars-only result is saved as starmask_<filename> alongside the starless image."))
        vbox.addWidget(so_box)
        vbox.addStretch()
        return w

    def _cc5_tab_dust(self) -> QWidget:
        w    = QWidget()
        vbox = QVBoxLayout(w)
        vbox.addWidget(self._cc5_status_box("dust"))
        note = QLabel(
            "Beta. Finds the shadows dust leaves when the flats did not fully remove it (dark "
            "spots and donuts) and takes them out. Run it on a linear, calibrated image, before "
            "any stretch. It is not for raw, uncalibrated frames.\n"
            "This tool is Cosmic Clarity 5 only: it runs with AI5 whatever the AI model choice is.")
        note.setWordWrap(True)
        vbox.addWidget(note)
        self.ai5_dust_strength_slider, _ = _slider_row(vbox, "Strength:", 0, 200, 100)
        self.ai5_dust_strength_slider.setToolTip(
            "How much of the dust that was found is corrected: 1 = all of it. Raise it if a "
            "faint ring is left, lower it if a spot comes out too bright.")
        corr_row = QHBoxLayout()
        corr_row.addWidget(QLabel("Correction:"))
        self.ai5_dust_corr_combo = QComboBox()
        self.ai5_dust_corr_combo.addItem("Divide (as a flat would)", "divide")
        self.ai5_dust_corr_combo.addItem("Subtract (add the missing light back)", "subtract")
        self.ai5_dust_corr_combo.setToolTip(
            "Divide: the image is divided by a dust flat made from what was found, so stars and "
            "nebula under a dust spot are lifted by the same share as the sky, as a real flat "
            "does.\nSubtract: the missing light is added back as a smooth amount.")
        corr_row.addWidget(self.ai5_dust_corr_combo)
        corr_row.addStretch()
        vbox.addLayout(corr_row)
        self.ai5_dust_map_chk = QCheckBox("Also save the dust map (dustmap_<filename>)")
        self.ai5_dust_map_chk.setToolTip(
            "Saves what was found as a second image: mid grey = nothing, dark = a dust shadow, "
            "bright = light the dust added.")
        vbox.addWidget(self.ai5_dust_map_chk)
        vbox.addStretch()
        return w

    def _cc5_models_stack(self, ai4_page: QWidget) -> QWidget:
        """The Models tab, two pages like the tool tabs: the AI4 models' own page (as it was, but
        for the title of its box) and a page for the Cosmic Clarity 5 models. The AI model choice
        shows one, so the tab is always about the models the other tabs are using."""
        stack = QStackedWidget()
        stack.addWidget(ai4_page)
        stack.addWidget(self._cc5_page_models())
        self._cc5_stacks["models"] = stack
        return stack

    def _cc5_page_models(self) -> QWidget:
        w    = QWidget()
        vbox = QVBoxLayout(w)
        vbox.setSpacing(10)

        box = QGroupBox("Cosmic Clarity 5 (AI5) models")
        bvb = QVBoxLayout(box)
        self.ai5_models_state_lbl = QLabel()
        self.ai5_models_state_lbl.setWordWrap(True)
        bvb.addWidget(self.ai5_models_state_lbl)
        self.ai5_models_folder_lbl = QLabel()
        self.ai5_models_folder_lbl.setWordWrap(True)
        self.ai5_models_folder_lbl.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse)
        bvb.addWidget(self.ai5_models_folder_lbl)
        self.ai5_models_btn = QPushButton()
        self.ai5_models_btn.setMinimumHeight(32)
        self.ai5_models_btn.clicked.connect(self._cc5_models_clicked)
        bvb.addWidget(self.ai5_models_btn)
        bvb.addWidget(self._cc5_note(
            "The AI5 models are downloaded and updated in the AI5 licence window, which this "
            "button opens. They are kept apart from the AI4 models: the AI4 download and the "
            "AI4 Remove buttons do not touch them."))
        vbox.addWidget(box)

        box4 = QGroupBox("AI4 models")
        b4vb = QVBoxLayout(box4)
        self.ai5_models_ai4_lbl = QLabel()
        self.ai5_models_ai4_lbl.setWordWrap(True)
        b4vb.addWidget(self.ai5_models_ai4_lbl)
        vbox.addWidget(box4)

        vbox.addStretch()
        return w

    @staticmethod
    def _cc5_note(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setWordWrap(True)
        lbl.setStyleSheet("QLabel { color: #777; font-style: italic; }")
        return lbl

    # ------------------------------------------------------------------ state
    def _cc5_is_ai5(self) -> bool:
        return self.ai_model_combo.currentData() == "AI5" and not _CC5_ERROR

    def _cc5_mode(self) -> str:
        """The AI5 stage the Run button starts on the current tab, or "" when the tab runs AI4."""
        tab = self.tabs.currentIndex()
        if tab == self._cc5_dust_index:
            return "dust"
        if self._cc5_is_ai5():
            return self._CC5_TAB_STAGE.get(tab, "")
        return ""

    def _cc5_collect(self) -> Optional[dict]:
        """The AI5 settings of the current tab, for _collect_params(); None when the tab runs AI4."""
        stage = self._cc5_mode()
        if not stage:
            return None
        out: dict = {"ai5": True}
        if stage == "sharpen":
            preset = {
                "stellar_amount":       self.ai5_stellar_slider.value() / 100.0,
                "nonstellar_amount":    self.ai5_ns_slider.value() / 100.0,
                "stellar_correct_mode": self.ai5_correct_combo.currentData(),
                "ai5_spike_rule":       self.ai5_spike_chk.isChecked(),
            }
        elif stage == "denoise":
            preset = {
                "ai5_denoise_mode": self.ai5_dn_combo.currentData(),
                "denoise_luma":     self.ai5_dn_luma_slider.value() / 100.0,
                "denoise_color":    self.ai5_dn_color_slider.value() / 100.0,
                "ai5_dn_scale":     self.ai5_dn_scale_spin.value(),
                "ai5_dn_snr":       self.ai5_dn_snr_spin.value(),
            }
            for key, sld in self._ai5_freq_sliders.items():
                preset["ai5_dn_" + key] = sld.value() / 100.0
        elif stage == "superres":
            preset = {
                "scale":        int(self.ai5_scale_combo.currentText()[0]),
                "ai5_sr_grain": self.ai5_grain_slider.value() / 100.0,
            }
        elif stage == "darkstar":
            preset = {"processing_path": self.ai5_ds_path_combo.currentData()}
            out["darkstar_mode"]     = self.ai5_ds_mode_combo.currentText()
            out["output_stars_only"] = self.ai5_ds_stars_only_chk.isChecked()
        else:  # dust
            preset = {
                "dust_strength":   self.ai5_dust_strength_slider.value() / 100.0,
                "dust_correction": self.ai5_dust_corr_combo.currentData(),
            }
            out["dust_map"] = self.ai5_dust_map_chk.isChecked()
        out["ai5_preset"] = preset
        return out

    def _cc5_ensure_ready(self, stage: str) -> bool:
        """Before an AI5 run: licence and models here? Opens the licence window when they are not."""
        params = self._cc5_collect() or {}
        ok = ensure_ai5_ready(self, stage, params.get("ai5_preset"))
        self._cc5_refresh()
        return ok

    def _cc5_open_licence(self) -> None:
        open_ai5_licence_dialog(self)
        self._cc5_refresh()

    def _cc5_models_clicked(self) -> None:
        """The button of the AI5 Models page: the licence window, which takes the key, gets the
        models or, when both are here, looks for a newer release."""
        st = ai5_status()
        open_ai5_licence_dialog(self, check_new=bool(st["licensed"] and st["models_ready"]))
        self._cc5_refresh()

    def _cc5_on_model_changed(self, *_unused) -> None:
        self._cc5_refresh()

    def _cc5_on_correct_changed(self, *_unused) -> None:
        sharpening = self.ai5_correct_combo.currentData() != "correct_only"
        for wdg in (self.ai5_stellar_slider, self.ai5_ns_slider, self.ai5_spike_chk):
            wdg.setEnabled(sharpening)
        self._cc5_refresh()

    def _cc5_on_dn_option_changed(self, *_unused) -> None:
        opt = self.ai5_dn_combo.currentData()
        self.ai5_dn_note.setText(self._ai5_dn_notes.get(opt, ""))
        self.ai5_dn_amounts.setVisible(opt in ("normal", "walking"))   # Banding has no amounts
        self.ai5_dn_freq.setVisible(opt == "freq")                     # Frequency has its own four

    def _cc5_refresh(self) -> None:
        """Show the AI4 or the AI5 page of each tab, and say where the licence and the models stand."""
        ai5 = self._cc5_is_ai5()
        for stack in self._cc5_stacks.values():
            stack.setCurrentIndex(1 if ai5 else 0)

        st = ai5_status()
        if st["error"]:
            self.ai5_licence_btn.setVisible(False)
        else:
            who = st["name"] or ""
            if not st["licensed"]:
                self.ai5_licence_btn.setText("Enter licence key…")
                self.ai5_licence_btn.setToolTip(
                    "Cosmic Clarity 5 is locked on this computer. Paste the licence key from your "
                    "member page at setiastro.com to unlock it.")
            elif not st["models_ready"]:
                self.ai5_licence_btn.setText("Download AI5 models…")
                self.ai5_licence_btn.setToolTip(
                    f"Licensed to {who}. The AI5 models still need to be downloaded.")
            else:
                self.ai5_licence_btn.setText("AI5 licence…")
                self.ai5_licence_btn.setToolTip(
                    f"Licensed to {who}. Opens the licence window, where you can also check for "
                    "new AI5 models.")

        for stage, lbl in self._cc5_status_lbls.items():
            preset = None
            if stage == "sharpen" and hasattr(self, "ai5_correct_combo"):
                preset = {"stellar_correct_mode": self.ai5_correct_combo.currentData()}
            ok, why = ai5_ready(stage, preset)
            if ok:
                lbl.setText(f"● Ready  (AI5 models release {st['release']})")
                lbl.setStyleSheet("color:#2e7d32; font-weight:bold;")
            else:
                lbl.setText("○ " + why)
                lbl.setStyleSheet("color:#b71c1c;")

        # The Models tab: its AI5 page (the one shown while AI5 is chosen).
        if hasattr(self, "ai5_models_state_lbl"):
            good, bad = "color:#2e7d32; font-weight:bold;", "color:#b71c1c;"
            if st["error"]:
                text  = "○ Cosmic Clarity 5 is not available in this run: " + str(st["error"])
                style, button = bad, ""
            elif not st["licensed"]:
                text  = ("○ Locked. Cosmic Clarity 5 needs a personal licence key (sold "
                         "separately at setiastro.com). Its models are downloaded once the key "
                         "is in.")
                style, button = bad, "Enter licence key…"
            elif not st["models_ready"]:
                text  = "○ Unlocked. The AI5 models still need to be downloaded."
                style, button = bad, "Download AI5 models…"
            else:
                count = f", {st['files']} model files" if st["files"] else ""
                text  = f"● Installed  (release {st['release']}{count})"
                style, button = good, "Check for new AI5 models…"
            self.ai5_models_state_lbl.setText(text)
            self.ai5_models_state_lbl.setStyleSheet(style)
            self.ai5_models_btn.setText(button)
            self.ai5_models_btn.setVisible(bool(button))
            folder = str(st["folder"] or "")
            where  = "Location: " + folder
            if st["shared_models"]:
                where += "\nThis is SetiAstroSuite Pro's folder. This script only reads it."
            self.ai5_models_folder_lbl.setText(where)
            self.ai5_models_folder_lbl.setVisible(bool(folder) and bool(st["licensed"]))
            if any_models_installed():
                ai4 = f"● Installed in {models_dir()}"
            else:
                ai4 = "○ Not installed. They are needed only for AI4 and for the Satellite tab."
            self.ai5_models_ai4_lbl.setText(
                ai4 + "\nTo download, move or remove the AI4 models, choose AI4 in the AI model "
                "box at the top.")
        if getattr(self, "tabs", None) is not None and self._cc5_dust_index >= 0:
            self.tabs.setTabToolTip(
                self._cc5_dust_index + 1,
                "The models of the AI model chosen at the top: the free AI4 models, or the "
                "Cosmic Clarity 5 (AI5) models.")

    # ------------------------------------------------------------------ settings
    def _cc5_settings_widgets(self) -> list:
        """The AI5 rows of CosmicClarityGUI._settings_widgets(). ai_model comes last, so that
        loading the settings shows the AI4 or the AI5 pages after every other value is set;
        when AI5 cannot load, the choice is neither saved nor restored."""
        rows = [
            ("ai5_correct_mode",        self.ai5_correct_combo,        "data"),
            ("ai5_stellar_amount",      self.ai5_stellar_slider,       None),
            ("ai5_ns_amount",           self.ai5_ns_slider,            None),
            ("ai5_spike_rule",          self.ai5_spike_chk,            None),
            ("ai5_denoise_option",      self.ai5_dn_combo,             "data"),
            ("ai5_denoise_luma",        self.ai5_dn_luma_slider,       None),
            ("ai5_denoise_color",       self.ai5_dn_color_slider,      None),
            ("ai5_dn_scale",            self.ai5_dn_scale_spin,        None),
            ("ai5_dn_snr",              self.ai5_dn_snr_spin,          None),
            *[("ai5_dn_" + key, sld, None) for key, sld in self._ai5_freq_sliders.items()],
            ("ai5_superres_scale_idx",  self.ai5_scale_combo,          "index"),
            ("ai5_sr_grain",            self.ai5_grain_slider,         None),
            ("ai5_darkstar_path",       self.ai5_ds_path_combo,        "data"),
            ("ai5_darkstar_stars_only", self.ai5_ds_stars_only_chk,    None),
            ("ai5_darkstar_mode",       self.ai5_ds_mode_combo,        "text"),
            ("ai5_dust_strength",       self.ai5_dust_strength_slider, None),
            ("ai5_dust_correction",     self.ai5_dust_corr_combo,      "data"),
            ("ai5_dust_map",            self.ai5_dust_map_chk,         None),
        ]
        if not _CC5_ERROR:
            rows.append(("ai_model", self.ai_model_combo, "data"))
        return rows

    def _cc5_after_load_settings(self) -> None:
        """Bring the AI5 pages in line with the values _load_settings() restored."""
        self._cc5_on_correct_changed()
        self._cc5_on_dn_option_changed()
        self._cc5_refresh()


class CosmicClarityGUI(_CC5GuiMixin, QMainWindow):
    def __init__(self, siril):
        super().__init__()
        self.siril   = siril
        self.worker  = None
        self.dl_worker = None
        self.prune_worker = None
        self.setWindowTitle(f"Cosmic Clarity for Siril  v{VERSION}")
        self._mode_model_labels: dict = {}
        self._build_ui()
        self._load_settings()
        self._settings_saved = False
        self._settings_cache: dict = {}
        atexit.register(self._save_settings)
        self._refresh_model_status()

    def _settings_widgets(self) -> list:
        """Every settings-bearing widget, as (key in the settings file, widget, how a combo is
        stored: "text", "index" or "data"; see _widget_value). _sync_settings, _load_settings
        and _connect_settings_signals all work from this one list. Loaded in this order."""
        return [
            ("use_gpu",             self.gpu_chk,               None),
            ("tile_size",           self.tile_size_spin,        None),
            ("overlap",             self.overlap_spin,          None),
            ("backend_pref_idx",    self.backend_combo,         "index"),
            ("sharpen_mode",        self.sharpen_mode_combo,    "text"),
            ("stellar_amount",      self.stellar_slider,        None),
            ("ns_amount",           self.ns_slider,             None),
            ("auto_psf",            self.auto_psf_chk,          None),
            ("psf_radius",          self.psf_spin,              None),
            ("sep_channels",        self.sep_channels_chk,      None),
            ("sharpen_stretch",     self.sharpen_stretch_chk,   None),
            ("denoise_mode",        self.denoise_mode_combo,    "text"),
            ("denoise_luma",        self.denoise_luma_slider,   None),
            ("denoise_color",       self.denoise_color_slider,  None),
            ("denoise_variant",     self.denoise_variant_combo, "text"),
            ("denoise_stretch",     self.denoise_stretch_chk,   None),
            ("superres_scale_idx",  self.scale_combo,           "index"),
            ("darkstar_path",       self.ds_path_combo,         "data"),
            ("darkstar_stars_only", self.ds_stars_only_chk,     None),
            ("darkstar_mode",       self.ds_mode_combo,         "text"),
            ("sat_mode",            self.sat_mode_combo,        "text"),
            ("sat_clip",            self.sat_clip_chk,          None),
            ("sat_sensitivity",     self.sat_sens_slider,       None),
            ("sat_stretch",         self.sat_stretch_chk,       None),
        ] + self._cc5_settings_widgets()

    def _sync_settings(self) -> None:
        """Copy current widget values into _settings_cache (no-op if widgets gone)."""
        try:
            cache = {key: _widget_value(w, how) for key, w, how in self._settings_widgets()}
            cache["models_dir_override"] = str(models_dir_override() or "")
            self._settings_cache = cache
        except RuntimeError:
            pass  # widgets already destroyed — keep whatever is in cache

    # ------------------------------------------------------------------ build

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        vbox = QVBoxLayout(root)
        vbox.setSpacing(12)
        vbox.setContentsMargins(16, 16, 16, 16)

        # Title
        title = _label("Cosmic Clarity for Siril", bold=True, pt=14)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        vbox.addWidget(title)
        vbox.addWidget(_label(f"v{VERSION}  –  AI sharpening · denoising · super-res · star removal · satellite removal", pt=9))
        vbox.addWidget(_label("AI models © Franklin Marek from SetiAstro (https://www.setiastro.com)", pt=8))

        btn_row = QHBoxLayout()
        self.help_btn  = QPushButton("Help")
        self.about_btn = QPushButton("About")
        self.help_btn.clicked.connect(self.show_help)
        self.about_btn.clicked.connect(self.show_about)
        btn_row.addWidget(self.help_btn)
        btn_row.addWidget(self.about_btn)
        # AI4 or AI5 (Cosmic Clarity 5): one choice for every tab that has both
        btn_row.addWidget(self._cc5_picker_row())
        vbox.addLayout(btn_row)

        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine)
        vbox.addWidget(sep)

        # Tabs for each mode. The first four hold two pages each: the AI4 controls
        # (built as before) and the AI5 controls; the AI model choice shows one.
        self.tabs = QTabWidget()
        self.tabs.addTab(self._cc5_stack("sharpen",  self._tab_sharpen()),  "Sharpen")
        self.tabs.addTab(self._cc5_stack("denoise",  self._tab_denoise()),  "Denoise")
        self.tabs.addTab(self._cc5_stack("superres", self._tab_superres()), "Super-Res")
        self.tabs.addTab(self._cc5_stack("darkstar", self._tab_darkstar()), "Star Removal")
        self.tabs.addTab(self._tab_satellite(), "Satellite")
        self._cc5_dust_index = self.tabs.addTab(self._cc5_tab_dust(), "Dust (AI5)")
        self.tabs.addTab(self._cc5_models_stack(self._tab_models()), "⬇ Models")
        self.tabs.addTab(self._tab_settings(),  "⚙ Settings")
        vbox.addWidget(self.tabs)

        # Progress area
        prog_box = QGroupBox("Progress")
        prog_vbox = QVBoxLayout(prog_box)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        prog_vbox.addWidget(self.progress_bar)
        self.progress_label = QLabel("Ready.")
        self.progress_label.setStyleSheet("QLabel { color: #555; font-style: italic; }")
        prog_vbox.addWidget(self.progress_label)
        vbox.addWidget(prog_box)

        # Run / Cancel button
        self.run_btn = QPushButton("Run")
        self.run_btn.setMinimumHeight(40)
        f = self.run_btn.font(); f.setBold(True); f.setPointSize(11)
        self.run_btn.setFont(f)
        self.run_btn.clicked.connect(self._on_run_cancel)
        vbox.addWidget(self.run_btn)

        self._connect_settings_signals()
        self._cc5_refresh()

        self.adjustSize()
        self.setMinimumWidth(600)

    def _connect_settings_signals(self) -> None:
        """Wire every settings-bearing widget to _sync_settings so the cache
        stays current even if the window is closed without a clean Qt shutdown."""
        for _key, widget, _how in self._settings_widgets():
            _widget_changed(widget).connect(lambda *_: self._sync_settings())

    # ------------------------------------------------------------------ tabs

    def _tab_sharpen(self) -> QWidget:
        w    = QWidget()
        vbox = QVBoxLayout(w)
        vbox.addWidget(self._build_mode_model_box("sharpen"))   # ← ADD
        vbox.addWidget(_label("Sharpening Mode"))
        self.sharpen_mode_combo = QComboBox()
        self.sharpen_mode_combo.addItems(["Both", "Stellar Only", "Non-Stellar Only"])
        vbox.addWidget(self.sharpen_mode_combo)

        self.stellar_slider, _  = _slider_row(vbox, "Stellar Amount:", 0, 100, 50)
        self.ns_slider, _       = _slider_row(vbox, "Non-Stellar Amount:", 0, 100, 50)

        self.auto_psf_chk = QCheckBox("Auto-detect PSF (recommended)")
        self.auto_psf_chk.setChecked(True)
        self.auto_psf_chk.stateChanged.connect(self._on_auto_psf_toggled)
        vbox.addWidget(self.auto_psf_chk)

        psf_row = QHBoxLayout()
        psf_row.addWidget(QLabel("Non-Stellar PSF radius (1–8):"))
        self.psf_spin = QDoubleSpinBox()
        self.psf_spin.setRange(1.0, 8.0); self.psf_spin.setSingleStep(0.5)
        self.psf_spin.setValue(3.0); self.psf_spin.setEnabled(False)
        psf_row.addWidget(self.psf_spin)
        vbox.addLayout(psf_row)

        self.sep_channels_chk = QCheckBox("Sharpen channels separately (colour only)")
        vbox.addWidget(self.sep_channels_chk)

        self.sharpen_stretch_chk = QCheckBox("Force pre-stretch (for linear / very dark images)")
        vbox.addWidget(self.sharpen_stretch_chk)

        vbox.addStretch()
        return w

    def _on_auto_psf_toggled(self, state):
        self.psf_spin.setEnabled(not self.auto_psf_chk.isChecked())

    def _tab_denoise(self) -> QWidget:
        w    = QWidget()
        vbox = QVBoxLayout(w)
        vbox.addWidget(self._build_mode_model_box("denoise"))   # ← ADD
        vbox.addWidget(_label("Denoise Mode"))
        self.denoise_mode_combo = QComboBox()
        self.denoise_mode_combo.addItems(["full", "luminance", "separate"])
        vbox.addWidget(self.denoise_mode_combo)

        self.denoise_luma_slider, _  = _slider_row(vbox, "Luma Strength:", 0, 100, 50)
        self.denoise_color_slider, _ = _slider_row(vbox, "Colour Strength:", 0, 100, 50)

        vbox.addWidget(_label("Model Variant"))
        self.denoise_variant_combo = QComboBox()
        self.denoise_variant_combo.addItems([
            "Full",
            "Lite (faster, less VRAM)",
            "Walking Noise",
        ])
        vbox.addWidget(self.denoise_variant_combo)

        self.denoise_stretch_chk = QCheckBox("Force pre-stretch (for linear / very dark images)")
        vbox.addWidget(self.denoise_stretch_chk)

        vbox.addStretch()
        return w

    def _tab_superres(self) -> QWidget:
        w    = QWidget()
        vbox = QVBoxLayout(w)
        vbox.addWidget(self._build_mode_model_box("superres"))  # ← ADD
        vbox.addWidget(_label("Scale Factor"))
        self.scale_combo = QComboBox()
        self.scale_combo.addItems(["2×", "3×", "4×"])
        vbox.addWidget(self.scale_combo)

        vbox.addWidget(_label(
            "Super Resolution upscales the image using AI refinement.\n"
            "Bicubic upscaling is applied first, then AI enhances fine detail.",
            pt=9,
        ))
        vbox.addStretch()
        return w

    def _tab_darkstar(self) -> QWidget:
        w    = QWidget()
        vbox = QVBoxLayout(w)
        vbox.setSpacing(10)
        vbox.addWidget(self._build_mode_model_box("darkstar"))
        self.ds_path_combo = _darkstar_path_row(vbox)
        so_box  = QGroupBox("Stars-Only Output")
        so_vbox = QVBoxLayout(so_box)

        self.ds_stars_only_chk = QCheckBox("Compute stars-only layer")
        so_vbox.addWidget(self.ds_stars_only_chk)

        mode_row = QHBoxLayout()
        mode_row.addWidget(QLabel("Compositing mode:"))
        self.ds_mode_combo = QComboBox()
        self.ds_mode_combo.addItems(["unscreen", "additive"])
        self.ds_mode_combo.setToolTip(
            "unscreen: mathematically correct inverse of screen blending\n"
            "additive: simple difference (img − starless)"
        )
        mode_row.addWidget(self.ds_mode_combo)
        mode_row.addStretch()
        so_vbox.addLayout(mode_row)

        note = QLabel(
            "The stars-only result is saved as starmask_<filename> "
            "alongside the starless image."
        )
        note.setStyleSheet("QLabel { color: #777; font-style: italic; }")
        note.setWordWrap(True)
        so_vbox.addWidget(note)

        vbox.addWidget(so_box)
        vbox.addStretch()
        return w

    def _tab_satellite(self) -> QWidget:
        w    = QWidget()
        vbox = QVBoxLayout(w)
        vbox.setSpacing(10)
        vbox.addWidget(self._build_mode_model_box("satellite")) # ← ADD
        mode_box  = QGroupBox("Processing Mode")
        mode_form = QVBoxLayout(mode_box)
        mode_row  = QHBoxLayout()
        mode_row.addWidget(QLabel("Mode:"))
        self.sat_mode_combo = QComboBox()
        self.sat_mode_combo.addItems(["full", "luminance"])
        self.sat_mode_combo.setToolTip(
            "full: detect and remove trails in all three channels\n"
            "luminance: process only the Y channel (faster, preserves colour)"
        )
        mode_row.addWidget(self.sat_mode_combo)
        mode_row.addStretch()
        mode_form.addLayout(mode_row)
        vbox.addWidget(mode_box)

        det_box  = QGroupBox("Detection & Removal")
        det_form = QVBoxLayout(det_box)

        self.sat_clip_chk = QCheckBox("Clip trail (recommended)")
        self.sat_clip_chk.setChecked(True)
        self.sat_clip_chk.stateChanged.connect(
            lambda s: self.sat_sens_slider.setEnabled(bool(s)))
        det_form.addWidget(self.sat_clip_chk)

        self.sat_sens_slider, _ = _slider_row(det_form, "Sensitivity:", 1, 100, 10)
        self.sat_sens_slider.setToolTip(
            "Lower = more aggressive trail clipping.\n"
            "Higher = only clip very bright trails.")

        self.sat_stretch_chk = QCheckBox("Force pre-stretch (for linear / very dark images)")
        self.sat_stretch_chk.setChecked(True)
        det_form.addWidget(self.sat_stretch_chk)
        vbox.addWidget(det_box)

        if not _HAS_TORCHVISION:
            warn = QLabel(
                "⚠  torchvision not found — satellite removal unavailable.\n"
                "It is normally installed alongside PyTorch; try reinstalling PyTorch."
            )
            warn.setStyleSheet("QLabel { color: #c00; font-style: italic; }")
            warn.setWordWrap(True)
            vbox.addWidget(warn)

        vbox.addStretch()
        return w

    def _tab_models(self) -> QWidget:
        w    = QWidget()
        vbox = QVBoxLayout(w)
        vbox.setSpacing(10)

        mdl_box  = QGroupBox("AI4 models")
        mdl_vbox = QVBoxLayout(mdl_box)

        self._settings_dir_lbl = QLabel()
        self._settings_dir_lbl.setWordWrap(True)
        mdl_vbox.addWidget(self._settings_dir_lbl)

    # Directory override
        dir_row = QHBoxLayout()
        self._models_dir_edit = QLineEdit()
        self._models_dir_edit.setPlaceholderText(
            "Default: Siril user-data / cosmic_clarity")
        self._models_dir_edit.setToolTip(
            "Leave blank to use the default location.\n"
            "Set to an existing models directory to use models already installed "
            "elsewhere (e.g. a SetiAstroSuite Pro installation) without "
            "downloading a second copy.")
        self._models_dir_edit.setReadOnly(True)
        dir_row.addWidget(self._models_dir_edit, stretch=1)

        browse_btn = QPushButton("Browse…")
        browse_btn.setFixedWidth(80)
        browse_btn.clicked.connect(self._on_browse_models_dir)
        dir_row.addWidget(browse_btn)

        clear_btn = QPushButton("Reset")
        clear_btn.setFixedWidth(60)
        clear_btn.setToolTip("Revert to the default models directory.")
        clear_btn.clicked.connect(self._on_reset_models_dir)
        dir_row.addWidget(clear_btn)
        mdl_vbox.addLayout(dir_row)

        # Populate from any existing override
        _ov = models_dir_override()
        if _ov:
            self._models_dir_edit.setText(str(_ov))

        dl_row = QHBoxLayout()
        self.dl_btn = QPushButton("Download Models (~2.4 GB)")
        self.dl_btn.setMinimumHeight(32)
        self.dl_btn.clicked.connect(self._on_download)
        dl_row.addWidget(self.dl_btn)

        self.dl_cancel_btn = QPushButton("Cancel Download")
        self.dl_cancel_btn.setEnabled(False)
        self.dl_cancel_btn.clicked.connect(self._on_cancel_download)
        dl_row.addWidget(self.dl_cancel_btn)
        mdl_vbox.addLayout(dl_row)

        self._advice_lbl = QLabel("If new AI4 models are released you may be able to download them "
            "separately without downloading the entire archive. Check the "
            "<a href='https://drive.google.com/drive/folders/1-fktZb3I9l-mQimJX2fZAmJCBj_t0yAF'>SetiAstro models Google drive</a>. "
            "Models must be unpacked into the location shown above.")
        self._advice_lbl.setTextFormat(Qt.TextFormat.RichText)
        self._advice_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self._advice_lbl.setOpenExternalLinks(True)
        self._advice_lbl.setWordWrap(True)
        mdl_vbox.addWidget(self._advice_lbl)

        self.dl_status_lbl = QLabel("")
        self.dl_status_lbl.setStyleSheet(
            "QLabel { color:#1976D2; font-style:italic; }")
        self.dl_status_lbl.setWordWrap(True)
        mdl_vbox.addWidget(self.dl_status_lbl)

        sep = QFrame(); sep.setFrameShape(QFrame.Shape.HLine)
        mdl_vbox.addWidget(sep)

        prune_note = QLabel(
            "Remove files you no longer need to save disk space.\n"
            "If only one format is present, that backend will always be used."
        )
        prune_note.setStyleSheet("color:#555; font-style:italic;")
        prune_note.setWordWrap(True)
        mdl_vbox.addWidget(prune_note)

        prune_row = QHBoxLayout()
        self.prune_onnx_btn  = QPushButton("Remove all ONNX models")
        self.prune_torch_btn = QPushButton("Remove all Torch models")
        self.prune_obs_btn   = QPushButton("Remove obsolete models")
        self.prune_obs_btn.setToolTip(
            "Removes model files that are no longer used by this version of the "
            "script (old filenames from previous AI versions). Safe to run at any "
            "time — current model files are never touched.")
        for btn in (self.prune_onnx_btn, self.prune_torch_btn, self.prune_obs_btn):
            btn.setMinimumHeight(28)
            prune_row.addWidget(btn)
        self.prune_onnx_btn.clicked.connect(lambda: self._on_prune("onnx"))
        self.prune_torch_btn.clicked.connect(lambda: self._on_prune("torch"))
        self.prune_obs_btn.clicked.connect(self._on_prune_obsolete)
        mdl_vbox.addLayout(prune_row)

        self.prune_status_lbl = QLabel("")
        self.prune_status_lbl.setStyleSheet("color:#1976D2; font-style:italic;")
        self.prune_status_lbl.setWordWrap(True)
        mdl_vbox.addWidget(self.prune_status_lbl)

        ort_note = QLabel(
            "ONNX Runtime: "
            + ("available — ONNX models will be preferred on CPU/DirectML."
            if _get_ort() is not None
            else "not installed — Torch backend will be used for all models.\n"
                    "Install onnxruntime (or onnxruntime-directml on Windows) to enable.")
        )
        ort_note.setWordWrap(True)
        ort_note.setStyleSheet(
            "color:#2e7d32;" if _get_ort() else "color:#e65100; font-style:italic;")
        mdl_vbox.addWidget(ort_note)

        vbox.addWidget(mdl_box)

        # Initialise the directory label
        installed = any_models_installed()
        self._settings_dir_lbl.setText(
            f"Location: {models_dir()}"
            + ("" if installed else "\n⚠  No models found — please download.")
        )
        if not installed:
            self._settings_dir_lbl.setStyleSheet("color:#b71c1c;")

        vbox.addStretch()
        return w

    def _on_browse_models_dir(self) -> None:
        from PyQt6.QtWidgets import QFileDialog
        start = (self._models_dir_edit.text()
                or str(models_dir()))
        chosen = QFileDialog.getExistingDirectory(
            self, "Select models directory", start,
            QFileDialog.Option.ShowDirsOnly)
        if not chosen:
            return
        self._models_dir_edit.setText(chosen)
        set_models_dir_override(Path(chosen))
        self._refresh_model_status()
        self._sync_settings()


    def _on_reset_models_dir(self) -> None:
        self._models_dir_edit.clear()
        set_models_dir_override(None)
        self._refresh_model_status()
        self._sync_settings()

    def _on_prune_obsolete(self) -> None:
        self.prune_obs_btn.setEnabled(False)
        self.prune_onnx_btn.setEnabled(False)
        self.prune_torch_btn.setEnabled(False)
        self.prune_status_lbl.setText("Scanning for obsolete files…")

        self.prune_worker = ObsoleteWorker()
        self.prune_worker.log_signal.connect(
            lambda msg: self.prune_status_lbl.setText(msg))
        self.prune_worker.finished_signal.connect(self._on_prune_finished)
        self.prune_worker.start()

    def _on_prune_finished(self, ok: bool, msg: str) -> None:
        self.prune_onnx_btn.setEnabled(True)
        self.prune_torch_btn.setEnabled(True)
        self.prune_obs_btn.setEnabled(True)       # ← ADD
        self.prune_status_lbl.setText(msg)
        self._refresh_model_status()
        if not ok:
            QMessageBox.warning(self, "Prune failed", msg)

    def _tab_settings(self) -> QWidget:
        w    = QWidget()
        vbox = QVBoxLayout(w)
        vbox.setSpacing(10)

        # Initialise the directory label now (before _refresh is wired up)
        installed = any_models_installed()
        self._settings_dir_lbl.setText(
            f"Location: {models_dir()}"
            + ("" if installed else "\n⚠  No models found — please download.")
        )
        if not installed:
            self._settings_dir_lbl.setStyleSheet("color:#b71c1c;")

        # --- Tiling -------------------------------------------------------
        tile_box  = QGroupBox("Tiling  (applies to all operations)")
        tile_form = QVBoxLayout(tile_box)

        note = QLabel(
            "Tile size and overlap must be multiples of 32.\n"
            "Larger tiles use more VRAM but may produce better blending."
        )
        note.setStyleSheet("QLabel { color:#555; font-style:italic; }")
        note.setWordWrap(True)
        tile_form.addWidget(note)

        def _spin32(lo, hi, default, label, tooltip=""):
            row = QHBoxLayout()
            row.addWidget(QLabel(label))
            sp = QSpinBox()
            sp.setRange(lo, hi)
            sp.setSingleStep(32)
            sp.setValue(default)
            if tooltip:
                sp.setToolTip(tooltip)
            sp.editingFinished.connect(
                lambda s=sp: s.setValue(round(s.value() / 32) * 32))
            row.addWidget(sp)
            row.addStretch()
            tile_form.addLayout(row)
            return sp

        self.tile_size_spin = _spin32(
            128, 1024, 512, "Tile size (px):",
            "Width and height of each processing tile.\n"
            "128–1024, must be a multiple of 32."
        )
        self.overlap_spin = _spin32(
            32, 96, 64, "Overlap (px):",
            "Overlap between adjacent tiles.\n"
            "32–96, must be a multiple of 32.\n"
            "Must be less than half the tile size."
        )

        def _validate_overlap():
            max_ov = (self.tile_size_spin.value() // 2) & ~31
            max_ov = max(32, min(max_ov, 96))
            self.overlap_spin.setMaximum(max_ov)
            if self.overlap_spin.value() > max_ov:
                self.overlap_spin.setValue(max_ov)

        self.tile_size_spin.valueChanged.connect(_validate_overlap)
        _validate_overlap()

        vbox.addWidget(tile_box)

        hw_box  = QGroupBox("Hardware")
        hw_vbox = QVBoxLayout(hw_box)
        self.gpu_chk = QCheckBox("Use GPU (CUDA / MPS / XPU / DirectML)")
        self.gpu_chk.setChecked(True)
        self.gpu_chk.stateChanged.connect(lambda _: self._refresh_model_status())
        hw_vbox.addWidget(self.gpu_chk)

        dev_lbl = QLabel(f"Detected device: {get_device(True)}")
        dev_lbl.setStyleSheet("QLabel { color: #555; font-style: italic; }")
        hw_vbox.addWidget(dev_lbl)

        # Backend preference                                          ← ADD
        bp_row = QHBoxLayout()
        bp_row.addWidget(QLabel("Inference backend:"))
        self.backend_combo = QComboBox()
        self.backend_combo.addItems(
            ["Automatic", "Prefer Torch", "Prefer ONNX Runtime"])
        self.backend_combo.setToolTip(
            "Automatic: ONNX Runtime on CPU/DirectML, Torch on CUDA/MPS/XPU.\n"
            "Prefer Torch: always use PyTorch if the .pth file is present.\n"
            "Prefer ONNX Runtime: always use ORT if the .onnx file is present.\n"
            "AI5: Torch on a PyTorch GPU, else ONNX Runtime on its GPU; Prefer Torch\n"
            "never uses the AI5 ONNX files, Prefer ONNX Runtime uses them if they are here.")
        self.backend_combo.currentIndexChanged.connect(
            self._on_backend_pref_changed)
        bp_row.addWidget(self.backend_combo)
        bp_row.addStretch()
        hw_vbox.addLayout(bp_row)

        vbox.addWidget(hw_box)
        vbox.addStretch()
        return w

    def _on_backend_pref_changed(self, idx: int) -> None:
        pref = ("auto", "torch", "onnx")[idx]
        set_backend_pref(pref)          # flushes _MODEL_CACHE
        self._refresh_model_status()

    def _build_mode_model_box(self, mode: str) -> QGroupBox:
        """
        Build a compact 'Models' status grid for one processing tab and register
        the label references so _refresh_model_status() can update them later.
        """
        from PyQt6.QtWidgets import QGridLayout

        box   = QGroupBox("Models")
        grid  = QGridLayout(box)
        grid.setSpacing(4)
        grid.setContentsMargins(8, 6, 8, 6)

        # Column headers
        for col, hdr in enumerate(_COL_HEADERS):
            lbl = QLabel(hdr)
            f = lbl.font(); f.setBold(True); lbl.setFont(f)
            lbl.setStyleSheet("color:#555;")
            grid.addWidget(lbl, 0, col)

        rows_info   = _MODE_MODEL_INFO.get(mode, [])
        label_refs  = []

        for r, (name, pth_key, onnx_key) in enumerate(rows_info, start=1):
            name_lbl  = QLabel(name)
            pth_lbl   = QLabel()
            onnx_lbl  = QLabel()
            pref_lbl  = QLabel()

            for lbl in (pth_lbl, onnx_lbl, pref_lbl):
                lbl.setMinimumWidth(68)

            grid.addWidget(name_lbl, r, 0)
            grid.addWidget(pth_lbl,  r, 1)
            grid.addWidget(onnx_lbl, r, 2)
            grid.addWidget(pref_lbl, r, 3)

            use_gpu = getattr(self, "gpu_chk", None)
            use_gpu = use_gpu.isChecked() if use_gpu else True
            _apply_row_state(pth_lbl, onnx_lbl, pref_lbl,
                            pth_key, onnx_key, use_gpu)

            label_refs.append((pth_lbl, onnx_lbl, pref_lbl, pth_key, onnx_key))

        self._mode_model_labels[mode] = label_refs
        return box

    def _refresh_model_status(self) -> None:
        """Re-evaluate all per-tab model indicators (called after download or GPU toggle)."""
        use_gpu = self.gpu_chk.isChecked()
        for mode, rows in self._mode_model_labels.items():
            for pth_lbl, onnx_lbl, pref_lbl, pth_key, onnx_key in rows:
                _apply_row_state(pth_lbl, onnx_lbl, pref_lbl,
                                pth_key, onnx_key, use_gpu)
        # Also refresh the settings-tab path label
        if hasattr(self, "_settings_dir_lbl"):
            installed = any_models_installed()
            self._settings_dir_lbl.setText(
                f"Location: {models_dir()}"
                + ("" if installed else "\n⚠  No models found — please download.")
            )
            self._settings_dir_lbl.setStyleSheet(
                "" if installed else "color:#b71c1c;")
        if hasattr(self, "_models_dir_edit"):
            ov = models_dir_override()
            if ov and not self._models_dir_edit.text():
                self._models_dir_edit.setText(str(ov))
        self._cc5_refresh()   # Cosmic Clarity 5: its models follow the models directory

    def _on_prune(self, target: str) -> None:
        label  = "ONNX" if target == "onnx" else "Torch (.pth / .pt)"
        answer = QMessageBox.question(
            self,
            f"Remove {label} models",
            f"This will permanently delete all {label} model files from:\n"
            f"{models_dir()}\n\n"
            "You can re-download them at any time. Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        self.prune_onnx_btn.setEnabled(False)
        self.prune_torch_btn.setEnabled(False)
        self.prune_status_lbl.setText(f"Removing {label} files…")

        self.prune_worker = PruneWorker(target)
        self.prune_worker.log_signal.connect(
            lambda msg: self.prune_status_lbl.setText(msg))
        self.prune_worker.finished_signal.connect(self._on_prune_finished)
        self.prune_worker.start()


    def _on_prune_finished(self, ok: bool, msg: str) -> None:
        self.prune_onnx_btn.setEnabled(True)
        self.prune_torch_btn.setEnabled(True)
        self.prune_status_lbl.setText(msg)
        self._refresh_model_status()
        if not ok:
            QMessageBox.warning(self, "Prune failed", msg)

    def show_help(self) -> None:
        HelpDialog(self).exec()

    def _settings_path(self) -> Path:
        cfg_dir = Path(self.siril.get_siril_configdir()) / "CosmicClarity_Native"
        cfg_dir.mkdir(parents=True, exist_ok=True)
        return cfg_dir / "settings.json"


    def _save_settings(self) -> None:
        import json
        if getattr(self, "_settings_saved", False):
            return
        self._settings_saved = True
        self._sync_settings()   # last chance to read widgets (no-op if gone)
        if not self._settings_cache:
            return
        try:
            self._settings_path().write_text(
                json.dumps(self._settings_cache, indent=2), encoding="utf-8")
        except Exception as exc:
            print(f"CosmicClarity: could not save settings: {exc}")

    def _load_settings(self) -> None:
        import json
        try:
            raw = self._settings_path().read_text(encoding="utf-8")
            data: dict = json.loads(raw)
        except FileNotFoundError:
            return   # first run — use widget defaults
        except Exception as exc:
            print(f"CosmicClarity: could not load settings: {exc}")
            return

        for key, widget, how in self._settings_widgets():
            if key in data:
                try:
                    _set_widget_value(widget, how, data[key])
                except Exception:
                    pass
        # Backward compat: upgrade old boolean denoise_lite key
        if "denoise_lite" in data and data.get("denoise_lite") and "denoise_variant" not in data:
            self.denoise_variant_combo.setCurrentText("Lite (faster, less VRAM)")
        # Restore models directory override before refreshing status
        ov_str = data.get("models_dir_override", "")
        if ov_str and Path(ov_str).is_dir():
            set_models_dir_override(Path(ov_str))
            if hasattr(self, "_models_dir_edit"):
                self._models_dir_edit.setText(ov_str)
        else:
            set_models_dir_override(None)
        # Sync the backend global to whatever was restored
        self._on_backend_pref_changed(self.backend_combo.currentIndex())
        self._cc5_after_load_settings()   # Cosmic Clarity 5

    # ------------------------------------------------------------------ run / cancel

    def _collect_params(self) -> dict:
        tab = self.tabs.currentIndex()
        # Settings (tab 5) always provide tile size, overlap and GPU flag
        base = {
            "use_gpu":    self.gpu_chk.isChecked(),
            "chunk_size": self.tile_size_spin.value(),
            "overlap":    self.overlap_spin.value(),
        }

        ai5 = self._cc5_collect()   # Cosmic Clarity 5 on this tab: its own settings
        if ai5 is not None:
            base.update(ai5)
            return base

        if tab == 0:  # Sharpen
            base.update({
                "sharpening_mode":             self.sharpen_mode_combo.currentText(),
                "stellar_amount":              self.stellar_slider.value() / 100.0,
                "nonstellar_amount":           self.ns_slider.value() / 100.0,
                "auto_psf":                    self.auto_psf_chk.isChecked(),
                "nonstellar_psf":              self.psf_spin.value(),
                "sharpen_channels_separately": self.sep_channels_chk.isChecked(),
                "temp_stretch":                self.sharpen_stretch_chk.isChecked(),
                "target_median":               0.25,
            })
        elif tab == 1:  # Denoise
            base.update({
                "denoise_mode":     self.denoise_mode_combo.currentText(),
                "denoise_strength": self.denoise_luma_slider.value() / 100.0,
                "denoise_color":    self.denoise_color_slider.value() / 100.0,
                "lite":             self.denoise_variant_combo.currentText() == "Lite (faster, less VRAM)",
                "walking":          self.denoise_variant_combo.currentText() == "Walking Noise",
                "temp_stretch":     self.denoise_stretch_chk.isChecked(),
                "target_median":    0.25,
            })
        elif tab == 2:  # Super-res
            base.update({
                "scale": int(self.scale_combo.currentText()[0]),
            })
        elif tab == 3:  # DarkStar
            base.update({
                "darkstar_mode":    self.ds_mode_combo.currentText(),
                "output_stars_only":self.ds_stars_only_chk.isChecked(),
                "darkstar_path":    self.ds_path_combo.currentData(),
            })
        elif tab == 4:  # Satellite
            base.update({
                "sat_mode":     self.sat_mode_combo.currentText(),
                "clip_trail":   self.sat_clip_chk.isChecked(),
                "sensitivity":  self.sat_sens_slider.value() / 100.0,
                "temp_stretch": self.sat_stretch_chk.isChecked(),
                "target_median": 0.25,
            })
        return base

    def _current_mode(self) -> str:
        tab = self.tabs.currentIndex()
        ai5_stage = self._cc5_mode()   # Cosmic Clarity 5 on this tab, or the Dust tab
        if ai5_stage: return ai5_stage
        if tab == 0: return "sharpen"
        if tab == 1:
            v = self.denoise_variant_combo.currentText()
            if v == "Lite (faster, less VRAM)": return "denoise_lite"
            if v == "Walking Noise":            return "denoise_1w"
            return "denoise"
        if tab == 2: return "superres"
        if tab == 3: return "darkstar"
        return "satellite"

    def _on_run_cancel(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.run_btn.setEnabled(False)
            self.progress_label.setText("Cancelling…")
            return

        mode = self._current_mode()
        if self._cc5_mode():
            # Cosmic Clarity 5: its own check (licence key, AI5 models)
            if not self._cc5_ensure_ready(mode):
                return
            req = []
        else:
            req = MODE_MODELS.get(mode, [])
        if req and not all(model_path(k).exists() for k in req):
            QMessageBox.critical(self, "Models missing",
                                 f"Required models for '{mode}' are not installed.\n"
                                 "Please download the models first.")
            return

        params = self._collect_params()
        self.worker = ProcessWorker(mode, params, self.siril)
        self.worker.progress_signal.connect(self._on_progress)
        self.worker.log_signal.connect(self._on_log)
        self.worker.finished_signal.connect(self._on_finished)
        self.worker.start()

        self.run_btn.setText("Cancel")
        self.tabs.setEnabled(False)
        self.progress_bar.setValue(0)
        self.progress_label.setText("Starting…")

    # ------------------------------------------------------------------ download

    def _on_download(self):
        self.dl_btn.setEnabled(False)
        self.dl_cancel_btn.setEnabled(True)
        self.dl_status_lbl.setText("Starting download…")

        zip_dst = models_dir() / "cc_models.zip"
        self.dl_worker = DownloadWorker(zip_dst)
        self.dl_worker.log_signal.connect(
            lambda msg: self.dl_status_lbl.setText(msg))
        self.dl_worker.finished_signal.connect(self._on_dl_finished)
        self.dl_worker.start()

    def _on_cancel_download(self):
        if self.dl_worker:
            self.dl_worker.cancel()
        self.dl_cancel_btn.setEnabled(False)
        self.dl_status_lbl.setText("Cancelling download…")

    def _on_dl_finished(self, ok: bool, msg: str):
        self.dl_btn.setEnabled(True)
        self.dl_cancel_btn.setEnabled(False)
        self.dl_status_lbl.setText(msg)
        if ok:
            self._refresh_model_status()          # ← replaces the old single-label update
            QMessageBox.information(self, "Download complete", msg)
        else:
            QMessageBox.warning(self, "Download failed", msg)

    # ------------------------------------------------------------------ progress / result

    def _on_progress(self, done: int, total: int, label: str):
        pct = int(done * 100 / max(total, 1))
        self.progress_bar.setValue(pct)
        self.progress_label.setText(f"{label}  ({done}/{total})")
        self.siril.update_progress(label, pct / 100.0)

    def _on_log(self, msg: str):
        self.progress_label.setText(msg)

    def _on_finished(self, ok: bool, msg: str):
        self.run_btn.setText("Run")
        self.run_btn.setEnabled(True)
        self.tabs.setEnabled(True)
        self.siril.reset_progress()

        if ok:
            self.progress_bar.setValue(100)
            self.progress_label.setText("Complete.")
        else:
            self.progress_label.setText(f"{'Cancelled.' if 'cancel' in msg.lower() else 'Error: ' + msg[:120]}")
            if "cancel" not in msg.lower():
                QMessageBox.critical(self, "Processing error", msg)

    def show_about(self) -> None:
        """Show the instructions dialog."""
        dialog = AboutDialog(self)
        dialog.exec()

def closeEvent(self, event):
    self._save_settings()
    if self.worker and self.worker.isRunning():
        self.worker.cancel()
        self.worker.wait(3000)
    if self.dl_worker and self.dl_worker.isRunning():
        self.dl_worker.cancel()
        self.dl_worker.wait(3000)
    if self.prune_worker and self.prune_worker.isRunning():
        self.prune_worker.wait(3000)
    self.siril.disconnect()
    event.accept()

# =============================================================================
# CLI / headless mode
# =============================================================================

def _build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="cosmic_clarity_siril.py",
        description="Cosmic Clarity for Siril — CLI mode "
                    "(Cosmic Clarity 5: --ai-version AI5, --mode dust, --mode licence)",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--mode", required=True,
                   choices=["sharpen", "denoise", "superres", "darkstar", "satellite",
                            "dust", "licence"],
                   help="Processing mode. dust: Dust and Donut Remover (AI5 only). "
                        "licence: the Cosmic Clarity 5 key and models (no image needed)")

    # Hardware
    p.add_argument("--cpu", action="store_true",
                   help="Force CPU (disable GPU)")
    p.add_argument("--device", default="auto", choices=["auto", "cpu", "fastest"],    # Astro Studio
                   help="auto: the GPU when there is one. fastest (sharpen, denoise): time one tile on the GPU "
                        "and on the CPU once per computer and use the faster")
    p.add_argument("--tile-size", type=int, default=512, metavar="PIXELS",
                   help="Tile size for all operations (128–1024, multiple of 32)")
    p.add_argument("--overlap",   type=int, default=64,  metavar="PIXELS",
                   help="Tile overlap for all operations (32–96, multiple of 32)")

    # Sharpen
    sg = p.add_argument_group("Sharpen options")
    sg.add_argument("--sharpening-mode", default="Both",
                    choices=["Both", "Stellar Only", "Non-Stellar Only"])
    sg.add_argument("--stellar-amount",     type=float, default=0.5,
                    metavar="0-1")
    sg.add_argument("--nonstellar-amount",  type=float, default=0.5,
                    metavar="0-1")
    sg.add_argument("--nonstellar-psf",     type=float, default=3.0,
                    metavar="1-8",
                    help="PSF radius when auto-PSF is disabled")
    sg.add_argument("--no-auto-psf",        action="store_true",
                    help="Disable per-chunk PSF auto-measurement")
    sg.add_argument("--sharpen-channels",   action="store_true",
                    help="Sharpen R/G/B channels separately")
    sg.add_argument("--sharpen-stretch",    action="store_true",
                    help="Force pre-stretch before sharpening")

    # Denoise
    dg = p.add_argument_group("Denoise options")
    dg.add_argument("--denoise-mode",     default="full",
                    choices=["full", "luminance", "separate"])
    dg.add_argument("--denoise-strength", type=float, default=0.5,
                    metavar="0-1")
    dg.add_argument("--denoise-color",    type=float, default=None,
                    metavar="0-1",
                    help="Colour denoising strength (defaults to --denoise-strength)")
    dg.add_argument("--lite",             action="store_true",
                    help="Use the lighter NAFNet variant")
    dg.add_argument("--walking",          action="store_true",
                    help="Use the Walking Noise NAFNet variant")
    dg.add_argument("--denoise-stretch",  action="store_true",
                    help="Force pre-stretch before denoising")

    # Super-res
    srg = p.add_argument_group("Super-resolution options")
    srg.add_argument("--scale", type=int, default=2,
                     choices=[2, 3, 4])

    # DarkStar
    dsg = p.add_argument_group("Star removal options")
    dsg.add_argument("--darkstar-mode",   default="unscreen",
                     choices=["unscreen", "additive"])
    dsg.add_argument("--stars-only",      action="store_true",
                     help="Compute and save stars-only layer")
    dsg.add_argument("--darkstar-path",   default="hybrid_luma_color",
                     choices=[k for k, _ in DARKSTAR_PATHS],
                     help="Star removal on a colour image: which models do the work")

    # Satellite
    satg = p.add_argument_group("Satellite removal options")
    satg.add_argument("--sat-mode",      default="full", choices=["full", "luminance"])
    satg.add_argument("--no-clip-trail", action="store_true",
                      help="Disable trail clipping (keep raw network output)")
    satg.add_argument("--sensitivity",   type=float, default=0.1, metavar="0-1",
                      help="Trail clip sensitivity (lower = more aggressive)")
    satg.add_argument("--sat-stretch",   action="store_true",
                      help="Force pre-stretch before satellite removal")

    _cc5_add_cli_options(p)   # Cosmic Clarity 5

    return p


def _cli_progress(done: int, total: int, label: str) -> None:
    pct = int(done * 100 / max(total, 1))
    _pf = os.environ.get("ASTROSTUDIO_PROGRESS")      # Astro Studio: siril-cli buffers stdout, so report via a file
    if _pf:
        try:
            with open(_pf, "w", encoding="utf-8") as fh:
                fh.write(f"{pct} {label}")
        except OSError:
            pass
    bar = "#" * (pct // 5) + "-" * (20 - pct // 5)
    if done == 1 or done >= total or (done * 20 // max(total, 1)) != ((done - 1) * 20 // max(total, 1)): print(f"  [{bar}] {pct:3d}%  {label}", flush=True)
    if done >= total:
        print()


# ---- Cosmic Clarity 5 (AI5) on the command line ---------------------------------------------------

def _cc5_add_cli_options(p: argparse.ArgumentParser) -> None:
    """--ai-version, the AI5 settings, --mode dust and the actions of --mode licence."""
    p.add_argument("--ai-version", default="AI4", type=str.upper, choices=["AI4", "AI5"],
                   help="AI4: the free models. AI5: Cosmic Clarity 5, for sharpen, denoise, "
                        "superres and darkstar (needs a licence key: see --mode licence). "
                        "--mode dust is always AI5")

    ag = p.add_argument_group(
        "Cosmic Clarity 5 options (with --ai-version AI5)",
        "The amounts come from the options above: --stellar-amount, --nonstellar-amount, "
        "--denoise-strength, --denoise-color, --scale, --stars-only, --darkstar-mode, --darkstar-path. "
        "Tile size, overlap, PSF and the pre-stretch options do not apply to AI5.")
    ag.add_argument("--ai5-correct-mode", default="correct_sharpen",
                    choices=["correct_sharpen", "sharpen_only", "correct_only"],
                    help="Sharpen: aberration correction then sharpening, sharpening only, "
                         "or correction only")
    ag.add_argument("--ai5-no-spike-rule", action="store_true",
                    help="Sharpen: also sharpen the faint far ends of diffraction spikes")
    ag.add_argument("--ai5-no-star-colour", action="store_true",
                    help="Sharpen: turn off the rule that keeps each star's own colour")
    ag.add_argument("--ai5-star-light", action="store_true",
                    help="Sharpen: on a linear image, a star gains no more light than it had")
    ag.add_argument("--ai5-denoise-option", default="normal",
                    choices=["normal", "banding", "freq", "walking"],
                    help="Denoise: ordinary noise, whole-row / whole-column banding only, "
                         "fine and coarse noise by separate amounts, or walking noise")
    ag.add_argument("--ai5-fine-luma",    type=float, default=1.0, metavar="0-1",
                    help="Denoise 'freq': share removed of the fine brightness noise")
    ag.add_argument("--ai5-coarse-luma",  type=float, default=1.0, metavar="0-1",
                    help="Denoise 'freq': share removed of the coarse brightness noise")
    ag.add_argument("--ai5-fine-color",   type=float, default=1.0, metavar="0-1",
                    help="Denoise 'freq': share removed of the fine colour noise")
    ag.add_argument("--ai5-coarse-color", type=float, default=1.0, metavar="0-1",
                    help="Denoise 'freq': share removed of the coarse colour noise")
    ag.add_argument("--ai5-split",        type=float, default=6.0, metavar="1.5-32",
                    help="Denoise 'freq': detail size in pixels where fine ends and coarse begins")
    ag.add_argument("--ai5-snr",          type=float, default=3.0, metavar="0-50",
                    help="Denoise 'freq': coarse noise is removed only below this signal-to-noise "
                         "(0 = everywhere)")
    ag.add_argument("--ai5-grain",        type=float, default=0.0, metavar="0-1",
                    help="Super-resolution: new fine grain added to the enlarged image")

    dg = p.add_argument_group("Dust and Donut Remover options (--mode dust; AI5 only, beta)")
    dg.add_argument("--dust-strength",   type=float, default=1.0, metavar="0-2",
                    help="How much of the dust that was found is corrected")
    dg.add_argument("--dust-correction", default="divide", choices=["divide", "subtract"],
                    help="divide: as a flat would. subtract: add the missing light back")
    dg.add_argument("--dust-map",        action="store_true",
                    help="Also save the dust map as dustmap_<filename>")

    lg = p.add_argument_group(
        "Cosmic Clarity 5 licence (--mode licence; no image needed)",
        "With no option it prints whether AI5 is licensed and whether its models are here. "
        "The key is checked on this computer; only the model download uses the network. "
        "Licence terms: " + AI5_TERMS_URL)
    lx = lg.add_mutually_exclusive_group()
    lx.add_argument("--key", metavar="KEY",
                    help="The licence key from your member page (it starts with SASPRO-AI5)")
    lx.add_argument("--key-file", metavar="FILE",
                    help="A text file that holds the key; keeps the key out of Siril's log")
    lx.add_argument("--remove-licence", action="store_true",
                    help="Forget the licence in this script. The downloaded models stay")
    lg.add_argument("--download-models", action="store_true",
                    help="Download the AI5 models, or bring them up to the current release. "
                         "Runs by itself after --key / --key-file")
    lg.add_argument("--no-download", action="store_true",
                    help="With --key / --key-file: save the key only")


def _cc5_cli_licence(args) -> int:
    """--mode licence: enter or remove the key, download the models, print the status.
    Returns 0 when done (status alone: licensed and the models are here), 1 otherwise, 2 for a
    key file that cannot be read."""
    if _CC5_ERROR:
        print("ERROR: Cosmic Clarity 5 is not available in this run: " + _CC5_ERROR,
              file=sys.stderr)
        return 1
    lic   = _CC5.ai5_license
    acted = False
    try:
        if args.remove_licence:
            ai5_remove_licence()
            acted = True
            print("The AI5 licence was removed from this script.")
        text = None
        if args.key_file:
            try:
                text = Path(args.key_file).read_text(encoding="utf-8", errors="ignore")
            except OSError as exc:
                print(f"ERROR: could not read {args.key_file}: {exc}", file=sys.stderr)
                return 2
        elif args.key:
            text = args.key
        if text is not None:
            info = ai5_save_licence(text)
            acted = True
            print(f"Licence saved. Licensed to {info['name']}.")
            print(AI5_TERMS_NOTE + "  " + AI5_TERMS_URL)
        if args.download_models or (text is not None and not args.no_download):
            last = {"pct": -1, "text": ""}

            def _progress(done, total, line):
                if line and line != last["text"]:
                    last["text"] = line
                    print(line, flush=True)
                if total:
                    pct = int(100 * done / total)
                    if pct != last["pct"] and pct % 5 == 0:
                        last["pct"] = pct
                        print(f"  {pct}%", flush=True)

            out = ai5_sync_models(progress=_progress)
            acted = True
            print(f"AI5 models: release {out['release']}, {out['downloaded']} file(s) downloaded.")
    except lic.Ai5Error as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        if getattr(exc, "detail", ""):
            print(f"  details: {exc.detail}", file=sys.stderr)
        return 1

    st = ai5_status()
    print("Cosmic Clarity 5 (AI5)")
    print("  Licence: " + (f"licensed to {st['name']}" if st["licensed"]
                           else "not licensed on this computer")
          + ("  (SetiAstroSuite Pro's key)" if st["shared_licence"] else ""))
    if st["models_ready"]:
        print(f"  Models:  release {st['release']}, {st['files']} model files"
              + (" (PyTorch, and ONNX Runtime for this computer's GPU)" if st["uses_onnx"] else "")
              + f", in {st['folder']}"
              + ("  (SetiAstroSuite Pro's folder, read only)" if st["shared_models"] else ""))
    else:
        print(f"  Models:  not downloaded (folder: {st['folder']})")
    if not st["licensed"]:
        print("  Enter the key from your member page:  --mode licence --key-file FILE")
    elif not st["models_ready"]:
        print("  Download the models:  --mode licence --download-models")
    else:
        print("  Use it with --ai-version AI5 (sharpen, denoise, superres, darkstar) "
              "or --mode dust.")
    return 0 if (acted or (st["licensed"] and st["models_ready"])) else 1


def _cc5_cli_run(siril, args) -> int:
    """--ai-version AI5 (or --mode dust): one Cosmic Clarity 5 stage on the loaded image."""
    mode = args.mode
    if mode not in AI5_STAGES:
        print(f"ERROR: --mode {mode} has no Cosmic Clarity 5 model. "
              "Run it without --ai-version AI5.", file=sys.stderr)
        return 1

    params: dict = {"use_gpu": not args.cpu, "ai5": True}
    if mode == "sharpen":
        preset = {
            "stellar_amount":       args.stellar_amount,
            "nonstellar_amount":    args.nonstellar_amount,
            "stellar_correct_mode": args.ai5_correct_mode,
            "ai5_spike_rule":       not args.ai5_no_spike_rule,
            "ai5_star_colour":      not args.ai5_no_star_colour,
            "ai5_star_light":       args.ai5_star_light,
        }
    elif mode == "denoise":
        preset = {
            "ai5_denoise_mode":    args.ai5_denoise_option,
            "denoise_luma":        args.denoise_strength,
            "denoise_color":       args.denoise_color if args.denoise_color is not None
                                   else args.denoise_strength,
            "ai5_dn_fine_luma":    args.ai5_fine_luma,
            "ai5_dn_coarse_luma":  args.ai5_coarse_luma,
            "ai5_dn_fine_color":   args.ai5_fine_color,
            "ai5_dn_coarse_color": args.ai5_coarse_color,
            "ai5_dn_scale":        args.ai5_split,
            "ai5_dn_snr":          args.ai5_snr,
        }
    elif mode == "superres":
        preset = {"scale": args.scale, "ai5_sr_grain": args.ai5_grain}
    elif mode == "darkstar":
        preset = {"processing_path": args.darkstar_path}
        params.update({
            "darkstar_mode":     args.darkstar_mode,
            "output_stars_only": args.stars_only,
        })
    else:  # dust
        preset = {"dust_strength": args.dust_strength, "dust_correction": args.dust_correction}
        params["dust_map"] = args.dust_map
    params["ai5_preset"] = preset

    ok, why = ai5_ready(mode, preset)
    if not ok:
        print("ERROR: " + why, file=sys.stderr)
        print("       From the command line:  pyscript CosmicClarity_Native.py "
              "--mode licence --key-file FILE", file=sys.stderr)
        return 1

    img, was_mono, was_planar, is_uint16 = siril_get_image(siril)
    print(f"Image: {img.shape[1]}×{img.shape[0]} px  "
          f"{'mono' if was_mono else 'colour'}  "
          f"{'uint16' if is_uint16 else 'float32'}")
    print(f"Running: {AI5_STAGES[mode]} …")
    try:
        run_ai5(siril, mode, img, was_mono, was_planar, is_uint16, params,
                progress_cb=_cli_progress, log=print)
    except RuntimeError as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        return 1
    siril.log(f"Cosmic Clarity [{mode}, AI5] complete.")
    print("Done.")
    return 0


def _astrostudio_fastest(mode: str, params: dict) -> bool:
    """Astro Studio: True when the GPU runs this mode's network faster than the CPU on this computer.

    A GPU that torch drives itself (CUDA, MPS, XPU) is taken as faster. An ONNX Runtime GPU provider can be
    slower than the CPU: on an Intel UHD laptop DirectML took 1.2x (sharpen) to 1.9x (denoise) as long as
    the CPU, with the same pixels to 6e-5. So one tile is timed on each, once, and the answer is kept in
    astrostudio_device.json beside the models (delete it to time again)."""
    dev = get_device(True)
    if device_kind(dev) in ("cuda", "mps", "xpu"):
        return True
    ort = _get_ort()
    prov = _ort_providers(True) if ort is not None else []
    gpu_name = prov[0][0] if prov and prov[0][0] != "CPUExecutionProvider" else device_kind(dev)
    if gpu_name == "cpu":
        return False
    lite, walking = bool(params.get("lite")), bool(params.get("walking"))
    variant = "1w" if walking else "lite" if lite else "full"
    tile_n = int(params.get("chunk_size", 512))
    key = (f"{mode}-{variant if mode == 'denoise' else 'both'}|{gpu_name}|tile {tile_n}"
           f"|onnxruntime {getattr(ort, '__version__', '-')}|torch {torch.__version__}")
    cache = models_dir() / "astrostudio_device.json"
    try:
        known = json.loads(cache.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        known = {}
    if isinstance(known.get(key), dict) and "use_gpu" in known[key]:
        use = bool(known[key]["use_gpu"])
        print(f"Astro Studio: {'GPU' if use else 'CPU'} for {mode} on this computer (timed before)", flush=True)
        return use

    if mode == "sharpen":
        load = load_sharpen_models
        run = _infer_stellar
        mkey = lambda g: f"sharpen_{g}"
    else:
        load = lambda g: load_denoise_models(g, lite, walking)
        run = lambda m, x: _infer_denoise_2d(m, m.mono, x)
        mkey = lambda g: f"denoise_{g}_{variant}"
    m_gpu, m_cpu = load(True), load(False)
    if not m_gpu.is_onnx and device_kind(m_gpu.device) == "cpu":
        return False                               # both settings end up on the CPU
    rng = np.random.default_rng(0)
    tile = np.clip(rng.normal(0.1, 0.02, (tile_n, tile_n)), 0, 1).astype(np.float32)

    def seconds(m):
        run(m, tile)                               # warm-up: DirectML compiles its shaders on the first run
        t0 = time.perf_counter()
        run(m, tile)
        return time.perf_counter() - t0

    print(f"Astro Studio: timing one {tile_n} px tile of {mode} on the GPU ({gpu_name}) and on the CPU, "
          "once for this computer…", flush=True)
    tg, tc = seconds(m_gpu), seconds(m_cpu)
    use = tg <= tc
    _MODEL_CACHE.pop(mkey(not use), None)          # free the slower one
    print(f"Astro Studio: GPU {tg:.2f} s, CPU {tc:.2f} s per tile -> {'GPU' if use else 'CPU'}", flush=True)
    known[key] = {"use_gpu": use, "gpu_s": round(tg, 3), "cpu_s": round(tc, 3),
                  "when": time.strftime("%Y-%m-%d %H:%M")}
    try:
        cache.write_text(json.dumps(known, indent=1), encoding="utf-8")
    except OSError as exc:
        print(f"Astro Studio: could not save {cache} ({exc})", flush=True)
    return use


def run_cli(argv: list[str]) -> int:
    parser = _build_arg_parser()
    args   = parser.parse_args(argv)

    # Connect to Siril
    try:
        siril = s.SirilInterface()
        siril.connect()
    except Exception as exc:
        print(f"ERROR: Could not connect to Siril: {exc}", file=sys.stderr)
        return 1

    set_siril_iface(siril)   # ← add this line

    try:
        try:
            siril.cmd("requires", "1.4.2")
        except Exception as exc:
            print(f"ERROR: Siril version requirement not met: {exc}", file=sys.stderr)
            return 1

        if args.mode == "licence":
            # Cosmic Clarity 5 key and models: no image needed
            init_models_dir(siril)
            return _cc5_cli_licence(args)

        if not siril.is_image_loaded():
            print("ERROR: No image is loaded in Siril.", file=sys.stderr)
            return 1

        init_models_dir(siril)

        mode = args.mode
        if mode == "dust" or args.ai_version == "AI5":
            return _cc5_cli_run(siril, args)   # Cosmic Clarity 5

        _denoise_mode = ("denoise_1w" if args.walking else
                         "denoise_lite" if args.lite else mode)
        req  = MODE_MODELS.get(_denoise_mode if mode == "denoise" else mode,
                               MODE_MODELS.get(mode, []))
        missing = [k for k in req if not model_path(k).exists()]
        if missing:
            print(f"ERROR: Required models missing: {missing}", file=sys.stderr)
            print(f"       Expected location: {models_dir()}", file=sys.stderr)
            print("       Run the script in GUI mode and click 'Download Models'.",
                  file=sys.stderr)
            return 1

        # Snap tile-size and overlap to nearest multiple of 32 and validate
        tile_size = max(128, min(1024, (args.tile_size // 32) * 32))
        overlap   = max(32,  min(96,   (args.overlap   // 32) * 32))
        overlap   = min(overlap, (tile_size // 2) & ~31)  # must be < tile_size/2
        overlap   = max(32, overlap)

        params: dict = {
            "use_gpu":    not args.cpu,
            "chunk_size": tile_size,
            "overlap":    overlap,
        }

        if mode == "sharpen":
            params.update({
                "sharpening_mode":             args.sharpening_mode,
                "stellar_amount":              args.stellar_amount,
                "nonstellar_amount":           args.nonstellar_amount,
                "nonstellar_psf":              args.nonstellar_psf,
                "auto_psf":                    not args.no_auto_psf,
                "sharpen_channels_separately": args.sharpen_channels,
                "temp_stretch":                args.sharpen_stretch,
                "target_median":               0.25,
            })
        elif mode == "denoise":
            params.update({
                "denoise_mode":    args.denoise_mode,
                "denoise_strength":args.denoise_strength,
                "denoise_color":   args.denoise_color if args.denoise_color is not None
                                   else args.denoise_strength,
                "lite":            args.lite,
                "walking":         args.walking,
                "temp_stretch":    args.denoise_stretch,
                "target_median":   0.25,
            })
        elif mode == "superres":
            params.update({"scale": args.scale})
        elif mode == "darkstar":
            params.update({
                "darkstar_mode":    args.darkstar_mode,
                "output_stars_only":args.stars_only,
                "darkstar_path":    args.darkstar_path,
            })
        elif mode == "satellite":
            params.update({
                "sat_mode":      args.sat_mode,
                "clip_trail":    not args.no_clip_trail,
                "sensitivity":   args.sensitivity,
                "temp_stretch":  args.sat_stretch,
                "target_median": 0.25,
            })

        # Astro Studio: --device cpu / fastest
        if params["use_gpu"] and args.device == "cpu":
            params["use_gpu"] = False
        elif params["use_gpu"] and args.device == "fastest" and mode in ("sharpen", "denoise"):
            params["use_gpu"] = _astrostudio_fastest(mode, params)

        img, was_mono, was_planar, is_uint16 = siril_get_image(siril)
        print(f"Image: {img.shape[1]}×{img.shape[0]} px  "
                f"{'mono' if was_mono else 'colour'}  "
                f"{'uint16' if is_uint16 else 'float32'}")

            # siril.undo_save_state(f"Cosmic Clarity – {mode}")
            # (currently we don't save undo states for commands)

        print(f"Running: {mode} …")
        if mode == "sharpen":
            result = process_sharpen(img, params, progress_cb=_cli_progress)
            siril_set_image(siril, result, was_mono, was_planar, is_uint16)

        elif mode == "denoise":
            result = process_denoise(img, params, progress_cb=_cli_progress)
            siril_set_image(siril, result, was_mono, was_planar, is_uint16)

        elif mode == "superres":
            result = process_superres(img, params, progress_cb=_cli_progress)
            # result is (H*scale, W*scale, 3) — sirilpy expects (C, H, W)
            out = np.transpose(result.astype(np.float32, copy=False), (2, 0, 1))
            with siril.image_lock():
                siril.set_image_pixeldata(out)

        elif mode == "darkstar":
            starless, so = process_darkstar(img, params, progress_cb=_cli_progress)
            siril_set_image(siril, starless, was_mono, was_planar, is_uint16)
            if so is not None:
                savename = save_beside(siril, so, was_mono, was_planar, is_uint16,
                                       "starmask_", "starless")
                print(f"Starmask layer computed and saved as {savename}.")

        elif mode == "satellite":
            result, detected = process_satellite(img, params, progress_cb=_cli_progress)
            siril_set_image(siril, result, was_mono, was_planar, is_uint16)
            if not detected:
                print("No satellite trails detected in this image.")

        siril.log(f"Cosmic Clarity [{mode}] complete.")
        print("Done.")
        return 0

    finally:
        siril.disconnect()


# =============================================================================
# Cosmic Clarity 5 engine  (generated from SetiAstroSuite Pro's sources, then adapted for Siril)
# =============================================================================
#
# This section is SetiAstroSuite Pro's own Cosmic Clarity 5 code, (c) Franklin Marek / SetiAstro,
# contributed by its author, so that AI5 gives the same pixels in Siril as it does in SASpro.
# It is made by a small tool (gen_ai5_block.py) that copies, word for word, the definitions the
# AI5 entry points use, one function per SASpro module:
#
#     _CC5.ai5_license       the licence key check, the download list, the encrypted model files
#                            (decrypted in memory only: never written to disk)
#     _CC5.ai5_engine        run_stage(): sharpen, denoise, darkstar, dust, superres
#     _CC5.ai5_onnx          the same nets through ONNX Runtime, for a computer whose torch has no GPU
#                            but whose ONNX Runtime has one; the ONNX files are encrypted and
#                            unlocked the same way
#     _CC5.ai5_spikes, _CC5.ai5_star_colour, _CC5.ai5_dust, _CC5.ai5_superres
#                            the rules and runners of the single tools
#     _CC5.darkstar_engine, _CC5.sharpen_engine, _CC5.denoise_engine, and the small helpers
#                            tiling, stretch and the networks, as SASpro has them
#
# What differs from the SASpro source: import lines ("from setiastro... import x" is
# "x = _CC5.<module>.x" here), "global" is "nonlocal" (a module's top level is a function here),
# the few messages that named SASpro's own windows, quotes round the type hints written
# "X | None" (so that this section also loads on Python 3.9), and ONE line of logic: in
# missing_files() the entries of the download list go through _cc5_wanted_files(), so that a file
# this script has no use for is skipped.
#
# Siril changes, each marked "Siril:" where it is made, so that AI5 runs on the torch and the
# ONNX Runtime that sirilpy installs, on every platform, as AI4 does:
#   - the torch device is _cc5_torch_device() (sirilpy's TorchHelper: CUDA / ROCm, MPS, XPU),
#     not CUDA-or-CPU, asked by _backend_guard.ai5_device(), which keeps SASpro's MPS rules
#     (MPS check, fall-back to the CPU); the Denoise tile and the TLC switch treat MPS and XPU
#     as GPUs;
#   - ai5_onnx takes its GPU providers from sirilpy's ONNXHelper (_cc5_ort_gpu_providers), not
#     DirectML alone, and is not limited to Windows; DirectML keeps SASpro's settings and
#     safeguards; wanted() asks _cc5_onnx_wanted() and usable() honours the Inference backend;
#   - remove_stars, _backend_guard, _fastops, _stretch_guard, _tlc, darkstar_engine,
#     denoise_engine and sharpen_engine are built by _cc5_build_shared(), outside the AI5
#     try / except, because the AI4 code uses them too;
#   - darkstar_engine's DarkStarNAFNet carries its NAFBlock as an attribute: the AI4 nets use it.
# Running gen_ai5_block.py again would lose these changes: re-apply them (search for "Siril:").


def _cc5_build_ai5_license():
    """From SASpro: src/setiastro/saspro/ai5_license.py (52 definitions, copied unchanged)."""
    import base64
    import hashlib
    import io
    import json
    import os
    import re
    import struct
    from pathlib import Path
    from typing import Callable, Optional

    PUBLIC_KEY = "-NlIh14u8eFlUCzQEyqqSXPBZ-hX66tIR2xlA_kbMDE"

    DOWNLOAD_BASES = (
        "https://github.com/setiastro/cosmic-clarity-models/releases/download/cc5/",
        "https://f005.backblazeb2.com/file/setiastro-cosmicclarity/ai5/",
        "https://s3.us-east-005.backblazeb2.com/setiastro-cosmicclarity/ai5/",
    )

    MANIFEST_NAME = "ai5_manifest.json"

    MODELS_SUBFOLDER = "ai5"

    LICENCE_FILE_NAME = "ai5_licence.key"

    PREFIX = "SASPRO-AI5-1."

    PRODUCT = "cc-ai5"

    SIG_CHARS = 86                    # 64 signature bytes as base64url without padding

    MAGIC = b"SASAI5\x00\x01"

    HEAD_FIXED = struct.Struct(">8sHIQ16s7sH")

    TAG = 16

    ProgressCB = Optional[Callable[[int, int, str], None]]

    class Ai5Error(Exception):
        """Something about AI5 could not be done. str() is plain words for the user; `detail` holds the
        technical error, if any, for a "Show details" box or the log."""

        def __init__(self, message: str, detail: str = ""):
            super().__init__(message)
            self.detail = detail

    class LicenceError(Ai5Error):
        """The licence key or an encrypted model file could not be used."""

    class DownloadError(Ai5Error):
        """The models could not be downloaded."""

    class DownloadCancelled(Ai5Error):
        """The user stopped the download. What arrived so far is kept, and the next try carries on from it."""

    def _b64u_dec(text: str) -> bytes:
        return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))

    def _crypto():
        """The few pieces of `cryptography` this module uses, imported on first use."""
        try:
            from cryptography.exceptions import InvalidSignature, InvalidTag
            from cryptography.hazmat.primitives import hashes
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
            from cryptography.hazmat.primitives.kdf.hkdf import HKDF
        except Exception as e:                                             # missing, or its DLL failed to load
            raise LicenceError(
                "The Python package 'cryptography' is missing, so AI5 licence keys cannot be read. "
                "Run the script again so that Siril can install it, then try again.", detail="cryptography: %r" % (e,)) from None
        return InvalidSignature, InvalidTag, hashes, Ed25519PublicKey, AESGCM, HKDF

    def _write_atomic(path: Path, data: bytes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, path)

    def sha256_file(path: "str | os.PathLike", should_cancel=None) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                if should_cancel and should_cancel():
                    raise DownloadCancelled("Download stopped.")
                h.update(block)
        return h.hexdigest()

    def clean_key_text(text: str) -> str:
        """Pull the key out of whatever was pasted: a key broken over several lines, with spaces, quote
        marks, or other text around it. Returns the key in its exact form, or raises LicenceError."""
        squeezed = re.sub(r"[^A-Za-z0-9_.\-]", "", text or "")
        start = squeezed.find(PREFIX)
        if start < 0:
            raise LicenceError("That doesn't look like an AI5 licence key. It starts with SASPRO-AI5.")
        rest = squeezed[start + len(PREFIX):]
        dot = rest.find(".")
        if dot <= 0 or len(rest) < dot + 1 + SIG_CHARS:
            raise LicenceError("The licence key is incomplete. Copy the whole key from the member page, "
                               "to its last character.")
        payload, sig = rest[:dot], rest[dot + 1:dot + 1 + SIG_CHARS]
        if not re.fullmatch(r"[A-Za-z0-9_\-]+", payload) or not re.fullmatch(r"[A-Za-z0-9_\-]+", sig):
            raise LicenceError("The licence key is damaged. Copy it again from the member page.")
        return PREFIX + payload + "." + sig

    def verify_licence(text: str, public_key: "str | bytes | None" = None) -> dict:
        """Check a pasted key. Returns
        {"id", "name", "email", "issued", "key_version", "content_key" (32 bytes), "text" (the clean key)}.
        Raises LicenceError with a message for the user."""
        key_text = clean_key_text(text)
        InvalidSignature, _tag, _hashes, Ed25519PublicKey, _aes, _hkdf = _crypto()
        body, sig_text = key_text.rsplit(".", 1)
        pub = PUBLIC_KEY if public_key is None else public_key
        try:
            raw_pub = _b64u_dec(pub) if isinstance(pub, str) else bytes(pub)
            Ed25519PublicKey.from_public_bytes(raw_pub).verify(_b64u_dec(sig_text), body.encode("ascii"))
        except (InvalidSignature, ValueError):
            raise LicenceError("This licence key is not valid. Copy it again from the member page, "
                               "using the Copy key button there.") from None
        try:
            p = json.loads(_b64u_dec(body[len(PREFIX):]).decode("utf-8"))
            content_key = _b64u_dec(p["k"])
            out = {"id": str(p["id"]), "name": str(p["n"]), "email": str(p["e"]), "issued": int(p["t"]),
                   "key_version": int(p["kv"]), "content_key": content_key, "text": key_text}
            ok = p.get("v") == 1 and p.get("p") == PRODUCT and len(content_key) == 32
        except Exception:
            ok = False
        if not ok:
            raise LicenceError("This licence key is for a different product or a newer version of this script. "
                               "Update the script and try again.")
        return out

    def licence_path() -> Path:
        """The stored key: in the per-user data folder, not the models folder, so moving the models to
        another drive (or unplugging it) never loses the licence."""
        default_root = _CC5.data_locations.default_root
        return default_root() / LICENCE_FILE_NAME

    def save_licence(text: str) -> dict:
        """Check a pasted key and, if it is good, remember it. Returns what verify_licence returns."""
        info = verify_licence(text)
        try:
            _write_atomic(licence_path(), (info["text"] + "\n").encode("ascii"))
        except OSError as e:
            raise LicenceError("The licence key is good, but it could not be saved in %s."
                               % licence_path().parent, detail=repr(e)) from None
        return info

    def load_licence() -> "dict | None":
        """The stored licence, checked again, or None when there is none (or it no longer checks out)."""
        try:
            text = licence_path().read_text(encoding="ascii", errors="ignore")
        except OSError:
            return None
        try:
            return verify_licence(text)
        except LicenceError:
            return None

    def clear_licence() -> None:
        try:
            licence_path().unlink()
        except OSError:
            pass

    def licensed_to() -> "str | None":
        """The name on the stored licence ("Licensed to ..."), or None."""
        lic = load_licence()
        return lic["name"] if lic else None

    def _file_key(content_key: bytes, salt: bytes) -> bytes:
        _sig, _tag, hashes, _pub, _aes, HKDF = _crypto()
        return HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=b"sasai5 file key v1").derive(content_key)

    def _nonce(prefix: bytes, index: int, last: bool) -> bytes:
        return prefix + struct.pack(">IB", index, 1 if last else 0)

    def read_header(f) -> dict:
        fixed = f.read(HEAD_FIXED.size)
        if len(fixed) != HEAD_FIXED.size:
            raise LicenceError("This is not an AI5 model file, or the download is incomplete.")
        magic, key_version, chunk, plain_size, salt, prefix, name_len = HEAD_FIXED.unpack(fixed)
        if magic != MAGIC or not (1024 <= chunk <= 1 << 26):
            raise LicenceError("This is not an AI5 model file, or it needs a newer version of this script.")
        name_b = f.read(name_len)
        if len(name_b) != name_len:
            raise LicenceError("This AI5 model file is incomplete. Download the AI5 models again.")
        return {"key_version": key_version, "chunk": chunk, "plain_size": plain_size, "salt": salt, "prefix": prefix,
                "name": name_b.decode("utf-8", "replace"), "header": fixed + name_b}

    def decrypt_chunks(f, content_key: bytes, key_version: "int | None" = None):
        """Yield the plain bytes of an encrypted file object, chunk by chunk. Nothing is written to disk."""
        h = read_header(f)
        if key_version is not None and h["key_version"] != key_version:
            raise LicenceError("These AI5 models are newer than your licence key. Get your key again on the "
                               "member page (same name and email) and enter it here.")
        _sig, InvalidTag, _hashes, _pub, AESGCM, _hkdf = _crypto()
        aes = AESGCM(_file_key(content_key, h["salt"]))
        chunk, total = h["chunk"], h["plain_size"]
        n_chunks = max(1, -(-total // chunk))
        done = 0
        for i in range(n_chunks):
            want = min(chunk, total - done)
            block = f.read(want + TAG)
            try:
                if len(block) != want + TAG:
                    raise InvalidTag
                plain = aes.decrypt(_nonce(h["prefix"], i, i == n_chunks - 1), block, h["header"])
            except InvalidTag:
                raise LicenceError("This AI5 model file could not be unlocked: it is damaged or incomplete. "
                                   "Download the AI5 models again.") from None
            done += want
            yield plain
        if f.read(1):
            raise LicenceError("This AI5 model file has extra data after its end. Download the AI5 models again.")

    def decrypt_to_bytes(path_or_file, content_key: bytes, key_version: "int | None" = None) -> bytes:
        if hasattr(path_or_file, "read"):
            return b"".join(decrypt_chunks(path_or_file, content_key, key_version))
        with open(path_or_file, "rb") as f:
            return b"".join(decrypt_chunks(f, content_key, key_version))

    _SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.\-]{0,150}")

    _HEX64 = re.compile(r"[0-9a-f]{64}")

    def check_manifest(d) -> dict:
        """Return the manifest if it is one this SASpro can use; raise DownloadError otherwise. File names are
        checked so that nothing in a manifest can point outside the AI5 folder."""
        if not isinstance(d, dict) or d.get("product") != PRODUCT:
            raise DownloadError("The AI5 download list is damaged. Try again in a few minutes.")
        if d.get("manifest") != 1:
            raise DownloadError("These AI5 models need a newer version of this script. Update the script and try again.")
        files = d.get("files")
        ok = isinstance(files, list) and len(files) > 0
        seen = set()
        for e in files if ok else []:
            ok = (isinstance(e, dict)
                  and isinstance(e.get("name"), str) and bool(_SAFE_NAME.fullmatch(e["name"]))
                  and isinstance(e.get("file"), str) and bool(_SAFE_NAME.fullmatch(e["file"]))
                  and e["file"].endswith(".sasai5") and e["name"] not in seen
                  and isinstance(e.get("enc_size"), int) and e["enc_size"] > HEAD_FIXED.size
                  and isinstance(e.get("size"), int) and e["size"] >= 0
                  and isinstance(e.get("enc_sha256"), str) and bool(_HEX64.fullmatch(e["enc_sha256"]))
                  and ("set" not in e or (isinstance(e["set"], str) and bool(_SAFE_NAME.fullmatch(e["set"])))))
            if not ok:
                break
            seen.add(e["name"])
        if not ok:
            raise DownloadError("The AI5 download list is damaged. Try again in a few minutes.")
        return d

    def models_dir() -> Path:
        """Where the encrypted AI5 files live: a subfolder of the models folder, so it follows that folder
        when the user moves it (Settings, AI Models)."""
        models_root = _CC5.model_manager.models_root
        return Path(models_root()) / MODELS_SUBFOLDER

    def local_manifest_path() -> Path:
        return models_dir() / MANIFEST_NAME

    def read_local_manifest() -> "dict | None":
        try:
            with open(local_manifest_path(), "r", encoding="utf-8") as f:
                return check_manifest(json.load(f))
        except Exception:
            return None

    def wanted_sets() -> tuple:
        """The optional file sets this computer uses besides the PyTorch models. An entry of the download list may
        carry "set": such a file is downloaded, and counted as missing, only on a computer that wants its set.
        "onnx": the nets for ONNX Runtime, a computer whose torch has no GPU but whose ONNX Runtime has one
        (ai5_onnx.wanted; Siril: in place of SASpro's Windows-without-NVIDIA rule)."""
        try:
            ai5_onnx = _CC5.ai5_onnx
            return (ai5_onnx.ONNX_SET,) if ai5_onnx.wanted() else ()
        except Exception:
            return ()

    def missing_files(manifest: dict, sets=None) -> list[dict]:
        """The manifest entries whose file is not here at its full size. Entries of an optional set count only when
        the set is in `sets` (None = the sets this computer wants)."""
        out = []
        folder = models_dir()
        sets = wanted_sets() if sets is None else tuple(sets)
        for e in _cc5_wanted_files(manifest):   # this script's one change of logic: see _cc5_wanted_files
            if e.get("set") is not None and e["set"] not in sets:
                continue
            try:
                ok = (folder / e["file"]).stat().st_size == e["enc_size"]
            except OSError:
                ok = False
            if not ok:
                out.append(e)
        return out

    def installed_manifest() -> "dict | None":
        """The local manifest when every file it names is here, else None."""
        m = read_local_manifest()
        if m is None or missing_files(m):
            return None
        return m

    def models_ready() -> bool:
        return installed_manifest() is not None

    def has_model(name: str) -> bool:
        """Is the file of the download-list entry `name` on this computer at its full size? (Whatever its set.)"""
        m = read_local_manifest()
        e = next((x for x in m["files"] if x["name"] == name), None) if m else None
        if e is None:
            return False
        try:
            return (models_dir() / e["file"]).stat().st_size == e["enc_size"]
        except OSError:
            return False

    def status() -> dict:
        """One call for a dialog or a tool: is there a licence, and are the models here?"""
        lic = load_licence()
        m = read_local_manifest()
        missing = missing_files(m) if m else []
        return {
            "licensed": lic is not None,
            "name": lic["name"] if lic else None,
            "email": lic["email"] if lic else None,
            "id": lic["id"] if lic else None,
            "models_ready": m is not None and not missing,
            "release": m.get("release") if m else None,
            "models": [e["name"] for e in m["files"]] if m else [],
            "folder": str(models_dir()),
        }

    def _requests():
        try:
            import requests
        except Exception as e:
            raise DownloadError("The Python package 'requests' is missing, so the AI5 models cannot be downloaded. "
                                "Run the script again so that Siril can install it, then try again.", detail="requests: %r" % (e,)) from None
        return requests

    _AGENT = {"User-Agent": "CosmicClarity-Siril"}

    def _no_connection(errors: list[str]) -> DownloadError:
        return DownloadError(
            "The AI5 download server could not be reached. Check your internet connection, then try again. "
            "A firewall, VPN or ad blocker that filters web addresses can also cause this.",
            detail="\n".join(errors))

    def fetch_manifest(timeout: float = 30.0, bases=None) -> tuple[dict, int]:
        """Read the current download list. Returns (manifest, index of the address that answered)."""
        requests = _requests()
        bases = DOWNLOAD_BASES if bases is None else bases
        errors = []
        for i, base in enumerate(bases):
            url = base + MANIFEST_NAME
            try:
                r = requests.get(url, timeout=timeout, headers=_AGENT)
                r.raise_for_status()
                return check_manifest(r.json()), i
            except DownloadError:
                raise
            except Exception as e:                     # connection, DNS, timeout, HTTP status, not JSON
                errors.append("%s -> %r" % (url, e))
        raise _no_connection(errors)

    def _fetch_to_part(requests, url: str, part: Path, size: int, progress, should_cancel, done_before: int,
                       total: int, label: str) -> None:
        """Download url into `part`, carrying on from whatever `part` already holds."""
        have = 0
        try:
            have = part.stat().st_size
        except OSError:
            pass
        if have > size:
            part.unlink()
            have = 0
        if have == size:
            return
        headers = dict(_AGENT)
        if have:
            headers["Range"] = "bytes=%d-" % have
        with requests.get(url, stream=True, timeout=(20, 60), headers=headers) as r:
            if r.status_code == 416:                                   # our part is not a prefix the server accepts
                part.unlink()
                raise requests.exceptions.ConnectionError("range refused; starting over")
            r.raise_for_status()
            if have and r.status_code != 206:                          # the server sent the whole file again
                have = 0
            with open(part, "ab" if have else "wb") as f:
                # small pieces: when a connection drops, only the piece in flight is lost
                for block in r.iter_content(chunk_size=1 << 16):
                    if should_cancel and should_cancel():
                        raise DownloadCancelled("Download stopped. What arrived so far is kept.")
                    if not block:
                        continue
                    f.write(block)
                    have += len(block)
                    if progress:
                        progress(done_before + have, total, label)
        if have < size:
            raise requests.exceptions.ConnectionError("the connection closed early (%d of %d bytes)" % (have, size))

    def sync_models(progress: ProgressCB = None, should_cancel=None, bases=None, sets=None) -> dict:
        """Bring the AI5 folder up to the current release: download what is missing, check every download
        against the list, then drop files of older releases. Needs no licence: the files are useless
        without one. Returns {"release", "downloaded" (files), "bytes", "models"}.
        sets: the optional sets to fetch too (None = the ones this computer wants, see wanted_sets).
        Raises DownloadError, or DownloadCancelled when should_cancel() turned true."""
        requests = _requests()
        bases = DOWNLOAD_BASES if bases is None else bases
        if progress:
            progress(0, 0, "Checking for the AI5 models…")
        manifest, first = fetch_manifest(bases=bases)
        folder = models_dir()
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            raise DownloadError("The models folder %s can't be written to. Check that its drive is attached."
                                % folder, detail=repr(e)) from None
        need = missing_files(manifest, sets)
        total = sum(e["enc_size"] for e in need)
        if need:
            part_bytes = 0
            for e in need:
                try:
                    part_bytes += min((folder / (e["file"] + ".part")).stat().st_size, e["enc_size"])
                except OSError:
                    pass
            free_bytes = _CC5.data_locations.free_bytes
            free = free_bytes(folder)
            if free is not None and free < (total - part_bytes) + (64 << 20):
                raise DownloadError("The AI5 models need %d MB of free space in %s, and there are %d MB."
                                    % ((total - part_bytes + (64 << 20)) >> 20, folder, free >> 20))
        done = 0
        for n, e in enumerate(need, 1):
            dst = folder / e["file"]
            part = folder / (e["file"] + ".part")
            label = "Downloading %s (%d of %d)" % (e["name"], n, len(need))
            errors = []
            ok = False
            for k in range(len(bases)):
                base = bases[(first + k) % len(bases)]
                for _attempt in range(3):                              # each try carries on from the .part file
                    try:
                        _fetch_to_part(requests, base + e["file"], part, e["enc_size"], progress, should_cancel,
                                       done, total, label)
                        ok = True
                        break
                    except Ai5Error:
                        raise
                    except Exception as err:
                        errors.append("%s -> %r" % (base + e["file"], err))
                if ok:
                    first = (first + k) % len(bases)
                    break
            if not ok:
                raise _no_connection(errors)
            if progress:
                progress(done + e["enc_size"], total, "Checking %s" % e["name"])
            if part.stat().st_size != e["enc_size"] or sha256_file(part, should_cancel) != e["enc_sha256"]:
                try:
                    part.unlink()
                except OSError:
                    pass
                raise DownloadError("%s arrived damaged. Try the download again." % e["name"])
            os.replace(part, dst)
            done += e["enc_size"]
        _write_atomic(local_manifest_path(), json.dumps(manifest, indent=1).encode("utf-8"))
        keep = {e["file"] for e in manifest["files"]}
        try:
            for p in folder.iterdir():                                 # files of older releases, stale parts
                stem = p.name[:-5] if p.name.endswith(".part") else p.name
                if p.is_file() and stem.endswith(".sasai5") and stem not in keep:
                    try:
                        p.unlink()
                    except OSError:
                        pass
        except OSError:
            pass
        if progress:
            progress(total, total, "The AI5 models are ready.")
        return {"release": manifest.get("release"), "downloaded": len(need), "bytes": total,
                "models": [e["name"] for e in manifest["files"]]}

    def open_model(name: str) -> io.BytesIO:
        """The unlocked model `name` (as the manifest names it, e.g. "deep_sharpen_AI5.pth") as an in-memory
        file for torch.load. Raises LicenceError when there is no licence or the models are not here."""
        lic = load_licence()
        if lic is None:
            raise LicenceError("Cosmic Clarity AI5 needs a licence key. Enter your key to unlock it.")
        m = read_local_manifest()
        entry = next((e for e in m["files"] if e["name"] == name), None) if m else None
        if entry is None:
            raise LicenceError("The AI5 model %s is not on this computer yet. Download the AI5 models." % name)
        path = models_dir() / entry["file"]
        try:
            data = decrypt_to_bytes(path, lic["content_key"], lic["key_version"])
        except OSError as e:
            raise LicenceError("The AI5 model %s is not on this computer yet. Download the AI5 models." % name,
                               detail=repr(e)) from None
        if len(data) != entry["size"]:
            raise LicenceError("This AI5 model file could not be unlocked: it is damaged or incomplete. "
                               "Download the AI5 models again.")
        return io.BytesIO(data)

    def load_checkpoint(name: str, torch, map_location="cpu"):
        """torch.load of an unlocked AI5 model. weights_only=True: a model file can never run code."""
        return torch.load(open_model(name), map_location=map_location, weights_only=True)

    return _cc5_namespace(locals())


def _cc5_build_remove_stars():
    """From SASpro: src/setiastro/saspro/remove_stars.py (2 definitions, copied unchanged)."""
    import numpy as np

    def _pad_reflect(img: np.ndarray, pad: int) -> np.ndarray:
        """
        Reflect-pad HxW or HxWxC image by `pad` pixels on all sides.
        """
        pad = int(max(0, pad))
        if pad <= 0:
            return img
        if img.ndim == 2:
            return np.pad(img, ((pad, pad), (pad, pad)), mode="reflect")
        if img.ndim == 3:
            return np.pad(img, ((pad, pad), (pad, pad), (0, 0)), mode="reflect")
        return img

    def _crop_unpad(img: np.ndarray, pad: int, h: int, w: int) -> np.ndarray:
        """
        Crop back to original (h,w) after padding by `pad`.
        """
        pad = int(max(0, pad))
        if pad <= 0:
            return img
        if img.ndim == 2:
            return img[pad:pad + h, pad:pad + w]
        if img.ndim == 3:
            return img[pad:pad + h, pad:pad + w, :]
        return img

    return _cc5_namespace(locals())


def _cc5_build_backend_guard():
    """From SASpro: src/setiastro/saspro/cosmicclarity_engines/_backend_guard.py (27 definitions, copied unchanged)."""
    import functools
    import os
    import threading

    _DML_DISABLED = False

    _DML_DISABLED_REASON = ""

    class DeviceLostError(RuntimeError):
        """The GPU device was removed or hung. Nothing on it is recoverable."""

    class EngineCancelled(RuntimeError):
        """User cancelled via a progress callback. Must never be swallowed."""

    class NonFiniteOutputError(RuntimeError):
        """The net returned NaN/inf for a finite input, in fp32 too. The backend
        computes wrong answers; the engines fall back to CPU on it."""

    _AMP_UNRELIABLE = False

    def forward_finite(torch, model, x, amp_ctx, *, label: str):
        """
        model(x) under amp_ctx (the engine's autocast context, or a null one), as
        float32. A NaN batch must never be stitched into a result -- it shows as a
        black image. Under ROCm an RX 9070 XT returned all-NaN fp16 output while
        fp32 was right (see MIOPEN_DEBUG_CONV_WINOGRAD in runtime_torch). So on
        NaN/inf: re-run in fp32, and if that is bad too, raise NonFiniteOutputError.
        NaN already in the input is passed through as before: not the backend's fault.
        """
        nonlocal _AMP_UNRELIABLE
        if not _AMP_UNRELIABLE:
            with torch.no_grad(), amp_ctx:
                y = model(x).float()
            if bool(torch.isfinite(y).all()) or not bool(torch.isfinite(x).all()):
                return y
        with torch.no_grad():
            y = model(x).float()
        if bool(torch.isfinite(y).all()):
            if not _AMP_UNRELIABLE:
                _AMP_UNRELIABLE = True
                print(f"[{label}] fp16 output had NaN/inf on {x.device}; "
                      f"running in fp32 for the rest of this session.", flush=True)
            return y
        if not bool(torch.isfinite(x).all()):
            return y
        raise NonFiniteOutputError(
            f"{label}: the model returned NaN/inf on {x.device} in fp16 and in fp32")

    def native_error_text(err: BaseException) -> "str | None":
        """The real message behind a native error that arrived as a bare
        UnicodeDecodeError, else None.

        ONNX Runtime and torch hand a C++ error's what() to Python, which decodes
        it as UTF-8. On a non-English Windows the driver's part of that text is in
        the ANSI code page: Spanish "La GPU no responderá a más comandos" (887A0006)
        fails on the 'á' (0xe1), and the user sees only "'utf-8' codec can't decode
        byte 0xe1 ...". The original bytes are still on the error; decode them as
        the code page they were written in."""
        if not isinstance(err, UnicodeDecodeError):
            return None
        raw = getattr(err, "object", None)
        enc = str(getattr(err, "encoding", "")).lower().replace("-", "").replace("_", "")
        if not isinstance(raw, (bytes, bytearray)) or enc != "utf8" or len(raw) > 16384:
            return None                   # not a message (a large file read, another codec)
        for codec in (("mbcs",) if os.name == "nt" else ()) + ("utf-8",):
            try:
                return bytes(raw).decode(codec, errors="replace").strip() or None
            except LookupError:
                continue
        return None

    def safe_exception_str(err: BaseException) -> str:
        """str() an exception without dying on non-UTF-8 driver text.
        Japanese and Dutch Windows both emit these."""
        native = native_error_text(err)
        if native:
            return f"{type(err).__name__}: {native}"
        try:
            return f"{type(err).__name__}: {err}"
        except Exception:
            pass
        try:
            return f"{type(err).__name__}: {str(err).encode('utf-8', errors='replace').decode('utf-8')}"
        except Exception:
            return type(err).__name__

    _HARD_DEVICE_LOST = (
        "887a0005",   # DXGI_ERROR_DEVICE_REMOVED
        "887a0006",   # DXGI_ERROR_DEVICE_HUNG
        "887a0007",   # DXGI_ERROR_DEVICE_RESET
        "887a0020",   # DXGI_ERROR_DRIVER_INTERNAL_ERROR
        "getdeviceremovedreason",
        "will not respond to more commands",   # the AMD TDR text
        "re-create the device",
        "device removed",
        "device lost",
        "device hung",
        "device reset",
        "gpu-apparaat",     # nl-NL
        "onderbroken",      # nl-NL
    )

    def is_device_lost_error(err: BaseException) -> bool:
        """Hard device loss only. Triggers session-wide DirectML poisoning."""
        if isinstance(err, DeviceLostError):
            return True
        if isinstance(err, EngineCancelled):
            return False
        s = safe_exception_str(err).lower()
        return any(n in s for n in _HARD_DEVICE_LOST)

    def is_recoverable_batch_error(err: BaseException) -> bool:
        """True only if shrinking the batch could plausibly help."""
        if isinstance(err, (DeviceLostError, EngineCancelled, NonFiniteOutputError)):
            return False
        if is_device_lost_error(err):
            return False          # a smaller batch cannot resurrect a removed device
        msg = safe_exception_str(err).lower()
        needles = (
            "out of memory", "cuda", "cudnn", "cublas",
            "directml", "dml", "mps",
            "allocation", "alloc", "resource",
            "execution provider",
            "insufficient memory", "bad allocation", "memory",
            "unknown error",      # torch-directml's catch-all when it runs dry
        )
        return any(n in msg for n in needles)

    def device_type(device) -> str:
        """Normalize a device to a short tag. torch-directml reports
        'privateuseone'; the ONNX bundles carry the string 'DirectML'."""
        t = getattr(device, "type", None) or str(device)
        t = str(t).strip().lower()
        if t == "privateuseone" or t.startswith("directml"):
            return "dml"
        return t

    def dml_disabled() -> bool:
        return bool(_DML_DISABLED)

    def disable_dml(reason: str = "", status_cb=print) -> None:
        nonlocal _DML_DISABLED, _DML_DISABLED_REASON
        if _DML_DISABLED:
            return
        _DML_DISABLED = True
        _DML_DISABLED_REASON = str(reason)
        try:
            status_cb(f"[CC] DirectML disabled for this session. {reason}")
        except Exception:
            pass

    def tick(progress_cb, done: int, total: int, stage: "str | None" = None) -> None:
        """Report progress and honour cancellation.

        The old inline pattern raised RuntimeError("Cancelled.") inside a
        `try: ... except Exception: pass`, or inside a batch-retry `except`, so a
        cancel was either discarded or laundered through the batch machinery.
        Here only genuine callback errors are ignored."""
        if progress_cb is None:
            return
        try:
            if stage is None:
                cont = progress_cb(int(done), int(total))
            else:
                try:
                    cont = progress_cb(int(done), int(total), str(stage))
                except TypeError:
                    cont = progress_cb(int(done), int(total))
        except EngineCancelled:
            raise
        except Exception:
            return
        if cont is False:
            raise EngineCancelled("Cancelled.")

    def iter_batch_sizes(initial: int):
        bs = max(1, int(initial))
        yielded = set()
        while bs >= 1:
            if bs not in yielded:
                yielded.add(bs)
                yield bs
            if bs == 1:
                break
            bs = max(1, bs // 2)

    def cap_chunk_size_for_device(device, chunk_size: int, *, max_dml: int = 256) -> int:
        """DirectML runs against the Windows TDR watchdog: one dispatch past
        TdrDelay and the D3D12 device is lost permanently. This is a LATENCY
        budget, not a VRAM budget — a 16GB card does not help."""
        if device_type(device) != "dml":
            return int(chunk_size)
        return int(min(int(chunk_size), int(max_dml)))

    _AI5_MPS = {"off": False, "why": "", "said": False, "checked": set()}

    _AI5_MPS_RUN = threading.local()        # .depth: inside a fenced run; .used: that run was given the MPS device

    class MpsMismatch(RuntimeError):
        """Apple's GPU and the CPU gave different results for the same tile."""

    def ai5_mps_off() -> bool:
        return bool(_AI5_MPS["off"]) or os.environ.get("SASPRO_AI5_NO_MPS", "").strip() not in ("", "0")

    def ai5_device(torch, use_gpu, onnx_twins=True):
        """The device of a Cosmic Clarity 5 run: CUDA; else Apple's GPU on an Apple Silicon Mac; else the CPU.
        Siril: the device is sirilpy's choice (_cc5_torch_device: CUDA / ROCm, MPS, XPU, or the CPU for the ONNX
        Runtime twins); SASpro's MPS rules are applied to it. onnx_twins as for _cc5_torch_device."""
        dev = _cc5_torch_device(use_gpu, onnx_twins)
        if dev.type != "mps":
            return dev
        if not ai5_mps_off():
            try:
                mps_is_usable = _CC5.runtime_torch.mps_is_usable
                if mps_is_usable(torch):
                    _AI5_MPS_RUN.used = True
                    if not _AI5_MPS["said"]:
                        _AI5_MPS["said"] = True
                        print("Cosmic Clarity 5: using Apple's GPU (MPS).")
                    return dev
            except Exception:
                pass
        return torch.device("cpu")

    def mps_empty_cache(torch, dev) -> None:
        if device_type(dev) == "mps":
            try:
                torch.mps.empty_cache()
            except Exception:
                pass

    def mps_verify(torch, net, inputs, key, *, tol_max: float = 0.02, tol_mean: float = 0.002) -> None:
        """Once per model and session: the same small input through net on its device (MPS) and on the CPU. Raises
        MpsMismatch when the results differ by more than rounding (values are 0 - 1 images; float32 on both)."""
        if key in _AI5_MPS["checked"]:
            return
        try:
            dev = next(net.parameters()).device
        except Exception:
            return
        if dev.type == "cpu":
            return
        with torch.no_grad():
            a = net(*inputs)
            try:
                net.to("cpu")
                b = net(*[t.to("cpu") for t in inputs])
            finally:
                net.to(dev)
        a = a if isinstance(a, (tuple, list)) else (a,)
        b = b if isinstance(b, (tuple, list)) else (b,)
        worst = mean = 0.0
        for u, v in zip(a, b):
            d = (u.detach().float().to("cpu") - v.detach().float()).abs()
            if not bool(torch.isfinite(d).all()):
                raise MpsMismatch("it returned values that are not finite")
            worst, mean = max(worst, float(d.max())), max(mean, float(d.mean()))
        if worst > tol_max or mean > tol_mean:
            raise MpsMismatch(f"its result differs from the CPU's on the same tile (largest difference {worst:.4f}, "
                              f"mean {mean:.5f})")
        _AI5_MPS["checked"].add(key)

    def _not_the_device(e) -> bool:
        """Errors a different device would not cure: a licence or model-file problem, a missing file."""
        names = {c.__name__ for c in type(e).__mro__}
        return bool(names & {"Ai5Error", "LicenceError", "OSError", "KeyboardInterrupt"})

    def mps_fallback(fn):
        """For a Cosmic Clarity 5 run function: a run that fails on Apple's GPU is started again on the CPU. If that
        run goes through, MPS stays off for the session and the reason is printed; if it fails too, the error was not
        the GPU's and MPS is left as it was. A cancelled run is never repeated. Run functions call each other (Dark
        Star -> run_model): only the outermost one starts again, so a run never mixes the two devices."""
        @functools.wraps(fn)
        def run(*args, **kwargs):
            if getattr(_AI5_MPS_RUN, "depth", 0):
                return fn(*args, **kwargs)
            _AI5_MPS_RUN.depth, _AI5_MPS_RUN.used = 1, False
            try:
                try:
                    return fn(*args, **kwargs)
                except EngineCancelled:
                    raise
                except Exception as e:
                    if not _AI5_MPS_RUN.used or _AI5_MPS["off"] or _not_the_device(e):
                        raise
                    why = safe_exception_str(e)[:300]                 # already starts with the error's type
                    print(f"Cosmic Clarity 5: the run failed on Apple's GPU (MPS): {why}. Starting it again on the CPU.")
                    _AI5_MPS["off"] = True
                    try:
                        out = fn(*args, **kwargs)
                    except BaseException:
                        _AI5_MPS["off"] = False             # the CPU failed as well, or the run was cancelled
                        raise
                    _AI5_MPS["why"] = why
                    print("Cosmic Clarity 5: Apple's GPU (MPS) stays off until this script is started again; AI5 runs on the CPU.")
                    return out
            finally:
                _AI5_MPS_RUN.depth = 0
        return run

    return _cc5_namespace(locals())


def _cc5_build_fastops():
    """From SASpro: src/setiastro/saspro/cosmicclarity_engines/_fastops.py (6 definitions, copied unchanged)."""
    from concurrent.futures import ThreadPoolExecutor
    import numpy as np

    _POOL: ThreadPoolExecutor | None = None

    def _pool() -> ThreadPoolExecutor:
        nonlocal _POOL
        if _POOL is None:
            _POOL = ThreadPoolExecutor(max_workers=3, thread_name_prefix="cc-median")
        return _POOL

    def _median_of_channel(a: np.ndarray, c: int):
        return np.median(np.ascontiguousarray(a[..., c]))

    def channel_medians(img) -> np.ndarray:
        """
        np.median(img, axis=(0, 1)) for an H x W x C image, same values, ~4x faster.

        For the two-axis form numpy first copies the whole frame into channel-major
        order (on a 12 MP RGB frame that copy is most of the 0.9 s), then selects.
        Here each channel is copied on its own and the three selections run at
        once: np.partition releases the GIL. Same selection, same float32 mean of
        the two middle values, so the results are identical, NaN included.
        """
        a = np.asarray(img)
        if a.ndim != 3 or a.shape[2] < 2:
            return np.median(a, axis=(0, 1))
        meds = list(_pool().map(lambda c: _median_of_channel(a, c), range(a.shape[2])))
        return np.array(meds)

    def fill_batch(arr: np.ndarray, batch_size: int, total: int) -> np.ndarray:
        """
        Pad a short last batch up to batch_size with copies of its last tile, when
        the run has more than one batch. Callers drop the extra outputs.

        Under fp16 autocast cuDNN compiles kernels for every new input shape it
        meets: ~3.5 s apiece on an RTX 3070 Ti, paid again in every session. The
        short last batch was always a new shape. A tile's fp16 output does shift
        with the batch it rides in (up to ~5e-4 on a 0..1 scale, measured), which
        every batch already does today.
        """
        n = int(arr.shape[0])
        if n == 0 or n >= batch_size or total <= batch_size:
            return arr
        return np.concatenate([arr, np.repeat(arr[-1:], batch_size - n, axis=0)], axis=0)

    def pad_constant(image: np.ndarray, border_size: int, values) -> np.ndarray:
        """
        np.pad(..., mode="constant") of each channel with its own value, then
        np.stack -- as one allocation and one copy instead of a padded copy per
        channel plus a stacked copy of those. values: one per channel (a scalar
        for a 2-D image). Output dtype is image.dtype, as np.pad's is.
        """
        image = np.asarray(image)
        b = int(border_size)
        H, W = image.shape[:2]
        out = np.empty((H + 2 * b, W + 2 * b) + image.shape[2:], dtype=image.dtype)
        if image.ndim == 2:
            out[...] = values
        else:
            for c, v in enumerate(values):
                out[..., c] = v
        out[b:b + H, b:b + W, ...] = image
        return out

    return _cc5_namespace(locals())


def _cc5_build_stretch_guard():
    """From SASpro: src/setiastro/saspro/cosmicclarity_engines/_stretch_guard.py (10 definitions, copied unchanged)."""
    import numpy as np

    MAX_FRAC = 0.01

    CEIL = 0.90

    _SAMPLES = 4_000_000

    def sample(x) -> np.ndarray:
        """x, or an every-n-th-pixel grid of it with about _SAMPLES values. No
        averaging, so the bright tail keeps its values."""
        a = np.asarray(x)
        if a.size <= _SAMPLES or a.ndim < 2:
            return a
        step = int(np.ceil(np.sqrt(a.size / _SAMPLES)))
        return a[::step, ::step]

    def stretch_median(x, med: float, target: float, *,
                       max_frac: float = MAX_FRAC, ceil: float = CEIL) -> float:
        """
        The median to stretch x by. x is already min-subtracted, and the stretch is
        the one these engines use, which maps that median to `target`.

        Returns med itself, or a higher value when stretching med to `target` would
        leave more than max_frac of x above `ceil`. The result is never above
        target: the guard only weakens a brightening stretch, at most to no stretch,
        and leaves a darkening one (med >= target) alone.
        """
        t = float(target)
        med = float(med)
        if med >= t:
            return med
        p = float(np.percentile(sample(x), 100.0 * (1.0 - float(max_frac))))
        if not np.isfinite(p) or p <= 0.0:
            return med
        c = float(ceil)
        # The stretch that maps m to t sends p to c when m = t p (c-1) / (c (t+p-1) - t p).
        den = c * (t + p - 1.0) - t * p
        if den >= 0.0:
            return t
        m_cap = t * p * (c - 1.0) / den
        return float(min(max(med, m_cap), t))

    NODATA_K = 0.5

    _NODATA_FLOOR_PCT = 0.1

    _NODATA_SAMPLES = 2_000_000

    def nodata_mask(x):
        """
        The no-data pixels of x (HxW, HxWx1 or HxWxC float) as an HxW bool mask,
        or None when the frame has none by the rule above (no 0.0 pixel, all 0.0,
        or 0.0 is an ordinary value in it).
        """
        a = np.asarray(x)
        if a.dtype.kind != "f" or a.ndim not in (2, 3) or a.size == 0:
            return None
        nd = (a == 0.0) if a.ndim == 2 else (a == 0.0).all(axis=-1)
        n = int(np.count_nonzero(nd))
        if n == 0 or n == nd.size:
            return None
        step = max(1, int(np.ceil(np.sqrt(nd.size / float(_NODATA_SAMPLES)))))
        if step > 1 and (nd.size - n) // (step * step) < 1000:
            step = 1                                  # few real pixels: use them all
        real = ~nd[::step, ::step]
        if not real.any():
            real, step = ~nd, 1
        for c in range(1 if a.ndim == 2 else a.shape[2]):
            ch = a[::step, ::step] if a.ndim == 2 else a[::step, ::step, c]
            v = ch[real]
            v = v[np.isfinite(v)]
            if v.size == 0:
                continue
            floor, med = (float(q) for q in np.percentile(v, [_NODATA_FLOOR_PCT, 50.0]))
            if floor > NODATA_K * (med - floor):
                return nd
        return None

    def fill_nodata(x):
        """
        -> (x with its no-data pixels at each channel's median of the real pixels,
        their HxW mask), or (x itself, None) when nodata_mask finds none. The
        filled copy is float32; x is not changed.
        """
        nd = nodata_mask(x)
        if nd is None:
            return x, None
        y = np.array(x, dtype=np.float32)
        if y.ndim == 2:
            y[nd] = float(np.median(y[~nd]))
        else:
            for c in range(y.shape[-1]):
                ch = y[..., c]
                ch[nd] = float(np.median(ch[~nd]))
        return y, nd

    return _cc5_namespace(locals())


def _cc5_build_tlc():
    """From SASpro: src/setiastro/saspro/cosmicclarity_engines/_tlc.py (6 definitions, copied unchanged)."""
    import types

    _GRID_DIV = 32           # coarse grid = window / _GRID_DIV

    def _coarse_local_mean(x, k: int):
        """k x k box mean of x (B, C, H, W) on a grid pooled by p = k / _GRID_DIV,
        in float32. The valid region is centred and replicate-padded to the pooled
        size, as the exact full-resolution version would be. Returns (B, C, H/p, W/p),
        or (B, C, 1, 1) when the window covers everything."""
        import torch.nn.functional as F
        h, w = int(x.shape[2]), int(x.shape[3])
        p = max(1, int(k) // _GRID_DIV)
        c = F.avg_pool2d(x, p, stride=p, ceil_mode=bool(h % p or w % p)).float()
        hc, wc = int(c.shape[2]), int(c.shape[3])
        kh = max(1, min(hc, round(min(h, k) / p)))
        kw = max(1, min(wc, round(min(w, k) / p)))
        m = c.mean(dim=(2, 3), keepdim=True)
        if kh >= hc and kw >= wc:
            return m
        s = F.pad((c - m).cumsum(2).cumsum(3), (1, 0, 1, 0))     # mean-subtracted: fp32 stays exact
        o = (s[:, :, kh:, kw:] - s[:, :, :-kh, kw:] - s[:, :, kh:, :-kw] + s[:, :, :-kh, :-kw]) / float(kh * kw)
        o = o + m
        oh, ow = int(o.shape[2]), int(o.shape[3])
        pt, pl = (hc - oh) // 2, (wc - ow) // 2
        return F.pad(o, (pl, wc - ow - pl, pt, hc - oh - pt), mode="replicate")

    def _sca_forward(self, y):
        """Replacement forward for a block's sca = Sequential(GlobalAvgPool2d, Conv2d)."""
        k = int(getattr(self, "_tlc_window", 0) or 0)
        h, w = int(y.shape[2]), int(y.shape[3])
        if k <= 0 or (k >= h and k >= w):
            return self[1](self[0](y))                            # the shipped global mean
        import torch.nn.functional as F
        o = self[1](_coarse_local_mean(y, k).to(y.dtype))
        if o.shape[2] == 1 and o.shape[3] == 1:
            return o
        return F.interpolate(o, size=(h, w), mode="bilinear", align_corners=False).to(y.dtype)

    def _is_sca(mod) -> bool:
        try:
            return len(mod) == 2 and type(mod[0]).__name__ == "GlobalAvgPool2d"
        except Exception:
            return False

    def _device_type(net) -> str:
        try:
            return str(next(net.parameters()).device.type)
        except Exception:
            return ""

    def set_tlc(net, window: int) -> int:
        """Set the TLC window (full-resolution px) on a NAFNet with encoders /
        middle / decoders. 0 restores the global mean. Blocks are patched only when a
        window is first set, so a model never given one runs the shipped code.
        DirectML is skipped (its tiles are capped at 256, where TLC changes nothing).
        Returns the number of SCA blocks set."""
        if net is None or not all(hasattr(net, a) for a in ("encoders", "middle", "decoders")):
            return 0
        window = int(window or 0)
        if window > 0 and _device_type(net) not in ("cuda", "mps", "cpu", "xpu"):     # Siril: + xpu
            window = 0
        n = len(net.encoders)
        levels = ([(enc, 2 ** i) for i, enc in enumerate(net.encoders)] + [(net.middle, 2 ** n)]
                  + [(dec, 2 ** (n - 1 - i)) for i, dec in enumerate(net.decoders)])
        count = 0
        for mod, f in levels:
            for m in mod.modules():
                sca = getattr(m, "sca", None)
                if sca is None or not _is_sca(sca):
                    continue
                patched = "forward" in sca.__dict__
                if window <= 0 and not patched:
                    continue
                sca._tlc_window = max(1, int(round(window / f))) if window > 0 else 0
                if not patched:
                    sca.forward = types.MethodType(_sca_forward, sca)
                count += 1
        return count if window > 0 else 0

    return _cc5_namespace(locals())


def _cc5_build_ai5_dust():
    """From SASpro: src/setiastro/saspro/cosmicclarity_engines/ai5_dust.py (33 definitions, copied unchanged)."""
    import contextlib
    import os
    import time
    import cv2
    import numpy as np
    EngineCancelled = _CC5._backend_guard.EngineCancelled
    ai5_device = _CC5._backend_guard.ai5_device
    mps_empty_cache = _CC5._backend_guard.mps_empty_cache
    mps_fallback = _CC5._backend_guard.mps_fallback
    mps_verify = _CC5._backend_guard.mps_verify
    np_to_torch = _CC5.runtime_torch.np_to_torch
    torch_to_np = _CC5.runtime_torch.torch_to_np

    DUST_MODEL = "dust_AI5.pth"                          # the released model (ai5_license)

    DUST_WIDTH = 1152                                    # working width its checks ran at (trained on 640 - 1536 px frames)

    CFG = dict(width=16, enc=(1, 1, 2, 2, 4), mid=4, dec=(1, 1, 1, 1, 1))

    def _dustnet_class(torch):
        """DustNet: a small U-Net, NAF blocks with no channel attention (its global pooling would make the output depend
        on the frame size) and no control inputs. Six levels: at the 1/32 bottleneck a 3 x 3 kernel spans ~100 px, so a
        shadow a third of the frame wide is seen whole.
        In:  [B, 1, H, W]  asinh((L - median) / (3 sigma)) / 6
        Out: [B, 1, H, W]  asinh(D / (2 sigma)) / 4, D = the light the dust took (>= 0 for a dark mote)."""
        nn = torch.nn
        F = torch.nn.functional

        class LayerNorm2d(nn.Module):
            def __init__(self, c, eps=1e-6):
                super().__init__()
                self.weight = nn.Parameter(torch.ones(c))
                self.bias = nn.Parameter(torch.zeros(c))
                self.eps = eps

            def forward(self, x):
                return F.layer_norm(x.permute(0, 2, 3, 1), (x.shape[1],), self.weight, self.bias, self.eps).permute(0, 3, 1, 2)

        class Block(nn.Module):
            def __init__(self, c):
                super().__init__()
                self.norm1 = LayerNorm2d(c)
                self.conv1 = nn.Conv2d(c, c * 2, 1)
                self.dw = nn.Conv2d(c * 2, c * 2, 3, padding=1, groups=c * 2)
                self.conv2 = nn.Conv2d(c, c, 1)
                self.norm2 = LayerNorm2d(c)
                self.ffn1 = nn.Conv2d(c, c * 2, 1)
                self.ffn2 = nn.Conv2d(c, c, 1)
                self.beta = nn.Parameter(torch.full((1, c, 1, 1), 0.1))
                self.gamma = nn.Parameter(torch.full((1, c, 1, 1), 0.1))

            def forward(self, x):
                a, b = self.dw(self.conv1(self.norm1(x))).chunk(2, 1)
                x = x + self.conv2(a * b) * self.beta
                a, b = self.ffn1(self.norm2(x)).chunk(2, 1)
                return x + self.ffn2(a * b) * self.gamma

        class DustNet(nn.Module):
            def __init__(self, width=16, enc=(1, 1, 2, 2, 4), mid=4, dec=(1, 1, 1, 1, 1)):
                super().__init__()
                self.intro = nn.Conv2d(1, width, 3, padding=1)
                self.encs, self.downs, self.ups, self.decs = nn.ModuleList(), nn.ModuleList(), nn.ModuleList(), nn.ModuleList()
                c = width
                for n in enc:
                    self.encs.append(nn.Sequential(*[Block(c) for _ in range(n)]))
                    self.downs.append(nn.Conv2d(c, c * 2, 2, stride=2))
                    c *= 2
                self.mid = nn.Sequential(*[Block(c) for _ in range(mid)])
                for n in dec:
                    self.ups.append(nn.Sequential(nn.Conv2d(c, c * 2, 1), nn.PixelShuffle(2)))
                    c //= 2
                    self.decs.append(nn.Sequential(*[Block(c) for _ in range(n)]))
                self.ending = nn.Conv2d(width, 1, 3, padding=1)
                self.factor = 2 ** len(enc)

            def forward(self, x):
                H, W = x.shape[-2:]
                ph, pw = (-H) % self.factor, (-W) % self.factor
                if ph or pw:
                    x = F.pad(x, (0, pw, 0, ph), mode="reflect")
                y = self.intro(x)
                skips = []
                for e, d in zip(self.encs, self.downs):
                    y = e(y)
                    skips.append(y)
                    y = d(y)
                y = self.mid(y)
                for u, d in zip(self.ups, self.decs):
                    y = d(u(y) + skips.pop())
                return self.ending(y)[..., :H, :W]

        return DustNet

    def load_net(model, ema, torch, dev):
        """model: "ai5:<released model name>" (unlocked in memory through ai5_license) or the path of a training
        checkpoint. -> (net on dev in eval mode, description)."""
        if str(model).startswith("ai5:"):
            ai5_license = _CC5.ai5_license
            ck = ai5_license.load_checkpoint(str(model)[4:], torch)
            tag = (ck.get("ai5") or {}) if isinstance(ck, dict) else {}
            desc = f"AI5 {tag.get('kind', 'dust')} {tag.get('release', '')} ({tag.get('run', '?')})".replace("  ", " ")
        else:
            ck = torch.load(model, map_location="cpu", weights_only=False)     # a training file of one's own
            desc = f"{os.path.basename(os.path.dirname(model))}/{os.path.basename(model)}, {'EMA' if (ema and 'ema' in ck) else 'raw'}"
        cfg = dict(CFG)
        if isinstance(ck.get("cfg"), dict):
            cfg.update({k: (tuple(v) if isinstance(v, (list, tuple)) else v) for k, v in ck["cfg"].items() if k in CFG})
        net = _dustnet_class(torch)(**cfg)
        net.load_state_dict(ck["ema"] if (ema and "ema" in ck) else ck["net"])
        return net.to(dev).eval(), desc

    def smooth_bg(L):
        """The frame's smooth star-free brightness: median 5, then a blur at 1/4 scale."""
        m = cv2.medianBlur(L, 5)
        h, w = L.shape
        s = cv2.resize(m, (max(8, w // 4), max(8, h // 4)), interpolation=cv2.INTER_AREA)
        s = cv2.GaussianBlur(s, (0, 0), 1.5)
        return np.maximum(cv2.resize(s, (w, h), interpolation=cv2.INTER_CUBIC), 0.0)

    def frame_stats(L):
        """(median, sigma) of a frame over its real pixels: 0.0 is no-data (registration borders), and a frame that is
        half border would otherwise give a median of 0 and a noise of ~0 (f0017: sigma 1e-7, everything white)."""
        ok = L != 0
        if int(ok.sum()) < 1000:
            return float(np.median(L)), 1e-9
        r = (L - cv2.medianBlur(L, 5))[ok]
        return float(np.median(L[ok])), max(1.4826 * float(np.median(np.abs(r - np.median(r)))), 1e-9)

    def encode_in(L, med, sig):
        return (np.arcsinh((L - med) / (3.0 * sig)) / 6.0).astype(np.float32)

    def decode_map(o, sig):
        return 2.0 * sig * np.sinh(4.0 * o)

    FLIPS = ((), (3,), (2,), (2, 3))

    SHIFTS = ((0, 0), (5, 11), (11, 3), (13, 9))    # a different start for each flip: the net's own grid averages out

    AGREE_SETS = {"strict": (0.5, 0.75, 1.0), "sensitive": (2.0 / 3.0, 0.75, 1.0)}

    AGREE_WIDTHS = AGREE_SETS["sensitive"]          # x the working width, for predict(agree=True); the last one = 1

    AGREE = True                                    # the map from three working widths, kept only where they agree

    FLIP_AGREE = True                               # each width's map only where its four flips agree (raw_map)

    FLIP_FRAC = 0.5                                 # ... the weakest flip at least this x their mean

    PRE_OPEN = 5

    PRE_CLIP = 0.0

    PRE_BOTH = True

    def shrink(L, ww):
        H, W = L.shape
        ww = int(min(ww, W))
        return cv2.resize(L, (ww, int(round(H * ww / W))), interpolation=cv2.INTER_AREA) if ww != W else L.copy()

    def pre_open(Ls, med, sig=None, px=None):
        """-> (the frame the net is shown, its median). No-data (0.0) stays 0.0."""
        px = PRE_OPEN if px is None else int(px)
        if px < 3:
            return Ls, med
        q = cv2.morphologyEx(Ls, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (px, px)))
        if PRE_CLIP > 0 and sig:
            q = np.minimum(Ls, q + np.float32(PRE_CLIP * sig))
        q = np.where(Ls == 0, 0.0, q).astype(np.float32)
        v = q[q != 0]
        return np.ascontiguousarray(q), (float(np.median(v)) if v.size else med)

    def _raw_map(torch, net, Ls, med, sig, flips=True, flip_agree=None):
        """The net's map (image units) for one working-size frame: four flips, each run from a different start offset
        (12-13: d2's maps carried the net's 8-16 px grid on real masters; the flips alone keep it in register).
        flip_agree (default FLIP_AGREE): the map is kept only where all four passes see the patch (the same sign as
        their mean, the weakest at least FLIP_FRAC x the mean; the weight blurred 4 px like agree_map's)."""
        flip_agree = FLIP_AGREE if flip_agree is None else flip_agree
        dev = next(net.parameters()).device
        x = np_to_torch(encode_in(Ls, med, sig), torch=torch)[None, None].to(dev)         # DLPack: see runtime_torch
        H, W = x.shape[-2:]
        acc = torch.zeros_like(x, dtype=torch.float32)
        if dev.type == "mps":                                # once per session: a corner of the frame on the CPU too
            mps_verify(torch, net, (x[..., :256, :256],), ("dust", "net"))
        each = []
        todo = list(zip(FLIPS, SHIFTS)) if flips else [((), (0, 0))]
        # the context is made for CUDA only: torch before 2.5 rejects torch.autocast("mps") even when disabled
        with (torch.autocast("cuda", dtype=torch.float16) if dev.type == "cuda" else contextlib.nullcontext()):
            for fl, (dy, dx) in todo:
                xp = torch.nn.functional.pad(x, (dx, 16 - dx, dy, 16 - dy), mode="reflect") if flips else x
                o = net(torch.flip(xp, fl) if fl else xp).float()
                o = torch.flip(o, fl) if fl else o
                o = o[..., dy:dy + H, dx:dx + W]
                acc += o
                if flip_agree:
                    each.append(torch_to_np(o[0, 0].clamp(-1.6, 1.6)))
        o = torch_to_np((acc / len(todo))[0, 0].clamp(-1.6, 1.6))
        D = decode_map(o, sig).astype(np.float32)
        if flip_agree and len(each) > 1:
            weakest = (decode_map(np.stack(each), sig) * np.sign(D)[None]).min(axis=0)
            w = np.clip(weakest / np.maximum(FLIP_FRAC * np.abs(D), 1e-20), 0.0, 1.0).astype(np.float32)
            D = (D * cv2.GaussianBlur(w, (0, 0), 4.0)).astype(np.float32)
        return D

    def raw_map(net, Ls, med, sig, flips=True, flip_agree=None):
        import torch                                    # already loaded: the net is a torch module
        with torch.no_grad():
            return _raw_map(torch, net, Ls, med, sig, flips, flip_agree)

    def valid_mask(Ls, grow=12):
        """1 where the frame has data, 0 on no-data (0.0: registration borders) and a feathered rim beside it: the net
        reads the fall to black as a shadow (d2 wrote blobs into the corners of f0193 / f0194)."""
        ok = (Ls != 0).astype(np.uint8)
        if ok.all():
            return None
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1))
        er = cv2.erode(ok, k, borderType=cv2.BORDER_CONSTANT, borderValue=1)
        return cv2.GaussianBlur(er.astype(np.float32), (0, 0), grow / 2.0)

    def agree_map(Ds, soft=4.0):
        """Maps of the same frame from several working widths -> their median, kept only where all of them see it (same
        sign, the weakest at least half the median). On d2: real donuts agree across widths (r 0.90), invented patches
        do not (r 0.1-0.5); this halves what is invented on clean frames for a few % less removed."""
        S = np.stack(Ds, 0)
        med = np.median(S, axis=0)
        weakest = (S * np.sign(med)[None]).min(axis=0)
        w = np.clip(weakest / np.maximum(0.5 * np.abs(med), 1e-20), 0.0, 1.0).astype(np.float32)
        return (med * cv2.GaussianBlur(w, (0, 0), soft)).astype(np.float32)

    BRIGHT_GUARD = True

    BRIGHT_SOLID, BRIGHT_ROUND, BRIGHT_AREA = 0.95, 0.50, 0.03

    def bright_guard(D, sig):
        """Zero the map's negative part under every bright patch (above 0.3 sigma, at least 0.05 % of the frame) that is
        not a disc: area / convex hull < BRIGHT_SOLID, or under BRIGHT_ROUND of its enclosing circle, or larger than
        BRIGHT_AREA of the frame. -> (map, number of patches dropped). The positive part (shadows) is returned as it is."""
        h, w = D.shape
        n, lab, st, _ = cv2.connectedComponentsWithStats((-D > 0.3 * sig).astype(np.uint8), 8)
        kill, dropped = np.zeros((h, w), np.uint8), 0
        for i in range(1, n):
            ar = int(st[i, cv2.CC_STAT_AREA])
            if ar < 0.0005 * h * w:
                continue
            cm = (lab == i).astype(np.uint8)
            cs, _ = cv2.findContours(cm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            cnt = max(cs, key=cv2.contourArea)
            filled = float(cv2.contourArea(cnt)); hull = float(cv2.contourArea(cv2.convexHull(cnt)))
            (_, _), rad = cv2.minEnclosingCircle(cnt)
            if (ar > BRIGHT_AREA * h * w or filled / (hull + 1e-9) < BRIGHT_SOLID
                    or filled / (np.pi * rad * rad + 1e-9) < BRIGHT_ROUND):
                kill |= cm; dropped += 1
        if not dropped:
            return D, 0
        # the whole bright lobe, not only its part above 0.3 sigma: out to 15 px, where the map is negative; soft edge
        grow = (cv2.dilate(kill, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))) > 0) & (D < 0)
        soft = np.clip(cv2.GaussianBlur(grow.astype(np.float32), (0, 0), 3.0) * 1.5, 0.0, 1.0)
        soft = np.maximum(soft, kill.astype(np.float32))
        return np.where(D < 0, D * (1.0 - soft), D).astype(np.float32), dropped

    def predict(net, L, width=1152, flips=True, agree=None, flip_agree=None, widths=None):
        """L: linear float32 H x W at full size -> dict(Ls, D, M, sig, med), all at the working size (D in image units).
        agree (default: the AGREE option, off): the map from three working widths, kept where they agree.
        flip_agree (default FLIP_AGREE): see raw_map. widths: "strict" / "sensitive" or the factors themselves
        (default AGREE_WIDTHS)."""
        agree = AGREE if agree is None else agree
        widths = AGREE_WIDTHS if widths is None else (AGREE_SETS[widths] if isinstance(widths, str) else tuple(widths))
        Ls = shrink(L, width)
        med, sig = frame_stats(Ls)
        hw = (Ls.shape[1], Ls.shape[0])
        small = [(Lf,) + tuple(frame_stats(Lf)) for Lf in
                 (shrink(L, int(round(Ls.shape[1] * f))) for f in (widths[:-1] if agree else ()))]

        def one(px):                                    # the whole map (flips, widths) with one star knock-down setting
            Lq, mq = pre_open(Ls, med, sig, px)
            D1 = raw_map(net, Lq, mq, sig, flips, flip_agree)
            if agree:
                Ds = [D1]
                for Lf, mf, sf in small:
                    Lfq, mfq = pre_open(Lf, mf, sf, px)
                    Ds.append(cv2.resize(raw_map(net, Lfq, mfq, sf, flips, flip_agree), hw, interpolation=cv2.INTER_CUBIC))
                D1 = agree_map(Ds)
            return D1

        D = one(PRE_OPEN)
        if PRE_BOTH and PRE_OPEN >= 3:                  # ... and the frame as it is; each pixel takes the stronger map
            D0 = one(0)
            D = np.where(np.abs(D0) > np.abs(D), D0, D).astype(np.float32)
        m = valid_mask(Ls)
        if m is not None:
            D = (D * m).astype(np.float32)
        dropped = 0
        if BRIGHT_GUARD:
            D, dropped = bright_guard(D, sig)
        return dict(Ls=Ls, D=D, M=smooth_bg(Ls), sig=sig, med=med, dropped=dropped)

    def luminance(a):
        """H x W x C -> the plain mean of the channels (0.0 = no data only where every channel has none)."""
        return np.ascontiguousarray(np.asarray(a, np.float32).mean(axis=2), np.float32)

    def predict_shared(net, a, width=1152, flips=True, agree=None, flip_agree=None, widths=None, notes=None):
        """A colour image H x W x C -> (one prediction per channel, the luminance's prediction), 12-13 (d4).
        Every channel keeps ITS OWN map (as predict() gives it). The map of the mean of the channels is used only to
        find motes a channel missed: the mean has less noise than any channel (Frank's Andromeda: the left mote is
        -2.1 / -3.3 / -4.3 % in R / G / B; d4 sees it in G and B, not in R). For each patch of the luminance map that a
        channel's own map does not cover (under half of it), the patch's SHAPE is fitted to that channel's own pixels
        (least squares, with a plane for the sky under it, stars clipped): channel = plane - k x shape. The patch is
        written into the channel only when k is clearly there (3 standard errors, 0.15 <= k <= 1.5), with that k (at
        most 1.2). So a mote that only one filter has is NOT copied into the others (their k is 0 within the noise),
        and a shared mote gets each channel's own depth (the channels of a neutralised picture differ).
        notes: a list that gets one line per patch filled."""
        C = a.shape[2]
        ps = [predict(net, np.ascontiguousarray(a[..., c], np.float32), width, flips, agree, flip_agree, widths) for c in range(C)]
        pl = predict(net, luminance(a), width, flips, agree, flip_agree, widths)
        DL, sigL = pl["D"], pl["sig"]
        okl = pl["M"] > 5.0 * sigL
        frac = np.where(okl, DL / np.maximum(pl["M"], 1e-12), 0.0).astype(np.float32)
        lab_n, lab = cv2.connectedComponents((np.abs(DL) > 0.15 * sigL).astype(np.uint8), connectivity=8)
        hh, ww = DL.shape
        for k in range(1, lab_n):
            mk = lab == k
            area = int(mk.sum())
            if area < 30 or float(np.abs(DL[mk]).max()) < 0.3 * sigL or not okl[mk].all():
                continue
            req = float(np.sqrt(area / np.pi))
            yy, xx = np.nonzero(mk)
            pad = int(round(1.3 * req + 8))
            y0, y1, x0, x1 = max(0, yy.min() - pad), min(hh, yy.max() + pad + 1), max(0, xx.min() - pad), min(ww, xx.max() + pad + 1)
            sub = mk[y0:y1, x0:x1].astype(np.uint8)
            ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * pad + 1, 2 * pad + 1))
            near = cv2.dilate(sub, ker) > 0
            other = (lab[y0:y1, x0:x1] > 0) & (lab[y0:y1, x0:x1] != k)        # another patch's pixels: not sky for this fit
            use = near & ~other
            gy, gx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
            gy = (gy - gy.mean()) / max(pad, 1); gx = (gx - gx.mean()) / max(pad, 1)
            feather = cv2.GaussianBlur(cv2.dilate(sub, np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 3.0)
            for c in range(C):
                p = ps[c]
                shape = (frac * p["M"])[y0:y1, x0:x1]                           # the shadow in this channel's units at k = 1
                own = float(np.abs(p["D"][mk]).sum() / max(float(np.abs((frac * p["M"])[mk]).sum()), 1e-20))
                if own >= 0.5:
                    if notes is not None and os.environ.get("DUST_SHARED_DEBUG"):
                        notes.append(f"(own map kept) channel {c}: patch at x {100 * (xx.mean() / ww):.0f} %, y {100 * (yy.mean() / hh):.0f} %, "
                                     f"own map covered {100 * own:.0f} %, {area} px")
                    continue
                v = p["Ls"][y0:y1, x0:x1]
                sel = use & (v != 0)
                kfit, se = 0.0, np.inf
                for _ in range(4):                                             # clip stars (and anything else that sticks out)
                    if int(sel.sum()) < 60:
                        break
                    A = np.stack([np.ones(int(sel.sum()), np.float32), gx[sel], gy[sel], -shape[sel]], 1).astype(np.float64)
                    co, *_ = np.linalg.lstsq(A, v[sel].astype(np.float64), rcond=None)
                    res = v - (co[0] + co[1] * gx + co[2] * gy - co[3] * shape)
                    sd = 1.4826 * float(np.median(np.abs(res[sel] - np.median(res[sel])))) + 1e-20
                    try:
                        cov = np.linalg.inv(A.T @ A)
                        kfit, se = float(co[3]), float(sd * np.sqrt(cov[3, 3]))
                    except np.linalg.LinAlgError:
                        kfit, se = 0.0, np.inf
                        break
                    keep = use & (v != 0) & (np.abs(res) < 3.0 * sd)
                    if int(keep.sum()) == int(sel.sum()):
                        break
                    sel = keep
                if not (kfit >= 3.0 * se and 0.15 <= kfit <= 1.5):
                    if notes is not None and os.environ.get("DUST_SHARED_DEBUG"):
                        notes.append(f"(not filled) channel {c}: patch at x {100 * (xx.mean() / ww):.0f} %, y {100 * (yy.mean() / hh):.0f} %, "
                                     f"k {kfit:.2f} +- {se:.2f}, own map covered {100 * own:.0f} %, {area} px")
                    continue
                ku = min(kfit, 1.2)
                D = p["D"].copy()
                D[y0:y1, x0:x1] = D[y0:y1, x0:x1] * (1.0 - feather) + ku * shape * feather
                p["D"] = D.astype(np.float32)
                if notes is not None:
                    notes.append(f"channel {c}: patch at x {100 * (xx.mean() / ww):.0f} %, y {100 * (yy.mean() / hh):.0f} % filled "
                                 f"from the mean of the channels, k {kfit:.2f} +- {se:.2f} (own map covered {100 * own:.0f} %)")
        for p in ps:
            m = valid_mask(p["Ls"])
            if m is not None:
                p["D"] = (p["D"] * m).astype(np.float32)
        return ps, pl

    def correct(L, p, mode="divide"):
        """Full-size correction from a working-size prediction -> (corrected, dust flat or None). The dust flat is the
        thing to divide by (1 = clean)."""
        H, W = L.shape
        D, M, sig = p["D"], p["M"], p["sig"]
        if mode == "subtract":
            out = L + cv2.resize(D, (W, H), interpolation=cv2.INTER_CUBIC)
            out[L == 0] = 0
            return out.astype(np.float32), None
        ok = M > 5.0 * sig
        gain = np.clip(np.where(ok, 1.0 + D / np.maximum(M, 1e-12), 1.0), 0.5, 2.0).astype(np.float32)
        g = cv2.resize(gain, (W, H), interpolation=cv2.INTER_CUBIC)
        out = L * g
        if not ok.all():                       # no background to divide by there: add the light back instead
            out = out + cv2.resize(np.where(ok, 0.0, D).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
            out[L == 0] = 0
        return out.astype(np.float32), (1.0 / g).astype(np.float32)

    @mps_fallback
    def run_dust(path, ema, img, opts, use_gpu, progress=lambda i, n: None, cancelled=lambda: False, status=None):
        """AI5 Dust and Donut Remover on an image, channel by channel (predict: shrink to the working width, noise units,
        the net's map averaged over four flips and kept only where all four see the patch, and only where three working
        widths agree when asked, 0.0 = no data masked; correct: divide by the dust flat made from the map, or add the
        map back). path: "ai5:<released model>" or a training checkpoint. opts: (strength, 'divide' | 'subtract', agree,
        working width).
        No stretch and no tiling: the net was trained on whole linear masters. The values are kept inside the input's own
        range (or 0 - 1), so a star under a donut cannot push the view into its HDR display.
        status: called as status(key, done, total) when the run starts a step, so a progress window can say what it
        is doing: prepare, dust_find, dust_correct (done, total = which channel of how many), finish. It changes no pixel.
        -> (result like img, the map as a 0 - 1 picture shaped like img: 0.5 = nothing found, +-3 sigma = 0 / 1, info)."""
        def say(key, done=None, total=None):                # what the run is doing now (see ai5_engine.run_model)
            if status is not None:
                try:
                    status(key, done, total)
                except Exception:
                    pass

        say("prepare")
        import_torch = _CC5.runtime_torch.import_torch
        t0 = time.time()
        strength, mode, agree, width = opts
        torch = import_torch(prefer_cuda=bool(use_gpu), prefer_xpu=False, prefer_dml=False, status_cb=print)
        dev = ai5_device(torch, use_gpu, onnx_twins=False)  # Siril: sirilpy's torch device (CUDA, MPS, XPU) or the CPU
        a = np.nan_to_num(np.asarray(img, np.float32), nan=0.0, posinf=0.0, neginf=0.0)
        mono = a.ndim == 2 or a.shape[2] == 1
        chans = [a.reshape(a.shape[0], a.shape[1])] if mono else [a[..., c] for c in range(min(a.shape[2], 3))]
        lo, hi = min(0.0, float(a.min())), max(1.0, float(a.max()))
        linear = float(np.median(a - float(a.min()))) < 0.125
        net, desc = load_net(path, bool(ema), torch, dev)
        outs, maps, notes, shared = [], [], [], []
        # the three sizes that have to agree are 2/3, 3/4 and the full working width ("sensitive"; the old 1/2 width threw
        # away the faint left mote of Frank's Andromeda, which d4 sees at 2/3 and up). On all 236 masters d4 with this
        # rule marks 8 frames, all of them with real dust.
        kw = dict(agree=bool(agree), widths="sensitive")
        n_dropped = 0
        try:
            preds = None
            if len(chans) == 3:
                # colour: each channel keeps its own map; a mote that the mean of the channels shows and a channel
                # missed is fitted to that channel's own pixels (predict_shared)
                if cancelled():
                    raise EngineCancelled("Cancelled.")
                say("dust_find")
                preds, _ = predict_shared(net, np.stack([np.ascontiguousarray(L, np.float32) for L in chans], 2),
                                          int(width), notes=shared, **kw)
            for c, L in enumerate(chans):
                if cancelled():
                    raise EngineCancelled("Cancelled.")
                L = np.ascontiguousarray(L, np.float32)
                if preds is None:
                    say("dust_find", c + 1, len(chans))
                p = preds[c] if preds is not None else predict(net, L, int(width), **kw)
                say("dust_correct", c + 1, len(chans))
                n_dropped = max(n_dropped, int(p.get("dropped", 0)))
                if strength != 1.0:
                    p["D"] = (p["D"] * float(strength)).astype(np.float32)
                o, _ = correct(L, p, mode)
                outs.append(np.clip(o, lo, hi).astype(np.float32))
                m = np.clip(0.5 - p["D"] / (6.0 * p["sig"]), 0.0, 1.0).astype(np.float32)
                maps.append(np.clip(cv2.resize(m, (L.shape[1], L.shape[0]), interpolation=cv2.INTER_CUBIC), 0.0, 1.0))
                # what it found, in plain words: the dust flat's deepest and brightest spot
                ok = p["M"] > 5.0 * p["sig"]
                r = cv2.GaussianBlur(np.where(ok, p["D"] / np.maximum(p["M"], 1e-12), 0.0).astype(np.float32), (0, 0), 2.0)
                notes.append(f"deepest shadow {100 * max(float(r.max()), 0.0):.2f} %, brightest patch "
                             f"{100 * max(float(-r.min()), 0.0):.2f} %, "
                             f"{100 * float((np.abs(p['D']) > 0.3 * p['sig']).mean()):.1f} % of the frame touched")
                progress(c + 1, len(chans))
        finally:
            del net
            if dev.type == "cuda":
                torch.cuda.empty_cache()
            mps_empty_cache(torch, dev)
        say("finish")
        if mono:
            out, dmap = outs[0].reshape(a.shape), maps[0].reshape(a.shape)
        else:
            out, dmap = np.stack(outs, -1), np.stack(maps, -1)
            if a.shape[2] > 3:                               # (never seen: a 4th channel passes through)
                out = np.concatenate([out, a[..., 3:]], 2)
        found = notes[0] if len(notes) == 1 else "; ".join(f"{n}: {t}" for n, t in zip("RGB", notes))
        info = (f"{desc}, {mode}, strength {strength:g}, working width "
                f"{int(width)} px" + (", three sizes agree" if agree else "") + f", {dev.type.upper()}, "
                f"{time.time() - t0:.0f} s. Found: {found}."
                + (f" Filled from the mean of the channels: {len(shared)} patch(es)." if shared else "")
                + (f" Left alone: {n_dropped} bright patch(es) that are not discs (vignetting on an uncalibrated frame?)."
                   if n_dropped else "")
                + ("" if linear else " This image looks stretched: the net was trained on linear data."))
        return out.astype(np.float32), dmap.astype(np.float32), info

    return _cc5_namespace(locals())


def _cc5_build_ai5_superres():
    """From SASpro: src/setiastro/saspro/cosmicclarity_engines/ai5_superres.py (7 definitions, copied unchanged)."""
    import time
    import numpy as np
    EngineCancelled = _CC5._backend_guard.EngineCancelled
    ai5_device = _CC5._backend_guard.ai5_device
    mps_empty_cache = _CC5._backend_guard.mps_empty_cache
    mps_fallback = _CC5._backend_guard.mps_fallback
    mps_verify = _CC5._backend_guard.mps_verify
    np_to_torch = _CC5.runtime_torch.np_to_torch
    torch_to_np = _CC5.runtime_torch.torch_to_np

    SR_MODEL = "deep_superres_AI5.pth"                   # the released model (ai5_license)

    SR_SCALES = (2, 3, 4)                                # the one-hot order the net was trained with

    SR_PAD, SR_OVERLAP = 48, 80

    SR_GRAIN_CLASSES = 16

    def _sr_noise_model(sm, valid=None):
        """One channel of the image that is enlarged [h, w] -> (levels, pixel sigma per level, r1, level where the grain
        starts to fade, level where it is none). The pixel scatter (robust, 2nd difference: blind to gradients) in 16
        brightness classes, so shot noise on bright nebula and the quieter highlights of a stretched image both come
        out as measured; the two brightest classes may not exceed 1.5 x the class below (stars are not noise).
        r1 = the sky noise's pixel-to-pixel correlation (a registered stack's noise is not white)."""
        import cv2
        sm = np.ascontiguousarray(sm, np.float32)
        nb = SR_GRAIN_CLASSES
        mad = lambda a: 1.4826 * float(np.median(np.abs(a - np.median(a)))) if a.size else 0.0
        lv = cv2.GaussianBlur(sm, (0, 0), 2.0, borderType=cv2.BORDER_REFLECT)
        d = sm - 0.25 * (np.roll(sm, 1, 0) + np.roll(sm, -1, 0) + np.roll(sm, 1, 1) + np.roll(sm, -1, 1))
        lvf, df = (lv.ravel(), d.ravel()) if valid is None else (lv[valid], d[valid])
        none = (np.zeros(nb, np.float32), np.zeros(nb, np.float32), 0.0, 1.0, 1.0)
        if lvf.size < 2000:
            return none
        step = max(1, lvf.size // 400000)
        lvf, df = lvf[::step], df[::step]
        edges = np.quantile(lvf, np.linspace(0, 1, nb + 1))
        idx = np.clip(np.searchsorted(edges, lvf, side="right") - 1, 0, nb - 1)
        levels = np.zeros(nb, np.float32)
        sd = np.full(nb, np.nan, np.float32)
        for b in range(nb):
            m = idx == b
            levels[b] = float(np.median(lvf[m])) if m.any() else 0.5 * (edges[b] + edges[b + 1])
            if int(m.sum()) >= 50:
                sd[b] = mad(df[m])
        ok = np.isfinite(sd)
        if not ok.any():
            return none
        sd = np.interp(np.arange(nb), np.nonzero(ok)[0], sd[ok]).astype(np.float32)
        sd[1:-1] = np.median(np.stack([sd[:-2], sd[1:-1], sd[2:]]), 0)          # one odd class does not count
        for b in (nb - 2, nb - 1):
            sd[b] = min(sd[b], 1.5 * sd[b - 1])
        order = np.argsort(levels, kind="stable")
        levels, sd = levels[order], sd[order]
        sky = lv < float(np.quantile(lvf, 0.5))
        if valid is not None:
            sky &= valid
        r = sm - cv2.GaussianBlur(sm, (0, 0), 3.0, borderType=cv2.BORDER_REFLECT)
        s0 = mad(r[sky])
        r1 = 0.0
        if s0 > 0:
            rc = np.clip(r, -3 * s0, 3 * s0)
            mh, mv = sky[:, 1:] & sky[:, :-1], sky[1:] & sky[:-1]
            if mh.any() and mv.any():
                c = 0.5 * (float((rc[:, 1:] * rc[:, :-1])[mh].mean()) + float((rc[1:] * rc[:-1])[mv].mean()))
                # + 0.03: the high-pass makes white noise read -0.03
                r1 = float(np.clip(c / max(float((rc[sky] ** 2).mean()), 1e-20) + 0.03, 0.0, 0.8))
        sd_sky = mad(d[sky])
        k = float(np.clip(s0 / sd_sky, 1.0 / 1.118, 3.0)) if sd_sky > 0 else 1.0 / 1.118   # pixel sigma per 2nd-diff scatter
        return levels, sd * k, r1, float(np.quantile(lvf, 0.995)), float(np.quantile(lvf, 0.9995))

    def _sr_grain(out, small, scale, amount, valid=None, seed=5):
        """Grain for the enlarged image (Frank 12-14: "any way to get grain recovery? that is probably the hardest bit of
        all"). The fine grain of a natively sampled image is NOT in the small image, so no net can recover it (a net's
        best guess is the block's mean: s x s blocks of noise, what AI5 run s1 learned and AI4 half does). It can be
        ADDED: new random noise, only at the scales the enlargement left empty, as strong and as soft as the small
        image's own noise says a native image's would be. On the FINAL image, a channel at a time:
          * how strong, by brightness: _sr_noise_model; the brightest 0.5 % of pixels (star cores) fades to none
          * how soft: the new noise gets the small image's r1 at its own, finer scale
          * a pixel s x smaller: its noise is the small pixel's / k, k = what s x s binning leaves of such noise (1 / s
            if white)
          * only what the enlargement could not carry: the new noise less its own binned-then-enlarged copy.
        out [H s, W s, C], small [H, W, C] (same units), valid = HW mask of real pixels in small. amount 0 = nothing,
        1 = a native image's grain as estimated. Deterministic (seeded by the size and the scale). Measured on four of
        his masters binned 2x / 3x / 4x, amount 1: power in the three lower frequency bands 0.86-1.21 of the truth's
        (bicubic alone: 1.0 / 0.05-0.70 / 0.00-0.15); the top band 1.1-1.5 on those tests because binning had whitened
        the small image's noise - a real image hands on its own softness."""
        import cv2
        if not amount > 0:
            return out
        H, W = out.shape[:2]
        h, w = small.shape[:2]
        res = out.astype(np.float32, copy=True)
        rng = np.random.default_rng(seed + 1009 * int(scale) + 31 * H + W)
        for c in range(res.shape[2]):
            sm = np.ascontiguousarray(small[..., c], np.float32)
            levels, sig, r1, l0, l1 = _sr_noise_model(sm, valid)
            if not float(sig.max()) > 0:
                continue
            wn = rng.standard_normal((H, W), dtype=np.float32)
            if r1 > 0.05:                                                      # as soft as the image's own noise
                wn = cv2.GaussianBlur(wn, (0, 0), float(np.sqrt(-1.0 / (4.0 * np.log(r1)))), borderType=cv2.BORDER_REFLECT)
                wn /= float(wn.std()) + 1e-12
            binned = wn.reshape(h, scale, w, scale).mean((1, 3))
            kbin = float(binned.std()) + 1e-12                                 # what binning leaves of it (1 / s if white)
            wn -= cv2.resize(binned, (W, H), interpolation=cv2.INTER_CUBIC)
            wn /= kbin
            lvl = cv2.resize(cv2.GaussianBlur(sm, (0, 0), 2.0, borderType=cv2.BORDER_REFLECT), (W, H),
                             interpolation=cv2.INTER_LINEAR)
            sup = np.interp(lvl, levels, sig).astype(np.float32)
            if l1 > l0:
                sup *= np.clip((l1 - lvl) / (l1 - l0), 0.0, 1.0)               # star cores get none
            wn *= sup
            res[..., c] += float(amount) * wn
            del wn, sup, lvl
        return np.clip(res, 0.0, 1.0)

    @mps_fallback
    def run_superres(path, ema, img, scale, use_gpu, progress=lambda i, n: None, cancelled=lambda: False, grain=0.0,
                     status=None):
        """AI5 Super Resolution on an image. path: "ai5:<released model>" or a training checkpoint. The image as the
        Sharpen engine stretches it (no-data filled, equal channel backgrounds on linear colour, each median -> 0.25), bicubic x scale
        (cv2.INTER_CUBIC = the trainer's degrade), then the net with the scale as its control; un-stretched the same
        way. ONE net for 2x / 3x / 4x and all three channels at once (AI4: a net per scale, a channel at a time).
        The engines' tiling on the enlarged image. 0.0 = no-data stays 0.0 (the mask enlarged by pixel copy).
        grain > 0: _sr_grain adds that share of a native image's fine grain (NEW random noise, not recovered).
        status: called as status(key, done, total) when the run starts a step, so a progress window can say what it
        is doing: prepare, enlarge, superres (the tiles), stitch, unstretch, grain, finish. It changes no pixel.
        -> (result, scale x larger than img and shaped like it, None, info)."""
        def say(key, done=None, total=None):                # what the run is doing now (see ai5_engine.run_model)
            if status is not None:
                try:
                    status(key, done, total)
                except Exception:
                    pass

        def step(key):                                      # ... at a point where the run can also be stopped
            if cancelled():
                raise EngineCancelled()
            say(key)

        say("prepare")
        import cv2
        import_torch = _CC5.runtime_torch.import_torch
        E = _CC5.ai5_engine
        se = _CC5.sharpen_engine
        add_border = _CC5.darkstar_engine.add_border
        remove_border = _CC5.darkstar_engine.remove_border
        split_image_into_chunks_with_overlap = _CC5.darkstar_engine.split_image_into_chunks_with_overlap
        stitch_chunks_soft_blend = _CC5.darkstar_engine.stitch_chunks_soft_blend
        scale = int(scale)
        if scale not in SR_SCALES:
            raise ValueError(f"scale must be one of {SR_SCALES}")
        t0 = time.time()
        torch = import_torch(prefer_cuda=bool(use_gpu), prefer_xpu=False, prefer_dml=False, status_cb=print)
        dev = ai5_device(torch, use_gpu)                    # Siril: sirilpy's torch device (CUDA, MPS, XPU) or the CPU
        a = np.asarray(img, np.float32)
        mono = a.ndim == 2 or a.shape[2] == 1
        x = np.repeat(a.reshape(a.shape[0], a.shape[1], 1), 3, 2) if mono else np.ascontiguousarray(a[..., :3])
        x = np.clip(x, 0.0, 1.0)
        x, nodata = E._fill_nodata(x)                         # 0.0 = no-data stays out of the stretch
        linear = float(np.median(x - float(np.min(x)))) < 0.08          # the Sharpen engine's test
        xs, eq = x, None
        if linear and not mono:
            xs, eq = E._eq_backgrounds(x)
        if linear:
            s, mn, meds, used = se.stretch_image_unlinked_rgb(xs, 0.25)
        else:
            s = x
        s = np.ascontiguousarray(s, np.float32)
        H, W = s.shape[:2]
        step("enlarge")
        up = cv2.resize(s, (W * scale, H * scale), interpolation=cv2.INTER_CUBIC)       # not clipped, as in training
        del s, xs
        step("superres")
        net, desc = E.load_net_for("sharpen", path, ema, torch, dev, use_gpu, E.CHUNK)   # an AI5Net with three controls
        ran = E._ran_on((net,), dev)
        try:
            c = torch.zeros(1, len(SR_SCALES), dtype=torch.float32, device=dev)
            c[0, SR_SCALES.index(scale)] = 1.0
            b = add_border(up, SR_PAD)                      # on the s x s block grid and the net's 16 px grid
            del up
            chunks = split_image_into_chunks_with_overlap(b, E.CHUNK, SR_OVERLAP)
            outs = []
            ort_T = E._onnx_tile(net)                       # an ONNX twin: one tile size only, see E._onnx_window
            for k, (tile, i, j) in enumerate(chunks):
                if cancelled():
                    raise EngineCancelled()
                th, tw = tile.shape[:2]
                src, oy, ox = E._onnx_window(b, i, j, th, tw, ort_T) if ort_T else (tile, 0, 0)
                tp, h, w = E._pad16(src)
                t = np_to_torch(tp.transpose(2, 0, 1), torch=torch)[None].to(dev)         # DLPack: see runtime_torch
                amp = E._amp(torch, dev)
                if k == 0 and dev.type == "mps":            # once per session: this tile's corner on the CPU too
                    mps_verify(torch, net, (t[..., :256, :256], c), ("superres", str(path)))
                with torch.no_grad(), amp:
                    y, _ = net(t, c)
                # H, W, C laid out on the device, not after the copy (ai5_engine's tile loop: on the CPU that
                # re-layout wakes torch's thread pool at every tile and its threads then spin; the same values)
                outs.append((torch_to_np(y.float().clamp(0.0, 1.0)[0].permute(1, 2, 0).contiguous())[:h, :w][oy:oy + th,
                                                                                                              ox:ox + tw],
                             i, j))
                progress(k + 1, len(chunks))
            step("stitch")
            out = remove_border(stitch_chunks_soft_blend(outs, b.shape, chunk_size=E.CHUNK, overlap=SR_OVERLAP,
                                                         border_size=E.BORDER), SR_PAD)    # here the tile-edge trim
            del outs, b
        finally:
            ran = E._ran_on((net,), dev)                   # after the run: DirectML may have given way to the CPU
            del net
            if dev.type == "cuda":
                torch.cuda.empty_cache()
            mps_empty_cache(torch, dev)
        if linear:
            step("unstretch")
            out = se.unstretch_image_unlinked_rgb(out, meds, mn, False, used_meds=used, target_median=0.25)
        out = np.clip(out, 0.0, 1.0)
        if eq is not None:                                  # back to the image's own backgrounds, exactly
            out = np.clip(1.0 - (1.0 - out) / eq, 0.0, 1.0)
        out = out.astype(np.float32)
        if grain and float(grain) > 0:
            step("grain")
            valid = None if nodata is None else ~nodata
            if mono:                                        # one grain for the three equal channels
                out = np.repeat(_sr_grain(out[..., :1], x[..., :1], scale, float(grain), valid), 3, 2)
            else:
                out = _sr_grain(out, x, scale, float(grain), valid)
        say("finish")
        if nodata is not None:                              # no-data stays no-data
            out[np.repeat(np.repeat(nodata, scale, 0), scale, 1)] = 0.0
        if mono:
            out = out.mean(-1)
            if a.ndim == 3:
                out = out[..., None]
        info = (f"{desc}, {scale}x: {W} x {H} -> {W * scale} x {H * scale} px, "
                f"{'linear (CC stretch)' if linear else 'stretched'}"
                + (", channel backgrounds equalised for the net" if eq is not None else "")
                + (f", grain {float(grain):g} added (new random noise)" if grain and float(grain) > 0 else "")
                + f", {ran}, "
                f"{len(chunks)} tiles, {time.time() - t0:.0f} s"
                + (f", {int(nodata.sum())} no-data pixels (0.0) kept out of the stretch" if nodata is not None else ""))
        return out, None, info

    return _cc5_namespace(locals())


def _cc5_build_ai5_engine():
    """From SASpro: src/setiastro/saspro/cosmicclarity_engines/ai5_engine.py (59 definitions, copied unchanged)."""
    import contextlib
    import math
    import os
    import threading
    import time
    import numpy as np
    DUST_MODEL = _CC5.ai5_dust.DUST_MODEL
    DUST_WIDTH = _CC5.ai5_dust.DUST_WIDTH
    EngineCancelled = _CC5._backend_guard.EngineCancelled
    SR_MODEL = _CC5.ai5_superres.SR_MODEL
    SR_SCALES = _CC5.ai5_superres.SR_SCALES
    ai5_device = _CC5._backend_guard.ai5_device
    mps_empty_cache = _CC5._backend_guard.mps_empty_cache
    mps_fallback = _CC5._backend_guard.mps_fallback
    mps_verify = _CC5._backend_guard.mps_verify
    np_to_torch = _CC5.runtime_torch.np_to_torch
    run_dust = _CC5.ai5_dust.run_dust
    run_superres = _CC5.ai5_superres.run_superres
    torch_to_np = _CC5.runtime_torch.torch_to_np

    Cancelled = EngineCancelled            # raised when the cancelled() callback says so

    AI5_MODELS = {"sharpen": "deep_sharpen_AI5.pth", "correct": "deep_correct_AI5.pth",
                  "denoise": "deep_denoise_AI5.pth", "darkstar_color": "darkstar_color_AI5.pth",
                  "darkstar_mono": "darkstar_mono_AI5.pth", "dust": DUST_MODEL, "superres": SR_MODEL}

    def released(kind: str) -> str:
        """The name run_model / run_darkstar_engine / run_dust take for a released model."""
        return "ai5:" + AI5_MODELS[kind]

    def _amp(torch, dev):
        """bfloat16 autocast on a CUDA device that has it, else full precision."""
        if dev.type == "cuda":
            try:
                if torch.cuda.is_bf16_supported():
                    return torch.autocast("cuda", dtype=torch.bfloat16)
            except Exception:
                pass
        return contextlib.nullcontext()

    DN_SCALE_LO, DN_SCALE_HI, DN_SCALE_DEFAULT = 1.5, 32.0, 6.0   # px; dn_generator's scale control (log 1.5 - 32)

    CHUNK, OVERLAP, BORDER, TLC = 512, 64, 5, 256

    DN_TILE_GPU, DN_TILE_CPU = 1024, 2048

    DN_CPU_NEED_GB = 10.0       # free memory for 2048 px CPU tiles: one takes 6.5 GB (measured), a 1024 px one 2.2

    def _dn_cpu_tile() -> int:
        """Denoise's tile on the CPU: 2048 px where the memory is free for it, else the GPU's 1024 px. One 2048 px
        tile of the width-64 net takes 6.5 GB; on a 16 GB laptop that went to the swap file. Same time per megapixel."""
        try:
            import psutil
            return DN_TILE_CPU if psutil.virtual_memory().available >= DN_CPU_NEED_GB * 2 ** 30 else DN_TILE_GPU
        except Exception:
            return DN_TILE_GPU

    DN_NORMAL_SCALE = 32.0

    DN_KEEP_ABOVE = 32.0

    DN_BAND_WINDOW = 65

    DN_BAND_WIDE = 513

    DN_BAND_STRIPS = 16

    def _ai5net_class(torch, n_ctrl=3):
        """AI5 Sharpen's network (ai5_model.py of the training scripts), same parameter names.
        n_ctrl: 3 (Sharpen, Dark Star) or 7 (Denoise)."""
        nn = torch.nn
        F = torch.nn.functional
        emb = 64

        class LayerNorm2d(nn.Module):
            def __init__(self, c, eps=1e-6):
                super().__init__()
                self.weight = nn.Parameter(torch.ones(1, c, 1, 1))
                self.bias = nn.Parameter(torch.zeros(1, c, 1, 1))
                self.eps = eps

            def forward(self, x):
                c = x.shape[1]
                y = F.layer_norm(x.permute(0, 2, 3, 1), (c,), self.weight.view(c), self.bias.view(c), self.eps)
                return y.permute(0, 3, 1, 2)

        class SimpleGate(nn.Module):
            def forward(self, x):
                a, b = x.chunk(2, dim=1)
                return a * b

        class GlobalAvgPool2d(nn.Module):      # this name is how _tlc.set_tlc finds the SCA blocks
            def forward(self, x):
                return x.mean(dim=(2, 3), keepdim=True)

        class NAFBlock(nn.Module):
            def __init__(self, c):
                super().__init__()
                self.norm1 = LayerNorm2d(c)
                self.conv1 = nn.Conv2d(c, c * 2, 1)
                self.dwconv = nn.Conv2d(c * 2, c * 2, 3, padding=1, groups=c * 2)
                self.sg = SimpleGate()
                self.sca = nn.Sequential(GlobalAvgPool2d(), nn.Conv2d(c, c, 1))
                self.conv2 = nn.Conv2d(c, c, 1)
                self.norm2 = LayerNorm2d(c)
                self.ffn1 = nn.Conv2d(c, c * 2, 1)
                self.ffn2 = nn.Conv2d(c, c, 1)
                self.beta = nn.Parameter(torch.zeros(1, c, 1, 1))
                self.gamma = nn.Parameter(torch.zeros(1, c, 1, 1))
                self.film = nn.Linear(emb, 4 * c)

            def forward(self, x, e):
                g1, b1, g2, b2 = self.film(e)[:, :, None, None].chunk(4, dim=1)
                y = self.norm1(x) * (1 + g1) + b1
                y = self.sg(self.dwconv(self.conv1(y)))
                y = self.conv2(y * self.sca(y))
                x = x + y * self.beta
                y = self.norm2(x) * (1 + g2) + b2
                y = self.ffn2(self.sg(self.ffn1(y)))
                return x + y * self.gamma

        class Stage(nn.ModuleList):
            def forward(self, x, e):
                for blk in self:
                    x = blk(x, e)
                return x

        # Nebula refiner (research, ai5_model.NebRefiner): a correction to the nonstellar layer, zero on and around
        # the star head; present only when the checkpoint has refiner.* keys.
        # the star mask's threshold / growth px are buffers in the checkpoint (mask_thr, mask_r); older ones used 0.004 / 7
        ref_thr, ref_r = 0.004, 7

        class NebRefiner(nn.Module):
            def __init__(self, width=24, enc_blk_nums=(1, 1), middle_blk_num=2, feat=32):
                super().__init__()
                self.register_buffer("mask_thr", torch.tensor(float(ref_thr)))
                self.register_buffer("mask_r", torch.tensor(float(ref_r)))
                self.intro = nn.Conv2d(feat + 9, width, 3, padding=1)
                self.encoders, self.downs = nn.ModuleList(), nn.ModuleList()
                self.decoders, self.ups = nn.ModuleList(), nn.ModuleList()
                ch = width
                for n in enc_blk_nums:
                    self.encoders.append(Stage([NAFBlock(ch) for _ in range(n)]))
                    self.downs.append(nn.Conv2d(ch, ch * 2, 2, stride=2))
                    ch *= 2
                self.middle = Stage([NAFBlock(ch) for _ in range(middle_blk_num)])
                for n in reversed(enc_blk_nums):
                    self.ups.append(nn.Sequential(nn.Conv2d(ch, ch * 2, 1), nn.PixelShuffle(2)))
                    ch //= 2
                    self.decoders.append(Stage([NAFBlock(ch) for _ in range(n)]))
                self.ending = nn.Conv2d(width, 3, 3, padding=1)

            def forward(self, x, out, st, e, feat):
                thr, r = float(self.mask_thr), int(round(float(self.mask_r)))
                m = (F.max_pool2d(st.float().amax(1, keepdim=True), 2 * r + 1, 1, r) / thr).clamp(0.0, 1.0)
                m = F.avg_pool2d(F.avg_pool2d(m, 5, 1, 2, count_include_pad=False), 5, 1, 2, count_include_pad=False)
                y = self.intro(torch.cat([feat, x, out - st, st], 1))
                skips = []
                for enc, down in zip(self.encoders, self.downs):
                    y = enc(y, e)
                    skips.append(y)
                    y = down(y)
                y = self.middle(y, e)
                for up, dec in zip(self.ups, self.decoders):
                    y = up(y) + skips.pop()
                    y = dec(y, e)
                return out + (1.0 - m) * self.ending(y)

        class AI5Net(nn.Module):
            def __init__(self, width=32, enc_blk_nums=(2, 4, 6, 8), dec_blk_nums=(2, 2, 2, 2), middle_blk_num=4):
                super().__init__()
                self.refiner = None
                self.embed = nn.Sequential(nn.Linear(n_ctrl, emb), nn.SiLU(), nn.Linear(emb, emb), nn.SiLU())
                self.intro = nn.Conv2d(3, width, 3, padding=1)
                self.encoders, self.downs = nn.ModuleList(), nn.ModuleList()
                self.decoders, self.ups = nn.ModuleList(), nn.ModuleList()
                ch = width
                for n in enc_blk_nums:
                    self.encoders.append(Stage([NAFBlock(ch) for _ in range(n)]))
                    self.downs.append(nn.Conv2d(ch, ch * 2, 2, stride=2))
                    ch *= 2
                self.middle = Stage([NAFBlock(ch) for _ in range(middle_blk_num)])
                for n in dec_blk_nums:
                    self.ups.append(nn.Sequential(nn.Conv2d(ch, ch * 2, 1), nn.PixelShuffle(2)))
                    ch //= 2
                    self.decoders.append(Stage([NAFBlock(ch) for _ in range(n)]))
                self.ending = nn.Conv2d(width, 3, 3, padding=1)
                self.ending_stars = nn.Conv2d(width, 3, 3, padding=1)

            def forward(self, x, ctrl):
                e = self.embed(ctrl)
                y = self.intro(x)
                skips = []
                for enc, down in zip(self.encoders, self.downs):
                    y = enc(y, e)
                    skips.append(y)
                    y = down(y)
                y = self.middle(y, e)
                for up, dec in zip(self.ups, self.decoders):
                    y = up(y) + skips.pop()
                    y = dec(y, e)
                out, st = x + self.ending(y), self.ending_stars(y)
                if self.refiner is not None:
                    out = self.refiner(x, out, st, e, y)
                return out, st

            def load_state_dict(self, state_dict, *args, **kwargs):
                if any(k.startswith("refiner.") for k in state_dict):
                    if "refiner.mask_thr" not in state_dict:
                        state_dict = dict(state_dict)
                        state_dict["refiner.mask_thr"] = torch.tensor(float(ref_thr))
                        state_dict["refiner.mask_r"] = torch.tensor(float(ref_r))
                    if self.refiner is None:
                        self.refiner = NebRefiner()
                return super().load_state_dict(state_dict, *args, **kwargs)

        return AI5Net

    def load_net(kind, path, ema, torch, dev):
        """path: "ai5:<released model name>" or the path of a training checkpoint. -> (net on dev with TLC 256,
        description)."""
        set_tlc = _CC5._tlc.set_tlc
        _build_darkstar_nafnet_model = _CC5.darkstar_engine._build_darkstar_nafnet_model
        _extract_state_dict = _CC5.darkstar_engine._extract_state_dict
        _strip_common_prefixes = _CC5.darkstar_engine._strip_common_prefixes
        released = str(path).startswith("ai5:")              # a released model: unlocked in memory (ai5_license)
        if released:
            ai5_license = _CC5.ai5_license
            ck = ai5_license.load_checkpoint(str(path)[4:], torch)
        else:
            ck = torch.load(path, map_location="cpu", weights_only=False)    # a training file of one's own (--ai5debug)
        which = "weights"
        if isinstance(ck, dict) and ema and isinstance(ck.get("ema"), dict):
            sd, which = ck["ema"], "EMA"
        elif isinstance(ck, dict) and isinstance(ck.get("net"), dict):
            sd, which = ck["net"], "raw"
        else:
            sd = _extract_state_dict(ck)
        sd = _strip_common_prefixes(sd)
        head = None                   # Dark Star only: None = AI4 layout; 'star' / 'out' = an AI5Net Dark Star (train_ds5)
        if kind in ("sharpen", "denoise") or any(k.startswith("embed.") for k in sd):
            # the control count and width as the checkpoint has them (Denoise: 7 controls, width 64)
            n_ctrl = int(sd["embed.0.weight"].shape[1]) if "embed.0.weight" in sd else 3
            width = int(sd["intro.weight"].shape[0]) if "intro.weight" in sd else 32
            net = _ai5net_class(torch, n_ctrl)(width=width)
            if kind == "darkstar":
                head = (ck.get("head") if isinstance(ck, dict) else None) or "star"
        else:
            net = _build_darkstar_nafnet_model(torch)(in_ch=3, out_ch=3, width=32, enc_blk_nums=(2, 4, 6, 8),
                                                      dec_blk_nums=(2, 2, 2, 2), middle_blk_num=4)
        net.load_state_dict(sd, strict=True)
        net = net.eval().to(dev)
        set_tlc(net, TLC)
        net.ds_head = head
        # AI5 Denoise: which mode labels the net was trained with (train_dn.py writes it; None = n6 and earlier)
        net.dn_scheme = ck.get("scheme") if isinstance(ck, dict) else None
        step = None
        if isinstance(ck, dict):
            step = ck.get("step") or (ck.get("ai5_darkstar") or {}).get("step") or (ck.get("poc") or {}).get("iter")
        # the run folder too (c2, s1, DS6_a ...): every run names its files step*.pt / last.pt
        if released:
            tag = (ck.get("ai5") or {}) if isinstance(ck, dict) else {}
            label = f"AI5 {tag.get('kind', kind)} {tag.get('release', '')}".strip()
        else:
            label = f"{os.path.basename(os.path.dirname(path))}/{os.path.basename(path)}"
        return net, (label + (f", step {step}" if step is not None else "") + f", {which}"
                     + (f", AI5 head '{head}'" if head else "")
                     + (", one switch per mode" if (kind == "denoise" and net.dn_scheme == "plain") else ""))

    def _onnx_run(path, use_gpu, dev) -> bool:
        """Will load_net_for hand out the ONNX twin of this model? Asked before the net is loaded (Denoise's tile)."""
        if not (use_gpu and dev.type == "cpu" and str(path).startswith("ai5:")):
            return False
        ai5_onnx = _CC5.ai5_onnx
        return ai5_onnx.usable(str(path)[4:])

    def load_net_for(kind, path, ema, torch, dev, use_gpu, need_tile=None):
        """load_net for a run. On a torch GPU, with Use GPU off, or for a training checkpoint: load_net itself. Else,
        when the released model's ONNX twin is on this computer (ai5_onnx): the twin on ONNX Runtime's GPU provider
        (Siril: any that sirilpy found, not DirectML alone), called like the PyTorch net. need_tile: the largest tile
        the run passes.
        If the twin cannot be used the PyTorch net runs on the CPU and the reason is printed."""
        if _onnx_run(path, use_gpu, dev):
            ai5_onnx = _CC5.ai5_onnx
            try:
                return ai5_onnx.load(str(path)[4:], torch, need_tile)
            except Exception as e:
                print(f"Cosmic Clarity 5: the ONNX model for {str(path)[4:]} could not be used "
                      f"({type(e).__name__}: {e}). Running on the CPU.")
        return load_net(kind, path, ema, torch, dev)

    def _ran_on(nets, dev) -> str:
        """What the nets of a run ran on, for its info line: CUDA, CPU, DIRECTML, ..."""
        backend_label = _CC5.ai5_onnx.backend_label
        return " / ".join(dict.fromkeys(backend_label(n, dev) for n in nets if n is not None)) or dev.type.upper()

    def _pad16(t):
        h, w = t.shape[:2]
        ph, pw = (-h) % 16, (-w) % 16
        if not (ph or pw):
            return t, h, w
        mode = "reflect" if min(h, w) > max(ph, pw) else "edge"
        return np.pad(t, ((0, ph), (0, pw), (0, 0)), mode=mode), h, w

    def _onnx_tile(net):
        """The fixed tile size of an ONNX twin (ai5_onnx.OrtNet), or None for a PyTorch net."""
        OrtNet = _CC5.ai5_onnx.OrtNet
        return int(net.tile) if isinstance(net, OrtNet) else None

    def _onnx_window(b, i, j, th, tw, T):
        """An ONNX twin takes T x T tiles only. For a short tile at the image's far edge (th x tw at row i, column j of
        the bordered image b): the full T px window of b that ends where the tile ends, and where the tile sits in it
        -> (window, row, column). The tile's result is cut from the window's, so the short tile is computed with real
        image around it, as the image's near edges are (and as AI5 Denoise's own tiling does: "a short tile is all
        edge"). Padding a 64 px strip up to 512 px by reflection instead gave star and sky values far from any other
        tile's (measured 2026-12-14). An axis in which the whole image is shorter than T keeps the whole axis; the net
        pads that by reflection."""
        H, W = b.shape[:2]
        i0 = max(0, min(i, H - T)) if th < T else i
        j0 = max(0, min(j, W - T)) if tw < T else j
        return b[i0:i0 + T, j0:j0 + T], i - i0, j - j0

    _DN_MODES = {"high": (1.0, 0.0, 1.0, 0.0, 0.0), "low": (0.0, 1.0, 0.0, 1.0, 0.0),
                 "normal": (1.0, 1.0, 1.0, 1.0, 0.0), "walking": (1.0, 1.0, 1.0, 1.0, 1.0)}

    _DN_LUMA = (0.299, 0.587, 0.114)                        # BT.601

    def _dn_scale_ctrl(px):
        """The net's scale control (0 - 1) for a fine / coarse split at px (dn_generator.scale_to_ctrl)."""
        return round(math.log(float(px) / DN_SCALE_LO) / math.log(DN_SCALE_HI / DN_SCALE_LO), 4)

    def _dn_mode_ctrl(mode, ctrl, scheme, trained=False):
        """The seven controls an AI5 Denoise net takes for one trained mode. ctrl: the dialog's values (the scale is
        ctrl[4]). Normal is the High frequency mode at DN_NORMAL_SCALE (see there) for every net; trained = True gives
        the Normal mode as the net was trained, for comparison (it shows tile bands).
        n6: the fine / coarse / walking settings of _DN_MODES. 'plain' nets (n7 on, the clean retrain; Frank
        2026-12-12: "Normal is just normal without any frequency stuff. then if you want to enable frequency based
        denoising normal goes to 0 and we do the frequency based slider. walking would be yet a 3rd option where the
        others are all 0"): one switch per option, the others all 0 - Normal is the last control, Walking the sixth,
        High / Low are fine / coarse with the scale."""
        if mode == "normal" and not trained:
            return (1.0, 0.0, 1.0, 0.0, _dn_scale_ctrl(DN_NORMAL_SCALE), 0.0, 0.0)
        if scheme == "plain":
            if mode == "normal":
                return (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0)
            if mode == "walking":
                return (0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0)
            return _DN_MODES[mode][:4] + (float(ctrl[4]), 0.0, 0.0)
        return _DN_MODES[mode][:4] + (ctrl[4], _DN_MODES[mode][4]) + tuple(ctrl[6:])

    def _dn_freq_weights(lum_fine, lum_coarse, col_fine, col_coarse):
        """AI5 Denoise, the Frequency option: the fine sliders are the share taken of what the High frequency mode removes
        (luminance, colour), the coarse sliders of what the Low frequency mode removes. Normal is never used (Frank
        2026-12-12: "if you want to enable frequency based denoising normal goes to 0 and we do the frequency based
        slider ... that is how the net was trained"). -> {mode: (luminance share, colour share)}, only the modes that are
        needed: one network pass each, their removals added (_dn_mix), so fine 1 / coarse 1 takes both whole.
        Same day, before this: the dialog gave the net coarse = 1 for any value above 0 (Frank: coarse 0.10 and 1.00 came
        out pixel identical), then it mixed Normal in for the amount fine and coarse share. Nothing here splits a result
        into frequency bands (his rule: the net itself must find the large blotchy noise): both are whole results of
        trained modes."""
        lf, lc, cf, cc = (float(min(max(v, 0.0), 1.0)) for v in (lum_fine, lum_coarse, col_fine, col_coarse))
        out = {}
        if lf > 1e-6 or cf > 1e-6:
            out["high"] = (lf, cf)
        if lc > 1e-6 or cc > 1e-6:
            out["low"] = (lc, cc)
        return out

    def _dn_sky_fit(small, ok):
        """A smooth sky under a small, star-free, smoothed image: a 2nd-order surface fitted to its LOWER side (points
        more than 1 sigma of the residuals above the fit are dropped, 12 rounds), so a gradient is sky and nebula is not."""
        h, w = small.shape
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
        u, v = xx / max(w - 1, 1) - 0.5, yy / max(h - 1, 1) - 0.5
        A = np.stack([np.ones_like(u), u, v, u * u, u * v, v * v], -1).reshape(-1, 6)
        z = small.reshape(-1).astype(np.float64)
        ok = ok.reshape(-1)
        if int(ok.sum()) < 24:
            return np.full((h, w), float(np.median(z)), np.float32)
        keep = ok.copy()
        fit = np.full(z.shape, float(np.median(z[keep])))
        for _ in range(12):
            if int(keep.sum()) < 24:
                break
            fit = A @ np.linalg.lstsq(A[keep], z[keep], rcond=None)[0]
            r = z - fit
            sd = 1.4826 * float(np.median(np.abs(r[keep] - np.median(r[keep])))) + 1e-9
            keep = ok & (r < sd) & (r > -3.0 * sd)
        return fit.reshape(h, w).astype(np.float32)

    def _dn_snr_gate(x, limit, smooth=16.0, open_px=21):
        """Where the Low frequency mode may work (Frank 2026-12-13: "for low frequency noise, maybe size is only half the
        issue, maybe snr is the other, we probably shouldnt be running low freq denoise on higher snr areas and only on
        low snr areas where background blotchiness is apparent").
        x: the network's input (HWC, its own stretch). -> (weight HW, 0 - 1: 1 = the Low frequency mode's removal is taken
        whole there, 0 = none of it; the share of the frame with weight above 0.5; the blotch amplitude used, as a share
        of the fine noise).
        Signal: the luminance with the stars opened away (open_px) and smoothed over `smooth` px, above a fitted smooth
        sky (_dn_sky_fit: a gradient is not read as signal; 0.0 = no data is left out). Noise: the sky's own scatter at
        that scale, from the side of it that lies below the fit: the blotchiness itself. Weight 1 while the signal is
        below `limit` x that, falling smoothly to 0 at twice that. On real masters (Iris, M83, Wizard, Soul) a limit of 3
        keeps the sky and drops the galaxy, the nebula and the bright stars' surroundings."""
        import cv2
        Y = (np.asarray(x, np.float32) @ np.array(_DN_LUMA, np.float32)).astype(np.float32)
        H, W = Y.shape
        valid = Y > 0
        if not valid.any():
            return np.ones((H, W), np.float32), 1.0, 0.0
        fine = (Y - cv2.GaussianBlur(Y, (0, 0), 1.5))[valid]
        sig = 1.4826 * float(np.median(np.abs(fine - np.median(fine)))) + 1e-6
        Yo = cv2.morphologyEx(cv2.GaussianBlur(Y, (0, 0), 2.0), cv2.MORPH_OPEN,
                              cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(open_px), int(open_px))))
        Ys = cv2.GaussianBlur(Yo, (0, 0), float(smooth))
        ws = min(W, 96)
        hs = max(2, int(round(H * ws / W)))
        small = cv2.resize(Ys, (ws, hs), interpolation=cv2.INTER_AREA)
        ok = cv2.resize(valid.astype(np.float32), (ws, hs), interpolation=cv2.INTER_AREA) > 0.99
        sky = cv2.resize(_dn_sky_fit(small, ok), (W, H), interpolation=cv2.INTER_CUBIC)
        r = (Ys - sky)[valid]
        neg = r[r < 0]
        blotch = float(np.sqrt((neg.astype(np.float64) ** 2).mean())) + 1e-9 if neg.size > 100 else sig
        t = np.clip(((Ys - sky) / blotch - float(limit)) / max(float(limit), 1e-6), 0.0, 1.0)
        w = (1.0 - t * t * (3.0 - 2.0 * t)).astype(np.float32)
        return w, float((w > 0.5).mean()), blotch / sig

    def _dn_run_median(p, win):
        """Running median of a line profile p over win entries (mirrored ends)."""
        win = int(min(win, 2 * (len(p) // 2) - 1)) | 1
        if win < 3:
            return np.full_like(p, np.median(p))
        q = np.pad(p, win // 2, mode="reflect")
        return np.median(np.lib.stride_tricks.sliding_window_view(q, win), axis=1).astype(p.dtype)

    def _dn_band_agree(img, strips=DN_BAND_STRIPS, window=DN_BAND_WIDE, protect=1.0):
        """img HW, NaN = no vote. -> one number per ROW: what the strips across the row agree on (see DN_BAND_WIDE)."""
        h, w = img.shape
        strips = int(max(1, min(strips, w // 64)))
        with np.errstate(all="ignore"):
            gmed = float(np.nanmedian(img))
            rs = float(1.4826 * np.nanmean(np.abs(img - gmed)))
            a = np.where(img > gmed + protect * rs, np.nan, img) if (protect and rs > 0) else img
            edges = np.linspace(0, w, strips + 1).astype(int)
            prof = []
            for s in range(strips):
                p = np.nanmedian(a[:, edges[s]:edges[s + 1]], axis=1).astype(np.float32)
                ok = np.isfinite(p)
                if ok.sum() < max(8, h // 4):                # a strip of stars or no data: it has no say
                    continue
                if not ok.all():
                    p[~ok] = np.interp(np.flatnonzero(~ok), np.flatnonzero(ok), p[ok])
                prof.append(p - _dn_run_median(p, window))
        if len(prof) < 3:
            return np.zeros(h, np.float32)
        return np.median(np.array(prof), axis=0).astype(np.float32)

    def _dn_banding(x, out, window=DN_BAND_WINDOW, wide=None):
        """x = the image (HWC), out = a net's result on it. -> (x minus the whole-line part of x - out, note): per
        channel the median of what was removed along each whole row, then along each whole column, each less its own
        running median over window lines. Then (wide lines, default DN_BAND_WIDE; 0 = off) the wider bands that every
        part of a line agrees on, _dn_band_agree. The result differs from x by one number per row and one per column
        only. Pixels that are exactly 0 (no data) stay 0 and do not vote."""
        wide = DN_BAND_WIDE if wide is None else wide
        res = np.array(x, np.float32, copy=True)
        amp, amp_w = [], []
        for ch in range(x.shape[2]):
            r_img = (x[..., ch] - out[..., ch]).astype(np.float32)
            nodata = x[..., ch] == 0.0
            if nodata.any():
                r_img = np.where(nodata, np.nan, r_img)
                line = lambda a, ax: np.nan_to_num(np.nanmedian(a, axis=ax))
            else:
                line = lambda a, ax: np.median(a, axis=ax)
            with np.errstate(all="ignore"):
                r = line(r_img, 1).astype(np.float32)
                r -= _dn_run_median(r, window)
                k = line(r_img - r[:, None], 0).astype(np.float32)
                k -= _dn_run_median(k, window)
            res[..., ch] -= r[:, None] + k[None, :]
            if wide and wide > window:
                v = np.where(nodata, np.nan, res[..., ch]) if nodata.any() else res[..., ch]
                rw = _dn_band_agree(v, window=wide)
                kw = _dn_band_agree((v - rw[:, None]).T, window=wide)
                res[..., ch] -= rw[:, None] + kw[None, :]
                amp_w.append((float(rw.std()), float(kw.std())))
            if nodata.any():
                res[..., ch][nodata] = 0.0
            amp.append((float(r.std()), float(k.std())))
        note = (", Banding: whole lines only; found rows " + " / ".join(f"{1e4 * a[0]:.2f}" for a in amp)
                + ", columns " + " / ".join(f"{1e4 * a[1]:.2f}" for a in amp) + " (rms x 1e-4, per channel)"
                + ((f"; wider bands up to {int(wide)} lines, agreed by {DN_BAND_STRIPS} strips: rows "
                    + " / ".join(f"{1e4 * a[0]:.2f}" for a in amp_w) + ", columns "
                    + " / ".join(f"{1e4 * a[1]:.2f}" for a in amp_w)) if amp_w else ""))
        return np.clip(res, 0.0, 1.0), note

    def _dn_lowpass(d, sigma):
        """d (HWC float32) blurred by a Gaussian of sigma px, on a grid shrunk by sigma / 8 (the result is smooth: the
        same within rounding, at a hundredth of the cost on a 60 MP image)."""
        import cv2
        h, w = d.shape[:2]
        f = max(1, int(sigma // 8))
        p = int(math.ceil(3.0 * sigma / f)) * f             # mirrored margin: the image's edges are blurred as inside
        if f == 1 or min(h, w) <= p + 1:
            return cv2.GaussianBlur(d, (0, 0), float(sigma)).reshape(d.shape)
        big = cv2.copyMakeBorder(d, p, p + (-h) % f, p, p + (-w) % f, cv2.BORDER_REFLECT_101)
        H, W = big.shape[:2]
        small = cv2.resize(big, (W // f, H // f), interpolation=cv2.INTER_AREA)
        small = cv2.GaussianBlur(small, (0, 0), float(sigma) / f)
        big = cv2.resize(small, (W, H), interpolation=cv2.INTER_CUBIC)
        return np.ascontiguousarray(big[p:p + h, p:p + w]).reshape(d.shape)

    def _dn_mix(x, outs, weights, gate=None, keep_above=0.0):
        """x = the network's input, outs = {mode: its result on x} (HWC, the network's own stretch), weights =
        {mode: (luminance share, colour share)}. out = x + sum over the modes of [wL x luminance(result - x) + wC x colour(result - x)]
        (Frank 2026-12-12: "L vs color we dont need to train on actually. if we are removing l or color we just run the
        denoiser on that specific part and blend them back."). One mode at 1 / 1 returns its result itself.
        gate (HW, 0 - 1, _dn_snr_gate): the share of the LOW frequency mode's removal taken at each pixel; other modes are
        not touched by it.
        keep_above (px, 0 = off; DN_KEEP_ABOVE): what any mode but Low frequency did at that size and above is undone
        (its change loses the part blurred by that sigma), so a tile cannot shift in brightness against its neighbours."""
        keep = float(keep_above or 0.0)
        if len(weights) == 1:
            name, (wl, wc) = next(iter(weights.items()))
            if (abs(wl - 1.0) < 1e-6 and abs(wc - 1.0) < 1e-6 and (gate is None or name != "low")
                    and (keep <= 0 or name == "low")):
                return outs[name]
        out = np.array(x, np.float32, copy=True)
        k = np.array(_DN_LUMA, np.float32)
        for name, (wl, wc) in weights.items():
            d = (outs[name] - x).astype(np.float32)
            if keep > 0 and name != "low":
                d -= _dn_lowpass(d, keep)
            luma = (d @ k)[..., None]
            d = float(wl) * luma + float(wc) * (d - luma)
            out += d * gate[..., None] if (gate is not None and name == "low") else d
        return np.clip(out, 0.0, 1.0).astype(np.float32)

    def _dn_starts(n, t):
        """AI5 Denoise tiling: tile starts along an axis of n px for t px tiles. One tile when it fits, else full-size
        tiles at even steps of at most half a tile, the first at 0 and the last ending at n (no short tile at the far
        edge: a short tile is all edge)."""
        if n <= t:
            return [0]
        k = int(math.ceil((n - t) / (t // 2))) + 1
        return sorted({int(round(i * (n - t) / (k - 1))) for i in range(k)})

    def _dn_window(n, lo_edge, hi_edge):
        """AI5 Denoise tiling: the blend weight along one axis of an n px tile. 1 at the centre, falling to ~0 at an edge
        over half the tile (raised cosine); a side that is the image's own edge keeps weight 1."""
        k = (np.arange(n, dtype=np.float32) + 0.5) / n
        cw = (0.5 - 0.5 * np.cos(2.0 * np.pi * k)).astype(np.float32)
        w = np.ones(n, np.float32)
        h = n // 2
        if not lo_edge:
            w[:h] = cw[:h]
        if not hi_edge:
            w[n - h:] = cw[n - h:]
        return np.maximum(w, 1e-4)

    def _dn_tiles(img, t):
        """AI5 Denoise tiling: [(tile view, row, column)] of img (HWC) for t px tiles, see DN_TILE_GPU."""
        return [(img[i:i + t, j:j + t], i, j) for i in _dn_starts(img.shape[0], t) for j in _dn_starts(img.shape[1], t)]

    def _dn_stitch(outs, shape):
        """AI5 Denoise tiling: the tiles' results [(result, row, column)] blended into one image of shape (H, W, C)."""
        H, W = shape[:2]
        acc = np.zeros((H, W, shape[2]), np.float32)
        wt = np.zeros((H, W, 1), np.float32)
        for y, i, j in outs:
            th, tw = y.shape[:2]
            w2 = (_dn_window(th, i == 0, i + th >= H)[:, None] * _dn_window(tw, j == 0, j + tw >= W)[None, :])[..., None]
            acc[i:i + th, j:j + tw] += y * w2
            wt[i:i + th, j:j + tw] += w2
        return acc / wt

    EQ_BG_KINDS = ("sharpen", "denoise")

    def _eq_backgrounds(x):
        """x HWC in 0..1 -> (x with equal channel medians, k per channel or None when they already are)."""
        med = np.median(x.reshape(-1, x.shape[-1]), axis=0).astype(np.float64)
        ref = float(med.max())
        if not (ref < 0.5 and ref - float(med.min()) > 1e-6):
            return x, None
        k = ((1.0 - ref) / (1.0 - med)).astype(np.float32)
        return (1.0 - (1.0 - x) * k).astype(np.float32), k

    NODATA_FILL = True

    def _fill_nodata(x):
        """x: HW or HWC float32. -> (x with its no-data pixels (0.0 in every channel) at each channel's median of the
        others, their HW mask), or (x, None) when there are none, or nothing else."""
        # The rule, and when 0.0 is an ordinary value in a frame (a clipped sky, a disc on black: nothing is filled),
        # live in _stretch_guard, shared with the AI4 engines.
        if not NODATA_FILL:
            return x, None
        fill_nodata = _CC5._stretch_guard.fill_nodata
        return fill_nodata(x)

    @mps_fallback
    def run_model(kind, path, ema, img, ctrl, use_gpu, progress=lambda i, n: None, cancelled=lambda: False, pre=None,
                  blend=None, gate=None, keep_above=DN_KEEP_ABOVE, normal_trained=False, banding=False, equalize=None,
                  spike_rule=False, star_colour=False, star_light=False, status=None):
        """img: the view's image (HW, HW1 or HWC float). -> (result like img, star layer or None, info).
        status: called as status(key, done, total) when the run starts a step, so a progress window can say what the
        run is doing (Frank 12-15: after the last Sharpen tile of a 62-megapixel colour frame the bar stood full for
        50 s while the star rules ran). Keys: prepare; correct / sharpen / denoise / darkstar = a pass over the tiles
        (done, total = which pass of how many); stitch; mix; unstretch; spikes; star_colour / star_light (done, total
        = blocks, when the frame is worked in blocks); banding; finish. It changes no pixel.
        pre (Sharpen only): a correct-only checkpoint, run over the whole image at 0 / 0 / 1 first (same stretch).
        blend (Denoise mode nets only): {mode: (luminance share, colour share)}; every mode in it is
        run on the input (ctrl gives the scale and banding values) and _dn_mix combines the results.
        gate (Denoise, with the Low frequency mode in blend): the SNR limit of _dn_snr_gate, in units of the sky's own
        large-scale scatter; the second result is then the mask (HW, 1 = Low frequency denoise applied) in place of a
        star layer.
        keep_above (Denoise mode nets, px, 0 = off): see DN_KEEP_ABOVE. normal_trained: the Normal mode as the net was
        trained, not the High frequency mode at DN_NORMAL_SCALE. banding (with blend = the trained Normal mode): the
        Banding option, see DN_BAND_WINDOW - the result is the image less the whole-line part of what that pass removed.
        equalize: equal channel backgrounds for the net (see EQ_BG_KINDS); None = the kind's default.
        spike_rule (Sharpen): after the net, the faint far ends of diffraction spikes get back what the Sharpen pass was
        given (ai5_spikes.guard). The nonstellar control thins a 2 - 5 sigma spike to a 3 px crest that
        follows the noise (Frank 12-13: the spikes "wobble"); a tile cannot tell that line from a filament, the whole
        frame can (bright stars, a cross of opposite arms at the same angles). No cross found = nothing changes.
        star_colour (Sharpen, colour images): each star keeps the colour the Sharpen pass was given; the net decides only
        how much light each pixel gains or loses (ai5_star_colour.keep_colour, with the net's own star layer as the
        mask). On a faint linear image the channels of one star leave the net with very different gains (Frank 12-14:
        peach stars came out with white cores and magenta halos). Nothing outside the star layer changes.
        star_light (Sharpen, LINEAR images, mono or colour; includes the star colour rule on colour): a star may not
        gain more light than it lost; the net's gains are only ever cut, never raised, and a star near clipping going
        in is left to the net (keep_colour's light=True; Frank 12-14: "a version that conserves star light ... only on
        faint stars"). Without it the light inside 14 px of a star grows 20 - 35 % on a faint linear frame. Off by
        default: it lowers the sharpened cores, which he has not judged yet."""
        def say(key, done=None, total=None):                # what the run is doing now, for a progress window
            if status is not None:
                try:
                    status(key, done, total)
                except Exception:
                    pass

        def step(key, done=None, total=None):               # ... at a point where the run can also be stopped
            if cancelled():
                raise Cancelled("Cancelled.")
            say(key, done, total)

        say("prepare")
        import_torch = _CC5.runtime_torch.import_torch
        se = _CC5.sharpen_engine
        ds = _CC5.darkstar_engine
        de = _CC5.denoise_engine
        add_border = _CC5.darkstar_engine.add_border
        remove_border = _CC5.darkstar_engine.remove_border
        split_image_into_chunks_with_overlap = _CC5.darkstar_engine.split_image_into_chunks_with_overlap
        stitch_chunks_soft_blend = _CC5.darkstar_engine.stitch_chunks_soft_blend
        t0 = time.time()
        torch = import_torch(prefer_cuda=bool(use_gpu), prefer_xpu=False, prefer_dml=False, status_cb=print)
        dev = ai5_device(torch, use_gpu)                    # Siril: sirilpy's torch device (CUDA, MPS, XPU) or the CPU
        a = np.asarray(img, np.float32)
        mono = a.ndim == 2 or a.shape[2] == 1
        x = np.repeat(a.reshape(a.shape[0], a.shape[1], 1), 3, 2) if mono else np.ascontiguousarray(a[..., :3])
        x = np.clip(x, 0.0, 1.0)                            # both engines clip their input first
        x, nodata = _fill_nodata(x)                         # 0.0 = no-data stays out of the stretch (NODATA_FILL)

        # Each engine's own linear test, stretch and unstretch, so AI4 and AI5 differ only by the network.
        # Sharpen: sharpen_engine (median - min < 0.08, one global min); Dark Star: darkstar_engine (< 0.125,
        # per-channel min). Was the exact inverse + min, unclipped: stretched 1.0 came back as 1 + min (> 1), and
        # the view treats max > 1 as HDR and rescales the whole display (Frank 2026-12-08, hiddengalaxy max 1.051).
        linear = float(np.median(x - float(np.min(x)))) < {"sharpen": 0.08, "denoise": 0.05}.get(kind, 0.125)
        xs, eq = x, None                                    # xs = what the engine stretches; x stays the image itself
        if linear and not mono and (kind in EQ_BG_KINDS if equalize is None else equalize):
            xs, eq = _eq_backgrounds(x)
        if linear:
            if kind == "sharpen":
                s, mn, meds, used = se.stretch_image_unlinked_rgb(xs, 0.25)
            elif kind == "denoise":                         # denoise_rgb01: < 0.05, one global min
                s, mn, meds = de.stretch_image_unlinked(xs, 0.25)
            else:
                s, mn, meds = ds.stretch_image_unlinked_rgb(xs, 0.25)
        else:
            s = x
        s = np.ascontiguousarray(s, np.float32)

        # passes: (network kind, checkpoint, controls); the optional Correct net runs first, the result feeds the next
        passes = [("sharpen", pre, (0.0, 0.0, 1.0))] if (pre and kind == "sharpen") else []
        if kind != "denoise":
            blend = None
        modes = list(blend) if blend else []                # Denoise mode nets: one pass per trained mode, each on the input
        if modes:
            passes += [(kind, path, _DN_MODES[m][:4] + (ctrl[4], _DN_MODES[m][4]) + tuple(ctrl[6:])) for m in modes]
        else:
            passes.append((kind, path, tuple(ctrl)))
        s_in = s                                            # the network's input: every Denoise mode pass starts from it
        mode_out = {}
        chunk = CHUNK
        dn = kind == "denoise"                              # its own tiling, see DN_TILE_GPU
        if dn:                                              # the ONNX twin is exported for the GPU tile
            chunk = DN_TILE_GPU if (dev.type != "cpu" or _onnx_run(path, use_gpu, dev)) else _dn_cpu_tile()  # Siril: any GPU
            n_tiles = len(_dn_tiles(s, chunk))
        else:
            n_tiles = len(split_image_into_chunks_with_overlap(add_border(s, BORDER), chunk, OVERLAP))
        descs = []
        s_last_in = s                                       # what the last pass is given (after Correct, when it runs)
        want_light = bool(star_light) and kind == "sharpen" and linear and not modes    # star light: linear images only
        want_heads = kind == "sharpen" and not modes and ((bool(star_colour) and not mono) or want_light)
        star_heads = []                                     # per pass: the net's star layer, stitched like the image
        ran = []                                            # per pass: what its net ran on
        given_cache = []

        def sharpen_given():                                # what the Sharpen pass was given, in the image's own units
            if not given_cache:
                g = x                                       # no Correct pass: Sharpen was given the image itself
                if len(passes) > 1:                         # after Correct: its result, brought back like the output
                    g = np.array(s_last_in, np.float32)
                    if linear:
                        g = se.unstretch_image_unlinked_rgb(g, meds, mn, False, used_meds=used, target_median=0.25)
                    g = np.clip(g, 0.0, 1.0)
                    if eq is not None:
                        g = np.clip(1.0 - (1.0 - g) / eq, 0.0, 1.0)
                given_cache.append(np.ascontiguousarray(g, np.float32))
            return given_cache[0]

        def given_early():                                  # an error here is raised again where the rules ask
            try:
                sharpen_given()
            except Exception:
                pass

        # The two star rules need what Sharpen was given. After a Correct pass that is a whole-frame unstretch (5.6 s
        # of the wait after the last tile on a 62-megapixel frame, Frank 12-15): it is worked out on the CPU while
        # the GPU runs the Sharpen pass.
        given_job = None
        for p, (pkind, ppath, pctrl) in enumerate(passes):
            if p == len(passes) - 1 and not modes:
                s_last_in = s
                if kind == "sharpen" and len(passes) > 1 and (spike_rule or want_heads):
                    given_job = threading.Thread(target=given_early, name="ai5-given", daemon=True)
                    given_job.start()
            step("correct" if (p == 0 and len(passes) > 1 and not modes) else pkind, p + 1, len(passes))
            net, desc = load_net_for(pkind, ppath, ema, torch, dev, use_gpu, chunk)
            descs.append(desc)
            head = getattr(net, "ds_head", None)
            ort_T = _onnx_tile(net)                         # an ONNX twin: one tile size only, see _onnx_window
            if modes:                                       # the labels this net was trained with (n6 / 'plain')
                pctrl = _dn_mode_ctrl(modes[p], ctrl, getattr(net, "dn_scheme", None), normal_trained)
            try:
                if pkind in ("sharpen", "denoise"):
                    c = torch.tensor([list(pctrl)], dtype=torch.float32, device=dev)
                else:                                       # Dark Star: AI5Net at controls 0 / 0 / 0, AI4 layout none
                    c = torch.zeros(1, 3, dtype=torch.float32, device=dev) if head else None
                # exactly as the engines: a 5 px median border (the stitch gives tile edges zero weight, so without
                # it the image's first row and column come out black), their split, their stitch
                if dn:                                      # Denoise: large half-overlapped tiles, no border needed
                    b = s_in if modes else s
                    chunks = _dn_tiles(b, chunk)
                else:
                    b = add_border(s_in if modes else s, BORDER)
                    chunks = split_image_into_chunks_with_overlap(b, chunk, OVERLAP)
                outs = []
                hd_tiles = [] if (want_heads and pkind == "sharpen") else None
                for k, (tile, i, j) in enumerate(chunks):
                    if cancelled():
                        raise Cancelled("Cancelled.")
                    th, tw = tile.shape[:2]
                    src, oy, ox = _onnx_window(b, i, j, th, tw, ort_T) if ort_T else (tile, 0, 0)
                    tp, h, w = _pad16(src)
                    t = np_to_torch(tp.transpose(2, 0, 1), torch=torch)[None].to(dev)     # DLPack: see runtime_torch
                    amp = _amp(torch, dev)
                    if k == 0 and dev.type == "mps":        # once per model and session: this tile's corner on the CPU too
                        tv = t[..., :256, :256]
                        mps_verify(torch, net, (tv,) if c is None else (tv, c), (pkind, str(ppath)))
                    with torch.no_grad(), amp:
                        if c is None:
                            y = net(t)                      # AI4-layout Dark Star
                        else:
                            y, st = net(t, c)
                            if hd_tiles is not None:        # the star layer, for the star colour rule
                                hd_tiles.append((torch_to_np(st.float().amax(1)[0])[:h, :w][oy:oy + th, ox:ox + tw],
                                                 i, j))
                            if head == "star":              # DS5: starless = input - star head
                                y = t.float() - st.float()
                    # laid out as H, W, C on the device, not after the copy: on the CPU that re-layout wakes torch's
                    # thread pool at every tile and its threads then spin (measured on CUDA, 512 px Sharpen tiles:
                    # 12.7 cores busy and 165 ms a tile, against 1.0 core and 148 ms; the same values)
                    y = torch_to_np(y.float().clamp(0.0, 1.0)[0].permute(1, 2, 0).contiguous())[:h, :w][oy:oy + th,
                                                                                                        ox:ox + tw]
                    if not np.isfinite(y).all():
                        raise RuntimeError("Cosmic Clarity 5: this device returned values that are not finite. "
                                           "Run it again with Use GPU set to No.")
                    if pkind == "darkstar" and head != "out":
                        y = np.minimum(y, tile)             # the AI5 rule: the star layer is never below 0
                    outs.append((y, i, j))
                    progress(p * n_tiles + k + 1, len(passes) * n_tiles)
                step("stitch")
                if dn:
                    s = _dn_stitch(outs, b.shape)
                else:
                    s = remove_border(stitch_chunks_soft_blend(outs, b.shape, chunk_size=chunk, overlap=OVERLAP,
                                                               border_size=BORDER), BORDER)
                    if hd_tiles is not None:
                        star_heads.append(remove_border(stitch_chunks_soft_blend(
                            hd_tiles, b.shape[:2], chunk_size=chunk, overlap=OVERLAP, border_size=BORDER), BORDER))
                if modes:
                    mode_out[modes[p]] = s
            finally:
                ran.append(_ran_on((net,), dev))
                del net
                if dev.type == "cuda":
                    torch.cuda.empty_cache()
                mps_empty_cache(torch, dev)
        out = s
        gate_map = gate_note = None
        if modes:                                           # in the network's own stretch, before the unstretch
            step("mix")
            if gate and "low" in blend:
                gate_map, share, gsig = _dn_snr_gate(s_in, float(gate))
                gate_note = (f", Low frequency only where the signal is below {float(gate):g} x the sky's blotchiness "
                             f"({100 * share:.0f} % of the frame; blotchiness {gsig:.2f} x the fine noise)")
            out = _dn_mix(s_in, mode_out, blend, gate_map, keep_above)
            if "normal" in blend:
                gate_note = (gate_note or "") + (", Normal as trained" if normal_trained else
                                                 f", Normal = fine noise up to {DN_NORMAL_SCALE:g} px")
            if keep_above and any(m != "low" for m in blend):
                gate_note = (gate_note or "") + f", no change above {float(keep_above):g} px"
        desc = descs[-1] + (f"; after Correct {descs[0]}" if (len(descs) > 1 and not modes) else "")

        if linear:                                          # the engine's unstretch: median back, + min, clip
            step("unstretch")
            if kind == "sharpen":
                out = se.unstretch_image_unlinked_rgb(out, meds, mn, False, used_meds=used, target_median=0.25)
            elif kind == "denoise":
                out = de.unstretch_image_unlinked(out, meds, mn, 0.25)
            else:
                out = ds.unstretch_image_unlinked_rgb(out, meds, mn)
        out = np.clip(out, 0.0, 1.0)
        if eq is not None:                                  # back to the image's own backgrounds, exactly
            out = np.clip(1.0 - (1.0 - out) / eq, 0.0, 1.0)
        if given_job is not None:
            given_job.join()

        spike_note = ""
        if spike_rule and kind == "sharpen":                # in the image's own units, where a spike's SNR is what it is
            sg = _CC5.ai5_spikes
            step("spikes")
            out, _, notes = sg.guard(sharpen_given(), np.ascontiguousarray(out, np.float32))
            spike_note = ", far-spike rule: " + "; ".join(notes)
        colour_note = ""
        if want_heads and star_heads:                       # after the far-spike rule: what that put back is 'unchanged'
            sc = _CC5.ai5_star_colour
            rule = "star_light" if mono else "star_colour"
            step(rule)
            out, note = sc.keep_colour(sharpen_given(), np.ascontiguousarray(out, np.float32), star_heads[-1],
                                       star_heads[-2] if len(star_heads) > 1 else None, cancelled,
                                       light=want_light, mono=mono, progress=lambda d, t: say(rule, d, t))
            if cancelled():
                raise Cancelled("Cancelled.")
            colour_note = (", star light rule: " if mono else ", star colour rule: ") + note
        if star_light and kind == "sharpen" and not modes and not linear:
            colour_note += ", star light rule: not applied (the image is not linear)"
        band_note = ""
        if banding and kind == "denoise":                   # in the image's own units: a band is one number per line there
            step("banding")
            out, band_note = _dn_banding(x, out)
        if kind == "darkstar" and head != "out":            # DS6 (head 'out'): the starless image as the net made it
            out = np.minimum(out, x)
        say("finish")
        out = out.astype(np.float32)
        stars = np.clip(x - out, 0.0, None) if kind == "darkstar" else None
        if nodata is not None:                              # no-data stays no-data
            out[nodata] = 0.0
            if stars is not None:
                stars[nodata] = 0.0
        if mono:
            out = out.mean(-1)
            stars = None if stars is None else stars.mean(-1)
            if a.ndim == 3:
                out = out[..., None]
                stars = None if stars is None else stars[..., None]
        if gate_map is not None:                            # Denoise: the second picture is the low-SNR mask
            stars = gate_map
        info = (f"{desc}, {'linear (CC stretch)' if linear else 'stretched'}"
                + (", channel backgrounds equalised for the net" if eq is not None else "")
                + f", {' / '.join(dict.fromkeys(ran))}, "
                f"{len(chunks)} tiles" + (f" of {chunk} px at half-tile steps" if dn and len(chunks) > 1 else "")
                + f", {time.time() - t0:.0f} s"
                + (", modes (luma / colour share): " + " + ".join(f"{m} {blend[m][0]:.2f} / {blend[m][1]:.2f}" for m in modes)
                   if modes else "") + (gate_note or "") + band_note + spike_note + colour_note
                + (f", {int(nodata.sum())} no-data pixels (0.0) kept out of the stretch" if nodata is not None else ""))
        return out, stars, info

    def _is_ai5net_ckpt(torch, path) -> bool:
        if str(path).startswith("ai5:"):                    # the released Dark Star models are the engine's layout
            return False
        ck = torch.load(path, map_location="cpu", weights_only=False)
        sd = ck.get("ema") or ck.get("net") or ck.get("model_state") or ck.get("model") or ck if isinstance(ck, dict) else {}
        return isinstance(sd, dict) and any(str(k).split("module.")[-1].startswith("embed.") for k in sd)

    @mps_fallback
    def run_darkstar_engine(color_path, mono_path, ema, img, proc_path, use_gpu, progress=lambda i, n: None,
                            cancelled=lambda: False, spike_clean=False, status=None):
        """Two AI4-layout Dark Star checkpoints through SASpro's own Dark Star code: remove_stars' preparation (NaN -> 0,
        / max when > 1, clip, 64 px reflect pad), darkstar_engine._darkstar_impl with these nets as its mono / colour
        models (its linear test and stretch, its Hybrid / Colour only / Mono per channel, tiling, unstretch), unpad,
        the max back; then the AI5 rule starless = min(starless, input). A bundle of our own is handed to the engine, so
        its model cache (the shipped models Dark Star uses) is never touched. An AI5Net colour checkpoint (PoC DS5 / DS6)
        runs alone as before (run_model). -> (result like img, star layer, info 'short | details').

        spike_clean (12-14): Dark Star removes a sharp diffraction spike, and a soft one in a noisy image, but a soft far
        spike that was DENOISED first stays as a faint straight line (Frank's NGC 660 L: 0.3 sky sigma after Denoise >
        Dark Star, 0.55 after Sharpen with the far-spike rule > Denoise > Dark Star). A tile cannot tell that line from
        a filament; the whole frame can, because the image WITH stars shows where every bright star's cross is.
        ai5_spikes.clean_darkstar takes out only a narrow line ON a known arm (+-3 px, under half at 6 - 9 px
        out) that beats the texture beside the arm and runs 80 px or more; the light goes to the star layer. Checked:
        NGC 660 L, the line 0.31 / 0.55 / 0.66 sigma -> 0; the Soul Ha crop (nebula everywhere), and its starless image
        shifted twelve ways against the stars, lose nothing. No cross found = no change (0 of 68 refractor frames).
        status: run_model's (what the run is doing, for a progress window). Dark Star's keys: prepare; load; darkstar (done,
        total = which channel of 3, Mono per channel only) / darkstar_luma / darkstar_color = the passes over the
        tiles, as darkstar_engine names them; stitch; spike_clean; finish."""
        def say(key, done=None, total=None):                # what the run is doing now (see ai5_engine.run_model)
            if status is not None:
                try:
                    status(key, done, total)
                except Exception:
                    pass

        say("prepare")
        import_torch = _CC5.runtime_torch.import_torch
        dse = _CC5.darkstar_engine
        _crop_unpad = _CC5.remove_stars._crop_unpad
        _pad_reflect = _CC5.remove_stars._pad_reflect
        t0 = time.time()
        torch = import_torch(prefer_cuda=bool(use_gpu), prefer_xpu=False, prefer_dml=False, status_cb=print)
        if proc_path != "mono_per_channel" and _is_ai5net_ckpt(torch, color_path):
            return run_model("darkstar", color_path, ema, img, (0.0, 0.0, 0.0), use_gpu, progress, cancelled,
                             status=status)
        dev = ai5_device(torch, use_gpu)                    # Siril: sirilpy's torch device (CUDA, MPS, XPU) or the CPU
        a = np.asarray(img, np.float32)
        x = np.nan_to_num(a, nan=0.0, posinf=0.0, neginf=0.0)
        if x.ndim == 3 and x.shape[2] > 3:
            x = x[..., :3]
        h, w = x.shape[:2]
        sc = float(np.max(x)) if x.size else 1.0             # remove_stars: / max when > 1, clip, pad 64
        if sc > 1.0:
            x = x / sc
        x = np.clip(x, 0.0, 1.0).astype(np.float32)
        x, nodata = _fill_nodata(x)                           # 0.0 = no-data stays out of the engine's stretch
        mono_in = x.ndim == 2 or x.shape[2] == 1
        say("load")
        mono_net, mdesc = load_net_for("darkstar", mono_path, ema, torch, dev, use_gpu, 512)
        color_net, cdesc = (None, "") if (mono_in or proc_path == "mono_per_channel") else \
            load_net_for("darkstar", color_path, ema, torch, dev, use_gpu, 512)
        models = dse.DarkStarModels(device=dev, is_onnx=False, mono_model=mono_net, color_model=color_net,
                                    torch=torch, chunk_size=512)
        params = dse.DarkStarParams(use_gpu=bool(use_gpu), chunk_size=dse._cap_chunk_size_for_device(dev, 512),
                                    overlap_frac=0.125, mode="unscreen", output_stars_only=False,
                                    processing_path=proc_path, edge_padding=64)
        seen = {"n": 0, "stage": None}
        # darkstar_engine names each pass in its progress calls: (a word of the name, status key, channel of 3)
        pass_keys = (("stitching", "stitch", None), ("luminance", "darkstar_luma", None),
                     ("color model", "darkstar_color", None), ("(R)", "darkstar", 1), ("(G)", "darkstar", 2),
                     ("(B)", "darkstar", 3))

        def pcb(done, total, stage):
            if cancelled():
                raise Cancelled("Cancelled.")
            seen["n"] = int(total)
            if stage != seen["stage"]:                      # a new pass, or its stitch: say so
                seen["stage"] = stage
                key, part = next(((k, n) for word, k, n in pass_keys if word in str(stage)), ("darkstar", None))
                say(key, part, 3 if part else None)
            progress(int(done), int(total))

        say("darkstar")                                     # the pass's own name comes with its first tiles
        try:
            S, _, _ = dse._darkstar_impl(_pad_reflect(x, 64), models=models, params=params, progress_cb=pcb,
                                         status_cb=print)
        finally:
            ran = _ran_on((mono_net, color_net), dev)
            del models, mono_net, color_net
            if dev.type == "cuda":
                torch.cuda.empty_cache()
            mps_empty_cache(torch, dev)
        S = _crop_unpad(np.asarray(S, np.float32), 64, h, w)
        S = S.reshape(x.shape) if S.size == x.size else (S[..., 0] if x.ndim == 2 else S)
        clean_note = ""
        if spike_clean:                                     # in the engine's own 0 - 1 units, after the AI5 rule below
            ai5_spikes = _CC5.ai5_spikes
            if cancelled():
                raise Cancelled("Cancelled.")
            say("spike_clean")
            S = np.minimum(S, x).astype(np.float32)
            S, _, notes = ai5_spikes.clean_darkstar(np.ascontiguousarray(x, np.float32), np.ascontiguousarray(S, np.float32))
            clean_note = "; spike leftovers: " + "; ".join(notes)
        say("finish")
        if sc > 1.0:
            S, x = S * sc, x * sc
        S = np.minimum(S, x).astype(np.float32)                # the AI5 rule: the star layer is never below 0
        stars = np.clip(x - S, 0.0, None).astype(np.float32)
        if nodata is not None:                                   # no-data stays no-data
            S[nodata] = 0.0
            stars[nodata] = 0.0
        if a.ndim == 3 and a.shape[2] > 3:                       # (never seen: a 4th channel passes through)
            S = np.concatenate([S, a[..., 3:]], 2)
        way = {"hybrid_luma_color": "hybrid", "color_only": "colour only", "mono_per_channel": "mono per channel"}[proc_path]
        run = lambda d: d.split(",")[0].replace(".pt", "")
        if proc_path == "color_only" and not mono_in:       # colour only never uses the mono model on a colour image
            short = f"{way}: colour {run(cdesc)}"
        else:
            short = f"{way if not mono_in else 'mono image'}: mono {run(mdesc)}" + (f" + colour {run(cdesc)}" if cdesc else "")
        info = (f"{short} | mono {mdesc}" + (f"; colour {cdesc}" if cdesc else "") +
                f"; {ran}, {seen['n']} tile passes, {time.time() - t0:.0f} s" + clean_note
                + (f"; {int(nodata.sum())} no-data pixels (0.0) kept out of the stretch" if nodata is not None else ""))
        return S, stars, info

    _NO_PROGRESS = lambda i, n: None

    _NOT_CANCELLED = lambda: False

    def sharpen_ai5(img, stellar_amount=0.5, nonstellar_amount=0.5, correct_mode="correct_sharpen", spike_rule=True,
                    use_gpu=True, progress=_NO_PROGRESS, cancelled=_NOT_CANCELLED, star_colour=True, star_light=False,
                    status=None):
        """AI5 Sharpen with the released models. img: HW, HW1 or HWC float in 0..1.
        correct_mode: 'correct_sharpen' (the Correct net over the whole image, then Sharpen), 'sharpen_only', or
        'correct_only' (the Correct net alone; the amounts are not used).
        spike_rule: the faint far ends of diffraction spikes keep what Sharpen was given (no spikes found = no change).
        star_colour: on a colour image each star keeps the colour Sharpen was given (see run_model). On by default.
        star_light: on a linear image a star gains no more light than it lost (see run_model). Off by default.
        status: run_model's (what the run is doing, for a progress window).
        -> (result like img, info)."""
        if correct_mode not in ("correct_sharpen", "sharpen_only", "correct_only"):
            raise ValueError(f"AI5 Sharpen: unknown correction mode {correct_mode!r}")
        if correct_mode == "correct_only":
            only = None if status is None else (lambda k, d=None, t=None: status("correct" if k == "sharpen" else k, d, t))
            out, _, info = run_model("sharpen", released("correct"), True, img, (0.0, 0.0, 1.0), use_gpu,
                                     progress=progress, cancelled=cancelled, status=only)
            return out, info
        pre = released("correct") if correct_mode == "correct_sharpen" else None
        ctrl = (round(float(stellar_amount), 4), round(float(nonstellar_amount), 4), 0.0)
        out, _, info = run_model("sharpen", released("sharpen"), True, img, ctrl, use_gpu, progress=progress,
                                 cancelled=cancelled, pre=pre, spike_rule=bool(spike_rule),
                                 star_colour=bool(star_colour), star_light=bool(star_light), status=status)
        return out, info

    DN_OPTIONS = ("normal", "banding", "freq", "walking")

    def denoise_plan(mode="normal", luma=1.0, color=1.0, fine_luma=1.0, coarse_luma=1.0, fine_color=1.0,
                     coarse_color=1.0, scale_px=DN_SCALE_DEFAULT, snr=3.0):
        """The four AI5 Denoise options as run_model's arguments -> dict(ctrl, blend, gate, keep_above, normal_trained,
        banding), or None when every amount is 0 (nothing to remove).
          normal    the noise finer than DN_NORMAL_SCALE px; luma / color = the share removed of each
          banding   whole rows and whole columns only; no amounts
          freq      fine_* = the share taken of what the High frequency mode removes, coarse_* of the Low frequency
                    mode's; scale_px = where fine ends and coarse begins; snr = the coarse part only where the signal is
                    below that many times the sky's own blotchiness (0 = everywhere)
          walking   the walking-noise denoiser; luma / color as for normal"""
        if mode not in DN_OPTIONS:
            raise ValueError(f"AI5 Denoise: unknown option {mode!r}")
        luma, color = round(float(luma), 4), round(float(color), 4)
        scale_px = float(min(max(float(scale_px), DN_SCALE_LO), DN_SCALE_HI))
        gate = None
        keep_above, normal_trained, banding = float(DN_KEEP_ABOVE), False, False
        if mode == "banding":                               # the trained Normal mode finds it; whole lines only are taken
            blend = {"normal": (1.0, 1.0)}
            keep_above, normal_trained, banding = 0.0, True, True
            ctrl = _DN_MODES["normal"][:4] + (scale_px, 0.0, 0.0)
        elif mode != "freq":                                # Normal or Walking noise: that trained mode x the two amounts
            if max(luma, color) <= 0:
                return None
            blend = {mode: (luma, color)}
            ctrl = _DN_MODES[mode][:4] + (scale_px, _DN_MODES[mode][4], 0.0)
        else:                                               # fine = the High frequency mode, coarse = the Low frequency mode
            f = tuple(round(float(v), 4) for v in (fine_luma, coarse_luma, fine_color, coarse_color))
            blend = _dn_freq_weights(*f)
            if not blend:
                return None
            ctrl = f + (scale_px, 0.0, 0.0)
            snr = round(float(snr), 2)
            if snr > 0 and "low" in blend:
                gate = snr
        ctrl = ctrl[:4] + (_dn_scale_ctrl(ctrl[4]),) + ctrl[5:]
        return dict(ctrl=ctrl, blend=blend, gate=gate, keep_above=keep_above, normal_trained=normal_trained,
                    banding=banding)

    def denoise_ai5(img, mode="normal", luma=1.0, color=1.0, fine_luma=1.0, coarse_luma=1.0, fine_color=1.0,
                    coarse_color=1.0, scale_px=DN_SCALE_DEFAULT, snr=3.0, use_gpu=True, progress=_NO_PROGRESS,
                    cancelled=_NOT_CANCELLED, status=None):
        """AI5 Denoise with the released model; the options are denoise_plan's. status: run_model's.
        -> (result like img, the low-SNR mask (HW) when the Frequency option used one, else None, info)."""
        plan = denoise_plan(mode, luma, color, fine_luma, coarse_luma, fine_color, coarse_color, scale_px, snr)
        if plan is None:
            return np.asarray(img, np.float32), None, "AI5 Denoise: every amount is 0, nothing removed"
        out, mask, info = run_model("denoise", released("denoise"), True, img, plan["ctrl"], use_gpu, progress=progress,
                                    cancelled=cancelled, blend=plan["blend"], gate=plan["gate"],
                                    keep_above=plan["keep_above"], normal_trained=plan["normal_trained"],
                                    banding=plan["banding"], status=status)
        return out, mask, info

    def darkstar_ai5(img, processing_path="hybrid_luma_color", spike_clean=True, use_gpu=True, progress=_NO_PROGRESS,
                     cancelled=_NOT_CANCELLED, status=None):
        """AI5 Dark Star with the released mono and colour models. processing_path: 'hybrid_luma_color', 'color_only'
        or 'mono_per_channel' (darkstar_engine's own). -> (starless like img, star layer = input - starless, info)."""
        return run_darkstar_engine(released("darkstar_color"), released("darkstar_mono"), True, img,
                                   str(processing_path), use_gpu, progress=progress, cancelled=cancelled,
                                   spike_clean=bool(spike_clean), status=status)

    def dust_ai5(img, strength=1.0, correction="divide", agree=True, width=DUST_WIDTH, use_gpu=True,
                 progress=_NO_PROGRESS, cancelled=_NOT_CANCELLED, status=None):
        """AI5 Dust and Donut Remover with the released model, on a LINEAR image.
        correction: 'divide' (as a flat would) or 'subtract' (the missing light added back).
        -> (result like img, the dust map as a 0 - 1 picture like img (0.5 = nothing found), info)."""
        if correction not in ("divide", "subtract"):
            raise ValueError(f"AI5 Dust and Donut Remover: unknown correction {correction!r}")
        return run_dust(released("dust"), True, img, (float(strength), str(correction), bool(agree), int(width)),
                        use_gpu, progress=progress, cancelled=cancelled, status=status)

    def superres_ai5(img, scale=2, grain=0.0, use_gpu=True, progress=_NO_PROGRESS, cancelled=_NOT_CANCELLED,
                     status=None):
        """AI5 Super Resolution with the released model: the image enlarged `scale` x (2, 3 or 4).
        grain: 0 = none, 1 = a native image's fine grain as estimated from the image (NEW random noise, not recovered).
        -> (result, scale x larger than img and shaped like it, info)."""
        if int(scale) not in SR_SCALES:
            raise ValueError(f"AI5 Super Resolution: the scale must be one of {SR_SCALES}, not {scale!r}")
        out, _, info = run_superres(released("superres"), True, img, int(scale), use_gpu, progress=progress,
                                    cancelled=cancelled, grain=min(max(float(grain), 0.0), 1.0), status=status)
        return out, info

    class AI5NotReady(RuntimeError):
        """No licence on this computer, or a model the run needs has not been downloaded. The text is for the user."""

    STAGES = ("sharpen", "denoise", "darkstar", "dust", "superres")

    def needs(stage, preset=None) -> tuple:
        """The released model names one stage loads with this preset."""
        p = preset or {}
        if stage == "sharpen":
            kinds = {"correct_only": ("correct",), "sharpen_only": ("sharpen",)}.get(
                str(p.get("stellar_correct_mode", "correct_sharpen")), ("correct", "sharpen"))
        elif stage == "darkstar":
            kinds = ("darkstar_mono", "darkstar_color")
        elif stage in ("denoise", "dust", "superres"):
            kinds = (stage,)
        else:
            raise ValueError(f"Cosmic Clarity 5: unknown stage {stage!r}")
        return tuple(AI5_MODELS[k] for k in kinds)

    def ready(names=()) -> tuple:
        """(True, "") when the licence and the released models `names` are on this computer, else (False, why)."""
        ai5_license = _CC5.ai5_license
        try:
            st = ai5_license.status()
        except Exception as e:
            return False, f"Cosmic Clarity 5 could not check its licence ({type(e).__name__}: {e})."
        if not st.get("licensed"):
            try:                              # no key reader in this install: say so, a new key would not help
                ai5_license._crypto()
            except Exception as e:
                return False, str(e)
            return False, ("Cosmic Clarity 5 is locked on this computer. Open the AI5 licence window and "
                           "enter your licence key.")
        if not st.get("models_ready"):
            return False, ("The Cosmic Clarity 5 models are not downloaded yet. Open the AI5 licence window "
                           "to download them.")
        have = set(st.get("models") or ())
        missing = [n for n in names if n not in have]
        if missing:
            return False, ("This needs a newer release of the Cosmic Clarity 5 models (" + ", ".join(missing) + "). "
                           "Open the AI5 licence window and click Check for New Models.")
        return True, ""

    def run_stage(stage, img, preset=None, use_gpu=True, progress=_NO_PROGRESS, cancelled=_NOT_CANCELLED, status=None):
        """One Cosmic Clarity stage with AI5, from the Cosmic Clarity preset's keys. The defaults are the dialog's.
          sharpen    stellar_amount 0.5, nonstellar_amount 0.5, stellar_correct_mode 'correct_sharpen', ai5_spike_rule True
                     (ai5_star_colour True: not in the dialog, a script can turn the star colour rule off;
                     ai5_star_light False: not in the dialog, a script can turn the star light rule on)
          denoise    ai5_denoise_mode 'normal' | 'banding' | 'freq' | 'walking'; denoise_luma 0.5, denoise_color 0.5
                     (Normal, Walking); ai5_dn_fine_luma / ai5_dn_coarse_luma / ai5_dn_fine_color / ai5_dn_coarse_color 1.0,
                     ai5_dn_scale 6.0 px, ai5_dn_snr 3.0 (Frequency)
          darkstar   processing_path 'hybrid_luma_color'
          dust       dust_strength 1.0, dust_correction 'divide'
          superres   scale 2 (2, 3 or 4), ai5_sr_grain 0.0 (0 - 1)
        img: HW, HW1 or HWC float in 0..1 (mono as mono). -> (result like img, second picture or None, info); the second
        picture is Dark Star's star layer (input - starless) or the dust map. Super Resolution's result is `scale` x
        larger than img. Raises AI5NotReady when the licence or a
        model is missing, EngineCancelled when cancelled() says so.
        status: called as status(key, done, total) at each step of the run, so a progress window can say what the
        run is doing. Keys: run_model's for Sharpen and Denoise; Dark Star: prepare, load, darkstar / darkstar_luma /
        darkstar_color, stitch, spike_clean, finish; Super Resolution: prepare, enlarge, superres, stitch, unstretch,
        grain, finish; Dust: prepare, dust_find, dust_correct (done, total = channels), finish."""
        p = preset or {}
        ok, why = ready(needs(stage, p))
        if not ok:
            raise AI5NotReady(why)
        if stage == "sharpen":
            out, info = sharpen_ai5(img, float(p.get("stellar_amount", 0.5)), float(p.get("nonstellar_amount", 0.5)),
                                    str(p.get("stellar_correct_mode", "correct_sharpen")),
                                    bool(p.get("ai5_spike_rule", True)), use_gpu, progress, cancelled,
                                    star_colour=bool(p.get("ai5_star_colour", True)),
                                    star_light=bool(p.get("ai5_star_light", False)), status=status)
            return out, None, info
        if stage == "denoise":
            out, _, info = denoise_ai5(img, str(p.get("ai5_denoise_mode", "normal")), float(p.get("denoise_luma", 0.5)),
                                       float(p.get("denoise_color", 0.5)), float(p.get("ai5_dn_fine_luma", 1.0)),
                                       float(p.get("ai5_dn_coarse_luma", 1.0)), float(p.get("ai5_dn_fine_color", 1.0)),
                                       float(p.get("ai5_dn_coarse_color", 1.0)),
                                       float(p.get("ai5_dn_scale", DN_SCALE_DEFAULT)), float(p.get("ai5_dn_snr", 3.0)),
                                       use_gpu, progress, cancelled, status=status)
            return out, None, info
        if stage == "darkstar":
            return darkstar_ai5(img, str(p.get("processing_path", "hybrid_luma_color")), True, use_gpu, progress,
                                cancelled, status=status)
        if stage == "superres":
            out, info = superres_ai5(img, int(p.get("scale", 2)), float(p.get("ai5_sr_grain", 0.0)), use_gpu, progress,
                                     cancelled, status=status)
            return out, None, info
        strength = float(p.get("dust_strength", 1.0))
        if strength <= 0:
            return np.asarray(img, np.float32), None, "AI5 Dust and Donut Remover: strength 0, nothing corrected"
        return dust_ai5(img, strength, str(p.get("dust_correction", "divide")), True, DUST_WIDTH, use_gpu, progress,
                        cancelled, status=status)

    return _cc5_namespace(locals())


def _cc5_build_ai5_onnx():
    """From SASpro: src/setiastro/saspro/cosmicclarity_engines/ai5_onnx.py (13 definitions, copied unchanged)."""
    import os
    import sys
    import numpy as np
    disable_dml = _CC5._backend_guard.disable_dml
    dml_disabled = _CC5._backend_guard.dml_disabled
    is_device_lost_error = _CC5._backend_guard.is_device_lost_error
    np_to_torch = _CC5.runtime_torch.np_to_torch
    safe_exception_str = _CC5._backend_guard.safe_exception_str
    torch_to_np = _CC5.runtime_torch.torch_to_np

    ONNX_SET = "onnx"                      # the name of these files' set in the AI5 download list (ai5_license)

    DML = "DmlExecutionProvider"

    CPU = "CPUExecutionProvider"

    def _provider_label(name: str) -> str:
        """Siril: a provider's name for the run's info line: DIRECTML, CUDA (ONNX Runtime), OPENVINO (ONNX Runtime) ..."""
        if name == DML:
            return "DIRECTML"
        return str(name).replace("ExecutionProvider", "").upper() + " (ONNX Runtime)"

    def onnx_name(model_name: str) -> str:
        """deep_sharpen_AI5.pth -> deep_sharpen_AI5.onnx (the ONNX twin's name in the download list)."""
        return os.path.splitext(str(model_name))[0] + ".onnx"

    def _switch() -> str:
        return os.environ.get("SASPRO_AI5_ONNX", "").strip().lower()

    def _off() -> bool:
        return _switch() in ("0", "false", "no", "off")

    def wanted() -> bool:
        """Should this computer have the ONNX set? ONNX Runtime installed, with a GPU provider, and no torch GPU
        that AI5 runs on (Siril: _cc5_onnx_wanted, in place of SASpro's Windows-without-NVIDIA rule). Imports
        neither torch nor onnxruntime when torch has a GPU; otherwise asks sirilpy (cached after the first time)."""
        if _off():
            return False
        try:
            import importlib.util
            if importlib.util.find_spec("onnxruntime") is None:
                return False
        except Exception:
            return False
        if _switch() in ("1", "true", "yes", "on"):
            return True
        try:
            return _cc5_onnx_wanted()                                   # Siril
        except Exception:
            return False

    def _cuda_hidden() -> bool:
        """CUDA_VISIBLE_DEVICES is set on a computer with an NVIDIA driver. Measured 2026-12-14 (RTX 3070 Ti, ONNX
        Runtime 1.23): with a value that hides the card (-1, or an index it does not have) creating a DirectML
        session dies with an access violation, which nothing in Python can catch. So DirectML is not tried then."""
        if not os.environ.get("CUDA_VISIBLE_DEVICES", "").strip():
            return False
        try:
            nvidia_driver_present = _CC5.quick_stack_gpu.nvidia_driver_present
            return bool(nvidia_driver_present())
        except Exception:
            return False

    _ort = _get_ort                        # Siril: the script's own import of onnxruntime

    def usable(model_name: str) -> bool:
        """Is the ONNX twin of this released model on this computer, with an ONNX Runtime to run it, and not ruled
        out by the Inference backend setting (Siril: any platform; SASpro uses these files on Windows only)."""
        if _off() or _BACKEND_PREF == "torch":                        # Siril
            return False
        try:
            ai5_license = _CC5.ai5_license
            if not ai5_license.has_model(onnx_name(model_name)):
                return False
        except Exception:
            return False
        return _ort() is not None

    class OrtNet:
        """A released AI5 net as an ONNX Runtime session. Called like the PyTorch net it stands in for:
        net(x) or net(x, ctrl), x a float tensor [B, 3, h, w] with h, w <= tile; the answers are CPU float32
        tensors of x's size: (image, star layer) for a net with controls, the image alone for the others.
        backend: "DIRECTML", "CUDA (ONNX Runtime)", ... for the GPU provider the session runs on, or
        "CPU (ONNX Runtime)" when there was none or it failed during the run.
        Siril: the GPU providers are those sirilpy's ONNXHelper found working (_cc5_ort_gpu_providers), not
        DirectML alone; DirectML keeps SASpro's session settings and safeguards."""

        def __init__(self, model_name, torch, status_cb=print):
            self._torch = torch
            self._status = status_cb
            self.name = onnx_name(model_name)
            self.fell_back = ""                    # why the CPU, when a GPU provider was tried and failed
            self._gpu_name = ""                    # the GPU provider tried, for the messages
            ort = _ort()
            if ort is None:
                raise RuntimeError("ONNX Runtime is not installed")
            self._ort = ort
            self._sess = None
            gpu = [(n, o) for n, o in _cc5_ort_gpu_providers()                       # Siril
                   if n != DML or (not dml_disabled() and not _cuda_hidden())]
            if gpu:
                self._gpu_name = _provider_label(gpu[0][0])
                try:
                    self._sess = self._make(gpu)
                except Exception as e:             # no DirectX 12 card, a driver that refuses, ...
                    self._note_failure(e)
            if self._sess is None:
                self._sess = self._make([])
            self._read_shape()

        # the model's bytes are unlocked each time a session is made and never kept (Denoise is 235 MB)
        def _make(self, gpu):
            """A session on the GPU providers `gpu` ((name, options) pairs, best first), then the CPU; [] = CPU only."""
            ai5_license = _CC5.ai5_license
            ort = self._ort
            so = ort.SessionOptions()
            so.log_severity_level = 3
            so.enable_mem_pattern = False          # DirectML needs both of these
            so.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
            providers = []
            for name, opts in gpu:
                if name == DML:
                    if os.environ.get("SASPRO_AI5_DML_FUSION", "").strip().lower() not in ("1", "true", "yes", "on"):
                        so.add_session_config_entry("ep.dml.disable_graph_fusion", "1")
                    # a laptop with two cards: the fast one, never a software adapter
                    opts = {**opts, "performance_preference": "high_performance", "device_filter": "gpu"}
                providers.append((name, opts))
            providers.append((CPU, {}))
            blob = ai5_license.open_model(self.name).getvalue()
            try:
                sess = ort.InferenceSession(blob, sess_options=so, providers=providers)
            finally:
                del blob
            taken = sess.get_providers()[0] if sess.get_providers() else CPU
            if gpu and taken == CPU:
                raise RuntimeError(f"ONNX Runtime did not take the {self._gpu_name} provider")
            self.backend = (_provider_label(taken) if taken != CPU else "CPU (ONNX Runtime)")
            return sess

        def _read_shape(self):
            ins = self._sess.get_inputs()
            shape = [int(d) for d in ins[0].shape]
            if len(shape) != 4 or shape[0] != 1 or shape[1] != 3 or shape[2] != shape[3]:
                raise RuntimeError(f"{self.name}: unexpected input shape {shape}")
            self.tile = shape[2]
            self._x = ins[0].name
            self._c = ins[1].name if len(ins) > 1 else None
            self.n_ctrl = int(ins[1].shape[1]) if len(ins) > 1 else 0
            self.n_out = len(self._sess.get_outputs())
            meta = dict(self._sess.get_modelmeta().custom_metadata_map or {})
            self.meta = meta
            self.ds_head = None                    # the released Dark Star nets are the engine's own layout
            self.dn_scheme = meta.get("ai5_scheme") or None
            step = meta.get("ai5_step") or ""
            self.desc = (f"AI5 {meta.get('ai5_kind', '?')} {meta.get('ai5_release', '')}".strip()
                         + (f", step {step}" if step else "") + ", ONNX")

        def _note_failure(self, err):
            why = safe_exception_str(err).strip().splitlines()[0][:160] if safe_exception_str(err).strip() else type(err).__name__
            self.fell_back = why
            if is_device_lost_error(err) and self._gpu_name == "DIRECTML":   # the card was reset: DirectML is gone
                disable_dml("The graphics card stopped answering during Cosmic Clarity 5.", self._status)
            try:
                self._status(f"Cosmic Clarity 5: {self._gpu_name} could not run {self.name} ({why}). "
                             "Carrying on with the CPU.")
            except Exception:
                pass

        def _run(self, feed):
            try:
                return self._sess.run(None, feed)
            except Exception as e:
                if self.backend.startswith("CPU"):
                    raise
                self._note_failure(e)
                self._sess = None
                self._sess = self._make([])
                return self._sess.run(None, feed)

        def __call__(self, x, ctrl=None):
            torch = self._torch
            a = np.ascontiguousarray(torch_to_np(x.float()), dtype=np.float32)
            if a.ndim != 4 or a.shape[1] != 3:
                raise RuntimeError(f"{self.name}: expected [B, 3, h, w], got {tuple(a.shape)}")
            B, _, h, w = a.shape
            T = self.tile
            if h > T or w > T:
                raise RuntimeError(f"{self.name} takes tiles up to {T} px and was given {w} x {h}")
            if (h, w) != (T, T):
                a = np.pad(a, ((0, 0), (0, 0), (0, T - h), (0, T - w)), mode="reflect")
            c = None
            if self._c is not None:
                if ctrl is None:
                    raise RuntimeError(f"{self.name} needs its {self.n_ctrl} controls")
                c = np.ascontiguousarray(torch_to_np(ctrl.float()), dtype=np.float32).reshape(-1, self.n_ctrl)
            outs = [[] for _ in range(self.n_out)]
            for b in range(B):
                feed = {self._x: a[b:b + 1]}
                if c is not None:
                    feed[self._c] = c[min(b, c.shape[0] - 1)][None]
                for k, y in enumerate(self._run(feed)):
                    outs[k].append(y[:, :, :h, :w])
            res = [np_to_torch(np.concatenate(o, 0), torch=torch) for o in outs]
            if self._c is None:
                return res[0]
            return (res[0], res[1]) if len(res) > 1 else (res[0], None)

        # asked of a PyTorch module by code that is handed one; nothing to do here
        def eval(self):
            return self

        def to(self, *a, **k):
            return self

        def parameters(self):
            return iter(())

    def load(model_name, torch, need_tile=None, status_cb=print):
        """The ONNX twin of the released model `model_name` -> (OrtNet, description). need_tile: the tile size the
        caller will use; a file exported for smaller tiles is refused (the caller then runs the PyTorch net)."""
        net = OrtNet(model_name, torch, status_cb)
        if need_tile is not None and net.tile < int(need_tile):
            raise RuntimeError(f"{net.name} is for {net.tile} px tiles; this run needs {int(need_tile)} px")
        return net, net.desc

    def backend_label(net, dev) -> str:
        """What a net ran on, for a run's info line: CUDA / CPU for a PyTorch net, the OrtNet's own word otherwise."""
        if isinstance(net, OrtNet):
            return net.backend + (f", after {net._gpu_name} failed" if (net.fell_back and net.backend.startswith("CPU"))
                                  else "")
        return str(getattr(dev, "type", dev)).upper()

    return _cc5_namespace(locals())


def _cc5_build_ai5_spikes():
    """From SASpro: src/setiastro/saspro/cosmicclarity_engines/ai5_spikes.py (42 definitions, copied unchanged)."""
    import numpy as np
    import cv2
    from scipy.ndimage import median_filter

    SNR_LO, SNR_HI = 5.0, 12.0

    HALF_FLAT, HALF_OUT = 5.0, 10.0          # the mask across the arm: 1 inside +-5 px, to 0 at +-10 px

    MAX_STARS = 30                            # per megapixel ...

    MAX_STARS_FRAME = 600                     # ... and in all

    SIDE_DEG = (-20.0, -12.0, 12.0, 20.0)     # the comparison lines beside an arm

    NEAR_MIN = 2.0                            # an arm counts when its first 40 px stand this many sigma per pixel over them

    PEAK_MADS = 6.0                           # ... and this many times the angle-to-angle spread of that measure

    NEAR_ROUGH = 2.5                          # ... and this many times the spread among the four side lines

    PAIR_RATIO = 3.0                          # the two arms of one vane: within this factor of each other

    VANE_TOL = 5.0                            # vanes at 90 deg (two) or 60 deg (three) to each other, within this

    PAIR_TOL = 8                              # ... and 180 deg apart within this many half-degrees (a star centre 2 px off

    R_MAX = 600

    def _lum(a):
        a = np.asarray(a, np.float32)
        return a if a.ndim == 2 else np.ascontiguousarray(a.mean(axis=2))

    def _sigma(L):
        d = (L[:, 1:] - L[:, :-1])[::2, ::2]
        return float(1.4826 * np.median(np.abs(d - np.median(d))) / np.sqrt(2.0)) or 1e-9

    def _strip(a, cy, cx, ang, r0, r1, half):
        rr = np.arange(r0, r1 + 1, dtype=np.float32)
        tt = np.arange(-half, half + 1, dtype=np.float32)
        c, s = np.cos(np.radians(ang)), np.sin(np.radians(ang))
        mx = cx + rr[None, :] * c - tt[:, None] * s
        my = cy + rr[None, :] * s + tt[:, None] * c
        return cv2.remap(a, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def _excess(L, cy, cx, ang, r0, r1, half):
        S = _strip(L, cy, cx, ang, r0, r1, half)
        flank = np.median(np.concatenate([S[:5], S[-5:]], axis=0), axis=0)
        return S[half - 1:half + 2].mean(axis=0) - flank

    def find_stars(L, sig, max_stars=None):
        """Bright stars that could carry long spikes: local maxima of the lightly smoothed frame, far above the noise
        (300 sigma; on a stretched picture, where a clipped star is only ~50 sigma, half way to the brightest pixel),
        the most light first. -> [(y, x, peak above the frame's median in sigma, core radius px)], median"""
        if max_stars is None:
            max_stars = int(np.clip(MAX_STARS * L.size / 1.0e6, MAX_STARS, MAX_STARS_FRAME))
        g = cv2.GaussianBlur(L, (0, 0), 2.0)
        med = float(np.median(L[::4, ::4]))
        top = float(np.percentile(g[::2, ::2], 99.999)) - med
        pk = cv2.dilate(g, np.ones((41, 41), np.uint8))
        ys, xs = np.nonzero((g == pk) & (g - med > min(300.0 * sig, 0.5 * top)))
        if ys.size == 0:
            return [], med
        # rank by the light inside 31 px, not by the peak: clipped stars all have the same peak
        flux = cv2.boxFilter(L, -1, (31, 31), normalize=False, borderType=cv2.BORDER_REPLICATE)[ys, xs]
        order = np.argsort(-flux)[:max_stars * 3]
        out = []
        for i in order:
            y, x = int(ys[i]), int(xs[i])
            if min(y, x, L.shape[0] - y, L.shape[1] - x) < 12:
                continue
            if any(abs(y - q[0]) + abs(x - q[1]) < 2.0 * q[3] + 20 for q in out):
                continue                                     # another maximum on the flat top of a star already listed
            # core radius: where a row cut drops under half the (smoothed) peak
            h = 0.5 * (g[y, x] - med)
            row = g[y, max(0, x - 80):x + 81] - med
            core = max(2.0, 0.5 * float((row > h).sum()))
            out.append((y, x, float((g[y, x] - med) / sig), core))
            if len(out) >= max_stars:
                break
        return out, med

    def centre(L, y, x, core, med):
        """Centre of a (possibly clipped) star: the centroid of its light inside max(14, 2 x core) px, iterated."""
        rad = int(max(14, 2.0 * core)); cy, cx = float(y), float(x)
        for _ in range(5):
            ya, yb = int(max(0, cy - rad - 2)), int(min(L.shape[0], cy + rad + 3))
            xa, xb = int(max(0, cx - rad - 2)), int(min(L.shape[1], cx + rad + 3))
            yy, xx = np.mgrid[ya:yb, xa:xb].astype(np.float32)
            w = np.where(np.hypot(yy - cy, xx - cx) < rad, np.clip(L[ya:yb, xa:xb] - med, 0, None), 0)
            t = float(w.sum())
            if t <= 0:
                break
            cy, cx = float((w * yy).sum() / t), float((w * xx).sum() / t)
        return cy, cx

    def line_excess(L, cy, cx, ang, r0, r1, sig, half=12):
        """How much brighter the line at this angle is than its flanks, per pixel, in sigma: the median along the arm
        (so a star sitting on it does not count) of (centre 3 px - flanks at 8..12 px)."""
        S = _strip(L, cy, cx, ang, r0, r1, half)
        crest = S[half - 1:half + 2].mean(axis=0)
        flank = np.concatenate([S[:5], S[-5:]], axis=0).mean(axis=0)
        return float(np.median(crest - flank) / sig)

    def arm_profile(L, cy, cx, core, sig):
        """-> (angles deg at 0.5 steps, line excess in sigma per pixel, ring start px)."""
        ra = int(max(18, 2.5 * core)); rb = ra + 60
        lim = int(min(cx, cy, L.shape[1] - 1 - cx, L.shape[0] - 1 - cy)) - 14
        rb = min(rb, lim)
        ang = np.arange(720) * 0.5
        if rb - ra < 25:
            return ang, np.zeros(720, np.float32), ra
        z = np.array([line_excess(L, cy, cx, float(t), ra, rb, sig) for t in ang], np.float32)
        return ang, z, ra

    def find_arms(L, stars, med, sig, notes=None):
        """The frame's spike angles, from one of its brightest stars. A spider throws a CROSS: every vane a pair of
        opposite arms, and at least two vanes. So an arm counts only as one of a pair of peaks 180 deg apart (each
        >= 3 sigma per pixel over its flanks and over the star's round skirt, within a factor PAIR_RATIO of each other),
        and a star gives the angles only when it has two such pairs at right angles or three at 60 deg (the two usual
        spiders); other lines through the star are left out. Nebula edges and filaments beside a star give single
        lines, not a cross. -> sorted angles deg ([] = no spikes: the rule then changes nothing)."""
        for (y, x, snr, core) in stars[:6]:
            cy, cx = centre(L, y, x, core, med)
            ang, z, ra = arm_profile(L, cy, cx, core, sig)
            # a round skirt is brighter on any radial line than 8 - 12 px to its side: that part is the same at every
            # angle, an arm is not
            z = z - float(np.median(z))
            n = len(ang)
            # in bright nebula every line through the star differs from its flanks by many sigma of the pixel noise: an
            # arm must also stand well over how much this measure varies from angle to angle round this star
            floor = max(3.0, PEAK_MADS * 1.4826 * float(np.median(np.abs(z))))
            pk = [i for i in range(n) if z[i] > floor and z[i] == max(z[(i + d) % n] for d in range(-8, 9))]
            pairs, used = [], set()
            for i in sorted(pk, key=lambda q: -z[q]):
                if i in used:
                    continue
                opp = [j for j in pk if j not in used and j != i and abs(((j - i - n // 2 + n // 2) % n) - n // 2) <= PAIR_TOL]
                if not opp:
                    continue
                j = max(opp, key=lambda q: z[q])
                if max(z[i], z[j]) > PAIR_RATIO * min(z[i], z[j]):
                    continue
                used.update((i, j)); pairs.append((i, j))
            # the vanes of a spider: two at right angles (four arms) or three at 60 deg (six arms); the direction of a vane
            # is the mean of its two arms, which a small error in the star's centre does not turn
            def vane(pr):
                a, b = float(ang[pr[0]]), float(ang[pr[1]])
                return (a + ((b - 180.0 - a + 180.0) % 360.0 - 180.0) / 2.0) % 180.0
            sep = lambda p, q: min(abs(p - q), 180.0 - abs(p - q))
            d = [vane(pr) for pr in pairs]
            w = [float(z[i] + z[j]) for i, j in pairs]
            best, score = None, 0.0
            for i in range(len(pairs)):
                for j in range(i + 1, len(pairs)):
                    if abs(sep(d[i], d[j]) - 90.0) <= VANE_TOL and w[i] + w[j] > score:
                        best, score = (i, j), w[i] + w[j]
                    for k in range(j + 1, len(pairs)):
                        if (max(abs(sep(d[i], d[j]) - 60.0), abs(sep(d[j], d[k]) - 60.0), abs(sep(d[i], d[k]) - 60.0)) <= VANE_TOL
                                and w[i] + w[j] + w[k] > score):
                            best, score = (i, j, k), w[i] + w[j] + w[k]
            if best is not None:
                arms = sorted(float(ang[q]) for b in best for q in pairs[b])
                if notes is not None:
                    notes.append(f"spike angles {', '.join('%.1f' % a for a in arms)} deg from the star at y {cy:.0f}, x {cx:.0f} "
                                 f"({snr:.0f} sigma)")
                return arms
        return []

    def fit_arm(L, cy, cx, ang, r0, r1, sig, half=14):
        """One arm laid flat, re-aimed on its own bright part: the crest's position where the arm is over 6 sigma per
        pixel, fitted with a straight line; the strip is then cut again along that line.
        -> (strip, flank, cy, cx, ang) or None when there is no arm."""
        S = _strip(L, cy, cx, ang, r0, r1, half)
        flank = np.median(np.concatenate([S[:5], S[-5:]], axis=0), axis=0)
        Sb = cv2.blur(S - flank[None], (9, 1), borderType=cv2.BORDER_REPLICATE)
        core = Sb[half - 6:half + 7]
        i = np.argmax(core, axis=0)
        top = core[i, np.arange(core.shape[1])]
        good = np.nonzero(top > 6.0 * sig)[0]
        if good.size >= 12:
            rr = (r0 + good).astype(np.float32); pos = (i[good] - 6).astype(np.float32)
            k = np.polyfit(rr, pos, 1)
            res = pos - np.polyval(k, rr)
            ok = np.abs(res) <= max(1.5, 2.5 * float(np.std(res)))
            if ok.sum() >= 10:
                k = np.polyfit(rr[ok], pos[ok], 1)
            if abs(k[0]) < 0.08 and abs(k[1]) < 8.0:              # under 4.6 deg and 8 px: a correction, not a new line
                c, s = np.cos(np.radians(ang)), np.sin(np.radians(ang))
                cx, cy = cx - k[1] * s, cy + k[1] * c
                ang = ang + float(np.degrees(np.arctan(k[0])))
                S = _strip(L, cy, cx, ang, r0, r1, half)
                flank = np.median(np.concatenate([S[:5], S[-5:]], axis=0), axis=0)
        return S, flank, cy, cx, ang

    FADE_IN = 8                               # px: the mask's soft inner end

    SKIRT_DEG = (-32.0, -22.0, 22.0, 32.0)    # the lines the skirt is read on: clear of the arm's own width from r0 on

    def _skirt_diff(E, y, x, a, r0, r1):
        """(input - net) at each radius r0..r1 from the star, on the four side lines beside the arm (median of four, 3 px
        wide, smoothed along the radius): what the net did to the star's round skirt where there is no spike."""
        planes = [E] if E.ndim == 2 else [E[..., c] for c in range(E.shape[2])]
        res = []
        for P in planes:
            P = np.ascontiguousarray(P, np.float32)
            lines = np.stack([_strip(P, y, x, a + d, r0, r1, 1).mean(axis=0) for d in SKIRT_DEG])
            d = np.median(lines, axis=0).astype(np.float32)
            res.append(cv2.blur(d[None], (15, 1), borderType=cv2.BORDER_REPLICATE)[0])
        return res

    def guard(inp, out, snr_lo=SNR_LO, snr_hi=SNR_HI, notes=None, skirt=True, fade_in=FADE_IN):
        inp = np.asarray(inp, np.float32); out = np.asarray(out, np.float32)
        L = _lum(inp)
        H, W = L.shape
        M = np.zeros((H, W), np.float32)
        E = inp - out
        Dm = np.zeros(out.shape, np.float32)
        sig = _sigma(L)
        stars, med = find_stars(L, sig)
        if notes is None:
            notes = []
        if not stars:
            notes.append("no bright star"); return out, M, notes
        arms = find_arms(L, stars, med, sig, notes)
        if not arms:
            notes.append("no spike arms on the brightest stars"); return out, M, notes
        half = 14
        n_arm = 0
        opposite = [min(range(len(arms)), key=lambda j: abs(((arms[j] - a - 180.0 + 180.0) % 360.0) - 180.0)) for a in arms]
        for (y0_, x0_, snr, core) in stars:
            r0 = int(max(18, 2.5 * core))
            yc, xc = centre(L, y0_, x0_, core, med)
            got = []                                         # per arm: None = cannot be measured here, else its pieces
            for a in arms:
                y, x = yc, xc
                c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
                # how far the arm can run inside the frame
                lim = []
                if c > 1e-6: lim.append((W - 2 - x) / c)
                if c < -1e-6: lim.append((1 - x) / c)
                if s > 1e-6: lim.append((H - 2 - y) / s)
                if s < -1e-6: lim.append((1 - y) / s)
                r1 = int(min(R_MAX, min(lim) if lim else R_MAX))
                if r1 - r0 < 30:
                    got.append(None); continue
                S, flank, y, x, a = fit_arm(L, y, x, a, r0, r1, sig, half)
                ex = S[half - 1:half + 2].mean(axis=0) - flank
                # the same measure on four lines beside the arm: what the star's round skirt and the nebula give with no
                # spike there (median of four, so a star or another arm on one of them does not count)
                side = np.stack([_excess(L, y, x, a + d, r0, r1, half) for d in SIDE_DEG])
                ex = (ex - np.median(side, axis=0)).astype(np.float32)
                # how much the four side lines differ among themselves over the same 40 px: in nebula that is the scale an
                # arm has to beat, not the pixel noise
                sm = np.median(side[:, :40], axis=1)
                got.append((S, flank, y, x, a, ex, float(np.median(ex[:40])) / sig, float(sm.max() - sm.min()) / sig))
            for k, g in enumerate(got):
                if g is None:
                    continue
                S, flank, y, x, a, ex, near, rough = g
                # this star shows the arm: a real line over its first 40 px, and the vane's other arm too (when the frame
                # holds it)
                if near < max(NEAR_MIN, NEAR_ROUGH * rough):
                    continue
                o = got[opposite[k]]
                if o is not None and o[6] < 0.5 * NEAR_MIN:
                    continue
                c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
                amp = cv2.blur(ex[None], (21, 1), borderType=cv2.BORDER_REPLICATE)[0] / sig
                # the arm ends where its light, averaged over 41 px along it, stays under 0.7 sigma per pixel
                far = cv2.blur(ex[None], (41, 1), borderType=cv2.BORDER_REPLICATE)[0] / sig
                alive = far > 0.7
                if not alive[:20].any():
                    continue
                dead = np.nonzero(~alive)[0]
                end = int(dead[0]) if dead.size else len(alive)
                if end < 25:
                    continue
                q = np.clip((snr_hi - amp) / (snr_hi - snr_lo), 0.0, 1.0)
                q = np.maximum.accumulate(q)                 # once faint, faint all the way out
                q[end:] = 0.0
                if fade_in and end > fade_in:                # ... and in over the first px: no hard inner edge
                    q[:fade_in] *= np.linspace(0.0, 1.0, fade_in, dtype=np.float32)
                if end < len(q):                             # fade the mask out over the last 15 px
                    k0 = max(0, end - 15)
                    q[k0:end] *= np.linspace(1.0, 0.0, end - k0, dtype=np.float32)
                if q.max() <= 0:
                    continue
                # stars sitting on the arm keep the net's result: compact light above the arm's own smooth run
                sm = cv2.blur(S, (31, 1), borderType=cv2.BORDER_REPLICATE)
                blob = ((S - sm) > np.maximum(8.0 * sig, 1.0 * np.abs(sm - flank[None]))).astype(np.uint8)
                blob = cv2.dilate(blob, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
                keep = 1.0 - cv2.GaussianBlur(blob.astype(np.float32), (0, 0), 2.0)
                # paint: every pixel of the arm's box takes q(r) x w(t) x keep(t, r)
                x0, x1 = sorted((x + r0 * c, x + (r0 + end) * c)); y0, y1 = sorted((y + r0 * s, y + (r0 + end) * s))
                xa, xb = int(max(0, x0 - half)), int(min(W, x1 + half + 1)); ya, yb = int(max(0, y0 - half)), int(min(H, y1 + half + 1))
                if xb <= xa or yb <= ya:
                    continue
                dx = (np.arange(xa, xb, dtype=np.float32) - x)[None, :]; dy = (np.arange(ya, yb, dtype=np.float32) - y)[:, None]
                r = dx * c + dy * s; t = -dx * s + dy * c
                inside = (r >= r0) & (r <= r0 + end - 1) & (np.abs(t) <= half)
                w = np.clip((HALF_OUT - np.abs(t)) / (HALF_OUT - HALF_FLAT), 0.0, 1.0)
                w = w * w * (3 - 2 * w)
                mapx = (r - r0).astype(np.float32); mapy = (t + half).astype(np.float32)
                qq = cv2.remap((q[None] * keep).astype(np.float32), mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
                m = np.where(inside, qq * w, 0.0).astype(np.float32)
                if skirt:                                    # the net's own skirt under the arm (see _skirt_diff)
                    n = S.shape[1]
                    rho = np.sqrt(dx * dx + dy * dy) - r0
                    top = m > M[ya:yb, xa:xb]
                    for ci, d in enumerate(_skirt_diff(E, y, x, a, r0, r0 + n - 1)):
                        dmap = np.interp(rho.ravel(), np.arange(n, dtype=np.float32), d).reshape(rho.shape).astype(np.float32)
                        box = Dm[ya:yb, xa:xb] if Dm.ndim == 2 else Dm[ya:yb, xa:xb, ci]
                        box[top] = dmap[top]
                M[ya:yb, xa:xb] = np.maximum(M[ya:yb, xa:xb], m)
                n_arm += 1
        notes.append(f"{n_arm} arm(s) kept on {len(stars)} bright star(s); {100.0 * float((M > 0.5).mean()):.2f} % of the frame given back")
        Mc = M if out.ndim == 2 else M[..., None]
        return (out * (1.0 - Mc) + (inp - Dm) * Mc).astype(np.float32), M, notes

    DS_FIND_HALF = 14          # the finder's strip: as spike_guard.guard (its tests were screened at this)

    DS_HALF = 31               # the strip across the arm in the starless image (v6: wide enough to read the texture beside it)

    DS_FLANK = (12, 17)        # where the level beside the arm is read, on each side

    DS_T_FLAT, DS_T_OUT = 8.0, 11.0

    DS_RUN = 41                # px along the arm: what a ridge must outlast

    DS_EXTRA = 60              # px past where the arm ends in the image with stars

    DS_R_START = 12            # from this far out (or 1.5 x the star's core)

    DS_CEN = 3                 # v6: the leftover sits ON the arm: its strength is read within +-3 px of it,

    DS_SHOULDER = (6, 9)       # it is narrow: 6 - 9 px out it has fallen to under half (a halo or a nebula ridge has not),

    DS_REF_T = (21, 28)        # it beats the same 7-row reading beside the arm, both sides (the nebula's own texture),

    DS_CEN_NOISE = 4.0         # by this many sigma of those readings,

    DS_MIN_RUN, DS_GAP = 80, 20   # and it runs this far along the arm (gaps up to DS_GAP px closed)

    DS_WEAK_NOISE, DS_WEAK_PEAK = 1.5, 0.25   # v7: once such a line is found on an arm, its fainter ends go with it

    def _long_runs(g, min_run, gap):
        """Boolean 1-D: gaps up to `gap` closed, then only runs of at least `min_run` kept."""
        g = np.asarray(g, bool).copy(); n = g.size
        idx = np.nonzero(g)[0]
        if idx.size == 0:
            return g
        for i0, i1 in zip(idx[:-1], idx[1:]):
            if 1 < i1 - i0 <= gap + 1:
                g[i0:i1] = True
        out = np.zeros(n, bool)
        e = np.diff(np.concatenate([[0], g.astype(np.int8), [0]]))
        for b0, b1 in zip(np.nonzero(e == 1)[0], np.nonzero(e == -1)[0]):
            if b1 - b0 >= min_run:
                out[b0:b1] = True
        return out

    def _ds_read(St, tt, fl):
        """One strip across an arm of the starless image -> (d, model, gate).
        d: the strip minus the level beside the arm, a straight line across it from the left flank to the right one (v3:
           one level for both sides read a nebula gradient across the arm as light on its brighter side).
        model: d's running median along the arm, never negative: only light that runs along the arm.
        gate: where along the arm that light is a leftover of the spike.
           v6 (12-14): v4 took the largest value within +-8 px and tested it against the flank rows. On the Soul (nebula
           everywhere) that took as much light from a starless image SHIFTED against the stars, where no arm has a
           leftover, as from the real one. A leftover is ON the arm, narrow, and long; the nebula's texture along an arm
           is none of the three as a rule.
           v7: the line's fainter ends (through the dialog, v6 took the bright 90 px of a 160 px line and left the rest).
           A weaker reading counts only where it joins a line that passed the full test."""
        bl, br = np.median(St[fl & (tt < 0)], axis=0), np.median(St[fl & (tt > 0)], axis=0)
        tc = 0.5 * (DS_FLANK[0] + DS_FLANK[1])
        d = St - (bl[None] + (br - bl)[None] * ((tt[:, None] + tc) / (2.0 * tc)))
        raw = median_filter(d, size=(1, DS_RUN), mode="nearest")
        model = np.clip(raw, 0.0, None)
        cen = raw[np.abs(tt) <= DS_CEN].mean(axis=0)
        sh = raw[(np.abs(tt) >= DS_SHOULDER[0]) & (np.abs(tt) <= DS_SHOULDER[1])].mean(axis=0)
        refs = np.stack([raw[np.abs(tt - t0) <= DS_CEN].mean(axis=0) for t0 in (-DS_REF_T[1], -DS_REF_T[0], DS_REF_T[0], DS_REF_T[1])])
        ns = 1.4826 * float(np.median(np.abs(refs - np.median(refs)))) + 1e-12
        gate = (cen > DS_CEN_NOISE * ns) & (cen - sh > 0.5 * cen) & (cen > refs.max(axis=0))
        gate = _long_runs(gate, DS_MIN_RUN, DS_GAP)
        if gate.any():
            weak = _long_runs((cen > DS_WEAK_NOISE * ns) & (cen - sh > DS_WEAK_PEAK * cen), 1, DS_GAP)
            e = np.diff(np.concatenate([[0], weak.astype(np.int8), [0]]))
            for b0, b1 in zip(np.nonzero(e == 1)[0], np.nonzero(e == -1)[0]):
                if gate[b0:b1].any():
                    gate[b0:b1] = True
        return d, model, gate

    def clean_darkstar(with_stars, starless, notes=None):
        notes = [] if notes is None else notes
        a = np.asarray(with_stars, np.float32); s = np.asarray(starless, np.float32)
        shape = s.shape
        a2 = a.reshape(a.shape[0], a.shape[1], -1); s2 = s.reshape(s.shape[0], s.shape[1], -1).copy()
        L = _lum(a2 if a2.shape[2] > 1 else a2[..., 0])
        H, W = L.shape
        M = np.zeros((H, W), np.float32)
        sig = _sigma(L)
        stars, med = find_stars(L, sig)
        if not stars:
            notes.append("no bright star"); return s, M, notes
        arms = find_arms(L, stars, med, sig, notes)
        if not arms:
            notes.append("no spike arms on the brightest stars"); return s, M, notes
        opposite = [min(range(len(arms)), key=lambda j: abs(((arms[j] - x - 180.0 + 180.0) % 360.0) - 180.0)) for x in arms]
        tt = np.arange(-DS_HALF, DS_HALF + 1, dtype=np.float32)
        fl = (np.abs(tt) >= DS_FLANK[0]) & (np.abs(tt) <= DS_FLANK[1])
        wt = np.clip((DS_T_OUT - np.abs(tt)) / (DS_T_OUT - DS_T_FLAT), 0.0, 1.0)
        wt = (wt * wt * (3 - 2 * wt)).astype(np.float32)
        n_arm, took = 0, 0.0
        for (y0_, x0_, snr, core) in stars:
            r0g = int(max(18, 2.5 * core))                   # where the finder measures (as spike_guard.guard)
            yc, xc = centre(L, y0_, x0_, core, med)
            got = []
            for ang in arms:
                c, sn = np.cos(np.radians(ang)), np.sin(np.radians(ang))
                lim = []
                if c > 1e-6: lim.append((W - 2 - xc) / c)
                if c < -1e-6: lim.append((1 - xc) / c)
                if sn > 1e-6: lim.append((H - 2 - yc) / sn)
                if sn < -1e-6: lim.append((1 - yc) / sn)
                r1 = int(min(R_MAX, min(lim) if lim else R_MAX))
                if r1 - r0g < 30:
                    got.append(None); continue
                S, flank, y, x, a_ = fit_arm(L, yc, xc, ang, r0g, r1, sig, DS_FIND_HALF)
                ex = S[DS_FIND_HALF - 1:DS_FIND_HALF + 2].mean(axis=0) - flank
                side = np.stack([_excess(L, y, x, a_ + d, r0g, r1, DS_FIND_HALF) for d in SIDE_DEG])
                ex = (ex - np.median(side, axis=0)).astype(np.float32)
                smd = np.median(side[:, :40], axis=1)
                got.append((y, x, a_, ex, float(np.median(ex[:40])) / sig, float(smd.max() - smd.min()) / sig, r1))
            for k, g in enumerate(got):
                if g is None:
                    continue
                y, x, a_, ex, near, rough, r1 = g
                if near < max(NEAR_MIN, NEAR_ROUGH * rough):
                    continue
                o = got[opposite[k]]
                if o is not None and o[4] < 0.5 * NEAR_MIN:
                    continue
                far = cv2.blur(ex[None], (41, 1), borderType=cv2.BORDER_REPLICATE)[0] / sig
                dead = np.nonzero(~(far > 0.7))[0]
                end = int(dead[0]) if dead.size else len(far)
                if end < 25:
                    continue
                ra = int(max(DS_R_START, 1.5 * core)); rb = int(min(r1, r0g + end + DS_EXTRA))
                if rb - ra < DS_RUN:
                    continue
                c, sn = np.cos(np.radians(a_)), np.sin(np.radians(a_))
                xs = sorted((x + ra * c, x + rb * c)); ys = sorted((y + ra * sn, y + rb * sn))
                xa, xb = int(max(0, xs[0] - DS_HALF)), int(min(W, xs[1] + DS_HALF + 1)); ya, yb = int(max(0, ys[0] - DS_HALF)), int(min(H, ys[1] + DS_HALF + 1))
                if xb <= xa or yb <= ya:
                    continue
                dx = (np.arange(xa, xb, dtype=np.float32) - x)[None, :]; dy = (np.arange(ya, yb, dtype=np.float32) - y)[:, None]
                r = dx * c + dy * sn; t = -dx * sn + dy * c
                inside = (r >= ra) & (r <= rb) & (np.abs(t) <= DS_HALF)
                mapx = (r - ra).astype(np.float32); mapy = (t + DS_HALF).astype(np.float32)
                fade = np.ones(rb - ra + 1, np.float32)       # in over the first 8 px, out over the last 20
                fade[:8] = np.linspace(0.0, 1.0, 8); fade[-20:] = np.minimum(fade[-20:], np.linspace(1.0, 0.0, 20))
                used = False
                nch = s2.shape[2]
                strips = [_strip(np.ascontiguousarray(s2[..., ch]), y, x, a_, ra, rb, DS_HALF) for ch in range(nch)]   # (2 DS_HALF + 1, n)
                gate_all = None
                if nch > 1:
                    # v8: colour. One decision for the three channels, read from their mean: on NGC 660 RGB the line is
                    # there after Dark Star but too faint in any one channel to pass the test on its own.
                    gate_all = _ds_read(np.mean(strips, axis=0), tt, fl)[2]
                    if not gate_all.any():
                        continue
                for ch in range(nch):
                    d, model, gate = _ds_read(strips[ch], tt, fl)
                    if gate_all is not None:
                        gate = gate_all
                    # v2: the leftover line is not perfectly straight, and taking the model out pixel for pixel left a
                    # dotted trace (too much where the line had stepped aside, too little where it had gone). So: how
                    # strong the line is at each distance (amp), and then every pixel within the band gives up what it
                    # has above the level beside the arm, up to that much. Never below that level, never more than the
                    # line.
                    amp = model[np.abs(tt) <= DS_T_FLAT].max(axis=0)
                    amp = np.where(gate, amp, 0.0).astype(np.float32)
                    amp = cv2.blur(amp[None], (9, 1), borderType=cv2.BORDER_REPLICATE)[0]
                    # ... but only where the line stands clear of the PIXEL grain (a denoised image). In a grainy image
                    # that would skim the grain's bright half off along the arm; there the smooth model itself is taken
                    # (v4), which leaves the grain as it is.
                    npx = 1.4826 * float(np.median(np.abs(d[fl] - np.median(d[fl])))) + 1e-12
                    follow = (amp > 2.0 * npx)[None]
                    ridge = np.where(follow, np.clip(np.minimum(amp[None], d), 0.0, None), np.where(amp[None] > 0, model, 0.0))
                    ridge = ridge * wt[:, None] * fade[None]
                    if float(ridge.max()) <= 0:
                        continue
                    back = cv2.remap(ridge.astype(np.float32), mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
                    back = np.where(inside, back, 0.0).astype(np.float32)
                    s2[ya:yb, xa:xb, ch] -= back
                    took += float(back.sum()); used = True
                    M[ya:yb, xa:xb] = np.maximum(M[ya:yb, xa:xb], (back > 0.25 * sig).astype(np.float32))
                n_arm += int(used)
        notes.append(f"{n_arm} arm(s) cleaned on {len(stars)} bright star(s); {100.0 * float(M.mean()):.3f} % of the frame touched")
        # (v5) light is only ever taken, and never to below zero unless the pixel was there already; no clip of the frame
        s0 = s.reshape(s2.shape)
        return np.maximum(s2, np.minimum(s0, 0.0)).reshape(shape).astype(np.float32), M, notes

    return _cc5_namespace(locals())


def _cc5_build_ai5_star_colour():
    """From SASpro: src/setiastro/saspro/cosmicclarity_engines/ai5_star_colour.py (26 definitions, copied unchanged)."""
    import os
    from concurrent.futures import ThreadPoolExecutor, as_completed
    import numpy as np
    import cv2

    THR = 0.004                    # the star layer's own mask threshold (the net's units)

    GROW = 2                       # px the star mask is grown by

    GROW_ALONE = 6                 # px, when only the output's star layer is known (no Correct pass): the given star is wider

    SNR_LO, SNR_HI = 5.0, 12.0     # the star's summed light in its own noise: no rule below, all of it above

    AGREE_LO, AGREE_HI = 0.04, 0.12  # share of the star's light that changes channel between two backgrounds: all / none

    SIG_L = 1.5                    # px, a faint pixel's given colour is read from this neighbourhood

    LOC_LO, LOC_HI = 4.0, 10.0     # that neighbourhood's light in its own noise: below, the star's colour is used instead

    PIX_LO, PIX_HI = 6.0, 14.0     # a pixel's own light in pixel noise: above, its colour is read from the pixel alone

    IN_LO, IN_HI = 0.5, 0.8        # light=True: a star whose brightest given pixel is above IN_HI is left to the net

    SEED_K, SEED_REL = 6.0, 0.15   # a neighbour is its own star when it stands this far (noise; share of the level) above its surroundings

    BLOCK, MARGIN = 2048, 256      # a large frame is done in blocks of BLOCK px, each seen with MARGIN px around it

    MAX_WORKERS = 4                # blocks at once on any computer ...

    MAX_WORKERS_FAST = 12          # ... and up to this many where the cores and the free memory are there

    BLOCK_BYTES = 2 * 1024 ** 3    # free memory counted per extra block at once (one block peaks near 1 GB)

    def _smoothstep(x, lo, hi):
        t = np.clip((x - lo) / (hi - lo), 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)

    def _blur(a, s):
        return cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REFLECT)

    def _bg_interp(img, mask, scales=(4.0, 12.0, 36.0, 108.0)):
        """The image's smooth level with the masked pixels interpolated from the unmasked ones around them
        (normalised convolution; a coarser scale only where the finer one has too few real pixels)."""
        v = (~mask).astype(np.float32)
        H, W = mask.shape
        out = np.zeros(img.shape, np.float32)
        wsum = np.zeros((H, W), np.float32)
        est = None
        for s in scales:
            f = max(1, int(round(s / 3.0)))
            if f > 1:
                num = _blur(cv2.resize(img * v[..., None], None, fx=1.0 / f, fy=1.0 / f, interpolation=cv2.INTER_AREA), s / f)
                den = _blur(cv2.resize(v, None, fx=1.0 / f, fy=1.0 / f, interpolation=cv2.INTER_AREA), s / f)
                num = cv2.resize(num, (W, H), interpolation=cv2.INTER_LINEAR)
                den = cv2.resize(den, (W, H), interpolation=cv2.INTER_LINEAR)
            else:
                num = _blur(img * v[..., None], s)
                den = _blur(v, s)
            est = num / np.maximum(den, 1e-6)[..., None]
            add = _smoothstep(den, 0.15, 0.45) * (1.0 - wsum)
            out += est * add[..., None]
            wsum += add
        out += est * (1.0 - wsum)[..., None]
        return out

    def _bg_median(img, factors=(4, 8, 16)):
        """Another background: the lowest of three running medians (20, 40 and 80 px windows). No mask."""
        H, W = img.shape[:2]
        best = None
        for f in factors:
            small = cv2.resize(img, None, fx=1.0 / f, fy=1.0 / f, interpolation=cv2.INTER_AREA)
            med = np.dstack([cv2.medianBlur(np.ascontiguousarray(small[..., c]), 5) for c in range(img.shape[2])])
            med = cv2.resize(_blur(med, 1.0), (W, H), interpolation=cv2.INTER_LINEAR)
            best = med if best is None else np.minimum(best, med)
        return best

    def _shares(e):
        """Each channel's share of the light (negative light counts as none). Always sums to 1."""
        c = np.clip(e, 0.0, None)
        t = c.sum(-1, keepdims=True)
        return np.where(t > 0, c / np.maximum(t, 1e-30), 1.0 / e.shape[-1])

    def _star_cells(mask, d, sig_s):
        """One label per star: each patch of the mask, split between the stars in it (nearest star centre).
        d: the given star light, smoothed. -> (labels HW int32, 0 = not a star; count including 0)."""
        opened = cv2.morphologyEx(d, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
        top = d - opened
        seeds = mask & (d >= cv2.dilate(d, np.ones((5, 5), np.uint8))) & (top > SEED_K * sig_s) & (top > SEED_REL * d)
        _, comp = cv2.connectedComponents(mask.astype(np.uint8), connectivity=8)
        if seeds.any():
            _, vor = cv2.distanceTransformWithLabels((~seeds).astype(np.uint8), cv2.DIST_L2, 3,
                                                     labelType=cv2.DIST_LABEL_CCOMP)
        else:
            vor = np.zeros(mask.shape, np.int32)
        key = comp[mask].astype(np.int64) * (int(vor.max()) + 1) + vor[mask]
        uniq, inv = np.unique(key, return_inverse=True)
        lab = np.zeros(mask.shape, np.int32)
        lab[mask] = inv.astype(np.int32) + 1
        return lab, len(uniq) + 1

    def _sums(l, v, n):
        """Per-star sums of the rows of v (N or N x 3)."""
        if v.ndim == 1:
            return np.bincount(l, weights=v.astype(np.float64), minlength=n)
        return np.stack([np.bincount(l, weights=v[:, c].astype(np.float64), minlength=n) for c in range(v.shape[1])], 1)

    def _maxs(l, v, n):
        """Per-star maximum of v (N)."""
        order = np.argsort(l, kind="stable")
        ls = l[order]
        starts = np.flatnonzero(np.r_[True, ls[1:] != ls[:-1]])
        res = np.zeros(n, v.dtype)
        res[ls[starts]] = np.maximum.reduceat(v[order], starts)
        return res

    def _block(given, out, head, head_given, inner=None, light=False):
        """One block. inner = (y0, y1, x0, x1): the part of it that is kept (stars are counted there only).
        -> (result, or None when nothing changes; (stars, kept, too faint, uncertain background, light held))"""
        none = (None, (0, 0, 0, 0, 0))
        star = head > THR
        grow = GROW_ALONE
        if head_given is not None:
            star = star | (head_given > THR)
            grow = GROW
        if not star.any():
            return none
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1))
        mask = cv2.dilate(star.astype(np.uint8), k) > 0
        m = mask.astype(np.float32)
        Bg = _bg_interp(given, mask)
        eg = given - Bg
        Eg = eg.sum(-1)
        hp = (Eg - _blur(Eg, 2.0))[~mask]
        if hp.size < 100:                                          # no sky to measure the noise on
            return none
        sig = float(1.4826 * np.median(np.abs(hp - np.median(hp)))) / 0.93       # pixel noise of R + G + B
        if not sig > 0:
            return none
        lab, n = _star_cells(mask, _blur(Eg, 1.5), sig / (2.0 * np.sqrt(np.pi) * 1.5))
        idx = np.flatnonzero(mask.ravel())                         # everything below: the mask's pixels only
        l = lab.ravel()[idx]
        eg_m = eg.reshape(-1, 3)[idx]
        em_m = given.reshape(-1, 3)[idx] - _bg_median(given).reshape(-1, 3)[idx]
        area = np.bincount(l, minlength=n).astype(np.float64)
        Sg = _sums(l, eg_m, n)
        cg, cm = _shares(Sg), _shares(_sums(l, em_m, n))
        snr = Sg.sum(1) / (sig * np.sqrt(np.maximum(area, 1.0)))
        agree = 0.5 * np.abs(cg - cm).sum(1)                       # share of the light that changes channel
        bright = _smoothstep(snr, SNR_LO, SNR_HI)
        a_star = bright * (1.0 - _smoothstep(agree, AGREE_LO, AGREE_HI))
        a_star[0] = 0.0
        # the count, for the note: each star once, in the block that keeps its first pixel
        first = np.full(n, -1, np.int64)
        first[l[::-1]] = idx[::-1]
        mine = first >= 0
        if inner is not None:
            fy, fx = np.divmod(np.maximum(first, 0), mask.shape[1])
            mine &= (fy >= inner[0]) & (fy < inner[1]) & (fx >= inner[2]) & (fx < inner[3])
        live = a_star > 0.5
        counts = (int(mine.sum()), int((mine & live).sum()), int((mine & (bright <= 0.5)).sum()),
                  int((mine & (bright > 0.5) & ~live).sum()), 0)
        if not (a_star > 0).any():
            return None, counts

        Bo = _bg_interp(out, mask)
        d = (out.reshape(-1, 3)[idx] - Bo.reshape(-1, 3)[idx]) - eg_m      # what the net did to the star light
        dE = d.sum(1)
        c_star = cg.astype(np.float32)[l]
        # light a pixel loses has the pixel's own given colour: read from the pixel itself where it is bright, from its
        # neighbourhood where it is fainter, and the star's colour where neither can be read
        egs_m = _blur(eg * m[..., None], SIG_L).reshape(-1, 3)[idx]
        Eg_m, Egs_m = eg_m.sum(1), egs_m.sum(1)
        conf = _smoothstep(Egs_m / (sig / (2.0 * np.sqrt(np.pi) * SIG_L)), LOC_LO, LOC_HI)[:, None]
        wp = _smoothstep(Eg_m / sig, PIX_LO, PIX_HI)[:, None]
        k_loss = wp * _shares(eg_m).astype(np.float32) + (1.0 - wp) * (conf * _shares(egs_m).astype(np.float32)
                                                                         + (1.0 - conf) * c_star)
        own = np.clip(wp[:, 0] * Eg_m + (1.0 - wp[:, 0]) * Egs_m, 0.0, None)   # the light the pixel has to give
        lost = np.clip(-dE, 0.0, None)
        took = np.minimum(lost, own)
        rem = took[:, None] * k_loss + ((lost - took) / 3.0)[:, None]          # past its own light: evenly (no colour)
        # light a pixel gains has the colour of what its star lost, then the star's own colour for any extra
        R, G, Rc = _sums(l, lost, n), _sums(l, np.clip(dE, 0.0, None), n), _sums(l, rem, n)
        top = np.maximum(G, R)
        extra = np.clip(G - R, 0.0, None)                          # light the star gained beyond what it lost
        if light:                                                  # ... is not kept: its gains are cut to its losses
            wl = bright * (1.0 - _smoothstep(_maxs(l, given.reshape(-1, 3)[idx].max(1), n), IN_LO, IN_HI))
            wl[0] = 0.0
            counts = counts[:4] + (int((mine & live & (wl > 0.5) & (extra > 0)).sum()),)
            extra = extra * (1.0 - wl)
        k_gain = (Rc + extra[:, None] * cg) / np.maximum(top, 1e-30)[:, None]
        k_gain[top <= 0] = cg[top <= 0]
        new = np.where((dE < 0)[:, None], -rem, k_gain.astype(np.float32)[l] * dE[:, None])   # the re-coloured change
        alpha = a_star.astype(np.float32)[lab]
        # fades in from the mask's edge; softens the edge between two stars, never reaches into a star left alone
        alpha = np.minimum(_blur(alpha, 1.0), alpha) * (_blur(m, 1.5) * m)
        res = out.copy()
        r = res.reshape(-1, 3)
        r[idx] = np.clip(r[idx] + alpha.ravel()[idx][:, None] * (new - d), 0.0, 1.0)
        return res, counts

    def _workers(n_jobs):
        """How many blocks run at once. The blocks do not depend on each other, so the result is the same for any
        number (Frank 12-15, a 62-megapixel frame: 31 s of a 51 s wait after the last tile was this rule on 4 threads
        of 36)."""
        cpu = (os.cpu_count() or 2) // 2
        w = max(1, min(MAX_WORKERS, n_jobs, cpu))
        try:
            import psutil
            free = int(psutil.virtual_memory().available)
            w = max(w, min(MAX_WORKERS_FAST, n_jobs, cpu, free // BLOCK_BYTES))
        except Exception:
            pass
        return int(w)

    def _note(c, light=False, mono=False):
        if not c[0]:
            return "no stars found"
        why = f"({c[2]} too faint to measure, {c[3]} on a background that is not certain)"
        if mono:
            return f"{c[4]} of {c[0]} stars held to the light they lost; {c[1]} could be measured {why}"
        note = f"{c[1]} of {c[0]} stars keep the colour they were given {why}"
        return note + (f"; star light: {c[4]} of them held to the light they lost" if light else "")

    def keep_colour(given, out, head, head_given=None, cancelled=None, light=False, mono=False, progress=None):
        """-> (result HWC float32, note). `out` itself comes back when there is nothing to do.
        progress: called as progress(blocks done, blocks) on a frame large enough to be worked in blocks."""
        out = np.ascontiguousarray(out, np.float32)
        given = np.ascontiguousarray(given, np.float32)
        if (out.ndim != 3 or out.shape[2] != 3 or given.shape != out.shape or head is None
                or head.shape != out.shape[:2] or (head_given is not None and head_given.shape != head.shape)):
            return out, "not a colour image with a star layer: nothing done"
        if cancelled is not None and cancelled():
            return out, "cancelled"
        H, W = head.shape
        if H <= BLOCK + 2 * MARGIN and W <= BLOCK + 2 * MARGIN:
            res, c = _block(given, out, np.ascontiguousarray(head, np.float32),
                            None if head_given is None else np.ascontiguousarray(head_given, np.float32), None, light)
            return (out if res is None else res), _note(c, light, mono)

        jobs = [(y, min(y + BLOCK, H), x, min(x + BLOCK, W)) for y in range(0, H, BLOCK) for x in range(0, W, BLOCK)]
        res = out.copy()

        def work(job):
            if cancelled is not None and cancelled():
                return (0, 0, 0, 0, 0)
            y0, y1, x0, x1 = job
            a0, a1, b0, b1 = max(0, y0 - MARGIN), min(H, y1 + MARGIN), max(0, x0 - MARGIN), min(W, x1 + MARGIN)
            r, c = _block(np.ascontiguousarray(given[a0:a1, b0:b1]), np.ascontiguousarray(out[a0:a1, b0:b1]),
                          np.ascontiguousarray(head[a0:a1, b0:b1], np.float32),
                          None if head_given is None else np.ascontiguousarray(head_given[a0:a1, b0:b1], np.float32),
                          (y0 - a0, y1 - a0, x0 - b0, x1 - b0), light)
            if r is not None:
                res[y0:y1, x0:x1] = r[y0 - a0:y1 - a0, x0 - b0:x1 - b0]
            return c

        workers = _workers(len(jobs))
        old = cv2.getNumThreads()
        try:                                                       # the pool owns the cores (cv2 releases the GIL)
            cv2.setNumThreads(1)
            with ThreadPoolExecutor(max_workers=workers) as ex:
                cs = []
                for f in as_completed([ex.submit(work, j) for j in jobs]):   # as they finish, for the count
                    cs.append(f.result())
                    if progress is not None:
                        progress(len(cs), len(jobs))
        finally:
            cv2.setNumThreads(old)
        if cancelled is not None and cancelled():
            return out, "cancelled"
        return res, _note(tuple(int(sum(c[i] for c in cs)) for i in range(5)), light, mono)

    return _cc5_namespace(locals())


def _cc5_build_darkstar_engine():
    """From SASpro: src/setiastro/saspro/cosmicclarity_engines/darkstar_engine.py (29 definitions, copied unchanged)."""
    from dataclasses import dataclass, replace as _dc_replace
    from typing import Any, Callable, Optional
    import numpy as np
    DeviceLostError = _CC5._backend_guard.DeviceLostError
    EngineCancelled = _CC5._backend_guard.EngineCancelled
    _cap_chunk_size_for_device = _CC5._backend_guard.cap_chunk_size_for_device
    _device_type = _CC5._backend_guard.device_type
    _forward_finite = _CC5._backend_guard.forward_finite
    _is_device_lost_error = _CC5._backend_guard.is_device_lost_error
    _is_recoverable_batch_error = _CC5._backend_guard.is_recoverable_batch_error
    _iter_batch_sizes = _CC5._backend_guard.iter_batch_sizes
    _tick = _CC5._backend_guard.tick
    channel_medians = _CC5._fastops.channel_medians
    fill_batch = _CC5._fastops.fill_batch
    np_to_torch = _CC5.runtime_torch.np_to_torch
    pad_constant = _CC5._fastops.pad_constant
    safe_exception_str = _CC5._backend_guard.safe_exception_str
    torch_to_np = _CC5.runtime_torch.torch_to_np

    ProgressCB = Callable[[int, int, str], None]  # (done, total, stage)

    def _nullcontext():
        from contextlib import nullcontext
        return nullcontext()

    def _autocast_context(torch, device) -> Any:
        """
        Use autocast only where it is reasonably safe/useful.
        Keep your existing CUDA >= 8.0 behavior.
        """
        try:
            if hasattr(device, "type") and device.type == "cuda":
                major, minor = torch.cuda.get_device_capability()
                cap = float(f"{major}.{minor}")
                if cap >= 8.0:
                    if hasattr(torch, "amp") and hasattr(torch.amp, "autocast"):
                        return torch.amp.autocast(device_type="cuda")
                    return torch.cuda.amp.autocast()

            elif hasattr(device, "type") and device.type == "mps":
                if hasattr(torch, "amp") and hasattr(torch.amp, "autocast"):
                    return torch.amp.autocast(device_type="mps")

        except Exception:
            pass

        return _nullcontext()

    def _build_darkstar_nafnet_model(torch):
        import torch.nn as nn
        import torch.nn.functional as F

        class LayerNorm2d(nn.Module):
            def __init__(self, channels: int, eps: float = 1e-6):
                super().__init__()
                self.weight = nn.Parameter(torch.ones(1, channels, 1, 1))
                self.bias = nn.Parameter(torch.zeros(1, channels, 1, 1))
                self.eps = eps

            def forward(self, x: torch.Tensor) -> torch.Tensor:
                mean = x.mean(dim=1, keepdim=True)
                var = (x - mean).pow(2).mean(dim=1, keepdim=True)
                x = (x - mean) / torch.sqrt(var + self.eps)
                return x * self.weight + self.bias

        class SimpleGate(nn.Module):
            def forward(self, x: torch.Tensor) -> torch.Tensor:
                x1, x2 = x.chunk(2, dim=1)
                return x1 * x2

        class GlobalAvgPool2d(nn.Module):
            """Drop-in for nn.AdaptiveAvgPool2d(1). Numerically identical, but avoids
            the adaptive-pool op, a long-standing torch-directml weak spot.
            Parameterless, so state_dict keys are unchanged (sca.1.weight/bias)."""
            def forward(self, x: torch.Tensor) -> torch.Tensor:
                return x.mean(dim=(2, 3), keepdim=True)

        class NAFBlock(nn.Module):
            def __init__(self, channels: int):
                super().__init__()
                self.norm1 = LayerNorm2d(channels)

                self.conv1 = nn.Conv2d(channels, channels * 2, kernel_size=1, bias=True)
                self.dwconv = nn.Conv2d(
                    channels * 2,
                    channels * 2,
                    kernel_size=3,
                    stride=1,
                    padding=1,
                    groups=channels * 2,
                    bias=True,
                )
                self.sg = SimpleGate()
                self.sca = nn.Sequential(
                    GlobalAvgPool2d(),
                    nn.Conv2d(channels, channels, kernel_size=1, bias=True),
                )
                self.conv2 = nn.Conv2d(channels, channels, kernel_size=1, bias=True)

                self.norm2 = LayerNorm2d(channels)
                self.ffn1 = nn.Conv2d(channels, channels * 2, kernel_size=1, bias=True)
                self.ffn2 = nn.Conv2d(channels, channels, kernel_size=1, bias=True)

                self.beta = nn.Parameter(torch.zeros(1, channels, 1, 1))
                self.gamma = nn.Parameter(torch.zeros(1, channels, 1, 1))

            def forward(self, x: torch.Tensor) -> torch.Tensor:
                y = self.norm1(x)
                y = self.conv1(y)
                y = self.dwconv(y)
                y = self.sg(y)
                y = y * self.sca(y)
                y = self.conv2(y)
                x = x + y * self.beta

                y = self.norm2(x)
                y = self.ffn1(y)
                y = self.sg(y)
                y = self.ffn2(y)
                x = x + y * self.gamma
                return x

        class DarkStarNAFNet(nn.Module):
            def __init__(
                self,
                in_ch: int = 3,
                out_ch: int = 3,
                width: int = 32,
                enc_blk_nums=(2, 4, 6, 8),
                dec_blk_nums=(2, 2, 2, 2),
                middle_blk_num: int = 4,
            ):
                super().__init__()

                self.in_ch = in_ch
                self.out_ch = out_ch
                self.width = width
                self.enc_blk_nums = tuple(enc_blk_nums)
                self.dec_blk_nums = tuple(dec_blk_nums)
                self.middle_blk_num = int(middle_blk_num)

                self.intro = nn.Conv2d(in_ch, width, kernel_size=3, padding=1, bias=True)
                self.ending = nn.Conv2d(width, out_ch, kernel_size=3, padding=1, bias=True)

                self.encoders = nn.ModuleList()
                self.downs = nn.ModuleList()
                self.decoders = nn.ModuleList()
                self.ups = nn.ModuleList()

                ch = width
                for num in enc_blk_nums:
                    self.encoders.append(nn.Sequential(*[NAFBlock(ch) for _ in range(num)]))
                    self.downs.append(nn.Conv2d(ch, ch * 2, kernel_size=2, stride=2, bias=True))
                    ch *= 2

                self.middle = nn.Sequential(*[NAFBlock(ch) for _ in range(middle_blk_num)])

                for num in dec_blk_nums:
                    self.ups.append(
                        nn.Sequential(
                            nn.Conv2d(ch, ch * 2, kernel_size=1, bias=True),
                            nn.PixelShuffle(2),
                        )
                    )
                    ch //= 2
                    self.decoders.append(nn.Sequential(*[NAFBlock(ch) for _ in range(num)]))

                self.padder_size = 2 ** len(enc_blk_nums)

            def check_image_size(self, x: torch.Tensor):
                _, _, h, w = x.size()
                mod_pad_h = (self.padder_size - h % self.padder_size) % self.padder_size
                mod_pad_w = (self.padder_size - w % self.padder_size) % self.padder_size
                if mod_pad_h != 0 or mod_pad_w != 0:
                    x = F.pad(x, (0, mod_pad_w, 0, mod_pad_h))
                return x, mod_pad_h, mod_pad_w

            def forward(self, x: torch.Tensor) -> torch.Tensor:
                inp = x
                x, mod_pad_h, mod_pad_w = self.check_image_size(x)

                x = self.intro(x)

                encs = []
                for encoder, down in zip(self.encoders, self.downs):
                    x = encoder(x)
                    encs.append(x)
                    x = down(x)

                x = self.middle(x)

                for decoder, up, enc_skip in zip(self.decoders, self.ups, encs[::-1]):
                    x = up(x)
                    x = x + enc_skip
                    x = decoder(x)

                x = self.ending(x)

                if mod_pad_h != 0 or mod_pad_w != 0:
                    x = x[:, :, :x.shape[2] - mod_pad_h if mod_pad_h > 0 else x.shape[2],
                              :x.shape[3] - mod_pad_w if mod_pad_w > 0 else x.shape[3]]

                if inp.shape[2:] == x.shape[2:]:
                    x = x + inp

                return torch.clamp(x, 0.0, 1.0)

        DarkStarNAFNet.NAFBlock = NAFBlock      # Siril: the AI4 NAFNets build from this block too
        return DarkStarNAFNet

    def _extract_state_dict(ckpt):
        """
        Robustly find the actual state dict in a checkpoint.
        """
        if not isinstance(ckpt, dict):
            return ckpt

        preferred_keys = [
            "state_dict",
            "model_state_dict",
            "model_state",
            "model",
            "net",
            "network",
            "params",
            "params_ema",
        ]
        for k in preferred_keys:
            if k in ckpt and isinstance(ckpt[k], dict):
                return ckpt[k]

        # If it already looks like a raw state dict, use it.
        if ckpt and all(isinstance(k, str) for k in ckpt.keys()):
            return ckpt

        return ckpt

    def _strip_common_prefixes(state_dict: dict):
        """
        Remove wrappers such as 'module.' or '_orig_mod.' if present.
        """
        if not isinstance(state_dict, dict):
            return state_dict

        prefixes = ("module.", "_orig_mod.")
        out = {}
        for k, v in state_dict.items():
            nk = k
            changed = True
            while changed:
                changed = False
                for p in prefixes:
                    if nk.startswith(p):
                        nk = nk[len(p):]
                        changed = True
            out[nk] = v
        return out

    def add_border(image: np.ndarray, border_size: int = 5) -> np.ndarray:
        if image.ndim == 2:
            med = float(np.median(image))
            return np.pad(
                image,
                ((border_size, border_size), (border_size, border_size)),
                mode="constant",
                constant_values=med,
            )
        if image.ndim == 3 and image.shape[2] == 3:
            # Same values as np.median(axis=(0, 1)) + a padded copy per channel +
            # np.stack, in a quarter of the time (_fastops).
            meds = channel_medians(image).astype(np.float32)
            return pad_constant(image, border_size, [float(m) for m in meds])
        raise ValueError("add_border expects 2D or HxWx3")

    def remove_border(image: np.ndarray, border_size: int = 5) -> np.ndarray:
        if image.ndim == 2:
            return image[border_size:-border_size, border_size:-border_size]
        return image[border_size:-border_size, border_size:-border_size, :]

    def stretch_image_mono(img: np.ndarray, target_median: float = 0.25):
        x = img.astype(np.float32, copy=True)
        orig_min = float(np.min(x))
        x = x - orig_min
        orig_med = float(np.median(x))

        if orig_med != 0:
            x = ((orig_med - 1.0) * target_median * x) / (
                orig_med * (target_median + x - 1.0) - target_median * x
            )

        x = np.clip(x, 0, 1)
        return x.astype(np.float32, copy=False), np.float32(orig_min), np.float32(orig_med)

    def unstretch_image_mono(img: np.ndarray, orig_med, orig_min):
        x = img.astype(np.float32, copy=True)
        m_now = float(np.median(x))
        m0 = float(orig_med)

        if m_now != 0 and m0 != 0:
            x = ((m_now - 1.0) * m0 * x) / (m_now * (m0 + x - 1.0) - m0 * x)

        x = x + float(orig_min)
        return np.clip(x, 0, 1).astype(np.float32, copy=False)

    def stretch_image_unlinked_rgb(img_rgb: np.ndarray, target_median: float = 0.25):
        x = img_rgb.astype(np.float32, copy=True)
        orig_min = x.reshape(-1, 3).min(axis=0)
        x = x - orig_min.reshape(1, 1, 3)
        orig_meds = channel_medians(x).astype(np.float32)

        for c in range(3):
            m = float(orig_meds[c])
            if m != 0:
                x[..., c] = ((m - 1) * target_median * x[..., c]) / (
                    m * (target_median + x[..., c] - 1) - target_median * x[..., c]
                )

        x = np.clip(x, 0, 1)
        return x.astype(np.float32, copy=False), orig_min.astype(np.float32), orig_meds.astype(np.float32)

    def unstretch_image_unlinked_rgb(img_rgb: np.ndarray, orig_meds, orig_min):
        x = img_rgb.astype(np.float32, copy=True)
        # Each channel's median is read before that channel is rewritten and the
        # channels are independent, so taking all three up front changes nothing.
        meds_now = channel_medians(x)
        for c in range(3):
            m_now = float(meds_now[c])
            m0 = float(orig_meds[c])
            if m_now != 0 and m0 != 0:
                x[..., c] = ((m_now - 1) * m0 * x[..., c]) / (
                    m_now * (m0 + x[..., c] - 1) - m0 * x[..., c]
                )

        x = x + orig_min.reshape(1, 1, 3)
        return np.clip(x, 0, 1).astype(np.float32, copy=False)

    _LUMA_REC709 = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)

    def _compute_luminance_rec709(img_rgb: np.ndarray) -> np.ndarray:
        img_rgb = np.asarray(img_rgb, np.float32)
        return np.clip(
            img_rgb[..., 0] * _LUMA_REC709[0]
            + img_rgb[..., 1] * _LUMA_REC709[1]
            + img_rgb[..., 2] * _LUMA_REC709[2],
            0.0,
            1.0,
        ).astype(np.float32, copy=False)

    def _recombine_luminance_linear_scale(
        target_rgb: np.ndarray,
        new_luma: np.ndarray,
        eps: float = 1e-6,
    ) -> np.ndarray:
        target_rgb = np.asarray(target_rgb, np.float32)
        new_luma = np.asarray(new_luma, np.float32)

        Y = _compute_luminance_rec709(target_rgb)
        scale = new_luma / np.maximum(Y, eps)
        out = target_rgb * scale[..., None]
        return np.clip(out, 0.0, 1.0).astype(np.float32, copy=False)

    def split_image_into_chunks_with_overlap(image: np.ndarray, chunk_size: int, overlap: int):
        H, W = image.shape[:2]
        step = max(1, chunk_size - overlap)
        out = []
        for i in range(0, H, step):
            for j in range(0, W, step):
                ei = min(i + chunk_size, H)
                ej = min(j + chunk_size, W)
                out.append((image[i:ei, j:ej], i, j))
        return out

    def _chunk_count(h: int, w: int, chunk_size: int, overlap: int, border_size: int = 5) -> int:
        """len(split_image_into_chunks_with_overlap(add_border(img, border_size), ...))
        for an h x w image, without building either. Only the progress total needs
        it, and building it cost a full-frame pad and median per call."""
        step = max(1, chunk_size - overlap)
        return (len(range(0, h + 2 * border_size, step))
                * len(range(0, w + 2 * border_size, step)))

    def _blend_weights(chunk_size: int, overlap: int):
        if overlap <= 0:
            return np.ones((chunk_size, chunk_size), dtype=np.float32)

        ramp = np.linspace(0, 1, overlap, dtype=np.float32)
        flat = np.ones(max(chunk_size - 2 * overlap, 1), dtype=np.float32)
        v = np.concatenate([ramp, flat, ramp[::-1]])
        w = np.outer(v, v).astype(np.float32)
        return w

    def stitch_chunks_soft_blend(
        chunks,
        out_shape,
        *,
        chunk_size: int,
        overlap: int,
        border_size: int = 5,
    ):
        if len(out_shape) == 2:
            H, W = out_shape
            C = 1
            is_mono = True
        else:
            H, W, C = out_shape
            is_mono = False

        out = np.zeros((H, W, C), np.float32)
        wsum = np.zeros((H, W, 1), np.float32)
        bw_full = _blend_weights(chunk_size, overlap)

        for tile, i, j in chunks:
            if tile.ndim == 2:
                tile3 = tile[..., None]
            else:
                tile3 = tile

            th, tw = tile3.shape[:2]

            top = 0 if i == 0 else min(border_size, th // 2)
            left = 0 if j == 0 else min(border_size, tw // 2)
            bottom = 0 if (i + th) >= H else min(border_size, th // 2)
            right = 0 if (j + tw) >= W else min(border_size, tw // 2)

            inner = tile3[top:th-bottom, left:tw-right, :]
            ih, iw = inner.shape[:2]

            rr0 = i + top
            cc0 = j + left
            rr1 = rr0 + ih
            cc1 = cc0 + iw

            # IMPORTANT: crop weights to match the same inner region. A view: the
            # .reshape(ih, iw, 1) this replaced copied the window for every tile.
            bw = bw_full[top:th-bottom, left:tw-right, None]

            out[rr0:rr1, cc0:cc1, :] += inner * bw
            wsum[rr0:rr1, cc0:cc1, :] += bw

        out = out / np.maximum(wsum, 1e-8)

        if is_mono:
            return out[..., 0]
        return out

    @dataclass
    class DarkStarModels:
        device: Any
        is_onnx: bool
        mono_model: "Any | None" = None
        color_model: "Any | None" = None
        torch: "Any | None" = None
        chunk_size: int = 512

    def _pad_tile_to_shape_rgb(tile: np.ndarray, out_h: int, out_w: int) -> tuple[np.ndarray, int, int]:
        tile = np.asarray(tile, np.float32)
        h, w = tile.shape[:2]
        pad_h = max(0, out_h - h)
        pad_w = max(0, out_w - w)

        if pad_h or pad_w:
            tile = np.pad(tile, ((0, pad_h), (0, pad_w), (0, 0)), mode="reflect")

        return tile, h, w

    def _batch_for_tile(bs: int, chunk_size: int) -> int:
        """A batch size chosen for tiles up to 512 px, cut above that to the same
        pixel count (a quarter at 1024). 1024 px tiles at the mono pass's batch 8
        peaked at 8.7 GiB: on Windows the driver then spills into shared memory
        instead of raising out-of-memory, so the smaller-batch retry never runs
        (49 s instead of 6 s for 2k x 2k Hybrid on an 8 GB card)."""
        cs = int(chunk_size)
        if cs <= 512:
            return int(bs)
        return max(1, int(bs) * 512 * 512 // (cs * cs))

    def _darkstar_batch_size(models: DarkStarModels, params) -> int:
        """
        The old fixed 8 (or 2 in compatibility mode) was chosen for CUDA and applied
        everywhere. At the 512 default tile size that is an enormous single dispatch
        on DirectML, which runs fp32 with no autocast and is watchdogged by TDR.
        """
        dev = _device_type(models.device)
        cs = int(getattr(params, "chunk_size", 512))
        compat = bool(getattr(params, "compatibility_mode", False))

        if dev == "dml":
            return 1
        if dev == "mps":
            if compat:
                return 1
            return _batch_for_tile(4 if cs <= 256 else 2, cs)
        if dev == "cpu":
            return _batch_for_tile(2 if compat else 4, cs)
        return _batch_for_tile(2 if compat else 8, cs)

    def _infer_tiles_rgb_batched(
        tiles_rgb: list[np.ndarray],
        *,
        model,
        models: DarkStarModels,
        padded_h: int,
        padded_w: int,
        batch_size: int,
        progress_cb: Optional[ProgressCB] = None,
        progress_start: int = 0,
        progress_total: int = 0,
        stage_name: str = "",
    ) -> tuple[list[np.ndarray], int]:
        torch = models.torch
        device = models.device

        padded_tiles = []
        orig_shapes = []

        for tile in tiles_rgb:
            padded, h, w = _pad_tile_to_shape_rgb(tile, padded_h, padded_w)
            padded_tiles.append(padded)
            orig_shapes.append((h, w))

        last_err = None

        for bs in _iter_batch_sizes(batch_size):
            try:
                outs: list[np.ndarray] = []
                done = int(progress_start)

                for i in range(0, len(padded_tiles), bs):
                    batch_tiles = padded_tiles[i:i + bs]
                    n_real = len(batch_tiles)
                    # Short last batch filled to bs: one input shape per run (fill_batch).
                    batch_np = fill_batch(np.stack(batch_tiles, axis=0),
                                          bs, len(padded_tiles))            # NHWC
                    batch_np = np.transpose(batch_np, (0, 3, 1, 2))         # NCHW
                    batch_np = batch_np.astype(np.float32, copy=False)

                    x = np_to_torch(batch_np, torch=torch)
                    if hasattr(device, "type") and device.type == "cuda":
                        x = x.pin_memory().to(device=device, dtype=torch.float32, non_blocking=True)
                    else:
                        x = x.to(device=device, dtype=torch.float32)

                    y = _forward_finite(torch, model, x, _autocast_context(torch, device),
                                        label="Dark Star")
                    y = torch_to_np(y[:n_real].detach())                    # NCHW, not the fill

                    y = np.transpose(y, (0, 2, 3, 1))                       # NHWC

                    for j, out in enumerate(y):
                        h, w = orig_shapes[i + j]
                        outs.append(out[:h, :w, :].astype(np.float32, copy=False))

                    done += len(batch_tiles)
                    _tick(progress_cb, done, progress_total, stage_name)

                return outs, done

            except EngineCancelled:
                raise
            except Exception as e:
                last_err = e
                if _is_device_lost_error(e):
                    # Never retry smaller — the D3D12 device is gone for the life
                    # of the process and every further dispatch fails.
                    raise DeviceLostError(safe_exception_str(e)) from e
                if bs == 1 or not _is_recoverable_batch_error(e):
                    break
                print(f"[Dark Star] batched inference failed at batch_size={bs}, retrying smaller. {safe_exception_str(e)}")

        if last_err is not None and _is_device_lost_error(last_err):
            raise DeviceLostError(safe_exception_str(last_err)) from last_err
        raise last_err

    def _run_rgb_chunked_with_model(
        img_rgb: np.ndarray,
        *,
        model,
        models: DarkStarModels,
        params,
        progress_cb: ProgressCB,
        progress_start: int,
        progress_total: int,
        stage_name: str,
    ) -> tuple[np.ndarray, int]:
        bordered = add_border(img_rgb, border_size=5)

        chunk_size = int(params.chunk_size)
        overlap = int(round(float(params.overlap_frac) * chunk_size))
        chunks = split_image_into_chunks_with_overlap(bordered, chunk_size=chunk_size, overlap=overlap)

        tiles_only = [np.asarray(tile, np.float32) for (tile, _, _) in chunks]

        infer_bs = _darkstar_batch_size(models, params)

        pred_tiles, done = _infer_tiles_rgb_batched(
            tiles_rgb=tiles_only,
            model=model,
            models=models,
            padded_h=chunk_size,
            padded_w=chunk_size,
            batch_size=infer_bs,
            progress_cb=progress_cb,
            progress_start=progress_start,
            progress_total=progress_total,
            stage_name=stage_name,
        )

        out_tiles = []
        for pred, (_, i, j) in zip(pred_tiles, chunks):
            out_tiles.append((pred, i, j))

        _tick(progress_cb, done, progress_total, f"{stage_name} — stitching")

        starless_b = stitch_chunks_soft_blend(
            out_tiles,
            bordered.shape,
            chunk_size=chunk_size,
            overlap=overlap,
            border_size=5,
        )

        starless = remove_border(starless_b, border_size=5)
        starless = np.clip(starless, 0.0, 1.0).astype(np.float32, copy=False)
        return starless, done

    def _compute_stars_only(original: np.ndarray, starless: np.ndarray, mode: str) -> np.ndarray:
        if mode == "additive":
            return np.clip(original - starless, 0.0, 1.0).astype(np.float32, copy=False)

        denom = np.maximum(1.0 - starless, 1e-6)
        return np.clip((original - starless) / denom, 0.0, 1.0).astype(np.float32, copy=False)

    def _run_channel_chunked(
        ch: np.ndarray,
        *,
        models: DarkStarModels,
        params,
        progress_cb: ProgressCB,
        progress_start: int,
        progress_total: int,
        stage_name: str,
    ) -> tuple[np.ndarray, int]:
        """
        Run a single mono channel through the mono-trained-triplicated Dark Star model:
          mono tile -> triplicate to RGB -> infer in batches -> collapse back to mono
        """
        ch = np.asarray(ch, np.float32)
        bordered = add_border(ch, border_size=5)

        chunk_size = int(params.chunk_size)
        overlap = int(round(float(params.overlap_frac) * chunk_size))

        chunks = split_image_into_chunks_with_overlap(
            bordered,
            chunk_size=chunk_size,
            overlap=overlap,
        )

        tiles_rgb = []
        for tile, _, _ in chunks:
            tile = np.asarray(tile, np.float32)
            tile_rgb = np.stack([tile, tile, tile], axis=-1)
            tiles_rgb.append(tile_rgb)

        if bool(getattr(params, "compatibility_mode", False)):
            infer_bs = 2
        else:
            infer_bs = 8
        infer_bs = _batch_for_tile(infer_bs, chunk_size)

        pred_tiles_rgb, done = _infer_tiles_rgb_batched(
            tiles_rgb=tiles_rgb,
            model=models.mono_model,
            models=models,
            padded_h=chunk_size,
            padded_w=chunk_size,
            batch_size=infer_bs,
            progress_cb=progress_cb,
            progress_start=progress_start,
            progress_total=progress_total,
            stage_name=stage_name,
        )

        out_tiles = []
        for pred_rgb, (_, i, j) in zip(pred_tiles_rgb, chunks):
            pred_mono = pred_rgb[..., 0].astype(np.float32, copy=False)
            out_tiles.append((pred_mono, i, j))

        if callable(progress_cb):
            try:
                progress_cb(done, progress_total, f"{stage_name} — stitching")
            except Exception:
                pass

        starless_b = stitch_chunks_soft_blend(
            out_tiles,
            bordered.shape,
            chunk_size=chunk_size,
            overlap=overlap,
            border_size=5,
        )

        starless = remove_border(starless_b, border_size=5)
        starless = np.clip(starless, 0.0, 1.0).astype(np.float32, copy=False)
        return starless, done

    @dataclass
    class DarkStarParams:
        use_gpu: bool = True
        chunk_size: int = 512
        overlap_frac: float = 0.125
        mode: str = "unscreen"              # "unscreen" or "additive"
        output_stars_only: bool = False
        processing_path: str = "hybrid_luma_color"  # "mono_per_channel" | "hybrid_luma_color" | "color_only"
        edge_padding: int = 64              # reflect-pad full image before processing
        compatibility_mode: bool = False    # smaller inference batches for weaker GPUs

    def _darkstar_impl(
        img_rgb01: np.ndarray,
        *,
        models: DarkStarModels,
        params: DarkStarParams,
        progress_cb: Optional[ProgressCB] = None,
        status_cb=print,
    ) -> tuple[np.ndarray, Optional[np.ndarray], bool]:
        """
        Input : float32 image in [0..1], shape HxW, HxWx1, or HxWx3
        Output: (starless_rgb01, stars_only_rgb01 or None, was_mono)

        Correct testing behavior for the current Dark Star checkpoint:
          - the checkpoint is a 3-channel NAFNet
          - mono data was trained by triplicating the same mono plane into RGB
          - mono images: run once by triplicating mono -> RGB -> infer -> collapse back to mono
          - color images: split R/G/B, and for each channel:
                mono channel -> triplicate to RGB -> infer -> collapse back to mono
        """
        if progress_cb is None:
            progress_cb = lambda done, total, stage: None

        img = np.asarray(img_rgb01, np.float32)
        was_mono = (img.ndim == 2) or (img.ndim == 3 and img.shape[2] == 1)

        # -------------------------------------------------------------------------
        # Case 1: pure 2D mono
        # -------------------------------------------------------------------------
        if img.ndim == 2:
            mono = np.clip(img, 0.0, 1.0).astype(np.float32, copy=False)

            stretch_needed = float(np.median(mono - float(np.min(mono)))) < 0.125
            if stretch_needed:
                stretched, orig_min, orig_med = stretch_image_mono(mono)
            else:
                stretched, orig_min, orig_med = mono, None, None

            # total chunk count for one mono pass
            chunk_size = int(params.chunk_size)
            overlap = int(round(float(params.overlap_frac) * chunk_size))
            total = _chunk_count(stretched.shape[0], stretched.shape[1], chunk_size, overlap)

            # _run_channel_chunked is expected to take a 2D channel, triplicate it
            # to RGB internally for the RGB-trained NAFNet, then collapse back to mono.
            starless, _done = _run_channel_chunked(
                stretched,
                models=models,
                params=params,
                progress_cb=progress_cb,
                progress_start=0,
                progress_total=total,
                stage_name="Dark Star removal",
            )

            if stretch_needed:
                starless = unstretch_image_mono(starless, orig_med, orig_min)

            starless = np.clip(starless, 0.0, 1.0).astype(np.float32, copy=False)

            stars_only = None
            if params.output_stars_only:
                if params.mode == "additive":
                    stars_only = np.clip(mono - starless, 0.0, 1.0).astype(np.float32, copy=False)
                else:
                    denom = np.maximum(1.0 - starless, 1e-6)
                    stars_only = np.clip((mono - starless) / denom, 0.0, 1.0).astype(np.float32, copy=False)

                stars_only = stars_only[..., None]

            return starless[..., None], stars_only, True

        # -------------------------------------------------------------------------
        # Case 2: HxWx1 mono
        # -------------------------------------------------------------------------
        if img.ndim == 3 and img.shape[2] == 1:
            mono = np.clip(img[..., 0], 0.0, 1.0).astype(np.float32, copy=False)

            stretch_needed = float(np.median(mono - float(np.min(mono)))) < 0.125
            if stretch_needed:
                stretched, orig_min, orig_med = stretch_image_mono(mono)
            else:
                stretched, orig_min, orig_med = mono, None, None

            chunk_size = int(params.chunk_size)
            overlap = int(round(float(params.overlap_frac) * chunk_size))
            total = _chunk_count(stretched.shape[0], stretched.shape[1], chunk_size, overlap)

            starless, _done = _run_channel_chunked(
                stretched,
                models=models,
                params=params,
                progress_cb=progress_cb,
                progress_start=0,
                progress_total=total,
                stage_name="Dark Star removal",
            )

            if stretch_needed:
                starless = unstretch_image_mono(starless, orig_med, orig_min)

            starless = np.clip(starless, 0.0, 1.0).astype(np.float32, copy=False)

            stars_only = None
            if params.output_stars_only:
                if params.mode == "additive":
                    stars_only = np.clip(mono - starless, 0.0, 1.0).astype(np.float32, copy=False)
                else:
                    denom = np.maximum(1.0 - starless, 1e-6)
                    stars_only = np.clip((mono - starless) / denom, 0.0, 1.0).astype(np.float32, copy=False)

                stars_only = stars_only[..., None]

            return starless[..., None], stars_only, True

        # -------------------------------------------------------------------------
        # Case 3: HxWx3 color
        # -------------------------------------------------------------------------
        img3 = np.clip(img, 0.0, 1.0).astype(np.float32, copy=False)

        stretch_needed = float(np.median(img3 - float(np.min(img3)))) < 0.125
        if stretch_needed:
            stretched, orig_min, orig_meds = stretch_image_unlinked_rgb(img3)
        else:
            stretched, orig_min, orig_meds = img3, None, None

        chunk_size = int(params.chunk_size)
        overlap = int(round(float(params.overlap_frac) * chunk_size))

        path = str(getattr(params, "processing_path", "hybrid_luma_color")).strip().lower()
        if path not in ("mono_per_channel", "hybrid_luma_color", "color_only"):
            path = "hybrid_luma_color"

        if path in ("color_only", "hybrid_luma_color") and models.color_model is None:
            status_cb("Dark Star: color model unavailable, falling back to mono_per_channel")
            path = "mono_per_channel"

        # ------------------------------------------------------------------
        # mono_per_channel
        # ------------------------------------------------------------------
        if path == "mono_per_channel":
            n_chunks = _chunk_count(stretched.shape[0], stretched.shape[1], chunk_size, overlap)
            total = n_chunks * 3

            out = np.zeros_like(stretched, dtype=np.float32)
            done = 0
            channel_names = ["R", "G", "B"]

            for c in range(3):
                out[..., c], done = _run_channel_chunked(
                    stretched[..., c],
                    models=models,
                    params=params,
                    progress_cb=progress_cb,
                    progress_start=done,
                    progress_total=total,
                    stage_name=f"Dark Star removal ({channel_names[c]})",
                )

            starless = out

        # ------------------------------------------------------------------
        # color_only
        # ------------------------------------------------------------------
        elif path == "color_only":
            total = _chunk_count(stretched.shape[0], stretched.shape[1], chunk_size, overlap)

            starless, _done = _run_rgb_chunked_with_model(
                stretched,
                model=models.color_model,
                models=models,
                params=params,
                progress_cb=progress_cb,
                progress_start=0,
                progress_total=total,
                stage_name="Dark Star color model",
            )

        # ------------------------------------------------------------------
        # hybrid_luma_color
        # ------------------------------------------------------------------
        else:
            n_chunks_rgb = _chunk_count(stretched.shape[0], stretched.shape[1], chunk_size, overlap)
            n_chunks_l = n_chunks_rgb              # the luminance plane has the same size
            total = n_chunks_l + n_chunks_rgb

            # robust mono luminance
            lum = _compute_luminance_rec709(stretched)
            starless_lum, done = _run_channel_chunked(
                lum,
                models=models,
                params=params,
                progress_cb=progress_cb,
                progress_start=0,
                progress_total=total,
                stage_name="Dark Star luminance",
            )

            # color model RGB
            starless_color, done = _run_rgb_chunked_with_model(
                stretched,
                model=models.color_model,
                models=models,
                params=params,
                progress_cb=progress_cb,
                progress_start=done,
                progress_total=total,
                stage_name="Dark Star color model",
            )

            # recombine robust mono luminance into color-model chroma
            starless = _recombine_luminance_linear_scale(starless_color, starless_lum)

        if stretch_needed:
            starless = unstretch_image_unlinked_rgb(starless, orig_meds, orig_min)

        starless = np.clip(starless, 0.0, 1.0).astype(np.float32, copy=False)

        stars_only = None
        if params.output_stars_only:
            stars_only = _compute_stars_only(img3, starless, params.mode)

        return starless, stars_only, False

    return _cc5_namespace(locals())


def _cc5_build_denoise_engine():
    """From SASpro: src/setiastro/saspro/cosmicclarity_engines/denoise_engine.py (2 definitions, copied unchanged)."""
    import numpy as np
    channel_medians = _CC5._fastops.channel_medians
    stretch_median = _CC5._stretch_guard.stretch_median

    def stretch_image_unlinked(image: np.ndarray, target_median: float = 0.25):
        x = np.asarray(image, np.float32).copy()
        orig_min = float(np.min(x))
        x -= orig_min

        t = float(target_median)

        # Each median is bounded by stretch_median so a full-disc image is not driven
        # against 1.0 (_stretch_guard). orig_meds holds the medians actually used:
        # unstretch_image_unlinked inverts with them.
        if x.ndim == 2:
            m0 = float(np.median(x))
            if m0 != 0.0:
                m0 = stretch_median(x, m0, t)
            orig_meds = [m0]
            if m0 != 0.0:
                denom = (m0 * (t + x - 1.0) - t * x)
                # avoid divide-by-zero
                x = np.where(np.abs(denom) > 1e-12, ((m0 - 1.0) * t * x) / denom, x)
            return x, orig_min, orig_meds

        orig_meds = [float(m) for m in channel_medians(x[..., :3])]
        for c in range(3):
            if orig_meds[c] != 0.0:
                orig_meds[c] = stretch_median(x[..., c], orig_meds[c], t)
            m0 = float(orig_meds[c])
            if m0 != 0.0:
                denom = (m0 * (t + x[..., c] - 1.0) - t * x[..., c])
                x[..., c] = np.where(np.abs(denom) > 1e-12, ((m0 - 1.0) * t * x[..., c]) / denom, x[..., c])
        return x, orig_min, orig_meds

    def unstretch_image_unlinked(image: np.ndarray, orig_meds, orig_min: float, target_median: float = 0.25):
        y = np.asarray(image, np.float32).copy()
        t = float(target_median)

        def inv(yc: np.ndarray, m0: float) -> np.ndarray:
            # x = y*m0*(t-1) / ( t*(m0 - 1 + y) - y*m0 )
            denom = (t * (m0 - 1.0 + yc) - yc * m0)
            num = (yc * m0 * (t - 1.0))
            return np.where(np.abs(denom) > 1e-12, num / denom, yc)

        if y.ndim == 2:
            m0 = float(orig_meds[0])
            if m0 != 0.0:
                y = inv(y, m0)
            y += float(orig_min)
            return y

        for c in range(3):
            m0 = float(orig_meds[c])
            if m0 != 0.0:
                y[..., c] = inv(y[..., c], m0)

        y += float(orig_min)
        return y

    return _cc5_namespace(locals())


def _cc5_build_sharpen_engine():
    """From SASpro: src/setiastro/saspro/cosmicclarity_engines/sharpen_engine.py (2 definitions, copied unchanged)."""
    import numpy as np
    channel_medians = _CC5._fastops.channel_medians
    stretch_median = _CC5._stretch_guard.stretch_median

    def stretch_image_unlinked_rgb(image_rgb: np.ndarray, target_median: float = 0.25):
        """
        Returns (stretched, orig_min, orig_meds, used_meds). used_meds are the
        medians each channel was stretched by: the true median, or a higher one
        where stretch_median bounded the stretch (a full-disc image, which the
        plain stretch would drive against 1.0).
        """
        x = image_rgb.astype(np.float32, copy=True)
        orig_min = float(np.min(x))
        x -= orig_min
        orig_meds = [float(m) for m in channel_medians(x[..., :3])]
        used_meds = list(orig_meds)
        for c in range(3):
            m = orig_meds[c]
            if m != 0:
                m = used_meds[c] = stretch_median(x[..., c], m, target_median)
                x[..., c] = ((m - 1) * target_median * x[..., c]) / (
                    m * (target_median + x[..., c] - 1) - target_median * x[..., c]
                )
        x = np.clip(x, 0, 1)
        return x, orig_min, orig_meds, used_meds

    def unstretch_image_unlinked_rgb(image_rgb: np.ndarray, orig_meds, orig_min: float, was_mono: bool,
                                     used_meds=None, target_median: float = 0.25):
        """
        A channel stretched by its own median maps its current median back to
        that median, as before. A channel whose stretch was bounded (used_meds
        above orig_meds) gets the exact inverse instead: its median is the dark sky
        around a disc, and mapping a sky level the nets moved slightly back to the
        original bends the curve for the whole disc (a full-disc Moon came out 50 %
        brighter, or 80 % darker after aberration correction, measured 2026-11-30).
        """
        x = image_rgb.astype(np.float32, copy=True)
        # Read before each channel is rewritten; the channels are independent.
        meds_now = channel_medians(x[..., :3])
        t = float(target_median)
        for c in range(3):
            m_now = float(meds_now[c])
            m0 = float(orig_meds[c])
            mu = m0 if used_meds is None else float(used_meds[c])
            if mu > m0:
                x[..., c] = ((t - 1) * mu * x[..., c]) / (
                    t * (mu + x[..., c] - 1) - mu * x[..., c]
                )
            elif m_now != 0 and m0 != 0:
                x[..., c] = ((m_now - 1) * m0 * x[..., c]) / (
                    m_now * (m0 + x[..., c] - 1) - m0 * x[..., c]
                )
        x += float(orig_min)
        x = np.clip(x, 0, 1)
        if was_mono:
            x = np.mean(x, axis=2, keepdims=True)
        return x

    return _cc5_namespace(locals())


def _cc5_build_shared():
    """Siril: the parts that need only numpy and torch: the AI4 code uses them too (tiling, borders,
    the soft-blend stitch, autocast and DarkStar's network), so they are built whatever happens to AI5."""
    _CC5.remove_stars = _cc5_build_remove_stars()
    _CC5._backend_guard = _cc5_build_backend_guard()
    _CC5._fastops = _cc5_build_fastops()
    _CC5._stretch_guard = _cc5_build_stretch_guard()
    _CC5._tlc = _cc5_build_tlc()
    _CC5.darkstar_engine = _cc5_build_darkstar_engine()
    _CC5.denoise_engine = _cc5_build_denoise_engine()
    _CC5.sharpen_engine = _cc5_build_sharpen_engine()


def _cc5_build_all():
    """Build the AI5 parts, in the order they need each other. The script calls this inside try / except."""
    _CC5.ai5_license = _cc5_build_ai5_license()
    _CC5.ai5_dust = _cc5_build_ai5_dust()
    _CC5.ai5_superres = _cc5_build_ai5_superres()
    _CC5.ai5_engine = _cc5_build_ai5_engine()
    _CC5.ai5_onnx = _cc5_build_ai5_onnx()
    _CC5.ai5_spikes = _cc5_build_ai5_spikes()
    _CC5.ai5_star_colour = _cc5_build_ai5_star_colour()


_cc5_build_shared()

# Build the AI5 engine now. A missing package (cryptography, scipy, opencv) can only switch AI5 off:
# AI4 uses only the shared parts built above.
try:
    _cc5_build_all()
    _CC5_ERROR = ""
except ImportError as _cc5_exc:
    _CC5_ERROR = (f"a Python package it needs could not be loaded ({_cc5_exc}). "
                  "Run the script again so that Siril can install it.")
except Exception as _cc5_exc:
    _CC5_ERROR = f"{type(_cc5_exc).__name__}: {_cc5_exc}"


# =============================================================================
# Entry point
# =============================================================================

def main() -> None:
    # Detect CLI mode: any argument that isn't a Siril/Qt internal flag
    cli_argv = [a for a in sys.argv[1:]
                if not a.startswith("-psn") and not a.startswith("--siril")]

    if cli_argv and cli_argv[0] not in ("--help", "-h", "--version"):
        # Headless / CLI path
        sys.exit(run_cli(cli_argv))

    elif "--help" in cli_argv or "-h" in cli_argv:
        _build_arg_parser().print_help()
        sys.exit(0)

    # --- GUI path ---
    try:
        siril = s.SirilInterface()
        siril.connect()
    except s.SirilConnectionError:
        app = QApplication.instance() or QApplication(sys.argv)
        QMessageBox.critical(None, "Connection error",
                             "Could not connect to Siril.\n"
                             "Please run this script from within Siril.")
        sys.exit(1)

    try:
        siril.cmd("requires", "1.4.2")
    except Exception as exc:
        app = QApplication.instance() or QApplication(sys.argv)
        QMessageBox.critical(None, "Version error", str(exc))
        siril.disconnect()
        sys.exit(1)

    if not siril.is_image_loaded():
        app = QApplication.instance() or QApplication(sys.argv)
        QMessageBox.critical(None, "No image",
                             "No image is currently loaded in Siril.\n"
                             "Please open an image before running Cosmic Clarity.")
        siril.disconnect()
        sys.exit(1)

    set_siril_iface(siril)
    init_models_dir(siril)

    app = QApplication.instance() or QApplication(sys.argv)
    gui = CosmicClarityGUI(siril)
    gui.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()



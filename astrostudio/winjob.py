"""Tie every process the engine starts (Siril, StarNet, Cosmic Clarity, GraXpert) to the engine's own lifetime.

On Windows a killed parent does not take its children with it, and Siril starts its Python scripts in a way that
`taskkill /T` can miss once the middle process has gone. A Job Object with KILL_ON_JOB_CLOSE fixes that: the
engine puts itself in the job, children inherit it, and when the engine dies for any reason (Stop button, crash,
closed window) Windows closes the job handle and ends every process still in it.
"""
import ctypes
import os
import sys
from ctypes import wintypes

_job = None   # keep the handle alive for the life of the process


class _BasicLimit(ctypes.Structure):
    _fields_ = [('PerProcessUserTimeLimit', ctypes.c_int64), ('PerJobUserTimeLimit', ctypes.c_int64),
                ('LimitFlags', wintypes.DWORD), ('MinimumWorkingSetSize', ctypes.c_size_t),
                ('MaximumWorkingSetSize', ctypes.c_size_t), ('ActiveProcessLimit', wintypes.DWORD),
                ('Affinity', ctypes.c_size_t), ('PriorityClass', wintypes.DWORD),
                ('SchedulingClass', wintypes.DWORD)]


class _IoCounters(ctypes.Structure):
    _fields_ = [(n, ctypes.c_uint64) for n in ('ReadOperationCount', 'WriteOperationCount', 'OtherOperationCount',
                                                'ReadTransferCount', 'WriteTransferCount', 'OtherTransferCount')]


class _ExtLimit(ctypes.Structure):
    _fields_ = [('BasicLimitInformation', _BasicLimit), ('IoInfo', _IoCounters),
                ('ProcessMemoryLimit', ctypes.c_size_t), ('JobMemoryLimit', ctypes.c_size_t),
                ('PeakProcessMemoryUsed', ctypes.c_size_t), ('PeakJobMemoryUsed', ctypes.c_size_t)]


JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
JobObjectExtendedLimitInformation = 9


def kill_children_with_me():
    """Best effort: returns True when the job is in place. Never raises."""
    global _job
    if os.name != 'nt' or _job is not None:
        return _job is not None
    try:
        k32 = ctypes.WinDLL('kernel32', use_last_error=True)
        k32.CreateJobObjectW.restype = wintypes.HANDLE
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        job = k32.CreateJobObjectW(None, None)
        if not job:
            return False
        info = _ExtLimit()
        info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not k32.SetInformationJobObject(wintypes.HANDLE(job), JobObjectExtendedLimitInformation,
                                           ctypes.byref(info), ctypes.sizeof(info)):
            k32.CloseHandle(wintypes.HANDLE(job))
            return False
        if not k32.AssignProcessToJobObject(wintypes.HANDLE(job), wintypes.HANDLE(k32.GetCurrentProcess())):
            k32.CloseHandle(wintypes.HANDLE(job))
            return False
        _job = job
        return True
    except Exception as e:  # noqa: BLE001
        print(f'   (could not create job object: {e})', file=sys.stderr)
        return False

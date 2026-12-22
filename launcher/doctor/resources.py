"""La mémoire et le disque qu'il faut aux conteneurs."""

import ctypes
import os
import shutil
from collections.abc import Callable

from launcher.doctor.context import DoctorContext
from launcher.doctor.finding import Finding, Level

GIB_BYTES = 1024**3
MEMORY_MIN_BYTES = 2 * GIB_BYTES
MEMORY_ADVISED_BYTES = 4 * GIB_BYTES
DISK_FREE_MIN_BYTES = 3 * GIB_BYTES
DISK_FREE_ADVISED_BYTES = 10 * GIB_BYTES
_MACHINE_MEMORY = "podman machine stop && podman machine set --memory 6144 && podman machine start"
_ENGINE_FORMAT = {True: "{{.Host.MemTotal}}", False: "{{.MemTotal}}"}


def _windows_memory_bytes() -> int:
    class MemoryStatus(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (name, ctypes.c_ulonglong) for name in ("total", "free", "a", "b", "c", "d", "e")
        ]

    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    return status.total


def host_memory_bytes(context: DoctorContext) -> int:
    """La mémoire de la machine, 0 si le système ne la dit pas."""
    if context.platform == "darwin":
        answer = context.run(["sysctl", "-n", "hw.memsize"]).stdout.strip()
        return int(answer) if answer.isdigit() else 0
    if context.platform == "win32":
        return _windows_memory_bytes() if os.name == "nt" else 0
    try:
        return os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    except (ValueError, OSError):
        return 0


def _available_memory_bytes(context: DoctorContext) -> int:
    """Ce que le moteur peut donner : sa machine virtuelle sous Windows et macOS."""
    command = context.engine_command
    if context.engine_answers:
        format_option = _ENGINE_FORMAT[context.is_podman]
        answer = context.run([*command, "info", "--format", format_option]).stdout.strip()
        if answer.isdigit():
            return int(answer)
    return host_memory_bytes(context)


def check_memory(context: DoctorContext) -> list[Finding]:
    total = _available_memory_bytes(context)
    if not total:
        return [Finding(Level.WARNING, "La mémoire disponible n'a pas pu être lue.")]
    shown = f"{total / GIB_BYTES:.1f} Go de mémoire pour les conteneurs"
    if total >= MEMORY_ADVISED_BYTES:
        return [Finding(Level.OK, f"{shown}.")]
    is_virtual = context.platform in ("darwin", "win32") and context.is_podman
    fix = _MACHINE_MEMORY if is_virtual else "Fermer des programmes ou agrandir la mémoire"
    if total < MEMORY_MIN_BYTES:
        return [Finding(Level.BLOCKING, f"Seulement {shown} : il en faut 2 au moins.", fix)]
    return [Finding(Level.WARNING, f"{shown} : 4 Go sont conseillés.", fix)]


def check_disk(context: DoctorContext, usage: Callable = shutil.disk_usage) -> list[Finding]:
    free = usage(context.root).free
    shown = f"{free / GIB_BYTES:.1f} Go libres sur le disque"
    engine = context.engine_command[0] if context.engine_command else "podman"
    fix = f"{engine} image prune  (puis vider la corbeille et les gros fichiers inutiles)"
    if free < DISK_FREE_MIN_BYTES:
        message = f"Seulement {shown} : les images ne pourront pas être construites."
        return [Finding(Level.BLOCKING, message, fix)]
    if free < DISK_FREE_ADVISED_BYTES:
        return [Finding(Level.WARNING, f"{shown} : 10 Go sont conseillés.", fix)]
    return [Finding(Level.OK, f"{shown}.")]

"""USB device discovery and ISO writing.

Refuses to write to non-removable / non-USB disks as a hard safety guarantee.
Works on Linux and Windows. Linux uses lsblk; Windows uses PowerShell Get-Disk.
"""

from __future__ import annotations

import json
import logging
import os
import platform
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger(__name__)

CHUNK = 4 * 1024 * 1024  # 4 MiB


@dataclass
class UsbDevice:
    path: str       # /dev/sdX (Linux) or \\.\PhysicalDriveN (Windows)
    model: str
    size_bytes: int
    removable: bool
    bus: str        # usb / sata / nvme / ...

    @property
    def size_human(self) -> str:
        size = float(self.size_bytes)
        for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
            if size < 1024 or unit == "TiB":
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TiB"


class NotARemovableUsb(Exception):
    """The target device is not a removable USB disk."""


def list_usb() -> list[UsbDevice]:
    """Return removable USB block devices."""
    system = platform.system()
    if system == "Linux":
        return _list_usb_linux()
    if system == "Windows":
        return _list_usb_windows()
    raise NotImplementedError(f"unsupported platform: {system}")


def _list_usb_linux() -> list[UsbDevice]:
    out = subprocess.run(
        ["lsblk", "-d", "-b", "-o", "NAME,SIZE,TRAN,RM,MODEL", "--json"],
        check=True, capture_output=True, text=True,
    ).stdout
    data = json.loads(out)
    devices: list[UsbDevice] = []
    for d in data.get("blockdevices", []):
        if d.get("tran") != "usb":
            continue
        if str(d.get("rm")) not in ("1", "True", "true"):
            continue
        devices.append(UsbDevice(
            path=f"/dev/{d['name']}",
            model=(d.get("model") or "").strip() or "Unknown",
            size_bytes=int(d.get("size") or 0),
            removable=True,
            bus="usb",
        ))
    return devices


def _list_usb_windows() -> list[UsbDevice]:
    ps = (
        "Get-Disk | Where-Object { $_.BusType -eq 'USB' } | "
        "Select-Object Number,FriendlyName,Size,IsBoot,IsSystem,BusType | "
        "ConvertTo-Json -Compress"
    )
    proc = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", ps],
        check=True, capture_output=True, text=True,
    )
    raw = proc.stdout.strip()
    if not raw:
        return []
    parsed = json.loads(raw)
    if isinstance(parsed, dict):
        parsed = [parsed]
    devices: list[UsbDevice] = []
    for d in parsed:
        if d.get("IsBoot") or d.get("IsSystem"):
            continue
        devices.append(UsbDevice(
            path=rf"\\.\PhysicalDrive{d['Number']}",
            model=(d.get("FriendlyName") or "").strip() or "Unknown",
            size_bytes=int(d.get("Size") or 0),
            removable=True,
            bus="usb",
        ))
    return devices


def assert_safe_target(path: str) -> UsbDevice:
    """Raise if `path` is not in the discovered USB device list."""
    candidates = list_usb()
    for dev in candidates:
        if os.path.normcase(dev.path) == os.path.normcase(path):
            return dev
    available = ", ".join(d.path for d in candidates) or "<none>"
    raise NotARemovableUsb(
        f"refusing to write to {path}: not a removable USB device. "
        f"USB candidates detected: {available}"
    )


def write_iso(iso: Path, target: str, progress_cb=None) -> None:
    """Write an ISO image to a USB block device.

    Verifies the target is in the USB whitelist before any write.
    """
    if not iso.exists():
        raise FileNotFoundError(iso)
    dev = assert_safe_target(target)
    iso_size = iso.stat().st_size
    if iso_size > dev.size_bytes:
        raise ValueError(
            f"ISO is {iso_size} bytes but {target} is only {dev.size_bytes} bytes"
        )

    log.info("writing %s (%d bytes) -> %s [%s, %s]", iso, iso_size, target, dev.model, dev.size_human)

    written = 0
    if platform.system() == "Windows":
        # On Windows we need a binary write to the raw \\.\PhysicalDriveN handle.
        # The drive must not be in use by another process.
        with iso.open("rb") as src, open(target, "rb+") as dst:
            while chunk := src.read(CHUNK):
                dst.write(chunk)
                written += len(chunk)
                if progress_cb is not None:
                    progress_cb(written, iso_size)
            dst.flush()
            os.fsync(dst.fileno()) if hasattr(os, "fsync") else None
    else:
        # POSIX: open with O_DIRECT? Skip — keeps it portable.
        with iso.open("rb") as src, open(target, "wb") as dst:
            while chunk := src.read(CHUNK):
                dst.write(chunk)
                written += len(chunk)
                if progress_cb is not None:
                    progress_cb(written, iso_size)
            dst.flush()
            os.fsync(dst.fileno())
        # Sync to flush kernel buffers
        subprocess.run(["sync"], check=False)

    log.info("write complete: %d bytes", written)


def confirm_typed(expected: str, prompt_fn=None) -> bool:
    """Require the user to type `expected` exactly (case-sensitive)."""
    prompt = prompt_fn or input
    msg = f"Type {expected!r} to confirm: "
    return prompt(msg).strip() == expected

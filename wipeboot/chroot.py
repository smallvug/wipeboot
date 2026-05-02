"""chroot helpers — extract minirootfs and install packages with apk."""

from __future__ import annotations

import logging
import shutil
import subprocess
import tarfile
from pathlib import Path

log = logging.getLogger(__name__)


class ChrootError(RuntimeError):
    pass


def require_linux() -> None:
    import sys

    if sys.platform != "linux":
        raise ChrootError(
            "chroot-based builds require Linux. On Windows, use WSL2 or a "
            "Linux container."
        )


def extract_minirootfs(tarball: Path, dest: Path) -> None:
    """Extract Alpine minirootfs into dest (must be empty)."""
    if dest.exists() and any(dest.iterdir()):
        raise ChrootError(f"destination {dest} is not empty")
    dest.mkdir(parents=True, exist_ok=True)
    log.info("extracting %s into %s", tarball, dest)
    # Pipe through tar(1) so xattrs/owners are preserved (tarfile does not
    # restore numeric ownership reliably as non-root).
    subprocess.run(
        ["tar", "-xzf", str(tarball), "-C", str(dest)],
        check=True,
    )


def prepare_chroot(root: Path) -> None:
    """Mount /proc, /sys, /dev for chroot apk operations."""
    require_linux()
    for fs, opts in (
        ("proc", ["-t", "proc", "proc"]),
        ("sysfs", ["-t", "sysfs", "sys"]),
    ):
        target = root / fs.removesuffix("fs")
        target.mkdir(parents=True, exist_ok=True)
        subprocess.run(["mount", *opts, str(target)], check=True)
    # bind-mount /dev for apk's mknod-less workflow
    (root / "dev").mkdir(parents=True, exist_ok=True)
    subprocess.run(["mount", "--bind", "/dev", str(root / "dev")], check=True)
    # resolv.conf for network access
    src = Path("/etc/resolv.conf")
    if src.exists():
        shutil.copy2(src, root / "etc/resolv.conf")


def teardown_chroot(root: Path) -> None:
    """Best-effort umount of bind mounts. Never raise."""
    for sub in ("dev", "sys", "proc"):
        target = root / sub
        try:
            subprocess.run(["umount", str(target)], check=False)
        except Exception:  # noqa: BLE001
            log.warning("failed to umount %s", target)


def run_in_chroot(root: Path, cmd: list[str]) -> None:
    """Run a command inside the chroot."""
    require_linux()
    log.info("chroot %s: %s", root, " ".join(cmd))
    subprocess.run(["chroot", str(root), *cmd], check=True)


def apk_add(root: Path, packages: list[str]) -> None:
    """Install packages with apk inside the chroot."""
    if not packages:
        return
    run_in_chroot(root, ["apk", "update"])
    run_in_chroot(root, ["apk", "add", "--no-cache", *packages])


def copy_overlay(overlay: Path, root: Path) -> None:
    """Copy overlay tree into the chroot, preserving permissions."""
    if not overlay.exists():
        log.warning("overlay dir %s missing, skipping", overlay)
        return
    log.info("copying overlay %s into %s", overlay, root)
    # cp -a preserves perms, links, timestamps; faster than shutil for this.
    subprocess.run(["cp", "-a", f"{overlay}/.", str(root)], check=True)
    # Ensure scripts in /usr/local/bin are executable
    bin_dir = root / "usr/local/bin"
    if bin_dir.exists():
        for f in bin_dir.iterdir():
            f.chmod(0o755)

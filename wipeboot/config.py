"""Build-time configuration: Alpine version, mirrors, package list."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

ALPINE_VERSION = "3.21"
ALPINE_PATCH = "0"
ALPINE_ARCH = "x86_64"
ALPINE_MIRROR = "https://dl-cdn.alpinelinux.org/alpine"

MINIROOTFS_FILENAME = f"alpine-minirootfs-{ALPINE_VERSION}.{ALPINE_PATCH}-{ALPINE_ARCH}.tar.gz"
MINIROOTFS_URL = (
    f"{ALPINE_MIRROR}/v{ALPINE_VERSION}/releases/{ALPINE_ARCH}/{MINIROOTFS_FILENAME}"
)
MINIROOTFS_SHA256_URL = MINIROOTFS_URL + ".sha256"

APK_PACKAGES: list[str] = [
    # core utilities
    "alpine-base",
    "busybox-extras",
    "util-linux",
    "e2fsprogs",
    "dosfstools",
    # disk inspection
    "smartmontools",
    "lsblk",
    # erase tools
    "nvme-cli",
    "hdparm",
    "sedutil",
    "shred",
    # TUI
    "dialog",
    "newt",  # provides whiptail
    # boot infrastructure
    "linux-lts",
    "linux-firmware-none",
    "mkinitfs",
    "syslinux",
    "grub",
    "grub-efi",
    "xorriso",
    # network for debugging only
    "iproute2",
    "openssh-client",
]


@dataclass(frozen=True)
class BuildConfig:
    """Inputs for one ISO build."""

    work_dir: Path
    output_iso: Path
    cache_dir: Path = field(default_factory=lambda: Path.home() / ".cache" / "wipeboot")
    label: str = "WIPEBOOT"
    keep_work: bool = False

    def __post_init__(self) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.output_iso.parent.mkdir(parents=True, exist_ok=True)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
OVERLAY_DIR = PROJECT_ROOT / "overlay"

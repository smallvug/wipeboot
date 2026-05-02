"""Build the bootable ISO with xorriso (UEFI + Legacy BIOS hybrid)."""

from __future__ import annotations

import logging
import shutil
import subprocess
from pathlib import Path

from wipeboot.alpine import download
from wipeboot.chroot import (
    apk_add,
    copy_overlay,
    extract_minirootfs,
    prepare_chroot,
    require_linux,
    teardown_chroot,
)
from wipeboot.config import APK_PACKAGES, OVERLAY_DIR, BuildConfig

log = logging.getLogger(__name__)

XORRISO_BIN = "xorriso"
ISOHDPFX = "/usr/share/syslinux/isohdpfx.bin"


def _check_tool(name: str) -> None:
    if shutil.which(name) is None:
        raise RuntimeError(
            f"required tool {name!r} not found on PATH. "
            "Install xorriso, syslinux, mtools, e2fsprogs."
        )


def _generate_initramfs(root: Path) -> None:
    """Regenerate initramfs inside the chroot so installed kernel modules are picked up."""
    subprocess.run(
        ["chroot", str(root), "sh", "-c",
         "ls /lib/modules >/dev/null 2>&1 && mkinitfs $(ls /lib/modules | head -n1) || true"],
        check=True,
    )


def build(cfg: BuildConfig, progress_cb=None) -> Path:
    """Top-level build entry point. Returns the path to the produced ISO."""
    require_linux()
    for tool in (XORRISO_BIN, "tar", "chroot", "mount", "umount", "cp"):
        _check_tool(tool)

    work = cfg.work_dir
    rootfs = work / "rootfs"
    iso_root = work / "iso"

    if work.exists():
        log.info("clearing work dir %s", work)
        shutil.rmtree(work)
    work.mkdir(parents=True)
    iso_root.mkdir()

    log.info("step 1/5: download Alpine minirootfs")
    tarball = download(cfg.cache_dir, progress_cb=progress_cb)

    log.info("step 2/5: extract rootfs")
    extract_minirootfs(tarball, rootfs)

    log.info("step 3/5: install packages with apk")
    prepare_chroot(rootfs)
    try:
        apk_add(rootfs, APK_PACKAGES)
        log.info("step 4/5: copy overlay")
        copy_overlay(OVERLAY_DIR, rootfs)
        _generate_initramfs(rootfs)
    finally:
        teardown_chroot(rootfs)

    log.info("step 5/5: assemble ISO with xorriso")
    _stage_boot_files(rootfs, iso_root)
    _run_xorriso(iso_root, cfg.output_iso, cfg.label)

    if not cfg.keep_work:
        shutil.rmtree(work, ignore_errors=True)

    log.info("done: %s (%.1f MiB)", cfg.output_iso, cfg.output_iso.stat().st_size / (1 << 20))
    return cfg.output_iso


def _stage_boot_files(rootfs: Path, iso_root: Path) -> None:
    """Copy kernel + initramfs + bootloader configs into the ISO tree."""
    boot = iso_root / "boot"
    boot.mkdir(parents=True, exist_ok=True)
    # Copy kernel & initramfs from chroot
    for src in (rootfs / "boot").glob("vmlinuz-*"):
        shutil.copy2(src, boot / src.name)
    for src in (rootfs / "boot").glob("initramfs-*"):
        shutil.copy2(src, boot / src.name)

    # Pack the entire rootfs as squashfs for the live system
    squashfs = boot / "rootfs.sfs"
    subprocess.run(
        ["mksquashfs", str(rootfs), str(squashfs), "-comp", "xz", "-noappend"],
        check=True,
    )

    # syslinux config (Legacy BIOS)
    syslinux = iso_root / "boot/syslinux"
    syslinux.mkdir(parents=True, exist_ok=True)
    shutil.copy2("/usr/share/syslinux/isolinux.bin", syslinux / "isolinux.bin")
    shutil.copy2("/usr/share/syslinux/ldlinux.c32", syslinux / "ldlinux.c32")
    (syslinux / "syslinux.cfg").write_text(_syslinux_cfg(), encoding="utf-8")

    # GRUB EFI image (UEFI)
    grub_dir = iso_root / "boot/grub"
    grub_dir.mkdir(parents=True, exist_ok=True)
    (grub_dir / "grub.cfg").write_text(_grub_cfg(), encoding="utf-8")
    efi_img = grub_dir / "efi.img"
    _build_efi_img(grub_dir, efi_img)


def _syslinux_cfg() -> str:
    return """\
DEFAULT wipeboot
PROMPT 0
TIMEOUT 30

LABEL wipeboot
  MENU LABEL wipeboot - secure disk eraser
  KERNEL /boot/vmlinuz-lts
  APPEND initrd=/boot/initramfs-lts root=live:CDLABEL=WIPEBOOT rd.live.image quiet
"""


def _grub_cfg() -> str:
    return """\
set timeout=3
set default=0

menuentry "wipeboot - secure disk eraser" {
    linux /boot/vmlinuz-lts root=live:CDLABEL=WIPEBOOT rd.live.image quiet
    initrd /boot/initramfs-lts
}
"""


def _build_efi_img(grub_dir: Path, out: Path) -> None:
    """Create a FAT EFI System Partition image with grubx64.efi."""
    # 4 MiB FAT image
    subprocess.run(
        ["dd", "if=/dev/zero", f"of={out}", "bs=1M", "count=4"], check=True
    )
    subprocess.run(["mkfs.vfat", "-F", "12", str(out)], check=True)
    # populate /EFI/BOOT/BOOTX64.EFI using grub-mkstandalone
    subprocess.run(
        [
            "grub-mkstandalone",
            "--format=x86_64-efi",
            f"--output={grub_dir}/bootx64.efi",
            "--locales=",
            "--fonts=",
            f"boot/grub/grub.cfg={grub_dir}/grub.cfg",
        ],
        check=True,
    )
    subprocess.run(["mmd", "-i", str(out), "::EFI"], check=True)
    subprocess.run(["mmd", "-i", str(out), "::EFI/BOOT"], check=True)
    subprocess.run(
        ["mcopy", "-i", str(out), f"{grub_dir}/bootx64.efi", "::EFI/BOOT/BOOTX64.EFI"],
        check=True,
    )


def _run_xorriso(iso_root: Path, output: Path, label: str) -> None:
    cmd = [
        XORRISO_BIN,
        "-as", "mkisofs",
        "-iso-level", "3",
        "-V", label,
        "-o", str(output),
        "-isohybrid-mbr", ISOHDPFX,
        "-c", "boot/syslinux/boot.cat",
        "-b", "boot/syslinux/isolinux.bin",
        "-no-emul-boot", "-boot-load-size", "4", "-boot-info-table",
        "-eltorito-alt-boot",
        "-e", "boot/grub/efi.img",
        "-no-emul-boot",
        "-isohybrid-gpt-basdat",
        str(iso_root),
    ]
    log.info("xorriso: %s", " ".join(cmd))
    subprocess.run(cmd, check=True)

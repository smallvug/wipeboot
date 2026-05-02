"""Download and verify the Alpine minirootfs tarball."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path

import requests

from wipeboot.config import (
    MINIROOTFS_FILENAME,
    MINIROOTFS_SHA256_URL,
    MINIROOTFS_URL,
)

log = logging.getLogger(__name__)

CHUNK_SIZE = 1 << 16  # 64 KiB


class ChecksumMismatch(Exception):
    """Raised when the downloaded tarball's SHA256 does not match upstream."""


def fetch_expected_sha256(url: str = MINIROOTFS_SHA256_URL) -> str:
    """Fetch the official .sha256 file and return the expected hex digest."""
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    # format: "<sha256>  <filename>\n"
    digest = resp.text.strip().split()[0].lower()
    if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError(f"unexpected sha256 content from {url}: {resp.text!r}")
    return digest


def sha256_of_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(CHUNK_SIZE):
            h.update(chunk)
    return h.hexdigest()


def download(
    cache_dir: Path,
    url: str = MINIROOTFS_URL,
    filename: str = MINIROOTFS_FILENAME,
    expected_sha256: str | None = None,
    progress_cb=None,
) -> Path:
    """Download minirootfs into cache_dir, verifying SHA256.

    Returns the path to the verified tarball. If a cached file already
    matches the expected checksum, no network request is made.
    """
    cache_dir.mkdir(parents=True, exist_ok=True)
    target = cache_dir / filename

    if expected_sha256 is None:
        log.info("fetching expected sha256 from %s", MINIROOTFS_SHA256_URL)
        expected_sha256 = fetch_expected_sha256()

    expected_sha256 = expected_sha256.lower()

    if target.exists():
        actual = sha256_of_file(target)
        if actual == expected_sha256:
            log.info("cache hit for %s", target.name)
            return target
        log.warning("cached file checksum mismatch, re-downloading")
        target.unlink()

    log.info("downloading %s", url)
    with requests.get(url, stream=True, timeout=120) as resp:
        resp.raise_for_status()
        total = int(resp.headers.get("content-length", 0))
        downloaded = 0
        tmp = target.with_suffix(target.suffix + ".part")
        with tmp.open("wb") as f:
            for chunk in resp.iter_content(chunk_size=CHUNK_SIZE):
                if not chunk:
                    continue
                f.write(chunk)
                downloaded += len(chunk)
                if progress_cb is not None:
                    progress_cb(downloaded, total)
        tmp.rename(target)

    actual = sha256_of_file(target)
    if actual != expected_sha256:
        target.unlink(missing_ok=True)
        raise ChecksumMismatch(
            f"sha256 mismatch for {filename}: expected {expected_sha256}, got {actual}"
        )
    log.info("verified %s (sha256 %s)", target.name, actual)
    return target

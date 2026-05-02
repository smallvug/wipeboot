"""Tests for wipeboot.alpine — checksum verification and caching logic."""

from __future__ import annotations

import hashlib
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from wipeboot import alpine


def test_sha256_of_file(tmp_path: Path) -> None:
    f = tmp_path / "sample.bin"
    f.write_bytes(b"hello world")
    expected = hashlib.sha256(b"hello world").hexdigest()
    assert alpine.sha256_of_file(f) == expected


def test_fetch_expected_sha256_parses_official_format() -> None:
    fake_text = (
        "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08  "
        "alpine-minirootfs-3.21.0-x86_64.tar.gz\n"
    )
    with patch("wipeboot.alpine.requests.get") as get:
        get.return_value = MagicMock(text=fake_text, raise_for_status=lambda: None)
        digest = alpine.fetch_expected_sha256("http://example/sha256")
    assert digest == "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"


def test_fetch_expected_sha256_rejects_garbage() -> None:
    with patch("wipeboot.alpine.requests.get") as get:
        get.return_value = MagicMock(text="not-a-checksum  file\n", raise_for_status=lambda: None)
        with pytest.raises(ValueError):
            alpine.fetch_expected_sha256("http://example/sha256")


def test_download_uses_cache_on_match(tmp_path: Path) -> None:
    payload = b"alpine bytes"
    digest = hashlib.sha256(payload).hexdigest()
    cached = tmp_path / "alpine.tar.gz"
    cached.write_bytes(payload)

    with patch("wipeboot.alpine.requests.get") as get:
        result = alpine.download(
            cache_dir=tmp_path,
            url="http://example/alpine.tar.gz",
            filename="alpine.tar.gz",
            expected_sha256=digest,
        )

    get.assert_not_called()
    assert result == cached


def test_download_replaces_corrupt_cache(tmp_path: Path) -> None:
    good = b"good"
    digest = hashlib.sha256(good).hexdigest()
    bad = tmp_path / "alpine.tar.gz"
    bad.write_bytes(b"corrupt")

    fake_resp = MagicMock()
    fake_resp.headers = {"content-length": str(len(good))}
    fake_resp.iter_content = lambda chunk_size: [good]
    fake_resp.raise_for_status = lambda: None
    fake_resp.__enter__ = lambda self: self
    fake_resp.__exit__ = lambda self, *a: False

    with patch("wipeboot.alpine.requests.get", return_value=fake_resp):
        result = alpine.download(
            cache_dir=tmp_path,
            url="http://example/alpine.tar.gz",
            filename="alpine.tar.gz",
            expected_sha256=digest,
        )

    assert result.read_bytes() == good


def test_download_raises_on_checksum_mismatch(tmp_path: Path) -> None:
    fake_resp = MagicMock()
    fake_resp.headers = {"content-length": "5"}
    fake_resp.iter_content = lambda chunk_size: [b"hello"]
    fake_resp.raise_for_status = lambda: None
    fake_resp.__enter__ = lambda self: self
    fake_resp.__exit__ = lambda self, *a: False

    with patch("wipeboot.alpine.requests.get", return_value=fake_resp):
        with pytest.raises(alpine.ChecksumMismatch):
            alpine.download(
                cache_dir=tmp_path,
                url="http://example/alpine.tar.gz",
                filename="alpine.tar.gz",
                expected_sha256="0" * 64,
            )

    assert not (tmp_path / "alpine.tar.gz").exists()

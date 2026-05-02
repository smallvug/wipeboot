"""Tests for wipeboot.usb — safety guard and listing."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from wipeboot import usb


def test_assert_safe_target_accepts_listed_device() -> None:
    fake = [usb.UsbDevice(
        path="/dev/sdz", model="Sandisk", size_bytes=8 * 1024**3,
        removable=True, bus="usb",
    )]
    with patch("wipeboot.usb.list_usb", return_value=fake):
        dev = usb.assert_safe_target("/dev/sdz")
    assert dev.model == "Sandisk"


def test_assert_safe_target_rejects_unlisted_device() -> None:
    fake = [usb.UsbDevice(
        path="/dev/sdz", model="Sandisk", size_bytes=8 * 1024**3,
        removable=True, bus="usb",
    )]
    with patch("wipeboot.usb.list_usb", return_value=fake):
        with pytest.raises(usb.NotARemovableUsb):
            usb.assert_safe_target("/dev/sda")  # internal disk!


def test_assert_safe_target_rejects_when_no_usb_present() -> None:
    with patch("wipeboot.usb.list_usb", return_value=[]):
        with pytest.raises(usb.NotARemovableUsb):
            usb.assert_safe_target("/dev/sda")


def test_size_human_formatting() -> None:
    d = usb.UsbDevice(path="x", model="y", size_bytes=2 * 1024**3,
                      removable=True, bus="usb")
    assert "GiB" in d.size_human


def test_confirm_typed_matches_exactly() -> None:
    assert usb.confirm_typed("ERASE", lambda _: "ERASE")
    assert usb.confirm_typed("ERASE", lambda _: "  ERASE  ")  # whitespace is stripped
    assert not usb.confirm_typed("ERASE", lambda _: "erase")
    assert not usb.confirm_typed("ERASE", lambda _: "ERASEX")

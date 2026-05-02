"""Tests for the overlay/recommend shell script.

We invoke the script with a synthetic disk JSON and assert the recommended
command. Skipped on Windows since the script needs a POSIX shell.
"""

from __future__ import annotations

import json
import platform
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
RECOMMEND = ROOT / "overlay" / "usr" / "local" / "bin" / "recommend"

pytestmark = pytest.mark.skipif(
    platform.system() == "Windows" or shutil.which("jq") is None,
    reason="recommend script needs POSIX shell + jq",
)


def run_recommend(disk: dict) -> tuple[str, str, str]:
    """Run the recommend script with `disk` on stdin. Returns (cmd, est, reason)."""
    proc = subprocess.run(
        ["sh", str(RECOMMEND)],
        input=json.dumps(disk),
        capture_output=True,
        text=True,
        check=True,
    )
    parts = proc.stdout.strip().split("\t", 2)
    assert len(parts) == 3, f"unexpected output: {proc.stdout!r}"
    return parts[0], parts[1], parts[2]


def test_nvme_recommends_wipe_nvme() -> None:
    cmd, _, _ = run_recommend({
        "transport": "nvme", "rotational": 0, "sed_capable": 0,
    })
    assert cmd == "wipe-nvme"


def test_sata_ssd_non_sed_recommends_secure_erase() -> None:
    cmd, _, _ = run_recommend({
        "transport": "sata", "rotational": 0, "sed_capable": 0,
    })
    assert cmd == "wipe-sata-secure"


def test_sata_sed_prefers_crypto_erase() -> None:
    cmd, _, _ = run_recommend({
        "transport": "sata", "rotational": 0, "sed_capable": 1,
    })
    assert cmd == "wipe-sed"


def test_hdd_recommends_shred() -> None:
    cmd, _, _ = run_recommend({
        "transport": "sata", "rotational": 1, "sed_capable": 0,
    })
    assert cmd == "wipe-hdd"


def test_unknown_transport_with_rotational_treats_as_hdd() -> None:
    cmd, _, _ = run_recommend({
        "transport": "scsi", "rotational": 1, "sed_capable": 0,
    })
    assert cmd == "wipe-hdd"

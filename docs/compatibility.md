# Compatibility matrix

Community-reported results. File a report via the
[compatibility issue template](../.github/ISSUE_TEMPLATE/compatibility.md).

## Legend

- ✅ erase + verify both succeeded
- ⚠️ erase succeeded, verify reported anomalies
- ❌ erase failed
- 🔒 drive frozen and could not be unfrozen

## Drives

| Drive model | Type | Method | Result | Reporter | wipeboot version |
|-------------|------|--------|--------|----------|------------------|
| _no reports yet_ | | | | | |

## Laptops (boot compatibility)

| Laptop | BIOS / UEFI | Boot mode | Result | Notes |
|--------|-------------|-----------|--------|-------|
| _no reports yet_ | | | | |

## Known issues

- **ThinkPad with BIOS lock**: some ThinkPads enforce ATA HDD password and
  refuse `--security-erase` until the password is supplied via BIOS.
- **NVMe drives without sanitize**: very old or very cheap NVMe SSDs report
  `sanicap = 0`. wipeboot falls back to `nvme format -s 1`, which is weaker
  but still covers the user-addressable namespace.

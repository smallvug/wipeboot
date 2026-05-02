---
name: Compatibility report
about: Tell us whether wipeboot worked on your hardware
title: "[compat] vendor / model — drive model — RESULT"
labels: compatibility
assignees: ''
---

## Hardware

- **Laptop / desktop**: <vendor + model>
- **BIOS / UEFI vendor + version**:
- **Boot mode used**: [ ] UEFI  [ ] Legacy BIOS  [ ] Both
- **Secure Boot**: [ ] off  [ ] on (please disable and retry)

## Drive

- **Model**:
- **Firmware**:
- **Capacity**:
- **Type**: [ ] NVMe SSD  [ ] SATA SSD  [ ] HDD  [ ] SED/OPAL

## Result

- [ ] ✅ Erase completed and verified
- [ ] ⚠️ Erase completed but verify reported anomalies
- [ ] ❌ Erase failed

### Method used (if shown by wipeboot)

`wipe-...`

### `wipeboot` ISO version / commit

### Notes / errors

```
paste relevant lines from /var/log/wipe.log here
```

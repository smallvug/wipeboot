# Booting from the USB

## 1. Plug in the USB and reboot

## 2. Press the **boot menu** key during POST

| Vendor | Boot menu key | Setup key |
|--------|---------------|-----------|
| ASUS | F8 / Esc | F2 / Del |
| Acer | F12 | F2 |
| Dell | F12 | F2 |
| HP | F9 | Esc → F10 |
| Lenovo (ThinkPad) | F12 / Enter | F1 |
| Lenovo (IdeaPad) | F12 / Novo button | F2 / Novo |
| LG gram | F10 | F2 |
| MSI | F11 | Del |
| Samsung | F2 / F12 | F2 |
| Sony VAIO | Esc / F11 / Assist | F2 |
| Toshiba | F12 | F2 / Esc |
| Microsoft Surface | Volume-down + Power | Volume-up + Power |

If the menu doesn't show, enter **Setup**, change boot order to put USB first,
save, and exit.

## 3. Disable Secure Boot

wipeboot's kernel is not signed by Microsoft, so Secure Boot will reject it.

In Setup, look for **Security → Secure Boot → Disabled**, save, exit.

You can re-enable Secure Boot after you finish wiping the disk.

## 4. Choose UEFI vs Legacy

Modern laptops only offer UEFI — that's fine, the ISO is hybrid.
On older laptops with both options, **either works**. Pick whichever the
target's installed OS used (preserves the same partition table type).

## Common problems

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| USB doesn't appear in boot menu | USB 3 port quirky on old BIOS | Try a USB 2 port |
| "Verification failed: Security violation" | Secure Boot still on | Disable Secure Boot |
| Reboots immediately after splash | Boot mode mismatch | Switch UEFI ↔ Legacy in Setup |
| `nvme0` not detected by live kernel | Very new NVMe, missing module | Update wipeboot to a newer Alpine release |
| Drive shown as `frozen` | BIOS protected ATA security | wipeboot calls `unfreeze` (rtcwake suspend); if that fails, close & reopen the laptop lid |

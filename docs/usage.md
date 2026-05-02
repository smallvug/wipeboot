# Usage

## End-to-end

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│ Build ISO    │ --> │ Write to USB │ --> │ Boot target  │ --> │ Run wipe-menu│
│ (host PC)    │     │ (host PC)    │     │ (target PC)  │     │ (live env)   │
└──────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
```

## 1. Build the ISO

> Linux or WSL2 only. Native Windows supports `write` and `verify` but not
> `build` (chroot is Linux-specific).

```bash
sudo apt install xorriso syslinux mtools squashfs-tools dosfstools \
                 grub-efi-amd64-bin grub-pc-bin jq

git clone https://github.com/smallvug/wipeboot
cd wipeboot
pip install -e .
sudo wipeboot build --output dist/wipeboot.iso
```

The result is a ~150 MiB ISO at `dist/wipeboot.iso`.

## 2. Write the ISO to a USB stick

```bash
wipeboot list-usb
# Path                    Model            Size      Bus
# /dev/sdb                Sandisk Cruzer   8.0 GiB   usb
# (Windows: \\.\PhysicalDrive2)

sudo wipeboot write /dev/sdb --iso dist/wipeboot.iso
# or on Windows (PowerShell as admin):
# wipeboot write \\.\PhysicalDrive2 --iso dist\wipeboot.iso
```

`wipeboot write` will refuse any path that is not in the detected USB
candidate list.

## 3. Boot the laptop from the USB

1. Disable **Secure Boot** in BIOS/UEFI setup (the live kernel is unsigned).
2. At power-on, hit the boot menu key (see [boot-instructions.md](boot-instructions.md)).
3. Select the USB stick. wipeboot loads in a few seconds.

## 4. Erase

The TUI will:

1. Show the data-destruction warning and ask you to acknowledge.
2. List internal disks (USB devices are excluded so you can't wipe the live USB).
3. Let you pick one.
4. Recommend the right method automatically (NVMe Sanitize / ATA Secure Erase /
   SED Crypto Erase / shred).
5. Show drive model + serial + size and require you to type **`ERASE`**.
6. Run the wipe and verify a sample of sectors.

A log is written to `/var/log/wipe.log` inside the live environment. To save
it, plug in a second USB stick after the wipe and copy it off:

```sh
mount /dev/sdY1 /mnt
cp /var/log/wipe.log /mnt/
umount /mnt
```

## Power off

```
poweroff
```

## Headless / scripted use

The shell scripts in `/usr/local/bin` (`wipe-nvme`, `wipe-sata-secure`,
`wipe-sed`, `wipe-hdd`, `verify`, `detect-disks`, `recommend`) are usable
non-interactively. Combine them yourself if you need to wipe many disks
without the TUI.

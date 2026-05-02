# Safety

> wipeboot is designed for the **lawful disposal of storage you own or are
> authorized to erase**. The authors disclaim all liability for misuse,
> data loss, or hardware damage.

## What "secure erase" actually means

| Method | What it does | What it does NOT do |
|--------|--------------|---------------------|
| **NVMe Sanitize (block)** | Controller erases every NAND cell, including over-provisioning area | Cannot recover the drive's prior contents |
| **NVMe Sanitize (crypto)** | Controller destroys the media encryption key; ciphertext becomes undecryptable | The ciphertext is still on the NAND but cryptographically inert |
| **NVMe Format -s 1** | User-data erase only — sufficient for most cases, weaker than sanitize | May not touch OP cells |
| **ATA Secure Erase** | Drive firmware erases all user-addressable LBAs (and OP on most modern SSDs) | Older firmware sometimes leaves remap tables |
| **ATA Enhanced Secure Erase** | Same as above plus user-controlled regions and bad-block remaps | — |
| **SED PSID Revert** | Generates a new media key, instantly invalidating all data | Requires the PSID printed on the drive label |
| **shred (1 pass)** | Overwrites every LBA with random bytes | On SSDs, leaves data in OP cells (use a sanitize command instead) |

## Backups

There is **no recovery** after a successful wipe. Before running wipeboot:

- Boot the system normally and copy any data you want to keep to another
  drive or cloud storage.
- Verify the backup actually contains the files (not just an empty folder).
- If the disk has BitLocker / LUKS / FileVault, **save the recovery key**
  before you erase it.

## What wipeboot does NOT do

- ❌ Physically destroy the drive (use a hammer/shredder for end-of-life).
- ❌ Bypass a forgotten ATA HDD password — that's a separate problem.
- ❌ Erase a drive that the BIOS has security-locked beyond ATA Security
  state (`hdparm -I` shows "frozen" and unfreeze fails).
- ❌ Provide forensic-grade certification (no NIST 800-88 audit log signed
  by hardware, no chain-of-custody UI). Use vendor tools (e.g. Blancco) for
  formal compliance reporting.

## Threats wipeboot mitigates

- ✅ Casual recovery with file-undelete software
- ✅ Disk reuse / resale where the next user might run forensic tools
- ✅ Recovery via SSD over-provisioning area (when sanitize/secure-erase is
  used; not when only `shred` is used)

## Threats wipeboot does NOT defend against

- ❌ Nation-state-level forensic recovery from physical NAND chips after
  desoldering — for that, physical destruction is the only answer.
- ❌ Data already exfiltrated before the wipe.
- ❌ Hardware-implant or firmware-implant data caches in non-NAND storage
  (BMC, ME, embedded controllers).

## If a wipe fails

- Read `/var/log/wipe.log` — every command and exit code is recorded.
- File a [compatibility report](../.github/ISSUE_TEMPLATE/compatibility.md).
- For sensitive disposal, **fall back to physical destruction** rather than
  trusting an incomplete erase.

# wipeboot.sh — shell aliases and reminders for users who drop to a shell
alias menu='/usr/local/bin/wipe-menu'
alias disks='/usr/local/bin/detect-disks | jq .'

cat <<'EOF'
wipeboot shell — useful commands:
  menu              re-enter the wipe TUI
  disks             list candidate internal disks (JSON)
  nvme list         list NVMe drives
  hdparm -I /dev/sda  show ATA security status
  poweroff          shut down
EOF

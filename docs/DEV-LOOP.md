# Working on the phone: the short loops

Status: 2026-12-17. Replace this page, don't append. Every command is `phone <x>` from the repo; `phone help` lists all of them.

| I want to | Run | Takes |
|---|---|---|
| Know if the phone is healthy | `phone test` | 10 s |
| Change one driver and try it | edit the `.c` in the kernel tree, then `phone mod <file.c>` | about 1 min, no reboot |
| Try a kernel change | commit it in the kernel tree, then `phone try <new-name>` | build, flash, boot, test |
| Go back to the daily kernel | `phone flash home` (or `undo` for upstream's own) | 2 min |
| Put our scripts on the phone | `phone setup` (`phone setup check` only compares) | seconds |
| See what changed upstream | `phone upstream` | 10 s |
| Unlock the screen | `phone unlock` | 5 s |

## Things that make it work
- **`phone mod`** builds against the build tree's kernel and refuses if that isn't the kernel running. It checks the upload by checksum before removing anything, and puts the packaged driver back at once if the new one won't load. A restart also brings the packaged one back.
- **`phone try`** needs the kernel change committed: the commit is part of the kernel's name, and the phone's driver files are found by that name. `phone flash` installs missing driver files first, then runs `phone test` once it's back. `PHONE_NO_TEST=1` skips that.
- **`phone unlock`** types slowly, because the lock screen drops fast keys. It reads the password from `private/phone-unlock` (one line, mode 600, gitignored) or asks for it.
- Where things are: device facts `scripts/devices/lynx.sh`, files on the phone `scripts/on-phone/files.tsv`, watched upstream threads `scripts/upstream-watch.tsv`.
- Two phones, or another phone model: `PHONE_DEVICE=<name>` reads `scripts/devices/<name>.sh`.

## Mistakes already made, so they aren't repeated
- Two `<` redirects on one line: the last wins, and the phone got an empty file. Check what arrived.
- A check that can't fail proves nothing (the bootloader-restart test once matched a folder that is always there).

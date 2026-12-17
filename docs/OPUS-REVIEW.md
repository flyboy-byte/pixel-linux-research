# Review pass: check Sonnet's work (written 2026-12-16)

For a stronger model to audit before Logan's in-person session. Much of 2026-12-16 was done fast by Claude Sonnet 5.5, often while Logan
was at work. Treat every conclusion here and in the other docs as a claim to check, including the ones that sound confident.

## Paste this to start
```
Read ~/projects/phone/AGENTS.md, then docs/OPUS-REVIEW.md, and do that review. Read-only on the phone: no flashing, no rebooting,
nothing posted or pushed until I say. Lead with anything that should stop tonight's flashes, then what's wrong, then what's fine.
```

## Read in this order
1. `AGENTS.md`, `docs/DEVICES-AND-UNLOCK.md`: the rules. Slot B and userdata only, never risk a brick.
2. `docs/TONIGHT.md`: what Logan will actually do tonight.
3. `scripts/phone` (the `flash` case) and `upstream/work/tonight/`.
4. `docs/STATUS.md`, `experiments/2026-12-15-device-b-first-install.md`: state and running log.
5. `docs/FOSS.md`, `docs/TOKALOT-ON-PHONE.md`, `skills/mobile-linux/`.

## Priority 1: before anything is flashed

| Claim | How it was established | What to check |
|---|---|---|
| `1-fastboot-fix` is safe to boot and use | **Ported from cheetah's device tree. Never booted.** | Branch `omamobile-gs201-lynx-reboot-mode` (`9815bad35`, worktree `upstream/kernel/wt-lynx-reboot`). It writes PMIC (MAX77759) user memory: are the node, cell offset and `0x800000fc` right **for lynx**, against lynx's stock DT and bootloader? What happens on a normal reboot afterwards? This is the one I'd read most carefully |
| `2-graphics` is safe to boot | Compiled, exit 0. **Never booted, images not inspected beyond existing** | Branch `test/lynx-tonight` (`b177854d9`, clone `upstream/kernel-tonight/linux`). I resolved a DTS merge conflict as keep-both without review. Check the merged DT (display, GPU, USB compatible, reboot-mode, reserved memory, regulators). Built with uncommitted changes in `upstream/wt-omamobile-tonight` |
| `phone flash <set>` does what it says | **Written today, never run** | Partition names, failure paths, a half-written set, timeouts, slot tries (each boot spends one), behaviour if it boots but USB is dead |
| `0-undo` restores today's working state | **Verified:** all five images match the phone's `_b` partitions byte for byte, 2026-12-16 | Whether undo is still enough after flash 2 has booted once (userspace state, `omamobile-lynx-display.service`) |

## Priority 2: claims that may be stronger than the evidence

| Claim | Why I'd doubt it |
|---|---|
| The PHY tuning is what fixed USB (public, linux-omamobile#429) | One affected phone plus a control test. The second tester never had the bug. Read the PR body and our comments on omamobile#36 and #804 for anything overstated |
| pacman is broken on *every* contributor-built image | Diagnosed on one image, generalised by reading code. Not posted yet |
| Nobody upstream is doing 7a audio | Keyword search of issue and PR titles |
| squeekboard loads `_wide` *because* of the wrong physical size | It does load `_wide`, and the size is wrong. The causal link was not tested |
| Battery health 82% | One fuel-gauge ratio. The same gauge reports 4597 cycles, which looks doubtful |
| Everything in `docs/FOSS.md` about paths forward | Reasoning, not tested. Especially ROM-only haptics |

## Priority 3: code written fast
- `scripts/on-phone/phone-dictate`: passed end to end **only with a fake mic and a test override that bypasses `has_mic`**. The Bluetooth
  path (profile name, default-source detection, `pactl get-default-source` returned `@DEFAULT_SOURCE@` with no mic) and a real key tap are untested. When online, audio goes to Groq.
- `scripts/on-phone/keyboard-setup`: kills squeekboard, and replaces packaged layout symlinks with patched copies that won't pick up upstream updates.
- `scripts/on-phone/phone-stats`, `usb-stay-awake`: long-running services. Unplug behaviour untested; check they don't cost battery or block sleep.
- `scripts/phone`: `unlock` and `internet on` have never been run. `internet` touches the laptop's firewall with sudo.

- Added later on 2026-12-16: `scripts/phone-proxy.py` and `phone claude` (a localhost CONNECT proxy on the laptop, reverse-forwarded to the phone while the
  command runs: check what it lets the phone reach), and `scripts/on-phone/dashboard/` (GTK app + home widget; rendering verified by screenshot, **no button has been tapped**).
  Claude Code 2.1.348 is installed for the phone's normal user, not logged in. `~/.config/omamobile/home.json` was edited (backup: `home.json.before-dashboard`).

## State changed outside git
- Phone: local package signing key trusted in pacman; Groq key in plaintext (0600) in `~/.config/Tokalot/keys.json`; Mic key rebound in `~/.config/hypr/autostart.lua`;
  haptics firmware in `/usr/lib/firmware/updates/`; extra services, rfcomm module, htop, bluez-obex; modules for the graphics kernel already installed.
- Laptop: NetworkManager profile `omamobile-phone` is `ipv4.method shared` (was `manual`, 172.16.42.2/24).
- Repo: nothing from 2026-12-15/16 is committed. It is a **public** repo: check for identifiers before any push.

## Evidence
Raw logs, screenshots and phone backups are in `private/` (gitignored). Session transcript:
`~/.claude/projects/-home-logan-projects-phone/7a4c2abe-7663-4dcc-89cc-189d07e052a4.jsonl`.

# Results (Claude Opus 5.5, 2026-12-16)

Read-only on the phone; nothing flashed, posted or pushed.

**Would have spoiled tonight**
1. `nvmem_max77759` is blacklisted by `omamobile-device-lynx` (`/usr/lib/modprobe.d/omamobile-max77759.conf`), so `nvmem-reboot-mode` cannot bind. "The modules are on the phone" was true and not enough.
   Cheetah needed the same package change (omamobile#534), so our kernel PR needs a lynx package PR with it.
2. ~~The display and USB reconnect services are off~~ **WRONG, retracted the same day.** Both are started by links inside the package (`/usr/lib/systemd/system/multi-user.target.wants/`), which `systemctl is-enabled` reports as "disabled".
   The journal shows both being started on every boot. Extra links made on the phone were removed again. Check `systemctl show -p WantedBy` and the journal, not `is-enabled`.

**Safe to flash**
- Fastboot fix: the device tree differs from the running one only by the two new nodes. It writes only on a reboot asked for with `bootloader`; a normal reboot writes nothing.
  The same cell and value reach fastboot and boot back normally on raven, and reach fastboot on cheetah. On lynx it is untested.
- Graphics: the merge kept both sides correctly. The staged images differ from undo only in `boot` and `vendor_kernel_boot`; every loaded module exists in the new tree; GPU firmware is present; the bootloader names the matching panel.
  Others have booted this display branch on three 7a runs. Rebuilt the same day on the newest commit (`6b6990424`), which fixes a known failing backlight service.
- `0-undo` still works after flash 2: the display service skips itself when the display node is off.

**Claims corrected**
- "No 7a audio work": wrong, and our own STATUS.md said otherwise. Speakers, mic, Wi-Fi, cameras and fingerprint have all worked on FlorencioJP's 7a.
- "Not reported upstream": two of the items were. The search covered one repo and hid its errors.
- Battery health 82%: do not use. One ratio from a gauge that also reports 4597 cycles.
- ROM-only haptics: the current driver does not probe without its firmware files, so it means driver work, not a setting.

**Public text:** PR #429 and the comments on #36 and #804 match the evidence and state their limits. Nothing to correct.

**Still open**
- ~~`phone-dictate` headset delay~~ moot: it now uses only the phone's own microphone, which does not work yet.
- `phone flash`: a correctly named image missing from SHA256SUMS would be written unchecked. Not the case in today's folders.
- Identifier scan of the unpublished files: no MACs, IMEIs, keys or email addresses matched.

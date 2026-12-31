# CLAUDE.md

@AGENTS.md

Start with `docs/STATUS.md`, then the page of the track you're on. What each page is for: the table in AGENTS.md.

```sh
scripts/phone help                 # everything the remote control can do
scripts/phone upstream             # what changed upstream since last time
scripts/phone test                 # is everything on the phone working?
python3 ~/.claude/skills/local-artifact/scripts/page.py docs/STATUS.md   # a page in the browser
scripts/phone flash [SET]          # list kernels, or flash one to slot B
scripts/our-build kernel NAME      # newest upstream kernel plus everything in recipes/kernel.list, built
scripts/our-build packages         # the same for the packages: recipes/packages.list
python3 -m unittest discover tests # the offline port tools and dictation
scripts/tidy -n                    # what a cleanup would delete; it runs by itself after every build
```

- `docs/`: status, goals, track pages, [the two phones](docs/DEVICES-AND-UNLOCK.md), `archive/` (history).
- `skills/mobile-linux/`: how to do the work. `~/.claude/skills/mobile-linux` links here, so edits are live.
- `scripts/on-phone/`: what `phone setup` installs. `packages/phone-fixes/`: unmerged fixes the phone runs.
- `recipes/`: what our own build has on top of upstream. When upstream merges something, delete its line.
- `ports/`: screening other phones offline.
- `upstream/`, `private/`, `logs/`: not in git. Some work in `upstream/` exists nowhere else, so look before deleting.

Good to know: `/tmp` is small, so give big jobs a `TMPDIR` on the disk. Upstream's `tests/all` takes over 10 minutes. Leave session links out of public commits and pull requests.

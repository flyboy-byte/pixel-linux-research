# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

@AGENTS.md

`AGENTS.md` (imported above) is the operating contract and the docs hold the detail. If this file conflicts with
either, they win: fix this file.

## What this is

A research notebook, not a codebase: evidence, experiment records and candidate patches that support
[Omamobile](https://github.com/derekross/omamobile) (mobile Linux) on two Tensor G2 (gs201) phones: Device A, a Pixel 7
(`panther`), and Device B, a Pixel 7a (`lynx`), the Linux bench.
Kernel, build, packaging and remote-test work happens in upstream checkouts or forks, following upstream's own
`AGENTS.md`. Pixel 7 Pro (`cheetah`) is upstream's reference. Images and results don't
carry over between the three models.

The GitHub repo (`flyboy-byte/pixel-linux-research`) is **public**, so every push publishes.

## Where things live

- `docs/TRACKS.md`: the workstreams in flight, what they share and how to start another. Read first.
- `docs/STATUS.md`: current hardware state and candidate work.
- `docs/GOALS.md`: Logan's goals, progress and standing permissions. `docs/LESSONS.md`: reusable lessons, the skill's raw material.
- `docs/DEVICES-AND-UNLOCK.md`: roles of Device A and Device B, and the OEM unlock investigation. Read before any
  device work.
- `docs/WORKFLOW.md`: the procedure from baseline to upstream patch.
- `docs/UPSTREAM.md`: upstream repos and references. Recheck the upstream support matrix before picking work.

The two tracks are independent: Device A's unlock eligibility never blocks Linux work on Device B.

## Commands

There is no build, lint config or test suite. The only code is one diagnostic script:

```sh
bash -n scripts/collect-baseline.sh                                # syntax check
bash scripts/collect-baseline.sh > baseline-device-b.txt           # run on the phone, under Linux
bash scripts/collect-baseline.sh --kernel-log > baseline-device-b.txt   # also includes dmesg
```

The script reads the machine it runs on, so running it on the laptop records the laptop. It is read-only; keep it that
way. Its output can contain identifiers, especially with `--kernel-log`.

## Recording work

- One experiment per copy of `experiments/TEMPLATE.md`, naming Device A or B. Record negative results too.
- Raw evidence goes in the gitignored `private/` or `logs/` (`baseline*.txt`, `*.log` and images are ignored as well).
  Commit only sanitized excerpts.
- `patches/` is only for reviewed patches that can't live in an upstream fork; include base commit, rationale,
  provenance and test evidence.

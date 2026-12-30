# ATL: where we take it

Set 2026-12-30, from an audit of this branch (Codex Astra) that Logan wants followed. The 8 checks in
[ATL-READY](ATL-READY.md) stay as the bar for offering it.

> **Frozen, 2026-12-30 (Logan).** Hard stop on ATL development: no compatibility fixes, framework work, patch upkeep or runtime work unless Logan reopens it. Keep everything; answering upstream is fine. Not abandoned: a mix with AHL stays possible if evidence shows it is worth it.

## The goal
**A compatibility layer for mobile Linux that we can keep alive**, deployed on Omamobile first and not tied to it.
We already maintain a downstream ATL (about 34,000 added lines); we treat it as one instead of as a small patch.

## The point: contributions
We've shown it can work. Now the work has to leave this branch in pieces others accept, so the big patch shrinks.
- Every stretch of work ends with something ready to send, not only something that works for us.
- Small fixes are prepared and tested on the 7a while an earlier one waits; they are still sent one at a time.
- The measure: pieces accepted upstream, and how many lines we still carry.

## How we work toward it
1. **Trust it.** An update must be signed by whoever signed the installed app, and keeps its internet setting.
   A test run that fails says so. (The screen-connection hole was closed 2026-12-30.)
2. **Make it rebuildable.** One list of every source and tool with its version; a clean checkout produces an install.
3. **Make it maintainable.** A fork with a series of logical patches, recovered from our commits and cleaned as we
   touch them. Each says what it does, which app or test shows it, and whether it is for upstream.
   Three queues: ready to send, needs a test, stays with us. A check that rebuilds it on newer ATL and reports only.
4. **Let the failures choose the work.** For many apps, record what they miss at run time and count how many apps
   each gap hits. Work on the biggest one. Cheap agents collect and sort; the hard fixes get the strong one.
5. **Keep the advantage.** Watch memory, start time and battery, and that apps don't spoil the phone's sleep.

## Where it stands (2026-12-30)
- **Rebuildable:** `atl/from-source` builds every package from pinned sources, on x86_64 and on the phone itself (ART takes an hour, ATL a minute). The 7a runs that build: `atl-runtime-local` 0.1.0-18, `atl-apps` 0.1.0-6; 0.1.0-16 is kept in `/home/logan/atl-bench/pkg` to go back to.
- **Screen lifecycle:** order between screens, `onRestart`, results and saved state match Android 35 (`atl/reference`); `onSaveInstanceState` was never called before.
- **Rotation:** a new window width is a configuration change, and fragments and dialogs keep their state across it (patches 113, 114): every configuration case matches Android 35 but the two density ones. On the 7a, Clock survives a turn and back; the next tab's button then peeks in at the left. Open: with the true width YouTube takes its phone path and the video test fails here ([why](../atl/reference/youtube-sw540.md)).
- **Missing API 29:** the classes and methods nine panel apps stopped on are added (patch 115, `atl/apps/MISSING-API.md`). Laptop checked; those apps are not installed on the phone.
- **Data:** the cache is with the app's data (it was wiped at every start); signer record written whole; `atl/durability` 18 on the host and 15 in the app. Every report starts with `atl/stamp.sh`.
- **Signature check:** agrees with Google's `apksigner` on made fixtures (`atl/phone/test/signing.py`). Kept our own: `apksigner` is not packaged for the phone. It refuses v3.1 rotated keys.
- **Upkeep:** [`patches/series`](../atl/patches/series): `check.sh` (same tree), `try-newer.sh REV` (what stops applying), `INDEX.tsv` (queues). 462 files; most collision risk is `View.java`, `TextView.java`, then `meson.build`.
- **Screens compared:** `atl/visual/compare_runs.py BEFORE AFTER`.

## Next: paused while AHL is investigated (2026-12-30), not decided
[AHL](https://github.com/Jimbambuli/ahl) runs Android's own framework without a VM or root. On the 7a, 10 of 10 test apps showed their first screen in 1.1 to 1.6 s with no patches of ours, several of which ATL does not get through. Logan the same day: get ATL to a decent spot, and look at AHL seriously; switching is not decided.

- **No new ATL patches.** The 7a keeps the build above; the branch, `atl/from-source` and the tests stay usable.
- **Still open if ATL comes back:** the tab-pager position after a turn; Element (TLS), KeePassDX, Fennec, VLC and Organic Maps stopping; battery, suspend and memory.
- **!411 stays open upstream.** If its maintainers answer, answer them.
- **AHL is young** (twelve days old on this date) and we have only seen first screens. If it fails in daily use, this is where to resume.

## What "works" means
0 doesn't start · 1 draws · 2 takes input · 3 does its main job · 4 keeps data over a restart and sleep ·
5 fine for daily use **with code checks on**. YouTube needs them off, so it is research, and its own work is parked.

Tests in four groups: small APKs for single Android features, real apps doing a task, the phone itself
(rotation, keyboard, sleep, sound), and security.

## Order of work after the trust fixes
Rebuildable build, patch series, upstream check, failure counts, then the biggest shared gap. Likely: app
lifecycle, keyboard and touch, files, notifications; then WebView, sharing, location; shared microG last.
Feature work doesn't wait for all of the groundwork.

## Where we differ from the audit
- The four ownership areas (Android framework, Linux, phone, Omamobile) are labels on patches, not a reorganisation.
- No new repository yet: the series lives on a branch here until it builds from a clean checkout.
- Talking to Omamobile's maintainers early needs Logan's yes (his rule so far: nothing until the 8 checks pass).

# ATL: where we take it

Set 2026-12-30, from an audit of this branch (Codex Astra) that Logan wants followed. The 8 checks in
[ATL-READY](ATL-READY.md) stay as the bar for offering it.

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

## Done so far (2026-12-30)
- Trust: updates must be signed by the same key and keep their internet setting (`atl-apps` 0.1.0-5, on the 7a); test runs fail when they fail.
- Maintainable: our changes are a series in [`atl/patches/series`](../atl/patches/series) with pinned sources; `check.sh` rebuilds the same tree (110 + 2 patches).
- Next: each patch gets a plain name and its queue (half are titled "WIP"); then a build from those files alone, without the old image.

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

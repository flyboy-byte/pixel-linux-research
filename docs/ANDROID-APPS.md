# Track: Android apps (ATL)

As of 2026-12-25. State: **resting.** ATL runs Android apps in ordinary windows, without Waydroid.

| | |
|---|---|
| **Done** | 11 apps open on the 7a; installs as two packages; three one-hour runs passed on three builds, a fourth lost one app to a Back swipe (not a crash) |
| **Upstream** | Omamobile uses Waydroid and hasn't asked for this |
| **Our contribution** | Nothing sent, on purpose |
| **Goal** | Good enough to show Omamobile: 4 of 8 checks |

## Why it's resting
Single app bugs were taking hours each, and it is about 29,000 added lines that only we maintain. What works stays installed.

The most useful next piece is the comparison with Waydroid (start time, memory, idle use). It tells us whether the rest is worth doing.

## Where it lives
Branch `atl/probe` of this repository: `docs/ATL.md` (how it works), `docs/ATL-APPS.md` (which apps), `docs/ATL-READY.md` (the 8 checks).
Read them without another checkout: `git show atl/probe:docs/ATL-READY.md`.

**Waits on Logan:** one small dialog fix is ready for the ATL project. They take small fixes with messages written by a person, so Logan writes that one.

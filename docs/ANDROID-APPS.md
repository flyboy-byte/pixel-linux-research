# Track: Android apps

As of 2026-12-30. State: **investigating [AHL](https://github.com/Jimbambuli/ahl) seriously**, which runs Android's own framework without Waydroid, a VM or root. Not a decision to switch. Our ATL work is paused meanwhile.

| | |
|---|---|
| **On the 7a** | Kernel `45-ahl` (udmabuf), AHL Beta 1 in `~/Applications`, ten apps in the launcher; `phone-lockhint` tells AHL when the screen is locked |
| **Measured** | First screens in 1.1 to 1.6 s; rotation works; locked, 0.25 cores busy with two apps (1.6 before the fix) |
| **Worst problem** | Unlocked, an animating app keeps drawing while hidden: up to 1.9 cores |
| **ATL** | Paused, still installed on the 7a. [!411](https://gitlab.com/android_translation_layer/android_translation_layer/-/merge_requests/411) waits there; what is left is in [ATL-DIRECTION](https://github.com/flyboy-byte/pixel-linux-research/blob/atl/probe/docs/ATL-DIRECTION.md) |

**Stopped here 2026-12-30** for an outside review: [the page for it](ANDROID-AUDIT-2026-12-30.md).

## Next
1. Use it by hand: touch, keyboard, Back, sound, sleep and wake.
2. Stop hidden apps drawing (Hyprland never tells AHL they are away).
3. Sleep and battery draw.
4. Answer AHL's author on [#1](https://github.com/Jimbambuli/ahl/issues/1) and [#2](https://github.com/Jimbambuli/ahl/issues/2). If it holds: offer linux-omamobile the locked flag (and the kernel option, if the next AHL still needs it).

The checklist before anything goes to Omamobile: [AHL-READY](AHL-READY.md).

## Where it lives
Branch `atl/probe` of this repository: `docs/ATL.md` (how it works), `docs/ATL-APPS.md` (which apps), `docs/ATL-READY.md` (the 8 checks).
Read them without another checkout: `git show atl/probe:docs/ATL-READY.md`.

## When we work on it
Logan wants this to move (2026-12-25), so it comes after the two active tracks, not never.

- **Yes:** the plan above it has nothing ready; or one piece would help many apps at once (memory, signing in, notifications, start time).
- **No:** a fault in one app's looks. That is what ate the hours before.
- **Stop:** after a day without something that runs better, write down what was learned and leave it.

## When we send something to ATL
Good enough to send means all of this:
1. It is their bug or gap, seen in a real app, not only in our patches.
2. It is small: one problem, one or two commits, and it builds on their newest code.
3. We have run it on the 7a and can say what got better, in a number if there is one.
4. Nobody has already sent it. More than 50 requests are open there, so look first.
5. Logan understands it and writes the message; the text says that AI helped.

One at a time: the next goes out after !411 has an answer. What they say there also tells us what they like to get.

## When we show it to Omamobile
When all 8 checks pass and Logan says so. Left: use by hand, safety, and a patch others can maintain.

## Ideas, in order of use
1. **Compare with Waydroid:** done, above. Memory comes first: Clock grew in every long run, less since !411's fix (218 to 265 MB in an hour). Battery has not been looked at, because the phone is always plugged in; processor use while idle is the stand-in.
2. **microG inside ATL.** microG is open source, but it is an Android app made of Android's own parts, so there is no desktop version; it needs ATL (or Waydroid) under it. Today it stands in for Play Services inside YouTube on our build. Missing: signing in, push messages, and one shared microG for all apps instead of one per app. Sign-in is being worked on upstream in [!335](https://gitlab.com/android_translation_layer/android_translation_layer/-/merge_requests/335), which stops at Android's account store. First step: try !335 on our build and see where sign-in stops. **2026-12-25:** on the laptop an app can now ask for a Google account, microG opens and Google's sign-in page loads; accounts can be read only by the app that added them (branch `microg-signin`, not sent). **The same evening on the 7a:** Google's sign-in page loads there too, about 4 s after the tap. ATL now checks for real who signed an app (24 cases agree with Google's `apksigner`; 0.7 s for YouTube on the phone), so microG accepts the genuine YouTube and refuses a re-signed one. **YouTube starts, shows its feed and plays** on our ordinary build, without placeholders. ATL's own stand-in for Play Services' signature stays in: YouTube refuses to run without it. Nobody has signed in for real; that needs Logan's own hands. **Sound works** too (measured on a silent output, 2026-12-25), about 700 MB while playing. **But YouTube's own app stops after about 50 seconds:** Google's servers refuse the stream (`spsrejectfailure`), most likely because the phone can't prove it is an approved Android device. We leave that check alone, so YouTube's app is parked; not tried signed in. Two missing calls that ended the app are fixed (`Intent.toUri`/`parseUri`, `isPackageSuspended`). All eleven baseline apps still open and draw with that build on the 7a.
3. **One microG for the whole phone:** a background service that every ATL app talks to, so messages arrive with the app closed. Big, and only after 2 works.
4. **"Getting ready" message** at an app's first start: done, and it goes away once the app is open.

# Track: Android apps (ATL)

As of 2026-12-30. State: **active**, with a new direction: [ATL-DIRECTION](https://github.com/flyboy-byte/pixel-linux-research/blob/atl/probe/docs/ATL-DIRECTION.md). ATL runs Android apps in ordinary windows, without Waydroid.

| | |
|---|---|
| **Done** | 11 apps open on the 7a; installs as two packages; three one-hour runs passed on three builds, a fourth lost one app to a Back swipe (not a crash) |
| **Upstream** | Omamobile uses Waydroid and hasn't asked for this |
| **Our contribution** | To ATL: one memory fix, [!411](https://gitlab.com/android_translation_layer/android_translation_layer/-/merge_requests/411), waiting for review. To Omamobile: nothing, on purpose |
| **Goal** | Good enough to show Omamobile: 5 of 8 checks |

## Is it worth it? Yes, for a few apps at a time
Measured on the 7a on 2026-12-25 with Notes, Markor and Calendar ([how](https://github.com/flyboy-byte/pixel-linux-research/blob/atl/probe/docs/ATL-READY.md#line-5-atl-and-waydroid-on-the-same-7a)):

| | ATL | Waydroid |
|---|---|---|
| Memory before any app | none | 1258 MB |
| Memory per app | 184 to 275 MB | 32 to 80 MB more |
| First app after a restart | about 2 s | about 18 s |
| An app once Waydroid runs | about 2 s | about 1 s |
| Idle processor use | same | same |

Waydroid only uses less memory from about seven apps open at once. Battery on its own power isn't measured.

What it costs us: about 29,000 added lines that only we maintain. So no hours on one app's layout; work goes to what every app needs.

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

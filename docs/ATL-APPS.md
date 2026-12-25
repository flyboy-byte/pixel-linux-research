# Getting an Android app to work in ATL: the result and the recipe

Status: closed at **11 working apps of 25** (2026-12-24, Pixel 7a, ATL 2db8158 + our patch up to `64a2941`).
Logan's decision that day: another app teaches less than a good recipe, so no more apps are ported for the count.
The original target was 15. It was not reached; it was lowered to 11 after the results were known.

"Works" means: the app does the job written in `atl/panel.tsv` before it was first started, on the phone's own screen by
touch, and what it saved is still there after closing and opening it. The touches came from a script, not a person's finger.

## The 11 that work, and what each one needed
Every fix is in ATL itself. None is a special case for one app, so each also helps apps we never tried.

| App | Its job, done on the 7a | What stood in the way | Fix |
|---|---|---|---|
| Fossify Notes | a note is saved | the process ended while the app was still writing | the window closes at once, the process stays 3 s |
| Fossify Calendar | an event is saved | the month was a 14-pixel blob: `Canvas.getWidth()` was 0 | the view's real size |
| Fossify Clock | an alarm is saved | 6 hours off; the big time cut off; stacked dialog buttons | time zone from the system, `autoSizeTextType`, `Space` asks for no room |
| Fossify File Manager | a folder is made and opened | every media question opened a file chooser | a media library over the user's own folders |
| Loop Habits | a habit is made and ticked | only the shared fixes: services, layout, touch | see Notes and Sudoku |
| Sudoku | a game takes numbers | 81 cells on one spot; a tapped cell let go again | views that ask during a layout are placed again; a view hears only touches it took |
| Tasks | a task is saved | the + button was off the screen: `isLaidOut()` always said yes | true only after the first layout |
| Markor | a note is written and shown formatted | typed text turned into a wall of letters; the preview needs a web view | input filters get only the typed text; `WebView` written out on WebKit |
| AnkiDroid | a card is made and studied | wrong APK (Intel only); cards are web pages; the + icon was squeezed to nothing | the ARM APK; `WebView` with JavaScript; button icons keep their size |
| Jellyfin | a wrong server address gets its error | we said "no web view" while having one; it then asked for text line -1 | the feature is reported; text positions count as in Java |
| Nextcloud | a wrong server address gets its error | stopped at its first secure connection | the TLS classes got Android 10's protocol methods |

Not tested: whether Clock's alarm rings, and Jellyfin or Nextcloud with a real server.

Rechecked with the last build (`64a2941`, 2026-12-24): all 11 open within 3 s, and the saved data is there. This recheck did not redo the jobs.
Still wrong in the pictures: in the dark theme Tasks has a white list and a task name that can't be read; Sudoku's title breaks into "Sudo-ku".

## The other 14, and where each one stopped
Nothing here is planned work. Start from this table if one of them is wanted later.

| App | Got as far as | Next step |
|---|---|---|
| Aegis | phone: set-up is kept. Laptop: the code shows and counts down | add a code by hand on the phone |
| KeePassDX | phone: a vault is made, saved and remembered | "Add entry" and "Add group" ignore taps; they are shown by a `ViewPropertyAnimator` |
| K-9 Mail | phone: opens | needs a mail account |
| OpenTracks | phone: opens | needs location, which ATL does not pass on here |
| Fossify Music Player | laptop: plays a song at the right pitch | try it on the phone |
| Fossify Gallery | laptop: opens a picture | zoom, then the phone |
| AntennaPod | laptop: "Add podcast" page, grey covers | add a feed, play an episode |
| Mastodon | laptop: welcome page | open a server's public page |
| Breezy Weather | laptop: "Add a new location" | add a place by name |
| VLC | laptop: welcome page | play a video |
| Element | laptop: welcome page | the server's sign-in list. Key pairs are missing in our key store |
| Organic Maps | laptop: start picture only | find out whether it gets past it |
| Fennec | never judged: the file we have is for ARM, so its laptop crash says nothing | try it on the phone |
| KOReader | never started: the file we have is for 32-bit Intel | get the ARM file, try it on the phone |

## The recipe
Work on the laptop until the app does its job there. It is faster, and only step 7 needs the phone.
All commands run in `atl/`. The laptop needs Docker, the Android SDK and the images from `Dockerfile` and `Dockerfile.test`.

**1. Write down one job first.** One action and what must still be there after a restart. Add it to `panel.tsv` before starting the app.

**2. Get the right APK.** It needs `arm64-v8a` libraries for the phone and `x86_64` for the laptop, or no native code at all:

    unzip -l app.apk | grep -oE 'lib/[^/]+' | sort | uniq -c

F-Droid often publishes one file for each. An app that dies at once with `UnsatisfiedLinkError` has the wrong one.

**3. Start it off-screen and look at the picture.**

    IMAGE=atl-test-patched ./test-apks.sh results/try app.apk      # NET=bridge if it needs the internet
    ./why.sh results/try/app                                       # why it stopped, and which placeholders it reached

`state` says `up`, `crashed` or `exit`. `up` with a blank or wrong picture is not a pass: open `shot.png`.
A big app can still be compiling on its first run. Give it `SECS=60` before calling it broken.

**4. Do the job by script.** `TAPS="v:Get_started,,3 t:hello,,1"` waits for a text and clicks it, then types. Every step leaves a picture.
Then check the restart: close with `q:` and run again with `KEEP_DATA=1`.

**5. Find the cause.** The first match usually decides where to look:

| What you see | Look at |
|---|---|
| Stops, with an exception in the log | `why.sh`. A line starting `ATL-FILL` just before it is a method that does nothing yet |
| Stops, and the log is quiet | the app hides its error: `debug-exceptions.sh OUT app.apk 'java.lang.Exception'` |
| Something is missing or in the wrong place | `ATL_DEBUG_VIEWS=5`, or a `d:,,2` tap, prints the view tree: is it absent, zero-sized or only not painted? |
| A tap does nothing | is the view there and in front? Does a finger work where a mouse does not? |
| Works, but the data is gone | a service, a job, or the process ending too early |
| Refuses politely ("not supported") | a wrong answer from us: a feature, a permission or a version |
| Works on the laptop, not on the phone | APK type, time zone, fonts, narrow screen, or the sandbox in `phone/atl-open` |

**6. Fix ATL, not the app.** Look up what Android does and do that. Never test for a package name.
Then rebuild and run the regression check; look at its pictures too, because it has passed with cut-off text before.

    ./rebuild-patched.sh
    ./baseline.sh results/baseN                                    # must say PASS 11 times

After changing the Java half, delete `results/cache-patched/art/x86_64/usr@*api-impl.jar@classes.*`, or old code can run.

**7. Do the same job on the phone,** with cellular data off and Wi-Fi on if it needs the internet.
Build there with `phone/make-images.sh`, then open it as the logged-in user and tap with `phone/finger.py`:

    atl-open NAME app.apk [net]

The first start takes 20 to 45 s with nothing on the screen. Wait about 2 s after a screenshot before tapping, or the tap can be lost.

**8. Record it.** One row in the first table above: what stood in the way, and the fix. A failure goes in the second one.

## Checking that they still work
On the phone, as root, with the screen on and unlocked: `phone/apps-check.sh` (about a minute; installed on the 7a as `atl-apps-check`). It opens all 11, takes a picture of each and fails on a crash.
It shows that they open, not that they do their job. Run it after an ATL, Mesa, GTK or Hyprland update; redo the jobs when something looks different.

## When an app is not worth it
Use Waydroid when the app needs Play Integrity, Google sign-in, or Bluetooth, location or notifications from the phone. ATL does not pass those on here yet.

# Track 5: Android apps without an Android system (ATL)

Status: 2026-12-23. Branch `atl/probe`. No kernel work and no flashing needed.

## Goal (Logan, 2026-12-23)
**Android apps on Omamobile through ATL**: each app a native window started from the launcher, with no Android system underneath, then mapped to the phone's own services (notifications, audio, Bluetooth, location). The work goes to Omamobile. ATL is used as released, plus a small patch only where the phone needs one; there is no fork of our own. Sending patches to ATL is optional and needs Logan's word.

**Which apps work, and how to get another one working?** [ATL-APPS.md](ATL-APPS.md).

**When do we talk to Omamobile about it?** When every line of [ATL-READY.md](ATL-READY.md) passes.

## The baseline: one command
`atl/baseline.sh OUTDIR` runs 11 checks on the laptop, off-screen, in about two minutes, and says PASS or FAIL for each. It fails a blank picture, a crash that hangs, a missing text, a video that doesn't move and a video without sound. It clicks by the text on the screen, not by position.

Three small test apps cover widgets one by one: `atl/probes/controls` (check boxes, radio buttons, switches, dialogs) and `atl/probes/fields` (text fields; it logs `CHECK ok` or `CHECK WRONG` for each) and `atl/probes/widgets` (lists, drop-downs, sliders, progress bars, menus, toasts, choice dialogs). Build with their `build.sh`, run with `atl/test-apks.sh`.

| Check | 2026-12-23, ATL 2db8158 with our patch |
|---|---|
| 6 sample apps: probe, accelerometer, multitouch, compose, demo, gles3 | PASS |
| DragTree: a full run up to the result | PASS |
| NewPipe: live list loads | PASS |
| YouTube: home / search with results / **a video plays with moving picture and sound** | PASS / PASS / PASS |

Two full runs in a row on the laptop, 11 of 11 each. YouTube still needs its two test switches (below).

### On the Pixel 7a (MEASURED 2026-12-23): 11 of 11
The same script, the same apps in ARM builds, ATL compiled on the phone itself at the same versions with the same patch. Kernel `7.3.0-rc6-omamobile-push1-g2b4ead647c76`, one run, screenshots looked at. The whole list took 2 min 22 s after one warm-up start of each app.

| What this shows | What it does not show |
|---|---|
| ATL and its Android runtime work natively on this ARM phone, in a container | an app on the phone's own screen, by touch, with its keyboard |
| DragTree finishes a run, NewPipe loads its live list, YouTube searches and plays a video that moves and has sound (peak -16 dB on a virtual sound card) | the phone's speaker, hardware video decoding, speed, battery |

- **First start is slow:** the runtime compiles its libraries and each app for the phone once. The first probe run missed its 8 s limit for that reason; the next one passed.
- **Same flaws as on the laptop:** pale button labels, some YouTube icons missing. NewPipe shows its start-up notice beside the app instead of over it.

- **Two of the 11 passed with a wrong answer from our placeholders:** YouTube search and video called `Context.checkCallingPermission`, which ATL lacks, and the placeholder returned 0, which means "granted". Fixed on the laptop the same day (below); the phone was rebuilt with the fix the same evening, and those two still need repeating there.

### On the 7a's own screen (MEASURED 2026-12-23)
DragTree in an ordinary window on Omamobile's desktop, opened as the normal user, no Docker: `atl/phone/atl-open` runs ATL in a `bwrap` sandbox that sees its own data folder, the GPU, the display and sound, and the network only when asked.

| Works | Not yet |
|---|---|
| Full-width window; opens in about 2 s, 22 s the first time | ~~Title bar takes 46 px of a small screen, so the STAGE button needs a swipe~~ no title bar any more (2026-12-24, laptop only so far) |
| Touch and swipe, sent by a virtual touchscreen (`atl/phone/finger.py`): STAGE, countdown, green light | a person's finger, a real launch with the motion sensor |
| Two-player button opens its page | sound, the on-screen keyboard, sleep and wake, NewPipe and YouTube on this screen |

**2026-12-24, with every fix below installed** (touches from the virtual touchscreen, sound muted):
- **The official YouTube app** opens from its icon in 4 s, three starts out of three. Search with the on-screen keyboard, live results, a video that plays with its sound stream running.
- **NewPipe:** its start-up notice fits and closes, a live video fills the screen, its page scrolls.
- **Widgets test app:** slider by dragging, half a star by tapping, menu, both choice dialogs. **Fields test app:** 10 of 10, and the page makes room for the keyboard.
- **DragTree:** scrolls, its history survived the update.

**Used by hand the same evening, 2026-12-23** (Logan): it works, "slightly laggy". A 0.619 s run and a changed setting were still there after a restart of the app. NewPipe opens full width, loads its live list and played a live video full screen by hand, without sound.

**The lag had a cause: software drawing.** Plain Arch Linux ARM's Mesa 26.3.3 can't drive this phone's Mali-G710 ("failed to create dri2 screen") and falls back to `llvmpipe`. Omamobile's patched Mesa (1:26.2.4-1.4) can, so `/home/atl-app-root` now holds the phone's own Mesa files and the app draws on the GPU. The 11 of 11 above ran in images with the plain Mesa, so with software drawing. A package that uses the phone's own libraries would not have this problem. Processor time for the same three swipes, two rounds each: 14.4 and 11.9 s with software drawing, 4.2 and 3.8 s on the GPU. Idle for 4 s: 1.0 s against 0.4 s, so an open app still does work when nothing moves.

**YouTube, a third gap (2026-12-24):** its library `libgoogle3.so` wants functions that ATL lacks and is refused, unless `LINKER_DIE_AT_RUNTIME=1` is set as in the tests. `atl-open` sets it now. `GMS=microg.apk` gives the app microG.

**NewPipe, two gaps in our sandbox, not in ATL (2026-12-23):**
- **No sound:** ATL opens ALSA's `default` device and the sandbox had none. `/home/atl-app-root/etc/asound.conf` now points it at PulseAudio (`pcm.!default { type pulse }`, the same for `ctl`). One second of silence opens and plays from inside the sandbox; with a video playing, ATL's stream reaches the phone's speaker output (peak 25747 of 32767). **It is still silent, and that is not ATL:** the 7a's speakers are muted until their protection firmware is installed and checked (a plain test tone is silent too).
- **Grey thumbnails:** ATL asks GLib whether the network is up. In the sandbox GLib picks its systemd backend, which starts at "no", so the image library (Coil) never asked the server. `GIO_USE_NETWORK_MONITOR=netlink` in `atl-open` and `test-apks.sh` fixes it. Laptop: 1 thumbnail after 18 s, every visible one after 40 s. Not seen on the 7a yet.

**Lag that is left (parked 2026-12-23, Logan: not worth long work now).** On the GPU, scrolling DragTree still takes 4.1 s of ATL's main thread for three swipes; many frames take 33 to 66 ms where 17 is smooth, and the GPU stays at its lowest clock when read right after. So the time goes into ATL laying out and drawing its views in one thread. Tried: redrawing only the parent of a moved view, no gain (4.2 and 3.7 s), reverted. Next idea: profile that thread with `perf` (not installed on the phone).

**The first try showed half a tree.** The laptop had the same fault: the first screen was wrong until the first click, and the baseline judged only the last picture. Two causes, both ATL's own and both fixed in our patch:
1. **Clips left behind.** A view may set a clip and leave it; Android undoes it after drawing the view. ATL did not, and GTK then drops whatever that view drew before the clip, and its offset. Now undone after every view and drawable.
2. **Lost redraws.** GTK stops passing a redraw request up at the first widget already marked. A widget skipped in an early frame keeps its mark while its parents lose theirs, so later requests never reach the window. Requests now go all the way up.

`atl/baseline.sh` now also checks DragTree's first screen (0 matching pixels in three saved older runs, 3289 with the fix). Laptop after both fixes: 11 of 11. The 11 checks have not been repeated on the 7a with this build.

**What the ARM build needed beyond the recipes** (all in `atl/phone/`):
1. `vixl`, ARM's code-generation library. The runtime's recipe doesn't list it, because an Intel build never uses it. We build 8.0.0 with Alpine's patch.
2. 2 GB for Java instead of 1 GB in the step that converts the core library. At 1 GB it spent about 85% of its time freeing memory.
3. Limits by core, not by CPU share: the phone's kernel has no `CFS_BANDWIDTH`, so `--cpus` is refused by Docker and `CPUQuota` is silently ignored by systemd.

## Where it stands
| Claim | Evidence |
|---|---|
| Omamobile's Android app support is Waydroid; nothing in its tree mentions ATL | upstream `docs/ANDROID_APPS.md`, searched 2026-12-23 |
| ATL has AUR packages listing x86_64 and aarch64 (`android_translation_layer-git`, `art_standalone-git`, `bionic_translation-git`) | PKGBUILDs read 2026-12-23; not built here |
| **The probe saves and recovers its state on the laptop** (x86_64): "lynx 42" and count 2 came back in a new process | PASSED 2026-12-23, driven by the probe's self-test (`-e auto=`), in the container. APK `a990577b`, ATL r1396.2db81583, ART r233.381138f5, bionic r131.764bd6c |
| Real keyboard and mouse input on the laptop; background and resume; a person's touch on the 7a | UNTESTED |
| An APK without an icon aborts at start: GDK "Unable to create shared memory pool". 4 of 4 runs; never with an icon | observed 2026-12-23, ATL r1396.2db81583; not reported, not searched for duplicates |
| An APK whose full path is under 17 characters aborts: `std::out_of_range`, `basic_string::compare` position -3 for a 14-character path. The same file works from a longer path | observed 2026-12-23, same versions; the code line not located; not reported |

| 8 of ATL's 14 sample apps draw correctly on the laptop, one of them OpenGL ES 3 from native code | off-screen run 2026-12-23, `atl/test-apks.sh`, screenshots looked at; table below |
| The probe's button labels are not visible (blank white bars) | seen in the same run; cause not known |

### Sample apps, 2026-12-23 (x86_64, ATL r1396.2db81583, 18 s, no touch input)
| Result | Apps |
|---|---|
| Draws | AdaptiveIconDemo, accelerometerdemo, multitouch.test, compose_demo_app, demo_app, gles3jni, glmark2 (menu only), Gravity Defied |
| Blank | endless_tunnel (native activity; linker error), flower_finder (known upstream, ATL #131) |
| Quits or crashes | gl2hittestOXR and gl2tri3dOXR (VR, no headset runtime; ATL #129), sample_sdl2_app, sample_unity_app (causes not looked into) |

### Real apps, 2026-12-23 (x86_64, laptop, off-screen)
| App | Plain ATL r1396 | With `atl/patches/omamobile-atl.patch` |
|---|---|---|
| **DragTree 1.8.0** (ours; Expo 54, React Native 0.81, Hermes, new architecture) | quits: `SensorEventListener2` missing | **a full run works**: STAGE, green light, "FLOOR IT", then "LATE" and an entry in the history (a laptop has no launch sensor). Not checked: sound, a real launch, whether history survives a restart. Emoji icons show as boxes |
| **NewPipe 0.29.3** (YouTube, FOSS) | **loads the live list from YouTube** (network on) | same. Not tried: playing a video |
| **YouTube 21.50.524** (official app, Google's signature checked) | quits at a missing function | with microG and two test switches, below: **home, search with live results and thumbnails, and the "You" page all draw**. **Videos play** (VP9 480p and 720p through VAAPI, AAC and Opus sound recorded from a virtual sound card), ads and Skip work, and comments and recommendations load. Explore answers "problem with the server [400]". Opening a YouTube link lands on the home page. Cosmetic: some icons and button labels missing, serif text in places. Not tried: signing in, full screen, Shorts |
| microG GmsCore 0.3.19 | starts, blank window | runs inside YouTube as Play Services; YouTube connects to its services and its security check passes. Cast and push messages are missing |

`omamobile-atl.patch` is our work in progress on ATL 2db8158: styled text, the missing sensor interface, Android 10 pieces that YouTube uses at startup (NDK constants, frame timer, media router, network requests, captions, light/dark default). Several classes in it are copied from AOSP android10-release with their licence headers. Not tidied, not sent to ATL.

**YouTube's two test switches.** Neither is a fix:
1. `ATL_ARGS="-X -Xverify:none"` turns ART's bytecode checker off. With it on, ART rejects the player class `dol` ("Invalid reg type for array index"). Cause unknown; by reading, the register looks valid.
2. `ATL_DEBUG_KEEP_OPEN=1` ignores the app's request to close. Signed out, YouTube asks its server for the account list, finds nothing usable and quits ("Failed to fetch kids onboarding status"). Whether signing in through microG gets past this is untested.

### What was wrong for YouTube, and helps other apps too
Each was found and fixed on 2026-12-23, x86_64 laptop:
- `getLocalVisibleRect` always said "nothing visible". Litho, the toolkit behind YouTube's lists, then paints nothing.
- Shapes filled with a picture (`BitmapShader`) came out black. Rounded thumbnails and avatars use this. Tile modes are still missing.
- Text laid out on a background thread used GTK's own text engine and crashed. Background threads now have their own, under one lock.
- `Parcel` packed flags as one byte where Android uses four, so lists from Play Services arrived scrambled.
- Services found by action were reported to the app without a name, and an app could not look up its own process.
- Enter in a text field now sends the action the app asked for.
- `android:alpha` in layouts was never read, so anything designed to start invisible showed up solid. In YouTube that was a black sheet over every video.
- Plain-colour backgrounds ignored later changes to colour and opacity.
- View animations (`AlphaAnimation` and friends) skipped to the end and forgot the result. They now take their time, repeat, and can keep the end state. Only opacity is drawn; moving and scaling are not.
- A video decoder could not change its output surface, and its frames could outlive their view (crash).
- `Parcel` wrote "no error" as a Java object where Android writes a number, and `writeStrongInterface` dropped the object it was given.
- Starting an activity through its alias failed. Links and share targets often use one.
- Without a sound card, an app's audio clock stood still and players hung or crashed.
- Not fixed: ATL reports screen positions 20 px off, because it counts the window's invisible shadow (the test corrects for it).

### Android version told to apps, and fragments (2026-12-24, x86_64 laptop)
- **Every app is now told it runs on Android 10 (`--sdk-int=29`)**, the version our placeholders cover. ATL's own default is the oldest version the app supports, which hides newer pictures and layouts: Flower Finder's rose exists only for Android 7 and up. With three small fixes (Compose's attribute map, SDL's vibrator, the action bar object) all 8 ordinary baseline apps and 6 of 7 further samples draw this way. The seventh is the next point.
- Gravity Defied crashes at random: 6 of 15 runs, against 0 of 9 on the build before. It builds its menus on a background thread, which Android allows and GTK does not (ATL now logs a warning). Not caused by a single change as far as we can tell; not fixed. A fix needs one lock around everything that touches GTK.
- Fragment timing and tagged replacement, from the Codex and Grok sessions ([ATL-TAGGED-FRAGMENTS.md](ATL-TAGGED-FRAGMENTS.md), [ATL-VALIDATION.md](ATL-VALIDATION.md)), are in `omamobile-atl.patch`. Their probe passes on our build and the 11 checks still pass 11 of 11 with no new placeholders. Flower Finder no longer crashes.
- The tunnel sample needs a sound card; its earlier "failure" on the test bench was the bench's. It runs.
- **The SDL2 sample (nanovg on GL) is still black (2026-12-24).** It needs a screen at least as wide as its window, and it had a 0 x 0 viewport (fixed below). With both right, the shader links and the framebuffer is complete with no GL error, yet no pixel is drawn. Also black in unpatched ATL. Not checked: the stencil buffer, and whether draw calls happen.

### The same build on the 7a (2026-12-24, MEASURED)
- Rebuilt on the phone at ATL source `00f0db1`: **11 of 11 checks pass**. Kernel `7.3.0-rc6-omamobile-push1-g6798ff9847f4`, one run.
- **Correction:** the three YouTube checks in that run were *not* in Android 10 mode. They set their own options, which replaced the new default. The other eight were. `atl/baseline.sh` now passes `--sdk-int=29` to YouTube too.
- The on-screen version (`atl-open`) uses that build. NewPipe opens in its own window with its live list and real thumbnails, which were missing before.

### Drawing faults fixed (2026-12-24, x86_64 laptop only so far)
YouTube's video page had no title, no button labels, cut-off icons and a cut-off like counter. Each had its own cause in ATL, and none is special to YouTube:

| What was seen | Cause | Fix |
| --- | --- | --- |
| Icons drawn too big and cut off | `new Matrix(other)` ignored `other` and gave an identity matrix, so scaling was lost. `preScale` and `preRotate` around a point also did their steps in the wrong order | copy the values; right order, checked with a small separate program |
| No title, no text on buttons | ATL never called `getChildDrawingOrder`. Litho draws its own text from inside that call, so whatever came after the first child view was skipped | `ViewGroup.dispatchDraw` asks once per child when an app turns the order on |
| Some text in a serif font | our own background-thread text context had no font set, and Pango's default is "serif 12" | use the window's font |
| Digits cut off at the right | labels draw equal-width digits, but text was measured without them | measure with the same setting |
| The thumbs-up icon (a Lottie animation) shows only a corner | `PathMeasure` was empty, so everything that moves along a path sat at 0,0 | measure with GSK, contour by contour |
| DragTree's buttons show boxes with numbers instead of icons, and its bold text is thin | `Typeface` answered every request for a font file with the default font | load the file with fontconfig and give its family to `Paint` |
| YouTube's search text and filter buttons sit at the top of their boxes; DragTree's STAGE label is not centred | `TextView` ignored gravity and text alignment | pass both to the label |
| A dialog shown at start opens beside the app and takes part of its width | Wayland ignores a window's parent until that has drawn something; the dialog was sent first | such a dialog waits for the app's first frame |
| Dialogs have no margins, list-like buttons and no title on desktops without title bars | ATL's `AlertDialog` was bare | margins, the title inside, a button row at the right |
| YouTube's home card has a thick black frame, NewPipe's toolbar no shadow | ATL had no gradients at all: linear, radial and sweep ones came out as the flat paint colour | GTK's own gradients, with tiling, local matrix and alpha, for fills, outlines and text |
| Download buttons in YouTube's lists are dark squares with a bar across | plain-colour backgrounds bypassed the view's own `setBackgroundDrawable()`; app-made progress bars were never drawn; drawable levels did nothing | all three work as on Android |
| Apps place text wrongly | `measureText()` was 0.6 x size per character, `breakText()` always 10, `descent()` 0 | measured with Pango: ten "i" at size 20 are 48 px, not 120 |
| Backgrounds that keep their proportions instead of filling the view, `InsetDrawable` without insets, `ClipDrawable` empty, outlines filled or half a stroke too small | stubs and shortcuts | done as Android does it |
| A view that draws itself loses its background colour | GTK painted it with the widget that `onDraw()` leaves out | painted with the view |
| Plain text ignores bold, fonts, line limits, "cut with dots", line and letter spacing, minimum and maximum size; `DEFAULT_BOLD`, `SERIF` and `MONOSPACE` were the normal font | nearly all of `TextView`'s setters and XML attributes were empty | done with Pango; measuring counts letter spacing too, including after the last letter, as Android does |
| Default buttons invisible or with a desktop border; no padding inside | `tint` on shapes was not read, a background's own padding ignored, the default button style not used | all three as on Android |
| Material's round button pink or magenta instead of the app's colour | `Context.getColorStateList()` dropped the theme, and Android's fallback for an unknown theme colour is magenta | pass the theme |
| Tinting one button tints others; disabled and pressed colours never show | views shared one drawable from the cache; shapes, layers and selectors did not pass on state or tint | drawables that can't be copied are not cached; state and tint reach the children |
| Image tints and colour filters ignored on pictures; every filter mode treated as "replace the colour" | stubs | tint, `MULTIPLY`, `SCREEN`, `ADD` and `SRC_ATOP` for bitmaps |
| Rows of chips squeezed together or cut off at the screen edge; "scroll to the end" does nothing | `HorizontalScrollView` was a plain box; `ScrollView` ignored `fillViewport` and `scrollTo()` | both scroll with GTK. Still missing: `getScrollY()` and scroll listeners don't hear of it, and there is no smooth scroll |
| Tabs that share out the width bunch up on the left (YouTube's bottom bar, seen while adding the row above) | GTK's viewport measures the content a second time, with no limit, after `onMeasure()` stretched it | the scroll view's own result is kept |
| A button with its own theme gets another button's text colour (white on lilac) | the colour cache is keyed by theme, but `applyStyle()` and `setTo()` never updated the key, so all themes looked the same | key updated |
| Thin black outline round Material's filled buttons | a new `Paint` had stroke width 1; Android's is 0, and Material reads 0 as "no outline" | 0 reported, still drawn one pixel wide |
| Text loses its padding on a layered background | `LayerDrawable` always said "I have padding", of 0 | only when it has some |
| Icon beside a title grows to the row's height, the title is cut | `GtkPicture` scales up with the height it is given | own size kept |
| App stops at start: "Permission ...DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION is required" | `AppOpsManager.permissionToOp()` named an op for every permission; Android gives null for an app's own | null, and the missing check methods |
| Native GL apps that never set a viewport draw into 0 x 0 pixels | EGL sets it to the first surface's size; ATL's surfaces are not EGL's | set on first use |
| Dialogs open as separate windows beside or behind the app | each was a GTK window | drawn over the activity on a dimmed page, with gravity, Back, tapping outside and cancel listeners. `ATL_DIALOG_WINDOWS=1` brings the old way back. Still missing: the title of a plain `Dialog` |
| Alert dialogs as narrow as their text, and white in dark apps | nothing set a width or looked at the theme | as wide as the screen minus margins; dark when the app's theme is |
| Every check box, switch and toggle is a stretched GTK switch, or draws nothing | `CompoundButton` was a GTK box with a `GtkSwitch`; `animated-selector` was unknown | text plus the theme's own drawable; `Switch` has a track and a thumb. Not done: dragging a switch, the animation |
| Switches from androidx and Material show only their text | `onLayout()` and `onSizeChanged()` were never called for text, images and buttons | called after GTK placed them |
| Tinting one check box tints all of them | selectors handed out the same children to every copy | each copy has its own |
| Theme colours in a selector come out magenta | its pictures were loaded without the theme | theme passed on |
| `<nine-patch>` in XML draws nothing; nine-patches have no size and no padding | stub | loaded, with tint, size, padding and density |
| Layers fill the whole drawable (a 14 dp switch track as tall as the switch) | `LayerDrawable` ignored `gravity`, `width`, `height`, `start` and `end` | applied |
| Passwords are shown as plain text; Enter never starts a new line; text size, gravity, `maxLength` and the selection are ignored; a stray frame | `EditText` was a bare `GtkText` with most setters empty | one or several lines, passwords, input type for the on-screen keyboard, filters, selection, focus listeners |
| `editText.getText().append(...)` does nothing | `getText()` gave a copy, and `Editable` had no `append()`, so the generator supplied an empty one | the text is live; the interface is complete |
| Apps without AndroidX (Mastodon and others) show nothing | `Fragment`, `FragmentManager` and `DialogFragment` were shells | real ones: life cycle, back stack, child fragments, results, saved arguments; 14 of 14 checks in `atl/probes/fragments` |
| Animations run at one speed or not at all | every curve was linear; `RenderNode` turned and scaled in the wrong order | real curves, also from XML and paths; shadow, clip, alpha and 3D turn; 8 of 8 checks in `atl/probes/modern` |
| Pictures come out solid pink | ATL passed every `Matrix` to GTK as a 3D one, and GTK paints pink for those when it draws a bitmap off-screen. Glide, a common picture loader, does this for every picture | flat matrices passed as flat |
| An app stops at `getPixel()`; colours from `setPixels()` have red and blue swapped; `createBitmap(colours)` is empty; turned photos are cut | `exit(1)` for anything but a whole picture; wrong byte order; stubs | done as Android does; bitmaps can also be reused at another size |
| Calendar's month is a 14-pixel blob | `Canvas.getWidth()` was 0 for anything on the screen, and `getClipBounds()` always the screen | the view's size and the real clip |
| Gallery, Music Player and File Manager are covered by a file chooser | each media question opened one and answered with one file | a media library over the user's Pictures, Music, Videos and Downloads folders, kept in a small database, with tags, covers and video thumbnails |
| Music apps show the song but never play | `Binder.isBinderAlive()` said no, and a connection sent inside a `Bundle` arrived as a new empty one | both right; the test song comes out at its exact pitch (220 Hz) |
| Element stops at its first start | the key store could save a key but not list, delete or hand it back as an entry | complete for secret keys. Key pairs are still missing |
| Apps stop on "null" where Android gives an empty list | our placeholder generator answered null | empty list, set or map |
| Mastodon and Nextcloud stop at the first connection | the TLS classes lack Android 10's application protocol methods | added to the Java library and to wolfSSL's sockets (`art-wolfssl-sessions.patch`) |
| VLC stops in `fprintf` | apps built for old Android versions have their own `stderr`; the C library bridge translated it in 3 functions only | in all of them (`bionic-stdio.patch`) |
| App ops answered without looking at the app's permissions | placeholder | the answer of the permission check |
| "Next" in a setup page crashes (Tokalot) | generated classes had methods newer than the API they claim | left out (`Fill.java`) |
| After choosing from a menu or a drop-down, the app ignores every tap | a click that closes its own popup left a flag behind that swallowed the end of the next touch, so a finger seemed to stay down | the flag counts only for its own event; a new press clears old fingers |
| A popup with a scrolling list crashes at the first touch | scroll views never told their GTK widget which view they are | they do |
| Menus and drop-downs: white frame with an arrow, over the button instead of below it, one row high; `clear()`, `isChecked()` and many more throw | GTK popovers with GTK's look; the menu was a `GMenu` | plain popups below the button with the app's background; menus and spinners made of Android views, with check marks, disabled entries and submenus |
| A scroll view in a dialog shows one row | its content was never measured there | measured when nothing in Java did |
| Themed progress bars never fill; sliders and stars look like GTK's | `<scale>` and `<clip>` drawables were unknown in XML; `ProgressBar`, `SeekBar` and `RatingBar` were GTK widgets | drawn with the theme's drawables; busy circles and stars are drawn by ATL |
| Toasts appear as desktop notifications, or nowhere | sent to the notification service | drawn over the app for 2 or 3.5 seconds |
| `setSingleChoiceItems()`, `setMultiChoiceItems()`, `setAdapter()` do nothing | missing in `AlertDialog.Builder` | added |
| In a dialog's list only the text can be tapped, not the row | the list was measured once without a width and never again with the real one | measured again |
| A dialog is wider than the phone, its OK button off the screen (NewPipe's notice) | shown before the window has a size, so ATL guessed a wide one and never looked again | placed again whenever the window's size changes; buttons that don't fit in a row are below each other; long messages scroll |
| Button text runs out of a narrow button | the label could not wrap | it wraps |
| Icons are blurry on a dense screen, and some are too large | the resource lookup never reported a picture's density, so every picture counted as density 1 and the coarsest was taken; vector drawings were painted at density 1 | the density is reported and used: right size, the sharpest version for the monitor's scale, vectors at the screen's resolution |
| Apps can't follow or read scrolling; "can this scroll up?" was always answered no, so pull-to-refresh could start in the middle of a list | GTK scrolls, and Java never heard of it | position, listeners, `canScrollVertically()` and smooth scrolling work; scroll views also hear when they are attached to a window. Test app `atl/probes/scroll`: 14 of 14 |
| A "choose several" list shows no ticks | `CheckedTextView` was an empty shell | it draws its mark, and the list ticks it |
| YouTube crashes at its second start | `getSystemService("netstats")` gave null | the service exists and has counted nothing |
| `onCreate()` of a dialog runs each time it is shown | called from `show()` | once |
| Found while reading, not seen on screen | `Path.transform(matrix, out)` transformed `out` instead of this path | put the result in `out` |
| Label text a third too big | sizes were taken as points and the unit was ignored; `getTextSize` always said 10 | Android's units, in pixels |
| The title bar takes 46 px on a phone, and holds the only Back button | ATL has a switch to hide the bar, but then nothing goes back | swipe in from the left or right edge, or press the Back key; `atl-open` hides the bar (`ATL_NO_BAR=0` keeps it). Checked with a dialog: each goes back once, a swipe in the middle does nothing. By a mouse; a finger still to try |
| Boxes instead of Thai, Hindi, Japanese, Korean | the sandbox has only DejaVu and emoji | `atl-open` shows it the system's own fonts, read-only; `FONTS=/usr/share/fonts` does the same for the laptop tests. All six scripts of `atl/probes/text` draw |
| Icons too big, too small or in the wrong place (YouTube's search bar: a huge back arrow, a tiny X) | of the eight `ImageView` scale types five were mapped to GTK's, some to the wrong one; `setImageMatrix` and `setAdjustViewBounds` did nothing | our own widget draws the picture by Android's rules. `atl/probes/images` shows all eight with a small and a large picture and checks six measured sizes (4 of 6 right before, 6 after) |
| Dark download circles beside every YouTube search result | the layout says `<include android:visibility="gone">`, which our loader ignored; it hides or shows the included part now, and `layout="?attr/..."` works | 8 checks in `atl/probes/images`; the circles are gone and the titles use the whole width |
| Now and then a page laid out far too wide and cut off at the right (YouTube's video page) | every app was told the screen is 960x540 until its window was there; one that reads the size early keeps it | on a small screen the launcher gives the display's own size, less the title bar, from the start. The baseline now fails when the Subscribe button isn't at the right edge |
| An alert whose button has no listener (`setPositiveButton("OK", null)`) never closed | the button called the listener without looking whether there is one | the button closes it; `setOnDismissListener`, icon, custom title and key listener work too (`atl/probes/looks`) |
| A view that an app moves, turns or scales takes touches where it used to be; each step of an animation lays out the whole parent | the transform was applied only while painting | GTK gets the transform when the view is placed. Probe `turned`: 14 of 14 on the laptop, 181 animation steps cause 0 layouts. `rotationX/Y` are drawn too, their direction follows React Native's and is not compared with Android |
| Switches can't be dragged and jump from side to side; `PopupMenu` never shows icons | missing | they drag and slide; a half drag goes back. Icons show when the app asks for them. Probe `switches`, laptop only |
| Apps lost their own fonts: families in XML, and all fonts loaded through AndroidX | `Font`, `FontFamily` and `Typeface.CustomFallbackBuilder` were missing, XML families skipped | each weight comes from its own file; bold is made up only when the family has none. Fonts that a provider should download are still the default font |
| `getCurrentFocus()` was always null; key listeners, foregrounds and icons in text fields did nothing | empty methods | filled in. A key listener hears only keys for its own view, before the text field does, as on Android |
| Views never turned, shrank or grew; round corners stayed square; `bringToFront` did nothing | empty methods | drawn turned and scaled around their pivot, clipped to their outline (rounded, oval, or the app's own), and moved to the front: last two rows of `atl/probes/images`. A touch still goes by the unscaled place |
| See-through pictures drawn solid | `drawBitmap` ignored the alpha of the paint; `BitmapDrawable.setAlpha` and `setImageAlpha` were empty | all three work; last two rows of `atl/probes/drawing` |
| Padding set just before a view is measured isn't counted | GTK looks at the new style only later | the size is asked again at once; the old padding rules are freed too |
| "Wrong password" and other field errors shown nowhere | `setError` only printed to the log | a red mark in the field, and the text in a bubble while the field has the focus |
| `setOnFocusChangeListener` worked for text fields only | nothing told the other views | every view with a listener hears it; checked with a button in `atl/probes/fields` |
| Memory grows with every `Paint` an app makes, about 50 MB per 200,000 | nothing freed the native half when Java dropped the object | a finalizer frees it 2 s later, in case a drawing call still uses it. 4 rounds of 200,000: +104 to +196 MB before, flat at +110 to +118 MB after |

Result: **11 of 11 on the laptop, all in Android 10 mode**, one run, pictures looked at. The font and the digits hid each other: with the font fixed, DragTree's "5.000s" was cut until digits were measured properly, and the checks did not notice. Look at the pictures, not only at PASS.
### NewPipe quit at start 1 time in 6: secure connections (fixed 2026-12-24)

MEASURED on the laptop, both builds side by side, 60 starts each: **10 failures before, 0 after.** Most were a clean exit after NewPipe's own error report, some were heap corruption (`double free or corruption`) on a download thread. Older than our changes: builds from before them do it too. It needs several connections to one server, so other apps can hit it.

The cause is in ART's copy of wolfssljni (`external/wolfssljni`), read in the source and matching the logs:
- **Freed memory reused.** On close it keeps wolfSSL's bare session pointer, then frees the connection and the session with it. The next connection to that host resumes from the freed pointer.
- **One session object for several connections.** A second connection to a host re-points the first one's `SSLSession` at itself. When it closes, the first reports no certificates (`Object has been freed`), and okhttp fails on the null.
- **Getters without the lock** that `freeSSL()` takes.

The fix (`atl/patches/art-wolfssl-sessions.patch`, built by `atl/rebuild-wolfssl.sh`): copy a session when saving and again when resuming, give each connection its own object, lock the getters. wolfSSL's own project also copies sessions now; ATL carries an older version. On the phone since 2026-12-24, not sent to ATL.

Left: the download arrows in the search list are a placeholder picture; ATL's newest source (`2db8158`) still has the matrix, drawing order, label size and path faults.

**On the phone (2026-12-24, all but the font files):** 10 of 11 in one run with two apps at a time; YouTube's video had not opened, and passed when run alone (moving picture, sound). NewPipe and DragTree, opened on the phone's own screen, draw at the right size with NewPipe's icons right.

**Wrong icons in the phone's test pictures are Mesa's software renderer, not ATL.** YouTube's search bar showed other icons or pieces of letters there. The test container draws with `llvmpipe`; the laptop shows the same as soon as it does too (`GSK_RENDERER=gl LIBGL_ALWAYS_SOFTWARE=1`), and not with its GPU, Vulkan or `GSK_RENDERER=cairo`. Apps on the phone's screen use the GPU.

### Apps doing their job, not just starting (2026-12-24, laptop and 7a)

Six of the 25 panel apps now do their main job and still have the result after closing and opening again: Notes, Calendar,
Habits, Sudoku, Clock, File Manager. What stood in the way (MEASURED: each fix was followed by the 11-app baseline, 11 of 11):

| Seen | Cause | Fix |
|---|---|---|
| The last thing done was lost when the window closed | the process ended while the app was still writing | the window goes at once, the process stays 3 s |
| Background work never ran, or never ended | services, `IntentService`, `JobIntentService` and work items were half there | written out: start ids, binding, `onDestroy`, own threads; `atl/probes/services` checks 12 points |
| Sudoku: all 81 cells on top of each other | the app sets sizes while it is being laid out; the second round measured the cells but did not place them | views that ask during a layout are placed again, at most twice |
| Sudoku: a tapped cell let go again at once | a touch goes down through ATL's Java views, but its end came once more through GTK | through GTK a view only hears the end of a touch whose start it took there |
| Wrong layout picked in some apps | the orientation was never set | set from the window's size |

Open: Tasks stays on its welcome page after "Continue without sync" (also before the touch change, so not caused by it).
On the phone the buttons of Sudoku's welcome page are white on white.

**On the 7a (2026-12-24, through the real screen, by script):** all six do the same job there and still have the result after closing and
opening again (build `a711f09`): a note, a folder, a habit ticked, an alarm, an event, numbers in a saved game. Not tested: whether the alarm rings.

| Seen on the phone | Cause | Fix (`afcab35`, `649daf0`) |
|---|---|---|
| Clock 6 hours off | ATL left Java on UTC | the zone comes from `TZ` or `/etc/localtime`; `atl-open` passes `TZ`. Seen right on the phone |
| Dialogs too narrow | the theme's minimum width was not used | content is measured first and widened to that minimum |
| OK and Cancel below each other, the second one cut off by the keyboard | a `Space` between the buttons asked for all the room | it asks for none. Seen right on the phone |
| The big time cut off ("16:54:...") | text that should shrink to fit kept its size | `autoSizeTextType` written out. Seen right on the phone |

### Filling gaps by tool
ATL by itself tells an app it runs on the app's own minimum Android version, so what counts is what that version had.
- `atl/gaps.py` lists what an app refers to and ATL lacks (YouTube: 249 classes and 1,288 members of Android 10; DragTree lacks 943 pieces of Android 7 and still runs, so most never matter).
- `atl/fill/Fill.java`, run by `rebuild-patched.sh`, adds a placeholder for each of them. A placeholder does nothing, returns null or 0, and logs `ATL-FILL name` once, so `atl/why.sh` shows which gaps an app really reached. Those get a real implementation. A placeholder can hide a fault, so the log is part of any result.
- Placeholders for permission and AppOps checks answer "denied" since 2026-12-23. Before that they returned 0, which Android reads as granted. Laptop, x86_64: 11 of 11 with the change. YouTube reached one of them, `AppOpsManager.checkOpNoThrow`.
- `atl/baseline_diff.py BEFORE AFTER` compares two baseline folders and lists placeholders that only the second run reached. It exits 1 when there are any: a reason to look, not a failure by itself. A match can also be the same mistake twice. `atl/compare.py` holds its log reader; its `matrix` command needs a runner change we have not taken. Both, the "denied" fix and the stricter DragTree check came from a separate validation pass and were rerun here.
- The filled jar contains parts of Google's SDK: it stays local. Releases would need another source for them.
- `ATL_DEBUG_LABELS=file` writes the visible texts and where they are, once a second; the test's click-by-text uses it.
- `ATL_DEBUG_VIEWS=seconds` prints the app's view tree, which shows whether a blank area is missing content or missing paint.
- `atl/debug-exceptions.sh` lists exceptions an app hides, through ATL's Java debugger.

### Play Services and install source: what ATL has
- microG as Play Services: ATL loads other installed APKs and already reports Google's signature for the Play Services package (`ATLSigHelper.java`). Sign-in stubs are an open merge request (!335).
- Install source: `PackageManager.getInstallerPackageName()` returns the fixed text `com.example.installer`. Making it a per-app setting is a small change; `getInstallSourceInfo()` does not exist yet.
- Neither satisfies Play Integrity: that verdict is signed by Google's servers for a certified device.

## Why, next to Waydroid on these phones
From Omamobile's `docs/ANDROID_APPS.md` section 6 and issue #767 (read 2026-12-23). The ATL column is what to prove; only "today" is known.
| Waydroid on Omamobile today | With ATL | Tested? |
|---|---|---|
| Android's display service crashed 6 times in about an hour, closing every Android window | one process per app, so one crash closes one app | no |
| Apps open small, in the middle | an ordinary window | no |
| Omamobile's on-screen keyboard doesn't open | GTK text fields | no |
| The back gesture doesn't reach the app | ATL draws its own back button | no |
| Runs a whole Android; costs battery even frozen | nothing runs when no app is open | no |
| **Runs most ordinary apps** | **far fewer; each missing API can stop an app** | 8 of 14 samples |

Both stay useful: ATL for the apps that work in it, Waydroid for the rest. Neither passes Play Integrity checks.

## How this fits: what goes where
| Place | What belongs there | State |
|---|---|---|
| **This repo** | The evidence and the tools: baseline, app tester, gap lister, this page. Our ATL patch while it is a work in progress. No Google files, ever | here, on `atl/probe` |
| **Omamobile** | What a phone user gets: an `omamobile-atl` package (install an APK, launcher entry, own files only) next to Waydroid, and a list of apps that work. It answers complaints in #767: one crash closes one app, apps are ordinary windows | nothing sent. Needs the 7a results first (steps 3 and 4) |
| **ATL** | Faults that are ATL's own and hit many apps. Best first ones, each a few lines: `android:alpha` in layouts, activity aliases, `writeStrongInterface`, colour backgrounds. Bigger later: animations, decoder surface | nothing sent. Needs Logan's word, and Logan writes the messages |

What stays ours and never goes upstream: the placeholder filler's output (contains Google's SDK), `ATL_DEBUG_*` switches, checker-off runs.

The order that follows: (1) build ATL on the 7a and run the same baseline there; (2) three apps used by hand on the phone; (3) then the Omamobile proposal, with those results. Sending the small fixes to ATL can happen any time and makes our patch smaller.

## Plan
| # | Step | Done when |
|---|---|---|
| 1 | ~~ATL on the laptop; probe saves and reopens~~ | DONE 2026-12-23, in a container (`atl/Dockerfile`). Not on the host: ATL needs `wolfssl-jni` (libwolfssl.so.47); KiCad (nng) and QEMU (vde2) need the host's .so.46 |
| 2 | ~~Repeatable off-screen app test~~ | DONE 2026-12-23: `atl/test-apks.sh OUTDIR app.apk...` |
| 3 | ~~ARM build: the same packages for Arch Linux ARM, built on the 7a itself~~ | DONE 2026-12-23: the probe and all 11 checks pass on the 7a (`atl/phone/`) |
| 4 | The table above, row by row on the 7a: window size, on-screen keyboard, touch, back, sleep and wake, memory and battery next to Waydroid | every "no" has a result |
| 2b | ~~One-command baseline~~ | DONE 2026-12-23: `atl/baseline.sh` |
| 5 | Three apps working fairly well (on the laptop: YouTube plays, DragTree does a run; NewPipe's player not tried): DragTree (a full run with sound and a saved result), NewPipe (plays a video), then YouTube itself with microG | each used by hand, on the laptop and then the 7a |
| 5b | App pipeline: per-app settings (microG on or off, install source, fullscreen, network), then more apps through `atl/test-apks.sh` | a list of what works, with versions |
| 6 | `omamobile-atl` package: install an APK, launcher entry, sandbox (own files only, network by choice), keep Waydroid's as is | installs and removes cleanly on the 7a |
| 7 | Propose it on Omamobile with steps 3 to 6 as evidence (Logan's word first; nobody has raised ATL there, searched 2026-12-23) | maintainer's answer |
| 8 | System services, one experiment each: notifications, audio, share/open links, location, Bluetooth | |

Open questions: does wolfssl-jni clash with anything on the phone, as it does on the laptop; the installed size on the phone; 4 KiB or 16 KiB pages.

## If a patch goes to ATL
Their maintainers accept AI help (julianwi, ATL #32, 2026-10-08) but want small fixes tested with a real app, no bulk AI patches (!337), and **commit messages written by a person** (!375, 2026-12-18). About 45 merge requests were open on 2026-12-23. So Logan writes the message. Two crashes are located and unreported:
- No usable app icon: `src/main-executable/main.c:708` puts a NULL texture in the icon list.
- APK path under 17 characters: `art_standalone/art/runtime/oat_file_assistant.cc:209` subtracts the length of "framework-res.apk" without checking the size.

## Each result records
Date, host, architecture, page size, kernel, ATL/ART/bionic versions, APK hash, action, expected, observed, exit status, first real error. Passed, failed, blocked and untested are written as such.

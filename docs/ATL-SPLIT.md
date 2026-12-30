# Our ATL patch in pieces

Status: 2026-12-25. Sorted and compiled; one fix has been offered to the ATL project (below). That needs Logan's word, one fix at a time, each tried
with a real app and with a message Logan writes: the project's own rules (small fixes, no bulk AI patches).

On that day the patch was 93 commits on ATL's `2db8158` (109 now). Each was tried alone on that commit:

| | Commits |
|---|---|
| apply alone | 38 |
| of those up to 150 changed lines: compile alone too | 28 of 31 |
| don't compile alone (`57607a0`, `57556f0`, `1c57877`): use something an earlier commit adds | 3 |
| larger, not compiled alone | 7 |
| build on our earlier commits | 55 |

Two newer ones are clear bugs too, inside larger commits (`bca46c8`, `240d656`): the desktop's Play, Next and Previous keys all acted as Pause, and
`Intent.putExtras()` threw away the extras an intent already had.

A third is easy to show (`bd99376`): ATL never frees a closed dialog. `probes/system` opens and closes 15 dialogs and 5 popups: 30 of 40 objects stay
without the fix, none with it. **Written again on ATL's own newest code (`2db8158`), as two commits, 74 lines:** `probes/dialogs` leaves 20 of 20 dialogs in memory without them, 0 with them, and an open one
is left alone; NewPipe, the demo and gles3 pass as before. **Sent 2026-12-26 as [!411](https://gitlab.com/android_translation_layer/android_translation_layer/-/merge_requests/411)**, waiting for review. The same test shows that ATL tells an app twice that a dialog closed.

Compiling is all that was checked here. Before one is offered it needs the app that showed the bug, run with only that fix.

## First five

Clear bugs, few lines, easy to show:

| Commit | Lines | What it fixes |
|---|---|---|
| `c29a99c` | 1 | TextView: a word wider than the view is split, as on Android |
| `9b7381f` | 3 | Activity: start a screen for a result from the main loop, not inside onResume() |
| `3dc535e` | 10 | Free paths, and the styles behind text colours and backgrounds |
| `806213a` | 21 | copying a Matrix keeps its values; scale and rotate around a point in the right order |
| `bd6e7ec` | 84 | VelocityTracker: the speed of the last 100 ms, not the average of the whole gesture |

## The other small ones

| Commit | Lines | What it fixes |
|---|---|---|
| `5f5dab1` | 3 | PackageManager: there is a touchscreen and a WebView |
| `9b2189a` | 5 | a view's attribute source map is empty, never null (Compose on Android 10) |
| `2bdd32e` | 6 | View: isLaidOut() only after the first layout |
| `b48deb1` | 6 | PackageManager: INTERNET is granted to an app that asks for it |
| `ada0b08` | 12 | fragments hear that their activity is ready only after the activity's onCreate |
| `98acd17` | 15 | an input device always has a vibrator object (SDL on Android 10) |
| `9cac450` | 17 | read alpha, translation, scale, rotation and description from layouts |
| `bb8b85e` | 26 | fragments keep their tag; replace with a tag; find a fragment by its tag |
| `a40807b` | 41 | ask a view group for its children's drawing order; Litho draws its own content from there |
| `e9f9a45` | 44 | Layout animations: load the controller; views appear without the animation |
| `1af952b` | 46 | text sizes in Android's units, and getTextSize answers with the real size |
| `915d6ac` | 47 | View: end the hovering before a press, as on Android |
| `5905b23` | 52 | go back by a swipe from the edge or the Back key, for phones without a title bar |
| `64a2941` | 56 | AlarmManager: cancel alarms, replace an alarm set twice, setAlarmClock |
| `d1104d7` | 61 | Broadcasts reach the receiver an intent names, on the main thread; Intent copies are complete |
| `5c36f18` | 73 | TextView: gravity and text alignment |
| `36baa0e` | 82 | ViewPropertyAnimator: start and end actions belong to one animation; cancel() drops what has not started |
| `f085bd5` | 90 | the netstats service, with no traffic recorded |
| `468fbed` | 116 | dialogs open on top of the app, with margins, a title and finger-sized buttons |
| `2dbe729` | 118 | an action bar object when the theme has one; its title is the window's |
| `62eea88` | 143 | Chronometer; elapsed time is written as on Android |

Left out: two commits that only help our testing (`0ce9017`, `00f0db1`).

## The rest

The large ones are features (sensors, battery, real fragments, text fields, dialogs) that upstream would want to discuss before seeing code.

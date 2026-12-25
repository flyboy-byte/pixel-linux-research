# Moving ATL forward: the platform, not the app count

Status: **PROPOSED (Claude), 2026-12-25.** Logan asked for it on 2026-12-25: how to move ATL on beyond porting more apps.
The order of work below is a proposal; what is marked done is done.

**In one line:** an app works when the *system under it* answers. Each system part we connect to the phone helps every app
that uses it, so we pick parts by how many apps ask for them, not by which app fails next.

## Where the effort goes elsewhere

ATL upstream had about 65 open merge requests on 2026-12-24. Almost all are about drawing, widgets and web pages. Hardly
anyone works on the system side: sensors, battery, staying awake, background work, notifications. That is where we have a
phone to test on and something new to offer.

## What apps ask for

`atl/services.py` reads which system services an app's code refers to. 24 of the 25 apps on our list, 2026-12-25:

| Part of Android | Apps | State in ATL |
|---|---|---|
| clipboard, sound volume | 24 | layer 2 below |
| notifications | 23 | layer 2 below |
| location | 23 | present, off by default upstream until apps are sandboxed (ours are) |
| network state, file picker, share | 22 | file picker works on the phone; the others not reviewed here |
| vibration | 21 | layer 2 below |
| alarms, wake locks | 18 | layer 2 below |
| background jobs, web view | 16 | jobs only while the app runs |
| motion sensors | 13 | layer 2 below |
| battery | 6 | **works on the 7a**: level, temperature, voltage, charger |
| needs Google Play | 3 | layer 3 below |

Read it with care. The list is open-source apps, so Play looks rarer than it is in shops' and banks' apps. A reference in
the code also doesn't mean the app fails without it: library code brings many along.

## The layers

**1. Framework basics: what every app stands on.** Widgets, dialogs, layout, text, lifecycle. Way of working: the
switching test (`atl/phone/soak.py`) taps at random through six apps for an hour, and each crash becomes a framework fix,
not an app fix. First result, 2026-12-25: Calendar crashed on "go to date" because ATL had no number wheels. The fix gave
all apps `NumberPicker`, `CalendarView` and working date and time dialogs.

Second, 2026-12-25: **who opens what.** ATL looked at an intent's action only, and in one place threw even that answer away; of the
manifest it read the scheme but not the host, path or media type, and categories were dropped. So an app could open its picture screen for
a film, and its own addresses (`myapp://...`) went to the desktop, which can't open them. Now action, address, type and categories all have
to fit, by Android's documented rules, and the best fit wins. Web pages, mail addresses and shared text still go to the desktop.
One difference is on purpose: when nothing fits, Android stops the app with an error unless it is caught; here the call is logged and
nothing opens, because apps rightly expect system screens (settings, for one) that don't exist here.

Third, 2026-12-25: **methods that exist and do nothing.** A missing method stops the app and gets noticed. An empty one gives a wrong
answer and doesn't. `atl/stubs.py` lists the empty ones that apps really refer to: 330 that 20 or more of our 25 apps share. Many are right
as they are (no home screen widgets here), so the list says where to look. Fixed from it so far, each with a check that fails on the
build before:
- How far a finger may move before a tap becomes a scroll, and the limits for flings, now follow the screen's density. **No difference on the
  7a:** the desktop scales by 3 there and ATL works in scaled units, at density 1. It matters only where ATL is given another density.
- With two fingers down, asking for one by its number always gave the first.
- What was typed, ticked or scrolled is kept when an app puts a screen away and brings it back, except where the app says not to.
- Long text is shortened with "…", a text knows how many lines it has, a copied text style keeps its size and colour.
- A text with "&" or "<" in it could be taken for markup and stay empty. A leftover from before ATL could read HTML; gone.
- A view knows its spoken name, whether it can be tapped and whether it is shown.

Next from the list: fake bold, slanted and shadowed text, cancelling a prepared intent, drawing over a view (`ViewOverlay`), telling apps that
the screen turned (`registerComponentCallbacks`), right-to-left layout.

**2. System bridge: the phone's own services behind Android's names.** One rule: **say what is true.** ATL used to claim
that every sensor exists and that the battery is at -1 %. An app can handle "no barometer"; it can't handle one that never
answers.

| Slice | Android side | Linux side | State |
|---|---|---|---|
| motion, light, proximity | `SensorManager` | `net.hadess.SensorProxy`; a new accelerometer stream in `omamobile-sensors` | **works on the 7a** (`7248ddb`, 2026-12-25): gravity 9.83, 95 samples a second, gyroscope, light, proximity. Since `3dc535e` also gravity, linear acceleration and the game rotation vector, worked out from the first two |
| battery | `BatteryManager`, battery broadcast | UPower | **works on the 7a**: level, temperature, voltage, charger |
| screen stays on | window flag, wake locks | the desktop's idle inhibitor | **works on the 7a**: on and off with the flag, wake locks and the view. A lock that only keeps the processor awake does nothing yet |
| vibration | `Vibrator` | feedbackd over D-Bus instead of `/dev/input` | written, passes on the laptop with stand-ins; the real motor not tried |
| gravity, linear acceleration, rotation without north | `SensorManager` | computed from the streams above (`MotionFusion`) | written; 12 known motions come out right; with gravity on the laptop, not yet on the 7a |
| compass, steps | `Sensor.TYPE_ROTATION_VECTOR` and others | the phone's magnetometer isn't passed on yet | later |
| copy and paste | `ClipboardManager` | the desktop's clipboard | written, passes on the laptop both ways. Before, apps could copy but never paste |
| sound of files, ringtones, volume | `MediaPlayer`, `Ringtone`, `AudioManager` | FFmpeg and ALSA; the desktop's own alarm and message sounds | **works on the 7a** (`731747a`, 2026-12-25), muted there; what is heard was checked in a recording on the laptop: start, pause, seek, loop, end, errors. Before, `MediaPlayer` was a stub and silent. The volume an app sets now only changes that app; before, it was the whole phone's. No picture for videos yet |
| notifications | `NotificationManager`, channels, foreground services | the notification portal | **works on the 7a** (`731747a`, 2026-12-25): shown by the phone's own desktop, and a tap opens the right screen in the app. Buttons only tried with a stand-in. **Open:** a tap after the app has ended does nothing; the phone keeps notifications in its list that the app took back. An alarm's or call's own screen opens if the app has none |
| network changes, metered or not | `ConnectivityManager` callbacks, the changed broadcast | the desktop portal, else GLib's network monitor | first state right on the 7a; changes pass on the laptop (a route really taken away; Wi-Fi to mobile data with a stand-in) |
| alarms and jobs with the app closed | `AlarmManager`, `JobScheduler` | systemd user timers that start the app | design in [ATL-ALARMS.md](ATL-ALARMS.md); parts 1, 2 and 4 of 6 work on the 7a: a closed app is opened by a systemd timer for its alarm, without a window, and ends by itself. Left: waking the phone, and jobs |
| location | `LocationManager` | location portal, with its question to the user | later |

**3. Google Play services, in steps.** microG already loads as an installed app; YouTube's start uses it.
1. Apps that only check whether Play is there: answer honestly, and see who carries on.
2. Push without Google: UnifiedPush, which ATL already has a hook for (2 of 24 apps).
3. Push through microG: needs a process that keeps running, so it comes after the alarms and jobs above.
4. Sign-in and maps through microG: ATL upstream has login stubs in merge request 335; build on that.
Not a goal: Play Integrity. Apps that insist on a certified phone (many banks) can't be promised.

**4. Something to install.** One package with the runtime, the sandboxed launcher and a launcher entry per app. Our patch
split into pieces that upstream could take one at a time. This is what the readiness list (`ATL-READY.md`) measures.

## Safety

Each bridge opens one narrow way out of the sandbox, and only that:
- The app sees a filtered system bus with two names on it: the sensors (Android asks no permission for these either) and
  reading the battery. Tried from inside on the phone, 2026-12-25: power off, systemd, the network manager and Bluetooth are
  refused, and it can't even see that they exist. `ATL_SENSORS=0` closes it. **Open:** reading the battery also shows
  its serial number, which Android hides from apps.
- **Changed 2026-12-25: `/sys` and the boot parameters.** Apps could read the Wi-Fi's hardware address, the storage's serial
  numbers and the kernel's boot parameters there. Now they see only the graphics chip and the processor. Same graphics driver on
  the laptop before and after; on the phone 0 bytes of identifiers are left and apps still draw with the graphics chip. **Open:** an app with internet can still ask the kernel for the hardware address.
- **That change broke every app with a web page in it, for a few hours; found by the soak and fixed 2026-12-25.** WebKit starts a sandbox of its own inside
  ours and stops the whole app when it can't: it wants `/sys/block` and others to exist (they do now, empty), and Linux gives it no
  `/proc` while a part of ours is covered. So the boot parameters are no longer covered: a tmpfiles.d file in `atl-apps` lets only root read
  them, on the whole phone. No laptop test had seen it, because those don't use `atl-open`; `probes/system` now shows a web page and is
  run through `atl-open` on the phone.
- **Permissions** (`checkSelfPermission`): since 2026-12-25 by Android's rule. Harmless ones are granted when the manifest asks,
  nothing is granted that it doesn't ask for; camera, contacts, calendar, location and the microphone stay refused (`probes/permissions`).
- On the session bus it reaches the file windows, notifications and the vibration service.
- **Found and closed 2026-12-25, on the phone too: the sound socket also let an app record the microphone**, change the
  phone's volume and hear what other programs play, without asking. Confirmed on the phone from inside the sandbox; it had been so
  since apps have sound. Now apps get a socket of their own (`atl/phone/atl-sound.conf`) on which they can only play. Six checks pass
  on the laptop (`atl/phone/test/sound.sh`), with the user's own recorder as control; on the phone a recorder outside gets sound, one inside gets 0 bytes. If that socket is missing, the app has no
  sound; it never falls back to the open one. `ATL_MIC=1` gives one app the old socket. Still to do: a real question for the microphone.
- Anything Android would ask about (location, contacts, camera, microphone) has to ask here too, through a portal.

## Prepared intents, extras, off the screen (2026-12-25, laptop only so far)

- **There is one `PendingIntent` for each type, code and intent**, as on Android. An app asks with `FLAG_NO_CREATE` whether its alarm is set;
  ATL always made a new one, so the answer was always yes and such an app never set its alarm. `cancel()`, `FLAG_UPDATE_CURRENT`, `FLAG_ONE_SHOT`,
  `FLAG_IMMUTABLE` and `getActivities()` do what they say now; cancelling one takes its alarm off too. They are held weakly: once neither the app
  nor an alarm has it, it is gone. An alarm from the last run counts.
- **An intent without extras answers null**, which is how apps tell being opened from being opened with something.
- **Off the screen, an app is told so** (`onTrimMemory`, `registerComponentCallbacks`): then it can drop pictures it can make again. Not tried on the phone yet.

## How to check a slice

    atl/probes/system/test.sh OUT       # touch, links, pictures, saved states, intents, a web page, media keys, speech
    atl/structure.py, atl/gaps.py       # what apps refer to and ATL lacks: parents and listeners, methods and fields
    atl/stubs.py                        # what apps refer to and ATL has, but empty

`atl/fake-phone.py` is a phone that lies still at 57 %, with its own bus, so the laptop can test what needs a phone:

    atl/probes/sensors/run.sh OUT       # sensors and battery; the charger goes in halfway
    atl/probes/vibration/run.sh OUT     # what the vibration service was asked
    atl/probes/network/run.sh OUT switch  # Wi-Fi, mobile data, offline, Wi-Fi
    atl/probes/clipboard/run.sh OUT     # copy and paste with another program
    atl/probes/notifications/run.sh OUT # what the desktop was told, a tap and a button
    atl/probes/media, check.py          # sounds with a known pitch, and what the sound card really got
    atl/probes/awake/watch.sh OUT       # when the desktop says the window keeps the screen on

`baseline.sh` uses it too. That matters: with the false sensors gone, DragTree rightly switched to its mode for a phone
without a motion sensor, and the accelerometer demo quit, as it would on such a phone.

## Order

1. ~~Sensors, battery, screen on~~ work on the 7a since 2026-12-25; vibration waits for somebody to feel it.
2. ~~Network changes~~ written 2026-12-25; finish on the phone with the others.
3. Rerun the one-hour switching test on the new build; fix what it finds.
4. Alarms and jobs with the app closed: [the design](ATL-ALARMS.md) is written; parts 1, 2 and 4 of 6 work.
5. The package, with the patch split up: [what stands alone](ATL-SPLIT.md).

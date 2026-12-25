# Alarms and jobs while the app is closed

Status: PROPOSED (Claude), 2026-12-25. Parts 1, 2 and 4 are written and pass on the laptop and the 7a; 3, 5 and 6 are a design, nothing built.

## What an Android app expects

An alarm rings when its app is closed, and wakes the phone if it asked for that. A job runs some time later, when its
conditions fit. Both are forgotten at a restart unless the app sets them again (it is told about the restart) or, for jobs,
asked for them to be kept.

## Where ATL stands

Before tonight (all four fixed 2026-12-25):
- Alarms ended with the app's process, and used a timer that stands still while the phone sleeps, so they would ring late.
- An alarm that names its receiver, as most apps do it (`new Intent(context, AlarmReceiver.class)`), was never delivered.
- A broadcast ran on whatever thread sent it instead of the main one.
- An intent that was packed for a notification lost its numbers: a button could no longer say which note it was for.

Now: an app that was closed and opened again still gets its alarms, on time, with everything they carried. Nobody opens it yet:
that is part 3. Jobs still end with the process.

## Facts that shape the design (checked on the 7a)

- The user's systemd has no right to wake the phone (its `CapAmb` is empty), so a user timer rings late, after the phone wakes for
  another reason. Waking needs a small part with that right.
- The app's sandbox can't reach systemd, on purpose. It must not be able to choose what gets started outside.
- ATL starts an app only with an activity, so with a window. An alarm needs a start without one.

## Parts

1. **Right clock.** One kernel timer per clock (`timerfd`, wall clock and time since boot), which also notices that the clock was set.
   In the app's process, no new rights.
2. **A list outside the process.** `atl-alarms` in the app's own data folder, one line per alarm: time, wakes the phone or not,
   interval, and the intent. The next start takes them up before the app's own code runs. One that is more than 10 minutes late is
   dropped (yesterday's wake-up call must not ring today); a repeating one goes on with its next turn.
3. **The one who waits.** A user service reads those files, and only the times from them. At the time it runs `atl-open` for the app
   that owns the file, with `--alarm`. The app can choose when, never what: the command is built from the folder's name.
   Limits: at most one start a minute per app, and at least a minute ahead.
4. **Start without a window.** `android-translation-layer --background app.apk`: the app's code starts, alarms that are due reach their
   receivers, and it ends when no service runs and no alarm comes within a minute (10 seconds at least). If the app opens a screen, as
   an alarm clock does, the window appears and it goes on like any other app.
5. **Waking the phone.** For alarms that ask for it, the service needs `CAP_WAKE_ALARM`, or a system unit of its own.
   On this phone sleep is shared with the modem and Wi-Fi work, so this comes last and gets its own test.
6. **Jobs** use the same list with their earliest time; conditions (network, charging) are checked after the start.

## Risks

- An app that starts itself over and over: the limits in part 3, and a way to switch it off per app.
- Two processes of one app at once: `atl-open` must hand the alarm to a running one instead of starting a second.
- Battery: every start costs a few seconds of processor time. Measure before switching it on by default.

## How each part is checked

`atl/probes/alarms/run.sh OUT` sets alarms of each kind and says how late each rang, then kills the app and starts it again. Not tested yet: an alarm across a real sleep of the phone, and
setting the clock while one waits.

# Alarms and jobs while the app is closed

Status: PROPOSED (Claude), 2026-12-25. The first part is written; the rest is a design, nothing built.

## What an Android app expects

An alarm rings when its app is closed, and wakes the phone if it asked for that. A job runs some time later, when its
conditions fit. Both are forgotten at a restart unless the app sets them again (it is told about the restart) or, for jobs,
asked for them to be kept.

## Where ATL stands

- Alarms and jobs live in the app's process and end with it.
- Alarms used a timer that stands still while the phone sleeps: 10 minutes of sleep made an alarm 10 minutes late, also with the app
  open. Part 1 below replaces it.

## Facts that shape the design (checked on the 7a)

- The user's systemd has no right to wake the phone (its `CapAmb` is empty), so a user timer rings late, after the phone wakes for
  another reason. Waking needs a small part with that right.
- The app's sandbox can't reach systemd, on purpose. It must not be able to choose what gets started outside.
- ATL starts an app only with an activity, so with a window. An alarm needs a start without one.

## Parts

1. **Right clock.** One kernel timer per clock (`timerfd`, wall clock and time since boot), which also notices that the clock was set.
   In the app's process, no new rights.
2. **A list outside the process.** ATL writes the app's pending alarms to a file in the app's own data folder: clock, time, wakes the
   phone or not, and the intent. Only alarms whose intent holds plain values can be kept; others stay as now.
3. **The one who waits.** A user service reads those files, and only the times from them. At the time it runs `atl-open` for the app
   that owns the file, with `--alarm`. The app can choose when, never what: the command is built from the folder's name.
   Limits: at most one start a minute per app, and at least a minute ahead.
4. **Start without a window.** ATL reads its own list, delivers what is due, and leaves when no service runs and no window opened.
5. **Waking the phone.** For alarms that ask for it, the service needs `CAP_WAKE_ALARM`, or a system unit of its own.
   On this phone sleep is shared with the modem and Wi-Fi work, so this comes last and gets its own test.
6. **Jobs** use the same list with their earliest time; conditions (network, charging) are checked after the start.

## Risks

- An app that starts itself over and over: the limits in part 3, and a way to switch it off per app.
- Two processes of one app at once: `atl-open` must hand the alarm to a running one instead of starting a second.
- Battery: every start costs a few seconds of processor time. Measure before switching it on by default.

## How each part is checked

`atl/probes/alarms` sets alarms of each kind and says how late each rang. Not tested yet: an alarm across a real sleep of the phone, and
setting the clock while one waits.

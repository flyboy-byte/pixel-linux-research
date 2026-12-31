# Track: Everyday use

As of 2026-12-30. Current priorities: [STATUS](STATUS.md).

**Goal:** a stranger's 7a behaves like ours ([the list](HARDWARE.md#what-a-strangers-7a-lacks-today)), then polish.

## Where it stands
- **Works:** calls ring and wake the phone, pick up to wake, twist for the light, steps, one Connections page with a data limit, radios off and on.
- **How it sleeps:** locks after 60 s untouched, sleeps 30 s later, power wakes it. SSH, a call or sound keep it awake. USB drops in sleep.
- **Keyboard:** [Tokalot](https://github.com/sidewinderzz/tokalot) (a friend's voice typing) is our default. Our keyboard work there merged (#135); fixes are open (#137 to #143). Offering it in Omamobile's keyboard choice waits for a Tokalot release with it.

## Testing other people's fixes
Derek (Omamobile's maintainer) uses our phone tests to decide, so this is some of our most useful work. Read the change, try it, keep it if good, tell the author what happened. Still open and tried or in our build: see `recipes/packages.list`.

- [#864](https://github.com/omamobile/omamobile/pull/864): send nothing until Derek answers.
- Data limit ([#1617](https://github.com/omamobile/omamobile/issues/1617)): ours works with his; no pull request until Derek says where it lives.

## Ideas, not started
- Whatever Logan finds annoying comes first.
- The ear sensor sometimes blanks the screen for a passing hand.

Old test-by-test tables: [archive](archive/EVERYDAY-2026-12-26.md).
